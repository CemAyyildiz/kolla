/** WebAudio ile iki tonlu siren. Tarayıcı ses iznini kullanıcı etkileşiminden sonra verir. */
type Listener = (unlocked: boolean) => void;

let ctx: AudioContext | null = null;
let timer: ReturnType<typeof setInterval> | null = null;
let wanted = false;
const listeners = new Set<Listener>();

function getCtx(): AudioContext | null {
  if (ctx) return ctx;
  const Ctor =
    window.AudioContext ?? (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) return null;
  try {
    ctx = new Ctor();
  } catch {
    ctx = null;
  }
  return ctx;
}

function beep(freq: number) {
  if (!ctx || ctx.state !== "running") return;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = "square";
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.0001, ctx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + 0.02);
  gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.32);
  osc.connect(gain).connect(ctx.destination);
  osc.start();
  osc.stop(ctx.currentTime + 0.35);
}

function loop() {
  if (timer) return;
  let high = true;
  beep(880);
  timer = setInterval(() => {
    high = !high;
    beep(high ? 880 : 660);
  }, 400);
}

export const alarm = {
  isUnlocked: () => !!ctx && ctx.state === "running",
  async unlock(): Promise<boolean> {
    const c = getCtx();
    if (!c) return false;
    try {
      if (c.state !== "running") await c.resume();
    } catch {
      /* izin verilmedi */
    }
    const ok = c.state === "running";
    listeners.forEach((fn) => fn(ok));
    if (ok && wanted) loop();
    return ok;
  },
  start() {
    wanted = true;
    if (this.isUnlocked()) loop();
  },
  stop() {
    wanted = false;
    if (timer) clearInterval(timer);
    timer = null;
  },
  subscribe(fn: Listener): () => void {
    listeners.add(fn);
    return () => listeners.delete(fn);
  },
};

if (typeof window !== "undefined") {
  const tryUnlock = () => {
    void alarm.unlock().then((ok) => {
      if (ok) {
        window.removeEventListener("pointerdown", tryUnlock);
        window.removeEventListener("keydown", tryUnlock);
      }
    });
  };
  window.addEventListener("pointerdown", tryUnlock);
  window.addEventListener("keydown", tryUnlock);
}
