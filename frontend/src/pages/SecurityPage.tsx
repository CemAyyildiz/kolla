import { CriticalOverlay } from "../components/CriticalOverlay";
import { IncidentCard, isActive } from "../components/IncidentCard";
import { Card, Empty, ErrorBox, Spinner } from "../components/ui";
import { useIncidents } from "../hooks";

export default function SecurityPage() {
  const { incidents, loading, error, reload, upsert } = useIncidents();
  const active = incidents.filter(isActive);
  const critical = active.filter((i) => i.severity === "critical");
  const info = active.filter((i) => i.severity !== "critical");
  const recent = incidents.filter((i) => !isActive(i)).slice(0, 8);

  return (
    <>
      <CriticalOverlay incidents={incidents} onChange={upsert} onReload={reload} />
      <div className="page-head">
        <h1>Güvenlik ekranı</h1>
        <p className="muted">Kritik olayda sesli alarm ve tam ekran uyarı açılır. Orta seviye olaylar bilgi amaçlıdır.</p>
      </div>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {loading && !incidents.length ? (
        <Spinner />
      ) : (
        <div className="grid grid-2">
          <Card title={`Kritik olaylar (${critical.length})`}>
            {critical.length === 0 ? (
              <Empty title="Açık kritik olay yok" hint="Yeni bir kritik olay geldiğinde bu ekran alarm verir." />
            ) : (
              <div className="stack" aria-live="polite">
                {critical.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} />)}
              </div>
            )}
          </Card>
          <Card title={`Bilgi: diğer açık olaylar (${info.length})`}>
            {info.length === 0 ? (
              <Empty title="Açık olay yok" />
            ) : (
              <div className="stack">
                {info.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} compact />)}
              </div>
            )}
          </Card>
          <Card title="Son kapanan olaylar" className="span-2">
            {recent.length === 0 ? (
              <Empty title="Henüz kapanan olay yok" />
            ) : (
              <div className="stack">
                {recent.map((i) => (
                  <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} compact showEvidence={false} />
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </>
  );
}
