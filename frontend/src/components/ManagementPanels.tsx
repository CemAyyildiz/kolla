import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { useAction, useLoad } from "../hooks";
import { ROLE_LABEL, SEVERITY_LABEL, WEEKDAYS, formatDateTime, formatDuration } from "../lib/format";
import type { DutyShiftInput, GeneratedText, Severity } from "../types";
import { Button, Card, Empty, ErrorBox, Spinner } from "./ui";

export function WeeklyReportPanel() {
  const { data, loading, error, reload } = useLoad(() => api.weeklyReport(), []);
  const { busy, error: genError, run, clearError } = useAction();
  const [generated, setGenerated] = useState<GeneratedText | null>(null);

  return (
    <Card title="Haftalık rapor" actions={<Button size="small" onClick={() => void reload()}>Yenile</Button>}>
      {loading && !data && <Spinner />}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {data && (
        <>
          <p className="muted">{formatDateTime(data.from)} – {formatDateTime(data.to)}</p>
          <div className="stats">
            <div className="stat"><span>Toplam olay</span><b>{data.total}</b></div>
            <div className="stat"><span>Ortalama üstlenme</span><b>{formatDuration(data.avg_claim_s)}</b></div>
            <div className="stat">
              <span>Süresinde üstlenilen</span>
              <b>{data.claimed_in_time_pct === null || data.claimed_in_time_pct === undefined ? "—" : `%${Math.round(data.claimed_in_time_pct)}`}</b>
            </div>
            <div className="stat"><span>İhlal</span><b>{data.violations}</b></div>
            <div className="stat"><span>Yanıtsız</span><b>{data.unanswered}</b></div>
          </div>
          <div className="stats">
            {(Object.keys(SEVERITY_LABEL) as Severity[]).map((s) => (
              <div className="stat stat-small" key={s}>
                <span>{SEVERITY_LABEL[s]}</span><b>{data.by_severity?.[s] ?? 0}</b>
              </div>
            ))}
          </div>
        </>
      )}
      <div className="card-foot">
        <Button
          variant="primary"
          busy={busy === "gen"}
          onClick={async () => {
            const res = await run("gen", () => api.generateWeeklyReport());
            if (res) setGenerated(res);
          }}
        >
          Denetim agent'ı ile rapor yaz
        </Button>
        {genError && <ErrorBox message={genError} onRetry={clearError} />}
        {generated && (
          <div className="report">
            <p className="muted">Üretildi: {formatDateTime(generated.generated_at)}</p>
            <p className="report-text">{generated.text || "Agent metin döndürmedi."}</p>
          </div>
        )}
      </div>
    </Card>
  );
}

