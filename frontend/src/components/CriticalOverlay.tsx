import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "../api";
import { useAction } from "../hooks";
import { alarm } from "../lib/alarm";
import { formatTime, personName, yesNo } from "../lib/format";
import type { Incident } from "../types";
import { Button, Countdown, ErrorBox, EvidenceImage } from "./ui";

interface Props {
  incidents: Incident[];
  onChange: (i: Incident) => void;
  onReload: () => void;
}

/** Üstlenilmemiş kritik olay varken tam ekran, sesli alarm gösterir. */
export function CriticalOverlay({ incidents, onChange, onReload }: Props) {
  const [dismissed, setDismissed] = useState<Set<number>>(new Set());
  const [unlocked, setUnlocked] = useState(alarm.isUnlocked());
  const { busy, error, run, clearError } = useAction();

  const pending = useMemo(
    () => incidents.filter((i) => i.severity === "critical" && i.status === "open"),
    [incidents],
  );
  const current = pending.find((i) => !dismissed.has(i.id)) ?? null;
  const ringing = pending.length > 0;

  useEffect(() => alarm.subscribe(setUnlocked), []);
  useEffect(() => {
    if (ringing) alarm.start();
    else alarm.stop();
    return () => alarm.stop();
  }, [ringing]);

  if (!current) {
    if (!ringing) return null;
    return (
      <div className="alert alert-error banner" role="alert">
        {pending.length} kritik olay hâlâ üstlenilmedi.
        <Button size="small" onClick={() => setDismissed(new Set())}>Alarmı göster</Button>
      </div>
    );
  }

  const called = !!current.emergency_called_at;
  const act = async (key: string, fn: () => Promise<Incident>) => {
    const res = await run(key, fn);
    if (res) onChange(res);
    else onReload();
  };

  // body'ye portal: .main'in transform animasyonu fixed öğe için kapsayıcı blok oluşturuyor.
  return createPortal(
    <div className="overlay" role="alertdialog" aria-modal="true" aria-labelledby="alarm-title" aria-describedby="alarm-desc">
      <div className="overlay-box" aria-live="assertive">
        <div className="overlay-head">
          <span className="overlay-pulse" aria-hidden="true" />
          <h1 id="alarm-title">KRİTİK OLAY</h1>
          <div className="overlay-timer">
            <span>Üstlenme için kalan</span>
            <Countdown deadline={current.deadline_at} label="Üstlenme için kalan süre" />
          </div>
        </div>
        <div className="overlay-body">
          <div className="overlay-evidence">
            {current.has_evidence ? (
              <EvidenceImage incidentId={current.id} alt="Yüzleri bulanıklaştırılmış kanıt karesi" />
            ) : (
              <div className="evidence evidence-missing">Kanıt karesi yok</div>
            )}
          </div>
          <div className="overlay-info">
            <p className="overlay-threat">{current.threat_type || "Tehdit türü belirlenemedi"}</p>
            <p className="overlay-loc">
              {current.location?.name ?? "Konum bilinmiyor"}
              {current.location?.detail ? ` — ${current.location.detail}` : ""}
            </p>
            <p id="alarm-desc">{current.summary}</p>
            <dl className="incident-meta">
              <div><dt>Kamera</dt><dd>{current.camera?.name ?? "—"}</dd></div>
              <div><dt>Kişi sayısı</dt><dd>{current.people_count ?? "—"}</dd></div>
              <div><dt>Yaralanma</dt><dd>{yesNo(current.injury)}</dd></div>
              <div><dt>Tespit</dt><dd>{formatTime(current.created_at)}</dd></div>
            </dl>
            {called && (
              <p className="called" role="status">
                112 arandı — {personName(current.emergency_called_by)}, {formatTime(current.emergency_called_at)}
              </p>
            )}
            {error && <ErrorBox message={error} onRetry={clearError} />}
            <div className="overlay-actions">
              <Button
                variant="primary"
                size="large"
                busy={busy === "claim"}
                onClick={() => act("claim", () => api.claim(current.id))}
              >
                Müdahale ediyorum
              </Button>
              <Button
                variant="danger"
                size="large"
                disabled={called}
                busy={busy === "112"}
                onClick={() => act("112", () => api.call112(current.id))}
              >
                {called ? "112 arandı" : "112'yi ara"}
              </Button>
            </div>
            <div className="overlay-foot">
              {!unlocked && (
                <Button size="small" onClick={() => void alarm.unlock()}>🔊 Sesi aç</Button>
              )}
              <Button size="small" variant="ghost" onClick={() => setDismissed((s) => new Set(s).add(current.id))}>
                Paneli göster (alarm sürer)
              </Button>
              {pending.length > 1 && <span>+{pending.length - 1} kritik olay daha bekliyor</span>}
            </div>
            <p className="overlay-sim">112 çağrısı demo ortamında “Simülasyon Modu” konsoluna düşer; gerçek arama yapılmaz.</p>
          </div>
        </div>
      </div>
    </div>,
    document.body,
  );
}
