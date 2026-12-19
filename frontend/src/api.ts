import type {
  Camera, CaseFile, CounselorReport, DistrictReport, DutyShift, DutyShiftInput, EmergencyPackage,
  FrameResult, GeneratedText, Heatmap, Incident, IncidentDetail, Location, PublicSettings, TaskView,
  TraceStep, User, WeeklyReport,
} from "./types";

const TOKEN_KEY = "nobetci.token";
export const API_BASE = "/api";

export const tokenStore = {
  get: (): string | null => {
    try {
      return localStorage.getItem(TOKEN_KEY);
    } catch {
      return null;
    }
  },
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, message: string, detail?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

let unauthorizedHandler: (() => void) | null = null;
export function setUnauthorizedHandler(fn: (() => void) | null) {
  unauthorizedHandler = fn;
}

const STATUS_MESSAGES: Record<number, string> = {
  400: "İstek geçersiz.",
  401: "Oturum süresi doldu. Yeniden giriş yapın.",
  403: "Bu işlem için yetkiniz yok.",
  404: "Kayıt bulunamadı.",
  409: "Bu işlem daha önce yapılmış.",
  413: "Dosya çok büyük.",
  422: "Gönderilen bilgi eksik veya hatalı.",
  429: "Çok fazla istek gönderildi. Biraz bekleyin.",
};

/** FastAPI hata gövdesinden okunabilir bir mesaj çıkarır. */
export function messageFromBody(status: number, body: unknown): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (Array.isArray(detail)) {
      const msgs = detail
        .map((d) => (d && typeof d === "object" && "msg" in d ? String((d as { msg: unknown }).msg) : ""))
        .filter(Boolean);
      if (msgs.length) return msgs.join("; ");
    }
  }
  if (STATUS_MESSAGES[status]) return STATUS_MESSAGES[status];
  if (status >= 500) return "Sunucu hatası. Biraz sonra yeniden deneyin.";
  return `Beklenmeyen hata (${status}).`;
}

interface RequestOptions {
  method?: string;
  json?: unknown;
  form?: FormData;
  auth?: boolean;
  signal?: AbortSignal;
}

async function send(path: string, opts: RequestOptions = {}): Promise<Response> {
  const headers: Record<string, string> = {};
  const auth = opts.auth ?? true;
  const token = tokenStore.get();
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  let body: BodyInit | undefined;
  if (opts.form) body = opts.form;
  else if (opts.json !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.json);
  }
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method: opts.method ?? (body ? "POST" : "GET"),
      headers,
      body,
      signal: opts.signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") throw err;
    throw new ApiError(0, "Sunucuya ulaşılamıyor. Bağlantınızı kontrol edin.");
  }
  if (!res.ok) {
    let parsed: unknown = null;
    try {
      parsed = await res.json();
    } catch {
      parsed = null;
    }
    if (res.status === 401 && auth && token) {
      tokenStore.clear();
      unauthorizedHandler?.();
    }
    throw new ApiError(res.status, messageFromBody(res.status, parsed), parsed);
  }
  return res;
}

export async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const res = await send(path, opts);
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

export async function requestBlob(path: string, opts: RequestOptions = {}): Promise<Blob> {
  const res = await send(path, opts);
  return res.blob();
}

export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) return err.message;
  if (err instanceof Error) return err.message;
  return "Bilinmeyen hata.";
}

const qs = (params: Record<string, string | number | undefined>) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") p.set(k, String(v));
  });
  const s = p.toString();
  return s ? `?${s}` : "";
};

