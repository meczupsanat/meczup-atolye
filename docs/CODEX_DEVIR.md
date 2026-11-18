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

**0.69 GEL-008 güncellemesi (18 Kasım 2026):** 0.68 GEL-007/PR #24'ün üzerine `feature/GEL-008-gercek-oda-denetimi-069` eklendi. Artık kullanıcı isterse gerçek bağımsız Gemini oda denetimi, HMAC önizleme/maliyet/onayı ve yerel belirsiz çağrı koruması kodu var. Kaynak/davranış sınırları [GEL-008](gelistirmeler/GEL-008-gercek-oda-denetimi-069.md) dosyasında. Codex: PR #19 → #21 → #23 → #24 → bu PR. Özellikle gerçek sağlayıcı çağrı sayısı, veri paylaşımı, ekran/telefon izinleri ve eski SQLite taşımasını sınar. Bu not yazıldığı an CI henüz doğrulanmamıştı.

**0.69 GEL-008 otomatik kanıtı:** [203/203 Python, JS, proje güvenlik testleri](https://github.com/meczupsanat/meczup-atolye/actions/runs/44357667982) ve [imzasız Android 0.69 build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44357651742) kaynak SHA `d615c913842a97d4147fd44c49b54c9d1a15221e` için BAŞARILI. İmzalı/MatePad/canlı Gemini/gerçek eser/Codex henüz YOK. Sonraki dokümantasyon commitleri aynı kaynak testi sanılmasın.

**0.70 GEL-009 (18 Kasım 2026):** [Sohbette "Bunu talimat olarak al" komutu](gelistirmeler/GEL-009-sohbet-sozlu-talimat-070.md) yalnız düzenlenebilir görev taslağı açar, yeni ücretli Gemini mesajı veya kendiliğinden görev açmaz. Serbest sohbet/kurgu/medya ve eski kullanıcı verisi korunur. Codex zinciri main/0.64 → PR #19 → #21 → #23 → #24 → #25 → 0.70 taslak PR. CI bu not oluşturulurken doğrulanmamıştı; denetim SHA bazında yapılmalı.

**0.70 GEL-009 doğrulanmış sonuç:** [203 Python + JS komut testi + syntax/bellek](https://github.com/meczupsanat/meczup-atolye/actions/runs/44359699764) ve [imzasız Android](https://github.com/meczupsanat/meczup-atolye/actions/runs/44359684447) aynı kaynak SHA `e851a74b5fbbaaf44c376791ffa48dd4d394b28b` için geçti. Artefakt `meczup-070-task-routing-candidate-unsigned`. Açık “bunu talimat olarak al” taslağı yerel UI içinde hazırlanır; görev oluşturmaz. İlk geçici JS syntax hatası bu SHA'da giderildi. Codex bağımsız PR zinciri #19→#21→#23→#24→#25→#26; her sürümün ayrı SHA test/dosyası ve gerçek cihaz/gizlilik/maliyet kabulü olmadan main merge YOK.
