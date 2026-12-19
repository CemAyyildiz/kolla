import clsx from "clsx";

/**
 * Kolla işareti: kamera vizörünün dört köşesi ve ortasında nöbet yeleği sarısında bir nokta.
 * Köşeler `currentColor` alır; böylece işaret hem koyu hem açık zeminde çalışır.
 */
export function LogoMark({ size = 24, live = false, className }: { size?: number; live?: boolean; className?: string }) {
  return (
    <svg
      className={clsx("logo-mark", live && "logo-mark-live", className)}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <path d="M2.5 8V2.5H8M16 2.5h5.5V8M21.5 16v5.5H16M8 21.5H2.5V16" stroke="currentColor" strokeWidth="2.6" strokeLinecap="square" />
      <circle className="logo-dot" cx="12" cy="12" r="3.8" fill="var(--vest)" />
    </svg>
  );
}

export function Wordmark({ size = "md", sub, live }: { size?: "md" | "lg" | "xl"; sub?: string; live?: boolean }) {
  const px = size === "xl" ? 44 : size === "lg" ? 30 : 22;
  return (
    <span className={clsx("wordmark", `wordmark-${size}`)}>
      <LogoMark size={px} live={live} />
      <span className="wordmark-text">
        <span className="wordmark-name">kolla</span>
        {sub && <span className="wordmark-sub">{sub}</span>}
      </span>
    </span>
  );
}

/** Reflektif şerit: kritik anlarda ve marka yüzeylerinde kullanılan çapraz bant. */
export function HazardTape({ className, tone = "vest" }: { className?: string; tone?: "vest" | "red" }) {
  return <div className={clsx("hazard", `hazard-${tone}`, className)} aria-hidden="true" />;
}
