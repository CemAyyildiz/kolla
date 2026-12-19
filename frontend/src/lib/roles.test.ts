import { describe, expect, it } from "vitest";
import { CAMERA_ROLES, canAccess, homeFor } from "./roles";

describe("rol → ana sayfa", () => {
  it("her rolü kendi ekranına yönlendirir", () => {
    expect(homeFor("security")).toBe("/guvenlik");
    expect(homeFor("vice_principal")).toBe("/yonetim");
    expect(homeFor("principal")).toBe("/yonetim");
    expect(homeFor("counselor")).toBe("/rehberlik");
    expect(homeFor("district")).toBe("/ilce");
  });

  it("girişi olmayan veya bilinmeyen rolü giriş sayfasına gönderir", () => {
    expect(homeFor("duty_teacher")).toBe("/giris");
    expect(homeFor(undefined)).toBe("/giris");
    expect(homeFor("hacker")).toBe("/giris");
  });

  it("kamera sayfasına yalnızca güvenlik ve yönetim girer", () => {
    expect(canAccess("security", CAMERA_ROLES)).toBe(true);
    expect(canAccess("principal", CAMERA_ROLES)).toBe(true);
    expect(canAccess("counselor", CAMERA_ROLES)).toBe(false);
    expect(canAccess("district", CAMERA_ROLES)).toBe(false);
    expect(canAccess(null, CAMERA_ROLES)).toBe(false);
  });
});
