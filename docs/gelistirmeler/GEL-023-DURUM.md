# GEL-023 · Güncel durum ve kaldığımız yer

23 Kasım 2026. Yalnız kişisel Meczup Atölye; Ticari Atölye kapsam dışı.
Bu dosya güncel devam özetidir; ayrıntılı GEL kaydındaki eski tarihlere ait “doğrulama bekler” notları aşağıdaki yeni kanıtla birlikte okunmalıdır.

## Sabit çalışma ve son kanıt

- Dal `feature/GEL-023-global-atolye-083`, [taslak PR #46](https://github.com/meczupsanat/meczup-atolye/pull/46); taban 0.82 dalı. `main` birleştirilmedi.
- Geliştirme sürümü `0.83-test.1`, kod 83, `sanat.meczup.atolye`. Yeni Android derlemesi, APK, imza veya fiziksel kabul yok.
- Önceki bütünlüklü yeşil kod kaynağı `eb85825db6c86885bd4c06de49f520820dca89e7`: [45056162586](https://github.com/meczupsanat/meczup-atolye/actions/runs/45056162586), 549 Python / 18 Chromium.
- Daha yeni `f06070546a9f034d099a5bbb60517ef26e9227f0`: [45080941409](https://github.com/meczupsanat/meczup-atolye/actions/runs/45080941409), **568 Python başarılı, 17/19 Chromium**. Çevirinin çağrı sayısı ve dar ekran yayın kartı doğrulaması başarısız; bütün testler yeşil denmez.
- `55cde3baf61eb8a500d31f58dc2c69a08fac88b8` / [45081644200](https://github.com/meczupsanat/meczup-atolye/actions/runs/45081644200): 568 Python geçti; dar ekran ve ölçüm geçti, çeviri beklemesi erken döndü. Kök neden doğrulandı: asenkron predicate Promise nesnesi doğru kabul edilmişti. Beş tarayıcı senaryosundaki aynı 11 bekleme, gerçek API değerini await eden süre sınırlı yardımcıya taşındı. Üç Node kontrolü geçti. Yeni kaynağın tam CI sonucu okunmalı.
- Canlı hesap, ücretli üretim, gerçek eser kalitesi veya fiziksel cihaz kabulü bu otomatik sonuçlardan çıkarılamaz.

## Kodlanan ve test edilen akış

| Parça | Asıl kaynak |
| --- | --- |
| Alt Meczup sohbeti, bağımsız çoklu sohbet, metin seçimi ve sade çalışma ekranı | `web/chat-workspace.js`, mevcut sohbet dosyaları |
| Yerel yetenek provası, tercih sürümü ve eser hafızası | `studio_preflight.py`, `project_center.py`, `work_context.py` |
| Çok dil, gerçek SRT/dublaj dosyası, terim sözlüğü, bağımlılık, insan incelemesi ve ZIP | `episode_package.py` |
| Gerçek JPEG/PCM örneklerinin maliyet sınırıyla modele verilmesi; zaman kodlu öneri ve telefon kanıtı | `media_review.py`, `phone_deliveries.py` |
| Tek hazırlık kapsamı, mevcut oda işleri/çalıştırıcı ve atomik toplu insan incelemesi | `episode_workflow.py`, `personal_runtime.py` |
| Tek dosya/hesap/metin/saat kararıyla mevcut platform takvimi | `episode_release.py` |
| YouTube dil başlıkları ve ayrı SRT izleri; belirsiz aktarımı kimlik üzerinden okuma | `youtube_languages.py`, `youtube_test.py` |
| Açıkça seçilen yetkiyle bütün dil izleri hazır olduktan sonra aynı YouTube videosunu kamuya açma; gelecekteki işlemleri durdurma | `youtube_visibility.py` |
| Instagram'a yerel MP4 aktarımı, aynı kapsayıcı üzerinden belirsiz sonucu takip ve yayın öncesi son kaynak/iptal kontrolü | `social_posts.py`, `episode_release.py` |
| İsteğe bağlı YouTube 1/3/7 gün ölçümü, tek analiz teslimi ve aynı eserde sonraki analiz önizlemesine SHA-doğrulanmış gözlem (549 Python/18 Chromium doğrulandı) | `episode_feedback.py`, `youtube_analytics.py` |
| Yeni sınırlı kararla aynı videodaki mevcut YouTube izlerini kontrol ve özgün açık kapsamda isteğe bağlı yeni kamuya açma kararı (549 Python/18 Chromium doğrulandı) | `youtube_recovery.py` |
| Uzun metin/SRT, aynı sözlük ve zaman/satır düzeni, seçili parçaya iki ek düzeltme, tek insan kabulü (yeni CI bekler) | `episode_translation.py`, mevcut `personal_runtime.py` |
| Kayıtlı durum/maliyet, ağır medya sırası, tanı/temizlik/yedek dönüşü | `episode_status.py`, `studio_diagnostics.py`, `backup_archive.py` |

Model görüşü insan kabulü değildir. YouTube gizli yükleme ve TikTok gelen kutusu kamuya yayın değildir. YouTube'daki seçilen saat mevcut aktarımın başlangıcıdır; dillerin işlenmesinden sonra kamuya açılır. Ön yüklemeli kesin `publishAt` zamanlaması tamamlandı sayılmaz. Instagram yolu canlı profesyonel hesapta henüz doğrulanmadı.

## Kodlama bekleyenler

1. YouTube dışındaki platformların gerçek ölçümleri, eserler arası seri bağlantısı ve gerçek izleyici dili ölçümü için desteklenen veri yolları. YouTube 1/3/7 gün, ülke, betimleyici karşılaştırma ve aynı eserin sonraki analizine gözlem aktarımı 549 Python/18 Chromium kaynağında doğrulandı. Hedef dil izleyici dili diye gösterilmez.
2. Bölüm olaylarından organik kampanya/takvim, sonuç takibi ve yorum/topluluk akışı; ayrıca açık yetki ve bütçe gerektiren ücretli reklam adaptörleri. Mevcut tanıtım metni/ölçüm planı taslağı bunların tamamı değildir.
3. Uzun çeviri ve seçili düzeltme kodlandı; yeni tam CI ve gerçek yaratıcı dil kabulü bekler. Kapsam sınırını aşan kaynak çağrı öncesi engellenir; sınırsız otomatik düzeltme yoktur.
4. YouTube ön yükleme/`publishAt`, küçük resim/seri/oynatma listesi bağlantısı ; bulunmayan/başarısız altyazı izinin yeni dosyayla platformda onarımı ve iptal/yedek sonrası ölçüm için yeni kapsamla sürdürme. Mevcut izleri yeni sınırlı kararla kontrol ve özgün açık kapsamda isteğe bağlı kamuya açma kurtarması 549 Python/18 Chromium kaynağında doğrulandı.
5. Suno'nun resmî MCP OAuth'u ve gerçek araç şeması/kredi kapsamıyla üretim-sonuç dosyası bağlantısı; Flow için güncel desteklenen üretici/API bağlantısı.
6. Özgün animasyon ve karakter sürekliliği için gerçek üretim bağlantısı; bağımsız Android medya/OCR araçları, yerel Whisper kurulum/çalıştırma; uzun işler ve kesinti sonrası toparlanmanın açık kalan kısımları.

Bunlar yalnız canlı test bekleyen tamamlanmış özellikler değildir; geliştirme de gerekir. Yeni bir kapsam eklenmedi; önceki GEL hedeflerinin açık kalanlarıdır.

## Dış erişim ve kabul bağımlılıkları

- TikTok doğrudan kamuya yayın: uygun denetlenmiş istemci/hesap erişimi doğrulanmadı. Kişisel/ekip içi araç için sağlayıcının istemci kabul kısıtı var; gelen kutusu teslimi kamuya yayın diye etiketlenmez. Bu engel ticari ürün açılarak kendiliğinden çözülmüş sayılmaz.
- Gerçek Suno/Flow hesap izinleri ve kredi koşulları; gerçek animasyon/karakter kalitesi.
- Gerçek Türkçe sesle Whisper doğruluğu; gerçek cihazda uyku/ağ/depolama ve uzun iş davranışı.
- MatePad/telefon, özel yedek, kitap/Eşik ve canlı kanal kabulü.

## Sıradaki somut iş ve devam kuralı

Önce gerçek API sonucunu await eden bekleme düzeltmesinin yeni tam koşusunu doğrula. Sonra organik tanıtım takvimini gerçek bölüm/yayın olaylarına bağla. Ayrı görev defteri veya yeni büyük yönetim ekranı oluşturma. Yeni dış okuma/işlem kapsamı önceden görünür olacak; eski karar yeni yetki sayılmayacak.

Tek kapsamlı aday ve en son toplu fiziksel/yaratıcı kabul kararı korunur. Kalan kod işleri kapanmadan ve gerçek bağımlılıklar açıkça kaydedilmeden “GEL-023 bütünü bitti” denmez. Kullanıcıya proje tarihini yeniden anlattırma.

Çalışma dizini `gel023-current`. Önceki `audit081/repo` içinde kesinti öncesi kaydedilmemiş değişiklikler var. Eski index'i uzak dalın üstüne yükleme veya force push yapma. Son kod kanıtını ve uzak PR başını doğrulamadan devam etme.

## Son hata incelemesi

Ölçüm kartının önceki aralıklı zaman aşımı `b00e6be` kaynağında yakalandı: sunucu delivered iken ekrandaki kayıt waiting_public kalıyordu. `f060705` kaynağında kayıtlar alan taslaklarına dokunmadan yenilenir; kontrollü waiting_public→delivered tarayıcı senaryosu geçti. Çeviri GET yolunun eksik eser kimliği düzeltildi ve 568 Python içinde gerçek HTTP ile doğrulandı. 390 px yayın kartı doğrulandı. Çeviri çağrı sayısı farkının nedeni asenkron test beklemesiydi; sunucu o anda hâlâ çalışıyordu. Yeni bekleme yardımcısıyla tam tarayıcı kanıtı alınmalı. Ayrıntılı başarısızlık geçmişi ana GEL kaydında korunur.
