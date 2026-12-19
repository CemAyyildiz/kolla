import clsx from "clsx";
import { SEVERITY_LABEL } from "../lib/format";
import type { Incident, Severity } from "../types";

/** Okulun kat planı. Konum adları veritabanındaki konumlarla eşleşir; eşleşmeyen konumlar haritanın altında listelenir. */
const W = 552;
const H = 272;
const ZONES = [
  { key: "giris", label: "Giriş", x: 24, y: 24, w: 150, h: 92, cam: [150, 44] },
  { key: "koridor", label: "Koridor", x: 186, y: 24, w: 210, h: 92, cam: [300, 44] },
  { key: "kantin", label: "Kantin", x: 408, y: 24, w: 120, h: 92, cam: [504, 44] },
  { key: "bahce", label: "Bahçe", x: 24, y: 128, w: 236, h: 120, cam: [236, 150] },
  { key: "resim", label: "Resim atölyesi", x: 272, y: 128, w: 124, h: 120, cam: [372, 150] },
  { key: "spor", label: "Spor salonu", x: 408, y: 128, w: 120, h: 120, cam: [504, 150] },
] as const;
type ZoneKey = (typeof ZONES)[number]["key"];

/** Tanıtım ve giriş ekranında kameraların olduğu varsayılan bölgeler. */
const DEMO_COVERED: ZoneKey[] = ["giris", "koridor", "bahce", "resim"];

const RANK: Record<Severity, number> = { critical: 4, medium: 3, review: 2, low: 1, suppressed: 0 };

export interface MapMark {
  location: string;
  severity: Severity;
  label: string;
  /** Üstlenilmiş olay sabit yanar, açık olay yanıp söner. */
  claimed?: boolean;
  incidentId?: number;
}

function norm(s: string) {
  return s
    .toLocaleLowerCase("tr-TR")
    .replace(/ı/g, "i").replace(/ğ/g, "g").replace(/ü/g, "u").replace(/ş/g, "s").replace(/ö/g, "o").replace(/ç/g, "c")
    .replace(/[^a-z0-9]/g, "");
}

function zoneFor(location: string): ZoneKey | null {
  const n = norm(location);
  const hit = ZONES.find((z) => n.startsWith(norm(z.label).slice(0, 5)) || n.includes(z.key));
  return hit ? hit.key : null;
}

/** Açık olayları harita işaretine çevirir; aynı bölgede birden çok olay varsa en ağır seviye görünür. */
export function marksFromIncidents(incidents: Incident[]): MapMark[] {
  return incidents
    .filter((i) => (i.status === "open" || i.status === "claimed") && i.severity !== "suppressed")
    .map((i) => ({
      location: i.location?.name ?? "Bilinmeyen konum",
      severity: i.severity,
      label: i.threat_type || SEVERITY_LABEL[i.severity],
      claimed: i.status === "claimed",
      incidentId: i.id,
    }));
}

interface Props {
  marks: MapMark[];
  /** Kamerası olan konum adları. Verilmezse tanıtım varsayılanı kullanılır. */
  cameraLocations?: string[];
  onSelect?: (incidentId: number) => void;
  className?: string;
  compact?: boolean;
}

