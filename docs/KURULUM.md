# Atölye kurulumu

Atölye bir **ana cihazda** çalışır: Android tablet ya da Windows, macOS veya Linux bilgisayar. Telefon ve iPad, ana cihazdaki Atölye'ye tarayıcıdan panel olarak bağlanır.

**Güncel sürümü bu sayfadan tahmin etme.** Depo kökündeki [project-state.json](../project-state.json) dosyasının `current.version` ve `current.release_record` alanlarını aç. Sürümün test sonucu, imza durumu ve cihaz kabulü o sürüm kaydında tutulur.

[Android tablet](#android-tablet) · [Windows](#windows) · [macOS](#macos) · [Linux](#linux) · [iPadOS](#ipados) · [HarmonyOS](#harmonyos) · [Telefon](#telefon)

## Android tablet

Güncelleme MatePad'de Termux'ta tek komutla yapılır. Ayrıntılı adımlar, ilk açılış ve kabul listesi [MatePad güncelleme ve toplu kabul](../tablet/MATEPAD_TOPLU_KABUL.md) belgesindedir.

1. Bir kez: `pkg install gh unzip openjdk-17`, `termux-setup-storage`, `gh auth login`.
2. Güncelle: `gh run download -R meczupsanat/meczup-atolye -n meczup-unsigned-build -D ~/meczup`, ardından `bash ~/meczup/termux_guncelle.sh ~/meczup`. `gh` çalışmazsa tarayıcıdan indirilen `meczup-unsigned-build` ZIP'inin yolunu ver: `bash termux_guncelle.sh ~/storage/downloads/meczup-unsigned-build.zip`. GitHub'a ulaşılamazsa betik İndirilenler'deki en yeni `meczup-unsigned-build*.zip` dosyasını kendisi kullanır.
3. Betik SHA-256'yı denetler, özgün `.p12` ile imzalar, sertifikayı doğrular ve Android'in kurulum ekranını açar. Elle kalan tek şey **Güncelle**.

Kurulu uygulamayı **kaldırma**; güncelleme üzerine kurulur. CI'daki imzasız APK tek başına mevcut uygulamanın üzerine kurulamaz; imzayı betik cihazdaki anahtarla atar. Anahtar ve parola cihazdan çıkmaz, GitHub'a konmaz.

[Tablet teknik kılavuzu](../tablet/OKU.md) · [Geçmiş sürümler](surumler/README.md)

## Windows

1. GitHub'da deponun **Actions** sekmesinde son yeşil "Meczup Atölye tam doğrulama" koşusunu aç ve `meczup-masaustu-windows` paketini indir.
2. ZIP'i çıkar ve `Meczup Atolye` klasöründeki **Meczup Atolye.cmd** dosyasına çift tıkla.
3. Python 3.10 veya üstü yoksa pencere söyler: [python.org/downloads](https://www.python.org/downloads/) adresinden kur, kurulumda "Add python.exe to PATH" kutusunu işaretle.
4. İlk açılışta gerekenler bir kez kurulur (internet gerekir). Atölye tarayıcıda kendiliğinden açılır ve bağlanır. Çalışma verisi paket klasöründeki `veri` klasöründe durur.

Paket yoksa [kaynak ZIP'inden](https://github.com/meczupsanat/meczup-atolye/archive/refs/heads/main.zip) `tablet/baslat.cmd` ile de açılır. Python'u içinde taşıyan tek dosyalık `.exe` henüz yok.

## macOS

1. Aynı koşudan `meczup-masaustu-macos` paketini indir ve çıkar.
2. **Meczup Atolye.command** dosyasına sağ tıkla, **Aç** de. İlk seferde macOS bilinmeyen geliştirici uyarısı verir; sonraki açılışlarda çift tık yeter.
3. Python 3.10 veya üstü yoksa pencere söyler: [python.org/downloads](https://www.python.org/downloads/) adresinden macOS için kur.
4. İlk açılışta gerekenler bir kez kurulur; Atölye tarayıcıda kendiliğinden açılır. Veri `veri` klasöründe durur.

Python'u içinde taşıyan `.dmg` henüz yok.

## Linux

1. Aynı koşudan `meczup-masaustu-linux` paketini indir ve çıkar.
2. Terminalde `Meczup Atolye` klasörüne gir ve `sh "Meczup Atolye.sh"` çalıştır. İlk kurulumdan sonra uygulama menüsünde "Meczup Atölye" olarak durur.
3. Python yoksa (Ubuntu ve benzerleri): `sudo apt install python3 python3-venv`.
4. Atölye tarayıcıda kendiliğinden açılır. Veri `veri` klasöründe durur.

Paketi yeni sürüme geçirirken eski paketin `veri` klasörünü yeni paket klasörüne taşı.

Bilgisayarlar arasında ya da tabletten bilgisayara veri taşımak için: [Masaüstü başlangıcı ve veri taşıma](../tablet/OKU.md#masaüstü-başlangıcı-ve-veri-taşıma).

## iPadOS

iPadOS için Atölye sunucusunu çalıştıran bir paket henüz yayımlanmadı. Ana uygulamayı Android tablette veya bilgisayarda çalıştır; iPad'den [telefon paneliyle](#telefon) bağlan. Bağlantıyı Safari'de aç; ana ekrana eklemek için Safari'nin paylaşım menüsünü kullan. iPadOS cihaz testi bekliyor.

## HarmonyOS

HarmonyOS için yerel Atölye paketi henüz yayımlanmadı. Cihaz Android APK kurulumunu destekliyorsa [Android tablet](#android-tablet) adımlarını izle ve uyumluluğu kendi cihazında doğrula. Desteklemiyorsa ana uygulamayı başka bir cihazda çalıştır ve [telefon panelini](#telefon) tarayıcıda aç.

## Telefon

Telefon paneli tarayıcıda açılır ve ana cihazdaki Atölye'ye bağlanır. Panelden talimat verebilir, durum ve onayları takip edebilirsin.

1. Ana cihazda Atölye'yi çalıştır. Bilgisayar ana cihazsa başlatıcıyı `--lan` ile çalıştır: Windows'ta `tablet\baslat.cmd --lan`, macOS veya Linux'ta `sh tablet/baslat.sh --lan`.
2. Telefonu ve ana cihazı aynı Wi-Fi ağına bağla.
3. Ana cihazda **Ayarlar → Telefon bağlantısı → Telefonu eşleştir → Yeni telefon kodu oluştur** seç. QR kodunu telefonla okut ve bağlantıyı tarayıcıda aç.
4. Telefonda **Talimat**, **Durum** ve **Onay** ekranlarını kullan.

Ana cihazın sunucusu açık kalmalı. Yeni kod önceki eşleştirmeyi iptal eder. Farklı ağlardan erişim için güvenli bağlantı ayrıca yapılandırılır.

- **Android:** İstersen tarayıcı menüsünden paneli ana ekrana ekle.
- **iPhone:** Bağlantıyı Safari'de aç. Ana ekrana eklemek için Safari'nin paylaşım menüsünü kullan. Cihaz testi bekliyor.
- **HarmonyOS:** QR bağlantısını telefonun tarayıcısında aç. Tarayıcı menüsünde seçenek görünüyorsa ana ekrana ekleyebilirsin. Cihaz testi bekliyor.

_12 Aralık 2026: `docs/atolye/` ve `docs/telefon/` altındaki 11 sayfa bu tek sayfada toplandı (ADR-026, SON_HAL 8g). Eski Android sayfasındaki 0.64 teslim notu ve HarmonyOS sayfasındaki v55 APK bağlantısı tarihseldi; güncel yol yukarıdadır. Eski sayfalar git geçmişinde durur._
