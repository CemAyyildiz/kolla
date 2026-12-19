import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { motion } from "motion/react";
import {
  ArrowRight, Buildings, ChalkboardTeacher, ChartLineUp, EyeSlash, Gavel, HandHeart, Lock, MapPin,
  Phone, ShieldWarning, Siren, Timer, VideoCamera, type Icon,
} from "@phosphor-icons/react";
import { HazardTape, Wordmark } from "../components/Brand";
import { DEMO_MARKS, MapLegend, SchoolMap } from "../components/SchoolMap";

const EASE = [0.2, 0.7, 0.2, 1] as const;

function Reveal({
  children, delay = 0, className, as = "div",
}: { children: ReactNode; delay?: number; className?: string; as?: "div" | "li" }) {
  const M = as === "li" ? motion.li : motion.div;
  return (
    <M
      className={className}
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.55, delay, ease: EASE }}
    >
      {children}
    </M>
  );
}

const PROBLEMS = [
  ["Kayıt var, izleyen yok", "Okullar her koridoru kaydediyor; görüntüye olaydan sonra, zarar oluştuktan sonra bakılıyor."],
  ["Zorbalık görünmüyor", "Zorbalık tek bir an değil, tekrar eden bir örüntü. Anlara bölündüğü için kimse birleştirmiyor."],
  ["Gecikmenin izi yok", "Görmezden gelinen ya da geç ele alınan olay hiçbir yere kaydedilmiyor."],
];

const LEVELS: { sev: string; title: string; who: string; what: string; timer: string; icon: Icon }[] = [
  { sev: "critical", title: "Kritik", who: "Güvenlik + yönetim", what: "Sesli tam ekran alarm ve 112 için hazır acil durum paketi. Silah, bıçak, yaralanmalı kavga.", timer: "30 sn içinde üstlenilmeli", icon: Siren },
  { sev: "medium", title: "Orta", who: "En yakın nöbetçi öğretmen", what: "Telefona görev bağlantısı. Kavga sürerse zincir yükselir: müdür yardımcısı, müdür, ilçe.", timer: "3 dk · 2 dk · 2 dk", icon: ChalkboardTeacher },
  { sev: "low", title: "Düşük", who: "Rehber öğretmen", what: "Olası zorbalık yer ve saat dilimine göre vaka dosyasında birikir; karar rehber öğretmenindir.", timer: "Haftalık önleyici rapor", icon: HandHeart },
];

const STEPS = [
  { n: "01", title: "Kamera", text: "Saniyede yaklaşık 4 kare. Ham görüntü diske yazılmaz.", icon: VideoCamera },
  { n: "02", title: "Ön filtre", text: "Hareket ölçülür, yüzler sunucuda bulanıklaştırılır, yalnızca şüpheli an 5 karelik klibe dönüşür.", icon: EyeSlash },
  { n: "03", title: "Olay agent'ı", text: "Klibi yorumlar, bağlamı doğrular: o saatte orada hangi ders var, hangi nesne olağan.", icon: ShieldWarning, tools: ["describe_clip", "get_zone_schedule", "verify_multi_frame", "find_duty_teacher"] },
  { n: "04", title: "Doğru kişi", text: "Seviyeye göre yönlendirir ve tek cümlelik gerekçesini kayda geçirir.", icon: MapPin },
];

const RULES = [
  ["Kritik için iki sinyal", "Tek sinyalle gelen kritik alarm isteği kodda reddedilir."],
  ["112 otomatik aranmaz", "Paket hazırlanır; aramayı bir insan başlatır. Demoda çağrı simülasyon konsoluna düşer."],
  ["Model düşerse olay kaybolmaz", "Yanıt yoksa olay “manuel inceleme” olarak müdür yardımcısına düşer."],
  ["Süreler modelden bağımsız", "Müdahale süreleri deterministik bir zamanlayıcıyla işler."],
];

const PRIVACY = [
  [EyeSlash, "Yüz tanıma yok", "Kimlik tespiti ve öğrenci profili tutulmaz; modele yalnızca yüzü bulanık kare gider."],
  [MapPin, "Kişi değil yer", "Örüntüler kişiye göre değil, yer ve saat dilimine göre tutulur."],
  [Lock, "Kare saklanmaz", "Tehdit yoksa kare bellekten atılır. Doğrulanan olayda tek bulanık kare, süresi dolunca silinir."],
  [Buildings, "İlçe sayı görür", "İlçe yetkilisi yalnızca sayıları ve ihlal kayıtlarını görür; hiçbir görüntüye erişemez."],
] as const;

