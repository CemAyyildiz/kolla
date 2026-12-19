# Nöbetçi PRD

Dec 19, 2026 · @cem

## Özet

Nöbetçi, okulun kamera görüntülerini izler, tehlikeli olayları ciddiyetine göre sınıflar ve her olayı saniyeler içinde doğru kişiye iletir. Ayrıca personelin ne kadar hızlı müdahale ettiğini ölçer ve ele alınmayan olayları ilçe milli eğitim müdürlüğüne raporlar.

Ürün, GDG Agentic Hackathon (tema: Eğitim) için bir takım projesidir. Bu PRD, takımın ne geliştireceğini ve neyin simülasyon olarak kalacağını tanımlar.

Nöbetçi, güvenlik görevlisinin veya öğretmenin yerini almaz ve her saldırıyı engellediğini iddia etmez. Onlarca kameraya aynı anda bakamayan okul yönetimine saniyeler kazandıran bir erken uyarı ve karar destek katmanıdır; kör noktada kalan veya gizlenen tehdidi göremez.

- **Kritik olaylar** (silah, bıçak, yaralanmalı kavga) güvenlik görevlisine, müdüre ve müdür yardımcılarına aynı anda sesli alarmla bildirilir; 112 için acil durum paketi hazırlanır.
- **Orta seviye olaylar** (yaralanmasız kavga) en yakın nöbetçi öğretmene gider; yanıt gelmezse müdür yardımcısına, sonra müdüre yükselir.
- **Düşük seviye olaylar** (olası zorbalık) rehber öğretmen için bir vaka dosyasında birikir.
- **Yanıtsız kalan olaylar** ilçe müdürlüğüne giden raporda ihlal kaydına dönüşür.

## Problem ve kanıt

Okullar her koridoru ve bahçeyi kameraya kaydediyor, ama olay yaşanırken görüntüleri izleyen kimse yok. Kayıtlara zarar oluştuktan sonra bakılıyor. Bundan üç boşluk doğuyor.

1. **Anlık tespit yok.** Bir kavga ya da silah, ancak yakında bir yetişkin varsa fark ediliyor.
2. **Zorbalık görünmez kalıyor.** Zorbalık tek bir an değil, tekrar eden bir örüntüdür; tek bir görüntü onu kanıtlamaz ve görüntüleri birbirine bağlayan kimse yoktur.
3. **Hesap verebilirlik izi yok.** Bir olay görmezden gelindiğinde ya da geç ele alındığında bunu kaydeden bir şey olmadığı için ilçe müdürlüğü durumu yalnızca şikâyetlerden veya basından öğreniyor.

Aşağıdaki rakamlar, bağlantısı verilen sayfaların arama özetlerinden alınmıştır. Takım raporların tam metnini açmadı; her rakam sunumdan önce doğrulanmalıdır.

