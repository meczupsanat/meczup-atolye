# MatePad'de güncelleme ve tek toplu kabul (0.86 ve sonrası)

_22 Aralık 2026 (L16); ilk hali 5 Aralık (SON_HAL 8c D5, D4, S29)._

## 1. Güncelleme

**Olağan yol: tek dokunuş.** Bugün'de "Yeni sürüm … hazır: güncellensin mi?" kartında Güncelle'ye dokun. İmza deposu
parolası yalnız ilk seferde, kartın altındaki gizli kutuya iki kez yazılır ve cihaz kasasında kalır. Termux indirir,
denetler, imzalar; sonra Android'in kurulum ekranında "Güncelle"ye basarsın. Yalnız `main`deki sürüm önerilir.

**0.86-test.2'den sonraki ilk sürüm elle yolla kurulur:** kurulu sürümde tek dokunuş yok. Sonrakiler Bugün'den gelir.

### Elle yol — Termux'ta tek komut
Bir kez: `pkg install gh unzip openjdk-17` (isteğe bağlı `aapt apksigner`), `termux-setup-storage`, `gh auth login`.

```
gh run download -R meczupsanat/meczup-atolye -n meczup-unsigned-build -D ~/meczup   # son başarılı CI koşusu
bash ~/meczup/termux_guncelle.sh
```
Betik paketi GitHub'dan indirir, `main`'in çıktısı olduğunu GitHub'ın bildirdiği özetle doğrular (doğrulayamazsa sorar; yalnız “evet” sürdürür), SHA-256'yı ve paket kimliğini denetler, özgün `.p12` ile imzalar (parola ekrana yazılmadan
sorulur, dosyaya yazılmaz), sertifikayı `d21fa92d…a29d` ile doğrular ve Android'in kurulum ekranını açar.
Elle yolda sende kalan: komutu çalıştırmak, imza parolası ve Android'in "Güncelle" onayı. Uygulamayı kaldırma. İmza deposu varsayılan `~/storage/shared/Meczup/meczup.p12`;
başka yerdeyse `MECZUP_KEYSTORE_PATH=… bash …`. Beklenen sürümü sabitlemek için `MECZUP_EXPECTED_VERSION=<sürüm>`.
`gh` yoksa tarayıcıdan indirilen `meczup-unsigned-build` ZIP'inin yolunu ver: `bash termux_guncelle.sh ~/storage/downloads/meczup-unsigned-build.zip`. `gh` GitHub'a ulaşamazsa betik İndirilenler'deki `meczup-unsigned-build*.zip` dosyalarından özeti tutanı kullanır; yoksa Chrome'da açılacak bağlantıyı yazar. İmza anahtarı `MECZUP_KEYSTORE_PATH` verilmezse `~/storage/shared/Meczup/meczup.p12`, sonra `~/storage/downloads/Meczup_Atolye_Imza_Yedegi.p12` aranır.

## 2. Yedek
Elle yedek yok. Yeni sürüm ilk açılışta, şema yükseltmesinden önce veritabanını kendi alanına kopyalar (D4) ve
Meczup sohbette söyler. Eser dosyalarına yükseltme dokunmaz.

Gece yedeği için iki şey senden gelir; Meczup ikisini de sorar: yedek parolası (sorunun altındaki gizli kutuya iki kez)
ve Google bağlantısı. Parola girilince yedek başlar; Google bağlanana kadar şifreli yedek geçici olarak tablet içine
alınır, bağlanınca Drive'a gider. Parolayı ayrıca sakla: tablet kaybolursa yeni cihazda yedeği yalnız o parola açar.

## 3. İlk açılış
Pil iyileştirmesi sorusuna "İzin ver" (D7). Huawei'de bir kez: Ayarlar → Pil → Uygulama başlatma → Meczup Atölye →
"Elle yönet" (üçü açık).

## 4. Kabul — uygulama içinde
Üst çubuktaki "Kabul 0/3" düğmesinden başla. Sana üç adım düşer: kullanacağın hesapları bağlamak (bağladıkça
kendiliğinden işaretlenir), Meczup'a küçük ve gerçek bir iş vermek, ekranlara bir kez bakmak. Kalanını Atölye kendisi
denetler, yalnız sorun görürse sorar. İsteğe bağlı denemeler (ses, ev dışından telefon) listede durur. Rapor ve her "Hayır" için
hata taslağı Yönetim → Kabul sihirbazı'nda.
