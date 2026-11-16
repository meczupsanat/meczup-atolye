# Meczup Atölye

Bu inceleme dalının Android kaynak sürümü **0.64-test.1 / versionCode 64**.
Son imzalı cihaz adayı **0.63-test.1**. 0.64 için derleme, özgün sertifikayla
imza doğrulaması ve cihaz kabulü gerekiyor.
[0.63 durum ve kanıtları](docs/DURUM_RAPORU.md) ·
[Eser merkezi ve taşıma](tablet/TOPLU_KULLANIM.md) ·
[Kısa MatePad kabulü](tablet/MATEPAD_TOPLU_KABUL.md).
Aşağıdaki v55 indirme bağlantısı eski teslimdir; yeni adayın imza ve kaynak
bilgileri kendi teslim manifestinden kontrol edilmelidir.

**Atölye** eserlerin, görevlerin ve yayınların yönetildiği ana uygulamadır. **Atölye Telefon** ana uygulamaya bağlanan talimat, durum ve onay panelidir.

## Atölye’yi indir ve çalıştır

| Cihaz | Kurulum |
| --- | --- |
| Windows | [Kaynak ZIP’i ve başlatma adımları](docs/atolye/windows.md) |
| macOS | [Kaynak ZIP’i ve başlatma adımları](docs/atolye/macos.md) |
| Linux | [Kaynak ZIP’i ve başlatma adımları](docs/atolye/linux.md) |
| Android tablet | [v55 APK ve kurulum](docs/atolye/android.md) |
| iPadOS | [Paket durumu ve erişim](docs/atolye/ipados.md) |
| HarmonyOS | [APK uyumluluğu ve kurulum](docs/atolye/harmonyos.md) |

## Atölye Telefon’u bağla

Telefon paneli eşleştirme bağlantısıyla tarayıcıda açılır. Telefon için indirilecek ayrı bir dosya yok.

| Cihaz | Eşleştirme |
| --- | --- |
| Android telefon | [Android kılavuzu](docs/telefon/android.md) |
| iPhone | [iOS kılavuzu](docs/telefon/ios.md) |
| HarmonyOS telefon | [HarmonyOS kılavuzu](docs/telefon/harmonyos.md) |

## Geliştirme

Web arayüzü `tablet/sunucu/web` altında. Python sunucu, depolama ve iş akışları `tablet/sunucu` altında. Android hizmeti ve WebView kabuğu `tablet/app` altında. Derleme ve veri aktarımı için [tablet kılavuzu](tablet/OKU.md) ile başla.

Kaynak paketi ve çalışma verisi ayrı taşınır. Başka bir bilgisayarda aynı çalışma için `veri` dizinini sunucu kapalıyken taşı veya ZIP yedeğini içe aktar. Platform bağlantılarını hedef cihazda yeniden kur. Kişisel çalışma verisini, imza anahtarını ve hesap kimlik bilgilerini yerel sakla.

[Kararlar ve açık işler](KARARLAR.md) · [Cihaz doğrulama sırası](tablet/DOGRULAMA.md)

v55 üzerine inceleme dalı: [kanıtlı kapsam ve öncelik raporu](docs/DURUM_RAPORU.md) ·
[üretim sonucu ve yerel kurtarma](tablet/URETIM_DOGRULAMA.md). Bu kaynak değişiklikleri
mevcut v55 APK'ya otomatik eklenmez; yeni paket derlenip cihazda doğrulanmalıdır.

PR #1 son incelemesinin test paketi: sürüm kodu 56, `0.56-test.1`, imzasız release.
Ayrı imzalama ve cihaz kontrolü için [MatePad kısa listesini](tablet/MATEPAD_TEST.md) kullan.
