# GEL-013 — Meczup oda/ajan/teslim geri bildirimi

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-013-meczup-geribildirim-raporu-074` (0.73 PR #31 üzerine). **Ana dal ve kurulu 0.64 değişmez.**

## Sorun
Meczup'un konuşma → taslak → onaylı çok odalı iş zinciri (0.72–0.73) çalışsa bile ekip odalarının gerçek teslim sonucu Meczup'un tek raporunda görülemiyordu. Oda devri olayları vardı ancak kullanıcı "kim yaptı, hangi dosya/versiyon incelendi, ne onaylandı, sıradaki karar nedir?" sorusuna konuşma merkezi üzerinden açık yanıt alamıyordu.

## Kod değişikliği
- `tablet/sunucu/meczup_plan_report.py`: Yalnız **kullanıcı tarafından açılmış Meczup planının** kayıtlı ekip işleri, oda/ajan atanması, bağlı ajan taslakları, teslim sürümü/notu/kaynak dosya kimliği/özet değeri, son bağımsız denetim `reviewer/verdict/note`, ret/düzeltme/bekleyen onay ve sıradaki kullanıcı kararı sunucuda **sadece oku** akışıyla toplanır. Tamamlandı demek için her aşamada `Devredildi` veya `Onaylandı` ve güncel teslimde `Geçti` insan denetimi şarttır. İşlem yalnız mevcut SQLite kaydını okur; dosya içeriği açılmaz, harici API çağrılmaz, ücret/yayın/görev tetiklenmez. Yetkisi kaldırılan oda geçmişte görünür ama sonraki eylem erişim uyarısı verir. Özet `fingerprint` ile durum farklılığı gösterilebilir.
- `atolye.py`: ana cihazın erişim korumasını kullanan GET `/api/meczup-plan-rapor?work=...&plan=...`. Başka eser ve Meczup olmayan iş akışları reddedilir.
- `web/meczup-plan.js`: onaylanmış plan kartından "Meczup’un oda → ajan → kullanıcı geri bildirim raporunu aç". Her aşamada gerçek durum ve varsa teslim/denetim/ajan özeti okunur, açıklamalı olarak kullanıcıya gösterilir. İçerik güvenli DOM text düğümlerine yazılır, HTML gibi çalıştırılmaz.
- `tablet/test/test_gel013.py`: gerçek HTTP/SQLite; ilk iş, onaysız teslim, ayrı denetim ve insan onayı, sonraki oda devir, son karar, başka eser erişim ret, izin iptali, modellik/yayın olmaması.

## Dürüst kapsam
Meczup'un burada yaptığı **yerel kayıt temelli özetlemedir**; ikinci bağımsız model kontrolü, gerçek ses/video oynatıp inceleme, garanti edilen yaratıcı kalite, son sanat onayı veya otomatik yayın değildir. Ajanın henüz **onaylanmamış** metni gerçek onaylı teslim sayılmaz. Harici medya/ASR/LLM üretimi bu özellik değildir. Kullanıcı gerçek dosyayı ayrıca görür/dinler; yayını ayrı onaylar. Ticari onboarding değildir (ADR-017).

## Kanıt ve açık işler
Tam kaynak SHA ve Python/JS/Android CI kanıtı yalnız başarılı koşu sonrasında eklenir. Canlı cihaz, gerçek Eşik/İz ve Gölge, yeni imzalı APK ve bağımsız Codex incelemesi **henüz yapılmadı**. Codex sırası: #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → GEL-013. Main yalnız gerekli bağımsız inceleme ve kullanıcının onayından sonra.

## Tamamlanan otomatik kaynak denetimi
Kaynak SHA `eb88eae48befa2d76b8764bab6590915528e6dcf`: [228/228 Python, JS ve proje güvenlik kontrolleri](https://github.com/meczupsanat/meczup-atolye/actions/runs/44397386238) başarılı; [0.74 imzasız Android build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44397329393) başarılı, artefakt `meczup-074-meczup-room-report-candidate-unsigned`. Bu kanıt gerçek ses/video kullanıcı kabulü değildir; gerçek cihaz, imza, canlı Gemini ve Codex incelemesi açık.
