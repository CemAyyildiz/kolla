import { useState } from "react";
import { CriticalOverlay } from "../components/CriticalOverlay";
import { IncidentCard, isActive } from "../components/IncidentCard";
import { DutyShiftsPanel, HeatmapPanel, StaffPanel, WeeklyReportPanel } from "../components/ManagementPanels";
import { TracePanel } from "../components/TracePanel";
import { Card, Empty, ErrorBox, Spinner } from "../components/ui";
import { useIncidents } from "../hooks";

const TABS = [
  ["olaylar", "Olaylar"],
  ["iz", "Agent karar izi"],
  ["rapor", "Rapor ve harita"],
  ["nobet", "Nöbet ve personel"],
] as const;
type Tab = (typeof TABS)[number][0];

export default function ManagementPage() {
  const { incidents, loading, error, reload, upsert } = useIncidents();
  const [tab, setTab] = useState<Tab>("olaylar");
  const active = incidents.filter(isActive);
  const feed = incidents.filter((i) => !isActive(i)).slice(0, 30);

  return (
    <>
      <CriticalOverlay incidents={incidents} onChange={upsert} onReload={reload} />
      <div className="page-head">
        <h1>Yönetim paneli</h1>
        <div className="tabs" role="tablist" aria-label="Yönetim bölümleri">
          {TABS.map(([key, label]) => (
            <button
              key={key} type="button" role="tab" id={`tab-${key}`} aria-selected={tab === key} aria-controls={`panel-${key}`}
              className={tab === key ? "tab tab-active" : "tab"} onClick={() => setTab(key)}
            >
              {label}
              {key === "olaylar" && active.length > 0 && <span className="tab-count">{active.length}</span>}
            </button>
          ))}
        </div>
      </div>
      {error && <ErrorBox message={error} onRetry={reload} />}

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === "olaylar" && (
          <div className="grid grid-2">
            <Card title={`Açık olaylar (${active.length})`}>
              {loading && !incidents.length ? (
                <Spinner />
              ) : active.length === 0 ? (
                <Empty title="Açık olay yok" hint="Yeni olaylar burada canlı görünür." />
              ) : (
                <div className="stack" aria-live="polite">
                  {active.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} />)}
                </div>
              )}
            </Card>
            <Card title="Canlı akış: kapanan, bastırılan ve yanıtsız olaylar">
              {feed.length === 0 ? (
                <Empty title="Henüz kayıt yok" />
              ) : (
                <div className="stack">
                  {feed.map((i) => <IncidentCard key={i.id} incident={i} onChange={upsert} onReload={reload} compact />)}
                </div>
              )}
            </Card>
          </div>
        )}
        {tab === "iz" && (
          <Card title="Agent karar izi">
            <p className="muted">Her çalışmada agent'ın çağırdığı araçlar, dönen sonuçlar ve verdiği karar sırasıyla görünür.</p>
            <TracePanel incidents={incidents} />
          </Card>
        )}
        {tab === "rapor" && (
          <div className="grid grid-2">
            <WeeklyReportPanel />
            <HeatmapPanel />
          </div>
        )}
        {tab === "nobet" && (
          <div className="grid grid-2">
            <DutyShiftsPanel />
            <StaffPanel />
          </div>
        )}
      </div>
    </>
  );
}
