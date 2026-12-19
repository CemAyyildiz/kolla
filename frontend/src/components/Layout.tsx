import type { ReactNode } from "react";
import clsx from "clsx";
import { motion } from "motion/react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  ArrowUpRight, Buildings, ChartLineUp, HandHeart, ShieldWarning, SignOut, Siren, VideoCamera, Warning,
  type Icon,
} from "@phosphor-icons/react";
import { useAuth } from "../auth";
import { useNow, useSettings } from "../hooks";
import { useLiveStatus } from "../live";
import { ROLE_LABEL, formatDuration } from "../lib/format";
import { CAMERA_ROLES, canAccess, homeFor } from "../lib/roles";
import { Wordmark } from "./Brand";
import { LiveDot, Tip } from "./ui";

const HOME: Record<string, { label: string; icon: Icon }> = {
  "/guvenlik": { label: "Güvenlik ekranı", icon: ShieldWarning },
  "/yonetim": { label: "Yönetim paneli", icon: ChartLineUp },
  "/rehberlik": { label: "Rehberlik", icon: HandHeart },
  "/ilce": { label: "İlçe raporu", icon: Buildings },
};

/** Kamera ve güvenlik ekranları kontrol odası gibi koyu açılır. */
const NIGHT_ROUTES = ["/guvenlik", "/kamera"];

function initials(name: string) {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toLocaleUpperCase("tr-TR"))
    .join("");
}

function Clock() {
  const now = useNow(1000);
  const d = new Date(now);
  return (
    <span className="clock" aria-hidden="true">
      <span>{d.toLocaleDateString("tr-TR", { weekday: "short", day: "2-digit", month: "short" })}</span>
      <b>{d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</b>
    </span>
  );
}

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const settings = useSettings();
  const status = useLiveStatus();
  const navigate = useNavigate();
  const location = useLocation();
  if (!user) return null;
  const home = homeFor(user.role);
  const homeItem = HOME[home] ?? { label: "Ana sayfa", icon: ChartLineUp };
  const HomeIcon = homeItem.icon;
  const timers = settings?.timers;
  const night = NIGHT_ROUTES.includes(location.pathname);
  const camera = canAccess(user.role, CAMERA_ROLES);

  return (
    <div className={clsx("app", night && "tone-night")}>
      <a className="skip-link" href="#icerik">İçeriğe geç</a>
      <aside className="rail" aria-label="Kolla">
        <div className="rail-brand">
          <Wordmark sub={settings?.school_name ?? "Okul güvenliği"} live={status === "open"} />
        </div>

        <nav className="rail-nav" aria-label="Ana gezinme">
          <NavLink to={home}>
            <HomeIcon size={18} weight="bold" aria-hidden="true" />
            <span>{homeItem.label}</span>
          </NavLink>
          {camera && (
            <NavLink to="/kamera">
              <VideoCamera size={18} weight="bold" aria-hidden="true" />
              <span>Kamera</span>
            </NavLink>
          )}
          {camera && (
            <a href="/112" target="_blank" rel="noreferrer">
              <Siren size={18} weight="bold" aria-hidden="true" />
              <span>112 konsolu</span>
              <ArrowUpRight size={13} weight="bold" className="rail-ext" aria-label="yeni sekmede açılır" />
            </a>
          )}
        </nav>

        {timers && (
          <section className="rail-timers" aria-label="Geçerli müdahale süreleri">
            <h2>Müdahale süreleri</h2>
            <dl>
              <div><dt><i className="dot dot-critical" />Kritik</dt><dd>{formatDuration(timers.critical_claim_s)}</dd></div>
              <div><dt><i className="dot dot-medium" />Nöbetçi öğr.</dt><dd>{formatDuration(timers.duty_claim_s)}</dd></div>
              <div><dt><i className="dot dot-low" />Müdür yrd.</dt><dd>{formatDuration(timers.vp_claim_s)}</dd></div>
              <div><dt><i className="dot dot-review" />Müdür</dt><dd>{formatDuration(timers.principal_claim_s)}</dd></div>
            </dl>
            <p>Ön filtre · <b>{settings?.detector}</b></p>
          </section>
        )}

        <div className="rail-foot">
          <Tip label="Panel canlı bağlantıyla güncellenir">
            <span tabIndex={0}><LiveDot status={status} /></span>
          </Tip>
          <div className="rail-user">
            <NavLink to="/hesap" className="avatar" title="Hesap ve parola">{initials(user.full_name)}</NavLink>
            <div className="rail-user-meta">
              <NavLink to="/hesap"><strong>{user.full_name}</strong></NavLink>
              <span>{ROLE_LABEL[user.role]}</span>
            </div>
            <Tip label="Çıkış yap">
              <button
                type="button"
                className="icon-btn"
                aria-label="Çıkış yap"
                onClick={() => {
                  logout();
                  navigate("/giris");
                }}
              >
                <SignOut size={18} weight="bold" />
              </button>
            </Tip>
          </div>
        </div>
      </aside>

      <div className="stage">
        <div className="stage-bar">
          <span className="stage-school">{settings?.school_name}</span>
          <Clock />
        </div>
        {settings && !settings.llm_configured && (
          <div className="alert alert-warn banner" role="alert">
            <Warning size={18} weight="bold" aria-hidden="true" />
            <span>
              Görüntü modeli yapılandırılmamış (LLM anahtarı yok). Agent çalışamaz; tetiklenen olaylar “manuel inceleme”
              olarak yönetime düşer.
            </span>
          </div>
        )}
        <motion.main
          key={location.pathname}
          id="icerik"
          className="main"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: [0.2, 0.7, 0.2, 1] }}
        >
          {children}
        </motion.main>
      </div>
    </div>
  );
}
