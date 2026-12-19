import { useState } from "react";
import { api } from "../api";
import { useAuth } from "../auth";
import { useAction } from "../hooks";
import { LEVEL_LABEL, formatTime, personName, yesNo } from "../lib/format";
import type { Incident } from "../types";
import { Button, Countdown, ErrorBox, EvidenceImage, SeverityBadge, StatusBadge } from "./ui";

export const isActive = (i: Incident) => i.status === "open" || i.status === "claimed";

interface Props {
  incident: Incident;
  onChange: (i: Incident) => void;
  onReload: () => void;
  showEvidence?: boolean;
  compact?: boolean;
}

/** Tek bir olayın özeti ve role uygun işlemleri. */
export function IncidentCard({ incident: inc, onChange, onReload, showEvidence = true, compact = false }: Props) {
  const { user } = useAuth();
  const { busy, error, run, clearError } = useAction();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [noteMode, setNoteMode] = useState<"resolve" | "close" | null>(null);
  const [copied, setCopied] = useState(false);

  const canAct = user && ["security", "vice_principal", "principal"].includes(user.role);
  const active = isActive(inc);
  const called = !!inc.emergency_called_at;

  const act = async (key: string, fn: () => Promise<Incident>) => {
    const res = await run(key, fn);
    if (res) onChange(res);
    else onReload();
  };

  const submitNote = async () => {
    if (!noteMode) return;
    const mode = noteMode;
    await act(mode, () => (mode === "resolve" ? api.resolve(inc.id, note) : api.close(inc.id, note)));
    setNoteMode(null);
    setNote("");
  };

  const copyTask = async () => {
    if (!inc.task_url) return;
    try {
      await navigator.clipboard.writeText(new URL(inc.task_url, window.location.origin).toString());
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  return (
    <article className={`incident incident-${inc.severity} ${active ? "" : "incident-done"}`}>
      <header className="incident-head">
        <div className="incident-tags">
          <SeverityBadge severity={inc.severity} />
          <StatusBadge status={inc.status} />
          <span className="muted">#{inc.id} · {formatTime(inc.created_at)}</span>
        </div>
        {active && inc.status === "open" && inc.deadline_at && (
          <div className="incident-timer">
            <span className="muted">
              {inc.escalation_level ? `${LEVEL_LABEL[inc.escalation_level]} için kalan` : "Kalan süre"}
            </span>
            <Countdown deadline={inc.deadline_at} />
          </div>
        )}
      </header>
      <h3>{inc.threat_type || "Belirsiz olay"} — {inc.location?.name ?? "Konum bilinmiyor"}</h3>
      {inc.summary && <p>{inc.summary}</p>}
      <dl className="incident-meta">
        <div><dt>Konum</dt><dd>{inc.location?.detail || inc.location?.name || "—"}</dd></div>
        <div><dt>Kamera</dt><dd>{inc.camera?.name ?? "—"}</dd></div>
        <div><dt>Kişi</dt><dd>{inc.people_count ?? "—"}</dd></div>
        <div><dt>Yaralanma</dt><dd>{yesNo(inc.injury)}</dd></div>
        <div><dt>Sırada</dt><dd>{inc.assigned_to ? inc.assigned_to.full_name : inc.escalation_level ? LEVEL_LABEL[inc.escalation_level] : "—"}</dd></div>
        <div><dt>Üstlenen</dt><dd>{inc.claimed_by ? `${inc.claimed_by.full_name} (${formatTime(inc.claimed_at)})` : "Henüz yok"}</dd></div>
      </dl>
      {inc.rationale && !compact && (
        <p className="rationale"><span className="muted">Agent gerekçesi:</span> {inc.rationale}</p>
      )}
      {called && (
        <p className="called" role="status">
          112 arandı — {personName(inc.emergency_called_by)}, {formatTime(inc.emergency_called_at)}
        </p>
      )}
      {inc.task_url && (
        <div className="tasklink">
          <span className="muted">Nöbetçi öğretmen görev bağlantısı</span>
          <code>{inc.task_url}</code>
          <Button size="small" onClick={copyTask}>{copied ? "Kopyalandı" : "Kopyala"}</Button>
          <a className="btn btn-small" href={inc.task_url} target="_blank" rel="noreferrer">Yeni sekmede aç ↗</a>
        </div>
      )}
      {showEvidence && inc.has_evidence && (
        <div>
          <Button size="small" variant="ghost" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
            {open ? "Kanıt karesini gizle" : "Kanıt karesini göster"}
          </Button>
          {open && <EvidenceImage incidentId={inc.id} alt={`Olay ${inc.id} için yüzleri bulanıklaştırılmış kanıt karesi`} />}
        </div>
      )}
      {error && <ErrorBox message={error} onRetry={clearError} />}
      {canAct && (
        <div className="incident-actions">
          {inc.status === "open" && (
            <Button variant="primary" busy={busy === "claim"} onClick={() => act("claim", () => api.claim(inc.id))}>
              Müdahale ediyorum
            </Button>
          )}
          {inc.status === "claimed" && (
            <Button variant="primary" onClick={() => setNoteMode("resolve")}>Çözüldü olarak işaretle</Button>
          )}
          {inc.status !== "closed" && user?.role !== "security" && (
            <Button onClick={() => setNoteMode("close")}>Olayı kapat</Button>
          )}
          {inc.severity === "critical" && active && (
            <Button
              variant="danger"
              disabled={called}
              busy={busy === "112"}
              onClick={() => act("112", () => api.call112(inc.id))}
            >
              {called ? "112 arandı" : "112'yi ara"}
            </Button>
          )}
        </div>
      )}
      {noteMode && (
        <form
          className="noteform"
          onSubmit={(e) => {
            e.preventDefault();
            void submitNote();
          }}
        >
          <label htmlFor={`note-${inc.id}`}>
            {noteMode === "resolve" ? "Çözüm notu" : "Kapatma notu"} (isteğe bağlı)
          </label>
          <textarea id={`note-${inc.id}`} rows={2} value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} />
          <div className="incident-actions">
            <Button type="submit" variant="primary" busy={busy === noteMode}>Kaydet</Button>
            <Button onClick={() => setNoteMode(null)}>Vazgeç</Button>
          </div>
        </form>
      )}
    </article>
  );
}
