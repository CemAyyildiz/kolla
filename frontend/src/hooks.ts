import { useCallback, useEffect, useRef, useState } from "react";
import { api, errorMessage } from "./api";
import { useLiveEvent } from "./live";
import type { Incident, PublicSettings } from "./types";

export interface Loadable<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  reload: () => Promise<void>;
  setData: (v: T | null | ((prev: T | null) => T | null)) => void;
}

/** Bir isteği yükler; yükleniyor, hata ve yeniden deneme durumlarını tutar. */
export function useLoad<T>(loader: () => Promise<T>, deps: unknown[] = []): Loadable<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const loaderRef = useRef(loader);
  loaderRef.current = loader;
  const seq = useRef(0);

  const reload = useCallback(async () => {
    const id = ++seq.current;
    setLoading(true);
    try {
      const result = await loaderRef.current();
      if (id === seq.current) {
        setData(result);
        setError(null);
      }
    } catch (err) {
      if (id === seq.current) setError(errorMessage(err));
    } finally {
      if (id === seq.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return { data, loading, error, reload, setData };
}

function isIncident(v: unknown): v is Incident {
  return !!v && typeof v === "object" && "id" in v && "severity" in v && "status" in v;
}

/** Olay listesini yükler ve WebSocket olaylarıyla güncel tutar. */
export function useIncidents(limit = 100) {
  const state = useLoad<Incident[]>(() => api.incidents({ limit }), [limit]);
  const { setData, reload } = state;

  useLiveEvent(["incident.created", "incident.updated"], (data) => {
    if (!isIncident(data)) {
      void reload();
      return;
    }
    setData((prev) => {
      const list = prev ?? [];
      const idx = list.findIndex((i) => i.id === data.id);
      if (idx === -1) return [data, ...list];
      const next = list.slice();
      next[idx] = { ...list[idx], ...data };
      return next;
    });
  });
  useLiveEvent(["emergency.called", "__reconnect__"], () => void reload());

  const upsert = useCallback(
    (inc: Incident) =>
      setData((prev) => {
        const list = prev ?? [];
        return list.some((i) => i.id === inc.id) ? list.map((i) => (i.id === inc.id ? { ...i, ...inc } : i)) : [inc, ...list];
      }),
    [setData],
  );

  return { ...state, incidents: state.data ?? [], upsert };
}

let settingsCache: PublicSettings | null = null;
export function useSettings(): PublicSettings | null {
  const [settings, setSettings] = useState<PublicSettings | null>(settingsCache);
  useEffect(() => {
    if (settingsCache) return;
    let alive = true;
    api
      .settings()
      .then((s) => {
        settingsCache = s;
        if (alive) setSettings(s);
      })
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, []);
  return settings;
}

/** Her `intervalMs` milisaniyede yeniden çizim için şimdiki zamanı verir. */
export function useNow(intervalMs = 500): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), intervalMs);
    return () => clearInterval(t);
  }, [intervalMs]);
  return now;
}

/** Bir işlemi çalıştırırken meşgul ve hata durumunu tutar. */
export function useAction() {
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const run = useCallback(async <T,>(key: string, fn: () => Promise<T>): Promise<T | undefined> => {
    setBusy(key);
    setError(null);
    try {
      return await fn();
    } catch (err) {
      setError(errorMessage(err));
      return undefined;
    } finally {
      setBusy(null);
    }
  }, []);
  return { busy, error, run, clearError: () => setError(null) };
}
