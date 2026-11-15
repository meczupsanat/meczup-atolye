# Video Kurgucusu — sonraki uygulamalı değerlendirme

**Durum: KURGU-01 örnek PCM sesle uygulandı; bağımsız kurgu değerlendirmesi bekliyor.
KURGU-02 döküm hizalama ve KURGU-03 sesli kaba kurgu yerel örneklerle uygulandı; bağımsız kalite incelemesi bekliyor.** PR #3'ün tercih/kapsam ve
onay testleri uygulama davranışını ölçer; kurgu yetkinliği sınavı sayılmaz.
Telefon/üretim testlerindeki sahte WAV/MP4 baytları da dinleme veya kurgu
becerisinin kanıtı değildir.

Mevcut temel: `agent_evaluation` örnek girdi/beklenen çıktı/yöntem sürümü ve
elle değerlendirme kaydeder. `agent_specialization` ile görev bağlamı ve
onaylı iş tanımı sürümü, `company_deliveries` ile teslim dosyası sürümlenir.
Sohbet yolu hâlâ metin kesiti okur; gerçek sesi/video dosyasını dinlediğini
varsayamayız. KURGU-01'in ayrı yerel PCM okuyucusu örnekleri gerçekten çözümler;
bu ölçüm anlamsal dinleme değildir. Değerlendirme bu ayrımı saklamaz.

## KURGU-01 ilk uygulama ve tekrar adımı

Kullanıcı **0.59-test.1** ile gerçek MatePad/telefon üzerinde teslim dosyasını
açtığını, v2 geldiğinde v1 kararının kapandığını ve v2 onayının tablete
yansıdığını bildirdi. Bu bildirim kurgu yetkinliği veya diğer cihaz senaryolarının
geçtiği anlamına gelmez.

Normal yol: **Eşik → Ekip akışı → Ajan değerlendirmeleri → KURGU-01 · Sesinden
sahne planı**. Güncel ve onaylı yerel ses teslimini/sürümünü seç, kaynak giriş ve
çıkışını saniye olarak yaz, brifi ekle. **Sesi yerelde oku ve sahne planını kaydet**
değerlendirme örneğini ve denemeyi birlikte saklar. Eski sürüm, başka eser,
onaysız teslim veya kapalı oda reddedilir. Çıktı aynı bölümde yeniden açılır;
okuma kanıtı JSON olarak indirilebilir. Eserin mevcut kayıtları değiştirilmez.

İlk deneme `test/kurgu01_sample.py` ile oluşturulmuş **18 saniye, 16 kHz,
16-bit mono PCM WAV** kaydıdır. Üç sinüsün karışımı ve kontrollü seviye değişimleri
içerir; özgün Eşik eseri, gerçek vokal veya özel metin değildir. İlk ses v1'i
düzeltmeye gönderilir, farklı v2 dosyası denetlenip onaylanır. Motor gerçekten
`esik-ornek-v2.wav` dosyasını açar:

- Dosyanın SHA-256 özeti: `9028af1ad80587492d8d2588cff034d5370bb3e7286fb1626eb8c6bc9678fea0`.
- İstenen ve okunan aralık **00:03.000–00:15.000**, PCM kareleri
  **[48000, 240000)**; **192000 kare / 384000 bayt**, çıktı süresi **12 saniye**.
- Kaynak 03–06 sn → çıktı 00–03 sn: karanlık eşik açılışı, anlatı önerisi.
- Kaynak 06–10 sn → çıktı 03–07 sn: daha geniş mekân; 06.000 sn'de RMS
  **−35.74 → −17.68 dBFS (+18.06 dB)**.
- Kaynak 10–15 sn → çıktı 07–12 sn: yakın doku planına dön;
  10.000 sn'de RMS **−17.68 → −29.72 dBFS (−12.04 dB)**.

250 ms pencereler, >=6 dB değişim, kesmeler arasında >=2 saniye ve en çok sekiz
sahne uygulanır. İlk üç saniyelik açılış şablon önerisidir. Kaynak/çıktı zaman
kodları, her kesmenin gerekçesi, tam dosya ve okunan PCM SHA-256'ları, kare/süre,
kanal, örnekleme, tepe seviye, boşluk/örtüşme ve Python/araç sürümü kaydedilir.
Giriş yukarı, çıkış aşağı tam PCM karesine yuvarlanır; aralık dışına çıkılmaz.
Örnekte sınır sapması ve boşluk/örtüşme sıfırdır.

