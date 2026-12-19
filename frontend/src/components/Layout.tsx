import type { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { useSettings } from "../hooks";
import { useLiveStatus } from "../live";
import { ROLE_LABEL, formatDuration } from "../lib/format";
import { CAMERA_ROLES, canAccess, homeFor } from "../lib/roles";

const HOME_LABEL: Record<string, string> = {
  "/guvenlik": "Güvenlik ekranı",
  "/yonetim": "Yönetim paneli",
  "/rehberlik": "Rehberlik",
  "/ilce": "İlçe raporu",
};

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const settings = useSettings();
  const status = useLiveStatus();
  const navigate = useNavigate();
  if (!user) return null;
  const home = homeFor(user.role);
  const timers = settings?.timers;

  return (
    <div className="app">
      <a className="skip-link" href="#icerik">İçeriğe geç</a>
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <div>
            <strong>Nöbetçi</strong>
            <span className="brand-sub">{settings?.school_name ?? "Okul güvenliği erken uyarı"}</span>
          </div>
        </div>
        <nav className="nav" aria-label="Ana gezinme">
          <NavLink to={home}>{HOME_LABEL[home] ?? "Ana sayfa"}</NavLink>
          {canAccess(user.role, CAMERA_ROLES) && <NavLink to="/kamera">Kamera</NavLink>}
          {canAccess(user.role, CAMERA_ROLES) && (
            <a href="/112" target="_blank" rel="noreferrer">112 konsolu ↗</a>
          )}
        </nav>
        <div className="userbox">
          <span className={`live live-${status}`} title="Canlı bağlantı durumu">
            <span className="live-dot" aria-hidden="true" />
            {status === "open" ? "Canlı" : status === "connecting" ? "Bağlanıyor" : "Bağlantı koptu"}
          </span>
          <div className="user-meta">
            <NavLink to="/hesap" title="Parolanızı değiştirin"><strong>{user.full_name}</strong></NavLink>
            <span>{ROLE_LABEL[user.role]}</span>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-small"
            onClick={() => {
              logout();
              navigate("/giris");
            }}
          >
            Çıkış
          </button>
        </div>
      </header>
      {timers && (
        <div className="timerbar" aria-label="Geçerli müdahale süreleri">
          <span>Müdahale süreleri:</span>
          <span>Kritik <b>{formatDuration(timers.critical_claim_s)}</b></span>
          <span>Nöbetçi öğretmen <b>{formatDuration(timers.duty_claim_s)}</b></span>
          <span>Müdür yardımcısı <b>{formatDuration(timers.vp_claim_s)}</b></span>
          <span>Müdür <b>{formatDuration(timers.principal_claim_s)}</b></span>
          <span className="timerbar-det">Ön filtre: <b>{settings?.detector}</b></span>
        </div>
      )}
      {settings && !settings.llm_configured && (
        <div className="alert alert-warn banner" role="alert">
          Görüntü modeli yapılandırılmamış (LLM anahtarı yok). Agent çalışamaz; tetiklenen olaylar “manuel inceleme”
          olarak yönetime düşer.
        </div>
      )}
      <main id="icerik" className="main">{children}</main>
    </div>
  );
}