export const api = {
  login: (username: string, password: string) =>
    request<{ access_token: string; user: User }>("/auth/login", { json: { username, password }, auth: false }),
  me: () => request<User>("/auth/me"),
  changePassword: (current_password: string, new_password: string) =>
    request<void>("/auth/password", { json: { current_password, new_password } }),
  settings: () => request<PublicSettings>("/settings/public", { auth: false }),

  cameras: () => request<Camera[]>("/cameras"),
  sendFrame: (cameraId: number, frame: Blob, signal?: AbortSignal) => {
    const form = new FormData();
    form.append("frame", frame, "frame.jpg");
    return request<FrameResult>(`/cameras/${cameraId}/frames`, { form, signal });
  },
  uploadVideo: (cameraId: number, file: File) => {
    const form = new FormData();
    form.append("file", file, file.name);
    return request<{ frames_queued: number }>(`/cameras/${cameraId}/video`, { form });
  },

  incidents: (params: { status?: string; severity?: string; limit?: number } = {}) =>
    request<Incident[]>(`/incidents${qs(params)}`),
  incident: (id: number) => request<IncidentDetail>(`/incidents/${id}`),
  evidence: (id: number) => requestBlob(`/incidents/${id}/evidence`),
  claim: (id: number) => request<Incident>(`/incidents/${id}/claim`, { method: "POST" }),
  resolve: (id: number, note: string) => request<Incident>(`/incidents/${id}/resolve`, { json: { note } }),
  close: (id: number, note: string) => request<Incident>(`/incidents/${id}/close`, { json: { note } }),
  call112: (id: number) => request<Incident>(`/incidents/${id}/call-112`, { method: "POST" }),
  traceRecent: (limit = 200) => request<TraceStep[]>(`/trace/recent${qs({ limit })}`),

  task: (token: string) => request<TaskView>(`/task/${encodeURIComponent(token)}`, { auth: false }),
  taskClaim: (token: string) =>
    request<TaskView>(`/task/${encodeURIComponent(token)}/claim`, { method: "POST", auth: false }),
  taskResolve: (token: string) =>
    request<TaskView>(`/task/${encodeURIComponent(token)}/resolve`, { method: "POST", auth: false }),
  taskEvidenceUrl: (token: string) => `${API_BASE}/task/${encodeURIComponent(token)}/evidence`,

  packages: () => request<EmergencyPackage[]>("/sim112/packages"),

  caseFiles: () => request<CaseFile[]>("/counselor/case-files"),
  caseFile: (id: number) => request<CaseFile>(`/counselor/case-files/${id}`),
  verdict: (id: number, verdict: "valid" | "unfounded") =>
    request<CaseFile>(`/counselor/case-files/${id}/verdict`, { json: { verdict } }),
  counselorReport: () => request<CounselorReport>("/counselor/report"),
  generateCounselorReport: () => request<CounselorReport>("/counselor/report", { method: "POST" }),
  counselorScan: () => request<{ case_files_opened: number }>("/counselor/scan", { method: "POST" }),

  weeklyReport: () => request<WeeklyReport>("/management/weekly-report"),
  generateWeeklyReport: () => request<GeneratedText>("/management/weekly-report", { method: "POST" }),
  heatmap: () => request<Heatmap>("/management/heatmap"),
  dutyShifts: () => request<DutyShift[]>("/management/duty-shifts"),
  saveDutyShifts: (shifts: DutyShiftInput[]) =>
    request<DutyShift[]>("/management/duty-shifts", { method: "PUT", json: { shifts } }),
  staff: () => request<User[]>("/management/staff"),
  locations: () => request<Location[]>("/management/locations"),
  setPhone: (id: number, phone: string) =>
    request<User>(`/management/staff/${id}/phone`, { method: "PUT", json: { phone } }),
  setOnSite: (id: number, on_site: boolean) =>
    request<User>(`/management/staff/${id}/on-site`, { method: "PUT", json: { on_site } }),
  addStaff: (body: { username: string; full_name: string; role: string; phone: string; password: string }) =>
    request<User>("/management/staff", { method: "POST", json: body }),
  deleteStaff: (id: number) => request<{ deleted: number }>(`/management/staff/${id}`, { method: "DELETE" }),

  districtReport: () => request<DistrictReport>("/district/report"),
};
