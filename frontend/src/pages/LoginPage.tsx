import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { motion } from "motion/react";
import { ArrowLeft, ArrowRight } from "@phosphor-icons/react";
import { errorMessage } from "../api";
import { useAuth } from "../auth";
import { useSettings } from "../hooks";
import { HazardTape, Wordmark } from "../components/Brand";
import { DEMO_MARKS, SchoolMap } from "../components/SchoolMap";
import { Button, ErrorBox } from "../components/ui";
import { homeFor } from "../lib/roles";

const DEMO = [
  ["guvenlik", "Güvenlik görevlisi"],
  ["mudur", "Müdür"],
  ["mudury", "Müdür yardımcısı"],
  ["rehber", "Rehber öğretmen"],
  ["ilce", "İlçe yetkilisi"],
];

const FLOW = [
  ["Kritik", "Güvenlik ve yönetime sesli alarm, 112 için acil durum paketi."],
  ["Orta", "En yakın nöbetçi öğretmene görev mesajı; yanıt yoksa zincir yükselir."],
  ["Düşük", "Rehber öğretmene yer ve saate göre vaka dosyası."],
];

export default function LoginPage() {
  const { user, login } = useAuth();
  const demoPassword = useSettings()?.demo_password ?? null;
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) return <Navigate to={homeFor(user.role)} replace />;

  const signIn = async (name: string, secret: string) => {
    setBusy(true);
    setError(null);
    try {
      const u = await login(name.trim(), secret);
      navigate(homeFor(u.role), { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const submit = (e: FormEvent) => {
    e.preventDefault();
    void signIn(username, password);
  };

  // In the public demo a role chip signs straight in; otherwise it only fills the username.
  const pickDemo = (name: string) => {
    if (demoPassword) {
      setUsername(name);
      setPassword(demoPassword);
      void signIn(name, demoPassword);
    } else {
      setUsername(name);
    }
  };

  return (
    <div className="login">
      <section className="login-brand" aria-label="Kolla hakkında">
        <Link to="/" className="login-home" aria-label="Kolla ana sayfa">
          <Wordmark size="lg" live />
        </Link>
        <motion.div
          className="login-hero"
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: [0.2, 0.7, 0.2, 1] }}
        >
          <p className="eyebrow eyebrow-vest">Okul güvenliği · erken uyarı</p>
          <h1>Her koridoru kollar. <span>Doğru kişiye saniyesinde iletir.</span></h1>
        </motion.div>
        <SchoolMap marks={DEMO_MARKS} />
        <ol className="login-flow">
          {FLOW.map(([k, v], i) => (
            <li key={k}>
              <span className="login-flow-n">0{i + 1}</span>
              <b>{k}</b>
              <span>{v}</span>
            </li>
          ))}
        </ol>
        <HazardTape className="login-tape" />
      </section>

      <section className="login-form-wrap">
        <motion.div
          className="login-card"
          initial={{ opacity: 0, x: 12 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, delay: 0.1, ease: [0.2, 0.7, 0.2, 1] }}
        >
          <Link to="/" className="back-link"><ArrowLeft size={14} weight="bold" aria-hidden="true" />Ana sayfa</Link>
          <p className="eyebrow">Personel girişi</p>
          <h2 className="login-title">Nöbete başla</h2>
          <form onSubmit={submit} noValidate>
            <label htmlFor="username">Kullanıcı adı</label>
            <input
              id="username" name="username" autoComplete="username" autoFocus required
              value={username} onChange={(e) => setUsername(e.target.value)}
            />
            <label htmlFor="password">Parola</label>
            <input
              id="password" name="password" type="password" autoComplete="current-password" required
              value={password} onChange={(e) => setPassword(e.target.value)}
            />
            {error && <ErrorBox message={error} />}
            <Button type="submit" variant="primary" size="large" busy={busy} disabled={!username || !password}>
              Giriş yap
              {!busy && <ArrowRight size={18} weight="bold" aria-hidden="true" />}
            </Button>
          </form>
          <aside className="hint" aria-label="Demo hesapları">
            {demoPassword ? (
              <>
                <p className="eyebrow">Demo hesapları · tıkla ve gir</p>
                <p className="demo-password">Parola: <code>{demoPassword}</code></p>
              </>
            ) : (
              <p className="eyebrow">Demo hesapları · parola README'de</p>
            )}
            <ul className="role-chips">
              {DEMO.map(([name, role]) => (
                <li key={name}>
                  <button
                    type="button"
                    className={username === name ? "role-chip role-chip-on" : "role-chip"}
                    disabled={busy}
                    onClick={() => pickDemo(name)}
                  >
                    <code>{name}</code>
                    <span>{role}</span>
                  </button>
                </li>
              ))}
            </ul>
            <p>Nöbetçi öğretmen giriş yapmaz; görev bağlantısıyla telefonundan yanıt verir. 112 simülasyon konsolu giriş yaptıktan sonra menüden açılır.</p>
          </aside>
        </motion.div>
      </section>
    </div>
  );
}
