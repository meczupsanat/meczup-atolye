# MatePad'de güncelleme ve tek toplu kabul (0.86 ve sonrası)

_5 Aralık 2026 (SON_HAL 8c D5, D4, S29). Önceki 16 Kasım sürümünün yerine._

## 1. Güncelleme — Termux'ta tek komut
Bir kez: `pkg install gh unzip openjdk-17` (isteğe bağlı `aapt apksigner`), `termux-setup-storage`, `gh auth login`.

```
gh run download -R meczupsanat/meczup-atolye -n meczup-unsigned-build -D ~/meczup   # son başarılı CI koşusu
bash ~/meczup/termux_guncelle.sh ~/meczup
```
Betik CI çıktısının SHA-256'sını ve paket kimliğini denetler, özgün `.p12` ile imzalar (parola ekrana yazılmadan
sorulur, dosyaya yazılmaz), sertifikayı `d21fa92d…a29d` ile doğrular ve Android'in kurulum ekranını açar.
**Elle kalan tek şey "Güncelle".** Uygulamayı kaldırma. İmza deposu varsayılan `~/storage/shared/Meczup/meczup.p12`;
başka yerdeyse `MECZUP_KEYSTORE_PATH=… bash …`. Beklenen sürümü sabitlemek için `MECZUP_EXPECTED_VERSION=0.86-test.1`.
`gh` yoksa tarayıcıdan indirilen `meczup-unsigned-build` ZIP'inin yolunu ver: `bash termux_guncelle.sh ~/storage/downloads/meczup-unsigned-build.zip`. `gh` GitHub'a ulaşamazsa betik İndirilenler'deki en yeni `meczup-unsigned-build*.zip` dosyasını kendisi kullanır; yoksa Chrome'da açılacak bağlantıyı yazar. İmza anahtarı `MECZUP_KEYSTORE_PATH` verilmezse `~/storage/shared/Meczup/meczup.p12`, sonra `~/storage/downloads/Meczup_Atolye_Imza_Yedegi.p12` aranır.

## 2. Yedek
Elle yedek yok. Yeni sürüm ilk açılışta, şema yükseltmesinden önce veritabanını kendi alanına kopyalar (D4) ve
Meczup sohbette söyler; ilk gece şifreli yedek Drive'a gider. Eser dosyalarına yükseltme dokunmaz.

## 3. İlk açılış
Pil iyileştirmesi sorusuna "İzin ver" (D7). Huawei'de bir kez: Ayarlar → Pil → Uygulama başlatma → Meczup Atölye →
"Elle yönet" (üçü açık).

## 4. Kabul — uygulama içinde
Bugün'deki "Kabul sihirbazı" kartından başla. Atölye doğrulayabildiğini kendisi doğrular, ekran mantığı tek
bakışa iner, gerçek işte (S17: Eşik Bölüm 2) yaşananları olunca "iyi miydi?" diye sorar. Sana bağlantılar
(anahtarlar, hesaplar, QR, bilgisayar eşleştirmesi, ev dışı deneme) ve yargı kalır. Rapor ve her "Hayır" için
hata taslağı Yönetim → Kabul sihirbazı'nda.
