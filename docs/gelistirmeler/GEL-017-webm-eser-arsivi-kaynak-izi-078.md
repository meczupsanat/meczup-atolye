# GEL-017 — KURGU-05 gerçek WebM'yi eserin taslağına ve doğrulanmış kaynak izine bağlama

**Tarih:** 19 Kasım 2026. **Üst dal:** GEL-016 / 0.77, PR #35. **Bu dal:** `feature/GEL-017-kurgu-webm-eser-arsivi-078`. Sadece kişisel, yerel Atölye. `main` ve kurulu imzalı 0.64 değişmedi. Kaynak adayı; gerçek cihaz/özgün eser/bağımsız Codex onayı açık.

## Neden ve gerçek mevcut durum
KURGU-03 üç onaylı gerçek WAV'dan ses kesitleri/HTML önizleme üretiyordu. GEL-016/KURGU-04 bu kesitlerden gerçek tarayıcı-tabanlı WebM video+ses üretip **yalnız geçici Blob ve manuel indirme** veriyordu. Dialog kapatılırsa yeni videonun Atölye'nin eser dosyaları, oda taslakları ve yedekleriyle otomatik ilişkisi kalmıyordu.

## Uygulama
- Önceden mevcut `POST /api/eser-dosya` idempotent, yerel octet-stream yükleme akışı kullanılarak tarayıcıda gerçekten kodlanan video **kullanıcının açık "esere kaydet" eyleminden sonra** ilgili esere yüklenir. Video adı `KURGU-04-<run_prefix>-konusmaci-kartlari.webm`. Kullanıcı vazgeçerse dosya yalnız normal eser dosyası olarak kalır ve hiçbir onay/teslim oluşmaz.
- Yeni `kurgu_webm_archive.py`: Şema `kurgu_webm_archive`; `GET /api/kurgu-webm-arsiv?work=...`, `POST /api/kurgu-webm-onizle` ve `POST /api/kurgu-webm-bagla`. Mevcut ana cihaz/token yetkisi ve `work` izolasyonu. KURGU-03 gerçek `agent_media_evidence` ve orijinal `agent_evaluation_cases.work` bağı kurulur. **Üç konuşmacının her birinin en son insan onaylı WAV sürümü, gerçek dosya SHA-256'sı, KURGU-03 kaba kurgu WAV baytları/özeti** kaynaklardan yeniden kontrol edilir.
- Yüklenen WebM yalnız aynı eserin yerel `assets` tablosundaki dosyadan okunur, 1KB–128MB; sunucu **tam akış SHA-256** ve temel EBML/`webm`/VP8-9/Opus *akış işaretlerini* kontrol eder. İşaret denetimi bir gerçek codec çözme/doğrulama **DEĞİLDİR**; üretilen içeriğin kökeni ve senkronu insan tarafından ayrıca değerlendirilir. `0.77` Chromium+FFmpeg gerçek görüntü/ses çözümlenmesi regresyonu, bu sürümde yeni **gerçek dosya arşivi** ile birleştirilerek çalıştırılır.
- Kaynağın ve dosyanın *o andaki özeti* ayrı HMAC onayına bağlanır; video kaydı veya kaynak sürümü değiştirilirse önceki onay geçersiz olur. `confirmed:true` ve ayrı onay kutusu zorunludur; aynı `request_id` ile onay sonrası tekrar yalnız mevcut kaydı döndürür. Farklı dosya/eser/run aynı kayıt kimliğini kullanamaz.
- Arşiv manifesti, kaydedilen sunucu doğrulama SHA-256/süre/kaynak WAV/üç konuşmacı eşlemesi, gerçek doğrulanan ile doğrulanmayanları ayırır. `room_files` içinde **Kurgu → Video Kurgucusu → Taslaklar** konumuna yazılır; `works/assets`, proje ZIP yedeği ve eserin dosya sayfasında görünür. Kayıtlı videolar aynı kurgunun tekrar açılan önizlemesinde listelenir, indirilebilir, manifest JSON alınabilir.

## Güvenlik ve yetki sınırı
Bu **onaylı teslim** veya **gerçek insan sanat denetimi** DEĞİLDİR. Yeni iş, görev, fatura, ücretli model, dış ağ, platform yayını oluşturulmaz. Video otomatik son çıktı olmaz, MP4'e dönüştürülmez. Dosyanın mime/codecleri tarayıcıda gerçek örnekte FFmpeg ile sınanır; Android WebView cihazı ve özel üç gerçek ses ayrıca denenmeden kabul yok. Yalnız kullanıcı ayrı işlemlerle eser/taslak dosyasını denetler, sonra ayrı görev/teslim/denetim/yayın onayı verir.

## Kayıt ve test
`test_gel017.py` gerçek HTTP/SQLite, idempotent çift POST, sahte işaretli dosya için **yalnız başlık politikası** (codec kabulü iddiası değil), yanlış eser/run/ses SHA, açılmamış onay, ZIP yedek/restore, 0 yayın ve 0 bağlı teslim sınırı. `kurgu_webm_browser.cjs` gerçek Chromium: kayıt, FFmpeg'le gerçek VP8/Opus çözümü, tam aynı dosyayı ana cihaza yükleme, bağı onaylama, kayıp ilk yanıtı aynı isteğe tekrar, aynı SHA ile geri indirme, sağlayıcıya sıfır ağ çağrısı.

**CI sonucu ve kod SHA:** gerçek başarılardan sonra kayda geçirilecek. Codex: PR #19→#21→#23→#24→#27→#28→#29→#30→#31→#32→#33→#34→#35→GEL-017. Üretim, gerçek MatePad, 0.64 verilerinin korunması, imzalı APK ve `main` birleştirme kullanıcı kararına kadar açık.
