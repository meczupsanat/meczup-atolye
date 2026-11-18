# GEL-010 — Ayrı oda Gemini değerlendirmesi (isteğe bağlı, ücretli)

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-010-istege-bagli-oda-denetimi-071` (0.70 / PR #28 üstü). Ana dal/kurulu cihaz değiştirilmedi.

**Sorun:** 0.69'da oda kaydı, gerçek ikinci uzman model yanıtı değil; yalnız otomatik kanıt/iz kontrolü.

**Kod:** `tablet/sunucu/task_coordination.py` her ajan yanıtı için kaynak SHA-256'ya bağlanan, ayrı model sonucu ve kökenini SQLite'da saklar. `atolye.py` iş şemasına `room_review_requested` ekler; **varsayılan kapalı**. Açık kullanıcı isteği + Gemini modu + gösterilmiş ek çağrı sayısı + HMAC imzalı görev önizlemesi zorunlu. Her ajan çıktısından sonra ilgili odanın bağımsız **ikinci Gemini metin** incelemesi yapılır; gerçek eser, ses, video veya orijinal dosya otomatik gönderilmez, doğrulanmış sayılmaz. Model bütçe/rezervasyon `ask_gemini` içinde işler. Yeni model kaydı varsa yeniden deneme onu ücretsiz devralır; olmayan inceleme yeniden çalıştırıldığında ayrıca kullanıcı onayı gerektirir. `web/atolye.js` kullanıcı seçimi, maliyet açıklaması, bağımsız ve otomatik rapor ayrımı. `tablet/test/test_gel010.py` HMAC, opt-in, gerçek ayrı çağrı, idempotency, retry, masraf ve UI testleri.

**Maliyet/sınır:** Ek model çağrısı açık onaylıdır. Bütçe sınırı aşılırsa mevcut model koruması görevi durdurur. Başarılı dış çağrı sonrasında cihazın kapanması gibi sonuç bilinmeyen durumlarda yeniden deneme ek ücret riski taşıyabilir; kullanıcıya hatayı göster ve ayrı onay olmadan yeniden deneme yapma. Araç kullanımı, otomatik yayın, gerçek medyayı analiz ve kurum dışına özel dosya gönderimi bu özellik değildir.

**Kabul ve kanıt:** CI, derleme, model gerçek yanıtı, Android ve kullanıcı kabulü ayrı delille doğrulanır. Bu kayıt bir kaynak adayıdır; **imzalı APK, MatePad, gerçek maliyet/yanıt testi ve Codex bağımsız denetimi henüz YOK**. PR zinciri #19 → #21 → #23 → #24 → #27 → #28 → GEL-010.

## Kod doğrulama kanıtı
Kaynak SHA `3077cb70c277aa59a3a0d9c65a61529f23524b80`: [210/210 Python, JS ve proje koruma testi](https://github.com/meczupsanat/meczup-atolye/actions/runs/44365469322) BAŞARILI; [imzasız 0.71 Android build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44365409984) BAŞARILI (artefakt `meczup-071-room-ai-review-candidate-unsigned`). Gerçek Gemini cevap kalitesi, ücret, MatePad ve yaratıcı eser kabulü **henüz doğrulanmadı**. Bağımsız Codex incelemesi bekliyor.
