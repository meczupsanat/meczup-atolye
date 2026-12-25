# Bağımsız geliştirme kayıtları

## GEL-025 · Yaşayan Otomasyon (0.85-test.1, sürüm kodu 88)

[Yaşayan Otomasyon: K1–K17 kalıcı bağlantılar, 3-katmanlı K4 onay/bütçe, çoklu sosyal hesap/OAuth, yaşayan Meczup + canlı yorumlar, K11/K12 global dublaj/tek kişi kurgu ve K14 ev dışından telefon](GEL-025-yasayan-otomasyon-085.md). Dal `feature/GEL-025-yasayan-otomasyon-085`.

## GEL-024 · Yaşayan Atölye (0.84-test.1, sürüm kodu 87)

[Yaşayan Atölye mimarisi, kalıcı şifreli kasa, canlı hiyerarşi, 3-katmanlı klasör düzeni ve FFmpeg’siz 2.5D sesli video stüdyosu](GEL-024-yasayan-atolye-084.md). Dal `feature/GEL-024-yasayan-atolye-084` (0.85-test.1 adayı bu taban üzerine inşa edildi).

## GEL-023 · Bölümden yayına, tanıtıma ve öğrenmeye

[Eşik yayın döngüsü incelemesi](GEL-023-bolum-yayin-tanitim-denetim-dongusu.md) · [GEL-023 durum kontrolü](GEL-023-DURUM.md). 0.83 dalında kodlandı ve otomatik testlerden geçti; toplu fiziksel kabul 0.84 ile birleştirildi.

## GEL-022 · Aktif kişisel toplu geliştirme

[Kapsam ve devam kaydı](GEL-022-kisisel-atolye-toplu-tamamlama.md) · [ilk sürümden güncel koda eşleme](GEL-022-kapsam-esleme.md). Ticari Atölye hariç, ayrı 0.82 dalı. Test ve imza durumunu güncel sürüm kaydından oku.

## GEL-021 · 21 Kasım kapsamlı inceleme

[Amaç, güncel kod, ayrı dal fikirleri ve doğru devam sırası](GEL-021-kapsamli-inceleme-ve-meczup-akisi.md). Kaynak incelemesi ve geliştirme önerisi, yeni uygulama sürümü değil.

## GEL-020 · Güncel entegrasyon

[Birleşik üretim ve 0.64 veri geçişi](GEL-020-birlesik-uretim-ve-064-gecisi.md).

Bu klasör her geliştirme/arıza için **birbirinden ayrılabilen, Codex'e tek başına aktarılabilir** teknik dosyalar tutar. Bu klasördeki bir fikir veya planın bulunması **koda uygulanmış** olduğu anlamına gelmez.

## Kimlik ve adlandırma
- `GEL-001-kisa-konu.md`, `GEL-002-...` biçiminde kalıcı numara kullan.
- Bir dosya bir sorunu veya kullanıcıya anlamlı bir özelliği kapsar. Bağımlılığı ayrıysa başka numara aç.
- Statü: `Öneri` → `İnceleniyor` → `Planlandı` → `Kodlandı` → `Otomatik test geçti` → `Cihaz kabulü geçti` → `Tamamlandı`. Engelliyse `Engelli` ve gerekçesi yaz.
- Bir öngörüyü doğrulanmış uygulama davranışı gibi kaydetme.

## Her geliştirme için dosya şablonu

```md
# GEL-XXX — Geliştirme adı
Tarih: YYYY-AA-GG
Durum: Öneri
Başlangıç kaynak: main @ [SHA]
Öncelik: P0 / P1 / P2

## Kullanıcı problemi / hedef
...

## Şu an kaynakta gerçekten ne var?
Kod yolu, mevcut fonksiyonlar, geçmiş kabul ve açık belirsizlik.

## Önerilen davranış
Girdi, çıktı, etkilenen ekranlar ve veriler.

## Etkilenen dosyalar / mimari
...

## Bağımlılıklar / güvenlik / geri dönüş
...

## Kod uygulaması / PR
Dal, commit, PR, değişen dosyalar.

## Test ve kanıt
Birimi, entegrasyonu, tarayıcı, MatePad, telefon, gerçek eser, canlı hesap
ayrı ayrı: geçti / başarısız / çalıştırılmadı.
Test verisi gerçek eserle karıştırılmaz.

## Kullanıcı kabul koşulları
...

## Açık işler ve sıradaki tek adım
...
```

