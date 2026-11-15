# MatePad — PR #4 ve PR #3 test paketi

Paket kimliği `sanat.meczup.atolye`, `versionCode=59`, sürüm adı `0.59-test.1`.
Taban PR #4'ün `0354821f1ea82b074e1eab36475b4f4b7a3a439e` commit'idir;
PR #3'ün onaylı iş tanımı/kapsamlı kural geliştirmelerini de içerir.
59 hazırlığında uygulama davranışı değiştirilmez; sürüm ve ayrı imzalama kontrolü güncellenir.
Kullanıcı `0.58-test.1` MatePad açılışını ve telefon bağlantısını doğruladı;
diğer cihaz senaryoları bu bildirimle geçmiş sayılmaz.
Bu dalın release APK'sı **imzasız** hazırlanır. Kurulu v55'in üzerine yüklemeden
önce mevcut v55 anahtarıyla ayrıca imzalanmalıdır. Uygulamayı kaldırmak gerekmez;
imza eşleşmesi sağlanmadan güncelleme denenmemelidir.

## Kısa cihaz testi

Önce kişisel ZIP yedeği al. Bu paketi kurulu 0.58'in anahtarıyla imzaladıktan
sonra güncelle; uygulamayı kaldırma. Ana Atölye'de sürümün 0.59-test.1 olduğunu
kontrol et. Eşleştirilmiş telefon aynı sunucuya bağlanmalı.

1. **Eşik teslimini incele/onayla:** deneme Eşik görevinde küçük yerel dosya ve
   teslim v1 hazırla. Gerekli bağımsız denetimi tamamla. Telefonda **Ekip teslimi
   → Teslim v1 incele → Dosyayı incele**; dosya adını, içeriği, sürümü ve özetini
   kontrol et. Kutuyu işaretleyip v1'i onayla. Tablette sonraki ekibin yalnız bir
   kez ve doğru v1 ile açıldığını doğrula. Yayın onayı verme.
2. **Eski ekranı açık bırak:** ayrı Eşik deneme görevinde v1'i telefonda aç.
   Telefon ekranı açıkken tablette v1 için düzeltme iste, farklı dosyayla v2
   teslim et ve gereken denetimi tamamla.
3. **Eski karar engellensin:** telefonda v1 ekranı değişiklik uyarısı göstermeli,
   kutu temizlenmeli ve eski karar düğmeleri kapanmalı. Eski v1 kararı v2'yi
   onaylamamalı. Sunucunun eski isteği reddetmesi yerel HTTP/tarayıcı testinde
   ayrıca doğrulanır; fiziksel cihazda API değiştirmek gerekmez.
4. **Yeni sürümü ayrıca incele:** **Güncel teslimi yeniden aç** ile v2 dosyasını
   gör; yeni kutuyu işaretleyerek v2'yi onayla. Tablette tek devir ve kaynak v2
   görünmeli. Karar yanıtı kaybolursa **Karar sonucunu kontrol et** aynı isteği
   kullanmalı; ikinci devir veya yayın oluşmamalı.

Bu liste fiziksel MatePad/telefon testi içindir. Teslimdeki mobil Chromium
görüntüleri gerçek cihaz kanıtı olarak sayılmaz. Ayrıntı:
[Telefondan ekip onayı](TELEFONDAN_EKIP_ONAYI.md).

## PR #3 pilot kontrolleri

PR #3 için dört pilot kontrolü (deneme eseri / yerel demo, harcama ve yayın yok):

1. Video Kurgucusu'nun iş tanımını öner; onaylanmadan kullanılmadığını kontrol et.
2. Genel altyazı kuralını ve Eşik açılış tercihini onayla. Eşik ikisini,
   İz ve Gölge yalnız genel kuralı almalı.
3. Eşik görevine özel açılış değiştir; sonraki Eşik görevinde eser tercihi geri gelmeli.
4. Bir teslimi v1 bağlamıyla kaydet. İş tanımı v2 olduğunda eski teslim v1'i göstermeli.

Bu APK PR #3 pilotunu ve PR #4 telefon ekip onayını içerir. Tercih testleri uygulamalı kurgu yetkinliği
sınavı değildir. Ayrıntı: [Ajan uzmanlaşması](AJAN_UZMANLASMA.md).

## Önceki üretim akışlarının cihaz kontrolü

1. **Güncelleme ve kayıtlar:** kurulu v55/0.56-test.1'den ZIP yedeği al, sunucuyu durdur. Aynı anahtarla
   imzalanmış kod 59 paketini güncelleme olarak kur. Eski eserleri, dosyaları ve
   notları aç; telefon panelini yeniden bağla. Bu test için gerçek hesap/üretim
   kullanma; deneme eseriyle ilerle.
