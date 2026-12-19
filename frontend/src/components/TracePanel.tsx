import { useMemo } from "react";
import { api } from "../api";
import { useLoad } from "../hooks";
import { useLiveEvent } from "../live";
import { formatTime, pretty } from "../lib/format";
import type { Incident, TraceStep } from "../types";
import { FlowArrow } from "@phosphor-icons/react";
import { Empty, ErrorBox, Spinner } from "./ui";

const AGENT_LABEL: Record<string, string> = {
  incident: "Olay agent'ı",
  oversight: "Denetim agent'ı",
  pattern: "Örüntü agent'ı",
};
const KIND_LABEL: Record<string, string> = {
  start: "Başlangıç",
  tool_call: "Araç çağrısı",
  tool_result: "Araç sonucu",
  decision: "Karar",
  error: "Hata",
};

function isStep(v: unknown): v is TraceStep {
  return !!v && typeof v === "object" && "run_id" in v && "kind" in v;
}

function isSuppressed(steps: TraceStep[], incident?: Incident): boolean {
  if (incident?.severity === "suppressed") return true;
  return steps.some((s) => s.kind === "decision" && /suppress|bastır/i.test(pretty(s.content)));
}

/** Agent'ların çağırdığı araçları ve gerekçelerini çalışma bazında canlı gösterir. */
export function TracePanel({ incidents }: { incidents: Incident[] }) {
  const { data, loading, error, reload, setData } = useLoad<TraceStep[]>(() => api.traceRecent(300), []);

  useLiveEvent("trace.step", (step) => {
    if (!isStep(step)) return;
    setData((prev) => {
      const list = prev ?? [];
      if (list.some((s) => s.id === step.id)) return list;
      return [...list, step].slice(-600);
    });
  });
  useLiveEvent("__reconnect__", () => void reload());

  const runs = useMemo(() => {
    const map = new Map<string, TraceStep[]>();
    (data ?? []).forEach((s) => {
      const arr = map.get(s.run_id) ?? [];
      arr.push(s);
      map.set(s.run_id, arr);
    });
    return Array.from(map.entries())
      .map(([runId, steps]) => ({ runId, steps: steps.sort((a, b) => a.seq - b.seq) }))
      .sort((a, b) => (a.steps[0].at < b.steps[0].at ? 1 : -1));
  }, [data]);

  if (loading && !data) return <Spinner label="Karar izi yükleniyor…" />;
  if (error && !data) return <ErrorBox message={error} onRetry={reload} />;
  if (runs.length === 0)
    return <Empty icon={<FlowArrow size={28} />} title="Henüz agent çalışması yok" hint="Kamera bir kareyi şüpheli bulduğunda adımlar burada canlı akar." />;

  return (
    <div className="trace" aria-live="polite">
      {runs.map(({ runId, steps }, idx) => {
        const first = steps[0];
        const incident = incidents.find((i) => i.id === steps.find((s) => s.incident_id)?.incident_id);
        const suppressed = isSuppressed(steps, incident);
        const failed = steps.some((s) => s.kind === "error");
        return (
          <details key={runId} className="trace-run" open={idx < 2}>
            <summary>
              <span className={`badge agent-${first.agent}`}>{AGENT_LABEL[first.agent] ?? first.agent}</span>
              <span className="trace-time">{formatTime(first.at)}</span>
              {incident && <span className="muted">Olay #{String(incident.id).padStart(4, "0")}</span>}
              <span className="trace-count">{steps.length} adım</span>
              {suppressed && <span className="badge sev-suppressed">tehdit bastırıldı</span>}
              {failed && <span className="badge sev-review">hata</span>}
            </summary>
            <ol className="trace-steps">
              {steps.map((s) => (
                <li key={s.id} className={`trace-step trace-${s.kind}`}>
                  <div className="trace-step-head">
                    <span className="trace-kind">{KIND_LABEL[s.kind] ?? s.kind}</span>
                    {s.name && <code className="trace-tool">{s.name}</code>}
                    <span className="trace-at">{formatTime(s.at)}</span>
                  </div>
                  {pretty(s.content) && <pre>{pretty(s.content)}</pre>}
                </li>
              ))}
            </ol>
          </details>
        );
      })}
    </div>
  );
}
