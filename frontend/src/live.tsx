import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { LiveSocket, type SocketStatus } from "./ws";

const LiveContext = createContext<LiveSocket | null>(null);

/** Verilen token için tek bir WebSocket açar ve alt bileşenlere sunar. */
export function LiveProvider({ token, children }: { token: string; children: ReactNode }) {
  const [socket, setSocket] = useState<LiveSocket | null>(null);
  useEffect(() => {
    const s = new LiveSocket(token);
    setSocket(s);
    return () => s.close();
  }, [token]);
  return <LiveContext.Provider value={socket}>{children}</LiveContext.Provider>;
}

/** Olay türüne abone olur. "__reconnect__" bağlantı geri geldiğinde tetiklenir. */
export function useLiveEvent(types: string | string[], handler: (data: unknown, type: string) => void) {
  const socket = useContext(LiveContext);
  const ref = useRef(handler);
  ref.current = handler;
  const key = Array.isArray(types) ? types.join(",") : types;
  useEffect(() => {
    if (!socket) return;
    const offs = key.split(",").map((t) => socket.on(t, (d, type) => ref.current(d, type)));
    return () => offs.forEach((off) => off());
  }, [socket, key]);
}

export function useLiveStatus(): SocketStatus {
  const socket = useContext(LiveContext);
  const [status, setStatus] = useState<SocketStatus>(socket?.status ?? "connecting");
  useEffect(() => {
    if (!socket) return;
    setStatus(socket.status);
    return socket.onStatus(setStatus);
  }, [socket]);
  return status;
}