export function HeatmapPanel() {
  const { data, loading, error, reload } = useLoad(() => api.heatmap(), []);
  const grid = useMemo(() => {
    const cells = data?.cells ?? [];
    const locations = Array.from(new Set(cells.map((c) => c.location))).sort((a, b) => a.localeCompare(b, "tr"));
    const hours = Array.from(new Set(cells.map((c) => c.hour))).sort((a, b) => a - b);
    const max = cells.reduce((m, c) => Math.max(m, c.count), 0);
    const lookup = new Map(cells.map((c) => [`${c.location}|${c.hour}`, c.count]));
    return { locations, hours, max, lookup };
  }, [data]);

  return (
    <Card title="Sıcaklık haritası (konum × saat)" actions={<Button size="small" onClick={() => void reload()}>Yenile</Button>}>
      {loading && !data && <Spinner />}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {data && grid.locations.length === 0 && <Empty title="Henüz veri yok" hint="Olaylar kaydedildikçe harita dolar." />}
      {data && grid.locations.length > 0 && (
        <div className="table-wrap">
          <table className="heatmap">
            <caption className="sr-only">Konum ve saate göre olay sayısı</caption>
            <thead>
              <tr>
                <th scope="col">Konum</th>
                {grid.hours.map((h) => <th scope="col" key={h}>{String(h).padStart(2, "0")}:00</th>)}
              </tr>
            </thead>
            <tbody>
              {grid.locations.map((loc) => (
                <tr key={loc}>
                  <th scope="row">{loc}</th>
                  {grid.hours.map((h) => {
                    const n = grid.lookup.get(`${loc}|${h}`) ?? 0;
                    const alpha = grid.max ? 0.12 + 0.88 * (n / grid.max) : 0;
                    return (
                      <td
                        key={h}
                        style={n ? { background: `rgba(200, 50, 40, ${alpha.toFixed(2)})`, color: alpha > 0.55 ? "#fff" : undefined } : undefined}
                      >
                        {n || ""}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

interface Row extends DutyShiftInput {
  key: string;
}
let rowSeq = 0;

export function DutyShiftsPanel() {
  const shifts = useLoad(() => api.dutyShifts(), []);
  const staff = useLoad(() => api.staff(), []);
  const locations = useLoad(() => api.locations(), []);
  const { busy, error, run, clearError } = useAction();
  const [rows, setRows] = useState<Row[]>([]);
  const [dirty, setDirty] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (!shifts.data) return;
    setRows(
      shifts.data.map((s) => ({
        key: `s${s.id}`,
        teacher_id: s.teacher.id,
        location_id: s.location.id,
        weekday: s.weekday,
        start: s.start,
        end: s.end,
      })),
    );
    setDirty(false);
  }, [shifts.data]);

  const teachers = (staff.data ?? []).filter((u) => u.role === "duty_teacher");
  const teacherOptions = teachers.length ? teachers : staff.data ?? [];
  const locs = locations.data ?? [];
  const loading = shifts.loading || staff.loading || locations.loading;
  const loadError = shifts.error || staff.error || locations.error;

  const update = (key: string, patch: Partial<Row>) => {
    setRows((rs) => rs.map((r) => (r.key === key ? { ...r, ...patch } : r)));
    setDirty(true);
    setSaved(false);
  };
  const invalid = rows.some((r) => !r.teacher_id || !r.location_id || !r.start || !r.end || r.start >= r.end);

  const save = async () => {
    const payload = rows.map(({ key: _key, ...rest }) => rest);
    const res = await run("save", () => api.saveDutyShifts(payload));
    if (res) {
      shifts.setData(res);
      setSaved(true);
    }
  };

  return (
    <Card title="Nöbet çizelgesi">
      <p className="muted">Agent, olay yerine en yakın nöbetçi öğretmeni bu çizelgeden bulur.</p>
      {loading && !shifts.data && <Spinner />}
      {loadError && (
        <ErrorBox
          message={loadError}
          onRetry={() => {
            void shifts.reload();
            void staff.reload();
            void locations.reload();
          }}
        />
      )}
      {!loading && !loadError && (
        <>
          {rows.length === 0 ? (
            <Empty title="Nöbet tanımlı değil" hint="Satır ekleyerek başlayın." />
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Öğretmen</th><th>Konum</th><th>Gün</th><th>Başlangıç</th><th>Bitiş</th><th><span className="sr-only">İşlem</span></th></tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => (
                    <tr key={r.key}>
                      <td>
                        <select aria-label={`${i + 1}. satır öğretmen`} value={r.teacher_id} onChange={(e) => update(r.key, { teacher_id: Number(e.target.value) })}>
                          {teacherOptions.map((t) => <option key={t.id} value={t.id}>{t.full_name}</option>)}
                        </select>
                      </td>
                      <td>
                        <select aria-label={`${i + 1}. satır konum`} value={r.location_id} onChange={(e) => update(r.key, { location_id: Number(e.target.value) })}>
                          {locs.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
                        </select>
                      </td>
                      <td>
                        <select
                          aria-label={`${i + 1}. satır gün`}
                          value={r.weekday === null ? "" : r.weekday}
                          onChange={(e) => update(r.key, { weekday: e.target.value === "" ? null : Number(e.target.value) })}
                        >
                          <option value="">Her gün</option>
                          {WEEKDAYS.map((d, idx) => <option key={d} value={idx}>{d}</option>)}
                        </select>
                      </td>
                      <td><input aria-label={`${i + 1}. satır başlangıç`} type="time" value={r.start} onChange={(e) => update(r.key, { start: e.target.value })} /></td>
                      <td><input aria-label={`${i + 1}. satır bitiş`} type="time" value={r.end} onChange={(e) => update(r.key, { end: e.target.value })} /></td>
                      <td>
                        <Button
                          size="small" variant="ghost" aria-label={`${i + 1}. satırı sil`}
                          onClick={() => {
                            setRows((rs) => rs.filter((x) => x.key !== r.key));
                            setDirty(true);
                            setSaved(false);
                          }}
                        >
                          Sil
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {invalid && <p className="alert alert-warn">Her satırda öğretmen, konum ve başlangıcı bitişten önce olan saatler olmalı.</p>}
          {error && <ErrorBox message={error} onRetry={clearError} />}
          <div className="card-foot row">
            <Button
              disabled={!teacherOptions.length || !locs.length}
              onClick={() => {
                setRows((rs) => [
                  ...rs,
                  { key: `n${++rowSeq}`, teacher_id: teacherOptions[0].id, location_id: locs[0].id, weekday: null, start: "08:30", end: "15:30" },
                ]);
                setDirty(true);
                setSaved(false);
              }}
            >
              Satır ekle
            </Button>
            <Button variant="primary" busy={busy === "save"} disabled={!dirty || invalid} onClick={save}>Çizelgeyi kaydet</Button>
            {saved && <span className="ok" role="status">Kaydedildi</span>}
          </div>
        </>
      )}
    </Card>
  );
}

const STAFF_ROLES = ["security", "duty_teacher", "vice_principal", "principal"] as const;
const EMPTY_STAFF = { username: "", full_name: "", role: "duty_teacher", phone: "", password: "" };

export function StaffPanel() {
  const { data, loading, error, reload, setData } = useLoad(() => api.staff(), []);
  const { busy, error: actError, run, clearError } = useAction();
  const [form, setForm] = useState(EMPTY_STAFF);
  const set = (key: keyof typeof EMPTY_STAFF) => (e: { target: { value: string } }) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  return (
    <Card title="Personel ve vekâlet">
      <p className="muted">
        Güvenlik görevlisi veya müdür yerinde değilse kritik alarm ve zincirdeki sırası nöbetçi müdür yardımcısına geçer.
        WhatsApp bildirimleri buradaki telefon numaralarına gider; numarayı yazıp alandan çıkınca kaydedilir.
      </p>
      {loading && !data && <Spinner />}
      {error && <ErrorBox message={error} onRetry={reload} />}
      {actError && <ErrorBox message={actError} onRetry={clearError} />}
      {data && data.length === 0 && <Empty title="Personel kaydı yok" />}
      {data && data.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Ad</th><th>Rol</th><th>Telefon</th><th>Yerinde mi?</th><th><span className="sr-only">İşlem</span></th></tr></thead>
            <tbody>
              {data.map((u) => (
                <tr key={u.id}>
                  <td>{u.full_name}</td>
                  <td>{ROLE_LABEL[u.role] ?? u.role}</td>
                  <td>
                    <input
                      type="tel"
                      aria-label={`${u.full_name} telefon numarası`}
                      defaultValue={u.phone ?? ""}
                      placeholder="05XX XXX XX XX"
                      disabled={busy === `p${u.id}`}
                      onBlur={async (e) => {
                        const value = e.target.value.trim();
                        if (value === (u.phone ?? "")) return;
                        const res = await run(`p${u.id}`, () => api.setPhone(u.id, value));
                        if (res) setData((prev) => (prev ?? []).map((x) => (x.id === u.id ? { ...x, ...res } : x)));
                      }}
                    />
                  </td>
                  <td>
                    <label className="switch">
                      <input
                        type="checkbox"
                        checked={u.on_site}
                        disabled={busy === `u${u.id}`}
                        onChange={async (e) => {
                          const res = await run(`u${u.id}`, () => api.setOnSite(u.id, e.target.checked));
                          if (res) setData((prev) => (prev ?? []).map((x) => (x.id === u.id ? { ...x, ...res } : x)));
                        }}
                      />
                      <span>{u.on_site ? "Yerinde" : "Yerinde değil"}</span>
                    </label>
                  </td>
                  <td>
                    <Button
                      size="small"
                      variant="ghost"
                      busy={busy === `d${u.id}`}
                      aria-label={`${u.full_name} kişisini sil`}
                      onClick={async () => {
                        if (!window.confirm(`${u.full_name} silinsin mi?`)) return;
                        const res = await run(`d${u.id}`, () => api.deleteStaff(u.id));
                        if (res) setData((prev) => (prev ?? []).filter((x) => x.id !== u.id));
                      }}
                    >
                      Sil
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <form
        className="staff-form"
        onSubmit={async (e) => {
          e.preventDefault();
          const res = await run("add", () => api.addStaff(form));
          if (res) {
            setData((prev) => [...(prev ?? []), res]);
            setForm(EMPTY_STAFF);
          }
        }}
      >
        <h3>Personel ekle</h3>
        <label>Ad soyad<input required value={form.full_name} onChange={set("full_name")} /></label>
        <label>Kullanıcı adı<input required pattern="[a-z0-9._\-]+" value={form.username} onChange={set("username")} placeholder="ornek.ad" /></label>
        <label>
          Rol
          <select value={form.role} onChange={set("role")}>
            {STAFF_ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r] ?? r}</option>)}
          </select>
        </label>
        <label>Telefon<input type="tel" value={form.phone} onChange={set("phone")} placeholder="05XX XXX XX XX" /></label>
        <label>Parola (yalnız bildirim için boş bırakın)<input type="password" minLength={8} value={form.password} onChange={set("password")} autoComplete="new-password" /></label>
        <Button type="submit" variant="primary" busy={busy === "add"}>Ekle</Button>
      </form>
    </Card>
  );
}
