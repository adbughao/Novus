import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import type { AvatarConfig } from "../components/Avatar";

export interface PersonPresence {
  user_id: string;
  username: string;
  seat?: number | null;
  skin_id?: number | null;
  avatar?: Partial<AvatarConfig> | null;
}

export function usePresence(channelId: number, invisible: boolean, enabled: boolean = true) {
  const [people, setPeople] = useState<PersonPresence[]>([]);

  useEffect(() => {
    if (!enabled) return;

    const tick = async () => {
      try {
        await apiRequest(`/channels/${channelId}/presence`, {
          method: "POST",
          body: JSON.stringify({ invisible }),
        });
        const list = await apiRequest<PersonPresence[]>(`/channels/${channelId}/presence`);
        setPeople(list);
      } catch {
        // Ignore transient polling failures
      }
    };

    tick();
    const timer = window.setInterval(tick, 12000);
    return () => window.clearInterval(timer);
  }, [channelId, invisible, enabled]);

  return people;
}
