self.addEventListener("push", (event) => {
  let payload = {};
  try { payload = event.data ? event.data.json() : {}; } catch { /* Use defaults. */ }
  event.waitUntil(self.registration.showNotification(payload.title || "Novus", {
    body: payload.body || "You have a Novus update.",
    data: { path: payload.path === "/?tab=squads" ? payload.path : "/" },
  }));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const path = event.notification.data?.path === "/?tab=squads" ? "/?tab=squads" : "/";
  event.waitUntil(self.clients.openWindow(path));
});
