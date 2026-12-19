import { api } from "../api";
import { useLoad } from "../hooks";
import type { Incident } from "../types";
import { MapLegend, SchoolMap, marksFromIncidents } from "./SchoolMap";
import { Card, Stat } from "./ui";

/** Açık olayları okul planı üzerinde gösterir; bir bölgeye tıklamak ilgili olay kartına götürür. */
export function LiveMapCard({ incidents }: { incidents: Incident[] }) {
  const cameras = useLoad(() => api.cameras(), []);
  const marks = marksFromIncidents(incidents);
  const open = marks.filter((m) => !m.claimed).length;
  const zones = new Set(marks.map((m) => m.location)).size;

  const jump = (id: number) => {
    const el = document.getElementById(`olay-${id}`);
    if (!el) return;
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    el.classList.remove("incident-flash");
    void el.offsetWidth;
    el.classList.add("incident-flash");
  };

  return (
    <Card title="Okul haritası · canlı" className="map-card span-2" actions={<MapLegend />} tone={marks.some((m) => m.severity === "critical" && !m.claimed) ? "alert" : undefined}>
      <div className="map-layout">
        <SchoolMap
          marks={marks}
          cameraLocations={cameras.data ? cameras.data.map((c) => c.location.name) : undefined}
          onSelect={jump}
        />
        <div className="map-side">
          <Stat small label="Olay olan bölge" value={zones} alert={zones > 0} />
          <Stat small label="Yanıt bekleyen" value={open} alert={open > 0} />
          <Stat small label="Kamera" value={cameras.data?.length ?? null} />
        </div>
      </div>
    </Card>
  );
}
