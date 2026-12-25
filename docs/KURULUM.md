# Atölye kurulumu

Atölye bir **ana cihazda** çalışır: Android tablet ya da Windows, macOS veya Linux bilgisayar. Telefon ve iPad, ana cihazdaki Atölye'ye tarayıcıdan panel olarak bağlanır.

**Güncel sürümü bu sayfadan tahmin etme.** Depo kökündeki [project-state.json](../project-state.json) dosyasının `current.version` ve `current.release_record` alanlarını aç. Sürümün test sonucu, imza durumu ve cihaz kabulü o sürüm kaydında tutulur.

[Android tablet](#android-tablet) · [Windows](#windows) · [macOS](#macos) · [Linux](#linux) · [iPadOS](#ipados) · [HarmonyOS](#harmonyos) · [Telefon](#telefon)

## Android tablet

Yeni sürüm çıkınca Atölye Bugün'de sorar: "Yeni sürüm … hazır: güncellensin mi?". İndirme, denetim ve imza kendiliğinden yürür. İlk açılış ve kabul [MatePad güncelleme ve toplu kabul](../tablet/MATEPAD_TOPLU_KABUL.md) belgesindedir.

### Tek dokunuşla güncelleme

1. Bugün'deki kartta **Güncelle**'ye dokun. İlk seferde kartın altındaki gizli kutuya imza deposu parolası iki kez yazılır; cihaz kasasında kalır, bir daha sorulmaz. Android ilk dokunuşta Termux'a komut izni sorar.
2. Termux son başarılı `main` çıktısını indirir, SHA-256'yı denetler, imzalar ve sertifikayı doğrular. Başarıda penceresi kendiliğinden kapanır; durursa neden ekranda kalır ve kart iki saat sonra yeniden gelir.
3. Android'in kurulum ekranında **Güncelle**'ye bas.

Yalnız `main`e alınan sürüm önerilir. Depo gizliyse GitHub bağlantısının belirtecine (Ayarlar → Bağlantılar → GitHub) **Actions** ve **Contents** okuma izni gerekir; eksikse Atölye bunu Bugün'de söyler.

### İlk kurulum ve elle yol

Tek dokunuş, aşağıdaki adımlar bir kez yapıldıktan sonra çalışır. 0.86-test.2'den sonraki ilk sürüm de bu yolla kurulur (kurulu sürümde tek dokunuş yok).

1. Bir kez: `pkg install gh unzip openjdk-17`, `termux-setup-storage`, `gh auth login`.
2. Betiği indir ve çalıştır: `gh run download -R meczupsanat/meczup-atolye -n meczup-unsigned-build -D ~/meczup`, ardından `bash ~/meczup/termux_guncelle.sh`. Betik paketi GitHub'dan kendisi indirir ve `main`'in çıktısı olduğunu doğrulamadan imzalamaz; doğrulayamazsa sorar. `gh` çalışmazsa tarayıcıdan indirilen `meczup-unsigned-build` ZIP'inin yolunu ver: `bash termux_guncelle.sh ~/storage/downloads/meczup-unsigned-build.zip`. GitHub'a ulaşılamazsa betik İndirilenler'deki `meczup-unsigned-build*.zip` dosyalarına bakar, özeti tutanı kullanır.
3. Betik imza deposu parolasını sorar, SHA-256'yı denetler, özgün `.p12` ile imzalar, sertifikayı doğrular ve Android'in kurulum ekranını açar. Kendini `~/meczup`'a koyar; sonraki sürümler Bugün'den gelir.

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

Telefon paneli tarayıcıda açılır ve ana cihazdaki Atölye'ye bağlanır. Panelden Meczup'a yazar, bekleyen onaylara karar verirsin.

1. Ana cihazda Atölye'yi çalıştır. Bilgisayar ana cihazsa başlatıcıyı `--lan` ile çalıştır: Windows'ta `tablet\baslat.cmd --lan`, macOS veya Linux'ta `sh tablet/baslat.sh --lan`.
2. Telefonu ve ana cihazı aynı Wi-Fi ağına bağla.
3. Ana cihazda **Ayarlar → Telefon bağlantısı → Telefonu eşleştir**'i aç; QR kod kendiliğinden hazırdır. Telefonla okut ve bağlantıyı tarayıcıda aç.
4. Telefonda iki sekme var: **Meczup** (sohbet ve iş verme) ve **Onay**. Çalışan işler üstteki durum satırında görünür.

Ana cihazın sunucusu açık kalmalı. **Yeni QR oluştur** önceki eşleştirmeyi iptal eder; **Telefon erişimini kaldır** bağlantıyı hemen keser. Ev dışından erişim aynı pencerede: **Ev dışından erişim** bölümüne Tailscale ya da HTTPS adresini yaz. Parola ve anahtar telefondan girilmez, tablette girilir.

- **Android:** İstersen tarayıcı menüsünden paneli ana ekrana ekle.
- **iPhone:** Bağlantıyı Safari'de aç. Ana ekrana eklemek için Safari'nin paylaşım menüsünü kullan. Cihaz testi bekliyor.
- **HarmonyOS:** QR bağlantısını telefonun tarayıcısında aç. Tarayıcı menüsünde seçenek görünüyorsa ana ekrana ekleyebilirsin. Cihaz testi bekliyor.

_12 Aralık 2026: `docs/atolye/` ve `docs/telefon/` altındaki 11 sayfa bu tek sayfada toplandı (ADR-026, SON_HAL 8g). Eski Android sayfasındaki 0.64 teslim notu ve HarmonyOS sayfasındaki v55 APK bağlantısı tarihseldi; güncel yol yukarıdadır. Eski sayfalar git geçmişinde durur._
