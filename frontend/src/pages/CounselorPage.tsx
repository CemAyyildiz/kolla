import { useEffect, useState } from "react";
import { api } from "../api";
import { Button, Card, Empty, ErrorBox, Spinner } from "../components/ui";
import { useAction, useLoad } from "../hooks";
import { useLiveEvent } from "../live";
import { formatDateTime, pretty } from "../lib/format";
import type { CaseFile } from "../types";

const STATUS: Record<CaseFile["status"], string> = { open: "Değerlendirme bekliyor", valid: "Geçerli", unfounded: "Asılsız" };

function clusterRows(clusters: unknown): Record<string, unknown>[] {
  return Array.isArray(clusters) ? clusters.filter((c): c is Record<string, unknown> => !!c && typeof c === "object") : [];
}
const str = (v: unknown) => (v && typeof v === "object" && "name" in v ? String((v as { name: unknown }).name) : pretty(v));

export default function CounselorPage() {
  const files = useLoad(() => api.caseFiles(), []);
  const report = useLoad(() => api.counselorReport(), []);
  const [selected, setSelected] = useState<number | null>(null);
  const detail = useLoad<CaseFile | null>(() => (selected === null ? Promise.resolve(null) : api.caseFile(selected)), [selected]);
  const { busy, error, run, clearError } = useAction();
  const [scanMsg, setScanMsg] = useState<string | null>(null);

  useLiveEvent(["casefile.updated", "__reconnect__"], () => {
    void files.reload();
    if (selected !== null) void detail.reload();
  });

  useEffect(() => {
    if (selected === null && files.data?.length) setSelected(files.data[0].id);
  }, [files.data, selected]);

  const decide = async (verdict: "valid" | "unfounded") => {
    if (selected === null) return;
    const res = await run(verdict, () => api.verdict(selected, verdict));
    if (res) {
      detail.setData(res);
      void files.reload();
    }
  };

  const current = detail.data;
  const clusters = clusterRows(report.data?.clusters);

  return (
    <>
      <div className="page-head">
        <h1>Rehberlik</h1>
        <p className="muted">
          Dosyalar kişiye değil, yer ve saat dilimine göre tutulur. Sistem “olası zorbalık” der; karar sizindir ve
          verdiğiniz karar o konumun eşiğini ayarlar.
        </p>
      </div>
      {error && <ErrorBox message={error} onRetry={clearError} />}
      <div className="grid grid-sidebar">
        <Card
          title="Vaka dosyaları"
          actions={
            <Button
              size="small"
              busy={busy === "scan"}
              onClick={async () => {
                setScanMsg(null);
                const res = await run("scan", () => api.counselorScan());
                if (res) {
                  setScanMsg(res.case_files_opened > 0 ? `${res.case_files_opened} yeni dosya açıldı.` : "Yeni örüntü bulunamadı.");
                  void files.reload();
                }
              }}
            >
              Örüntüleri tara
            </Button>
          }
        >
          {scanMsg && <p className="ok" role="status">{scanMsg}</p>}
          {files.loading && !files.data && <Spinner />}
          {files.error && <ErrorBox message={files.error} onRetry={files.reload} />}
          {files.data && files.data.length === 0 && (
            <Empty title="Vaka dosyası yok" hint="Aynı yer ve saat diliminde tekrarlar eşiği aşınca dosya açılır." />
          )}
          <ul className="list">
            {(files.data ?? []).map((f) => (
              <li key={f.id}>
                <button
                  type="button"
                  className={selected === f.id ? "list-item list-item-active" : "list-item"}
                  aria-current={selected === f.id}
                  onClick={() => setSelected(f.id)}
                >
                  <strong>{f.location.name}</strong>
                  <span>{f.time_slot}</span>
                  <span className={`badge cf-${f.status}`}>{STATUS[f.status]}</span>
                  <span className="muted">{f.observations?.length ?? 0} gözlem · {formatDateTime(f.created_at)}</span>
                </button>
              </li>
            ))}
          </ul>
        </Card>

        <div className="stack">
          <Card title={current ? `Dosya #${current.id}: ${current.location.name}, ${current.time_slot}` : "Dosya ayrıntısı"}>
            {selected === null && <Empty title="Dosya seçin" />}
            {selected !== null && detail.loading && !current && <Spinner />}
            {detail.error && <ErrorBox message={detail.error} onRetry={detail.reload} />}
            {current && (
              <>
                <p><span className={`badge cf-${current.status}`}>{STATUS[current.status]}</span></p>
                {current.summary && <p>{current.summary}</p>}
                {current.suggestion && (
                  <p className="suggestion"><strong>Önleyici adım önerisi:</strong> {current.suggestion}</p>
                )}
                <h3>Zaman çizelgesi</h3>
                {current.observations.length === 0 ? (
                  <Empty title="Gözlem yok" />
                ) : (
                  <ol className="timeline">
                    {current.observations.map((o) => (
                      <li key={o.id}>
                        <time>{formatDateTime(o.at)}</time>
                        <strong>{o.kind}</strong>
                        <p>{o.description}</p>
                      </li>
                    ))}
                  </ol>
                )}
                <div className="card-foot row">
                  <Button variant="primary" busy={busy === "valid"} disabled={current.status === "valid"} onClick={() => decide("valid")}>
                    Geçerli
                  </Button>
                  <Button busy={busy === "unfounded"} disabled={current.status === "unfounded"} onClick={() => decide("unfounded")}>
                    Asılsız
                  </Button>
                  <span className="muted">“Asılsız” bu konumun eşiğini yükseltir, “Geçerli” düşürür.</span>
                </div>
              </>
            )}
          </Card>

          <Card
            title="Haftalık önleyici rapor"
            actions={
              <Button
                size="small" variant="primary" busy={busy === "report"}
                onClick={async () => {
                  const res = await run("report", () => api.generateCounselorReport());
                  if (res) report.setData(res);
                }}
              >
                Örüntü agent'ı ile üret
              </Button>
            }
          >
            {report.loading && !report.data && <Spinner />}
            {report.error && <ErrorBox message={report.error} onRetry={report.reload} />}
            {report.data && (
              <>
                {report.data.text ? (
                  <>
                    <p className="muted">Üretildi: {formatDateTime(report.data.generated_at)}</p>
                    <p className="report-text">{report.data.text}</p>
                  </>
                ) : (
                  <Empty title="Rapor henüz üretilmedi" hint="Üretmek için yukarıdaki düğmeyi kullanın." />
                )}
                {clusters.length > 0 && (
                  <div className="table-wrap">
                    <table>
                      <caption>Gerginliğin kümelendiği yer ve saatler</caption>
                      <thead><tr><th>Konum</th><th>Saat dilimi</th><th>Gözlem</th></tr></thead>
                      <tbody>
                        {clusters.map((c, i) => (
                          <tr key={i}>
                            <td>{str(c.location)}</td>
                            <td>{str(c.time_slot)}</td>
                            <td>{str(c.count)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </>
            )}
          </Card>
        </div>
      </div>
    </>
  );
}
