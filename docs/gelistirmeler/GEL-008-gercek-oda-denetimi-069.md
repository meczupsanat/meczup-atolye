# GEL-008 — Gerçek oda denetimi / Meczup–Oda–Ajan yürütümü

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-008-gercek-oda-denetimi-069` (öncül GEL-007 / taslak PR #24). **Kaynak adayı:** 0.69-test.1. **main değişmedi.**

## Kullanıcının ihtiyacı ve eski kodun sınırı
Önceki 0.67–0.68'de Meczup→Oda→Ajan→Oda→Meczup olay zinciri görünüyordu; **oda adına ayrı gerçek kalite incelemesi yoktu.** Bu, ajanın çalışmasını bağımsız denetleyen bir oda varmış gibi yorumlanmamalıydı.

## Kodlanan çözüm
- `room_coordination.py`: gerçek oda denetimi için ayrı, saklanan sonuç; model/ajan/oda adı/sürüm/durum, ücretli istek başlamadan kalıcı `Çalışıyor` kaydı; provider belirsizliği halinde `Belirsiz`; tamamlanmış sonucu tekrar ücretlendirmeme.
- `atolye.py`: önce ajan gerçek Gemini yanıtı → **opsiyonel bağımsız gerçek oda Gemini denetimi** → merkezi görevde Meczup'un oda raporlarını sentezlemesi → kullanıcı onayı. Doğrudan odaya verilen görev Meczup modelini araya sokmaz; doğrudan ajana verilen görev oda denetimi çağrısı yapmaz. Ek modelin izinli görev önizlemesinde görülmesi zorunludur.
- `tasks.room_review` eski SQLite kaydına zarar vermeden ek alan; eski görevler varsayılan olarak `0`. Başarılı oda denetimi gerçek kaynak sonucuyla beraber görevin saklanan raporu olur; yeni görevde yalnız açık yeniden deneme ile tekrar çağrı yapılır. Eski görev yeniden başlatıldığında tamamlanan denetim kopyalanır ve tekrar ücretli istek açılmaz.
- `web/index.html` ve `web/atolye.js`: ek Gemini çağrısı kullanıcı tarafından bilerek işaretlenir, **varsayılan kapalı**, fiyat ve modeller bağlam önizlemesinde yer alır, ayrı HMAC onay olmadan görev açılmaz; telefonda bu ekstra izin verilemez. Görev kartında sonuç ve belirsizlik görünür.
- `tablet/test/test_gel008.py`: onay/kopya değiştirme yasağı, Meczup/oda/ajan sırası, doğrudan yol, istek belirsizliği, retry ve eski görev regresyonları.

## Gerçeklik sınırı
Oda artık **kullanıcı seçtiğinde** gerçek bir ayrı Gemini kalite görüşü sunabilir, fakat bu sistem henüz bağımsız araç kullanan, çok adımlı kendi kendine düzelten tam bir oda yöneticisi değildir. Dosyayı açmadan incelemiş sayılmaz. Maliyet model, sağlayıcı, hesap ve kota durumuna bağlı; gerçek canlı hesap testi yapılmadı.

## Doğrulama durumu
Bu kayıt hazırlanırken **CI henüz doğrulanmadı**; test, imzasız build, cihaz ve gerçek insan kabulü ayrı kanıtlanacak. **Not signed / imzalanmadı.** 0.64 kurulu cihaz sürümü korunur. `main`e push/merge yok.

## Codex cumartesi denetimi
PR #19 → #21 → #23 → #24 → bu PR zincirini, gerçek ücretli çağrıların önizleme iznini, HMAC kapsamını, SQLite veri taşıma, idempotency/çift ücret ve belirsiz sonuç korumasını, Android UI ve doğru yönlendirmeyi incele. Ücretli sağlayıcı, imzalı APK, gerçek Eşik dosyası ve cihaz insan kabulünü uydurma.

## Doğrulanan otomatik kabul — 18 Kasım 2026
- Uygulama kaynak SHA `d615c913842a97d4147fd44c49b54c9d1a15221e`.
- [203/203 Python testi + JS sözdizimi + proje belleği/gizli dosya denetimi BAŞARILI](https://github.com/meczupsanat/meczup-atolye/actions/runs/44357667982).
- [Aynı kaynak SHA ile Android 0.69-test.1 imzasız APK build, zipalign/aapt ve artefakt yüklemesi BAŞARILI](https://github.com/meczupsanat/meczup-atolye/actions/runs/44357651742). Artefakt: `meczup-069-task-routing-candidate-unsigned`.
- Sonradan eklenen yalnız dokümantasyon commit'leri bu kaynak SHA'sının kanıtı olarak gösterilmez.
- **İMZALI APK/GERÇEK GEMINI/MATEPAD/GERÇEK ESER KABULÜ/CODEX/MAIN MERGE: YOK.**
