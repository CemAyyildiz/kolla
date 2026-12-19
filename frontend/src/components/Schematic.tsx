import { motion } from "motion/react";

const ZONES = [
  { x: 24, y: 24, w: 150, h: 92, label: "Giriş" },
  { x: 186, y: 24, w: 210, h: 92, label: "Koridor B" },
  { x: 408, y: 24, w: 120, h: 92, label: "Kantin" },
  { x: 24, y: 128, w: 236, h: 120, label: "Bahçe" },
  { x: 272, y: 128, w: 124, h: 120, label: "Resim atölyesi" },
  { x: 408, y: 128, w: 120, h: 120, label: "Spor salonu" },
];

const CAMS = [
  { x: 150, y: 44, state: "calm" },
  { x: 300, y: 70, state: "alert" },
  { x: 504, y: 44, state: "calm" },
  { x: 140, y: 214, state: "watch" },
  { x: 372, y: 150, state: "calm" },
  { x: 470, y: 220, state: "calm" },
] as const;

/** Giriş ekranındaki okul kat planı: kameraların koridorları nasıl kolladığını gösterir. */
export function Schematic() {
  return (
    <svg className="schematic" viewBox="0 0 552 272" role="img" aria-label="Okul kat planı üzerinde kameralar ve bir uyarı">
      <defs>
        <pattern id="sch-grid" width="12" height="12" patternUnits="userSpaceOnUse">
          <path d="M12 0H0V12" fill="none" stroke="currentColor" strokeOpacity="0.07" />
        </pattern>
      </defs>
      <rect width="552" height="272" fill="url(#sch-grid)" />
      {ZONES.map((z) => (
        <g key={z.label}>
          <rect x={z.x} y={z.y} width={z.w} height={z.h} rx="3" fill="none" stroke="currentColor" strokeOpacity="0.28" />
          <text x={z.x + 10} y={z.y + z.h - 10} className="schematic-label">{z.label}</text>
        </g>
      ))}
      {CAMS.map((c, i) => (
        <g key={i} transform={`translate(${c.x} ${c.y})`}>
          {c.state !== "calm" && (
            <motion.circle
              r="10"
              fill="none"
              stroke={c.state === "alert" ? "var(--sev-medium)" : "var(--vest)"}
              strokeWidth="1.5"
              initial={{ scale: 0.6, opacity: 0.9 }}
              animate={{ scale: 2.4, opacity: 0 }}
              transition={{ duration: 1.8, repeat: Infinity, ease: "easeOut", delay: i * 0.3 }}
            />
          )}
          <circle r="4.5" fill={c.state === "alert" ? "var(--sev-medium)" : c.state === "watch" ? "var(--vest)" : "currentColor"} fillOpacity={c.state === "calm" ? 0.55 : 1} />
        </g>
      ))}
      <g transform="translate(316 64)" className="schematic-tag">
        <rect width="170" height="26" rx="3" />
        <text x="10" y="17">ORTA · Koridor B · 0:42</text>
      </g>
    </svg>
  );
}
