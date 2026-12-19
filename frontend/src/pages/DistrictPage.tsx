import { ArrowsClockwise, Buildings, SealCheck } from "@phosphor-icons/react";
import { Button, Card, Empty, ErrorBox, PageHead, Spinner, Stat } from "../components/ui";
import { api } from "../api";
import { useLoad } from "../hooks";
import { LEVEL_LABEL, formatDateTime, formatDuration } from "../lib/format";
import type { EscalationLevel } from "../types";

export default function DistrictPage() {
  const { data, loading, error, reload } = useLoad(() => api.districtReport(), []);
  const schools = data?.schools ?? [];

  return (
    <>
      <PageHead
        index="01"
        eyebrow="İlçe millî eğitim"
        title="Müdahale raporu"
        lead="Bu ekranda yalnızca sayılar ve ihlal kayıtları bulunur; görüntü gösterilmez."
      >
        <Button size="small" variant="ghost" icon={<ArrowsClockwise size={14} weight="bold" />} onClick={() => void reload()} busy={loading && !!data}>
          Yenile
        </Button>
      </PageHead>
      {loading && !data && <Spinner />}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {data && schools.length === 0 && <Empty icon={<Buildings size={28} />} title="Raporlanacak okul yok" />}
      <div className="stack">
        {schools.map((s) => (
          <Card key={s.name} title={s.name}>
            <div className="stats stats-lg">
              <Stat label="Olay sayısı" value={s.incidents} />
              <Stat label="Ortalama müdahale süresi" value={formatDuration(s.avg_response_s)} />
              <Stat label="İhlal kaydı" value={s.violations.length} alert={s.violations.length > 0} />
            </div>
            {s.violations.length === 0 ? (
              <Empty icon={<SealCheck size={28} />} title="İhlal kaydı yok" hint="Tüm olaylar süresi içinde üstlenilmiş." />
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
                        <td className="num">#{String(v.incident_id).padStart(4, "0")}</td>
                        <td>{LEVEL_LABEL[v.level as EscalationLevel] ?? v.level}</td>
                        <td>{v.person || "—"}</td>
                        <td className="num">{formatDuration(v.deadline_s)}</td>
                        <td className="num num-alert">{formatDuration(v.elapsed_s)}</td>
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
