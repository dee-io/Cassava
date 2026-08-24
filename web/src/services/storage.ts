/**
 * The one place the app touches browser storage.
 *
 * Scans are kept in IndexedDB rather than localStorage because each record
 * carries the 300 x 300 JPEG that was analysed: twenty-five of those comfortably
 * exceed the 5 MB localStorage quota, and a farmer losing their scan history to
 * a QuotaExceededError is a real failure, not a theoretical one.
 *
 * The store is behind a tiny async key/value interface so the history logic can
 * be unit-tested in Node against an in-memory implementation.
 */

export interface KeyValueStore {
  get<T>(key: string): Promise<T | null>;
  set(key: string, value: unknown): Promise<void>;
  remove(key: string): Promise<void>;
}

const DB_NAME = "cassavaguard";
const DB_VERSION = 1;
const STORE_NAME = "kv";

export function memoryStore(): KeyValueStore {
  const map = new Map<string, string>();
  return {
    async get<T>(key: string): Promise<T | null> {
      const raw = map.get(key);
      return raw === undefined ? null : (JSON.parse(raw) as T);
    },
    async set(key, value) {
      map.set(key, JSON.stringify(value));
    },
    async remove(key) {
      map.delete(key);
    },
  };
}

function openDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) db.createObjectStore(STORE_NAME);
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("IndexedDB refused to open."));
  });
}

function transact<T>(
  mode: IDBTransactionMode,
  work: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  return openDatabase().then(
    (db) =>
      new Promise<T>((resolve, reject) => {
        const transaction = db.transaction(STORE_NAME, mode);
        const request = work(transaction.objectStore(STORE_NAME));
        request.onsuccess = () => resolve(request.result);
        request.onerror = () =>
          reject(request.error ?? new Error("IndexedDB rejected the request."));
        transaction.oncomplete = () => db.close();
      }),
  );
}

export function indexedDbStore(): KeyValueStore {
  return {
    get: <T,>(key: string) =>
      transact<T | undefined>("readonly", (store) => store.get(key) as IDBRequest<T | undefined>)
        .then((value) => value ?? null),
    set: (key, value) =>
      transact("readwrite", (store) => store.put(value, key) as IDBRequest<unknown>).then(
        () => undefined,
      ),
    remove: (key) =>
      transact("readwrite", (store) => store.delete(key) as IDBRequest<unknown>).then(
        () => undefined,
      ),
  };
}

/** IndexedDB in the browser, memory anywhere else (tests, SSR, private modes). */
export function defaultStore(): KeyValueStore {
  if (typeof indexedDB === "undefined") return memoryStore();

  const idb = indexedDbStore();
  const fallback = memoryStore();
  let broken = false;

  // Safari in private browsing and hardened Android WebViews expose
  // indexedDB and then reject every call. Degrade to a session-lived store
  // rather than losing the diagnosis the farmer is currently reading.
  const guard = async <T,>(attempt: () => Promise<T>, recover: () => Promise<T>): Promise<T> => {
    if (broken) return recover();
    try {
      return await attempt();
    } catch (error) {
      broken = true;
      console.warn("[CassavaGuard] IndexedDB unavailable, keeping scans in memory:", error);
      return recover();
    }
  };

  return {
    get: (key) => guard(() => idb.get(key), () => fallback.get(key)),
    set: (key, value) => guard(() => idb.set(key, value), () => fallback.set(key, value)),
    remove: (key) => guard(() => idb.remove(key), () => fallback.remove(key)),
  };
}
