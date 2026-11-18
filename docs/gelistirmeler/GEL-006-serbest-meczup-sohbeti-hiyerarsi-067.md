# GEL-006 — Serbest Meczup sohbeti, bilinçli talimat ve oda/ajan hiyerarşisi

**Tarih:** 18 Kasım 2026. **Kaynak:** Kullanıcının iki gerçek MatePad ekran görüntüsü ve açık mimari düzeltmesi. İki ekran görüntüsü GitHub'a kopyalanmadı.
**Dal:** feature/GEL-006-serbest-sohbet-gorev-hiyerarsi-067; temel: feature/GEL-005-rehber-esin-karar-066 (PR #21); issue #22.
**Statü:** Yalnız ayrı dalda 0.67-test.1 kaynak/derleme adayı; main ve kurulu 0.64 değiştirilmedi. İmzalı APK, gerçek cihaz kabulü ve merge YOK.

## Kullanıcı kararı — değişmez gereksinim

**Meczup'la selamlaşmak/konuşmak görev değildir.** Serbest konuşma sürer; kullanıcı seçtiği cümleyi, konuşmadan kararlaştırdığını veya yeni bir direkt mesajı bilinçli olarak görev formuna aktarabilir. Kullanıcı ayrı onay vermezse ajan görevi ve dış araç çalışmaz.
- Normal görev: **Ben → Meczup → Oda → Ajan**; geri bildirim **Ajan → Oda → Meczup → Ben**.
- Doğrudan oda: **Ben → Oda → Ajan → Oda → Ben**, Meczup ortak iz defterine sadece bilgi kopyası alır.
- Doğrudan ajan: **Ben → Ajan → Oda → Ben**, Meczup koordinatör olarak araya girmez.
- **Bilgi hiyerarşisi:** Meczup ortak/eserler arası karar ve görev bağlamı; her oda kendi eser-oda kayıtları; her ajan odadaki kendi uzmanlık, dosya ve sürüm kayıtları. Mevcut workspace_tools, room_files, company_ops, agent_specialization tekrar yazılmayacak.
- Ticari kullanıcı tanışması ve ihtiyaca göre oda oluşturma bu kişisel ürüne ait değildir (ADR-017).

## İncelemeyle saptanan gerçek hata

Önceki web/masa.js bottom-brief submit her mesajı title ve brief alanına kopyalayıp showComposer(true) açıyordu; merhaba bile zorunlu bir talimat önizlemesi oldu. Genel serbest Meczup sohbeti bulunmuyordu. Oda/ajan sohbeti mevcut /api/sohbet yolunda zaten bulunuyordu, ama görev olayı çoğu zaman Meczup → role → Meczup diye yazılıyor, oda ara aşaması görünmüyordu.

## Gerçek kod değişiklikleri

1. tablet/sunucu/meczup_dialogue.py: Yerel kalıcı serbest konuşma kayıtları ve idempotent istekler. Gemini gerçek doğal yanıt, ayrı tam içerik/HMAC önizlemesi ve açık onayla çağrılır; yerel kip AI yanıtı taklit etmez. Son 8 tur süreklilik içindir. Eser ve güncel karar/uzman işi/görev özetleri yalnız kullanıcıca seçildiyse modele katılır. Gizli dosyaların içeriği, özel anahtarlar ve ChatGPT sohbetleri otomatik okunmaz.
2. web/masa.js ve web/meczup-dialogue.js: Alt Meczup'la konuş alanı yeni serbest sohbeti açar; Yeni talimat ayrı kalır. Konuşmanın seçilmiş cümlesi veya son turları düzenlenebilir talimat taslağına alınır; kendiliğinden /api/gorev oluşturulmaz.
3. web/calisma.js: Mevcut oda/ajan sohbetinden seçilen metin, doğrudan oda/ajan hedefi kaybolmadan görev taslağına alınır. Önceden hazırlanmış oda/ajan klasörleri ve sohbetleri korunur.
4. atolye.py: Mevcut oda/ajan assignment ve task linkleri üzerinden Meczup/oda/ajan olaylarını görünür yazmaya yönelik düzeltme. Doğrudan görevler Meczup onay yazarı olmadan kullanıcıya döner; ortak Meczup'a bilgi kopyası kaydedilir.
5. test/test_gel006.py: merhaba→görev açmama, dış bağlam onayı, idempotency, eski doğrudan sohbet, üç görev yolu, gerçek HTTP arayüzü, ZIP geri yükleme ve ana cihaz yetkisi.

## Doğruluk ve açık kapılar

- Bu dalda henüz otomatik test veya Android derleme kesin başarı olarak yazılmaz: yalnız ilgili commit ve CI koşusuna bağlanan kanıt geçerlidir.
- Gerçek MatePad'de sohbet, seçili cümle, onaylı bağlam ve üç giriş yolu kullanıcı tarafından sınanmalı; cihaz kabulü yapılmış sayılmaz.
- Serbest Meczup konuşması mevcut Atölye veritabanından beslenir; daha önce ChatGPT'de konuşulan her şeyin otomatik içe aktarıldığı iddia edilemez.
- Meczup ortak veri, oda/ajan kapsamlı hafıza ayrımı yeni baştan kurulmadı; mevcut modüller ve kapsam kontrolleri korunur. Sürekli araştırma/araç kullanma ayrı iş ve izin sınırına tabidir.
- Codex sırasıyla PR #19 → PR #21 → bu PR'ı inceleyerek içerik sızıntısı, ücretli istek tekrarı, yanlış oda hedefi, Android WebView, yedek ve gerçek eser/cihaz kabulünü bağımsız sınamalıdır. Kullanıcının açık kararı olmadan main'e merge YOK.

## Son otomatik doğrulama (18 Kasım 2026)
**Python:** [186 test, JS syntax, proje hafızası ve gizli bilgi kontrolleri başarılı](https://github.com/meczupsanat/meczup-atolye/actions/runs/44309998581).
**Android:** [0.67-test.1 imzasız APK / zipalign / aapt paket-sürüm doğrulaması başarılı](https://github.com/meczupsanat/meczup-atolye/actions/runs/44309989218); artefakt `meczup-067-meczup-chat-candidate-unsigned`. Her iki başarı **aynı kod SHA** `4924dd681c271b954cb0e6e4ed667f99a593a42a` için geçerlidir. Bu belgeyi güncelleyen sonraki dokümantasyon commit'i ayrı SHA'dır; APK/cihaz kabulü karıştırılamaz. **İMZALANMADI, fiziksel MatePad gerçek UI kabulü yapılmadı.**

## Son kaynak kodu ve regresyon kanıtı (18 Kasım 2026)
**Güncel uygulama commit'i:** `215d434d23d7b8602dd8ad9b1c65486f9dc43c4e`. [187 Python testi, JS sözdizimi ve güvenlik/devir kontrolleri](https://github.com/meczupsanat/meczup-atolye/actions/runs/44311549076) **başarılı**. [Aynı kaynak commit'inden 0.67 unsigned Android APK derlemesi](https://github.com/meczupsanat/meczup-atolye/actions/runs/44311535726) **başarılı**. Doğrudan görevlerde ayrı Meczup modelinin **planlanmadığı** test eklendi; Meczup merkezi görevde model planı korunur.

**Henüz kanıtlanmayan:** gerçek MatePad WebView serbest sohbet deneyimi, canlı Gemini'de gerçek doğal yanıt kalitesi, kullanıcı tarafından talimatlaştırma ve gerçek eser/oda/ajan teslim kabulü. APK **imzalanmadı/kurulmadı**. Bu adayın Codex denetimi ve `main` birleşmesi yalnız kullanıcı kararından sonra yapılır.
