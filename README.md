# Meczup Atölye

**Meczup Atölye'nin kalıcı proje merkezi burasıdır.** Codex, Claude Code, ChatGPT, Gemini veya başka bir geliştirici yalnızca bu depoya erişerek projenin amacını, mevcut kaynak kodunu, geçmiş sürümlerini, değişiklik kararlarını, test sonuçlarını ve sıradaki işi bulabilir.

## Bir dakikada başla

1. **[docs/00_BASLA.md — Her araç için ortak başlangıç](docs/00_BASLA.md)**
2. **[project-state.json — Güncel sürümün tek işaretçisi](project-state.json)**
3. [Kuruluş felsefesi — Atölye neden var?](docs/KURULUS_FELSEFESI.md)
4. [Proje pusulası / amaç ve ürün hedefleri](docs/PROJE_PUSULASI.md)
5. [Rehberli ticari Atölye vizyonu](docs/urun/TICARI_ATOLYE_VIZYONU.md) · [Sohbetten çıkan esin kaynakları](docs/urun/ESIN_KAYNAKLARI_2026-11-17.md) · [0.65 için GEL-002](docs/gelistirmeler/GEL-002-065-rehber-oda-taslagi.md) (**planlandı; kodlanmadı**)
4. [Mimari ve modül haritası](docs/MIMARI_HARITASI.md)
5. [Güncel iş planı](docs/YOL_HARITASI.md) ve [bağımsız GEL kayıtları](docs/gelistirmeler/README.md)
6. [Geçmiş sürüm/kurulum kayıtları](docs/surumler/README.md)
7. [Tarihsel ayrıntılı Meczup Sanat + Atölye devir belgesi](docs/arsiv/Meczup_Sanat_ve_Atolye_Ayrintili_Devir_2026-11-16.md) — eserler, 60 şiir, 52 haftalık plan ve üretim geçmişi
8. [Her sürümde yapılacaklar](docs/SURUM_VE_DEVIR_PROTOKOLU.md) ve [karar günlüğü](docs/KARAR_GUNLUGU.md)

**Kod aracı kullanıyorsan:** [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) ve [CONTRIBUTING.md](CONTRIBUTING.md) dosyaları aynı belgeleri gösterir. Her araçta ayrı ve çelişen proje belleği tutulmaz.

## Bu ne tür bir uygulama?

Hayatın her alanındaki işleri sürdürülebilir biçimde otomatikleştiren kişisel bir sistem: yazı, müzik, video, araştırma, sosyal medya, finans takibi, iş birlikleri ve gündelik işler. Sahibi işi söyler; Meczup onu anlar, ilgili odalara ve ajanlara dağıtır, sonucu getirir.

**Neden sanatla başladı?** Amaç bir sanat uygulaması yapmak değildi. Elde gerçek ve bitmeyi bekleyen işler vardı: 60 şiirlik Meczup kitabı (**Meczup — Bir Asıldan Arta Kalan**), ondan doğan altı şarkı (**Ses ve Yankı / Eşik**) ve **İz ve Gölge** serisi. Atölye'nin her yeteneği (oda ve ajan düzeni, onay, üretim, yayın, ölçüm) uydurma örneklerle değil, bu gerçek işlerle sınandı. Belgelerde ve kodda sanat hatlarının öne çıkması bundandır. Bu hatlar Atölye'nin sınırı değil, ilk sınama alanıdır. Finans, sosyal medya, araştırma ve gündelik işler aynı düzenle yürür.

Ana yüzey **MatePad Android uygulaması**, bağlantılı telefon sınırlı inceleme/onay panelidir. Masaüstü için Python sunucu ve web arayüzü mevcuttur. Dış model/API ve gerçek yayın, kullanıcı iznine ve gerçek erişime bağlıdır.

## Güncel sürümün nerede olduğunu nasıl bulurum?

Kökteki **[project-state.json](project-state.json)** dosyasının `current.version`, `current.release_record` ve `current.open_acceptance` alanlarına bak. Sabit sürüm numarasını tüm giriş belgelerine tekrar yazmıyoruz; yirmi sürüm sonra bile doğru işaretçi aynı yerde kalacak.

**17 Kasım 2026 başlangıç kaydı:** 0.64-test.1 özgün sertifikayla imzalı APK olarak MatePad'e kurulmuş; kullanıcı açılışın sorunsuz ve önceki eser/görev/dosya/kayıtların yerinde olduğunu bildirmiştir. Tüm modüllerin fiziksel kabulü henüz tamamlanmamıştır. [0.64 tarihsel sürüm kaydı](docs/surumler/0.64-test.1.md).

## Kaynak ağacı ve teknik çalışma

| Yol | İçerik |
| --- | --- |
| `tablet/app/` | Android uygulama (WebView, foreground hizmet, Java/Chaquopy) |
| `tablet/sunucu/` | Python iş akışları, eser/görev, SQLite, üretim, yedek, onay |
| `tablet/sunucu/web/` | HTML/CSS/JavaScript ana/telefon ekranları |
| `tablet/test/` | Python testleri ve tarayıcı senaryoları |
| `docs/` | Mimari, ürün, kararlar, sürüm/kanıt, devir ve geliştirme dosyaları |
| `.github/workflows/` | Proje hafızası/test denetimi ve anahtarsız imzasız Android derlemesi |
| `scripts/check_project_memory.py` | Sürüm/Gradle/belge işaretçileri ve takip edilen hassas dosya adı denetimi |

Güncel durum testini yerel uygun ortamda: `python3 scripts/check_project_memory.py`. Python testleri: `cd tablet && PYTHONPATH=sunucu:test python3 -m unittest discover -s test -v`. Android imzasız derleme aracı: `.github/workflows/android-unsigned.yml`.

**GitHub kodu ve proje hafızasını saklar; fakat özel eserleri, cihazın canlı verilerini ve imza anahtarını saklamaz.** İmzalama, cihaz testi ve gerçek API hesabı ayrı yetkili erişim gerektirir. [Gizlilik ve dosya haritası](docs/GUVENLIK_VE_DOSYA_HARITASI.md).

## Kurulum ve önceki belgeler

[Kurulum: tüm sistemler](docs/KURULUM.md) · [Android tablet](docs/KURULUM.md#android-tablet) · [Windows](docs/KURULUM.md#windows) · [macOS](docs/KURULUM.md#macos) · [Linux](docs/KURULUM.md#linux) · [iPadOS](docs/KURULUM.md#ipados) · [HarmonyOS](docs/KURULUM.md#harmonyos) · [Telefon eşleştirme](docs/KURULUM.md#telefon).

Eski sürüm belgeleri (`docs/arsiv/KARARLAR.md`, `docs/arsiv/DURUM_RAPORU.md`, `tablet/OKU.md` içindeki tarihsel bölümler) saklanmıştır; **güncel dağıtım durumunun yerine kullanılmaz**. Güncel sürüm için `project-state.json` ve onun işaret ettiği sürüm kaydı esas alınır.
