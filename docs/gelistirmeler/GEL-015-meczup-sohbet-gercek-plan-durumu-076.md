# GEL-015 — Meczup ile onaylı planın gerçek durumunu konuşmak

**Tarih:** 19 Kasım 2026. **Dal:** `feature/GEL-015-meczup-sohbet-plan-durumu-076` (0.75 / PR #33 üzerine). **Ana dal ve kurulu 0.64 korunur.** Kaynak adayı: imza/MatePad/Codex kabulü açık.

## Açık gerçek ihtiyaç
0.72–0.74'te onaylı çok odalı plan, gerçek teslim onayı ve Meczup geri bildirim raporu vardı; 0.75'te normal Meczup sohbeti güvenli retry ve ücretli istek kontrolüne kavuştu. Ancak Meczup, sohbet sırasında gerçek oda/ajan/teslim durumunu **isteğe bağlı** göremiyordu. Gerçek rapor başka ekrandaydı. Meczup'un hayali ilerleme bildirmeden gerçek işe referans vermesi gerekiyordu.

## Kod
- `meczup_dialogue.plan_options` ve GET `/api/meczup-sohbet-planlar`: Cihazın onaylı Meczup planlarını (eser başlığı, plan başlığı, kimlik) listeler. Otomatik dış paylaşım YOK. Sadece ana Atölye kimlik kontrolü. İlgisiz manuel ekip iş akışı dahil değil.
- `meczup_dialogue.approved_plan_snapshot`: Yalnız kullanıcının **tek bir seçtiği** esere bağlı onaylı planın mevcut `meczup_plan_report.listing` durumundan sınırlı veri çıkarır: eser/plan başlığı, oda/ajan, adım başlığı, durum, teslim sürümü, güncel insan denetimi kararı, tamamlanan adım sayısı ve sonraki kullanıcı kararı. **Ham teslim/ajan notu, özel eser, dosya adı, SHA, dosya baytı, dış adres, maliyet bilgisi ve başka eserlerin kayıtları bu özel blokta yer almaz.**
- Meczup sohbetine `include_plan_status` varsayılan **false**; `plan_work` ve `plan_id` ancak açıkça seçildiğinde doğrulanır. HMAC-gönderim önizlemesi **tam anlık durumu ve model adını** bağlar. Durum/izin değişirse eski onay çalışmaz; yeni önizleme gerekir. Aynı başarılı sohbet isteği idempotent geri oynatılır. Daha önceki onaysız sohbet isteği fingerprint'i değiştirilmedi.
- `web/meczup-dialogue.js`: İsteğe bağlı "onaylı planı seç", "plan durumunu önce yerelde göster" (**Gemini kredisi harcamaz**), "yalnız bu planın durumunu sohbet önizlemesine ekle" kutusu varsayılan **kapalı**. Tam veri istemi her ücretli Gemini mesajında önizlenir. Normal sohbet hiçbir zaman otomatik görev, oda/ajan çağrısı veya yayına dönüşmez.
- `tablet/test/test_gel015.py`: Gerçek HTTP/SQLite izin, boş geçmiş, ham özel not sızdırmama, iptal edilen/kaybolan eser veya manuel plan retleri, eskimiş HMAC, ayrı onay, Gemini mock idempotency, telefon/kimlik erişimi, sıfır görev/yayın.

## Kabul sınırları
Bu **gerçek veriye dayanan plan-durumu sohbet bağlamıdır**, özerk medya analizi/AI ajan yürütme değildir. Meczup yanıtı gerçek ses/video izlediğini iddia etmemelidir. Plan durumu modeli ücretli Gemini isteğiyle ancak **kullanıcının ayrı sohbet onayı** sonrası paylaşılır; yerel görüntüleme ücretsizdir. Oda devri, görev planı, yayın ve harici araçlar yine ayrı insan onayı ister. Canlı Gemini kalite/ücret, fiziksel MatePad/Eşik, imza ve Codex kabulü henüz yapılmadı. Ticari onboarding kodlanmadı (ADR-017).

## CI ve devir
Başarılı tam Python/JS/Android imzasız kaynak SHA kanıtı koşudan sonra eklenecek. Codex inceleme sırası PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → #32 → #33 → GEL-015. `main` merge kullanıcı kararı sonrasında.

## CI kanıtı ve sınırlı teknik kabul
Kaynak SHA `e73dccb79fa4459e691d39c270f53204b2c527a3` için [242/242 Python/JS/proje güvenlik kontrolü](https://github.com/meczupsanat/meczup-atolye/actions/runs/44412463822) ve [Android imzasız 0.76 derlemesi](https://github.com/meczupsanat/meczup-atolye/actions/runs/44412463531) **geçti**. İndirilebilir build artefaktı `meczup-076-meczup-plan-chat-candidate-unsigned`. Sağlayıcı gerçek ücret/yanıt, mobil kullanıcı kabulü veya bağımsız Codex denetimi bu otomatik testlerden çıkarsanamaz.
