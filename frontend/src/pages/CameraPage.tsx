import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, api, errorMessage } from "../api";
import { toast } from "sonner";
import { Play, Stop, UploadSimple } from "@phosphor-icons/react";
import { Button, Card, Empty, ErrorBox, LiveDot, PageHead, Spinner, Stat } from "../components/ui";
import { useAction, useLoad } from "../hooks";
import { pretty } from "../lib/format";
import type { FrameResult } from "../types";

const FRAME_INTERVAL_MS = 200;
const FRAME_WIDTH = 640;

function signalList(signals: unknown): string[] {
  if (!signals) return [];
  if (Array.isArray(signals)) return signals.map((s) => (typeof s === "string" ? s : pretty(s)));
  if (typeof signals === "object") {
    return Object.entries(signals as Record<string, unknown>)
      .filter(([, v]) => v !== null && v !== false && !(Array.isArray(v) && v.length === 0))
      .map(([k, v]) => `${k}: ${typeof v === "number" ? Number(v.toFixed(3)) : Array.isArray(v) ? v.map((x) => (typeof x === "string" ? x : pretty(x))).join(", ") : pretty(v)}`);
  }
  return [String(signals)];
}

export default function CameraPage() {
  const cameras = useLoad(() => api.cameras(), []);
  const [cameraId, setCameraId] = useState<number | null>(null);
  const [running, setRunning] = useState(false);
  const [camError, setCamError] = useState<string | null>(null);
  const [sendError, setSendError] = useState<string | null>(null);
  const [result, setResult] = useState<FrameResult | null>(null);
  const [sent, setSent] = useState(0);
  const [lastTrigger, setLastTrigger] = useState<number | null>(null);
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const upload = useAction();
  const [file, setFile] = useState<File | null>(null);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);

  useEffect(() => {
    if (cameraId === null && cameras.data?.length) setCameraId(cameras.data[0].id);
  }, [cameras.data, cameraId]);

  const stop = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setRunning(false);
  }, []);

  useEffect(() => stop, [stop]);

  const start = async () => {
    setCamError(null);
    setSendError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setCamError("Bu tarayıcı kameraya erişemiyor. Kamera yalnızca localhost veya HTTPS üzerinde açılır; bunun yerine video yükleyebilirsiniz.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: "environment" },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play().catch(() => undefined);
      }
      setRunning(true);
    } catch (err) {
      const name = err instanceof DOMException ? err.name : "";
      setCamError(
        name === "NotAllowedError"
          ? "Kamera izni verilmedi. Tarayıcı ayarlarından izin verip yeniden deneyin."
          : name === "NotFoundError"
            ? "Bu cihazda kamera bulunamadı."
            : `Kamera açılamadı: ${errorMessage(err)}`,
      );
    }
  };

  useEffect(() => {
    if (!running || cameraId === null) return;
    let cancelled = false;
    let timer: number | undefined;
    let controller: AbortController | null = null;

    const schedule = (delayMs: number) => {
      if (cancelled) return;
      timer = window.setTimeout(captureAndSend, Math.max(0, delayMs));
    };

    const captureAndSend = () => {
      if (cancelled) return;
      const video = videoRef.current;
      const canvas = canvasRef.current;
      if (!video || !canvas || video.readyState < 2 || !video.videoWidth) {
        schedule(100);
        return;
      }
      const startedAt = performance.now();
      const scale = Math.min(1, FRAME_WIDTH / video.videoWidth);
      canvas.width = Math.round(video.videoWidth * scale);
      canvas.height = Math.round(video.videoHeight * scale);
      const ctx = canvas.getContext("2d");
      if (!ctx) {
        schedule(FRAME_INTERVAL_MS);
        return;
      }
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(
        (blob) => {
          if (cancelled) return;
          if (!blob) {
            schedule(FRAME_INTERVAL_MS);
            return;
          }
          controller = new AbortController();
          api
            .sendFrame(cameraId, blob, controller.signal)
            .then((res) => {
              if (cancelled) return;
              setResult(res);
              setSent((n) => n + 1);
              setSendError(null);
              if (res.triggered) setLastTrigger(Date.now());
            })
            .catch((err) => {
              if (cancelled || (err instanceof DOMException && err.name === "AbortError")) return;
              setSendError(errorMessage(err));
              if (err instanceof ApiError && (err.status === 401 || err.status === 403)) stop();
            })
            .finally(() => {
              controller = null;
              schedule(FRAME_INTERVAL_MS - (performance.now() - startedAt));
            });
        },
        "image/jpeg",
        0.8,
      );
    };

    schedule(0);
    return () => {
      cancelled = true;
      if (timer !== undefined) window.clearTimeout(timer);
      controller?.abort();
    };
  }, [running, cameraId, stop]);

  const signals = signalList(result?.signals);
  const recentlyTriggered = lastTrigger !== null && Date.now() - lastTrigger < 8000;

  return (
    <>
      <PageHead
        index="02"
        eyebrow="Kamera"
        title="Canlı yayın"
        lead="Ham görüntü bu cihazdan çıkmaz ve diske yazılmaz. Sunucu ön filtreyi çalıştırır, yüzleri bulanıklaştırır ve yalnızca şüpheli anda bulanık kareyi görüntü modeline gönderir."
      />
      {cameras.loading && !cameras.data && <Spinner />}
      {cameras.error && <ErrorBox message={cameras.error} onRetry={cameras.reload} />}
      {cameras.data && cameras.data.length === 0 && <Empty title="Tanımlı kamera yok" />}
      {cameras.data && cameras.data.length > 0 && (
        <>
          <Card className="camera-controls">
            <div className="row">
              <div className="inline-field">
                <label htmlFor="camera">Kamera ve konum</label>
                <select id="camera" value={cameraId ?? ""} onChange={(e) => setCameraId(Number(e.target.value))}>
                  {cameras.data.map((c) => (
                    <option key={c.id} value={c.id}>{c.name} — {c.location.name}</option>
                  ))}
                </select>
              </div>
              {running ? (
                <Button variant="danger" icon={<Stop size={16} weight="fill" />} onClick={stop}>Yayını durdur</Button>
              ) : (
                <Button variant="primary" icon={<Play size={16} weight="fill" />} onClick={start} disabled={cameraId === null}>Kamerayı başlat</Button>
              )}
              <LiveDot status={running ? "open" : "closed"} label={running ? `Yayında · ${sent} kare gönderildi` : "Durduruldu"} />
            </div>
            {camError && <ErrorBox message={camError} />}
            {sendError && <ErrorBox message={`Kare gönderilemedi: ${sendError}`} />}
          </Card>

          <div className="grid grid-2 split">
            <Card title="Ham görüntü · yalnızca bu cihazda">
              <div className={running ? "frame viewfinder viewfinder-rec" : "frame viewfinder"}>
                {running && <span className="viewfinder-label">{cameras.data.find((c) => c.id === cameraId)?.name ?? "Kamera"}</span>}
                <video ref={videoRef} muted playsInline aria-label="Ham kamera görüntüsü" />
                {!running && <div className="frame-placeholder">Kamera kapalı</div>}
              </div>
              <canvas ref={canvasRef} hidden />
            </Card>
            <Card title="Modele giden kare · yüzler bulanık">
              <div className="frame viewfinder">
                {result?.blurred_jpeg_b64 ? (
                  <img src={`data:image/jpeg;base64,${result.blurred_jpeg_b64}`} alt="Yüzleri bulanıklaştırılmış kare" />
                ) : (
                  <div className="frame-placeholder">Henüz kare işlenmedi</div>
                )}
              </div>
            </Card>
          </div>

          <Card title="Ön filtre durumu">
            <div className="stats" aria-live="polite">
              <Stat label="Bulanıklaştırılan yüz" value={result ? result.faces : null} />
              <Stat
                label="Tetik"
                alert={!!result?.triggered || recentlyTriggered}
                value={result?.triggered ? "Hareket var, agent inceliyor" : recentlyTriggered ? "Agent inceliyor" : result ? "Sakin" : "—"}
              />
              <Stat label="Gönderilen kare" value={sent} />
            </div>
            {signals.length > 0 ? (
              <ul className="chips">{signals.map((s, i) => <li key={i} className="chip">{s}</li>)}</ul>
            ) : (
              <p className="muted">Sinyal yok.</p>
            )}
            {(result?.triggered || recentlyTriggered) && (
              <p className="alert alert-warn">Olay agent'ı çalıştırıldı. Sonucu yönetim panelindeki “Agent karar izi” sekmesinden izleyin.</p>
            )}
          </Card>

          <Card title="Video yükle">
            <p className="card-note">Kısa bir video dosyası yüklendiğinde sunucu kareleri örnekleyip aynı hattan geçirir.</p>
            <form
              className="row"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!file || cameraId === null) return;
                setUploadMsg(null);
                const res = await upload.run("up", () => api.uploadVideo(cameraId, file));
                if (res) {
                  setUploadMsg(`${res.frames_queued} kare işlenmek üzere sıraya alındı.`);
                  toast.success(`${res.frames_queued} kare sıraya alındı`);
                }
              }}
            >
              <div className="inline-field">
                <label htmlFor="video">Video dosyası</label>
                <input id="video" type="file" accept="video/*" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
              </div>
              <Button type="submit" variant="ink" icon={<UploadSimple size={16} weight="bold" />} busy={upload.busy === "up"} disabled={!file || cameraId === null}>
                Yükle ve işle
              </Button>
            </form>
            {upload.error && <ErrorBox message={upload.error} onRetry={upload.clearError} />}
            {uploadMsg && <p className="ok" role="status">{uploadMsg}</p>}
          </Card>
        </>
      )}
    </>
  );
}
