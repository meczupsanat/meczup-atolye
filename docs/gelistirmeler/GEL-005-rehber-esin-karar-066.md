# GEL-005 — Kişisel Meczup hafızası + Esin Atlası + Gelişim izleme / 0.66-test.1

**Kullanıcı talebi:** 18 Kasım 2026 tarihinde 11 sayfalık Word dökümüne alınan önceki eksik işler denetimini GitHub'da kaybetmeden saklamak ve uygulanabilir eksikleri **yeni sürümde, ayrı dalda kodlamak**. Bu belge kişisel kullanıcı dökümünün geliştirme karşılığıdır; **orijinal Word dosyası GitHub'a kopyalanmadı**. Bölüm başlıkları ve içerik korunarak ayrı işlere ayrıldı.

**Dal:** `feature/GEL-005-rehber-esin-karar-066`  
**Temel:** `feature/GEL-004-agent-skills-katalog` / PR #19, 0.65-test.1. Önceki 163 Python test + Node kontrolleri ve unsigned APK doğrulanmıştı; yeni sürümün testleri ayrıca çalışır.  
**Kayıt:** [GEL-005 issue #20](https://github.com/meczupsanat/meczup-atolye/issues/20).  
**Statü:** **KOD ADAYI; gerçek cihaz kabulü yok, imzalı APK yok, main değişmedi.**  
**Sürüm stratejisi:** 0.65-test.1 önceki beceri taslağı olarak kalır. 0.66-test.1 yalnız bu dalda **beceri + Rehber + Esin Atlası + gelişim kayıtlarını** bütünleştiren yeni adaydır. Önce planlanan `GEL-002 / 0.65` kapsamını bu şekilde 0.66'da uygulama kararı, henüz tek fiziksel teslim veya main'e merge anlamına gelmez; Codex sürüm farkını ayrıca denetler.

## Ürün sınırı düzeltmesi (ADR-017)
Kullanıcı **ticari sürümün ilk tanışma + ihtiyaçtan oda oluşturma fikrini** kişisel Atölye'ye taşımayı reddetti. Bu kod dalından üç soruluk onboarding ve `rehber-taslak/karar/sohbet` API'leri kaldırıldı. Kişisel Meczup var olan işlerini gösterir; kullanıcı yalnız kişisel çalışma ilkelerini onaylar. Ayrıntı [karar günlüğü](../KARAR_GUNLUGU.md). Eski GEL-002 metni tarihsel taslak olarak durur; uygulanacak kişisel gereksinim değildir.

## Word dökümünün sekiz bölümü — birebir kapsam takibi

### 1) Geride kalan dört ana açık iş / sürüm çakışması

| Kaynak | Bugün kanıtlı durum | GEL-005 işlemi |
|---|---|---|
| GEL-001 / 0.64 Eşik, telefon, kitap, yedek kabulü | 0.64 imzalı ve kurulmuş; gerçek kabul açık | **AÇIK / P0**; yeni paket bu kabulleri geçmiş sayamaz |
| GEL-002 kişisel Rehber | Önce yalnız teknik tasarım ve `feature/GEL-002-kisisel-rehber-065` dalı (main ile aynı) | **18 Kasım kullanıcı düzeltmesi:** ticari tanışma/oda oluşturma çıkarıldı. `guide_workspace.py` mevcut yerel eser, görev, hafıza ve karar izlerini gösterir; yalnız kullanıcı onaylı kişisel ilkeleri sürümler. Oda oluşturmaz veya eser erişimini değiştirmez. |
| Esin Atlası | PR #17 yalnız araştırma; 30+ aday kaynak ve doğrulanamamış video | `inspiration_atlas.py`: Tasarı/Araştırmacı kapsamlı kaynak/atom/karar; **bu aşamada otomatik kaynak tarayıcı yok** |
| GEL-004 skills devamı | PR #19: talimat becerisi, izin ve sürüm kod adayı | 0.66 miras alır; gerçek araç yürütme, auto-skill, kalite kıyas, güvenilmeyen kod kurma **ayrı eksikler** |
| 0.65 sürüm ismi çakışması | GEL-002 planı ve GEL-004 kodu aynı sürümü hedefliyor | 0.65 skills PR #19, 0.66 birleşik GEL-005 adayı; hiçbirini tamamlanmış cihaz sürümü sayma |

### 2) Eski yol haritasında geri planda kalanlar

**A. Koordinasyon:** Görev/ajan seçimini gerçek yetenek/proje durumuna bağlama, bir ajanın çıktısından sonraki uzmana güvenli iş taslağı, hata hafızası ve standart farklı araçlara devir. **Bu adayda** yalnız açık kayıtların ve engellerin bir arada izlenmesi; otomatik görev/harici araç başlatma **yok**.

**B. Sanatsal kalite:** Eşik gerçek ses/müzik/altyazı ve onay; İz ve Gölge üç gerçek konuşmacı, görsel süreklilik, final bölüm; Meczup kitabı 60 şiir/mizanpaj; gerçek video/animasyon render; Türkçe ASR, MP3/FFmpeg dönüşüm, ses/miks; seçili PDF metin katmanının ötesinde OCR. **Bunların 0.66'da kodlandığı iddia edilmez**. Ölçülebilir gerçek dosya/cihaz sınırları sürüm kabulüne yazıldı.

**C. Otomasyon/araştırma/günlük:** Fırsat/yarışma ve özel gün kaynak takipleri, sessiz saat ve uyku/ağ testleri, ChatGPT fırsat bülteniyle mükerrersiz kullanıcı onaylı içe aktarım, YouTube ölçümünden yeni deney, Bugün ekranında tasarruf ölçümü. **Bu adayda** atomik esin/kanıt kayıtları Tasarı'ya eklendi; otomatik web taraması veya dış servis bağlantısı yok.

### 3) Önceki 0.65 adayının açık kabul borçları

Otomatik doğru skill seçimi; allowlist gerçek araç/MCP, paketli kaynak/uzaktan SKILL.md güvenlik denetimi; üretimde A/B kalitesinin ölçülmesi; WebView/erişilebilirlik/dar ekran; SQLite skills geri yükleme ve veri göçü; MatePad UI kabulü. Yeni sürümde eski `agent_skills` ve izin sistemi korunur; 0.65 kodundan gelen gerçek işlem yetkisinin bulunmadığı açıkça belirtilir. 0.66 için ayrıca guide/atlas/gelişim yedek/restore testi yazılır; skills verisiyle beraber **uygulamanın tamamının gerçek Android geri yüklemesi cihazda hâlâ test edilmelidir**.

### 4) Kaynaklı Esin Atlası

`Tasarı / Araştırmacı` mevcut odasını ve eser kapsamını kullanır. Kaynak türü + URL + erişim statüsü + kullanıcının gerçekten gördüğü kesit; aynı kaynaktan birden fazla `observation/idea/locator/risk/proposed_test` atomu; aynı kaynak+konum+fikir tekrarı engeli; farklı kaynakta aynı esin algılandığında otomatik birleştirme **yok**; `draft → reviewed → experiment_proposed → approved_for_experiment/rejected`. Kayıtlı karar kod açma, para harcama veya yayın değildir. İlgili ilk araştırma [PR #17](https://github.com/meczupsanat/meczup-atolye/pull/17) ayrı dalda kalır. Verilen `https://www.youtube.com/watch?v=4LWglS1Wkqk` içeriği **henüz doğrulanmadı**.

### 5) GitHub ve proje hafızası

PR #2–#9'da üst üste dallanmış tarihsel geliştirmeler var; **açık PR, kod eksik anlamına gelmez**. Codex farkları incelemeden toplu merge yok. `GEL-002` eski dalı, `GEL-004` PR #19 ve Esin Atlası PR #17 ayrı; bu dal önceki 0.65 becerilerini temel alır. `project-state.json` 0.64 kurulu sürümü ayrıca tutar; 0.65 imzasız önceki kaynak ve 0.66 imzasız yeni kaynak ayrı gösterilir. Python/Node/CI ve gerçek cihaz kanıtları ayrı seviyelerdedir.

### 6) Uzun vadeli açık işler

Başka modeller/MCP, gerçek render/medya, canlı sağlayıcı API/kota, uzak üç kişilik ekip, OCR/kitap, masaüstü paket, finans veri kaynakları ve deneme hesabı **bağımlılıklarıyla açık tutulur**. Ticari `GEL-003` ve canlı finans emri/broker/24 saat bot **bilinçli erteleme**; yeni kod yazılmadı.

### 7) Karar uygulama durumunun yönetimi

`development_register.py` eski Word bulguları ile `GEL-001..005`, PR #17/#19, sürüm çakışması, kaynak/medya/yayın/finans ve geleceğe ertelenmiş fikirleri **29 satırlık kaynaklı gelişim defteri** olarak açar. Her kaydın alanı, önceliği, bildirilen **sınırlı** durum, referansı ve *sıradaki kabul kanıtı* vardır. Gelişim arayüzünde not/engel/kanıt adayı/Codex inceleme isteği kaydedilebilir; not eklemek `tamamlandı` yazmaz. GitHub canlı API otomatik okunmadığından bu durumlar kayıt tarihine ait başlangıç envanteridir.

**Karar zinciri:** kararlaştırıldı → teknik incelendi → kodlandı → CI → imzalı paket/cihaz → gerçek eser kabulü → tamamlandı. Bu ayrımı bozmamak ana şarttır.

### 8) Kullanıcının ilk sıralaması ve güncel kabul

Kaynak dökümünün sırası: 0.65 kapsamı netleştirme, Codex PR #19 bağımsız incelemesi, Rehber, GEL-001 gerçek kabul, Atlas, öğrenen ajanlar, Eşik final zinciri. **Bu kod dalı önce istemsiz gecikmeyi önlemek için Rehber + Atlas + izleme çekirdeğini inşa etti; diğerleri kapatılmadı**. Cihaz kabulü ve Codex kalite kapısı zorunlu kalır.

## Kodlanan gerçek davranışlar / API

- `tablet/sunucu/guide_workspace.py`: `meczup_personal_versions`, `meczup_personal_events`; `GET /api/rehber-durum` yerel eserler, hafıza, uzman işleri ve açık Meczup görevlerini okur. `POST /api/meczup-kisisel-profil` yalnız kullanıcının onayladığı amaç/çalışma ilkeleri/öncelikler/sınırları sürümlü kaydeder. **Üç soruluk tanışma, ihtiyaçtan oda taslağı ve oda oluşturma YOK**; bunlar gelecekteki ticari ürün düşüncesine aittir. Kişisel bağlam modelde kullanılacaksa sohbet/görev önizlemesi ve ayrı onay gerektirir.
- `tablet/sunucu/inspiration_atlas.py`: `inspiration_sources`, `inspiration_atoms`, `inspiration_decisions`. `GET /api/esin-atlasi?work=...`; `POST /api/esin-kaynak`, `POST /api/esin-fikir`, `POST /api/esin-karar`. Veri kullanıcı kaynaklı, çalıştırılabilir komut değil, HTTPS adresleri bile hiç açılmaz. Kullanıcı kendi gördüğünü belirtir.
- `tablet/sunucu/development_register.py`: `development_register`, `development_evidence`. `GET /api/gelisim-kayitlari`, `POST /api/gelisim-notu`. Hiçbir gelişme notu geçmiş otomatik test/cihaz kanıtını artırmaz.
- `tablet/sunucu/web/gel005.js`: Mevcut Meczup masasının **Meczup'un Hafızası / Esin Atlası / Gelişim** pencereleri. Yeni oda veya bağımsız ajan eklemez.
- `tablet/sunucu/atolye.py`: yalnız **ana cihazın yetkili** `STUDIO_GET/POST` yolları; telefona veri/izin açmaz.
- `tablet/test/test_gel005.py`: yerel HTTP gerçek handler testleri, izin, sürüm çakışması, atomik esin/tekrar, kullanıcı teyidi, başka eserde izolasyon, yeni tabloların ZIP yedeğinde geri gelmesi, yetkisiz endpoint retleri.

## Codex inceleme ve kabul

**ÖNCE OKU:** `AGENTS.md`, `docs/00_BASLA.md`, `project-state.json`, `docs/gelistirmeler/GEL-002-065-rehber-oda-taslagi.md`, `docs/gelistirmeler/GEL-004-agent-skills.md`, bu belge ve kullanıcının sekiz bölümlük [izleme matrisi](GEL-005-ACIK_ISLER_MATRISI.md).

1. `main` 0.64 ve iki aday dalı önce diff/testle karşılaştır; 0.65 PR #19 üzerine gelmiş 0.66 PR sırasını koru. Varsa güvenlik/performans/UX kusurunu aynı dalda düzelt.
2. Taslak eşzamanlılık ve idempotency: sürüm yarışları, eski onay, aynı istek farklı içerik, kimlik tahmini, yanlış iş/eser, harici URL ve prompt injection, bağlı dosyaların kullanıcı izinleri.
3. SQL şema/backup/restore, kesintide transaction rollback, Android WebView/Chaquopy kalıcı verileri, çok büyük kaynak/atom sınırları, bildirim/yerel servis, (skills) tabloları geri yükleme.
4. UI için Playwright/Chromium testleri, `node --check`, dar ekran ve MatePad işlev; `python3 scripts/check_project_memory.py` ve bütün Python regresyon; Android **unsigned** APK üretim kaynak commit'ine göre test.
5. Gerçek cihaz kabulü, 0.64 yedeği ve aynı sertifikalı imzalı güncelleme **yalnız kullanıcının uygun ortamında**. .p12/parolayı GitHub'a koyma. İmzalı paket yoksa `kurulabilir` deme.
6. **Kullanıcı onayı ve bağımsız analiz olmadan merge yok;** ticari ürün ve gerçek dış API işlem yok. Önceki açık PR #2–#9'u topluca birleştirme.

**Orijinal döküm kaynağı:** Kullanıcının `DOC-20260927-WA0000.docx` Word belgesinin 11 sayfası. **[11 sayfanın tam düz metin arşivi](GEL-005-KULLANICI-DOKUMU-2026-11-18.md)** burada kalıcıdır; tablo düzeni Word'dekiyle özdeş değildir. Orijinal DOCX dosyası, ikili içerik ve dosya metaverileri bu depoya yüklenmedi.\n\n**ADR-017 düzeltme sonrası yeni kanıt:** [175 Python testi ve JS/belge denetimi başarılı](https://github.com/meczupsanat/meczup-atolye/actions/runs/44303589414); [aynı `f2296caae4e8f43ae1fdecca51fb7e556fcd2507` SHA'sından imzasız Android APK başarılı](https://github.com/meczupsanat/meczup-atolye/actions/runs/44303578726). Kurulu/gerçek kabul **YOK**. Eski kanıtlar yalnız kendi kaynak commit'leri içindir.

**Son doğrulama özeti:** [175 Python regresyonu, Node ve belge/gizli dosya kontrolü başarılı](https://github.com/meczupsanat/meczup-atolye/actions/runs/44209960633), kaynak `087bd06521403a0e434eb5dc41cd851397cac676`. [Android 0.66-test.1 imzasız derleme başarılı](https://github.com/meczupsanat/meczup-atolye/actions/runs/44209395142), kaynak `02b618df7c3dd37e270767f366a5b318d73bbc48`; daha sonraki değişiklikler yeni kaynak üzerinde yeniden CI'ya tabidir. Fiziksel cihaz ve imzalı güncelleme hâlâ **YOK**.
