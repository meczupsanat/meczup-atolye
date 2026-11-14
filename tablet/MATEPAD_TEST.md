# MatePad — PR #1 test paketi

Paket kimliği `sanat.meczup.atolye`, `versionCode=56`, sürüm adı `0.56-test.1`.
Bu dalın release APK'sı **imzasız** hazırlanır. Kurulu v55'in üzerine yüklemeden
önce mevcut v55 anahtarıyla ayrıca imzalanmalıdır. Uygulamayı kaldırmak gerekmez;
imza eşleşmesi sağlanmadan güncelleme denenmemelidir.

## Kısa cihaz testi

1. **Güncelleme ve kayıtlar:** v55'ten ZIP yedeği al, sunucuyu durdur. Aynı anahtarla
   imzalanmış kod 56 paketini güncelleme olarak kur. Eski eserleri, dosyaları ve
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
bash tablet/imzala_test_apk.sh Meczup_0.56-test.1_release-unsigned.apk Meczup_0.56-test.1_signed.apk
```

Kaynakta imza anahtarı yoktur. İmzasız APK'nın SHA-256 özeti ve kaynak commit'i
indirme dosyasının yanındaki derleme kaydında verilir; ayrı imzalama APK özetini
değiştirir. Otomatik testlerdeki sağlayıcı taklitleri test klasöründedir; bu klasör
APK'ya dahil edilmez. Uygulamanın mevcut yerel deneme modu korunur. Yerel çalışma
verisi Python kaynak paketine dahil edilmez.
