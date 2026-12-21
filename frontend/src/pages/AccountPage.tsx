import { useState, type FormEvent } from "react";
import { api, errorMessage } from "../api";
import { useAuth } from "../auth";
import { useSettings } from "../hooks";
import { toast } from "sonner";
import { Button, Card, ErrorBox, PageHead } from "../components/ui";
import { ROLE_LABEL } from "../lib/format";

const MIN_LENGTH = 10;

export default function AccountPage() {
  const { user } = useAuth();
  const publicDemo = Boolean(useSettings()?.demo_password);
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const mismatch = again.length > 0 && next !== again;
  const ready = current.length > 0 && next.length >= MIN_LENGTH && next === again;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setDone(false);
    try {
      await api.changePassword(current, next);
      setCurrent("");
      setNext("");
      setAgain("");
      setDone(true);
      toast.success("Parolanız değiştirildi");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <PageHead index="00" eyebrow="Hesap" title={user?.full_name ?? "Hesap"} lead={user ? ROLE_LABEL[user.role] : undefined} />
      <div className="grid grid-2">
        <Card title="Parola değiştir">
          {publicDemo ? (
            <p className="muted">Bu herkese açık bir demo; hesaplar herkesin ortak kullanımı için açık olduğundan parola değiştirme kapalıdır.</p>
          ) : (
          <form className="stack" onSubmit={submit} noValidate>
            <div>
              <label htmlFor="pw-current">Mevcut parola</label>
              <input
                id="pw-current" type="password" autoComplete="current-password" required
                value={current} onChange={(e) => setCurrent(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="pw-new">Yeni parola (en az {MIN_LENGTH} karakter)</label>
              <input
                id="pw-new" type="password" autoComplete="new-password" required minLength={MIN_LENGTH}
                value={next} onChange={(e) => setNext(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="pw-again">Yeni parola (tekrar)</label>
              <input
                id="pw-again" type="password" autoComplete="new-password" required
                aria-invalid={mismatch || undefined}
                value={again} onChange={(e) => setAgain(e.target.value)}
              />
              {mismatch && <p className="muted" role="alert">İki parola aynı değil.</p>}
            </div>
            {error && <ErrorBox message={error} />}
            {done && <p className="ok" role="status">Parolanız değiştirildi.</p>}
            <div>
              <Button type="submit" variant="ink" busy={busy} disabled={!ready}>Parolayı değiştir</Button>
            </div>
          </form>
          )}
        </Card>
      </div>
    </>
  );
}