const ROLES: [Icon, string, string][] = [
  [ShieldWarning, "Güvenlik görevlisi", "Kritik alarmı üstlenir, 112'yi arar."],
  [ChartLineUp, "Müdür ve müdür yardımcısı", "Canlı harita, agent karar izi, nöbet çizelgesi."],
  [ChalkboardTeacher, "Nöbetçi öğretmen", "Giriş yapmaz; WhatsApp'tan gelen bağlantıyla yanıt verir."],
  [HandHeart, "Rehber öğretmen", "Vaka dosyalarını değerlendirir, eşikleri ayarlar."],
  [Buildings, "İlçe millî eğitim", "Müdahale sürelerini ve ihlalleri raporda görür."],
  [Phone, "112 (simülasyon)", "Konum, tehdit ve iletişim bilgisiyle hazır paket."],
];

export default function LandingPage() {
  return (
    <div className="landing">
      <header className="ln-nav">
        <Link to="/" aria-label="Kolla ana sayfa"><Wordmark size="md" live /></Link>
        <nav aria-label="Sayfa bölümleri">
          <a href="#nasil">Nasıl çalışır</a>
          <a href="#seviyeler">Seviyeler</a>
          <a href="#gizlilik">Gizlilik</a>
        </nav>
        <Link to="/giris" className="btn btn-primary btn-small">Giriş yap <ArrowRight size={14} weight="bold" aria-hidden="true" /></Link>
      </header>

      <section className="ln-hero">
        <div className="ln-hero-text">
          <motion.p className="eyebrow eyebrow-vest" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.4 }}>
            Okul güvenliği için erken uyarı ve karar destek
          </motion.p>
          <motion.h1 initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.7, ease: EASE }}>
            Her koridoru kollar. <span>Doğru kişiye saniyesinde iletir.</span>
          </motion.h1>
          <motion.p className="ln-lead" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.15, ease: EASE }}>
            Kolla okulun kamera karelerini izler, olayı ciddiyetine göre sınıflar ve güvenliğe, nöbetçi öğretmene ya da rehber
            öğretmene iletir. Yanıtsız kalan her adım kayda geçer.
          </motion.p>
          <motion.div className="ln-cta" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6, delay: 0.25, ease: EASE }}>
            <Link to="/giris" className="btn btn-primary btn-large">Panele giriş <ArrowRight size={18} weight="bold" aria-hidden="true" /></Link>
            <a href="#nasil" className="btn btn-large ln-ghost">Nasıl çalışır</a>
          </motion.div>
        </div>
        <motion.div
          className="ln-console"
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8, delay: 0.2, ease: EASE }}
        >
          <div className="ln-console-head">
            <span className="live live-open"><span className="live-dot" aria-hidden="true" />Canlı harita · örnek</span>
            <span>Örnek Ortaokulu</span>
          </div>
          <SchoolMap marks={DEMO_MARKS} />
          <div className="ln-console-foot"><MapLegend /></div>
        </motion.div>
        <HazardTape className="ln-tape" />
      </section>

      <section className="ln-section ln-problems" aria-labelledby="sorun">
        <Reveal><p className="eyebrow"><span className="eyebrow-index">00</span>Sorun</p></Reveal>
        <Reveal delay={0.05}><h2 id="sorun" className="ln-h2">Kameralar kaydediyor. Olay anında görüntüye bakan kimse yok.</h2></Reveal>
        <div className="ln-grid-3">
          {PROBLEMS.map(([t, d], i) => (
            <Reveal key={t} delay={0.08 * i} className="ln-problem">
              <span className="ln-num">0{i + 1}</span>
              <h3>{t}</h3>
              <p>{d}</p>
            </Reveal>
          ))}
        </div>
      </section>

      <section id="seviyeler" className="ln-section" aria-labelledby="seviye-baslik">
        <Reveal><p className="eyebrow"><span className="eyebrow-index">01</span>Seviyeler</p></Reveal>
        <Reveal delay={0.05}><h2 id="seviye-baslik" className="ln-h2">Her olay ciddiyetine göre başka bir kişiye gider.</h2></Reveal>
        <div className="ln-grid-3">
          {LEVELS.map((l, i) => (
            <Reveal key={l.sev} delay={0.08 * i} className={`ln-level ln-level-${l.sev}`}>
              <div className="ln-level-top">
                <span className={`badge sev-${l.sev}`}>{l.title}</span>
                <l.icon size={26} weight="bold" aria-hidden="true" />
              </div>
              <h3>{l.who}</h3>
              <p>{l.what}</p>
              <span className="ln-level-timer"><Timer size={14} weight="bold" aria-hidden="true" />{l.timer}</span>
            </Reveal>
          ))}
        </div>
      </section>

      <section id="nasil" className="ln-section ln-dark" aria-labelledby="nasil-baslik">
        <div className="ln-inner">
          <Reveal><p className="eyebrow eyebrow-vest"><span className="eyebrow-index">02</span>Nasıl çalışır</p></Reveal>
          <Reveal delay={0.05}><h2 id="nasil-baslik" className="ln-h2">Kareden karara, her adımı kayıtlı bir agent.</h2></Reveal>
          <ol className="ln-steps">
            {STEPS.map((s, i) => (
              <Reveal as="li" key={s.n} delay={0.08 * i} className="ln-step">
                <span className="ln-step-n">{s.n}</span>
                <s.icon size={26} weight="bold" aria-hidden="true" />
                <h3>{s.title}</h3>
                <p>{s.text}</p>
                {s.tools && (
                  <ul className="ln-tools">{s.tools.map((t) => <li key={t}><code>{t}</code></li>)}</ul>
                )}
              </Reveal>
            ))}
          </ol>
          <div className="ln-rules">
            <Reveal><h3 className="ln-rules-title"><Gavel size={18} weight="bold" aria-hidden="true" />Modele bırakılmayan kurallar</h3></Reveal>
            <div className="ln-grid-4">
              {RULES.map(([t, d], i) => (
                <Reveal key={t} delay={0.06 * i} className="ln-rule">
                  <b>{t}</b>
                  <p>{d}</p>
                </Reveal>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section id="gizlilik" className="ln-section" aria-labelledby="gizlilik-baslik">
        <Reveal><p className="eyebrow"><span className="eyebrow-index">03</span>Gizlilik</p></Reveal>
        <Reveal delay={0.05}><h2 id="gizlilik-baslik" className="ln-h2">Öğrenciyi değil, koridoru izler.</h2></Reveal>
        <div className="ln-grid-4">
          {PRIVACY.map(([I, t, d], i) => (
            <Reveal key={t} delay={0.06 * i} className="ln-privacy">
              <I size={24} weight="bold" aria-hidden="true" />
              <h3>{t}</h3>
              <p>{d}</p>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="ln-section" aria-labelledby="roller-baslik">
        <Reveal><p className="eyebrow"><span className="eyebrow-index">04</span>Roller</p></Reveal>
        <Reveal delay={0.05}><h2 id="roller-baslik" className="ln-h2">Her rolün kendi ekranı var.</h2></Reveal>
        <ul className="ln-roles">
          {ROLES.map(([I, t, d], i) => (
            <Reveal as="li" key={t} delay={0.04 * i}>
              <I size={22} weight="bold" aria-hidden="true" />
              <div><b>{t}</b><span>{d}</span></div>
            </Reveal>
          ))}
        </ul>
      </section>

      <section className="ln-final">
        <HazardTape className="ln-final-tape" />
        <div className="ln-final-inner">
          <h2>Demo hesabıyla panele girin.</h2>
          <p>Güvenlik, yönetim, rehberlik ve ilçe ekranlarının her biri ayrı bir demo hesabıyla açılır.</p>
          <Link to="/giris" className="btn btn-ink btn-large">Giriş yap <ArrowRight size={18} weight="bold" aria-hidden="true" /></Link>
        </div>
      </section>

      <footer className="ln-foot">
        <Wordmark size="md" />
        <p>
          Kolla bir erken uyarı ve karar destek katmanıdır; güvenlik görevlisinin veya öğretmenin yerini almaz, kimseye
          disiplin işlemi uygulamaz. Demodaki görüntüler canlandırmadır.
        </p>
        <span>GDG Agentic Hackathon · Eğitim</span>
      </footer>
    </div>
  );
}