## Öncelikli doğrulama
- [GEL-027 — Yaşayan Hafıza Sarayı, kendiliğinden belirginleşen iş sınıfları ve `0 token` yerel bilgi / kural mimarisi (`Alak — Asr — İnşirah`)](GEL-027-hafiza-sarayi-ve-evrensel-irade-mimarisi.md) — *(Geçti: `A-Ek` ve `C-Ek` kodlandı, bkz. ADR-028'in durumu ve ADR-033–036, ADR-045, ADR-047; `D` açık, kurulumdan sonra.)* **Öneri / Mimari Tasarım ve Uygulama Planı (13–14 Aralık 2026, v2, `ADR-028`)**; 13 Aralık tek yol haritasıyla uyumlu olarak `A-Ek` (5 kesin çalışma zamanı düzeltmesi), `C-Ek` (yaşayan iş sınıfları, kalıcı `SQLite FTS5`, 10 odada yerel öncelik, `Wikipedia/OpenAlex/Crossref/arXiv` açık veri kapıları ve ölçülebilir `Alak/Asr/İnşirah` kuralları) ve `D` (ileri aşama şema/rota konsolidasyonu) dilimlerine ayrılmıştır.
- [GEL-026 — Mimari evrim, sıfır gereksiz manuel adım, kendi kendini geliştiren hafıza ve esin planı](GEL-026-mimari-evrim-ve-esin-plani.md) — *(Geçti: A–D 0.86-test.2'de kodlandı, bkz. SON_HAL 8f; B1 sonradan düzeldi, ADR-032.)* **Planlandı (6 Aralık 2026)**; SON_HAL 8f (M10–M21) bittikten hemen sonra, ara APK kurulmadan kodlanacak.
- [GEL-019 — son üç sesli kurguya insanın uyarladığı SRT'yi gerçek WebM görüntü karelerine işle](GEL-019-kurgu07-insan-srt-gercek-webm-kare-080.md) — 0.80 ayrı kaynak adayı; otomatik konuşma tanıma ve ses/metin garantisi yok, kaynak SRT ayrı SHA ile esere bağlanır.
- [GEL-018 — kaynak bütünlüğü doğrulanmış gerçek WebM'yi Eser Merkezi'nde izle, zaman kodlu yorumla ve açık onayla Kurgu odasına gönder](GEL-018-webm-yerel-izleme-zaman-kodlu-yorum-079.md) — 0.79 bağımsız taslak, mevcut proje yorum motorunu yeniden kullanır.
- [GEL-017 — KURGU-04 gerçek WebM çıktısını kalıcı eser/oda taslaklarına kaynak SHA-256 iziyle kaydetme](GEL-017-webm-eser-arsivi-kaynak-izi-078.md) — 0.78 ayrı dal; WebM doğrulaması, ZIP yedeği, insan teslim/onay ayrımı ve gerçek Android kabulü açık.
- [GEL-016 — üç konuşmacı kaba kurgusunu gerçek yerel WebM video+ses dosyasına kodlama](GEL-016-kurgu03-yerel-webm-video-077.md) — 0.77 kaynak adayı, kullanıcının MP4 ve nihai sanat kabulüyle karıştırılmamalı.
- [GEL-015 — Meczup ile seçilen planın gerçek teslim/oda durumunu sohbet içinde konuşma](GEL-015-meczup-sohbet-gercek-plan-durumu-076.md) — 0.76 dal adayı; plan verisi varsayılan olarak modele gönderilmez, Codex ve gerçek cihaz kabulü açık.
- [GEL-014 — Meczup sohbet isteği kurtarma, yarım kalan ücretli isteği koruma](GEL-014-meczup-sohbet-istek-kurtarma-075.md) — 0.75 aday; fiziksel cihaz, gerçek Gemini faturası ve bağımsız Codex incelemesi açık.
- [GEL-013 — Oda/ajan/teslim ve inceleme sonuçlarının Meczup'a geri dönmesi](GEL-013-meczup-oda-teslim-geribildirim-074.md) — 0.74 kaynak adayı; gerçek Eşik/MatePad ve bağımsız inceleme açık.
- [GEL-012 — Gemini ile onaylı Meczup plan önerisi, ayrı maliyet/insan kapısı](GEL-012-gemini-meczup-plan-onerisi-073.md) — 0.73 dal adayı, canlı gerçek hesap ve fiziksel cihaz kabulü açık.
- [GEL-011 — Meczup çok odalı planı, imzalı önizleme ve gerçek teslim zinciri](GEL-011-meczup-plan-onayli-oda-akisi-072.md) — 0.72 kaynak adayı, test ve cihaz kabulü açık; sohbet kendiliğinden görev değildir.
- [GEL-010 — Kullanıcı onaylı ek Gemini oda metin incelemesi](GEL-010-oda-ai-denetimi-onayli-071.md) — varsayılan kapalı/ek ücretli; gerçek eser ve canlı model kabulü ayrı.
- [GEL-009 — Esin Atlası isteğe bağlı Crossref kaynak keşfi](GEL-009-esin-atlasi-kaynak-kesfi-070.md) — 0.70 ayrı kaynak adayı; yalnız bibliyografik künyeler; gerçek makale incelemesi veya onaysız esin üretimi değil.

- [GEL-008 — Görevlerde izlenebilir oda teslimi, otomatik ön kontrol ve kabul ayrımı](GEL-008-oda-teslimleri-ve-kabul-069.md) — 0.69 aday; gerçek oda bağımsız AI denetimi ve cihaz kabulü henüz YOK.
- [GEL-007 — Görev yönlendirmede oda yetkisi, doğrudan görev yeniden denemesi](GEL-007-gorev-yonlendirme-yeniden-deneme-068.md) — 0.68-test.1 ayrı dal kaynak adayı; CI, Codex, gerçek cihaz ve main birleşmesi bekliyor.
- [GEL-001 — 0.64 gerçek Eşik ve telefon kabulü](GEL-001-064-gercek-kabul.md) (**P0, henüz açık**).
- [GEL-002 — 0.65 için kişisel Rehber ve oda önerisi](GEL-002-065-rehber-oda-taslagi.md) (**kodlamaya hazır tasarım, uygulanmadı**).
- [GEL-006 — Meczup serbest sohbeti, seçili talimat ve oda/ajan hiyerarşisi](GEL-006-serbest-meczup-sohbeti-hiyerarsi-067.md) — 0.67-test.1 ayrı dal/PR #23; gerçek cihaz kabulü açık. *(Tarihsel not: ayrı dal denemesi olan [GEL-006-otonom-uretim-motoru.md](GEL-006-otonom-uretim-motoru.md) numara çakışması nedeniyle arşiv niteliğindedir; kanonik 0.67 kaydı `GEL-006-serbest-meczup-sohbeti-hiyerarsi-067.md`, otonom yürütücü ise `GEL-020`/`GEL-024` içindedir.)*
- [GEL-005 — 11 sayfalık açık iş dökümü / Rehber + Esin Atlası + Gelişim, 0.66 adayı](GEL-005-rehber-esin-karar-066.md) — [eksik işler matrisi](GEL-005-ACIK_ISLER_MATRISI.md), [11 sayfalık kaynak metin](GEL-005-KULLANICI-DOKUMU-2026-11-18.md); *(tarihsel numara çakışması: [GEL-005-gorev-zinciri-guvencesi.md](GEL-005-gorev-zinciri-guvencesi.md) ayrı dal taslağıdır).*
- [GEL-004 — Ajan beceri kataloğu ve kontrollü talimat/skill sürümleri](GEL-004-agent-skills.md) (**0.65-test.1 aday dalında kodlandı**; *(tarihsel numara çakışması: [GEL-004-sohbet-talimat-derleyici.md](GEL-004-sohbet-talimat-derleyici.md) ayrı dal taslağıdır)*).
- [GEL-003 — Ticari ilk sohbet ve kullanıcıya özgü Atölye pilotu](GEL-003-ticari-karsilama-pilotu.md) (**ürün keşfi**).
- Codex'in mevcut sistem ve genel öncelik dosyaları: [Güncel durum](../arsiv/GUNCEL_DURUM_064.md), [Codex devir](../arsiv/CODEX_DEVIR.md), [Toplu plan](../TOPLU_GELISTIRME_PLANI.md).
