import { Button, Card, Empty, ErrorBox, Spinner } from "../components/ui";
import { api } from "../api";
import { useLoad } from "../hooks";
import { LEVEL_LABEL, formatDateTime, formatDuration } from "../lib/format";
import type { EscalationLevel } from "../types";

export default function DistrictPage() {
  const { data, loading, error, reload } = useLoad(() => api.districtReport(), []);
  const schools = data?.schools ?? [];

  return (
    <>
      <div className="page-head">
        <h1>İlçe raporu</h1>
        <p className="muted">Bu ekranda yalnızca sayılar ve ihlal kayıtları bulunur; görüntü gösterilmez.</p>
        <Button size="small" onClick={() => void reload()} busy={loading && !!data}>Yenile</Button>
      </div>
      {loading && !data && <Spinner />}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {data && schools.length === 0 && <Empty title="Raporlanacak okul yok" />}
      <div className="stack">
        {schools.map((s) => (
          <Card key={s.name} title={s.name}>
            <div className="stats">
              <div className="stat"><span>Olay sayısı</span><b>{s.incidents}</b></div>
              <div className="stat"><span>Ortalama müdahale süresi</span><b>{formatDuration(s.avg_response_s)}</b></div>
              <div className={`stat ${s.violations.length ? "stat-alert" : ""}`}><span>İhlal kaydı</span><b>{s.violations.length}</b></div>
            </div>
            {s.violations.length === 0 ? (
              <Empty title="İhlal kaydı yok" hint="Tüm olaylar süresi içinde üstlenilmiş." />
            ) : (
              <div className="table-wrap">
                <table>
                  <caption>Süresi içinde üstlenilmeyen adımlar</caption>
                  <thead>
                    <tr><th>Olay</th><th>Zincir adımı</th><th>Sorumlu</th><th>Süre sınırı</th><th>Geçen süre</th><th>Zaman</th></tr>
                  </thead>
                  <tbody>
                    {s.violations.map((v, i) => (
                      <tr key={`${v.incident_id}-${v.level}-${i}`}>
                        <td>#{v.incident_id}</td>
                        <td>{LEVEL_LABEL[v.level as EscalationLevel] ?? v.level}</td>
                        <td>{v.person || "—"}</td>
                        <td>{formatDuration(v.deadline_s)}</td>
                        <td>{formatDuration(v.elapsed_s)}</td>
                        <td>{formatDateTime(v.at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        ))}
      </div>
    </>
  );
}