| Gösterge | Rakam | Kaynak |
| --- | --- | --- |
| Zorbalık, okul güvenliği ve aidiyet | Millî Eğitim Bakanı’nın açıklamasına göre PISA 2022’de 2018’e kıyasla kötüleşti | [Bianet](https://bianet.org/haber/bakan-tekin-pisa-yi-degerlendirdi-turkiye-uc-alanda-siralamasini-yukseltti-289188) |
| Okul disiplinini stres kaynağı sayan müdürler | %63 | [OECD TALIS 2024, müdürler](https://www.oecd.org/en/publications/the-value-of-school-principals-in-talis-2024_8359283e-en/turkiye_ee19e264-en.html) |
| Rehberlik kapasitesi | Rehber öğretmen başına yaklaşık 450 öğrenci; resmî kaynağı olmayan bir rakam | [Posta](https://www.posta.com.tr/egitim-kariyer/450-ogrenciye-1-rehber-bu-yuk-nasil-hafifler-2988329) |
| Lise öğrencilerinde olası depresyon | Tek ilçede 680 öğrenciyle yapılan çalışmada %33 (2017-2018) | [DergiPark](https://dergipark.org.tr/tr/download/article-file/5698153) |

Açık soru: okullardaki şiddet olaylarına dair ulusal bir sayı bulunamadı. Sunumda ya böyle bir sayı gerekir ya da yayımlanmadığı söylenmelidir.

## Hedefler, kapsam dışı kalanlar ve başarı ölçütleri

**Hedefler**

- Kritik bir olayı, kamerada göründüğü andan itibaren 10 saniyenin altında tespit edip ilgililere bildirmek.
- Her olayı ciddiyetine göre yalnızca ilgili role göndermek; böylece 112 ve yönetim gereksiz yere meşgul edilmez.
- Tekrar eden düşük seviyeli gözlemleri, hiçbir öğrencinin kimliğini belirlemeden rehber öğretmen için vaka dosyasına dönüştürmek.
- Müdahale sürelerini kaydetmek ve yanıtsız kalan olayları ilçe müdürlüğüne kadar yükseltmek.

**Kapsam dışı**

- Yüz tanıma veya ismi belli öğrencilerin takibi.
- Kesintisiz görüntü saklama. Yalnızca doğrulanan olayın bulanıklaştırılmış kanıt karesi tutulur.
- Disiplin kararları. Agent raporlar, kararı insanlar verir.
- 112’yi gerçekten aramak. İhbar hazırlanır; gönderim adımı simüle edilir ya da bir insana bırakılır.
- Okul yönetiminin, bildirilen bir olaya geç müdahale etmesi veya hiç etmemesi dışındaki usulsüzlüklerini tespit etmek.

**Başarı ölçütleri**

| Ölçüt | Hedef |
| --- | --- |
| Kritik olayın kamerada görünmesinden uyarının ulaşmasına kadar geçen süre | 10 saniyenin altında |
| Canlandırma test setinde kaçırılan kritik olay | 0 |
| Canlandırma test setinde yanlış kritik alarm | 0 |
| Nöbetçi öğretmenin 3 dakika içinde üstlendiği orta seviye olaylar | %90 |
| Rehber öğretmenin geçerli bulduğu vaka dosyaları | %60 veya üzeri |
| Güvenlik veya yönetimin 30 saniye içinde üstlendiği kritik olaylar | %100 |

Canlandırma test seti, takımın kendi çektiği görüntülerden oluşur. Kaç görüntü içereceği açık bir sorudur.

## Kullanıcılar ve personalar

Nöbetçi’nin yedi aktörü vardır: okulda olaya müdahale eden dört rol, okul dışında acil çağrıyı karşılayan 112, ve olay sonrasında çalışan iki rol.

| Persona | Rol | Olay anındaki görevi | Kullandığı ekran |
| --- | --- | --- | --- |
| Kemal Aksoy | Güvenlik görevlisi | Kritik olayda ilk fiziksel müdahale; 112 çağrısını başlatma | Güvenlik ekranı (giriş kulübesi, sesli alarm) |
| Murat Kaya | Nöbetçi öğretmen | Orta seviye olayda olay yerine giden ilk kişi | Telefonundaki personel kanalı |
| Zeynep Arslan | Müdür yardımcısı | Nöbetçi öğretmen yanıt vermezse devralma; müdür yokken vekâlet | Yönetim paneli ve personel kanalı |
| Ayşe Demir | Müdür | Kritik olayda komuta; her olayın nihai sorumlusu | Yönetim paneli |
| 112 çağrı karşılayıcı | Acil çağrı merkezi | İhbarı alıp ekip yönlendirme | Sisteme girmez; acil durum paketini alır |
| Selin Aydın | Rehber öğretmen | Olay anında görevi yok; sonrasında zorbalık dosyalarını değerlendirir | Rehberlik ekranı |
| Hakan Yıldız | İlçe milli eğitim yetkilisi | Olay anında görevi yok; okulların müdahale performansını izler | İlçe ekranı |

### Kemal Aksoy, güvenlik görevlisi

- **Bağlam:** Giriş kulübesinde oturur, önünde onlarca kamera görüntüsü vardır ve hepsine aynı anda bakamaz. Giriş çıkışla ilgilenirken koridordaki olayı kaçırır.
- **İhtiyacı:** Hangi kameraya bakması gerektiğini anında bilmek; tehdidin türünü ve yerini olay yerine varmadan öğrenmek.
- **Üründen aldığı:** Kritik olayda sesli alarm, ilgili kameranın görüntüsü tam ekran, konum ve tehdit türü. Tek tuşla “müdahale ediyorum” ve tek tuşla 112 çağrısını başlatma.
- **Sorumluluğu:** Kritik uyarıyı 30 saniye içinde üstlenir.
- **Dikkat:** Her okulda güvenlik görevlisi yoktur. Yoksa bu rolü nöbetçi müdür yardımcısı üstlenir.

### Murat Kaya, nöbetçi öğretmen

- **Bağlam:** Teneffüste koridor veya bahçe nöbetindedir, elinde yalnızca telefonu vardır. Bir noktadayken başka bir noktadaki olayı göremez.
- **İhtiyacı:** Olay sürerken doğru yere yönlendirilmek; neyle karşılaşacağını önceden bilmek.
- **Üründen aldığı:** Personel kanalında konum, olay türü ve görüntü karesi içeren mesaj. Tek dokunuşla “ilgileniyorum” ve olay sonrası “çözüldü” yanıtı.
- **Sorumluluğu:** Orta seviye olayı 3 dakika içinde üstlenir.
- **Dikkat:** Kritik olayda silahlı kişiye yönlendirilmez; kanala yalnızca “öğrencileri uzaklaştırın” uyarısı düşer.

### Zeynep Arslan, müdür yardımcısı

- **Bağlam:** Disiplin ve nöbet işlerinden sorumludur; gün içinde odasında veya koridorlardadır. Okulda birden fazla müdür yardımcısı olabilir.
- **İhtiyacı:** Nöbetçi öğretmenin ulaşamadığı olayları kaçırmamak; hangi olayın kimde olduğunu görmek.
- **Üründen aldığı:** Açık olaylar listesi, üstlenilmemiş olaylar için yükseltme bildirimi, nöbet çizelgesi yönetimi, olay kapatma.
- **Sorumluluğu:** Kendisine yükseltilen olayı 2 dakika içinde üstlenir. Müdür okulda değilse kritik olayda onun yerine geçer.

### Ayşe Demir, müdür

- **Bağlam:** Okulda olan her şeyden hukuken sorumludur, ama gününün çoğu toplantı ve evrakla geçer. Olayları çoğu zaman sonradan öğrenir.
- **İhtiyacı:** Ciddi olayları anında öğrenmek, hiçbir olayın sahipsiz kalmadığını görmek ve gerektiğinde ilçeye hesap verebilmek.
- **Üründen aldığı:** Kritik uyarılar, canlı olay akışı, agent karar izi, haftalık rapor, yer ve saate göre sıcaklık haritası.
- **Sorumluluğu:** Zincirin son halkasıdır. Müdüre kadar yükselip yine yanıtsız kalan olay ilçe raporuna ihlal olarak düşer.

### 112 çağrı karşılayıcı

- **Bağlam:** Okulu tanımaz, olayı görmez ve saniyeler içinde hangi ekibi göndereceğine karar vermek zorundadır. Panik içindeki arayandan eksik bilgi alır.
- **İhtiyacı:** Kısa, doğrulanabilir ve standart bir ihbar: nerede, ne oluyor, kaç kişi, yaralı var mı, kiminle iletişim kurulacak.
- **Üründen aldığı:** Acil durum paketi. Sisteme giriş yapmaz; paketi arayan yetkili aktarır.
- **Demodaki karşılığı:** “Simülasyon Modu” etiketli 112 konsolu.

Acil durum paketinin içeriği:

| Alan | Örnek |
| --- | --- |
| Okul adı ve açık adres | Örnek Ortaokulu, tam adres |
| Bina içi konum | B blok, 2. kat, doğu koridoru |
| Tehdit türü | Kesici alet tespit edildi |
| Kişi sayısı | Görüntüde 4 kişi, 1 kişi yerde |
| Yaralanma | Görünür yaralanma var |
| Zaman | 13:45:12 |
| Kanıt | Yüzleri bulanıklaştırılmış görüntü karesi |
| İletişim | Arayan yetkilinin adı ve telefonu |
| Güncelleme | Sahne değiştikçe eklenen kısa notlar |

### Selin Aydın, rehber öğretmen

- **Bağlam:** Yüzlerce öğrenciye tek başına bakar. Zorbalığı çoğu zaman mağdur veya veli şikâyet ettiğinde, yani geç öğrenir.
- **İhtiyacı:** Bütün gün görüntü izlemeden erken işaretleri görmek; nerede ve ne zaman yoğunlaştığını bilmek.
- **Üründen aldığı:** Tekrar eden gözlemlerden oluşan zaman çizelgeli vaka dosyaları, haftalık önleyici rapor.
- **Sorumluluğu:** Her dosyayı “geçerli” veya “asılsız” olarak işaretler; bu karar sistemin eşiğini ayarlar.

### Hakan Yıldız, ilçe milli eğitim yetkilisi

- **Bağlam:** Onlarca okuldan sorumludur ve bir okuldaki sorunu ancak şikâyet veya haber olduğunda duyar.
- **İhtiyacı:** Okulları aynı ölçütle karşılaştırmak; müdahale etmeyen yönetimi erken görmek.
- **Üründen aldığı:** Okul bazında olay sayısı, ortalama müdahale süresi ve ihlal kayıtları. Görüntü görmez.

Öğrenciler ve veliler kullanıcı değil, etkilenen taraflardır. Sisteme giriş yapmazlar; sistemin onlar hakkında neyi tutabileceğini gizlilik bölümü belirler.

## Seviye modeli ve yönlendirme kuralları

Her olay üç seviyeden birini alır; kime, hangi sırayla haber verileceğini yalnızca bu seviye belirler.

| Seviye | Tetikleyiciler | İlk bildirilen | İletim | Yükseltme |
| --- | --- | --- | --- | --- |
| Kritik | Bıçak, ateşli silah veya başka tehlikeli alet; görünür yaralanmalı kavga | Güvenlik görevlisi, müdür ve müdür yardımcıları aynı anda; 112 için acil durum paketi | Sesli alarm ve tam ekran uyarı. Demoda paket “Simülasyon Modu” etiketli 112 konsoluna düşer; gerçek kullanımda yetkili tek tuşla 112 çağrısını başlatır | 30 saniyede kimse üstlenmezse alarm tekrarlanır ve tüm yönetim telefonla aranır; agent sahneyi izlemeyi sürdürür ve paketi günceller |
| Orta | Yaralanmasız kavga veya itişme | Olay yerine en yakın nöbetçi öğretmen | Personel kanalında konum ve görüntü karesiyle anında mesaj | 3 dakikada üstlenilmezse müdür yardımcısına, 2 dakika daha geçerse müdüre; yaralanma görülürse Kritik seviyeye |
| Düşük | Olası zorbalık: çevrelenen bir öğrenci, eşyası alınan öğrenci, tekrarlayan itme | Rehber öğretmen | Anlık değil; vaka dosyasına eklenir | Aynı yer ve saat diliminde tekrarlar eşiği aşınca dosya açılır |

**Olay anında kim ne görür**

| Rol | Kritik | Orta | Düşük |
| --- | --- | --- | --- |
| Güvenlik görevlisi | Sesli alarm, kamera tam ekran, 112 tuşu | Bilgi amaçlı bildirim | Bildirim yok |
| Nöbetçi öğretmen | “Öğrencileri uzaklaştırın” uyarısı | Konum ve kare içeren görev mesajı | Bildirim yok |
| Müdür yardımcısı | Tam ekran uyarı, 112 tuşu | Yalnızca yükseltme olursa | Bildirim yok |
| Müdür | Tam ekran uyarı, 112 tuşu | Yalnızca ikinci yükseltmede | Bildirim yok |
| 112 | Acil durum paketi | Bildirim yok | Bildirim yok |
| Rehber öğretmen | Olay kapandıktan sonra özet | Olay kapandıktan sonra özet | Vaka dosyası |
| İlçe yetkilisi | Haftalık raporda | Haftalık raporda | Görmez |

**Kurallar**

- Agent, atadığı her seviye için gerekçesini tek cümleyle yazmak zorundadır.
- Kritik uyarı iki sinyal gerektirir: nesne veya yaralanma dedektörü ile görüntü modelinin kayıt üzerindeki doğrulaması.
- Agent, seviye atamadan önce bağlamı doğrular: mekânın ders programı, konumun geçmişi, önceki ve sonraki kareler.
- 112 çağrısını başlatma yetkisi güvenlik görevlisi, müdür yardımcıları ve müdürdedir. Biri başlattığında diğerlerinin ekranında “112 arandı” görünür; çağrı ikinci kez yapılmaz.
- Okulda güvenlik görevlisi yoksa veya o an yerinde değilse, onun rolü nöbetçi müdür yardımcısına geçer.
- Düşük seviyeli olaylar tek başına yönetime veya 112’ye bildirim göndermez.
- Rehber öğretmenin vaka dosyası hakkındaki kararı (geçerli veya asılsız) o konumun eşiğini ayarlar.
- Müdahale süresini aşan her adım, o adımın sorumlusu adına kaydedilir. Zincirin sonunda da yanıtsız kalan olay ilçe raporunda okul yönetiminin ihlali olarak görünür.

Süreler (30 saniye, 3 dakika, 2 dakika) öneridir; okul yönetimiyle doğrulanmalıdır.

## Fonksiyonel gereksinimler

P0 çalışan ürün için zorunludur, P1 konsepti tamamlar, P2 isteğe bağlıdır.

| No | Bileşen | Gereksinim | Öncelik |
| --- | --- | --- | --- |
| F1 | Kamera girişi | Tarayıcı kamerasını ve yüklenen kısa video dosyalarını kabul eder; her kameranın adlandırılmış bir konumu vardır | P0 |
| F2 | Ön filtre | Kareleri hafif bir dedektörle silah, yerde yatan kişi, kalabalıklaşma ve ani hareket için tarar; yalnızca şüpheli anları iletir | P0 |
| F3 | Yüz bulanıklaştırma | Kare bulut modeline gitmeden önce sunucuda yüzleri algılar ve bulanıklaştırır; model hiçbir yüzü görmez | P0 |
| F4 | Olay agent’ı | Bulanıklaştırılmış kısa kaydı görüntü modeline gönderir, bağlam araçlarını çağırır, seviye ve tek cümlelik gerekçe atar | P0 |
| F5 | Bağlam doğrulama | Agent karar vermeden önce mekânın ders programına, konumun olay geçmişine ve önceki-sonraki karelere bakar; tehdit değilse “bastırıldı” olarak kaydeder | P0 |
| F6 | Yönlendirme | Seviyeye ve role göre doğru aracı çağırır: güvenlik ve yönetim alarmı, acil durum paketi, nöbetçi öğretmen mesajı veya vaka dosyası notu | P0 |
| F7 | Acil durum paketi | Okul adresi, bina içi konum, tehdit türü, kişi sayısı, yaralanma, zaman, kanıt karesi ve iletişim bilgisini içeren paketi üretir; “Simülasyon Modu” etiketli 112 konsoluna webhook ile gönderir | P0 |
| F8 | Güvenlik ekranı | Kritik olayda sesli alarm verir, ilgili kamerayı tam ekran açar; “müdahale ediyorum” ve 112 çağrısını başlatma tuşlarını sunar | P0 |
| F9 | Personel kanalı | Orta seviye olayı nöbetçi öğretmene konum ve kareyle gönderir; “ilgileniyorum” ve “çözüldü” yanıtlarını kabul eder. Kritik olayda “öğrencileri uzaklaştırın” uyarısı gönderir | P0 |
| F10 | Olay kaydı | Her olayı seviye, gerekçe, konum, zaman, üstlenen kişi, her adımın süresi ve durum bilgisiyle saklar; bastırılan alarmlar yalnızca metin olarak tutulur | P0 |
| F11 | Yönetim paneli | Müdür ve müdür yardımcıları için canlı akış, açık olaylar, kimin üstlendiği, 112 tuşu, kapatma işlemi ve haftalık rapor | P0 |
| F12 | Agent karar izi | Agent’ın çağırdığı araçları ve her adımdaki gerekçesini arayüzde canlı gösterir | P0 |
| F13 | Denetim agent’ı ve yükseltme zinciri | Müdahale sürelerini izler; üstlenilmeyen olayı nöbetçi öğretmenden müdür yardımcısına, oradan müdüre yükseltir; aşılan her adım için ihlal kaydı açar | P1 |
| F14 | 112 çağrı durumu | Yetkililerden biri 112 çağrısını başlattığında diğer ekranlarda “112 arandı” gösterir ve ikinci çağrıyı engeller | P0 |
| F15 | İlçe raporu | Okul bazında olay sayısı, ortalama müdahale süresi ve ihlaller; görüntü içermez | P1 |
| F16 | Örüntü agent’ı | Düşük seviyeli gözlemleri yer ve saat dilimine göre gruplar; eşik aşılınca rehber öğretmene vaka dosyası açar | P1 |
| F17 | Rehber öğretmen ekranı | Zaman çizelgeli vaka dosyaları; geçerli veya asılsız olarak işaretleme | P1 |
| F18 | Rehberlik haftalık raporu | Gerginliğin hangi koridorda ve hangi teneffüste kümelendiğini gösterir, önleyici pedagojik adım önerir | P1 |
| F19 | Nöbet çizelgesi | Müdür yardımcısı nöbet yerlerini ve saatlerini girer; agent olay yerine en yakın nöbetçi öğretmeni buradan bulur | P1 |
| F20 | Vekâlet kuralı | Güvenlik görevlisi veya müdür yerinde değilse rolünü nöbetçi müdür yardımcısına devreder | P2 |
| F21 | Sıcaklık haritası | Olayları konum ve saate göre gösterir | P2 |
| F22 | Canlı ihbar güncellemesi | Kritik olay açıkken sahne değişirse acil durum paketini günceller | P2 |
| F23 | RTSP kamera yayını | Gerçek IP kameraların canlı yayınına bağlanır | P2 |

**Roller ve erişim**

- Güvenlik görevlisi güvenlik ekranına, müdür ve müdür yardımcıları yönetim paneline, rehber öğretmen rehberlik ekranına, ilçe yetkilisi ilçe ekranına giriş yapar.
- Nöbetçi öğretmen giriş yapmaz; personel kanalındaki mesaja telefonundan yanıt verir.
- 112 konsolu giriş gerektirmez ve yalnızca simülasyon amacıyla vardır.
- Görüntü karesini yalnızca güvenlik, yönetim ve olayı üstlenen nöbetçi öğretmen görür; ilçe yetkilisi yalnızca sayıları görür.
- Jüri için her role ait hazır test hesabı README dosyasında listelenir.

## Agent mimarisi

![Üç agent tek bir olay kaydını paylaşır](agent-mimarisi.png)

Olay agent’ı her olaya gerçekleştiği anda müdahale eder. Denetim ve örüntü agent’ları sonrasında ortak kayıt üzerinden, her biri kendi zamanlamasıyla çalışır.

| Agent | Ne zaman çalışır | Neye karar verir | Araçlar |
| --- | --- | --- | --- |
| Olay agent’ı | Ön filtre bir kaydı işaretlediğinde | Ne olduğuna, gerçek tehdit olup olmadığına, hangi seviye olduğuna, hangi role haber verileceğine | `describe_clip`, `get_zone_schedule`, `get_location_history`, `verify_multi_frame`, `alert_security_and_management`, `dispatch_emergency_package`, `find_duty_teacher`, `notify_duty_teacher`, `log_incident` |
| Denetim agent’ı | Açık olaylar üzerinde sürekli | Müdahale süresinin dolup dolmadığına ve zincirde sıradaki kişiye yükseltilip yükseltilmeyeceğine | `get_open_incidents`, `escalate_to_next`, `open_violation`, `build_report` |
| Örüntü agent’ı | Düşük seviyeli gözlemler üzerinde belirli aralıklarla | Aynı yer ve saat dilimindeki tekrarların olası zorbalık sayılıp sayılmayacağına ve hangi önleyici adımın önerileceğine | `get_observations`, `open_case_file`, `add_to_case_file`, `adjust_threshold`, `build_counselor_report` |

**Neden agent gerekiyor**

- Olay agent’ı gördüğüne göre araçlar arasında seçim yapar ve kritik olay açıkken sahneyi yeniden kontrol eder.
- Denetim agent’ı zaman içinde durum tutar: bekler, yeniden kontrol eder ve kendi kendine yükseltir.
- Örüntü agent’ı günlere yayılan hafıza üzerinde akıl yürütür ve rehber öğretmenin geri bildirimine göre kendi eşiğini değiştirir.

**Bağlam doğrulama örneği**

Ön filtre, elinde makas olan bir öğrenciyi işaretler. Agent sırayla üç araç çağırır:

1. `get_zone_schedule`: mekân resim atölyesi ve ders saati içinde.
2. `get_location_history`: bu konumda bu hafta olay yok.
3. `verify_multi_frame`: önceki ve sonraki karelerde kaçışma yok, öğrenciler masada çalışıyor.

Sonuç “tehdit bastırıldı” olur, kimseye bildirim gitmez ve karar izi panelde görünür.

**Hafıza**

- Olay kaydı: her olay, seviyesi, gerekçesi, müdahalecisi ve durumu.
- Gözlem deposu: konum ve saat dilimine göre anahtarlanmış düşük seviyeli olaylar.
- Geri bildirim deposu: rehber öğretmen kararları ve yanlış alarm işaretleri; agent’lar karar vermeden önce bunları okur.

## Gizlilik, güvenlik ve hukuki kısıtlar

Sistem çocukların görüntülerini işler; bu yüzden veri yönetimi sonradan eklenen bir konu değil, ürün gereksinimidir.

- **Kimlik tespiti yok.** Yüz tanıma ve öğrenci bazında profil yoktur. Sistem kimin kim olduğunu bilmez; yalnızca anonim eylem ve nesne analizi yapar. Zorbalık örüntüleri yer ve saat dilimine göre tutulur.
- **Yüzler modele gitmeden bulanıklaştırılır.** Kareler bulut modeline gönderilmeden önce sunucuda hafif bir yüz algılayıcıyla (OpenCV veya MediaPipe) bulanıklaştırılır. Bulanıklaştırma kimliği tamamen gizlemez; kıyafet ve beden hâlâ görünür.
- **Asgari saklama.** Tehdit yoksa kare bellekten silinir ve veritabanında yalnızca anonim metin kaydı kalır (örnek: Koridor-2, 13:45, yanlış alarm, bastırıldı). Doğrulanan olaylarda yalnızca bulanıklaştırılmış kanıt karesi saklanır. Saklama süresi açık bir sorudur.
- **Rıza formu çözüm değildir.** Veliye form imzalatmak sistemi hukuka uygun hâle getirmez: okul kaydına bağlanan rıza özgür sayılmaz ve amaç kimlik tespiti olmadan sağlanabiliyorsa yüz tanıma ölçüsüz kalır.
- **Yurt dışına aktarım.** Öğrenci görüntülerini yurt dışındaki bir model sağlayıcıya göndermek KVKK’nın yurt dışına aktarım kurallarına tabidir. Gerçek kullanımda yerel model veya uygun aktarım mekanizması gerekir.
- **Geliştirmede gerçek görüntü yok.** Takım kendi canlandırdığı sahneleri ve kurgu videoları (film, dizi, stok) kullanır. Gerçek okul kameraları için okul ve veli bilgilendirmesi ile hukuki dayanak gerekir.
- **Karar insanda.** Agent kimseye disiplin işlemi uygulamaz. Olayları personel kapatır, her vaka dosyasını rehber öğretmen değerlendirir.
- **Acil hat.** 112’nin otomatik ihbar için açık bir arayüzü yoktur ve asılsız ihbar suçtur. Ürün acil durum paketini hazırlar; gerçek kullanımda çağrıyı yetkili tek tuşla başlatır ya da süreç lisanslı bir alarm izleme merkezi üzerinden yürür.
- **Gizli bilgiler.** API anahtarları, token’lar ve sunucu şifreleri `.gitignore` içinde yer alan `.env` dosyasında tutulur.
- **Aydınlatma metni gerekli ama yeterli değildir.** Veliye aydınlatma yapılması zorunludur (KVKK madde 10), ancak imzalı aydınlatma metni yalnızca bilgilendirmeyi kanıtlar; işlemeyi tek başına hukuka uygun hâle getirmez.
- **Otomatik karara itiraz hakkı.** Kişi, yalnızca otomatik analizle aleyhine çıkan sonuca itiraz edebilir (KVKK madde 11). Bu yüzden agent yalnızca uyarır; öğrenci hakkındaki her sonucu bir insan verir ve itiraz yolu tanımlanır.
- **Zorbalık dosyaları fiilen kişiye bağlanır.** Sistem kimlik tutmasa da rehber öğretmen görüntüdeki çocuğu tanır. Dosyalara yalnızca rehber öğretmen erişir, dosyalar süreli saklanır ve asılsız bulunanlar silinir.
- **Devlet okulunda bakanlık izni gerekir.** Okul bu sistemi kendi kararıyla kuramaz; pilot uygulama için Millî Eğitim Bakanlığı veya il müdürlüğüyle protokol gerekir.

Kişisel Verilerin Korunması Kanunu (KVKK) kapsamında hukuki inceleme yapılmamıştır. Gerçek öğrencilerle herhangi bir kullanımdan önce zorunludur.

## Hackathon teslimi

Jüri; takımın sunucusunda canlı çalışan ürünü, public repoyu ve 5 dakikalık demo ile 3 dakikalık soru-cevabı puanlar. Kod etkinlik günü 11:00’den sonra başlar ve 19:00’da dondurulur.

**Önerilen teknoloji yığını**

| Katman | Seçim | Gerekçe |
| --- | --- | --- |
| Frontend | React ve Vite | Güvenlik, yönetim, rehberlik, ilçe ve 112 konsolu ekranları; WebSocket üzerinden canlı akış |
| Backend | Python ve FastAPI | Video ve tespit kütüphaneleriyle aynı dil |
| Ön filtre | OpenCV ve YOLO-World | Örneklenen karelerde CPU üzerinde çalışır |
| Görüntü modeli | Gemini API ücretsiz katmanı; yedek olarak Ollama üzerinde Moondream | Ücretsiz; yalnızca şüpheli anlarda çağrıldığı için limit yeterli olur |
| Veritabanı | PostgreSQL | Olaylar, vaka dosyaları, ihlaller, kullanıcılar |
| Mesajlaşma | Önce Telegram botu; vakit kalırsa Twilio deneme ortamıyla WhatsApp | Telegram onay gerektirmez |
| Deploy | Takım sunucusunda Nginx arkasında Docker Compose | README şablonuyla uyumlu |
| Yüz bulanıklaştırma | MediaPipe veya OpenCV yüz algılayıcı | Sunucuda çalışır; kare buluta gitmeden önce uygulanır |

**Ücretsiz görüntü modelleri**

İzleme ve yorumlama iki ayrı katmandır. İzleme katmanı sunucuda yerel çalışır ve limiti yoktur; yorumlama katmanı yalnızca ön filtre şüphelendiğinde çağrılır.

| Katman | Model | Ne yapar | Ücret ve limit | Not |
| --- | --- | --- | --- | --- |
| İzleme | YOLO-World | Eğitim gerektirmeden “bıçak”, “silah”, “yerde yatan kişi” gibi kelimelerle nesne arar | Ücretsiz, limitsiz, yerel | Birincil ön filtre |
| İzleme | YOLO (Ultralytics) ve Roboflow Universe modelleri | Kişi ve bıçak tespiti; silah ve kavga için hazır eğitilmiş modeller | Ücretsiz, limitsiz, yerel | AGPL lisanslı; README’de belirtilir |
| İzleme | MediaPipe Pose | İskelet çıkarır; düşme ve itişme kurallarla yakalanır | Ücretsiz, limitsiz, yerel | İsteğe bağlı ek sinyal |
| Yorumlama | Gemini API ücretsiz katmanı | Kısa kaydı yorumlar, seviye ve gerekçe üretir | Ücretsiz; dakika ve gün başına istek limitli | Güncel limit Google AI Studio’dan doğrulanmalı |
| Yorumlama | Groq ücretsiz katmanı | Aynı iş, çok hızlı yanıt | Ücretsiz; günlük limit kaynaklarda çelişkili | Limit Groq konsolundan doğrulanmalı |
| Yorumlama | Ollama üzerinde Moondream, SmolVLM veya Qwen-VL | Aynı iş, tamamen yerel | Ücretsiz, limitsiz | Ekran kartı olmayan sunucuda kare başına birkaç saniye sürebilir |
| Yorumlama | Sponsorun LLM anahtarı | Aynı iş | Etkinlikte sağlanır | Görüntü desteği doğrulanmadı |

Yerel modeller görüntüyü okul ağının dışına çıkarmaz; gizlilik açısından tercih sebebidir.

**Demo senaryosu**

1. Ekran ikiye bölünür: solda ham kamera görüntüsü, sağda modele giden yüzü bulanıklaştırılmış kare.
2. Bir takım üyesi elinde makasla kameraya girer. Agent karar izi panelde akar ve sonuç “tehdit bastırıldı” olur.
3. Aynı üye maket bıçakla tehditkâr biçimde girer. Güvenlik ekranında sesli alarm çalar, yönetim panelinde tam ekran uyarı açılır, acil durum paketi “Simülasyon Modu” etiketli 112 konsolunda belirir. Güvenlik rolündeki üye “müdahale ediyorum” der ve 112 tuşuna basar; yönetim panelinde “112 arandı” görünür.
4. İki üye itişme canlandırır. Nöbetçi öğretmen rolündeki üyenin telefonuna görev mesajı düşer ve olayı üstlenir.
5. İkinci bir itişme yanıtsız bırakılır. Olay önce müdür yardımcısına, sonra müdüre yükselir; yine yanıtsız kalınca ihlal ilçe ekranında görünür. Demoda süreler saniyelere indirilir ve bu ekranda belirtilir.
6. Önceden yüklenmiş canlandırma kayıtları, bir koridor için rehber öğretmen vaka dosyasını ve haftalık önleyici raporu gösterir.

**Demo girdisi seçenekleri**

Sahneyi kameraya ulaştırmanın üç yolu vardır; üçü de hazır tutulur.

| Yöntem | Nasıl | Güçlü yanı | Zayıf yanı | Kullanım |
| --- | --- | --- | --- | --- |
| Canlı canlandırma | Takım üyeleri kamera önünde sahneyi oynar | En inandırıcı; gerçek zamanlı olduğu tartışılmaz | Sahne sınırlıdır; gerçek kavga veya silah gösterilemez | Makas, maket bıçak ve itişme adımları |
| Telefondan kameraya | Telefonda oynatılan video bilgisayar kamerasına tutulur | Okul koridoru, kalabalık, gerçekçi kavga gibi canlandırılamayan sahneler gösterilir; sistem yine canlı kamera akışını işler | Ekran parlaması ve küçük görüntü tespiti zayıflatır; yüzler küçük olduğu için bulanıklaştırma kaçırabilir | Ek sahneler için; önceden denenmiş videolarla |
| Video yükleme | Aynı video dosyası doğrudan sisteme yüklenir | Görüntü kalitesi tam; her seferinde aynı sonucu verir | Canlı kamera izlenimi vermez | Telefon yöntemi sahnede çalışmazsa yedek |

Telefondan kameraya yöntemi için kurallar:

- Yalnızca kurgu görüntü kullanılır: film veya dizi sahnesi, stok video ya da takımın kendi çekimi. Gerçek bir okul olayının veya gerçek çocukların görüntüsü kullanılmaz; aksi hâlde gizlilik bölümündeki taahhüt bozulur.
- Kullanılan her videonun kaynağı README’de belirtilir.
- Telefon parlaklığı en yüksekte, ekran kilidi kapalı, telefon kamerayı dolduracak kadar yakın ve sabit tutulur.
- Her video sunum bilgisayarının kamerasıyla önceden denenir; tutarlı tespit edilmeyen video demoya alınmaz.
- Jüriye yöntemin simülasyon olduğu açıkça söylenir.

**Jüri kriterleri**

| Kriter | Puan | Burada puanı getiren |
| --- | --- | --- |
| Çalışan ürün | 25 | Demonun 1-4. adımları P0 gereksinimlerle sunucuda canlı çalışır; 5. adım denetim agent’ı (P1) tamamlanınca eklenir |
| Altyapı, deploy, güvenlik | 15 | Compose ile deploy, rol bazlı giriş, `.env` içinde gizli bilgiler |
| Kod kalitesi ve agent mimarisi | 15 | Ayrı araçları ve ortak hafızası olan üç agent |
| Kullanıcı deneyimi | 15 | Her rol için tek ve net bir ekran |
| İnovasyon ve eğitim etkisi | 15 | Rehberlik için erken uyarı ve hesap verebilirlik zinciri |
| Sunum ve soru-cevap | 15 | Gizlilik sorularına önceden hazırlanmış yanıtlar |

**Teslim kontrol listesi**

- [ ] README şablonu doldurulmuş public GitHub reposu
- [ ] Takım subdomain’inde, sunumlar bitene kadar erişilebilir canlı URL
- [ ] Güvenlik görevlisi, müdür, müdür yardımcısı, rehber öğretmen ve ilçe yetkilisi için test hesapları
- [ ] “Bilinen Kısıtlar” bölümünde 112 gönderiminin simüle, kayıtların canlandırma olduğu yazılı
- [ ] README içinde mimari akış

## Riskler ve açık sorular

| Risk | Etkisi | Önlem |
| --- | --- | --- |
| Ücretsiz katman limiti demo sırasında doluyor | Olay agent’ı çalışamaz | İkinci sağlayıcı anahtarı hazır tutulur; son yedek yerel Moondream |
| Oyun veya sporun kavga sanılması | Yanlış alarmlar güveni aşındırır | Kritik seviye için iki sinyal kuralı; test setinde olumsuz örnek kayıtlar |
| Jürinin tema uyumunu sorgulaması | Eğitim etkisi puanı düşer | Anlatı güvenlikle değil, rehberliğe erken uyarı hikâyesiyle açılır |
| Soru-cevapta gizlilik itirazları | Sunum puanı düşer | Kimlik tespiti yok, asgari saklama, yalnızca canlandırma görüntü |
| Görüntü modelinin gecikmesi | Uyarılar geç ulaşır | Modelin ne zaman çağrılacağına ön filtre karar verir; kayıtlar birkaç saniyeyle sınırlı tutulur |
| Mesajlaşma entegrasyonunun o gün çalışmaması | Nöbetçi öğretmene görev mesajı gitmez | Görev mesajı yönetim panelinde de görünür; müdür yardımcısı olayı devralır |
| Zorbalığın tek kayıttan gösterilememesi | Örüntü özelliği demoda boş görünür | Birkaç simüle güne yayılmış canlandırma gözlemler önceden yüklenir |
| Gizlenen silah veya kamera kör noktası | Jüri “her saldırıyı yakalar mı” diye sorar | Ürün erken uyarı ve karar destek katmanı olarak sunulur; tam koruma iddia edilmez |
| Yüz bulanıklaştırmanın yüzü kaçırması | Bulanıklaştırılmamış yüz buluta gider | Yüz bulunamayan karede kişi kutusunun üst kısmı bulanıklaştırılır; demoda yalnızca takım üyeleri görünür |
| Okulda güvenlik görevlisi yok veya yerinde değil | Kritik alarmı kimse görmez | Alarm aynı anda müdür ve yardımcılarına da gider; 30 saniyede üstlenilmezse yönetim telefonla aranır |
| Birden fazla yetkilinin aynı anda 112’yi araması | Acil hat gereksiz meşgul edilir | İlk çağrıdan sonra tüm ekranlarda “112 arandı” görünür ve tuş kilitlenir |
| Telefondan kameraya tutulan videonun tespit edilememesi | Demo sahnesi boşa gider | Videolar sunum bilgisayarıyla önceden denenir; aynı dosya yükleme yoluyla yedekte tutulur |

**Açık sorular**

- Takım sunucusunun işlemci, bellek ve ekran kartı özellikleri nedir? Yerel modellerin hızını bu belirler.
- Test seti kaç canlandırma kayıttan oluşacak ve kim çekecek?
- Önerilen müdahale süreleri (kritikte 30 saniye, ortada 3 ve 2 dakika) okul yönetimine göre gerçekçi mi?
- Olay kayıtları ne kadar süre saklanacak?
- Okullardaki şiddet olaylarına dair atıf yapılabilecek, yayımlanmış ulusal bir sayı var mı?
- Gemini ve Groq ücretsiz katmanlarının güncel istek limitleri nedir?
- Güvenlik görevlisi olmayan okullarda kritik uyarının ilk alıcısı kim olacak?
- Kritik olayda yönetimi telefonla arama adımı hangi servisle yapılacak?
