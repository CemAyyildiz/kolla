import { describe, expect, it } from "vitest";
import { formatDuration, formatRemaining, parseDate } from "./format";

describe("formatRemaining", () => {
  it("saniyeleri d:ss olarak yazar ve yukarı yuvarlar", () => {
    expect(formatRemaining(30_000)).toBe("0:30");
    expect(formatRemaining(29_100)).toBe("0:30");
    expect(formatRemaining(180_000)).toBe("3:00");
    expect(formatRemaining(61_000)).toBe("1:01");
    expect(formatRemaining(1)).toBe("0:01");
  });

  it("bir saati aşan süreyi s:dd:ss olarak yazar", () => {
    expect(formatRemaining(3_725_000)).toBe("1:02:05");
  });

  it("süre dolunca bunu söyler", () => {
    expect(formatRemaining(0)).toBe("Süre doldu");
    expect(formatRemaining(-5000)).toBe("Süre doldu");
  });

  it("geçersiz değerde tire gösterir", () => {
    expect(formatRemaining(Number.NaN)).toBe("—");
  });
});

describe("formatDuration ve parseDate", () => {
  it("süreyi Türkçe birimlerle yazar", () => {
    expect(formatDuration(45)).toBe("45 sn");
    expect(formatDuration(120)).toBe("2 dk");
    expect(formatDuration(135)).toBe("2 dk 15 sn");
    expect(formatDuration(null)).toBe("—");
  });

  it("saat dilimi olmayan tarihi UTC sayar", () => {
    expect(parseDate("2026-12-19T10:00:00")?.toISOString()).toBe("2026-12-19T10:00:00.000Z");
    expect(parseDate("2026-12-19T13:00:00+03:00")?.toISOString()).toBe("2026-12-19T10:00:00.000Z");
    expect(parseDate("bozuk")).toBeNull();
  });
});
