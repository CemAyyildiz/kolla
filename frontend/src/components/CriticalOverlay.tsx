import { useEffect, useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { motion } from "motion/react";
import { Phone, Siren, SpeakerHigh } from "@phosphor-icons/react";
import { api } from "../api";
import { useAction } from "../hooks";
import { alarm } from "../lib/alarm";
import { formatTime, personName, yesNo } from "../lib/format";
import type { Incident } from "../types";
import { HazardTape } from "./Brand";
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
      <div className="alert alert-error banner banner-critical" role="alert">
        <Siren size={18} weight="fill" aria-hidden="true" />
        <span>{pending.length} kritik olay hâlâ üstlenilmedi.</span>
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
      <HazardTape tone="red" className="overlay-tape overlay-tape-top" />
      <motion.div
        className="overlay-box"
        aria-live="assertive"
        initial={{ opacity: 0, y: -18, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ type: "spring", stiffness: 380, damping: 30 }}
      >
        <div className="overlay-head">
          <span className="overlay-pulse" aria-hidden="true" />
          <div className="overlay-title">
            <span className="overlay-kicker">Olay #{String(current.id).padStart(4, "0")} · {formatTime(current.created_at)}</span>
            <h1 id="alarm-title">Kritik olay</h1>
          </div>
          <div className="overlay-timer">
            <span>Üstlenme için kalan</span>
            <Countdown deadline={current.deadline_at} label="Üstlenme için kalan süre" size="lg" />
          </div>
        </div>
        <div className="overlay-body">
          <div className="overlay-evidence viewfinder viewfinder-rec">
            {current.has_evidence ? (
              <EvidenceImage incidentId={current.id} alt="Yüzleri bulanıklaştırılmış kanıt karesi" />
            ) : (
              <div className="evidence evidence-missing">Kanıt karesi yok</div>
            )}
            <span className="viewfinder-label">{current.camera?.name ?? "Kamera"}</span>
          </div>
          <div className="overlay-info">
            <p className="overlay-threat">{current.threat_type || "Tehdit türü belirlenemedi"}</p>
            <p className="overlay-loc">
              {current.location?.name ?? "Konum bilinmiyor"}
              {current.location?.detail ? <span> — {current.location.detail}</span> : null}
            </p>
            <p id="alarm-desc" className="overlay-summary">{current.summary}</p>
            <dl className="incident-meta">
              <div><dt>Kamera</dt><dd>{current.camera?.name ?? "—"}</dd></div>
              <div><dt>Kişi sayısı</dt><dd>{current.people_count ?? "—"}</dd></div>
              <div><dt>Yaralanma</dt><dd>{yesNo(current.injury)}</dd></div>
              <div><dt>Tespit</dt><dd>{formatTime(current.created_at)}</dd></div>
            </dl>
            {called && (
              <p className="called" role="status">
                <Phone size={16} weight="fill" aria-hidden="true" />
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
                icon={<Siren size={20} weight="bold" />}
                onClick={() => act("112", () => api.call112(current.id))}
              >
                {called ? "112 arandı" : "112'yi ara"}
              </Button>
            </div>
            <div className="overlay-foot">
              {!unlocked && (
                <Button size="small" icon={<SpeakerHigh size={14} weight="bold" />} onClick={() => void alarm.unlock()}>
                  Sesi aç
                </Button>
              )}
              <Button size="small" variant="ghost" onClick={() => setDismissed((s) => new Set(s).add(current.id))}>
                Paneli göster (alarm sürer)
              </Button>
              {pending.length > 1 && <span>+{pending.length - 1} kritik olay daha bekliyor</span>}
            </div>
            <p className="overlay-sim">112 çağrısı demo ortamında “Simülasyon Modu” konsoluna düşer; gerçek arama yapılmaz.</p>
          </div>
        </div>
      </motion.div>
      <HazardTape tone="red" className="overlay-tape overlay-tape-bottom" />
    </div>,
    document.body,
  );
}
