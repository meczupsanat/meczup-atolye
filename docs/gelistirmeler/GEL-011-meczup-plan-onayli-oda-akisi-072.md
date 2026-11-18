# GEL-011 — Meczup çok odalı planı, açık onay ve teslim zinciri

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-011-meczup-plan-onay-ve-oda-akisi-072`, önceki 0.71 / PR #29 üstünde. **Durum:** kaynak adayı; cihaz/Codex kabulü YOK.

## Önceki gerçek durum
Meczup serbest sohbet ediyor ve görev yönlendirebiliyor; Atölye'de `/api/ekip-akisi` ile 2–8 odalı, teslim ve onay gerektiren gerçek sıralı iş akışı zaten var. Ancak sohbetten bir fikri **Meczup üzerinden onaylı bir oda planına dönüştüren** bağlantı eksikti. Her konuşma görev sayılamaz.

## Uygulama
- `tablet/sunucu/meczup_plans.py`: Kullanıcı 2–8 adımı ve en az 2 farklı yetkili odayı, gerçek ajanları, talimatları ve kabul ölçütlerini seçer. Sunucuda eser/oda/ajan yetkisi denetlenir. HMAC onaylı **önizleme** görev açmaz. İmza, tam plan ve oda erişimlerini bağlar.
- `/api/meczup-plan-onizle` ve `/api/meczup-plan-onay`: Onay ancak `confirmed:true`, eşleşen imza ve ana cihazdan kabul edilir. `request_id` idempotent; aynı istek farklı planı başlatmaz. `/api/meczup-planlar` plan geçmişini ve gerçek oda durumlarını gösterir.
- Var olan `company_ops.create_workflow` ve teslim/bağımsız inceleme/onay/devretme mantığı **yeniden kullanılır**; ikinci odaya ancak birinci teslim onaylanınca geçilir. Sonraki oda seçimi yanlış anahtar kelime tahminiyle bozulmaz ve eser yetkisi korunur.
- `tablet/sunucu/web/meczup-plan.js` düzenlenebilir adım planı, açık önizleme ve geçmiş; `meczup-dialogue.js` sohbetten plan **taslağı** açar, kendiliğinden görev başlatmaz.
- `tablet/test/test_gel011.py`: Gerçek HTTP+SQLite; yanlış imza, erişim, idempotency, önceki teslim denetim koşulu, sonraki oda ve Meczup yolunun korunması; dış sağlayıcı çağrısı kapalı.

## Sınır
Bu, kullanıcının düzenlediği **deterministik planlayıcıdır**; otonom yapay zekâ görev planlaması, model çağrısı, gerçek medya üretimi, yayın veya harcama değildir. Ajan çalıştırma ve gerçek dosya teslimleri kendi izinlerini gerektirir. Ticari onboarding değildir (ADR-017). Main ve kurulu imzalı 0.64 korunur.

## Kanıt ve teslim
Kaynak SHA ve CI/Android kanıtı başarılı koşudan sonra eklenecek. Gerçek MatePad, Eşik ve yedek geri yükleme kabulü, canlı sağlayıcı ve Codex incelemesi henüz YOK. İnceleme sırası PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → GEL-011; kullanıcı onayı olmadan main merge yok.

## Kaynağa bağlı CI kanıtı
`3b38acbcb1e486d60a0997c2bb0f8441df414ce9` kod sürümünde [217 Python testi, JS syntax ve proje güvenliği](https://github.com/meczupsanat/meczup-atolye/actions/runs/44382276400) başarılı; [Android imzasız 0.72 APK](https://github.com/meczupsanat/meczup-atolye/actions/runs/44382276490) başarılı. Artefakt `meczup-072-meczup-plan-candidate-unsigned`. **Bu gerçek cihaz/gerçek eser, Codex veya yapay zekâ planlama kabulü değildir.**
