# Sürüm geçmişi — tarihsel, geri alınamaz kayıt düzeni

## Aktif 0.87 adayı

[0.87-test.3 · Tablet denemesinde çıkanlar, tur tur](0.87-test.3.md) (dal `fix/tablet-denemesi-20261229`, sürüm kodu 93). Bütün turlar bitince kurulur.

## Tablette kurulu 0.87-test.2

[0.87-test.2 · 22 Aralık incelemesinin eksikleri kapandı](0.87-test.2.md) (dal `fix/kurulum-oncesi-20261216`, PR #56, sürüm kodu 92). 29 Aralık 2026'da tablette kurulu.

## Kurulmadan geçilen 0.87-test.1

[0.87-test.1 · Kurulum öncesi düzeltmeler: L1–L21 ve L23](0.87-test.1.md) (dal `fix/kurulum-oncesi-20261216`, PR #56, sürüm kodu 91). Kurulmadı ve kurulmayacak (ADR-030).

## Önceki 0.86 sürümü

[0.86-test.2](0.86-test.2.md) (`main`, sürüm kodu 90).

## Önceki 0.86 adayı

[0.86-test.1 · Son hal kurulum adayı: S1–S31 ve kurulum öncesi düzeltmeler D1–D16](0.86-test.1.md) (dal `docs/son-hal-plani-20261203`, PR #49 → `main`, sürüm kodu 89). 0.85-test.1 adı 2 Aralık'ta farklı kodla derlendiği için son hal yeni adla çıkar.

## Önceki 0.85 adayı

[0.85-test.1 · Yaşayan Otomasyon: K1–K17 kalıcı bağlantılar, 3-katmanlı K4 onay, çoklu sosyal hesap/OAuth, yaşayan Meczup + canlı yorumlar, K11/K12 global dublaj ve K14 ev dışından telefon](0.85-test.1.md) (dal `feature/GEL-025-yasayan-otomasyon-085`, sürüm kodu 88). İmza, derleme ve tek toplu MatePad + telefon kabulü ayrı tutulur.

Bu klasör **her kaynak/cihaz sürümüne ait doğrulanabilir geçmişi** saklar. Bir öncekinin üzerine yazılmaz. Her kayıt bir sürümün teknik kaynak ve gerçek kabul kanıtını birlikte taşır.

## Şu anda
- **0.84-test.1 önceki Yaşayan Atölye adayı:** [0.84-test.1](0.84-test.1.md) (sürüm kodu 87, `feature/GEL-024-yasayan-atolye-084`, taslak PR #47; 0.85-test.1 bu tabanın üzerine tüm K1–K17 otomasyonunu ekler).
- **0.83-test.1..4 önceki geliştirme adayları:** [0.83-test.1](0.83-test.1.md), [0.83-test.2](0.83-test.2.md), [0.83-test.3](0.83-test.3.md), [0.83-test.4](0.83-test.4.md).
- **0.82-test.1 kişisel Atölye toplu geliştirme:** [0.82-test.1](0.82-test.1.md).
- **0.81-test.1 imzalı entegrasyon adayı:** [Birleşik Meczup üretimi ve 0.64 veri geçişi](0.81-test.1.md). İmza ve sertifika eşleşmesi doğrulandı. MatePad, telefon ve yaratıcı kabul bekliyor.
- **0.80-test.1 kaynak adayı:** [KURGU-07, insanın son üç konuşmacılı kaba kurguya zamanladığı SRT metnini gerçekten WebM karelerine çizme](0.80-test.1.md). İnsan kaynak onayı, tam SRT SHA kaydı; gerçek cihaz/Codex/kurulum hâlâ ayrı.
- **0.79-test.1 kaynak adayı:** [KURGU-06, kaydedilmiş WebM'yi gerçek oynatıcıda izleme, zaman kodlu SHA yorumu ve isteğe bağlı Kurgu oda işi](0.79-test.1.md). İnsan kabulü değildir; CI, Codex ve MatePad ayrı.
- **0.78-test.1 kaynak adayı:** [KURGU-05, gerçek WebM videoyu onaylı WAV/üç konuşmacı kaynak kanıtıyla yerel esere bağlama](0.78-test.1.md). Yükleme ayrı, bağlama ayrıca onaylı; insan incelemesi, CI ve gerçek MatePad kabulü açık.
- **0.77-test.1 kaynak adayı:** [KURGU-04, gerçek yerel WebM görüntü+WAV ses kaydı](0.77-test.1.md). Dış servis ve MP4 yok; gerçek Chromium/ffprobe, Android ve MatePad kabulü ayrı.
- **0.76-test.1 ayrı dal kaynak adayı:** [Meczup sohbetinde seçili onaylı planın gerçek oda/ajan durumunu izinli kullanma](0.76-test.1.md). Varsayılan gizli; yalnız kullanıcı seçerse imzalı model önizlemesine girer. CI, Codex ve cihaz kabulü ayrı.
- **0.75-test.1 ayrı dal adayı:** [Meczup sohbeti istek kurtarma ve ücretli çağrı güvenliği](0.75-test.1.md). Eski mesajlar korunur, ortak bağlam paylaşımı varsayılan kapalı; gerçek Gemini/MatePad ve Codex kabulü açık.
- **0.74-test.1 kaynak adayı:** [Meczup onaylı planın oda/ajan/teslim geri bildirimi](0.74-test.1.md). Onaylı gerçek kayıtlar dışında sonuç uydurulmaz; CI, cihaz, imza, Codex ve main kabulü ayrı.
- **0.73-test.1 ayrı kaynak adayı:** [İsteğe bağlı Gemini Meczup plan önerisi](0.73-test.1.md). Model yalnız izinli oda/ajan listesi ve kullanıcının hedefinden taslak üretir; ayrı insan onayı olmadan görev yok. CI/Android/Codex/gerçek cihaz ayrı.
- **0.72-test.1 ayrı dal kaynak adayı:** [Meczup çok odalı plan ve açık onay](0.72-test.1.md). Mevcut `/api/ekip-akisi` teslim zinciri kullanılır; bu doküman yazılırken CI/Android, Codex, cihaz/gerçek eser kabulü henüz ayrı doğrulanmadı. `main` ve kurulu 0.64 değişmedi.
- **0.71-test.1 ayrı dal adayı:** [Ek oda Gemini incelemesi](0.71-test.1.md). Cihaz/gerçek model/ana dal kabulü yok; kaynak CI delili ayrıca kaydedilir.
- **0.70-test.1 ayrı kaynak adayı:** [Esin Atlası Crossref künye araması](0.70-test.1.md); CI ve gerçek cihaz sonucu ayrı doğrulanır, main/kurulu 0.64 değişmez.

- **0.69-test.1 ayrı dal adayı:** [Oda teslimleri ve kullanıcı kabulü](0.69-test.1.md); otomatik test/Android, Codex ve MatePad kabulü ayrı. `main` ve kurulu 0.64 aynı.
- **En güncel ayrı dal kaynak adayı:** [0.68-test.1 · Oda yetkisi ve doğru görev yeniden denemesi](0.68-test.1.md), `feature/GEL-007-gorev-yonlendirme-ve-yeniden-deneme-068`. 196 Python testi, JS ve imzasız Android build kaynak SHA `499ff182450f` için başarılı; **Codex, imza ve cihaz kabulü yapılmadı, main ve kurulu 0.64 değişmedi**.

- **En güncel ayrı dal kaynak adayı:** [0.67-test.1 · Serbest Meczup sohbeti, açık talimat ve hiyerarşi](0.67-test.1.md), [taslak PR #23](https://github.com/meczupsanat/meczup-atolye/pull/23). 186 Python test, JS/sürüm kontrolü ve imzasız Android build başarılı. **İmzalı/kurulu sürüm değil, main'de değil.**

- **Yeni ayrı dal kaynak adayı:** [0.66-test.1 · Kişisel Rehber, Esin Atlası ve Gelişim](0.66-test.1.md), `feature/GEL-005-rehber-esin-karar-066`, önceki 0.65 skills temel alınmıştır. **Main ve kurulu 0.64 değişmedi.**

- **Ayrı dalda, henüz imzasız ve kurulu olmayan aday:** [0.65-test.1 · Ajan becerileri](0.65-test.1.md), [taslak PR #19](https://github.com/meczupsanat/meczup-atolye/pull/19). **Main'de değil.**
- **Kullanıcının MatePad'de açtığı son gerçek sürüm:** [0.64-test.1 — imzalı kurulum, MatePad açılışı ve önceki kayıtlar korundu](0.64-test.1.md).
- **Önceki 0.63 ve daha eski sürümler:** PR #1–#9, `docs/arsiv/DURUM_RAPORU.md` ve `docs/arsiv/GUNCEL_DURUM_064.md` tarihsel referanstır. Bu eski sürümler için tüm ayrıntıyı tek tek yeniden oluşturulmuş sürüm manifesti varmış gibi sunma.

**Yeni sürümde:** `SABLON.md` kopyasıyla `<version>.md` aç. `project-state.json` yalnız **güncel** kaydı gösterir. `AGENTS.md` ve `docs/00_BASLA.md` genel kaldığı için sürüm numarasıyla eskimez.

## Değişmez iz ilkeleri
- Tarihsel sürüm kaydı ve belirli commit'e bağlanan test delili korunur. Sonradan bir kusur bulunursa eski delili silmek yerine tarihli düzeltme/not eklenir.
- İmzasız APK'nın SHA-256'sı, imzalı APK'nın SHA-256'sı ile aynı değildir; paket türü açık yazılır.
- Kaynak commit, GitHub Actions derlemesi, son imzalı APK ve gerçek cihaz kabulü **ayrı kimlikler/kanıtlardır**.
- CI artefaktları süreli olabilir; kalıcı sürüm kaydı en az dosya adı/özeti/kaynak ve güvenli teslim konumunu tanımlar.
- `main` sonraki sürüme ilerlerken önceki kaynak commit ve sürüm delili kaybolmaz.
- İmza anahtarı, şifreli yedek parolası, OAuth sırları ve özel eserler GitHub'da yoktur.

[Her sürümün kapanış protokolü](../SURUM_VE_DEVIR_PROTOKOLU.md)
