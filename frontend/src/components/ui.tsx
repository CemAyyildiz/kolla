import { useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from "react";
import clsx from "clsx";
import NumberFlow, { NumberFlowGroup } from "@number-flow/react";
import * as RadixTooltip from "@radix-ui/react-tooltip";
import { api } from "../api";
import { useNow } from "../hooks";
import { SEVERITY_LABEL, STATUS_LABEL, parseDate } from "../lib/format";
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

export function Empty({ title, hint, icon }: { title: string; hint?: string; icon?: ReactNode }) {
  return (
    <div className="state state-empty">
      {icon && <span className="state-icon" aria-hidden="true">{icon}</span>}
      <strong>{title}</strong>
      {hint && <span>{hint}</span>}
    </div>
  );
}

export function Card({
  title, actions, children, className = "", count, tone,
}: {
  title?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
  count?: number;
  tone?: "alert";
}) {
  return (
    <section className={clsx("card", tone && `card-${tone}`, className)}>
      {(title || actions) && (
        <header className="card-head">
          {title && (
            <h2>
              <span className="card-marker" aria-hidden="true" />
              {title}
              {count !== undefined && <span className="card-count">{count}</span>}
            </h2>
          )}
          {actions && <div className="card-actions">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

/** Sayfa başlığı: küçük dizin etiketi, geniş başlık ve isteğe bağlı açıklama. */
export function PageHead({
  index, eyebrow, title, lead, children,
}: { index?: string; eyebrow: string; title: string; lead?: ReactNode; children?: ReactNode }) {
  return (
    <div className="page-head">
      <div className="page-head-text">
        <p className="eyebrow">
          {index && <span className="eyebrow-index">{index}</span>}
          {eyebrow}
        </p>
        <h1>{title}</h1>
        {lead && <p className="lead">{lead}</p>}
      </div>
      {children && <div className="page-head-side">{children}</div>}
    </div>
  );
}

interface BtnProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "danger" | "ghost" | "default" | "ink";
  busy?: boolean;
  size?: "small" | "large";
  icon?: ReactNode;
}
export function Button({ variant = "default", busy, size, className = "", children, disabled, icon, ...rest }: BtnProps) {
  const cls = clsx("btn", variant !== "default" && `btn-${variant}`, size && `btn-${size}`, className);
  return (
    <button type="button" className={cls} disabled={disabled || busy} aria-busy={busy || undefined} {...rest}>
      {busy ? <span className="spinner spinner-inline" aria-hidden="true" /> : icon}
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

const TICK = { transformTiming: { duration: 320, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" }, spinTiming: { duration: 320, easing: "cubic-bezier(0.2, 0.7, 0.2, 1)" } } as const;

/** `deadline` anına kalan süreyi canlı, kayan rakamlarla gösterir. */
export function Countdown({ deadline, label, size }: { deadline: string | null | undefined; label?: string; size?: "lg" }) {
  const now = useNow(500);
  const d = parseDate(deadline);
  if (!d) return <span className="countdown countdown-none">—</span>;
  const remaining = d.getTime() - now;
  const cls = clsx(
    "countdown",
    size && `countdown-${size}`,
    remaining <= 0 ? "countdown-over" : remaining < 10_000 ? "countdown-warn" : undefined,
  );
  if (remaining <= 0) {
    return <span className={cls} role="timer" aria-label={label ?? "Kalan süre"}>Süre doldu</span>;
  }
  const total = Math.ceil(remaining / 1000);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return (
    <span className={cls} role="timer" aria-label={`${label ?? "Kalan süre"}: ${h ? `${h} sa ` : ""}${m} dk ${s} sn`}>
      <NumberFlowGroup>
        {h > 0 && <NumberFlow {...TICK} value={h} trend={-1} suffix=":" />}
        <NumberFlow {...TICK} value={m} trend={-1} format={{ minimumIntegerDigits: h > 0 ? 2 : 1 }} />
        <NumberFlow {...TICK} value={s} trend={-1} prefix=":" format={{ minimumIntegerDigits: 2 }} digits={{ 1: { max: 5 } }} />
      </NumberFlowGroup>
    </span>
  );
}

/** Büyük, kayan rakamlı istatistik. `value` sayı değilse düz metin gösterir. */
export function Stat({
  label, value, suffix, prefix, alert, small, hint,
}: {
  label: string;
  value: number | string | null | undefined;
  suffix?: string;
  prefix?: string;
  alert?: boolean;
  small?: boolean;
  hint?: string;
}) {
  return (
    <div className={clsx("stat", alert && "stat-alert", small && "stat-small")}>
      <span className="stat-label">{label}</span>
      <b className="stat-value">
        {typeof value === "number" ? (
          <NumberFlow value={value} prefix={prefix} suffix={suffix} locales="tr-TR" />
        ) : (
          value ?? "—"
        )}
      </b>
      {hint && <span className="stat-hint">{hint}</span>}
    </div>
  );
}

export function Tip({ label, children }: { label: string; children: ReactNode }) {
  return (
    <RadixTooltip.Root>
      <RadixTooltip.Trigger asChild>{children}</RadixTooltip.Trigger>
      <RadixTooltip.Portal>
        <RadixTooltip.Content className="tip" sideOffset={6}>
          {label}
          <RadixTooltip.Arrow className="tip-arrow" />
        </RadixTooltip.Content>
      </RadixTooltip.Portal>
    </RadixTooltip.Root>
  );
}

/** Yetki gerektiren kanıt karesini indirip vizör çerçevesinde gösterir. */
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

/** Canlı bağlantı göstergesi. */
export function LiveDot({ status, label }: { status: "open" | "connecting" | "closed"; label?: string }) {
  const text = label ?? (status === "open" ? "Canlı" : status === "connecting" ? "Bağlanıyor" : "Bağlantı koptu");
  return (
    <span className={`live live-${status}`}>
      <span className="live-dot" aria-hidden="true" />
      {text}
    </span>
  );
}
