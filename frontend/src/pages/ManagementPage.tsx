import { useState } from "react";
import * as Tabs from "@radix-ui/react-tabs";
import { ChartBar, CheckCircle, FlowArrow, ListBullets, UsersThree } from "@phosphor-icons/react";
import { CriticalOverlay } from "../components/CriticalOverlay";
import { IncidentCard, IncidentList, isActive } from "../components/IncidentCard";
import { DutyShiftsPanel, HeatmapPanel, StaffPanel, WeeklyReportPanel } from "../components/ManagementPanels";
import { LiveMapCard } from "../components/LiveMapCard";
import { TracePanel } from "../components/TracePanel";
import { Card, Empty, ErrorBox, PageHead, Spinner, Stat } from "../components/ui";
import { useIncidents } from "../hooks";

const TABS = [
  ["olaylar", "Olaylar", ListBullets],
  ["iz", "Agent karar izi", FlowArrow],
  ["rapor", "Rapor ve harita", ChartBar],
  ["nobet", "Nöbet ve personel", UsersThree],
] as const;
type Tab = (typeof TABS)[number][0];

export default function ManagementPage() {
  const { incidents, loading, error, reload, upsert } = useIncidents();
  const [tab, setTab] = useState<Tab>("olaylar");
  const active = incidents.filter(isActive);
  const feed = incidents.filter((i) => !isActive(i)).slice(0, 30);
  const critical = active.filter((i) => i.severity === "critical").length;
  const waiting = active.filter((i) => i.status === "open").length;

  return (
    <>
      <CriticalOverlay incidents={incidents} onChange={upsert} onReload={reload} />
      <PageHead index="01" eyebrow="Yönetim" title="Okulun şu anki durumu" lead="Açık olaylar, agent kararları ve müdahale zinciri tek yerde.">
        <div className="head-stats">
          <Stat small label="Açık" value={active.length} />
          <Stat small label="Üstlenilmeyi bekleyen" value={waiting} alert={waiting > 0} />
          <Stat small label="Kritik" value={critical} alert={critical > 0} />
        </div>
      </PageHead>
      {error && <ErrorBox message={error} onRetry={reload} />}

      <Tabs.Root value={tab} onValueChange={(v) => setTab(v as Tab)}>
        <Tabs.List className="tabs" aria-label="Yönetim bölümleri">
          {TABS.map(([key, label, Icon]) => (
            <Tabs.Trigger key={key} value={key} className="tab">
              <Icon size={16} weight="bold" aria-hidden="true" />
              {label}
              {key === "olaylar" && active.length > 0 && <span className="tab-count">{active.length}</span>}
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        <Tabs.Content value="olaylar" className="tab-panel">
          <div className="grid grid-main">
            <LiveMapCard incidents={incidents} />
            <Card title="Açık olaylar" count={active.length} tone={critical ? "alert" : undefined}>
              {loading && !incidents.length ? (
                <Spinner />
              ) : active.length === 0 ? (
                <Empty icon={<CheckCircle size={28} />} title="Açık olay yok" hint="Yeni olaylar burada canlı görünür." />
              ) : (
                <IncidentList>
                  {active.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} />)}
                </IncidentList>
              )}
            </Card>
            <Card title="Canlı akış" count={feed.length}>
              <p className="card-note">Kapanan, bastırılan ve yanıtsız kalan olaylar.</p>
              {feed.length === 0 ? (
                <Empty title="Henüz kayıt yok" />
              ) : (
                <IncidentList>
                  {feed.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} compact />)}
                </IncidentList>
              )}
            </Card>
          </div>
        </Tabs.Content>
        <Tabs.Content value="iz" className="tab-panel">
          <Card title="Agent karar izi">
            <p className="card-note">Her çalışmada agent'ın çağırdığı araçlar, dönen sonuçlar ve verdiği karar sırasıyla görünür.</p>
            <TracePanel incidents={incidents} />
          </Card>
        </Tabs.Content>
        <Tabs.Content value="rapor" className="tab-panel">
          <div className="grid grid-2">
            <WeeklyReportPanel />
            <HeatmapPanel />
          </div>
        </Tabs.Content>
        <Tabs.Content value="nobet" className="tab-panel">
          <div className="grid">
            <DutyShiftsPanel />
            <StaffPanel />
          </div>
        </Tabs.Content>
      </Tabs.Root>
    </>
  );
}
