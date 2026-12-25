import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

function decodeKey(key: string): Uint8Array<ArrayBuffer> {
  const raw = atob((key + "=".repeat((4 - key.length % 4) % 4)).replace(/-/g, "+").replace(/_/g, "/"));
  return Uint8Array.from(raw, (c) => c.charCodeAt(0));
}

export async function removePushSubscription() {
  if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
  const registration = await navigator.serviceWorker.getRegistration();
  const subscription = await registration?.pushManager.getSubscription();
  if (!subscription) return;
  await apiRequest("/push/subscriptions", { method: "DELETE", body: JSON.stringify({ endpoint: subscription.endpoint }) });
  await subscription.unsubscribe();
}

export function PushSettings() {
  const [key, setKey] = useState("");
  const [subscribed, setSubscribed] = useState(false);
  const [status, setStatus] = useState("");
  useEffect(() => {
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return;
    apiRequest<{ enabled: boolean; public_key: string }>("/push/config").then(async (config) => {
      if (!config.enabled) return;
      setKey(config.public_key);
      const registration = await navigator.serviceWorker.getRegistration();
      setSubscribed(!!(await registration?.pushManager.getSubscription()));
    }).catch(() => {});
  }, []);
  async function change() {
    try {
      if (subscribed) {
        await removePushSubscription(); setSubscribed(false); setStatus("Notifications disabled."); return;
      }
      const permission = await Notification.requestPermission();
      if (permission !== "granted") { setStatus("Notification permission was not granted."); return; }
      const registration = await navigator.serviceWorker.getRegistration();
      if (!registration) { setStatus("Install or open the production PWA first."); return; }
      const sub = await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: decodeKey(key) });
      await apiRequest("/push/subscriptions", { method: "POST", body: JSON.stringify(sub.toJSON()) });
      setSubscribed(true); setStatus("Notifications enabled.");
    } catch { setStatus("Could not update notifications."); }
  }
  return <section><h3>Push notifications</h3>
    {key ? <button onClick={() => void change()}>{subscribed ? "Disable" : "Enable"} squad notifications</button>
      : <p>Push notifications are unavailable or not configured.</p>}
    {status && <p role="status">{status}</p>}
  </section>;
}
