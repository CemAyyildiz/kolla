import type { Role } from "../types";

export const ROLE_HOME: Record<Role, string | null> = {
  security: "/guvenlik",
  vice_principal: "/yonetim",
  principal: "/yonetim",
  counselor: "/rehberlik",
  district: "/ilce",
  duty_teacher: null,
};

export function homeFor(role: Role | string | undefined | null): string {
  const path = role ? ROLE_HOME[role as Role] : null;
  return path ?? "/giris";
}

export const CAMERA_ROLES: Role[] = ["security", "vice_principal", "principal"];
export const MANAGEMENT_ROLES: Role[] = ["vice_principal", "principal"];

export function canAccess(role: Role | undefined | null, allowed: Role[]): boolean {
  return !!role && allowed.includes(role);
}
