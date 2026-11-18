# Codex devir kapısı — sürümden bağımsız\n\n**18 Kasım 2026 ADR-018 güncel sıralama:** Kurulu main/0.64 → PR #19/0.65 skills → PR #21/0.66 Atlas/Hafıza → **PR #23/0.67 Meczup serbest sohbet ve hiyerarşi**. [GEL-006](gelistirmeler/GEL-006-serbest-meczup-sohbeti-hiyerarsi-067.md) eski quick-brief/komut karışmasını düzeltir. 186 Python testi ve Android unsigned build aynı SHA `4924dd681c271b954cb0e6e4ed667f99a593a42a` üzerinden başarıyla geçti. İmzalı APK ve cihaz kabulü yok. Kullanıcı onayı olmadan merge yok.

**18 Kasım 2026 güncel dal sırası:** `main` / 0.64 kurulu → [PR #19](https://github.com/meczupsanat/meczup-atolye/pull/19) / 0.65 skills temel dal → [PR #21](https://github.com/meczupsanat/meczup-atolye/pull/21) / 0.66 kişisel Rehber + Esin Atlası + Gelişim, **taslak ve ana dala birleşmemiş**. [11 sayfalık kaynak döküm](gelistirmeler/GEL-005-KULLANICI-DOKUMU-2026-11-18.md), [GEL-005 teknik/güvenlik devir planı](gelistirmeler/GEL-005-rehber-esin-karar-066.md), [matris](gelistirmeler/GEL-005-ACIK_ISLER_MATRISI.md). Önce bağımsız eleştirel inceleme; sonra kullanıcı onayı. 0.64 GEL-001 gerçek cihaz kabulü açık.\n

> **Bu dosya artık ayrı bir sürüm belleği değildir.** Codex'in okumasını kolaylaştıran kalıcı yönlendirmedir. 0.64'ün tarihsel teknik ve cihaz kabul bilgisi [0.64 sürüm kaydında](surumler/0.64-test.1.md) korunur.

**Codex veya başka bir kod aracı:**
1. [Genel başlangıcı](00_BASLA.md) aç.
2. Depo kökündeki [`project-state.json`](../project-state.json) dosyasından güncel sürümü ve onun `release_record` / `open_acceptance` yollarını oku.
3. [Proje pusulası](PROJE_PUSULASI.md), [mimari harita](MIMARI_HARITASI.md), [yol haritası](YOL_HARITASI.md) ve [karar günlüğünü](KARAR_GUNLUGU.md) incele.
4. Sonra gerçek kodu, ilgili birim ve entegrasyon testlerini kontrol et. Eski `docs/DURUM_RAPORU.md` gibi raporların tarihini/commit'ini karıştırma.
5. Eksik iş için [bağımsız GEL kaydı](gelistirmeler/README.md) oluştur/ilerlet; [sürüm/devir protokolünü](SURUM_VE_DEVIR_PROTOKOLU.md) izle.
6. Kodda ve/veya kaynak kabulünde ilerledikten sonra GitHub'da özetin yanı sıra **kanıtlı ayrıntıyı** da bırak: sürüm/commit, çıktılar, geçen/geçmeyen/çalışmayan testler, açık risk, bir sonraki tek iş.

**Temel sınır:** İmza anahtarı, parolalar, özel eserler ve uygulamanın canlı veritabanı GitHub'da değildir. Yetki veya materyal gereken adımı uydurma; sır paylaşımı istemeden güvenli ayrımı koru.

**Kısa görev:** “Bu depodaki `AGENTS.md` ve `docs/00_BASLA.md` ile başla; `project-state.json` hangi sürüme işaret ediyorsa onun son açık GEL işinden devam et. Geçmişi yeniden üretme; yapılan değişiklikleri GitHub'da kaydet.”


## 18 Kasım 2026 — ADR-019 / Codex tekrar açılınca
Kullanıcı 21 Kasım 2026 Cumartesi gününe kadar Codex kullanamıyor. Bu arada yalnız ayrı aday dalı geliştiriliyor. Zincir: main/0.64 → PR #19/0.65 → PR #21/0.66 → PR #23/0.67 → GEL-007/0.68. Denetim: oda yetkisi, rol seçimi, doğrudan görevlerin yeniden denemesi ve eski SQLite verisi, HMAC/gizlilik/ücretli dış çağrı, UI, veri kaybı, gerçek cihaz/kullanıcı kabulü. [GEL-007](gelistirmeler/GEL-007-gorev-yonlendirme-yeniden-deneme-068.md). Codex sonuçları ve kullanıcı onayı gelmeden main merge yok. İmzalı APK üretilmedi.

**0.68 GEL-007 kanıtlı giriş (18 Kasım 2026):** [196/196 Python+JS+proje güvenliği](https://github.com/meczupsanat/meczup-atolye/actions/runs/44352369343) ve [imzasız Android APK](https://github.com/meczupsanat/meczup-atolye/actions/runs/44352359522) aynı kaynak SHA `499ff182450f70c3e154e3028c842ef89b6ee987` üzerinde başarılı. Artefakt `meczup-068-task-routing-candidate-unsigned`, imzalı/kurulu değil. İlk bağımsız Codex görevleri: PR #19 → #21 → #23 → #24; 0.68'de hem merkezî talimat hem `/api/ekip` yönlendirme, eski görevlerin `route` migrasyonu, doğrudan rota onay/retry testlerini incele. Doğrudan main push/merge yok.

## 18 Kasım 2026 — GEL-008 / 0.69
Sıra: PR #19/0.65 → #21/0.66 → #23/0.67 → #24/0.68 → GEL-008/0.69. [GEL-008](gelistirmeler/GEL-008-oda-teslimleri-ve-kabul-069.md): mevcut iş hattına oda ön kontrol kaydı, çıktı SHA-256, kesinti/tekrar deneme kaynak izi ve kullanıcı onayı sınırı. **Bu gerçek bağımsız oda AI analizi değildir.** Eski SQLite verisi, thread-safety, telefon veri gizliliği, aynı sonuçla tekrar çalıştırma, bütçe ve şüpheli dosya erişimi ayrıca incelenmeli. Koddan/dokümandan ötürü kurulmuş veya test edilmiş sayma. Main'e merge için kullanıcı kararı gerekiyor.

## 18 Kasım 2026 — GEL-009 kaynak keşfi
0.70 için `feature/GEL-009-esin-kaynak-kesfi-070` dalında mevcut Crossref kamuya açık bibliyografik araması Esin Atlası'na bağlandı. Kullanıcı yalnız seçili DOI bağlantısını `link_only` olarak kaydeder. Metin okundu/kanıt elde edildi iddiası yok. Codex: kamuya yalnız sorgu gönderimi, XSS, URL/DOI kontrolü, eser kapsamında kayıt, retry/duplicate, test/CI ve gerçek Android kullanıcı onaylarını incele. Önceki PR #19→#21→#23→#24→#27 devam eder. Main'e merge yok.

## 18 Kasım 2026 — GEL-010 gerçek ayrı oda Gemini denetimi (isteğe bağlı)
0.71 dalı `feature/GEL-010-istege-bagli-oda-denetimi-071`: kullanıcı ayrı checkbox'la ek ücretli oda model denetimi ister; tam model listesi ve ek çağrı sayısı HMAC onaylı önizleme ile kullanıcıya sunulur. Ek çağrı varsayılan kapalı. Ajan cevabı SHA-256'ya bağlanan bağımsız oda model yanıtı ayrı saklanır; retry içeriği devralır, onaysız ikinci ücret yok. Codex özellikle `task_context_signature` model haritası, gizlilik/özel dosya, maliyet/yeniden deneme, eski DB migrasyonu, doğrudan görev ve gerçek cihaz ekranını kontrol etmeli. Ana dal merge ve imza yok.

## 18 Kasım 2026 — en güncel GEL-011 / 0.72
Dal: `feature/GEL-011-meczup-plan-onay-ve-oda-akisi-072`; PR sırası **#19 → #21 → #23 → #24 → #27 → #28 → #29 → GEL-011**. Meczup'un sohbetten yalnız **seçili metni** plan taslağına taşıması, oda/ajan/erişim kapsamı, HMAC plan önizlemesi, tekil istek kimliği ve tekrar gönderim, insan teslim denetimi/onayı, sonraki odanın doğru seçilmesi, eski SQLite ve Android WebView regresyonu bağımsız kontrol edilmeli. Plan otomatik Gemini planlaması, harici araç kullanımı veya medya üretimi değildir. Test SHA'sı ayrı kaydedilir; gerçek MatePad/Eşik kabulü ve kullanıcı onayı olmadan main merge yok.

## 18 Kasım 2026 — GEL-012 / 0.73 opsiyonel Gemini plan önerisi
Sıralama: main/0.64 → PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → GEL-012. [Teknik kayıt](gelistirmeler/GEL-012-gemini-meczup-plan-onerisi-073.md). Meczup planı için kullanıcının hedefi + izinli oda/ajanların **tam gönderim önizlemesi**, HMAC, ayrı ücretli çağrı onayı, `paid_requests` idempotency/belirsiz durum, model JSON'unun izin ve şemaya uygunluğu, insanın ayrı imzalı plan onayı (0.72), gerçek Gemini/MatePad ve özel eser/medya izolasyonu bağımsız denetlenir. Model yanıtı asla otomatik iş, dış platform yayını veya ücretli başka araç başlatmaz. İmzalı APK ve main merge yok; gerçek cihaz kabulü kullanıcıya bağlı.

## 18 Kasım 2026 — GEL-013 / 0.74 Meczup gerçek geri bildirim raporu
Temel sıra: PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → GEL-013. Bu dalda önceki planın gerçek `company_jobs`/teslim/review/ajan çalışma izleri ve sıradaki kullanıcı kararı Meczup'a dönüyor. Denetçi: yetkisiz eser erişimi; gerçek onay yokken 'tamamlandı' sayılmaması; başka planın bilgisi; eski SQLite ve dosya başlıkları; dönen metinlerde HTML/XSS; kullanıcı onayını/yayını atlamama; sahte model/gerçek medya iddiaları; test SHA ve Android/MatePad kabulü. İmzalı APK, gerçek cihaz veya main merge henüz yapılmadı.

## 18 Kasım 2026 — GEL-014 / 0.75 Meczup serbest sohbeti güvenli istek kurtarma
Temel yığın: PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → #32 → GEL-014. Ana sohbet başarılı `request_id` tekrarında tam yanıtı yeniden ücretlendirmeden verir. Hatalı veya sunucu kesintisinde sonucu belirsiz Gemini istekleri `uncertain` kalır; read-only durum sorgusu ve arayüz geçmişi görünürdür. Ücretli istek **otomatik yeniden başlatılmaz**. Ortak eser/hafıza verisi gönderme varsayılan kapalı. İncelemede SQLite eski şema migrasyonu, hata sonrası kısmi veri, sağlayıcı çağrısı, özel prompt, idempotency/suçlu retry, WebView ve gizlilik sınırı; gerçek Gemini ücreti, MatePad kullanıcı testi ayrı tutulmalı. `main` merge, imzalı APK veya gerçek eser kabulü YOK.

## 19 Kasım 2026 — GEL-015 / 0.76 Meczup serbest sohbeti gerçek plan durumu
**Denetim zinciri:** PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → #32 → #33 → GEL-015. Normal sohbet modeli, kullanıcı açıkça **tek onaylı planı** seçip kutuyu işaretlerse ilgili eserin oda/ajan/teslim/bağımsız insan denetimi **sınırlı gerçek durumunu** ayrı HMAC-gönderim önizlemesine ekler; not, dosya, özel ajan talimatları ve harici medya otomatik gönderilmez. Salt yerel statü görüntüleme ücretli değildir. İzin kapalıyken mevcut sohbet geçmişi/geri oynatma davranışı korunur; iş ve yayın emirleri **asla otomatik açılmaz**. Codex: iş/plan kapsamı, prompt sızıntısı, onay eskimesi, yeniden ücretlendirme, gerçek review/doğruluk, WebView, SQLite yedek ve fiziksel MatePad regresyonunu kontrol et. Tam kaynak SHA ve CI kanıtı ayrıca eklenecek, Codex/cihaz/main merge henüz yok.
