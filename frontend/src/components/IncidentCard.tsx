import { useState, type ReactNode } from "react";
import clsx from "clsx";
import { AnimatePresence, motion } from "motion/react";
import { toast } from "sonner";
import { ArrowUpRight, Copy, Eye, EyeSlash, Phone, Siren } from "@phosphor-icons/react";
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

/** Olay kartlarını giriş ve çıkış animasyonuyla dizer. */
export function IncidentList({ children }: { children: ReactNode }) {
  return (
    <div className="stack" aria-live="polite">
      <AnimatePresence initial={false}>{children}</AnimatePresence>
    </div>
  );
}

/** Tek bir olayın özeti ve role uygun işlemleri. */
export function IncidentCard({ incident: inc, onChange, onReload, showEvidence = true, compact = false }: Props) {
  const { user } = useAuth();
  const { busy, error, run, clearError } = useAction();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [noteMode, setNoteMode] = useState<"resolve" | "close" | null>(null);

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
      toast.success("Görev bağlantısı kopyalandı");
    } catch {
      toast.error("Bağlantı kopyalanamadı");
    }
  };

  return (
    <motion.article
      id={`olay-${inc.id}`}
      layout
      initial={{ opacity: 0, y: -8, scale: 0.99 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, x: 24, transition: { duration: 0.2 } }}
      transition={{ type: "spring", stiffness: 420, damping: 34 }}
      className={clsx("incident", `incident-${inc.severity}`, !active && "incident-done", compact && "incident-compact")}
    >
      <header className="incident-head">
        <div className="incident-tags">
          <SeverityBadge severity={inc.severity} />
          <StatusBadge status={inc.status} />
          <span className="incident-id">#{String(inc.id).padStart(4, "0")} · {formatTime(inc.created_at)}</span>
        </div>
        {active && inc.status === "open" && inc.deadline_at && (
          <div className="incident-timer">
            <span>{inc.escalation_level ? `${LEVEL_LABEL[inc.escalation_level]} için` : "Kalan"}</span>
            <Countdown deadline={inc.deadline_at} />
          </div>
        )}
      </header>

      <h3>
        {inc.threat_type || "Belirsiz olay"}
        <span className="incident-where">{inc.location?.name ?? "Konum bilinmiyor"}</span>
      </h3>
      {inc.summary && <p className="incident-summary">{inc.summary}</p>}

      <dl className="incident-meta">
        <div><dt>Konum</dt><dd>{inc.location?.detail || inc.location?.name || "—"}</dd></div>
        <div><dt>Kamera</dt><dd>{inc.camera?.name ?? "—"}</dd></div>
        <div><dt>Kişi</dt><dd>{inc.people_count ?? "—"}</dd></div>
        <div><dt>Yaralanma</dt><dd className={inc.injury ? "dd-alert" : undefined}>{yesNo(inc.injury)}</dd></div>
        <div><dt>Sırada</dt><dd>{inc.assigned_to ? inc.assigned_to.full_name : inc.escalation_level ? LEVEL_LABEL[inc.escalation_level] : "—"}</dd></div>
        <div><dt>Üstlenen</dt><dd>{inc.claimed_by ? `${inc.claimed_by.full_name} · ${formatTime(inc.claimed_at)}` : "Henüz yok"}</dd></div>
      </dl>

      {inc.rationale && !compact && (
        <div className="rationale">
          <span className="rationale-label">Agent gerekçesi</span>
          <p>{inc.rationale}</p>
        </div>
      )}
      {called && (
        <p className="called" role="status">
          <Phone size={16} weight="fill" aria-hidden="true" />
          112 arandı — {personName(inc.emergency_called_by)}, {formatTime(inc.emergency_called_at)}
        </p>
      )}
      {inc.task_url && (
        <div className="tasklink">
          <span className="tasklink-label">Nöbetçi öğretmen bağlantısı</span>
          <code>{inc.task_url}</code>
          <div className="tasklink-actions">
            <Button size="small" variant="ghost" icon={<Copy size={14} weight="bold" />} onClick={copyTask}>Kopyala</Button>
            <a className="btn btn-small btn-ghost" href={inc.task_url} target="_blank" rel="noreferrer">
              Aç <ArrowUpRight size={13} weight="bold" aria-hidden="true" />
            </a>
          </div>
        </div>
      )}
      {showEvidence && inc.has_evidence && (
        <div className="incident-evidence">
          <Button
            size="small"
            variant="ghost"
            icon={open ? <EyeSlash size={14} weight="bold" /> : <Eye size={14} weight="bold" />}
            onClick={() => setOpen((v) => !v)}
            aria-expanded={open}
          >
            {open ? "Kanıt karesini gizle" : "Kanıt karesini göster"}
          </Button>
          {open && (
            <div className="viewfinder">
              <EvidenceImage incidentId={inc.id} alt={`Olay ${inc.id} için yüzleri bulanıklaştırılmış kanıt karesi`} />
            </div>
          )}
        </div>
      )}
      {error && <ErrorBox message={error} onRetry={clearError} />}
      {canAct && active && (
        <div className="incident-actions">
          {inc.status === "open" && (
            <Button variant="primary" busy={busy === "claim"} onClick={() => act("claim", () => api.claim(inc.id))}>
              Müdahale ediyorum
            </Button>
          )}
          {inc.status === "claimed" && (
            <Button variant="primary" onClick={() => setNoteMode("resolve")}>Çözüldü olarak işaretle</Button>
          )}
          {user?.role !== "security" && <Button onClick={() => setNoteMode("close")}>Olayı kapat</Button>}
          {inc.severity === "critical" && (
            <Button
              variant="danger"
              disabled={called}
              busy={busy === "112"}
              icon={<Siren size={16} weight="bold" />}
              onClick={() => act("112", () => api.call112(inc.id))}
            >
              {called ? "112 arandı" : "112'yi ara"}
            </Button>
          )}
        </div>
      )}
      {canAct && !active && inc.status !== "closed" && user?.role !== "security" && (
        <div className="incident-actions">
          <Button size="small" onClick={() => setNoteMode("close")}>Olayı kapat</Button>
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
            <Button type="submit" variant="ink" busy={busy === noteMode}>Kaydet</Button>
            <Button variant="ghost" onClick={() => setNoteMode(null)}>Vazgeç</Button>
          </div>
        </form>
      )}
    </motion.article>
  );
}
