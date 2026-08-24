/**
 * Routing, such as it is.
 *
 * Three tabs and two pushed screens do not need a router library. Hash routes
 * are used so the app works when opened from a file, from a subdirectory, or
 * from a static host with no rewrite rules — and so the phone's back button
 * behaves the way a farmer expects.
 */

export type Tab = "scan" | "history" | "guide";

export type Route =
  | { name: "scan" }
  | { name: "history" }
  | { name: "guide" }
  | { name: "analysing" }
  | { name: "diagnosis"; id: string };

export const TAB_TITLE: Record<Tab, string> = {
  scan: "Scan",
  history: "History",
  guide: "Guide",
};

export function parseRoute(hash: string): Route {
  const path = hash.replace(/^#\/?/, "");
  const [head, param] = path.split("/");

  switch (head) {
    case "history":
      return { name: "history" };
    case "guide":
      return { name: "guide" };
    case "analysing":
      return { name: "analysing" };
    case "diagnosis":
      return param ? { name: "diagnosis", id: param } : { name: "history" };
    default:
      return { name: "scan" };
  }
}

export function routeHash(route: Route): string {
  return route.name === "diagnosis" ? `#/diagnosis/${route.id}` : `#/${route.name}`;
}

/** Which tab stays lit while a pushed screen is open. */
export function activeTab(route: Route): Tab {
  if (route.name === "history" || route.name === "diagnosis") return "history";
  if (route.name === "guide") return "guide";
  return "scan";
}
