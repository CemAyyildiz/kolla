import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import { Button, Countdown, ErrorBox, SeverityBadge, Spinner, StatusBadge } from "../components/ui";
import { useAction, useLoad } from "../hooks";
import { formatTime } from "../lib/format";

export default function TaskPage() {
  const { token = "" } = useParams();
  const { data, loading, error, reload, setData } = useLoad(() => api.task(token), [token]);
  const { busy, error: actError, run, clearError } = useAction();
  const [imgFailed, setImgFailed] = useState(false);

  useEffect(() => {
    const t = setInterval(() => void reload(), 5000);
    return () => clearInterval(t);
  }, [reload]);

  if (loading && !data) return <div className="task"><Spinner full /></div>;
  if (error && !data)
    return (
      <div className="task">
        <h1>Nöbetçi</h1>
        <ErrorBox message={error === "Kayıt bulunamadı." ? "Bu görev bağlantısı geçersiz veya süresi dolmuş." : error} onRetry={reload} />
      </div>
    );
  if (!data) return null;
  const inc = data.incident;
  const critical = inc.severity === "critical";

  const act = async (key: string, fn: () => ReturnType<typeof api.task>) => {
    const res = await run(key, fn);
    if (res) setData(res);
    else void reload();
  };

  return (
    <div className="task">
      <header className="task-head">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">N</span>
          <div>
            <strong>Nöbetçi</strong>
            <span className="brand-sub">Görev: {data.teacher_name}</span>
          </div>
        </div>
      </header>
      <main aria-live="polite">
        <div className="incident-tags">
          <SeverityBadge severity={inc.severity} />
          <StatusBadge status={inc.status} />
          <span className="muted">{formatTime(inc.created_at)}</span>
        </div>
        <h1>{inc.location?.name ?? "Konum bilinmiyor"}</h1>
        {inc.location?.detail && <p className="task-loc">{inc.location.detail}</p>}
        <p className="task-threat">{inc.threat_type || "Olay"}</p>
        {inc.summary && <p>{inc.summary}</p>}
        {critical && (
          <p className="alert alert-error" role="alert">
            Olay yerine gitmeyin. Öğrencileri uzaklaştırın; güvenlik ve yönetim bilgilendirildi.
          </p>
        )}
        {inc.status === "open" && inc.deadline_at && (
          <p className="task-timer">Üstlenmek için kalan süre: <Countdown deadline={inc.deadline_at} /></p>
        )}
        {inc.has_evidence && !imgFailed && (
          <img
            className="evidence"
            src={api.taskEvidenceUrl(token)}
            alt="Yüzleri bulanıklaştırılmış olay karesi"
            onError={() => setImgFailed(true)}
          />
        )}
        {inc.claimed_by && (
          <p className="ok" role="status">Üstlenen: {inc.claimed_by.full_name} ({formatTime(inc.claimed_at)})</p>
        )}
        {inc.status === "resolved" || inc.status === "closed" ? (
          <p className="ok" role="status">Bu olay çözüldü. Teşekkürler.</p>
        ) : null}
        {!data.can_claim && !data.can_resolve && inc.status === "open" && (
          <p className="alert alert-warn">Bu olay başka birine yükseltildi; sizden işlem beklenmiyor.</p>
        )}
        {(error || actError) && <ErrorBox message={actError ?? error ?? ""} onRetry={actError ? clearError : reload} />}
      </main>
      <footer className="task-actions">
        <Button
          variant="primary" size="large" disabled={!data.can_claim} busy={busy === "claim"}
          onClick={() => act("claim", () => api.taskClaim(token))}
        >
          İlgileniyorum
        </Button>
        <Button
          size="large" disabled={!data.can_resolve} busy={busy === "resolve"}
          onClick={() => act("resolve", () => api.taskResolve(token))}
        >
          Çözüldü
        </Button>
      </footer>
    </div>
  );
}
