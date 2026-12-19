import { useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import { api } from "../api";
import { useNow } from "../hooks";
import { SEVERITY_LABEL, STATUS_LABEL, formatRemaining, parseDate } from "../lib/format";
import type { IncidentStatus, Severity } from "../types";

export function Spinner({ label = "Yükleniyor…", full = false }: { label?: string; full?: boolean }) {
  return (
    <div className={full ? "state state-full" : "state"} role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBox({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="alert alert-error" role="alert">
      <span>{message}</span>
      {onRetry && (
        <button type="button" className="btn btn-small" onClick={onRetry}>
          Yeniden dene
        </button>
      )}
    </div>
  );
}

export function Empty({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="state state-empty">
      <strong>{title}</strong>
      {hint && <span>{hint}</span>}
    </div>
  );
}

export function Card({
  title, actions, children, className = "",
}: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`card ${className}`}>
      {(title || actions) && (
        <header className="card-head">
          {title && <h2>{title}</h2>}
          {actions && <div className="card-actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

interface BtnProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "danger" | "ghost" | "default";
  busy?: boolean;
  size?: "small" | "large";
}
export function Button({ variant = "default", busy, size, className = "", children, disabled, ...rest }: BtnProps) {
  const cls = ["btn", variant !== "default" ? `btn-${variant}` : "", size ? `btn-${size}` : "", className]
    .filter(Boolean)
    .join(" ");
  return (
    <button type="button" className={cls} disabled={disabled || busy} aria-busy={busy || undefined} {...rest}>
      {busy && <span className="spinner spinner-inline" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <span className={`badge sev-${severity}`}>{SEVERITY_LABEL[severity] ?? severity}</span>;
}

export function StatusBadge({ status }: { status: IncidentStatus }) {
  return <span className={`badge st-${status}`}>{STATUS_LABEL[status] ?? status}</span>;
}

/** `deadline` anına kalan süreyi canlı gösterir. */
export function Countdown({ deadline, label }: { deadline: string | null | undefined; label?: string }) {
  const now = useNow(500);
  const d = parseDate(deadline);
  if (!d) return <span className="countdown countdown-none">—</span>;
  const remaining = d.getTime() - now;
  const cls = remaining <= 0 ? "countdown countdown-over" : remaining < 10_000 ? "countdown countdown-warn" : "countdown";
  return (
    <span className={cls} role="timer" aria-label={label ?? "Kalan süre"}>
      {formatRemaining(remaining)}
    </span>
  );
}

/** Yetki gerektiren kanıt karesini indirip gösterir. */
export function EvidenceImage({ incidentId, alt }: { incidentId: number; alt: string }) {
  const [url, setUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let alive = true;
    let objectUrl: string | null = null;
    setUrl(null);
    setFailed(false);
    api
      .evidence(incidentId)
      .then((blob) => {
        if (!alive) return;
        objectUrl = URL.createObjectURL(blob);
        setUrl(objectUrl);
      })
      .catch(() => alive && setFailed(true));
    return () => {
      alive = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [incidentId]);
  if (failed) return <div className="evidence evidence-missing">Kanıt karesi yüklenemedi</div>;
  if (!url) return <div className="evidence evidence-missing">Kanıt karesi yükleniyor…</div>;
  return <img className="evidence" src={url} alt={alt} />;
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="field">
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