2. **Yerleşim:** yatay ekranda Bugün/Ayarlar panellerini, oda haritasını ve alttaki
   konuş/İş Akışı/Notlar düğmelerini aç. Klavye açıkken form düğmelerine ulaşılabildiğini
   ve dosya seçicinin açılıp iptal edilebildiğini kontrol et.
3. **Doğru ses sürümü:** Eşik deneme akışında iki ses teslimi oluştur, ilkine düzeltme
   iste, ikinciyi denetleyip onayla. Kurgu kartı sesin **v2** dosyasını devralmalı.
4. **Kurgu sonucunu alma:** Kurgu ve Altyazı işlemlerini ayrı kaydet. Kurgu'yu
   sonuç bekler duruma getir. Deneme üretim teklifini elle doldur/onayla; dış araç
   çalıştırma veya Gemini önerisi isteme. Küçük yerel videoyu sonuç olarak yükleyip
   Kurgu işlemini seç. Yalnız Kurgu tamamlanmalı; Altyazı beklemeli ve henüz yeni
   teslim sürümü açılmamalı.
5. **Yalnız altyazıyı yeniden deneme:** Altyazı için dış araç adı olarak
   “Deneme altyazı aracı”, maliyet olarak bilinmiyor seç. Bu mod Atölye'den sağlayıcı
   çağırmaz. Onayla, “Sonuç bekleniyor” kartında örnek hata kaydet. Yeniden denede
   araç/maliyet/onay görünmeli. Önce vazgeç: deneme başlamamalı. Sonra yeniden
   onayla: yalnız altyazı yeni denemeye geçmeli. Ses ve Kurgu dosyaları aynı kalmalı.
   Yerel SRT dosyasını esere ekleyip altyazı sonucu olarak kaydet.
6. **Teslim, yeniden açılış ve yedek:** işlemler bitince videoyu ayrıca teslim et,
   denetleyip onayla. Yayın hazırlığı aynı video sürümünü almalı. Yayın onayı verme.
   Sunucuyu durdur/aç, kayıtları ve dosya indirmeyi kontrol et, yeni ZIP yedeği al.
7. **Fırsattan kampanyaya:** [Eşik kampanya kontrolünü](FIRSATTAN_KAMPANYAYA.md) uygula.
   Aynı karttan iki kez görev açınca aynı görev gelmeli. Ses v2 ve zaman aralığı,
   bağımsız kitle/görsel hazırlıkları, Pazarlama brifi/denetimi/plan onayı ve Kurgu
   devri korunmalı. Yayını onaylama. “Veri alınamıyor” sonucunu kaydedip yeni
   fırsatta önceki çıkarımı kaynak seç; yeniden açılışta kayıtların kaldığını kontrol et.

Ücretli sohbet/öneri isteğinin tekrarı, iki işçinin aynı görevi alması, disk kayıt
hatası, yerel kurtarma ve eski teslim sürümünün reddedilmesi otomatik deneme
testlerindedir. Bunları doğrulamak için tablette gerçek kredi harcamak gerekmez.

## Ayrı imzalama

`imzala_test_apk.sh`, özgün keystore ve güvenli ortam değişkenleriyle imzalar,
verilen v55 sertifika SHA-256 özetiyle karşılaştırır. Parola kod veya komut
argümanına yazılmaz; `MECZUP_KEYSTORE_PASSWORD` ve gerekiyorsa
`MECZUP_KEY_PASSWORD` ortam secret'ları kullanılır.

Gereken diğer değişkenler: `ANDROID_SDK_ROOT` (veya `ANDROID_HOME`),
`MECZUP_KEYSTORE_PATH`, `MECZUP_KEY_ALIAS`, `MECZUP_EXPECTED_CERT_SHA256`.
Sonuncusu kurulu v55 APK'nın `apksigner verify --print-certs` çıktısından alınır.

```sh
bash tablet/imzala_test_apk.sh Meczup_0.59-test.1_PR4_release-unsigned.apk Meczup_0.59-test.1_signed.apk
```

Kaynakta imza anahtarı yoktur. İmzasız APK'nın SHA-256 özeti ve kaynak commit'i
indirme dosyasının yanındaki derleme kaydında verilir; ayrı imzalama APK özetini
değiştirir. Otomatik testlerdeki sağlayıcı taklitleri test klasöründedir; bu klasör
APK'ya dahil edilmez. Uygulamanın mevcut yerel deneme modu korunur. Yerel çalışma
verisi Python kaynak paketine dahil edilmez.
