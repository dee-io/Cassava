/**
 * Service worker registration.
 *
 * The offline promise on the scan screen is only true if the shell and the
 * weights are cached, so this is the code that makes that sentence honest.
 * Registration is deliberately forgiving: an unsupported browser, a
 * `file://` origin or a host without HTTPS simply means the app stays online-only
 * rather than failing to start.
 */

export function registerServiceWorker(): void {
  if (import.meta.env.DEV) return;

  void import("virtual:pwa-register")
    .then(({ registerSW }) => {
      registerSW({
        immediate: true,
        onRegisterError(error: unknown) {
          console.warn("[CassavaGuard] Offline support unavailable:", error);
        },
      });
    })
    .catch((error: unknown) => {
      console.warn("[CassavaGuard] Offline support unavailable:", error);
    });
}
