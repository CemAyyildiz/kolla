import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { errorMessage } from "../api";
import { useAuth } from "../auth";
import { Button, ErrorBox } from "../components/ui";
import { homeFor } from "../lib/roles";

const DEMO = [
  ["guvenlik", "Güvenlik görevlisi"],
  ["mudur", "Müdür"],
  ["mudury", "Müdür yardımcısı"],
  ["rehber", "Rehber öğretmen"],
  ["ilce", "İlçe yetkilisi"],
];

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (user) return <Navigate to={homeFor(user.role)} replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const u = await login(username.trim(), password);
      navigate(homeFor(u.role), { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login">
      <div className="login-card">
        <div className="brand brand-big">
          <span className="brand-mark" aria-hidden="true" />
          <div>
            <h1>Nöbetçi</h1>
            <span className="brand-sub">Okul güvenliği için erken uyarı ve karar destek</span>
          </div>
        </div>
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
          </Button>
        </form>
        <aside className="hint" aria-label="Demo hesapları">
          <strong>Demo hesapları README'de</strong>
          <ul>
            {DEMO.map(([name, role]) => (
              <li key={name}>
                <button type="button" className="linklike" onClick={() => setUsername(name)}>{name}</button>
                <span> — {role}</span>
              </li>
            ))}
          </ul>
          <p>Nöbetçi öğretmen giriş yapmaz; görev bağlantısıyla telefonundan yanıt verir.</p>
          <p>112 simülasyon konsolu giriş yaptıktan sonra üst menüden açılır.</p>
        </aside>
      </div>
    </div>
  );
}
