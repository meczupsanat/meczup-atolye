# GEL-001 — 0.64 gerçek eser ve MatePad/telefon toplu kabulü

**Tarih:** 17 Kasım 2026  
**Durum:** **Planlandı — cihaz/gerçek içerik kabulü bekleniyor**  
**Öncelik:** P0 (0.64'ü tamamlanmış saymadan önce)  
**Kaynak:** `main` 0.64-test.1; uygulama kodu `0ceb0d018fae18cf555b9bcf6f79beab583ce8c6`  
**Referanslar:** `docs/arsiv/GUNCEL_DURUM_064.md`, `docs/arsiv/CODEX_DEVIR.md`, `tablet/MATEPAD_TOPLU_KABUL.md`

## Amaç
MatePad'de kullanıcı tarafından açılışı ve eski verileri doğrulanan 0.64'ün ilk gerçek eserlerle güvenli üretim zincirini test etmek. Yanlış sürümden onay, kopya dosya, hatalı metin biçimi, kaybolan kullanıcı verisi ve istemsiz dış eylem risklerini tespit etmek. **0.64'ü yeniden yazmak bu görevin kapsamı değildir.**

## Şu an kanıtlı olanlar
- Android `0.64-test.1` imzalı APK, önceki kurulumla aynı kimlik ve sertifikayı taşıyor.
- Kullanıcı MatePad'de açılışın sorunsuz ve önceki eser/görev/dosyaların eksiksiz olduğunu bildirdi.
- PR #9 açıklamasında geçmiş 152 Python testi ve uzun gerçek PCM WAV aralığıyla teknik prova kayıtlı.
- Cihazda yeni 0.64 için gerçek Eşik, telefon v1/v2, gerçek DOCX şiir ve şifreli geri yükleme **henüz ayrı ayrı kabul edilmedi**.

## Sırayla test edilecek işler

### A. Ön koşullar ve güvenli yedek
- 0.64 içindeki kayıtları kullanıcı gözle açar.
- Kullanıcı **güncel parola korumalı bir yedek** oluşturur; dosya kaydedildiği ve okunabildiği kontrol edilir.
- Boş deneme hedefi olmadan geri yükleme yapma; asıl veritabanını değiştirme.
- Kullanıcı özel eserleri GitHub veya harici servisle paylaşmak zorunda bırakılmaz.

**Geçme koşulu:** Mevcut kayıtlar korunmuş, yedek gerçekten kaydedilmiş ve geri yükleme denemesi için ayrı hedef planlanmış.

### B. Eşik: gerçek ses, sahne planı, altyazı
- Kaynak: kullanıcının onayladığı `Eşikte Kalıyorum (Remastered)` gerçek master.
- Gerekiyorsa aslı değiştirmeden, kaynak özetini saklayan 16-bit PCM WAV çalışma kopyası hazırla.
- Kısa kesiti kullanıcı seçsin. **03–15 saniye önceki test aralığıdır, estetik karar değildir.**
- KURGU-01 sahne planının giriş/çıkışı, KURGU-02 altyazı SRT/VTT çıktısının 0'dan başlayan zamanları, kaynak görev ve dosya sürümüne bağlılığı karşılaştır.
- İki ayrı sürümün eklerini yanlışlıkla birleştirmemeli; gerçek güfte senkronunu kullanıcı dinleyip değerlendirmeli.

**Geçme koşulu:** Gerçek seçili sesin özet/sürümü, kesit süresi, sahne planı ve SRT/VTT aynı göreve bağlı; teknik zamanlar doğru; kalite kararı ayrıca notlu.

### C. Telefon onayı
- Aynı eser/görev için önce v1 dosya sürümünü telefon panelinde aç.
- Tablet üzerinde içerik/denetim değişikliğine bağlı v2 oluştur.
- Telefon v1 ekranı geçersizliğini göstermeli; eski karar düğmeleri kapanmalı.
- Güncel v2 yeniden incelenip onaylanınca tek geçerli karar ve doğru sürüm devri kontrol edilmeli.

**Geçme koşulu:** Eski karar kullanılamıyor; yeni onay v2 kimliğine bağlı; tekrar gönderim ikinci devir veya yayın üretmiyor.

### D. Meczup kitabı: DOCX şiir biçimi
- Mühürlü asıl dosyayı değiştirme; tek gerçek şiir veya kısa bölümün **çalışma kopyasını** kullan.
- Paragraf/boş satır, kıta/dize sonu, sekme, italik ve Türkçe harfleri karşılaştır.
- İki metin sürümü, fark ve redaksiyonun yazar onayından bağımsız kaldığını doğrula.
- Çıktı DOCX ve HTML'yi açıp görsel/metinsel korumayı kontrol et.

**Geçme koşulu:** Biçim ve içerik kaybı yok; önceki metin sürümü açılıyor; asıl korunmuş.

### E. İz ve Gölge: ekip paketi
- Önce gizlilik ve ses kullanım izni uygun olan örnekleri, sonra müsaitse gerçek A/B/C kayıtlarını seç.
- JSON eşlemede A/C ters ve aynı dosyanın çift seçimini test et; önce engellenmesi beklenir.
- Doğru dosyalarla önizleme oluştur.
- ZIP içeriğinde rol, kaynak, hak ve notun dosya kartına bağlandığını ve tekrar içe almanın kaydı çoğaltmadığını kontrol et.

**Geçme koşulu:** Kaynak ve rol doğru; yanlış eşlemenin uyarısı anlaşılır; paket kökeni korunur.

### F. Güvenli geri dönüş
- Yedek sağlamlığı ve yanlış parola davranışı test edilir.
- Uygun **boş test hedefinde** geri yükleme deneyerek eser/görev/dosya ilişkisinin açıldığını doğrula.
- Ana cihazın canlı verileri üzerine geri yükleme denemesi yapılmaz.

**Geçme koşulu:** Doğru yedek yeni test hedefinde açılıyor; yanlış/bozuk yedek reddediliyor; asıl uygulama verisi korunuyor.

## Sınırlar
- Canlı harici model/Flow/Suno/YouTube üretimi, sosyal medya yayını, otomatik mesaj, yeni maliyet veya gerçek finans emri çalıştırma.
- Çıkış olarak taslak/manifest/paket hazırlanması **gerçek yayın yapıldığı** anlamına gelmez.
- Android gerçek cihazı olmadan simüle edilen bir test **fiziksel cihaz kabulü** olarak kaydedilmez.

## Hata çıktığında
1. Cihaz, ekran, kaynak sürümü, görev/işlem kimliği ve sorunu tekrar üretme adımları kaydet; sır/özel eser paylaşma.
2. İlgili Python veya web modülünü bul, mümkünse önce regresyon testi yaz.
3. Ayrı `fix/` veya `gelistirme/` dalında minimal düzeltme yap; testleri çalıştır.
4. Yeniden dağıtım gerekiyorsa **0.64 kurulu uygulamayı kaldırmadan** imzalı yeni sürüm adayı hazırla.
5. Tamamlama ve fiziksel kabul kanıtını bu dosyaya işleyip `docs/arsiv/GUNCEL_DURUM_064.md` bağlantısını güncelle.

## Bu oturumdaki son durum
- A–F tek oturumluk tam kabul henüz yapılmadı.
- Kullanıcının **açılış ve önceki kayıtların korunması** bildirimi geçerli.
- **Sıradaki tek eylem:** Kullanıcının 0.64'ten güncel yedek alması ve Eşik üzerinden gerçek kabul oturumuna başlanması.
