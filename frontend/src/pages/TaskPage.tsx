import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import clsx from "clsx";
import { CheckCircle, MapPin, Warning } from "@phosphor-icons/react";
import { LogoMark } from "../components/Brand";
import { Button, ErrorBox, SeverityBadge, Spinner, StatusBadge } from "../components/ui";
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

  // Bağlantıyı açmak "gördüm, gidiyorum" demektir: öğretmen düğmeyle uğraşmaz, olaya gider.
  // Yalnızca tarayıcıda çalışır; WhatsApp'ın bağlantı önizlemesi bunu tetikleyemez.
  const acknowledged = useRef(false);
  useEffect(() => {
    if (!data?.can_claim || acknowledged.current) return;
    acknowledged.current = true;
    api.taskClaim(token).then(setData).catch(() => void reload());
  }, [data?.can_claim, token, setData, reload]);

  if (loading && !data) return <div className="task"><Spinner full /></div>;
  if (error && !data)
    return (
      <div className="task">
        <header className="task-head"><span className="task-brand"><LogoMark size={20} /> kolla</span></header>
        <main>
        <h1>Bağlantı açılamadı</h1>
        <ErrorBox message={error === "Kayıt bulunamadı." ? "Bu görev bağlantısı geçersiz veya süresi dolmuş." : error} onRetry={reload} />
        </main>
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

  const done = inc.status === "resolved" || inc.status === "closed";

  return (
    <div className={clsx("task", `task-${inc.severity}`, done && "task-done")}>
      <header className="task-head">
        <span className="task-brand"><LogoMark size={20} /> kolla</span>
        <span className="task-who">Görev · {data.teacher_name}</span>
      </header>
      <main aria-live="polite">
        <div className="incident-tags">
          <SeverityBadge severity={inc.severity} />
          <StatusBadge status={inc.status} />
          <span className="incident-id">{formatTime(inc.created_at)}</span>
        </div>
        <p className="task-threat">{inc.threat_type || "Olay"}</p>
        <h1><MapPin size={30} weight="fill" aria-hidden="true" />{inc.location?.name ?? "Konum bilinmiyor"}</h1>
        {inc.location?.detail && <p className="task-loc">{inc.location.detail}</p>}
        {inc.summary && <p className="task-summary">{inc.summary}</p>}
        {critical && (
          <p className="alert alert-error" role="alert">
            <Warning size={20} weight="fill" aria-hidden="true" />
            <span>Olay yerine gitmeyin. Öğrencileri uzaklaştırın; güvenlik ve yönetim bilgilendirildi.</span>
          </p>
        )}
        {inc.has_evidence && !imgFailed && (
          <div className="viewfinder">
            <img
              className="evidence"
              src={api.taskEvidenceUrl(token)}
              alt="Yüzleri bulanıklaştırılmış olay karesi"
              onError={() => setImgFailed(true)}
            />
          </div>
        )}
        {inc.claimed_by && !done && (
          <p className="task-note" role="status">
            <CheckCircle size={20} weight="fill" aria-hidden="true" />
            <span>
              Gördüğünüz yönetime bildirildi ({formatTime(inc.claimed_at)}). Olay yerine gidin; bir şeye basmanız
              gerekmez. Kavga kamerada görünmez olunca olay kendiliğinden kapanır.
            </span>
          </p>
        )}
        {done ? (
          <p className="task-note" role="status">
            <CheckCircle size={20} weight="fill" aria-hidden="true" />
            <span>Bu olay kapandı. Teşekkürler.</span>
          </p>
        ) : null}
        {!data.can_claim && !data.can_resolve && inc.status === "open" && (
          <p className="alert alert-warn">Bu olay başka birine yükseltildi; sizden işlem beklenmiyor.</p>
        )}
        {(error || actError) && <ErrorBox message={actError ?? error ?? ""} onRetry={actError ? clearError : reload} />}
      </main>
      <footer className="task-actions">
        <Button
          variant="ink" size="large" disabled={!data.can_resolve} busy={busy === "resolve"}
          onClick={() => act("resolve", () => api.taskResolve(token))}
        >
          Olay bitti, şimdi kapat
        </Button>
      </footer>
    </div>
  );
}
