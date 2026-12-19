import { Navigate } from "react-router-dom";
import { api } from "../api";
import { useAuth } from "../auth";
import { CAMERA_ROLES, canAccess, homeFor } from "../lib/roles";
import { Empty, ErrorBox, Field, Spinner } from "../components/ui";
import { useLoad } from "../hooks";
import { LiveProvider, useLiveEvent, useLiveStatus } from "../live";
import { formatTime, personName, yesNo } from "../lib/format";
import type { EmergencyPackage } from "../types";

function isPackage(v: unknown): v is EmergencyPackage {
  return !!v && typeof v === "object" && "payload" in v && "incident_id" in v;
}

function Console() {
  const { data, loading, error, reload, setData } = useLoad(() => api.packages(), []);
  const status = useLiveStatus();

  useLiveEvent(["emergency.package", "emergency.called"], (pkg) => {
    if (!isPackage(pkg)) {
      void reload();
      return;
    }
    setData((prev) => {
      const list = prev ?? [];
      return list.some((p) => p.id === pkg.id) ? list.map((p) => (p.id === pkg.id ? { ...p, ...pkg } : p)) : [pkg, ...list];
    });
  });
  useLiveEvent("__reconnect__", () => void reload());

  const packages = (data ?? []).slice().sort((a, b) => (a.sent_at < b.sent_at ? 1 : -1));

  return (
    <div className="sim">
      <div className="sim-banner" role="status">
        <strong>SİMÜLASYON MODU</strong>
        <span>Bu ekran gerçek 112 Acil Çağrı Merkezi değildir. Hiçbir gerçek ihbar veya arama yapılmaz.</span>
      </div>
      <header className="sim-head">
        <h1>112 Acil Çağrı Konsolu</h1>
        <span className={`live live-${status}`}>
          <span className="live-dot" aria-hidden="true" />
          {status === "open" ? "Canlı" : status === "connecting" ? "Bağlanıyor" : "Bağlantı koptu"}
        </span>
      </header>
      <main className="sim-main" aria-live="polite">
        {loading && !data && <Spinner label="Paketler yükleniyor…" />}
        {error && <ErrorBox message={error} onRetry={reload} />}
        {data && packages.length === 0 && (
          <Empty title="Bekleyen acil durum paketi yok" hint="Kritik bir olay tespit edildiğinde paket burada belirir." />
        )}
        {packages.map((p) => {
          const img = p.evidence_url ?? p.payload.evidence_url;
          return (
            <article key={p.id} className={p.called_at ? "pkg pkg-called" : "pkg"}>
              <header className="pkg-head">
                <div>
                  <span className="badge sev-critical">Acil durum paketi</span>
                  <span className="muted"> #{p.id} · olay #{p.incident_id} · sürüm {p.version}</span>
                </div>
                {p.called_at ? (
                  <span className="called">Arandı — {personName(p.called_by)}, {formatTime(p.called_at)}</span>
                ) : (
                  <span className="badge st-open">Çağrı bekleniyor</span>
                )}
              </header>
              <h2>{p.payload.threat_type}</h2>
              <div className="pkg-body">
                <dl className="fields">
                  <Field label="Okul">{p.payload.school_name}</Field>
                  <Field label="Açık adres">{p.payload.address}</Field>
                  <Field label="Bina içi konum">{p.payload.location}</Field>
                  <Field label="Tehdit türü">{p.payload.threat_type}</Field>
                  <Field label="Kişi sayısı">{p.payload.people_count ?? "Bilinmiyor"}</Field>
                  <Field label="Yaralanma">{yesNo(p.payload.injury)}</Field>
                  <Field label="Zaman">{p.payload.time}</Field>
                  <Field label="İletişim">
                    {p.payload.contact_name || "—"}{p.payload.contact_phone ? `, ${p.payload.contact_phone}` : ""}
                  </Field>
                  <Field label="Paket gönderimi">{formatTime(p.sent_at)}</Field>
                </dl>
                <div className="pkg-evidence">
                  {img ? (
                    <img src={img} alt="Yüzleri bulanıklaştırılmış kanıt karesi" />
                  ) : (
                    <div className="evidence evidence-missing">Kanıt karesi yok</div>
                  )}
                </div>
              </div>
              <div className="pkg-updates">
                <h3>Güncellemeler</h3>
                {p.payload.updates?.length ? (
                  <ul>{p.payload.updates.map((u, i) => <li key={i}>{u}</li>)}</ul>
                ) : (
                  <p className="muted">Güncelleme yok.</p>
                )}
              </div>
            </article>
          );
        })}
      </main>
    </div>
  );
}

/** Konsol olay ayrıntısı gösterdiği için yalnızca giriş yapmış saha personeline açıktır. */
export default function Sim112Page() {
  const { user, token, loading } = useAuth();
  if (loading) return <Spinner label="Oturum denetleniyor…" full />;
  if (!user || !token) return <Navigate to="/giris" replace state={{ from: "/112" }} />;
  if (!canAccess(user.role, CAMERA_ROLES)) return <Navigate to={homeFor(user.role)} replace />;
  return (
    <LiveProvider token={token}>
      <Console />
    </LiveProvider>
  );
}
