# Kolla

> Proje geliştirme sırasında **Nöbetçi** adını taşıyordu. Ürün adı, "nöbetçi öğretmen" rolüyle karışmaması için **Kolla** ("kollamak") olarak değiştirildi; marka rehberi: [`docs/brand.md`](docs/brand.md).

- **Takım Numarası:** Group 2
- **Takım Üyeleri:** Cem Ayyıldız, Batuhan Türk, Aydın Alp Boyacı
- **Canlı Uygulama URL:** http://group2.gdgoncampusyu.com (HTTPS'e yönlenir; canlı kamera HTTPS ister)
- **Sunum / Slayt Linki (varsa):** _doldurulacak_

## Test / Demo Hesabı

Her rolün kendi ekranı vardır. Parola hepsinde aynıdır: **`nobetci-demo-2026`**

| Rol | Kullanıcı adı | Ekran |
| --- | --- | --- |
| Güvenlik görevlisi | `guvenlik` | `/guvenlik`, `/kamera` |
| Müdür yardımcısı | `mudury` | `/yonetim`, `/kamera` |
| Müdür | `mudur` | `/yonetim`, `/kamera` |
| Rehber öğretmen | `rehber` | `/rehberlik` |
| İlçe millî eğitim yetkilisi | `ilce` | `/ilce` |

`/112` (Simülasyon Modu etiketli 112 konsolu) olay ayrıntısı gösterdiği için giriş ister; güvenlik, müdür yardımcısı veya müdür hesabıyla girdikten sonra üst menüden açılır. Giriş gerektirmeyen tek sayfa, nöbetçi öğretmenin telefonunda açtığı `/gorev/<bağlantı>` sayfasıdır: bağlantı imzalıdır, WhatsApp mesajıyla gelir ve yönetim panelinde de görünür. Öğretmen bağlantıyı açtığında olay "görüldü" olur; ayrı bir düğmeye basması gerekmez. Parola, giriş yaptıktan sonra üst çubuktaki ada tıklanarak değiştirilir.

## Problem ve Çözüm

Okullar her koridoru kameraya kaydediyor ama olay yaşanırken görüntüye bakan kimse yok; kayıtlar zarar oluştuktan sonra izleniyor, zorbalık tek tek anlara bölündüğü için görünmüyor ve geç kalınan müdahalenin izi tutulmuyor. Kolla kamera karelerini izler, olayı ciddiyetine göre sınıflar ve saniyeler içinde doğru kişiye iletir: kritik olayda güvenlik ve yönetime alarm ile 112 için acil durum paketi, yaralanmasız kavgada en yakın nöbetçi öğretmene görev mesajı, olası zorbalıkta rehber öğretmene vaka dosyası. Yanıtsız kalan her adım kayda geçer ve ilçeye giden raporda görünür.

Kolla bir erken uyarı ve karar destek katmanıdır. Güvenlik görevlisinin veya öğretmenin yerini almaz, kimseye disiplin işlemi uygulamaz ve her saldırıyı engellediğini iddia etmez.

## Agentic Mimari

![Üç agent tek bir olay kaydını paylaşır](docs/agent-mimarisi.png)

Üç agent aynı olay kaydı üzerinde çalışır. Her agent bir LLM tool-calling döngüsüdür (`backend/app/llm/loop.py`); hangi aracı hangi sırayla çağıracağına model karar verir ve her adım "agent karar izi" olarak veritabanına yazılıp yönetim panelinde canlı gösterilir.

