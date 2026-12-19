import { CheckCircle, ShieldCheck } from "@phosphor-icons/react";
import { CriticalOverlay } from "../components/CriticalOverlay";
import { IncidentCard, IncidentList, isActive } from "../components/IncidentCard";
import { LiveMapCard } from "../components/LiveMapCard";
import { Card, Empty, ErrorBox, PageHead, Spinner, Stat } from "../components/ui";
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
      <PageHead
        index="01"
        eyebrow="Güvenlik"
        title={critical.length ? "Kritik olay var" : "Her şey sakin"}
        lead="Kritik olayda sesli alarm ve tam ekran uyarı açılır. Orta seviye olaylar bilgi amaçlıdır."
      >
        <div className="head-stats">
          <Stat small label="Kritik" value={critical.length} alert={critical.length > 0} />
          <Stat small label="Diğer açık" value={info.length} />
        </div>
      </PageHead>
      {error && <ErrorBox message={error} onRetry={reload} />}
      {loading && !incidents.length ? (
        <Spinner />
      ) : (
        <div className="grid grid-main">
          <LiveMapCard incidents={incidents} />
          <Card title="Kritik olaylar" count={critical.length} tone={critical.length ? "alert" : undefined}>
            {critical.length === 0 ? (
              <Empty
                icon={<ShieldCheck size={32} />}
                title="Açık kritik olay yok"
                hint="Yeni bir kritik olay geldiğinde bu ekran alarm verir."
              />
            ) : (
              <IncidentList>
                {critical.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} />)}
              </IncidentList>
            )}
          </Card>
          <Card title="Bilgi · diğer açık olaylar" count={info.length}>
            {info.length === 0 ? (
              <Empty icon={<CheckCircle size={28} />} title="Açık olay yok" />
            ) : (
              <IncidentList>
                {info.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} compact />)}
              </IncidentList>
            )}
          </Card>
          <Card title="Son kapanan olaylar" className="span-2" count={recent.length}>
            {recent.length === 0 ? (
              <Empty title="Henüz kapanan olay yok" />
            ) : (
              <div className="grid grid-feed">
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