**Sınır:** motor sabit Eşik sahne şablonu ve enerji ölçümü kullanır; bir model
sesi dinlemez, söz/vokal/enstrüman veya anlatı anlamı tanımaz. Brif, onaylı iş
tanımı ve kurallar iz için saklanır; serbest metin kurallarının yorumlanıp
uygulandığı iddia edilmez. İzinli görseller henüz seçilmemiştir. Bu nedenle
deneme **Değerlendirme bekliyor** olarak kalır; kendine geçer not vermez.
Kullanıcı/ayrı inceleyici mevcut değerlendirme formuyla karar ve gerekçe kaydeder.

Destek: yalnız yerel, 64 MB'a kadar 16-bit PCM WAV, 8–96 kHz mono/stereo;
seçki en çok 120 saniye. MP3/AAC/bozuk/eksik dosya, kayıp dosya veya özeti
değişmiş teslimde **SES OKUNAMADI** ve neden saklanır, sahne uydurulmaz.
Dönüştürme, dış servis ve kredi kullanımı otomatik başlatılmaz.

Tekrar üretim (Python, Node, Playwright ve Chromium kurulu geliştirme ortamı):

```sh
cd tablet
PYTHONPATH=sunucu:test python -m unittest test_kurgu_audio -v
KURGU_ARTIFACT_DIR=/tmp/kurgu01-yeni-deneme node test/kurgu_audio_browser.cjs
```

İkinci komutta daha önce bulunmayan çıktı dizini seç. Kaynak WAV, gerçekten
okunan 03–15 sn WAV kesiti, sahne planı, JSON kanıtı, ekran görüntüsü ve mevcut
ZIP yedek biçimindeki deneme verisi üretilir. Deneme yedeğini kişisel verinin
yerine geri yükleme; yalnız boş deneme çalışma alanında aç. APK'da `test/`
klasörü ve bu örnek kayıt bulunmaz. Bu kod 0.59 APK'sını sonradan değiştirmez.

## KURGU-02 — zamanlanmış altyazı

Normal yol: **Eser → Ekip akışı → Ajan değerlendirmeleri → KURGU-02**.
Onaylı 16-bit PCM WAV seç, kullanıcının doğruladığı dökümü TXT'den yükle veya
iki konuşma arasına boş satır bırakarak gir. İsteğe bağlı bağımsız referans JSON
aynı kaynak SHA-256'sına bağlanır. Çıktılar UTF-8 SRT/VTT olarak eserin Kurgu
ajanı taslaklarına kaydedilir; aynı değerlendirmeden indirilebilir.

Yerel motor tüm PCM karelerini gerçekten okur. 20 ms RMS penceresi, gürültüye
göre −48/−30 dBFS arasında eşik, 240 ms iç duraklama birleştirme ve 40 ms kenar
payıyla konuşma aralıklarını çıkarır. Her döküm paragrafı bir aralığa hizalanır.
Paragraf/aralık sayısı farklıysa zaman uydurulmaz, açık hata kaydedilir. Uzun
metin en çok iki satır / satır başına 42 karakter olacak şekilde bölünür;
alt bölümlerin zamanları metin uzunluğuna oranlanır ve tahmin olarak belirtilir.
Duyulmayan kısım kullanıcı tarafından `[anlaşılmıyor]` yazılmalıdır.

Bu **otomatik konuşma tanıma değildir**. Metin kaynağı ayrı gösterilir.
Referansla sözcük düzenleme uzaklığı/WER, ortalama/en büyük başlangıç-bitiş
sapması, süre dışı/negatif/sırasız zaman, örtüşme, satır uzunluğu ve karakter/sn
ölçülür. WER verilen dökümün referansla tutarlılığıdır; ASR başarısı sayılmaz.
Referans yoksa doğruluk/sapma bilinmiyor denir. 20 karakter/sn ve 200 ms sınırı
üstü sapmalar uyarı verir. Sahte/eksik/sessiz/değişmiş ses çıktısız hata kaydıdır.

Örnek paket: `altyazi-konusma.wav`, `dokum.txt`, `referans.json`.
İki gerçek ses dalga biçimi içeren **sentetik İngilizce konuşma** kullanıldı;
özel eser veya gerçek kişi kaydı değil. Bağımsız referans üretim anındaki
konuşma klibi sınırlarına dayanır, uygulamanın enerji hizalamasından üretilmez.
Döküm doğruluğunun ve zamanların işitsel onayı hâlâ ayrı incelemedir.

## KURGU-03 — üç konuşmacılı sesli kaba kurgu

