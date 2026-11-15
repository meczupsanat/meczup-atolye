# MatePad — 0.60-test.1 / PR #5

Paket kimliği `sanat.meczup.atolye`, `versionCode=60`, sürüm adı `0.60-test.1`.
Taban PR #5'in `61857595d3c65c0897459976c7a2f2c03b44a840` commit'idir;
PR #1–#4 geliştirmeleri de dahildir. Bu hazırlık yalnız sürüm, imzalama
kontrolü ve bu kısa listeyi günceller; PR'lar değiştirilmez veya birleştirilmez.

Özgün imza anahtarı bu ortamda bulunmadığından release APK imzasızdır.
Güncellemeden önce ZIP yedeği al ve APK'yı kurulu 0.59 ile aynı anahtarla
ayrıca imzala; uygulamayı kaldırma. Sertifika eşleşmesi burada doğrulanmadı.

## Kısa MatePad kontrolü

1. Örnek `esik-ornek-v2.wav` dosyasını Eşik deneme eserine ekle; ses teslimini
   denetleyip onayla. **Ekip akışı → Ajan değerlendirmeleri → KURGU-01 ·
   Sesinden sahne planı** altında bu onaylı ses teslimini seç.
2. Kaynak girişini **3**, çıkışını **15** saniye yap ve **Sesi yerelde oku ve
   sahne planını kaydet** düğmesine bas.
3. Aynı Ajan değerlendirmeleri bölümünde oluşan sonucu aç. Üç sahnenin çıktı
   aralıkları **00–03 / 03–07 / 07–12 sn** olmalı. **Ses okuma kanıtı ve sahne
   zaman çizelgesi** altında seçtiğin dosya/teslim sürümü, **03–15 sn** gerçek
   okuma, **[48000,240000)** kare aralığı, **192000 kare** ve SHA-256 görünmeli.

Örnek kayıt üretilmiş 18 sn / 16 kHz / 16-bit / mono PCM WAV'tır; özel eser
veya vokal içermez. Yerel enerji ölçümü ve Eşik sahne şablonu kullanılır;
anlamsal dinleme/kurgu niteliği bağımsız değerlendirme bekler. Kredi ve yayın yok.

Kullanıcı 0.59-test.1'de gerçek cihazda teslim dosyasını açmayı, eski v1
kararının kapanmasını ve v2 onayının tablete yansımasını doğruladı. Bu yeni
KURGU-01 cihaz kontrolü ayrıca yapılmalıdır.

Ayrıntılar: [KURGU-01](VIDEO_KURGU_YETKINLIK.md),
[telefon teslimi](TELEFONDAN_EKIP_ONAYI.md), [PR #3 pilotu](AJAN_UZMANLASMA.md).

Ayrı imzalama için mevcut özgün keystore/ortam secret'ları ve kurulu sürümün
sertifika SHA-256 özeti kullanılır; parola metne yazılmaz:

```sh
bash tablet/imzala_test_apk.sh Meczup_0.60-test.1_PR5_release-unsigned.apk Meczup_0.60-test.1_signed.apk
```

`imzala_test_apk.sh` aynı sertifikayı, paket kimliğini ve kod 60'ı doğrular.
Ayrı imzalama APK'nın SHA-256 özetini değiştirir.