- **Kullanılan LLM Sağlayıcı / Model:** Google Gemini, OpenAI uyumlu uç nokta üzerinden. Birincil model `gemini-flash-lite-latest` (tur başına yaklaşık 1 sn); yedek model `gemini-flash-latest` (düşük akıl yürütme çabasıyla, birincil hata verirse devreye girer). Sağlayıcı koda gömülü değildir: `.env` içindeki `LLM_BASE_URL`, `LLM_MODEL` ve `LLM_FALLBACK_*` ile OpenAI uyumlu herhangi bir uç noktaya çevrilebilir.
- **Agent Araçları (Tools):**
  - Olay agent'ı: `describe_clip`, `get_zone_schedule`, `get_location_history`, `verify_multi_frame`, `alert_security_and_management`, `dispatch_emergency_package`, `find_duty_teacher`, `notify_duty_teacher`, `log_incident`
  - Denetim agent'ı: `get_response_stats`, `get_open_incidents`, `get_violations`, `build_report`
  - Örüntü agent'ı: `get_observations`, `open_case_file`, `add_to_case_file`, `adjust_threshold`, `get_clusters`, `build_counselor_report`
- **Çok Adımlı Akış:**
  1. Kamera saniyede yaklaşık 4 kare gönderir. Yerel ön filtre (hareket ölçümü, isteğe bağlı YOLO-World nesne tespiti) yalnızca şüpheli anları ayırır ve tetiklemeden önceki yaklaşık 3 saniyeyi kapsayan 5 karelik bir klip çıkarır; yüzler modele gitmeden önce sunucuda bulanıklaştırılır. Kamera sayfasındaki "agent inceliyor" yazısı olay demek değildir; klibin agent'a gittiğini gösterir.
  2. Olay agent'ı `describe_clip` ile kaydı yorumlatır, ardından bağlamı doğrular: `get_zone_schedule` (o mekânda şu an ne dersi var, hangi nesne olağan), `get_location_history`, gerekirse `verify_multi_frame` ile ikinci bağımsız bakış. Resim atölyesindeki makas bu adımda "tehdit bastırıldı" olur.
  3. Agent seviyeye göre yönlendirme aracını çağırır ve `log_incident` ile tek cümlelik gerekçesini kaydeder.
  4. Orta seviye olayda kimsenin "ilgileniyorum" demesi beklenmez: nöbetçi öğretmen mesajı alır ve gider, sonucu sistem sahnenin kendisinden okur. Kavga 75 saniye boyunca kamerada görülmezse olay kendiliğinden kapanır ve kimseye ihlal yazılmaz. Kavga sürerken süre dolarsa zincir işler: nöbetçi öğretmen → müdür yardımcısı → müdür → ilçe raporu; aşılan her süre ihlal kaydı olur. Kritik olayda ise güvenliğin olayı üstlenmesi beklenir ve olay kendiliğinden kapanmaz.
  5. Örüntü agent'ı aynı yer ve saat diliminde biriken düşük seviyeli gözlemleri inceler, vaka dosyası açar; rehber öğretmenin "geçerli / asılsız" kararı o konumun eşiğini değiştirir.
- **Bellek:** Olay kaydı (her olay, gerekçe, süreler), gözlem deposu (yer ve saat dilimine göre), geri bildirim deposu (rehber öğretmen kararlarıyla ayarlanan eşikler).
- **Kodda zorlanan kurallar (modele bırakılmaz):**
  - Kritik seviye iki bağımsız sinyal gerektirir; tek sinyalle gelen alarm isteği reddedilir.
  - Model yanıt vermezse veya karar vermeden durursa olay kaybolmaz; "manuel inceleme" olarak müdür yardımcısına düşer.
  - Müdahale süreleri deterministik bir zamanlayıcıyla işler; bir güvenlik süresi LLM sağlayıcısının ayakta olmasına bağlı olamaz.
  - Orta seviye (kavga) bildirimi, görüntü tarifinde en az iki kişi arasında fiziksel çatışma yoksa reddedilir; tek kişinin el hareketi kavga sayılmaz.
  - Kişi sayısı yalnızca olaya karışanları sayar; çevredekiler ayrı tutulur.
  - Aynı konumda 3 dakika içinde aynı seviyede açık olay varsa yeni klip o olaya eklenir, ikinci alarm gitmez.
  - 112 hiçbir zaman otomatik aranmaz.

## Teknoloji Yığını ve Sunucu Yayını

