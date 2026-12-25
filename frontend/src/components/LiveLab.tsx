import { useEffect, useRef, useState } from "react";
import { Avatar, type AvatarConfig } from "./Avatar";

interface Visitor { user_id: string; username: string; x: number; y: number; skin_id?: number | null; avatar?: Partial<AvatarConfig> | null }

export function LiveLab({ username }: { username: string }) {
  const socket = useRef<WebSocket | null>(null);
  const [people, setPeople] = useState<Visitor[]>([]);
  const [owner, setOwner] = useState("");
  const [position, setPosition] = useState({ x: 50, y: 75 });
  const [invisible, setInvisible] = useState(true);
  const [connected, setConnected] = useState(false);
  useEffect(() => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${protocol}//${window.location.host}/api/live/labs/${encodeURIComponent(username)}`);
    socket.current = ws;
    ws.onopen = () => setConnected(true);
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data) as { people: Visitor[]; owner_id: string };
      setPeople(data.people); setOwner(data.owner_id);
    };
    ws.onclose = () => { setConnected(false); setPeople([]); };
    return () => { socket.current = null; ws.close(); };
  }, [username]);
  useEffect(() => {
    const send = () => {
      if (socket.current?.readyState === WebSocket.OPEN) {
        socket.current.send(JSON.stringify({ ...position, invisible }));
      }
    };
    send();
    const timer = window.setInterval(send, 5000);
    return () => window.clearInterval(timer);
  }, [position, invisible, connected]);
  const ownerPosition = people.find((person) => person.user_id === owner);
  return <section>
    <h4>Lab visitors</h4>
    <label><input type="checkbox" checked={invisible} onChange={(e) => setInvisible(e.target.checked)} /> Invisible mode</label>
    {!connected && <p>Live visits require sign-in and Lab access.</p>}
    {connected && <>
      <p>Click the room to move your avatar.</p>
      <div aria-label="Lab room" role="group" style={{ position: "relative", height: 200, border: "1px solid var(--border)", background: "var(--panel)", cursor: "crosshair" }}
        onClick={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          setPosition({ x: Math.max(0, Math.min(100, (e.clientX - rect.left) / rect.width * 100)),
            y: Math.max(0, Math.min(100, (e.clientY - rect.top) / rect.height * 100)) });
        }}>
        {people.map((p) => <div key={p.user_id} style={{ position: "absolute", left: `${p.x}%`, top: `${p.y}%`,
          transform: "translate(-50%, -50%)", pointerEvents: "none", textAlign: "center" }}>
          <Avatar avatar={p.avatar} skin={p.skin_id} size={42} /><small>{p.username}</small>
        </div>)}
      </div>
      <button disabled={!ownerPosition} onClick={() => ownerPosition && setPosition({ x: ownerPosition.x, y: ownerPosition.y })}>Go to owner</button>
      <button onClick={() => setPosition((p) => ({ ...p, x: Math.max(0, p.x - 10) }))}>Move left</button>
      <button onClick={() => setPosition((p) => ({ ...p, x: Math.min(100, p.x + 10) }))}>Move right</button>
      <button onClick={() => setPosition((p) => ({ ...p, y: Math.max(0, p.y - 10) }))}>Move up</button>
      <button onClick={() => setPosition((p) => ({ ...p, y: Math.min(100, p.y + 10) }))}>Move down</button>
    </>}
  </section>;
}
