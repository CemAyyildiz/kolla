import type { LiveEvent } from "./types";

type Handler = (data: unknown, type: string) => void;
export type SocketStatus = "connecting" | "open" | "closed";

/** Yeniden bağlanan WebSocket; olay türüne göre abonelik sağlar. */
export class LiveSocket {
  private ws: WebSocket | null = null;
  private handlers = new Map<string, Set<Handler>>();
  private statusHandlers = new Set<(s: SocketStatus) => void>();
  private retry = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private stopped = false;
  status: SocketStatus = "connecting";

  constructor(private token: string) {
    this.connect();
  }

  private url(): string {
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    return `${proto}://${window.location.host}/api/ws?token=${encodeURIComponent(this.token)}`;
  }

  private setStatus(s: SocketStatus) {
    this.status = s;
    this.statusHandlers.forEach((fn) => fn(s));
  }

  private connect() {
    if (this.stopped) return;
    this.setStatus("connecting");
    let ws: WebSocket;
    try {
      ws = new WebSocket(this.url());
    } catch {
      this.scheduleReconnect();
      return;
    }
    this.ws = ws;
    ws.onopen = () => {
      const wasRetry = this.retry > 0;
      this.retry = 0;
      this.setStatus("open");
      if (wasRetry) this.emit("__reconnect__", null);
    };
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(String(ev.data)) as LiveEvent;
        if (msg && typeof msg.type === "string") this.emit(msg.type, msg.data);
      } catch {
        /* bozuk mesaj yok sayılır */
      }
    };
    ws.onclose = () => {
      if (this.ws === ws) this.ws = null;
      this.setStatus("closed");
      this.scheduleReconnect();
    };
    ws.onerror = () => ws.close();
  }

  private scheduleReconnect() {
    if (this.stopped || this.timer) return;
    const delay = Math.min(10000, 1000 * 2 ** Math.min(this.retry, 4));
    this.retry += 1;
    this.timer = setTimeout(() => {
      this.timer = null;
      this.connect();
    }, delay);
  }

  private emit(type: string, data: unknown) {
    this.handlers.get(type)?.forEach((fn) => fn(data, type));
    this.handlers.get("*")?.forEach((fn) => fn(data, type));
  }

  /** `type` için dinleyici ekler; "*" tüm olayları, "__reconnect__" yeniden bağlanmayı dinler. */
  on(type: string, fn: Handler): () => void {
    let set = this.handlers.get(type);
    if (!set) {
      set = new Set();
      this.handlers.set(type, set);
    }
    set.add(fn);
    return () => set?.delete(fn);
  }

  onStatus(fn: (s: SocketStatus) => void): () => void {
    this.statusHandlers.add(fn);
    return () => this.statusHandlers.delete(fn);
  }

  close() {
    this.stopped = true;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    this.ws?.close();
    this.ws = null;
  }
}
