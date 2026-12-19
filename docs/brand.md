# Kolla marka rehberi

## Ad

**Kolla**, "kollamak" fiilinden gelir: birini gözetmek, korumak, ona göz kulak olmak. Ürün önce "Nöbetçi" adını taşıyordu. Bu ad okuldaki "nöbetçi öğretmen" rolüyle karışıyordu: "Nöbetçi, nöbetçi öğretmene görev gönderir" cümlesi kimin kim olduğunu bulanıklaştırıyordu. Kolla kısa, Türkçe ve emir kipinde bir fiildir; okunduğu gibi yazılır.

- Yazımı: metin içinde **Kolla**, logoda küçük harfle **kolla**.
- Slogan: **Her koridoru kollar.** Uzun hâli: *Her koridoru kollar. Doğru kişiye saniyesinde iletir.*
- Tek cümlelik tanım: Kolla, okul kameralarını izleyen, olayı ciddiyetine göre sınıflayan ve saniyeler içinde doğru kişiye ileten bir erken uyarı ve karar destek katmanıdır.

## Fikir

Görsel dil üç gerçek nesneden gelir:

1. **Nöbetçi yeleği.** Reflektif sarı, markanın tek vurgu rengidir. Dikkat isteyen her şeyde kullanılır: birincil düğme, canlı gösterge, etkin menü.
2. **Okul koridoru.** Beton grisi zemin ve sade, işaret levhası gibi okunan yazı.
3. **Gece vardiyası.** Asfalt siyahı; güvenlik ekranı, kamera ve 112 konsolu kontrol odası gibi koyu açılır.

Kolla bir "yapay zekâ ürünü" gibi görünmez; bir güvenlik ekipmanı gibi görünür. Mor gradyan, parıltı, sihirli değnek ve robot ikonu kullanılmaz.

## Logo

İşaret, kamera vizörünün dört köşesi ve ortasında yelek sarısı bir noktadır: *kadrajdaki an*. Köşeler zeminin metin rengini alır, nokta her zaman sarıdır.

- Kaynak: `frontend/src/components/Brand.tsx` (`LogoMark`, `Wordmark`), favicon: `frontend/public/favicon.svg`.
- Canlı bağlantı varken nokta yavaşça yanıp söner (`live`).
- İşaretin çevresinde en az noktanın çapı kadar boşluk bırakılır. İşaret döndürülmez, nokta başka renge boyanmaz.

## Renk

| Ad | Değer | Kullanım |
| --- | --- | --- |
| Yelek | `#D4F22B` | Birincil düğme, canlı gösterge, etkin menü çizgisi, dizin etiketi. Üzerine her zaman asfalt yazılır. |
| Asfalt | `#101311` | Ray (sol menü), gece ekranları, metin. |
| Beton | `#ECEDEA` | Gündüz zemini. |
| Yüzey | `#FBFBFA` | Kart. |
| Tebeşir | `#E7EBE4` | Koyu zemindeki metin. |

Seviye renkleri anlam taşır ve başka amaçla kullanılmaz:

| Seviye | Renk | Not |
| --- | --- | --- |
| Kritik | `#E5322D` | Kenar çubuğu kırmızı-siyah reflektif şerittir. |
| Orta | `#F29D12` | |
| Düşük | `#3166D8` | |
| Manuel inceleme | `#7A4FD1` | |
| Bastırıldı | `#8B918A` | |
| Tamam | `#1E8A4C` | |

Sarı metin rengi olarak beyaz zeminde kullanılmaz (okunmaz). Kırmızı yalnızca kritik durum ve yıkıcı işlem içindir.

## Yazı

- **Archivo** (değişken genişlik). Başlıklar geniş (`font-stretch` %115–125) ve kalın (800–900): okul levhası gibi uzaktan okunur. Gövde normal genişlikte.
- **Martian Mono**, %87,5 genişlikte. Etiketler, saatler, olay numaraları ve araç adları. Büyük harf ve geniş harf aralığı yalnızca bu küçük etiketlerde kullanılır.
- Sayılar her yerde `tabular-nums` ile basılır; geri sayımlar ve istatistikler kayan rakamla (NumberFlow) değişir.

## Motifler

- **Reflektif şerit** (`HazardTape`): 45° sarı-siyah ya da kırmızı-siyah bant. Yalnızca giriş ekranında, 112 simülasyon bandında ve kritik alarmda.
- **Vizör çerçevesi** (`.viewfinder`): kanıt karesi ve kamera görüntüsü dört köşe işaretiyle çerçevelenir; canlıyken `● REC`.
- **Dizin etiketi** (`01 · YÖNETİM`): her sayfa başlığının üstünde.
- **Kat planı** (`Schematic`): giriş ekranında kameraların okulu nasıl kolladığını anlatır.

## Ses ve dil

Kolla sakin, kısa ve kesin konuşur; bir telsiz anonsu gibi.

- Ne olduğunu, nerede olduğunu ve ne yapılacağını söyler: "Olay yerine gitmeyin. Öğrencileri uzaklaştırın."
- Düğmeler fiildir ve kim yaptığını anlatır: "Müdahale ediyorum", "112'yi ara", "Olay bitti, şimdi kapat".
- Abartmaz, korkutmaz, söz vermez. "Her saldırıyı önler" denmez; "erken uyarı ve karar destek" denir.
- Kişiyi değil yeri ve saati anlatır: "Koridor B, 10:20–10:30", "3. sınıftaki öğrenci" değil.
- Simülasyon olduğunu her zaman açıkça söyler.

## Arayüz bileşenleri

| Bileşen | Kütüphane |
| --- | --- |
| Sekmeler, anahtar, ipucu | Radix UI |
| Sayfa ve liste animasyonları, alarm girişi | Motion |
| İkonlar (kalın ağırlık) | Phosphor Icons |
| Bildirimler | Sonner |
| Geri sayım ve istatistik rakamları | NumberFlow |

Tasarım değişkenleri `frontend/src/styles.css` başındaki `:root` ve `.tone-night` bloklarındadır.