- **Frontend:** React 18, Vite, TypeScript; Radix UI (sekme, anahtar, ipucu), Motion (animasyon), Phosphor Icons, Sonner (bildirim), NumberFlow (canlı sayaç); Archivo ve Martian Mono yazı tipleri (siteyle birlikte sunulur)
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2, OpenCV (YuNet yüz tespiti), httpx
- **Veritabanı:** PostgreSQL 16. Şema Alembic göçleriyle sürümlenir ve açılışta uygulanır (`backend/app/migrations/`).
- **Deploy Yöntemi:** Docker Compose (PostgreSQL + API + Caddy + yedekleme). Veritabanı 6 saatte bir sıkıştırılmış olarak yedeklenir, 7 günden eski yedekler silinir (`deploy/backup.sh`). Sunucuda güvenlik duvarı yalnızca 22, 80 ve 443 numaralı kapıları açar; güvenlik güncellemeleri otomatik kurulur. Caddy statik arayüzü sunar ve `/api` ile WebSocket'i API'ye yönlendirir.
- **Kullanılan Hazır Template / Starter / MCP (varsa):** Hazır şablon kullanılmadı. Geliştirmede Claude Code kullanıldı. Üçüncü taraf bileşenler: OpenCV Zoo YuNet yüz tespit modeli (`backend/app/vision/models/`, MIT lisansı); isteğe bağlı Ultralytics YOLO-World (AGPL-3.0 lisansı, yalnızca `WITH_YOLO=1` ile kurulur).

## Kurulum ve Çalıştırma (Lokal)

1. `.env.example` dosyasını `.env` olarak kopyalayıp gerekli anahtarları girin (`POSTGRES_PASSWORD`, `JWT_SECRET`, `WEBHOOK_SECRET`, `SEED_PASSWORD`, `LLM_*`).
2. Docker ile tamamını başlatın:
   - `docker compose up -d --build`
   - Uygulama `http://localhost` adresinde açılır.
3. Docker olmadan geliştirme:
   - Backend: `cd backend && uv sync && SEED_PASSWORD=nobetci-demo-2026 uv run uvicorn app.main:app --port 8000` (ayar verilmezse SQLite kullanır)
   - Frontend: `cd frontend && npm install && npm run dev` → `http://localhost:5173`
4. Kontroller:
   - `cd backend && uv run ruff check . && uv run pytest`
   - `cd frontend && npm run lint && npm test && npm run build`

Sunucuda alan adıyla HTTPS açmak için `.env` içine `SITE_ADDRESS=http://group2.gdgoncampusyu.com, group2.gdgoncampusyu.com` yazın; Caddy sertifikayı kendisi alır.

## Personel Yönetimi