export function SchoolMap({ marks, cameraLocations, onSelect, className, compact }: Props) {
  const covered = new Set<ZoneKey>(
    cameraLocations ? cameraLocations.map(zoneFor).filter((z): z is ZoneKey => !!z) : DEMO_COVERED,
  );

  const byZone = new Map<ZoneKey, { top: MapMark; count: number }>();
  const elsewhere: MapMark[] = [];
  for (const m of marks) {
    const z = zoneFor(m.location);
    if (!z) {
      elsewhere.push(m);
      continue;
    }
    const cur = byZone.get(z);
    if (!cur) byZone.set(z, { top: m, count: 1 });
    else {
      const worse = RANK[m.severity] > RANK[cur.top.severity] || (RANK[m.severity] === RANK[cur.top.severity] && !m.claimed && cur.top.claimed);
      byZone.set(z, { top: worse ? m : cur.top, count: cur.count + 1 });
    }
  }

  const summary = marks.length
    ? `Okul haritası: ${Array.from(byZone.entries()).map(([z, v]) => `${ZONES.find((x) => x.key === z)?.label} ${SEVERITY_LABEL[v.top.severity]}`).join(", ")}`
    : "Okul haritası: açık olay yok";

  return (
    <div className={clsx("schoolmap", compact && "schoolmap-compact", className)}>
      <div className="schoolmap-canvas">
        <svg className="schematic" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={summary}>
          <defs>
            <pattern id="sch-grid" width="12" height="12" patternUnits="userSpaceOnUse">
              <path d="M12 0H0V12" fill="none" stroke="currentColor" strokeOpacity="0.07" />
            </pattern>
            <pattern id="sch-blind" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <path d="M0 0V8" stroke="currentColor" strokeOpacity="0.09" strokeWidth="3" />
            </pattern>
          </defs>
          <rect width={W} height={H} fill="url(#sch-grid)" />
          {ZONES.map((z) => {
            const hit = byZone.get(z.key);
            const hasCam = covered.has(z.key);
            return (
              <g
                key={z.key}
                className={clsx(
                  "zone",
                  !hasCam && "zone-blind",
                  hit && `zone-on zone-${hit.top.severity}`,
                  hit?.top.claimed && "zone-claimed",
                )}
              >
                <rect className="zone-fill" x={z.x} y={z.y} width={z.w} height={z.h} rx="3" />
                {!hasCam && <rect x={z.x} y={z.y} width={z.w} height={z.h} rx="3" fill="url(#sch-blind)" />}
                <rect className="zone-edge" x={z.x} y={z.y} width={z.w} height={z.h} rx="3" fill="none" />
                <text x={z.x + 10} y={z.y + z.h - (hasCam ? 10 : 22)} className="schematic-label">
                  {z.label}
                </text>
                {!hasCam && (
                  <text x={z.x + 10} y={z.y + z.h - 10} className="schematic-label schematic-sub">kamera yok</text>
                )}
                {hasCam && (
                  <g transform={`translate(${z.cam[0]} ${z.cam[1]})`} className="cam">
                    {hit && <circle className="cam-ping" r="9" />}
                    {hit && <circle className="cam-ping cam-ping-2" r="9" />}
                    <circle className="cam-dot" r="4.5" />
                  </g>
                )}
              </g>
            );
          })}
        </svg>
        {Array.from(byZone.entries()).map(([key, { top, count }]) => {
          const z = ZONES.find((x) => x.key === key)!;
          const style = { left: `${((z.x + 8) / W) * 100}%`, top: `${((z.y + 8) / H) * 100}%` };
          const text = (
            <>
              <b>{SEVERITY_LABEL[top.severity]}</b>
              {top.label !== SEVERITY_LABEL[top.severity] && <span>{top.label}</span>}
              {count > 1 && <em>+{count - 1}</em>}
            </>
          );
          const cls = clsx("zone-tag", `zone-tag-${top.severity}`, top.claimed && "zone-tag-claimed");
          return onSelect && top.incidentId !== undefined ? (
            <button
              key={key}
              type="button"
              className={cls}
              style={style}
              onClick={() => onSelect(top.incidentId!)}
              aria-label={`${z.label}: ${SEVERITY_LABEL[top.severity]}, ${top.label}. Olaya git`}
            >
              {text}
            </button>
          ) : (
            <span key={key} className={cls} style={style} aria-hidden="true">
              {text}
            </span>
          );
        })}
      </div>
      {elsewhere.length > 0 && (
        <ul className="schoolmap-elsewhere" aria-label="Haritada olmayan konumlar">
          {elsewhere.map((m, i) => (
            <li key={i}>
              <i className={`dot dot-${m.severity}`} aria-hidden="true" />
              {m.location} · {SEVERITY_LABEL[m.severity]} · {m.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function MapLegend() {
  return (
    <ul className="map-legend" aria-label="Harita açıklaması">
      <li><i className="dot dot-critical" />Kritik</li>
      <li><i className="dot dot-medium" />Orta</li>
      <li><i className="dot dot-review" />İnceleme</li>
      <li><i className="dot dot-low" />Düşük</li>
      <li className="map-legend-note">Yanıp sönen: açık · sabit: üstlenildi</li>
    </ul>
  );
}

/** Tanıtım ekranlarındaki örnek durum: koridorda yanıt bekleyen bir kavga, bahçede izlenen bir örüntü. */
export const DEMO_MARKS: MapMark[] = [
  { location: "Koridor", severity: "medium", label: "Kavga · 0:42" },
  { location: "Bahçe", severity: "low", label: "Olası zorbalık", claimed: true },
];
