# GEL-009 — Meczup sohbetinden açık sözlü komutla görev taslağı

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-009-sohbetten-sozlu-talimata-070`; öncül GEL-008, PR #25. **Aday 0.70-test.1, main değil**.

## Kullanıcının gerçek ihtiyacı
Meczup'la doğal biçimde konuşmak mümkündür. Kullanıcı, konuşup üzerinde anlaştığı konuyu **“Bunu talimat olarak al”** yazarak ayrı göreve dönüştürmek ister. Her sohbette otomatik görev başlatılmamalı; bunu söylemek de maliyetli modele gerek olmadan taslak açabilmeli.

## Kodlanan
- `tablet/sunucu/web/meczup-dialogue.js`: yalnız tek başına açık ve olumlu komutlarda (bunu talimat/görev olarak al, konuştuklarımızı göreve dönüştür, bu konuşmadan görev çıkar vb.) son altı turdan **düzenlenebilir taslak** üretir. Olumsuz, geleceğe dönük, alıntı ve sıradan sohbet metni otomatik komut olmaz.
- Bu komut mevcut sohbeti yeni bir Gemini çağrısına **göndermez**. Talimat taslağı açılır, kullanıcı başlığı, metni, eseri, seçilen odayı/ajanı ve gerekirse ücretli bağlamı kontrol edip normal `/api/gorev` formuyla ayrıca gönderir. Sohbet düğmesi hiçbir zaman doğrudan `/api/gorev` POST yapmaz.
- `tablet/test/test_meczup_commands.js` gerçek Node regresyonları: olumlu komutlar, olumsuzlar, alıntılar, boş geçmiş, 4000 karakter sınırı. `project-memory-check.yml` ve izole Android CI'da çalıştırılır.
- Eski ChatGPT konuşmaları otomatik taşınmaz; yalnız yerel Meczup sohbet geçmişinin güncel son altı turu esas alınır.

## Kabul ve sınırlamalar
- Bu kayıt yazıldığında yeni 0.70 CI ve Android testleri **henüz doğrulanmadı**.
- **Not signed / imzalanmadı.** Gerçek MatePad, canlı Gemini sohbeti ve kullanıcı kabulü yok; `main`/kurulu imzalı 0.64 değişmedi.
- Cihazda açık komut → taslak → düzenle/iptal → ayrıca onayla → doğru Meczup→oda→ajan rotası sınanmalı.
- Bu adım, serbest konuşmaya anlam çıkaran otonom niyet motoru getirmez; **açık komut** üzerinde güvenli taslak gezinmesidir.
- Codex incelemesi: önce PR #19→#21→#23→#24→#25→bu PR; JS/UI komut sınırları, ChatGPT içerik aktarımı ve güvenlik, veri kaybı, izin/maliyet, Android WebView, tüm geçmiş sürüm kaynakları ayrı.

## CI sonucu / kaynak SHA — 18 Kasım 2026
- Uygulama kaynak SHA: `e851a74b5fbbaaf44c376791ffa48dd4d394b28b`.
- [203/203 Python testi, özel JavaScript komut regresyonu ve JS syntax/proje güvenlik kontrolleri BAŞARILI](https://github.com/meczupsanat/meczup-atolye/actions/runs/44359699764).
- [Aynı SHA ile Android 0.70-test.1 imzasız APK build/zipalign/aapt/artefakt yükleme BAŞARILI](https://github.com/meczupsanat/meczup-atolye/actions/runs/44359684447). Artefakt: `meczup-070-task-routing-candidate-unsigned`.
- **Düzeltilen hata:** İlk CI koşusunda sohbet JS sözdizimi başarısız olmuştu; `e851a74b5fbbaaf44c376791ffa48dd4d394b28b` sürümünde kaynak temiz tabandan onarıldı ve iki ayrı CI başarıyla geçti. Başarısız ara koşu eski kaynak SHA'sına aittir.
- **YAPILMADI:** imzalı APK, fiziksel MatePad, canlı Gemini, gerçek eser yayın paketi, Codex bağımsız inceleme ve main merge.