Müdür ve müdür yardımcısı **Yönetim paneli → Nöbet ve personel** sekmesinden personel ekler ve siler; kayıtlar veritabanındaki `users` tablosunda tutulur. Parolasız eklenen kişi yalnızca bildirim alır, parola verilirse (en az 8 karakter) kendi ekranına giriş yapabilir. Olay kaydında adı geçen (görevlendirilen, üstlenen, 112'yi arayan) kişi silinemez; müdahale kaydı bozulmasın diye bunun yerine "Yerinde değil" olarak işaretlenir. Kişi kendi hesabını silemez.

## Yerel ön filtre: model yalnızca gerektiğinde

Soru: yapay zekâ 7/24 bütün kameraları mı izler? Hayır olmalı. Kameraları ücretsiz yerel kod izler; model yalnızca yeni bir durumda, yüzleri bulanık birkaç kareyle danışılan uzmandır. Tasarım `docs/superpowers/specs/2026-12-19-local-prefilter-design.md` dosyasındadır, uygulama `feat/local-prefilter` dalındadır:

- Hareket ölçümü ve yüz bulanıklaştırma her karede çalışır; hareket yoksa başka hiçbir şey çalışmaz.
- Hareket varsa okul sınıflarıyla sabitlenmiş YOLO-World modeli (ONNX, torch gerektirmez, ~40 ms/kare) kişileri ve tehlikeli nesneleri bulur.
- Kadrajda kişi yoksa model hiç çağrılmaz: boş koridor, kapı, ışık değişimi ve gece bedavadır.
- Kişi varsa model yalnızca yeni bir durumda çağrılır: kadraja yeni biri girdiğinde, iç içe iki kişide yoğun hareket sürdüğünde, biri yere düştüğünde ya da yerel model silah gördüğünde. Model "normal" dediği sahneyi 1 dakikadan 5 dakikaya uzayan aralıklarla yeniden kontrol eder.
- İlk görüntü çağrısı açıkça "normal" derse olay ajan çalışmadan kapanır (yaklaşık 6 çağrı yerine 1).
- Ölçüm: demo videolarında kişi tespiti telefon ekranı üzerinden de çalıştı; silah tespiti ise telefon ekranında başarısız oldu. Bu yüzden silah kararı yerel modele değil büyük modele bırakılır.

## Gizlilik

- Yüz tanıma, kimlik tespiti ve öğrenci bazında profil yoktur. Örüntüler kişiye göre değil, yer ve saat dilimine göre tutulur.
- Ham kare diske yazılmaz ve sunucudan çıkmaz. Modele yalnızca yüzü bulanıklaştırılmış kare gider.
- Tehdit yoksa kare bellekten atılır; veritabanında yalnızca metin kaydı kalır. Doğrulanan olaylarda tek bir bulanık kanıt karesi saklanır; saklama süresi (varsayılan 30 gün) dolan kareler saatte bir çalışan bir iş tarafından silinir.
- İlçe yetkilisi yalnızca sayıları görür; hiçbir görüntüye erişemez.

## Bilinen Kısıtlar (varsa)

- **112 gönderimi simülasyondur.** 112'nin otomatik ihbar için açık bir arayüzü yoktur ve asılsız ihbar suçtur. Acil durum paketi yalnızca `/112` adresindeki "Simülasyon Modu" konsoluna düşer; "112'yi ara" tuşu çağrıyı gerçekten başlatmaz, kimin ne zaman bastığını kaydeder.
- **Görüntüler canlandırmadır.** Demoda yalnızca takım üyelerinin oynadığı sahneler ve kurgu videolar (film, dizi, stok) kullanılır; gerçek okul veya öğrenci görüntüsü kullanılmaz.
- **Canlı kamera HTTPS ister.** Tarayıcılar kameraya yalnızca HTTPS veya localhost üzerinde izin verir. HTTP adresinde `/kamera` sayfası video yükleme ile çalışır.
- **Yüz bulanıklaştırma kimliği tamamen gizlemez.** Kıyafet ve beden görünür kalır; çok küçük veya arkası dönük yüzler kaçabilir.
- **Nesne tespiti isteğe bağlıdır.** `WITH_YOLO=0` iken ön filtre yalnızca hareket ölçer; kritik karar için gereken iki sinyal bu durumda görüntü modelinin iki bağımsız değerlendirmesinden gelir.
- **Kritik olayda telefonla arama yoktur.** 30 saniyede üstlenilmeyen kritik alarm ekranlarda tekrarlanır ve zincirde yükselir; yönetimi telefonla arayan bir servis bağlı değildir.
- **WhatsApp bildirimi demoda üçüncü taraf bir servisle çalışır.** Kritik olay güvenlik ve yönetime, orta seviye olay nöbetçi öğretmene, yükseltmeler sıradaki role WhatsApp mesajı gönderir (mesajda görüntü yok; konum, olay türü ve bağlantı var). Demoda gönderim CallMeBot üzerinden yapılır: yalnızca kendi telefonundan izin mesajı atan numaralara gider, teslimat bir iki dakika gecikebilir ve metin o servisin sunucusundan geçer; gerçek okul kullanımı için uygun değildir. Resmî yollar da kodda hazırdır ve gerçek hesapla denendi ama hesap onayı gerektirdi: Twilio deneme hesabı serbest metni reddetti (`21654 ContentSid Required`), Meta WhatsApp Cloud API yeni işletme hesabını kilitledi (`131031 Business Account locked`). CallMeBot bir numaraya 4 saatte yalnızca 16 mesajı hemen iletir, fazlasını sıraya alıp geciktirir. Bu yüzden aynı numarayı paylaşan personele mesaj bir kez gider, bir olay için mesaj almış numaraya o olayın yükseltmeleri tekrar gönderilmez ve servis yoğunluk hatası verirse gönderim 3 ve 8 saniye sonra yeniden denenir. Panel bildirimleri ve nöbetçi öğretmenin görev bağlantısı WhatsApp'tan bağımsız çalışır.
- **Telefondan video oynatma bir demo ayarıdır.** `SCREEN_REPLAY_DEMO=true` iken kameraya tutulan ekrandaki görüntü sahnenin kendisi sayılır. Gerçek kullanımda kapalı olmalıdır; açıkken ekranda gösterilen herhangi bir görüntü olay üretebilir.
- **Sınıflandırma bir dil-görüntü modelinin yorumudur.** Yanlış alarm ve kaçan olay mümkündür; sistem bu yüzden her kararı gerekçesiyle kaydeder ve son kararı insana bırakır. Bıçaklı kritik senaryo otomatik testlerle doğrulanmıştır; gerçek modelle sınırlı sayıda sahnede denenmiştir.
- **Tek sunucu, tek süreç.** Kamera kare tamponu, tetikleme sayaçları, giriş denemesi sınırı ve canlı bildirim kanalı API sürecinin belleğindedir. API yeniden başlarsa o anki klipler kaybolur ve ikinci bir sunucu eklenemez; ölçeklemek için bu durumun Redis gibi ortak bir depoya taşınması gerekir. Her güncelleme siteyi yaklaşık yarım dakika kapatır.
- **Yedekler aynı sunucudadır.** Diskin kendisi kaybolursa yedekler de gider; başka bir yere kopyalama kurulmamıştır.
- **Oturum anahtarı tarayıcının yerel deposunda tutulur** ve canlı bağlantıda adres satırında taşınır. Sayfaya sızan bir betik anahtarı okuyabilir; `HttpOnly` çereze geçiş yapılmamıştır. Demo hesapları ortak bir parolayla açılır; iki adımlı doğrulama yoktur.
- **İzleme sınırlıdır.** Kapsayıcı sağlık denetimi veritabanını da yoklar ve hatalar kayda geçer, ama hata takibi ve uyarı servisi bağlı değildir.
- **Canlı sürümde model çağrısı hareketle tetiklenir.** Bir kamera 20 saniyede en fazla bir klip gönderir (klip başına 3-5 model isteği); günlük kota sınırı yoktur. Kota biterse olaylar "manuel inceleme" olarak yönetime düşer. Modelin yalnızca yeni bir durumda çağrıldığı yerel ön filtre `feat/local-prefilter` dalında geliştiriliyor (aşağıdaki "Yerel ön filtre" bölümü); canlıya henüz alınmadı.
- **Testler kuralları doğrular, modelin isabetini değil.** 101 backend testi yazılmış senaryolu sahte bir modelle çalışır; gerçek modelin doğruluk ve yanlış alarm oranı ölçülmemiştir. Arayüzün uçtan uca tarayıcı testi yoktur.
- **"Kavga bitti" kararı kameranın gördüğüne dayanır.** Kavga kadraj dışına taşınırsa ya da kamera o anı kaçırırsa olay bitmiş sayılabilir; bu yüzden olay kaydı silinmez, yönetim panelinde görünür kalır ve bir yetkili sonradan not ekleyip kapatır.
- **Süreler öneridir** (kritik 30 sn, nöbetçi öğretmen 3 dk, müdür yardımcısı ve müdür 2 dk). Demoda kısaltılabilir; geçerli değerler arayüzün üst çubuğunda yazar.
- **Hukuki inceleme yapılmamıştır.** Gerçek öğrencilerle kullanım KVKK kapsamında hukuki değerlendirme ve bakanlık izni gerektirir.

Ürün gereksinimleri: [`docs/PRD.md`](docs/PRD.md)
