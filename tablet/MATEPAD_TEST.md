# MatePad — 0.61-test.1 / KURGU-01, 02, 03

Paket `sanat.meczup.atolye`, versionCode **61**. Taban: 0.60-test.1 kaynağı
`3f6344d6ad6adf4f80a7cd14b16c160a72b4ca4f`. Önce ZIP yedeği al. İmzasız APK,
kurulu uygulamanın aynı anahtarıyla ayrıca imzalanmadan güncelleme kurulamaz;
uygulamayı kaldırma. Bu sürümün cihaz testleri henüz geçmiş sayılmaz.

Örnek ZIP'i çıkar. Eşik deneme eserine `esik-ornek-v2.wav` ve
`altyazi-konusma.wav`; İz ve Gölge deneme eserine `konusmaci-A/B/C.wav`
dosyalarını ekle. Her WAV için ayrı ses teslimini denetle/onayla. Bu eserlerde
Müzik ve Görsel ve Kurgu odaları açık olmalı. Sonra sırayla:

1. **KURGU-01:** Eşik → Ekip akışı → Ajan değerlendirmeleri. Örnek tonu seç,
   **03–15 sn** çalıştır. Üç sahne, 12 sn çıktı, **192000 kare** ve doğru
   dosya/sürüm/SHA-256 okuma kanıtını gör.
2. **KURGU-02:** konuşma WAV'ını, `dokum.txt` ve `referans.json` seç.
   **Altyazıyı yerelde üret ve kaydet**. İki altyazı aralığını, SRT/VTT
   indirmeyi ve zaman sapması/okunabilirlik ölçümlerini gör.
3. **KURGU-03:** İz ve Gölge'de A/B/C dosyalarını eşleştir, `kurgu-plani.json`
   yükleyip çalıştır. **Sesli kaba kurgu önizlemesini aç**; A, B, C seslerini
   sırayla dinle. Doğru konuşmacı kartları, kaynak sürümleri ve yaklaşık
   **8.570 sn** zaman çizelgesi görünmeli. Kurgu WAV/JSON indirmeyi kontrol et.
4. Eser ekranından çıkıp tekrar aç: üç değerlendirme ve çıktılar durmalı.
   Yayın veya ücretli üretim başlatma.

Konuşmalı örnekler sentetik İngilizcedir; özel eser/gerçek kişi kaydı değildir.
KURGU-02 verilen dökümü hizalar, otomatik konuşma tanıma yapmaz. KURGU-03
sesli/kartlı önizlemedir; video görüntüsü veya otomatik konuşmacı tanıma yoktur.
Üç sonuç bağımsız değerlendirme bekler.

Kullanıcının 0.59'da doğruladığı telefon teslimi davranışları korunur; tam test
paketinde önceki hafıza/tercih ve telefon onayı senaryoları yeniden çalıştırılır.
Ayrıntı: [Kurgu değerlendirmesi](VIDEO_KURGU_YETKINLIK.md).
