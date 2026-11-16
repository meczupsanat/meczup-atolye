# Meczup Atölye — 0.64-test.1

**Son bilinen çalışan tablet sürümü: 0.64-test.1 (Android `versionCode 64`).**
17 Kasım 2026'da kullanıcı MatePad'de açılışın sorunsuz olduğunu, önceki eserlerin, görevlerin, dosyaların ve kayıtların yerinde kaldığını bildirdi. **Bu ilk cihaz kabulüdür; bütün işlevlerin veya canlı entegrasyonların doğrulandığı anlamına gelmez.**

> **Codex ve geliştiriciler:** İlk olarak [AGENTS.md](AGENTS.md), [Güncel 0.64 durum kaydı](docs/GUNCEL_DURUM_064.md) ve [Codex devir belgesini](docs/CODEX_DEVIR.md) okuyun. `main` artık 0.64 kaynaklarını içeriyor; eski v55 dalı `archive/main-v055-before-v064-20261117` altında korunuyor.

## Proje

**Atölye**, Meczup Sanat'ın eserlerini, görevlerini, kaynak dosyalarını, çalışma odalarını, teslim sürümlerini, onayları, yayın hazırlığını, maliyet ve raporlarını yerel öncelikli kayıtta birleştirir.

**Atölye Telefon**, ana uygulamaya eşleştirilen sınırlı talimat, durum, dosya/sürüm inceleme ve onay panelidir. Telefon paneli tek başına sürekli çalışan sunucu değildir.

İlk üç gerçek çalışma hattı: **Ses ve Yankı / Eşik**, **İz ve Gölge** (üç gerçek anlatıcı ve müzik incelemesi) ve **Meczup — Bir Asıldan Arta Kalan** (şiir metni, sürüm ve biçim koruma).

## Güncel dağıtım ve kaynak

| Konu | Bilgi |
| --- | --- |
| Kaynak sürüm | `0.64-test.1`, `sanat.meczup.atolye`, `versionCode 64` |
| 0.64 uygulama kodu | [`0ceb0d0`](https://github.com/meczupsanat/meczup-atolye/commit/0ceb0d018fae18cf555b9bcf6f79beab583ce8c6) |
| Kaynak değişiklik geçmişi | [PR #9](https://github.com/meczupsanat/meczup-atolye/pull/9), taban [PR #8](https://github.com/meczupsanat/meczup-atolye/pull/8) |
| Başarılı imzasız derleme | [GitHub Actions #43952979401](https://github.com/meczupsanat/meczup-atolye/actions/runs/43952979401) |
| İmzalı dağıtım SHA-256 | `4469f16ebf81d348f777624acec4d82ada3aace6b8a11bd2a9db134e1845b376` |
| Cihaz kabulü | MatePad açılışı ve mevcut kayıtların yerinde olması kullanıcı tarafından doğrulandı |
| Bekleyen | Eşik gerçek iş akışı, telefon v1/v2, DOCX/ZIP ve şifreli yedek geri yükleme testleri |

**İmzalı APK GitHub deposunda veya Actions artefaktında tutulmaz.** Mevcut imzalı 0.64 paketi önceki sohbet tesliminde kullanıcıya verilmiştir; burada depoya eklenen CI yalnızca imzasız sürümü oluşturur. Uygulamayı kaldırıp yeniden kurma: **mevcut veriler silinebilir**. Önce güncel, doğrulanabilir yedek al.

## Cihazlara göre kurulum

| Cihaz | Kılavuz |
| --- | --- |
| Windows | [Kaynak ZIP'i ve başlatma](docs/atolye/windows.md) |
| macOS | [Kaynak ZIP'i ve başlatma](docs/atolye/macos.md) |
| Linux | [Kaynak ZIP'i ve başlatma](docs/atolye/linux.md) |
| Android tablet | [Android kurulum kılavuzu](docs/atolye/android.md) — **v55 bağlantısı tarihsel; güncel 0.64 değildir** |
| iPadOS | [Mevcut destek ve erişim](docs/atolye/ipados.md) |
| HarmonyOS | [APK uyumluluğu](docs/atolye/harmonyos.md) |

Telefon eşleştirme: [Genel kılavuz](docs/telefon/README.md) · [Android](docs/telefon/android.md) · [iOS](docs/telefon/ios.md) · [HarmonyOS](docs/telefon/harmonyos.md).

## Mimari ve geliştirme

- Android uygulama, ön plan servisi, WebView: `tablet/app`.
- Python HTTP sunucu, eserler/iş akışları ve depolama: `tablet/sunucu`.
- Web arayüzü: `tablet/sunucu/web`.
- Testler: `tablet/test`.
- Ortam ve eski derleme notları: [tablet/OKU.md](tablet/OKU.md) — **tarihsel sürüm notları içerir**, sürümün tek kaynağı `tablet/app/build.gradle`.
- Geniş kapsam/ürün gereksinimleri: [Toplu Geliştirme Planı](docs/TOPLU_GELISTIRME_PLANI.md).
- Önceki sürümün kanıtları: [0.63 Durum Raporu](docs/DURUM_RAPORU.md).
- Güncel kabul kontrolü: [MatePad Toplu Kabul](tablet/MATEPAD_TOPLU_KABUL.md).
- Her yeni geliştirme için: [Bağımsız geliştirme dosyaları](docs/gelistirmeler/README.md).

**Sırlar depoya girmez:** özel eserler, yerel veritabanı, imza anahtarı/parolası, canlı API ve oturum bilgileri GitHub'dan ve Actions'tan ayrı saklanır.
