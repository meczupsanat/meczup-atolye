# GEL-012 — Meczup'un isteğe bağlı Gemini plan önerisi

**18 Kasım 2026.** Dal: `feature/GEL-012-gemini-onerili-meczup-plan-073`, önceki 0.72 / PR #30 temelinde. **Ana dal ve kurulu 0.64 değişmez.** Durum: kaynaktaki teklif; CI ve gerçek Gemini/Android kabulü ayrı delildir.

## Sorun ve çözüm
0.72'de kullanıcı sıralı çok odalı işi Meczup üzerinden hazırlayıp onaylayabilir; ancak odaların nasıl sıralanacağını kullanıcı elle yazar. Meczup'un akıllı **öneri** sunması gerekir, fakat sohbet, öneri ve gerçek talimat birbirine karışmamalı.

`tablet/sunucu/meczup_plan_ai.py`: Kullanıcı eseri, hedefi ve ücretli Gemini modelini seçer. Önce Gemini'ye gidecek **tam metni**, yalnız kullanıcı hedefini ve o eser için izinli oda/ajan listesini, HMAC ile onaylanacak model ve maliyet açıklamasını görür. Dosya, eser içeriği, özel geçmiş, şifre, kişisel hafıza gönderilmez. Açık `consent:true` olmadan model çağrılmaz. Yanıt yalnızca JSON önerisidir; oda/ajan, görev başlığı/brief/kabul ölçütleri sunucuda gerçek eser izinlerine göre yeniden doğrulanır. Modelin hatalı, yetkisiz veya bozuk çıktısı hiçbir iş açmaz.

`paid_requests.run` ile aynı istek tekil ödenir; tekrar HTTP isteğinde önceki başarılı öneri döner. Sonucu bilinmeyen hata/kesinti **Belirsiz** kalır; yeni ücret otomatik denenmez. Model önerisinin ögeleri ancak kullanıcı ayrıca **Düzenlenebilir plan taslağına aktar** kararı verdikten sonra ekranı doldurur; gerçek işin başlaması için hâlâ 0.72'deki **ayrı imzalı Meczup plan onayı** gerekir.

`tablet/sunucu/web/meczup-plan.js`: Opsiyonel model bölümü; ilk önizleme kredi harcamaz, sonraki açık onay maliyet oluşturabilir. Yanıt otomatik yayın/araç/model çalışma başlatmaz.

## Test ve sınırlar
`tablet/test/test_gel012.py`: API preview/onay/red, özel bağlam sınırlaması, gerçek model çağrısı mock, idempotency, bozuk model JSON'u ve yanlış oda çıktısı, değişen oda yetkisi, ayrı insan onay kapısı. Canlı Gemini yanıt kalitesi, gerçek faturalanan ücret ve MatePad/WebView henüz test edilmeden doğrulanmış sayılamaz. Otomatik model önerisi **kaynak incelemesi veya eserin üretimi değildir**.

**Codex denetimi:** PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → GEL-012. Özellikle prompt injection, harici modele giden tam payload, izin güncellemesi, ücretli istek kurtarma, JSON schema, özel veri sızıntısı ve kullanıcı onayı. Main merge yalnız bağımsız inceleme/test ve kullanıcı kararı sonrası.

## Otomatik kabul kanıtı
`3ba4b7fa24eec95b9d4108118a7c44283d17edc6` kodu [223/223 Python ve proje kontrollerinden](https://github.com/meczupsanat/meczup-atolye/actions/runs/44384225558) ve [Android imzasız 0.73 build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44384148481) başarıyla geçti. Artefakt `meczup-073-meczup-plan-ai-candidate-unsigned`. Gerçek Gemini ya da fiziksel cihaz kabulü yapılmadı.