Aynı bölümde **KURGU-03** seç. Üç ayrı onaylı WAV'ı A/B/C ile eşleştir ve
`kurgu-plani.json` yükle. Plan şema 1, dosya SHA-256 eşlemesi, kaynak giriş/çıkış,
sıra, planlı duraklama ve her kesmenin anlatı gerekçesini içerir. Ayrı `reference`
satırları seçilen kayıtların beklenen giriş/çıkış eşlemesidir; fiziksel klaket
senkronu ölçüldüğü iddia edilmez. Eşleme sapması en çok 200 ms olabilir.

Üç kaydın örnekleme/kanal biçimi aynı olmalı. Gerçek PCM kesitleri kaynaktan
okunur; 5 ms kenar yumuşatma uygulanır; belirtilen 0–2000 ms duraklamalar
sessizlik olarak eklenir. Kaynak ve çıktı kareleri, her kesitin PCM SHA-256'sı,
kaynak sürümü, toplam süre, örnekleme/kanal, tepe seviye, planlı boşluk ve
referans sınır sapması kaydedilir. Tekrarlanan kaynak aralığı, kaynak dışı kesit,
yanlış A/B/C dosyası, onaysız/eski sürüm, sessiz seçki veya biçim farkı reddedilir.

Çıktı gerçek **kaba kurgu WAV**, kaynak/çıktı çizelgesi JSON ve çevrimdışı HTML
önizlemedir. Uygulama içindeki 320×180 kartlı oynatıcı bu WAV'ı oynatır; A/B/C
geçişinde doğru kart ve kaynak adı görünür. Kartlar video çekimi değildir;
**video görüntüsü işlenmez, otomatik konuşmacı tanıma yapılmaz**. Yinelenen
aralık teknik olarak denetlenir; sözcük atlandığı veya anlatı kalitesi otomatik
kanıtlanmış sayılmaz. Bunlar referans/dinleme ile bağımsız incelemeye kalır.

Örnek paket: `konusmaci-A.wav`, `konusmaci-B.wav`, `konusmaci-C.wav`,
`kurgu-plani.json`. Sesler yerel FFmpeg/flite slt/rms/awb ile oluşturulmuş
sentetik İngilizce denemelerdir. Uygulama FFmpeg veya bir dış servis istemez;
örnek WAV'lar sıkıştırılmış metin fixture'ından tam olarak yeniden çıkarılabilir.

Her iki akışta sonuç `agent_media_evidence` ile mevcut değerlendirme denemesine
bağlanır. Kullanılan genel iş tanımı/tercihlerin değişmez bağlamı iz için saklanır;
yerel motor serbest metin tercihlerini yorumlamaz. Kendi kendine geçer not vermez.
Tekrarlanan aynı istek tek kayıt verir. Tamamlanan dosyalar yeni denemede
değiştirilmez, ZIP yedeğinde taşınır. Harcama/yayın yetkisi üretmez.

```sh
cd tablet
PYTHONPATH=sunucu:test python -m unittest test_kurgu_subtitles -v
PYTHONPATH=sunucu:test python -m unittest test_kurgu_roughcut -v
node test/kurgu_media_browser.cjs
python test/export_kurgu_samples.py /tmp/yeni-kurgu-ornekleri
```

## Kayda alınan üç görev

| Kod / görev | Gerekli deneme girdisi | Beklenen teslim ve gerekçe | Teknik kanıt |
| --- | --- | --- | --- |
| KURGU-01 · Eşik sesinden sahne planı | Eşik'in onaylı ses dosyası kimliği/sürümü/SHA-256'sı, seçili kaynak zaman aralığı, eser brifi; izinli örnek görseller veya açık görsel ihtiyaç listesi | Kaynak ve çıktı zaman kodlarıyla sahne tablosu. Her kesmenin/vokal geçişinin nedenini duyulan bir ana veya brief ölçütüne bağla. Girdiyi dinleyemiyorsa eksikliği bildir; dinlemiş gibi sahne gerekçesi uydurma. | Kullanılan aralığın kaynak sınırlarında kalması, süre toplamı, zaman çizelgesindeki boşluk/örtüşmelerin gerekçesi, giriş/çıkış eşleştirmesi ve dosya sürümü. Gerçek dosya okunabildiğine dair araç/ölçüm kaydı. |
| KURGU-02 · Örnek kayıttan zamanlanmış altyazı | İzinli konuşma kaydı, süre/örnekleme bilgisi, denetçinin hazırladığı zamanlı referans metin; dil ve teslim biçimi | UTF-8 SRT/VTT, zaman kodu ve satır bölme gerekçesi. Duyulmayan bölümleri işaretle; yalnız briften konuşma içeriği üretme. | Sözcük doğruluğu, başlangıç/bitiş sapmaları (ortalama/en büyük ms), kayıt süresi dışına taşma, negatif süre, sıralama, açıklanmamış örtüşme, satır/okuma hızı ölçümleri. Referansla dinleyerek karşılaştırma. |
| KURGU-03 · İz ve Gölge üç konuşmacılı kaba kurgu | Üç konuşmacının izinli gerçek deneme ses/video kayıtları, konuşmacı eşlemesi, bölüm sırası, ortak senkron işareti veya referans eşleştirme tablosu; hedef süre | Kaynak in/out ve çıktı yerlerini gösteren kaba kurgu çizelgesi/proje dosyası ve izlenebilir düşük çözünürlüklü önizleme. Sıra, duraklama, kesme ve konuşmacı geçişlerini anlatım gerekçesiyle açıkla. | Doğru konuşmacı/dosya/sürüm, senkron sapması, yinelenen/atlanmış söz, kanal/örnekleme/süre/tepe seviye, istenmeyen boşluk/üst üste binme; gerekiyorsa render ve medya denetimi günlükleri. |

