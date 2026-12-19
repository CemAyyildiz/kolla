import type { EscalationLevel, IncidentStatus, Role, Severity, User } from "../types";

export const SEVERITY_LABEL: Record<Severity, string> = {
  critical: "Kritik",
  medium: "Orta",
  low: "Düşük",
  suppressed: "Bastırıldı",
  review: "Manuel inceleme",
};

export const STATUS_LABEL: Record<IncidentStatus, string> = {
  open: "Açık",
  claimed: "Üstlenildi",
  resolved: "Çözüldü",
  closed: "Kapatıldı",
  unanswered: "Yanıtsız",
};

export const ROLE_LABEL: Record<Role, string> = {
  security: "Güvenlik görevlisi",
  vice_principal: "Müdür yardımcısı",
  principal: "Müdür",
  counselor: "Rehber öğretmen",
  district: "İlçe yetkilisi",
  duty_teacher: "Nöbetçi öğretmen",
};

export const LEVEL_LABEL: Record<EscalationLevel, string> = {
  security: "Güvenlik",
  duty_teacher: "Nöbetçi öğretmen",
  vice_principal: "Müdür yardımcısı",
  principal: "Müdür",
  district: "İlçe",
};

export const WEEKDAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"];

/** Kalan süreyi "d:ss" biçiminde verir; süre dolduysa "Süre doldu". */
export function formatRemaining(ms: number): string {
  if (!Number.isFinite(ms)) return "—";
  if (ms <= 0) return "Süre doldu";
  const total = Math.ceil(ms / 1000);
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const ss = String(s).padStart(2, "0");
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${ss}`;
  return `${m}:${ss}`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return "—";
  const s = Math.round(seconds);
  if (s < 60) return `${s} sn`;
  const m = Math.floor(s / 60);
  const rest = s % 60;
  return rest ? `${m} dk ${rest} sn` : `${m} dk`;
}

/** Saat dilimi belirtilmemiş ISO tarihleri UTC kabul eder. */
export function parseDate(value: string | null | undefined): Date | null {
  if (!value) return null;
  const hasZone = /([zZ]|[+-]\d{2}:?\d{2})$/.test(value);
  const d = new Date(hasZone ? value : `${value}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function formatTime(value: string | null | undefined): string {
  const d = parseDate(value);
  return d ? d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "—";
}

export function formatDateTime(value: string | null | undefined): string {
  const d = parseDate(value);
  return d
    ? d.toLocaleString("tr-TR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })
    : "—";
}

export function personName(p: string | User | null | undefined): string {
  if (!p) return "—";
  return typeof p === "string" ? p : p.full_name;
}

export function yesNo(v: boolean | null | undefined): string {
  if (v === null || v === undefined) return "Bilinmiyor";
  return v ? "Var" : "Yok";
}

export function pretty(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "string") return value;
  try {
    return JSON.stringify(value, null, 2);
  } catch {
    return String(value);
  }
}