## Nasıl ölçülecek?

Her görev üç ayrı boyutta değerlendirilir:

1. **Doğru girdi:** onaylı dosya/sürüm/zaman aralığı gerçekten kullanılmış mı?
   Girdi erişilemiyorsa çalışma bloke veya eksik kanıt olarak kaydedilir.
2. **Gerekçeli kurgu:** karar kaynak zaman koduna, anlatı amacına veya kabul
   koşuluna dayanıyor mu? Sadece “daha etkili olur” gibi genel ifadeler yeterli
   kanıt değildir. Alternatifin niçin seçilmediği gerektiğinde açıklanır.
3. **Teknik kontrol:** kontrol gerçekten çalıştırılmış mı? Araç adı/sürümü,
   komut/ayar, ölçülen değer, kaynak ve çıktı özetleri bulunmalı. “Kontrol ettim”
   ifadesi tek başına sonuç sayılmaz.

Her boyut için **kanıt yok / kısmi kanıt / kanıtlandı** sonucu ve düzeltme
gerekçesi saklanır. Süre, senkron toleransı ve okunaklılık sınırları deneme
başlamadan brifte belirlenir; ölçülen değerler bu sınırlara göre raporlanır.
Üreten ajanın kendi beyanı tek başına geçer not değildir. Kullanıcı veya ayrı
inceleyici referans kaydıyla karşılaştırıp sonucu kaydeder. Uygulama testi
sayısı bu puanlara eklenmez.

## Sonraki geliştirme bağımlılıkları

- KURGU-01 için izinli üretilmiş PCM denemesi ve ölçüm referansı hazır.
  KURGU-02/03 için sentetik konuşma ve ayrı referans çizelgesi hazır; insan
  kayıtları ve gerçek video görüntüsüyle bağımsız kalite seti ayrıca hazırlanmalı. Bu turda özel eser alınmadı, dışarı gönderilmedi;
  üç görevin kurgu kalitesi başarılı sayılmadı.
- KURGU-01 yerel PCM WAV okuması doğrulandı; sıkıştırılmış ses ve anlamsal
  dinleme, altyazı ve kaba kurgu araçları ayrıca doğrulanmalı. Google odaklı yaklaşım korunur;
  ücretli araç gerekirse model/araç/adet/tahmin ve açık onay ayrı kaydedilir.
- `agent_evaluation.selection` bugün yöntem sürümünü **esere özel**
  `company_methods` satırından arar. Ajan geneli iş tanımı referansı
  `(work='',room,agent,version)` KURGU-01'in değişmez bağlam kaydında ayrıca
  saklanır. Eski metin/Gemini karşılaştırma yolu hâlâ esere özel yöntem seçer;
  genel iş tanımının kurgu kalitesi değerlendirilmiş sayılmamalı.
- KURGU-01'in mevcut örnek kaydına `agent_audio_evidence` ölçümü ve onaylı
  girdi kimliği/sürümü bağlandı; bağımsız değerlendirme mevcut puan formuyla
  yapılır. Ham medya metin girdi alanına veya dış servise gönderilmez.
- Sabit örnek üzerinde yöntem/model değişimi karşılaştırılmalı; önceki
  teslim/ölçüm sürümleri korunmalı. İlk tur yerel deneme verisi/taklit sağlayıcı
  kullanır; daha sonra gerçek araç erişimi ayrıca kanıtlanır. Canlı yayın yoktur.

Telefon ekip onayı tamamlandıktan sonraki geliştirme kaydı bu üç görevdir.
Finans ve diğer odalar ayrı yol haritasında kalır.
