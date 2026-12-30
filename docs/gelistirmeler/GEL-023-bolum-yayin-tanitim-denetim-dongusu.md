# GEL-023 · Eşik bölümünün üretim, yayın ve öğrenme döngüsü

22 Kasım 2026. Kullanıcı örneği Eşik 1. bölümün hazır olduğunda sosyal medya, reklam/pazarlama, analiz ve görsel denetim dahil ilgili odaların kendiliğinden birlikte çalışmasıdır.

**Güncel durum · 22 Kasım** Sohbet/arayüz, yerel prova, yaratıcı tercih bağı, dosyalı çok dilli paket/sözlük/bağımlılık, birleşik maliyet/durum/tanı, gerçek JPEG/PCM örnekli model görüşü, tek kapsamla çok odalı hazırlık ve toplu insan incelemesi, mevcut yürütücülerle tek bölüm yayın kararı, YouTube gizli yüklemesinde dil metadata ve ayrı SRT izleri kodlandı. **GEL-023 bütünü kapanmadı.** Kamuya açma, sonuç/öğrenme, diğer platform/sağlayıcı ve cihaz/yaratıcı kabul açık. En yeni kısa devam kaydı [GEL-023-DURUM.md](GEL-023-DURUM.md); aşağıdaki tarihsel kanıtları yeni kaynağın yerine geçirme. İlk incelemenin uygulama kaynağı `354c2e9b919c77a9e056de83013d488fb00f97b7`.

## 22 Kasım · Kodlama başladı

Çalışma dalı `feature/GEL-023-global-atolye-083`, geliştirme sürümü `0.83-test.1` / 83. [Sürüm kaydı](../surumler/0.83-test.1.md).

İlk kaynak paketi GEL-023-08 ve 10A üzerinde çalışır. `showConversation` içindeki hedef ilerleme formu yanlışlıkla sohbet turunda `item.state` okuduğu için geçmiş mesajlı ajan sohbeti hata veriyordu. Bu hedef formu sohbet çiziminden çıkarıldı. Hedef yönetiminin kendi ekranı korunur.

Meczup için alt alanda tek sohbet, oda/ajan/eser/iş kimliğine bağlı ayrı modeless pencereler, açık sohbet şeridi, taşıma/boyutlandırma, yalnız kapatma denetimiyle kapanma ve taslakların korunması eklendi. Talimat seçimi mesaj menüsü ve seçili metin araç çubuğuna bağlandı. Sol iş listesi katlanabilir gruplar ve daha sade satırlarla düzenlendi. Üstteki yinelenen Meczup girişi kaldırıldı. İş/teslim verisi ve model onayı mevcut yolları kullanır.

Yeni `chat_workspace_browser.cjs` geçmişi olan ajanı kullanıcının normal graph girişiyle açar; çoklu sohbet, bağımsız taslak, farklı araca geçiş, kısmi metnin sunucuda saklanması, taşıma/boyutlandırma, kapatma/yeniden açma ve dar ekran davranışını sınar. Mevcut iki Meczup tarayıcı senaryosu yeni alt alan ve mesaj menüsü üzerinden aynı işlevi sınayacak şekilde güncellendi.

Yerel tarayıcı, Chromium başlangıcında `socket() failed: Operation not permitted` nedeniyle açılamadı. Gerçek tarayıcı testi GitHub Actions üzerinde çalıştırılacak. Bu paragraf yazılırken yeni tarayıcı sonucu henüz yok. Kodlama ve doğrulama sürüyor. GEL-023'ün diğer üretim/yayın/çok dil maddeleri açık.

### İlk kaynak doğrulaması

`bc628ca` / [44968089838](https://github.com/meczupsanat/meczup-atolye/actions/runs/44968089838) üzerinde **435 Python**, kaynak kontrolleri, gerçek eski 0.64 örnek geçişi ve önceki **11 tarayıcı senaryosu geçti**. Yeni çoklu sohbet senaryosu kısmi seçimden sonra arka plandaki pencereyle etkileşim kurmaya çalışırken durdu. Normal kullanıcı adımına uygun olarak önce açık sohbet sekmesiyle ilgili pencere öne getiriliyor. Kontrol atlanmadı.

Aynı kaynak incelemesinde ilk pencere konumu üst gezinmeyi açık bırakacak şekilde ayarlandı. Sohbet yüklemesi hata verirse pencere içinde hata ve yeniden yükleme yolu gösterilir. Taslağa metin aktarma yalnız gerçek mesaj alanını hedefler. Bu ek değişikliklerin tarayıcı doğrulaması sonraki kaynak koşusundadır.

### İkinci kaynak doğrulaması ve devam kaydı

`62c7fef5dcbd214568ed25b6c71d01ce237550e4` / [44968580276](https://github.com/meczupsanat/meczup-atolye/actions/runs/44968580276) üzerinde **435 Python, 12 gerçek Chromium senaryosu, JavaScript kontrolleri ve gerçek 0.64 kaynaklı örnek geçişi geçti**. Çoklu sohbet ekran görüntüleri sentetik örnekle incelendi. Bu kanıt, daha sonra eklenen aşağıdaki kaynak değişikliklerini kapsamaz.

`376b6ad18f0ebca72f86922f49e49df1616644c5` aşağıdaki değişiklikleri içerir. **442 Python ve 12 gerçek Chromium senaryosu geçti**. [44993314228](https://github.com/meczupsanat/meczup-atolye/actions/runs/44993314228) bu kaynağın başarılı CI koşusudur. Eski 0.64 kaynaklı sentetik geçiş ve JavaScript kontrolleri de geçti. Gecikmiş yanıt testi ve mevcut önizlemede iş öncesi kontrol görünümü bu koşuda doğrulandı.

- Yanıt beklerken oda/ajan penceresini kapatıp yeniden açınca yanıt güncel pencereye döner. Bu sırada yazılmış yeni taslak korunur. Tarayıcı senaryosuna geciktirilmiş HTTP yanıtı eklendi.
- `studio_preflight.py` ilk ve düzeltme önizlemesine bağlandı. Eksik araç/model, OCR dili ve PDF dönüştürücüsü; kısa gerçek PCM ve H.264/AAC+SRT üretimi; ffprobe akış doğrulaması ve disk alanı raporlanır. Prova dosyaları temizlenir. Özgün eser ve canlı sağlayıcı kullanılmaz. Kontrol mevcut onayın içinde gösterilir, yeni onay basamağı oluşturmaz.
- Yerel FFmpeg çağrısında çalışma dizini kullanıldı. Altyazı filtresi geçici klasörün boşluk veya kesme işaretinden etkilenmez. Gerçek codec provası bu klasör adlarıyla sınandı.
- `work_context` küçük, açık bir Türkçe–İngilizce üretim sözlüğüyle vokal/fısıltı, altyazı/dublaj, karakter/süreklilik, yayın/bütçe kavramlarını eşler. Sorguda hiç eşleşmeyen kayıtlar elenir. Mevcut eser/oda/ajan görünürlüğü ve eski kararın yerine geçen kayıt kuralları korunur. Bu, genel çok dilli anlamsal arama veya eser adı çevirisi değildir.

`d6b7f02aa88adb559a80188331234831c5b5830e` ayrı eser/geçici disk alanını da denetler. [44993733649](https://github.com/meczupsanat/meczup-atolye/actions/runs/44993733649) başarılıdır. 443 Python, 12 Chromium senaryosu, 0.64 örnek geçişi ve kaynak kontrolleri geçti.

### Eser tercihlerinin mevcut üretime bağlanması

`8755f2ebaeb9b1a116de92fe8c1496606194d864` 10C'nin sürüm/bağlam bağlantısını ekler. Yerelde **451 Python testi geçti**. [44994337913](https://github.com/meczupsanat/meczup-atolye/actions/runs/44994337913) başarılıdır. Aynı kaynakta **451 Python, 12 gerçek Chromium senaryosu, gerçek 0.64 kaynaklı sentetik geçiş ve JavaScript/kaynak kontrolleri geçti**. Tercihin mevcut önizlemede görünmesi ve değişince çalışma durumunda uyarılması tarayıcıda doğrulandı.

- Yeni profil ekranı veya karar tablosu yok. `project_profiles.preferences` ve `project_profile_versions` kullanılır. Mevcut eser tercihleri alanında master, vokal, görsel kimlik, değişebilir alan ve altyazı/dublaj tercihleri yazılabilir. Tercih kendiliğinden yetki vermez.
- Tercih metni, eser kimliği, profil sürümü ve SHA-256; kapsamlı oda/ajan bağlamına, çalışma önizlemesine, donmuş araç adımlarına, model planının alt araçlarına, yerel devir/yayın hazırlık manifestine ve teslim kanıtına bağlanır.
- Profil değişikliği ilgili aşamanın eski işle yürütülmesini, bağlı teslimin onay/devrini ve bağlı teslimden yayın hazırlanmasını engeller. Gerçek gönderim yolunun mevcut kaynak doğrulaması da aynı paket denetimini kullanır. Çalışma durumunda değişiklik uyarısı görünür. İşlem devam ederken kontrol ve uzak yürütücü istekleri güncel tercihi yeniden doğrular.
- Model, alt araçta tercih kaydını değiştiremez. Düzeltme önizlemesi güncel tercihi alır; önceki teslim korunur ve yeni teslim sürümü üretilir. İlgili onay yeni teslimde yapılır. Diğer aşamaların eski sürüm bağları korunur; değişen profil bütün bağlı aşamalarda yeniden değerlendirilir.
- Bilgisayar yürütücüsünün geçici veritabanına yalnız donmuş tercih aktarılır. Eser/sürüm/özet doğrulanır. Sürüm 2 tercihli gerçek yerel PC aktarım provası, sonradan değişen tercihle devir öncesi durma, modelin tercih silme girişimi, eski teslimin onay/yayın reddi, düzeltmeyle v2 ve master'ın korunması sentetik örneklerle sınandı.

**Sınır** Bu bağlantı, modelin sanatsal karara gerçekten uyduğunun görsel/işitsel ölçümü değildir. Doğrudan açılmış eski işlemlere sonradan tercih kanıtı uydurulmaz; eski kayıtlar `legacy_unpinned` olarak ayırt edilir. Geçmişte bağlı teslim olmadan elle seçilmiş dosyanın bütün yayın/türev yollarına yaratıcı bağımlılık eklemek ve yalnız etkilenen kısmı yenilemek 10E/bölüm paketi kapsamında açık kalır. Profilin seri/tür gibi alanları da profil sürümünü artırdığı için bu ilk bağlantıda yeniden değerlendirme kapsamı temkinli olarak geniştir. Tercih metninde bir master adının yazması dosyaya kendiliğinden kimlik/sürüm bağı vermez; gerçek master/çeviri/ses/görsel bağımlılığı çok dilli pakette somut dosyalarla kurulmalıdır.

### Kapanmayan kapsam ve sonraki kod noktası

| Madde | Kodlanan bölüm | Açık kalan kabul/geliştirme |
| --- | --- | --- |
| 08 / 10A | Hatalı ajan girişi, çoklu kalıcı sohbet, seçim ve taslak, sade günlük masa | MatePad dokunmatik/klavye ve çoklu pencere kullanımı; iş–teslim–telefon bütün kabulü |
| 10B | Yerel araç provası ve mevcut önizlemede eksiklerin görünmesi | Gerçek Türkçe glif görünümü, modelin gerçekten yüklenmesi/ASR kalitesi, PC ve canlı hesap kapsamı, uzun iş disk tahmini |
| 10D | Türkçe–İngilizce kavram eşlemesi, ilgisiz sonuç elemesi ve eser bazlı kullanıcı terim/ad sözlüğü | Diğer diller, daha geniş geri getirme ve gerçek yaratıcı kabul |
| 10C | Mevcut tercih sürümü, çalışma/alt araç/PC/devir manifesti/teslim bağları; bağlı eski teslimin reddi; v2 düzeltme | Gerçek yaratıcı sapma analizi, eski bağımsız dosyaların bütün türev/yayın yollarına bağı ve somut master kimliği |
| Bölüm döngüsü / 07 / 10E–H | Dosyalı çok dilli paket/bağımlılık, örneklenmiş gerçek medya görüşü, çok odalı taslak hazırlığı/insan kabulü, tam paketli yayın kararı, maliyet/sıra/tanı ve yedek provası | Kamuya açma, kalan platform aktarımı, gerçek yayın ölçümü/öğrenme, uzun metin bölümlendirme ve canlı/yaratıcı kabul |
| 01–06 | 0.82 kaynak yolları korunur | Suno/Flow resmi erişimi, tutarlı üretim, Türkçe ASR/kurulum, tablet bağımsız medya araçları, kesintisiz canlı bağlantı ve gerçek eser kabulü |

Güncel devam noktası çok odalı olay/iş bağlantısı ve bölümün toplu hazırlık-yayın/tanıtım/analiz döngüsüdür. Çok dilli yerel paket, somut kaynak/türev bağı, yerel maliyet/sıra/tanı ve örneklenmiş medya model görüşü kodlandı; son kaynak kanıtları aşağıda tutulur. Suno'nun yeni resmî MCP erişimi için OAuth/gerçek araç şeması ve ücretli işlem kapsamı, Flow/API hesabının gerçek yetenekleri, platform dil/altyazı/görünürlük adaptörleri ve tabletin bağımsız medya araçları açık izlenir. Canlı hesap ve fiziksel/yaratıcı kabulün yerine taklit test geçirilmez. **Bütün GEL-023 kapanmış değildir; kodlama devam eder.**

Çalışma [taslak PR #46](https://github.com/meczupsanat/meczup-atolye/pull/46) üzerindedir. Yeni APK derlenmedi/imzalanmadı; main birleştirmesi ve fiziksel/yaratıcı kabul yapılmadı.

## Çok dilli bölüm paketi ve somut bağımlılıklar · kodlama devamı

`episode_package.py`, `/api/bolum-paketi` ve `/api/bolum-islem`; aynı eserin gerçek master/metin/zamanlama/kapak dosyalarını SHA-256 ile sabitler. 2–12 dil, açık dublaj seçimi, hedef platformlar, seri/hedef kitle/üslup/saat dilimi ve kullanıcı terim sözlüğü sürümlenir. Başlık/açıklama, ayrı SRT, sosyal/çeviri/tanıtım metni, dublaj dosyası ve kesit/kapak kaydı aynı bölüme bağlanır. Konuşma dublajı ile çevrilmiş şarkı icrası ayrı seçilir. Ses kullanım kaynağı/izni kayıt altına alınır; izin doğruluğu kullanıcı incelemesi gerektirir.

Bağımlılıklar kaynak rolü, yaratıcı tercih, hedef dilin sözlüğü ve incelenmiş önceki çıktı/inceleme sürümüdür. Değişen güfte, bağlı metin/altyazıyı güncel olmaktan çıkarır; bağımsız kapak etkilenmez. İngilizce terim değişikliği Türkçe çıktıyı etkilemez. Aynı dosyanın yerinde değiştirilmesi de gerçek dosya özetiyle yakalanır. Önceki çıktı sürümleri korunur. İlgili son sürüm ve insan incelemesi olmadan paket hazır sayılmaz.

Mevcut eser ekranında tek katlanabilir bölüm ve işlem seçimi kullanılır. Yeni ana ekran düğmesi veya ikinci bir iş defteri yoktur. Dil paketi tek yerel önizleme/kararıyla sabitlenir ve gerçek ZIP manifesti/dil metadata/dosyaları dışa aktarılır. Bu yerel karar platformda yayın yetkisi değildir. Dosya/inceleme/plan değişirse eski paket yeniden kullanılamaz.

`episode_draft` mevcut sınırlı model planından gerçek metin/SRT taslağı üretir; kendisini denetçi veya yayıncı sayamaz. Kaynak metin ve SRT modele ancak mevcut önizlemedeki açık paylaşım seçimiyle dahil olur. Plan sürümü model çağrısı ve alt araçlarına sabitlenir. Ücretli çağrı/tekrar/bütçe mevcut defteri kullanır. Kullanıcı sözlüğü, mevcut eser/oda/ajan hafıza sınırlarını genişletmeden yabancı eser adıyla Türkçe kararı bulmaya bağlandı.

Yayın taslakları **tam onaylanmış paket kimliğine** bağlanır. Yeni paket eski taslağın gövdesini sessizce değiştirmez. Yönetilen bölüm dosyasının eski bağımsız yayın yolundan gönderilmesi de denetlenir. Platform işlemi sürerken paket değişirse dış çağrı yapılmaz; olası uzak işlem sonucu belirsiz kaydedilir ve kontrol bekler.

**Kanıt** İlk kaynakta yerelde 464 Python testi geçti. Son ek yayın bağı testleriyle bölümün 15 odaklı testi geçti. Yeni gerçek arayüz senaryosu iki dilde kayıt/insan incelemesi/yerel paket onayı/gerçek ZIP indirme ve dar/tablet ekranı sınar. CI ve yeni tarayıcı sonucu bekliyor; önceki 451/12 kanıtı bu yeni değişiklikler için kullanılmaz.

**Açık sınırlar** SRT zaman/biçim kontrolü çevirinin anlam doğruluğu değildir. Model planı kod yolu ve gerçek dosya üretimi taklit sağlayıcıyla sınandı. Canlı çeviri/dublaj hesabı, gerçek şiirsel kabul, seçilebilir platform dil/ses izlerinin yüklenmesi, otomatik bölüm olay zinciri, çok kipli yaratıcı inceleme ve tabletin bağımsız araç kurulumu henüz kapanmadı. Çalışma bütün GEL-023 kapsamı için sürüyor.

## Bölümün maliyeti, kısa durumu ve yerel tanı · kodlama devamı

`episode_status.py` mevcut model kullanım/işlem defterinden gerçekleşen, ayrılmış ve henüz ayrılmamış model üst tahminini ayırır. Aynı istek zaten kaydedildiyse plan tutarı ikinci kez eklenmez. Diğer kullanım defteri ve para birimleri çevrim yapılmadan ayrı gösterilir; bilinmeyen tutar saklanmaz. Meczup'un yerel kipindeki açık eser/durum sorusu kayıtlı bölümden yanıtlanır. İzinli model sohbetinin ortak bağlamına da aynı kapsamlı özet eklenir. Özel yükleme/platform işleme/kamuya yayın birbirine çevrilmez. Durum okuma yeni iş, harcama veya bildirim oluşturmaz.

Ağır yerel medya/ZIP işleri cihaz veritabanındaki süreli tek kaynak kirasını kullanır. İş sırası beklemek deneme hakkını tüketmez. Kalp atışı kirayı yeniler, işlem sonunda bırakır; süresi dolmuş kira geri alınır. İş seçimi kalp atışına göre döndürülerek bekleyen işin diğerlerini sürekli öne kapatması önlenir. PC'deki bağımsız birden çok yürütücü için host çapında ayrı kaynak ölçümü bu kodun garantisi değildir.

`studio_diagnostics.py` ve mevcut eser ekranındaki katlı işlem; uygulama/araç sürümü, sayımlar, başarısız adım kimliği, boş alan ve geçici aktarım dosyalarını gösterir. Tanı çıktısı özgün metin/ses/görüntü, hesap anahtarı veya ham sağlayıcı hatası içermez. Kaynak revizyonu bilinmiyorsa boş kalır. Tanı sürümü Android/project-state ile kaynak kontrolünde eşleştirilir. Aktif aktarım ve sembolik bağlantı temizlenemez. Seçilen iptal/süre dolumu/tamamlanmış aktarımın boyut/özet/durum kanıtı yeniden denetlenir; yalnız ayrı geçici dizindeki seçili dosya kaldırılır. Kalıcı master'a dokunulmaz. Gerçek boş hedefte sentetik yedek dönüşü ve dosya özetleri sınandı; geçici çalıştırıcı kiraları restore sırasında düşürülür.

**Kanıt** Önceki paket kaynağı `bb8ef2bb0af5bec68ba6c3d4bb71305ca74589b2`, [45022108350](https://github.com/meczupsanat/meczup-atolye/actions/runs/45022108350) üzerinde 466 Python ve **13 gerçek Chromium senaryosu**, gerçek 0.64 örnek geçişi ve kaynak kontrollerinden geçti. Yeni maliyet/sıra/tanı/ZIP yazımı sırasındaki değişiklik için 9 odaklı test geçti. Yeni maliyet/sıra/tanı kaynağında yerelde **475 Python testi geçti**. Tarayıcı senaryosuna kaynak özeti ve gerçek tanı JSON indirmesi eklendi. Yeni tarayıcı doğrulaması sürüyor. Fiziksel uzun iş/pil/uyku/gerçek yedek kabulü yapılmadı.

## 22 Kasım güncel resmî sağlayıcı incelemesi

Önceki Suno erişim belirsizliği güncellendi. Suno'nun 18 Kasım tarihli [MCP tanıtımı](https://help.suno.com/en/articles/14551361) ve [FAQ](https://help.suno.com/en/articles/14486145), resmî `https://api.suno.com/mcp` adresini ve hesap yetkilendirmesini açıklıyor. Kredi kullanan üretim işlemleri mevcut okuma amaçlı `mcp_tools.py` ile otomatik aynı kapsam sayılamaz. Resmî OAuth/araç şeması, seçili işlemin ücret/dosya/üretim kapsamı ve sonuç dosyası bağlantısı tamamlanıp hesapta doğrulanmadan GEL-023-01 kapatılamaz. Bu incelemede hesap bağlama, üretim veya kredi tüketimi yapılmadı.

Google'ın [güncel Veo belgesi](https://aistudio.google.com/docs/veo), Gemini API'deki Veo 3.1 preview modellerinin 22 Ekim 2026'da kapatıldığı uyarısını içeriyor. Aynı sayfada tarihsel örnekler bulunduğu için eski preview model adını yeni çalışır adaptör sayma. [Video üretimi genel kılavuzu](https://ai.google.dev/gemini-api/docs/video) Omni/kurumsal seçenekleri gösterir. Flow hesabıyla API hesabı/eşdeğer kredi varsayımı yapılmaz. Gerçek hesap/model erişimi doğrulanır.

YouTube [captions.insert](https://developers.google.com/youtube/data/reference/rest/v3/captions/insert) ayrı altyazı izi ve uygun OAuth kapsamını; [videos.update](https://developers.google.com/youtube/data/reference/rest/v3/videos/update) yerelleştirmeyi ve görünürlük/zamanlamayı belgeler. Güncellemede belirtilmeyen mevcut alanların silinebildiği uyarısı dikkate alınmalı. Bunlar bu paragrafla kodlanmış/yüklenmiş özellik sayılmaz; paket sonrası resmî platform adaptörü kapsamıdır.

## Gerçek kare/ses örnekli bağımsız medya görüşü · kodlama devamı

`media_review.py` ve mevcut bölüm editöründeki katlı medya incelemesi, seçili gerçek dosyada en çok 30 saniyeyi, en çok 16 zaman kodlu JPEG kareyi ve seçili aralığın 16 kHz mono PCM sesini üretir. Gerçek örnekler önizlemede görülebilir/dinlenebilir. Yalnız bu örnekler ve açıkça seçilmişse bölüm metni/SRT modele gönderilir. Yerel ağır medya kirası kullanılır; kaynağın örnekleme sırasında değişmesi reddedilir. Bütçesi yetersiz önizlemenin örnek dosyaları temizlenir.

Gemini 3.8 Flash çağrısı mevcut kullanım/bütçe/tekil istek defterinden geçer. Gerçek countTokens rezervasyonu önizleme tavanını aşarsa generateContent çağrılmaz. Modelin bulgusu verilen kare/zaman veya ses kanıtına bağlı olmalı; incelenmeyen zaman/kare iddiası geçerli bulguya çevrilmez. Üretici ajanla aynı denetçi reddedilir. Üretici kaydı yoksa bağımsızlığın bilinmediği açık gösterilir. Seçilmeyen aralık ve kareler arası görüntünün incelenmediği raporda kalır. Bu yol sürekli tüm-video denetimi veya otomatik sanat kabulü garantisi değildir.

Görüş gerçek kaynak/teslim sürümü, model, kapsam, örnek dosya özetleri, yaratıcı tercih ve bulgularıyla dosyalı kayıt olur. Kaynak/dosya/plan değişikliği eski görüşü güncel olmaktan çıkarır. Denetim raporunun kendi dosya özeti de doğrulanır. Bağlı teslimin telefon görünümüne görüş eklenir; yeni kanıt eski telefon kararının revision değerini geçersiz kılar. Model görüşü mevcut bağımsız insan kabulünü veya yayın kararını otomatik vermez.

**Kanıt** Yerelde bu medya kaynağında 481 Python testi geçti. Ardından tarife ve onaylı tavan bağları eklendi; 9 odaklı test geçti. Sentetik siyah video ve dijital sessizlikten gerçek JPEG/PCM üretildi. Ağ katmanı taklidi gerçek görüntü piksellerini ve WAV örneklerini kontrol etti; aynı isteğin iki kez çağrılmadığı, üreticinin kendini denetleyememesi, düşük bütçede temizlik, kaynak değişikliği, örnek dışı uydurma bulgu ve maliyet tavanı aşımının engellenmesi sınandı. Gerçek arayüz senaryosu örneklerin görünmesi/ses metadata yüklenmesi ve kullanıcı kararı öncesi sağlayıcı sonucu oluşmamasını sınar. Yeni CI sonucu beklenir. Gerçek modelin yaratıcı başarısı ve MatePad kabulü yapılmadı.

**Güncel resmî dayanaklar** [Gemini 3.8 Flash giriş türleri](https://aistudio.google.com/docs/models/gemini-3.8-flash), [generateContent](https://ai.google.dev/api/generate-content), [video anlama](https://ai.google.dev/gemini-api/docs/video-understanding) ve [ses anlama](https://ai.google.dev/gemini-api/docs/audio) incelendi. [Resmî standart tarife](https://ai.google.dev/gemini-api/docs/pricing/) 3.8 Flash için 31 Aralık 2026 sonuna kadar 0.75/3.75 USD / milyon giriş/çıkış token, 1 Ocak 2027'den itibaren 1.50/7.50 USD gösteriyor. Tam sayı mikro USD hesabı bu takvime bağlandı. Tarife özeti değişince bekleyen önizleme/iş yeniden maliyetlendirilir. Mevcut süreli Gemini ve alternatif model çağrıları da onaylanan adım tavanını alır. Sağlayıcı faturası ve kayıtlı kullanım tahmini ayrı kalır.

## İlk incelemede kodda doğrulanan durum · tarihsel karşılaştırma

| Kullanıcı beklentisi | Mevcut kod ve davranış | Açık kalan |
| --- | --- | --- |
| Ajan X gönderisi yayımlar | `atolye.send_publication`, `x_media.py`, `workspace_tools.save_publication` onaylı ve zamanlanmış X metin/medya gönderisini yürütebilir. Mevcut canlı metin sınırı 280 karakter. | Onaylanan bölümden ilgili sosyal medya ajanına otomatik hazırlık ve sürüme bağlı yayın planı bağlantısı |
| Instagram paylaşımı | `social_posts.instagram_start/check` Reels kapsayıcısı ve yayımlama çağrıları içerir. Mevcut uygulama bağlantılı profesyonel hesap ve Meta'nın erişebileceği HTTPS video adresi ister. | Yerel kabul edilmiş dosyadan izinli erişim/aktarımı ve otomatik platform varyantı |
| YouTube yayını | `youtube_test.Sessions.upload` videoyu private yükler ve bu durumu doğrular. | Kamuya açma/zamanlama, küçük resim, seri/oynatma listesi gibi bölüm yayımlama kapsamı |
| TikTok yayını | `social_posts.tiktok_start` inbox yüklemesi yapar. | Uygulamadan doğrudan kamuya yayımlama yolu ve gerçek hesapta erişim doğrulaması |
| Diğer platformlar | `workspace_tools.PLATFORMS` YouTube, Instagram, TikTok, X içerir. | Facebook gönderisi ve diğer platform adaptörleri bu kaynakta bulunmadı |
| Odalar arası çalışma | `company_ops.create_workflow`, `meczup_plans` ve `integrated_production` önceden tanımlanmış sıralı aşamaları kullanır. | Bölüm hazır/onaylandı/yayımlandı olayından ilgili odalara paralel işler, bağımlılık kapıları ve yeniden çalışma |
| Görsel uzman videoyu inceler | `delivery_review.review_prompt` görev/teslim notu ve kaynak kesitlerini metin olarak modele verir. `production_quality` biçim/zaman/metin denetler. | Videonun gerçekten modele verilmesi, zaman kodlu görsel bulgu, ses/görsel eşleme ve revizyon denetimi |
| Tanıtım/reklam | `marketing` plan, bütçe, harcama/gelir ve sonuç kaydı; `opportunity_campaigns` fırsata bağlı ekip işi içerir. | Yeni bölüme kendiliğinden bağlanan kampanya, takvim, varyantlar ve yayın sonuçlarıyla döngü |
| Analiz | `youtube_test.analytics`, `work_reporting.tracking_cycle` bağlı kanal/video ölçümü ve günlük takip içerir. | Her platformda gerçek gönderi kimliğinden ölçüm, dönem kıyası, teşhis, deney ve gelecek bölüm planına dönüş |
| Reklam harcaması | `google_reports` rapor okur, `marketing` tutar kaydeder. | Reklam hesabında kampanya oluşturma/değiştirme/durdurma entegrasyonu |
| Yorum/topluluk | Gönderi ve görev metinleri tutulabilir. | Yeni bölüme bağlı yorum toplama, yanıt taslağı ve yetkili yanıt gönderimi |

Bu tablo uygulamada bulunan yolları açıklar. Canlı hesap/izin/kota/API erişimi ilgili hesap bağlandığında ayrıca doğrulanır. Bu inceleme sırasında gerçek yayın, mesaj, harcama veya özel eser aktarımı yapılmadı.

## Bölümün ortak kaydı

Mevcut eser, ekip işi, teslim sürümü ve yayın tabloları kullanılacak. Tek bölüm kaydında seri/bölüm kimliği, kaynak master özeti, geçerli dosya sürümü, haklar, müzik/görsel izinleri, katılımcı beyanları, hedef platform ve hesaplar, dil/üslup tercihleri, zaman dilimi ve maliyet sınırları bulunmalı.

Bölüm sürümü değiştiğinde ona bağlı denetim ve yayın taslakları yeniden değerlendirilmeli. Eski sürüme ait kabul yeni dosyaya taşınmamalı.

## Eşik 1. bölüm için beklenen akış

| Aşama | Sorumlu oda veya uzmanlık | Dosyalı/kanıtlı çıktı ve bağımlılık |
| --- | --- | --- |
| 1. Bölümü hazırlama | Meczup, Tasarı | Yaratıcı amaç, hedef kitle, bölüm vaadi, gerekli odalar ve gerekçeli görev planı |
| 2. Yaratıcı denetim | Görsel/Kurgu, Müzik, Yazı/Redaktör | Gerçek dosyada zaman kodlu kompozisyon, süreklilik, ses/söz anlaşılırlığı, altyazı ve yazım bulguları |
| 3. Hak ve teknik hazırlık | Meczup, Yayın sorumlusu, ilgili uzman | Hak kaynağı, platform beyanları, görüntü oranı, çözünürlük, ses düzeyi, codec ve güvenli metin alanı kontrolleri |
| 4. Düzeltme | Kaynak üretim odası ve ayrı denetçi | Sorunlu bölümü düzeltme, yeni dosya özeti, ilgili kontrollerin yeni sürümde tekrarı |
| 5. Platform paketleri | Sosyal Medya, Kurgu, Yazı | Ana video, dikey kesit, kapak/küçük resim, başlık, açıklama, etiket, altyazı ve erişilebilirlik metinleri |
| 6. Tanıtım | Reklam/Pazarlama, Sosyal Medya | Ön duyuru, çıkış paylaşımı, takip içerikleri, hedef kitle, deney ve ölçüt planı |
| 7. Yayın kararı | Meczup → kullanıcı | Platform, hesap, dosya sürümü, metin, saat, görünürlük ve maliyetleri birlikte gösteren tek bölüm onayı |
| 8. Gönderim | Yetkili platform yürütücüsü | Platformun gerçek gönderi/video kimliği, bağlantısı, yükleme/işleme/yayımlandı durumları |
| 9. İzleme | Analiz, Sosyal Medya | İlk gün/üçüncü gün/birinci hafta gibi seçilebilir takip, gerçek veri ve veri eksikliği açıklaması |
| 10. İyileştirme | Analiz, Pazarlama, Tasarı, Meczup | Ölçümden sınanabilir öneri, gerekçeli başlık/kapak/kesit deneyi ve sonraki bölüm için öğrenilenler |
| 11. Muhasebe/iş birlikleri | İlgili iş varsa Muhasebe, Finans, İş Birlikleri | Gerçek belgeye dayalı maliyet/gelir ve izinli ortak duyuru taslağı |
| 12. Arşiv | Meczup Hafızası | Bölümün kaynakları, tüm teslim sürümleri, denetimleri, yayın kimlikleri, sonuçları ve sonraki tek adım |

Gerekli odalar plan gerekçesiyle seçilir. Görevle ilişkisi olmayan oda için yapay iş üretilmez. Finans örneğin maliyet/gelir varsa çalışır. İş Birlikleri ortak/katılımcı varsa sürece katılır. Geri bildirim ajan → oda → Meczup → kullanıcı zincirinde aynı bölüm kaydına döner.

## Yetki ve günlük kullanım

Hesap bağlantısı ve yayımlama kararı ayrı kayıtlardır. Bölüm planı onaylandığında yetkilendirilmiş iç hazırlıklar ve kontroller kendiliğinden ilerlemeli. Aynı dosya/metin/hesap/saat kapsamı için tekrar tekrar onay sorulmamalı. Yayın yetkisi tek bölüm veya sınırları açık bir rutin olarak verilebilir. Reklam bütçesi için tutar, dönem, hesap ve durdurma sınırı ayrıca belirlenir.

Bağlantı kesildiğinde işler kaybolmamalı. İstek sonucu belirsizken aynı gönderi körlemesine tekrarlanmamalı. Platformdan gönderi kimliği/durum kontrolü ile toparlanmalı. Bir platformun hata vermesi diğerlerinin durumunu değiştirmemeli. Yayın sonrası gerçek platformda görünürlük doğrulanmalı.

## Gerçek video denetiminin kabulü

- Seçilen modelin gerçekten desteklediği video veya zaman kodlu kareler + ses + döküm yolu açıkça belirtilmeli.
- Örneklenmiş karelerle denetimde incelenen aralıklar ve görülmeyen kısımlar kaydedilmeli.
- Bulgular sürüm, SHA-256, zaman aralığı, sorun, önem ve düzeltme önerisine bağlı olmalı.
- Aynı üretici kendi tesliminin tek denetçisi olmamalı. Otomatik uzman görüşü ile kullanıcının yaratıcı kabulü ayrı kaydedilmeli.
- Eşik için sözlerin anlaşılması, sakin vokal, gölge/figür anlatımının amacı, karakter/mekân sürekliliği, altyazı ve sahne geçişleri denetlenmeli.
- Teknik testte yapay videoya bilinen görsel ve ses hataları yerleştirilip bulguların dosyadan üretildiği sınanmalı.

## Önceki altı açık işin aynı kayıtta takibi

22 Kasım 2026. Kullanıcı aşağıdaki altı maddenin de GEL-023 içinde bulunmasını istedi. Bu bölüm önceki yayın döngüsüne ek olarak üretim, çalışma ortamı ve gerçek eser kabulünü kapsar. Her madde tamamlanana kadar açık izlenir. Mevcut kod yolu, gereken kurulum ve gerçek test sonucu ayrı ayrı kaydedilir.

| Kimlik | Açık iş | Mevcut durum | Tamamlanma kanıtı |
| --- | --- | --- | --- |
| GEL-023-01 | Suno/Flow üretimini otomatik yürütme | Üretim talimatı hazırlama, dışarıda üretme ve sonucu Atölye’ye alma akışı var. Hesaptan otomatik üretim bağlantısı tamamlanmadı. | Resmî ve izinli entegrasyonun hesapta doğrulanması, onaylı istekten gerçek çıktı kimliğine/dosyasına ve maliyet kaydına dönüş. Desteklenmeyen sağlayıcı yolu açık bağımlılık olarak kalır. |
| GEL-023-02 | Özgün animasyon ve karakter sürekliliği | Referans ve sahne reçeteleri kaydediliyor. Mevcut görsel/videolardan kurgu üretilebiliyor. Baştan sona tutarlı animasyon üretimi geliştirme bekliyor. | Kullanıcı onaylı karakter/mekân referanslarıyla çok sahneli özgün üretim, üretim parametreleri ve dosya sürümleri, zaman kodlu süreklilik incelemesi ve gerçek yaratıcı kabul. |
| GEL-023-03 | Türkçe ses dökümü | Yerel Whisper bağlantısı kodlandı. Çalıştırıcı/model kurulumu ve gerçek Türkçe seste doğruluk/zamanlama kontrolü bekliyor. | Kurulu model/çalıştırıcı bilgisi, izinli gerçek sesten kaynak özetiyle döküm ve SRT, söz doğruluğu ve zamanlama için insan karşılaştırması, gereken düzeltmelerin kaydı. |
| GEL-023-04 | Tablet üzerinde bağımsız medya üretimi | FFmpeg/OCR gibi araçlar APK içinde bulunmuyor. Bilgisayardaki yürütücünün kurulması ve kullanılması gerekiyor. Tablet içinde bağımsız çalışma hedefi açık. | MatePad’de bilgisayara ihtiyaç duymayan destekli medya/OCR yolu, gerekli paket/lisans/boyut incelemesi, gerçek dosyayla çalışma, iptal ve kaynak tüketimi testi. PC yolu ayrıca kurulup doğrulanır. |
| GEL-023-05 | Canlı hesaplar ve kesintisiz çalışma | Yeni sağlayıcılar taklit yanıtlarla sınandı. Gerçek bağlantılar, cihaz uykusu ve ağ kesintisinden toparlanma sahada doğrulanmadı. | Hesap başına izin/kota/oturum doğrulaması, kontrollü gerçek işlem sonucu, uyku/yeniden açılış/ağ kesintisi sonrası aynı işin korunması, yinelenen işlem veya ücret oluşmadan devam ve Android arka plan sınırlarının kaydı. |
| GEL-023-06 | Gerçek eser kabulü | Kitap mizanpajı, OCR, Eşik ses-görüntü-altyazı kalitesi ve telefon onayları gerçek kullanıcı dosyalarıyla değerlendirme bekliyor. | İzinli gerçek şiirde dize/italik/Türkçe karakter kontrolü, taranmış sayfada OCR karşılaştırması, Eşik dosyasında yaratıcı değerlendirme, güncel sürümün telefonda açılması ve kararın tablete dönmesi, eski sürüm kararının reddi. |

435 Python testi bu açık maddelerin tamamlanma kanıtı sayılmaz. Teknik geliştirme, bağımlılık/hesap kurulumu ve fiziksel/yaratıcı kabul için ilgili kanıtlar geldikçe bu tablo güncellenir.

## GEL-023-07 · Global ve çok dilli kanal/yayın düzeni

**22 Kasım 2026 kullanıcı kararı** Meczup Sanat kanalları uluslararası izleyiciye ulaşacak şekilde kurgulanacak. Çok dilli altyazı öncelikli üretim yolu olacak. Uygun içerik ve platformda dublaj seçeneği sunulacak. Video açıklamaları ve ilgili yayın metinleri en az iki dilde hazırlanacak. Sosyal medya tanıtımları da aynı dil planını kullanacak.

**Durum** Kabul edilmiş ürün gereksinimi ve geliştirme kapsamı. Çok dilli yerel paket ve sürüm/bağımlılık yolu kodlandı. Platforma yükleme/ölçüm ve gerçek dil kabulü tamamlanmış değildir. Türkçe–İngilizce başlangıç dil çifti uygulama planı için kullanılan değiştirilebilir varsayımdır. Kullanıcı ikinci dili henüz kesinleştirmedi. Hedef diller kanal ve bölüm bazında seçilebilmeli.

### Kanal ve içerik düzeni

- Kanal profili hedef ülkeleri/dilleri, özgün içerik dilini, yayın dillerini, marka üslubunu, saat dilimlerini ve seri yapısını tutmalı.
- Kanal adı, hakkında alanı, seri/oynatma listesi açıklamaları, görsel kimliği ve bağlantılar uluslararası izleyicinin anlayacağı biçimde hazırlanmalı.
- Başlangıç çalışma varsayımı mevcut markalar ve seriler altında çok dilli içeriktir. Dil başına ayrı kanal açma kararı henüz verilmedi.
- Eserin kaynak metni ve özgün ses kaydı korunmalı. Çeviri ve dublaj, sürümlü türevler olarak aynı bölüme bağlanmalı.
- Başlık, açıklama, kapak metni, arama ifadeleri ve tanıtım dilin anlamına ve hedef kitleye göre uyarlanmalı. Şiir, eser adı ve özel isimler için ortak terim/üslup belleği kullanılmalı.

### Bölüm başına dil paketi

| Çıktı | Gereksinim |
| --- | --- |
| Özgün döküm | Kaynak sesle doğrulanmış Türkçe metin, zaman kodu ve varsa konuşmacı ayrımı |
| Altyazı | Kaynak dil ve seçilen hedef diller için ayrı sürümlü SRT/VTT; dil etiketi, kaynak sürümü/özeti ve kalite bulguları |
| Çeviri denetimi | Anlam, şiirsel ton, özel adlar, kültürel bağlam, imla, satır kırımı, okunabilirlik ve zamanlamanın birlikte değerlendirilmesi |
| Başlık/açıklama | En az iki dilde hazırlanmış metinler. Dil bazlı alan destekleniyorsa ilgili alanlara, ortak alan gerekiyorsa okunur dil bloklarıyla yerleştirme |
| Kapak/küçük resim | Anlaşılır görsel ve hedef dile uygun kısa metin. Çok dil nedeniyle okunabilirlik kaybının denetlenmesi |
| Sosyal medya | Hedef dilde paylaşım metni, kısa kesitte uygun dil altyazısı, bölüm bağlantısı ve dil/hesap/zaman eşlemesi |
| Dublaj | Seçili içerikte ve istenen hedef dilde seçenek; ses/konuşmacı kaynağı ve kullanım izni, süre/kurgu uyumu, telaffuz, duygu ve ses dengesi incelemesi |
| Paket manifesti | Her dil için kaynak sürümü, çıktı dosyası, hedef platform, kalite durumu, maliyet ve yükleme sonucu |

Şarkılarda çeviri altyazısı önceliklidir. Konuşma dublajı, şarkının yeniden söylenmesi ve çevrilmiş güfte ayrı üretim kararlarıdır. Her eserin vokal ve yaratıcı tercihleri türev dosyada da görünür olmalı. Dublaj yöntemi ve ses seçimi bölümün üretim planında belirlenmeli.

### Platforma teslim

Her platform ve bağlı hesap için dil özellikleri güncel resmî belgeler ve gerçek hesap yetenekleriyle doğrulanmalı. Altyazı dosyası, yerelleştirilmiş başlık/açıklama ve seçilebilir ses izi için hem platform arayüzü hem programatik yükleme desteği ayrı kaydedilmeli.

Desteklenen yolda seçilebilir dil/ses izleri kullanılmalı. Dosyaya gömülü altyazı veya ayrı dil sürümü gerektiğinde hedef dil ve çıktı açık seçilmeli. Dublaj seçeneği ancak ilgili ses izi/dil sürümü üretilmiş, denetlenmiş ve platformda kullanılabilir olduğu doğrulanmışsa gösterilmeli. Hazırlanan dil ile gerçekten yüklenen dil ayrı durumlarda izlenmeli. Elle yükleme gereken adım ve kanıtı aynı bölümde tutulmalı.

### Odalar ve yayın kararı

- Meczup bölümün hedef dillerini ve sınırlarını plana bağlar.
- Yazı/çeviri uzmanlığı kaynak metin, çeviri, açıklama ve dil tutarlılığını hazırlar.
- Müzik/ses uzmanlığı seçilen dublajı ve özgün sese uyumu denetler.
- Görsel/Kurgu uzmanlığı altyazının kadrajda okunmasını, zamanlamayı ve platform kesitlerini değerlendirir.
- Sosyal Medya platform ve dil paketlerini, Reklam/Pazarlama hedef kitle, yerel anlatım, tanıtım saatleri ve deneyleri hazırlar.
- Analiz gerçek verinin izin verdiği ölçüde dil/ülke/platform performansını karşılaştırır. Veri sunulmayan kırılım açıkça belirtilir.
- Meczup yayın önizlemesinde hesap, platform, dil, metin, altyazı, ses sürümü, saat ve tahmini toplam maliyeti birlikte gösterir. Mevcut kapsamın dışındaki yeni diller ve ek maliyetler yeni karar gerektirir.

### Revizyon ve öğrenme

Kaynak söz/döküm, kurgu veya süre değişince bağlı çeviri, altyazı ve dublaj yeniden değerlendirilmelidir. Güncelliğini yitirmiş bir dil paketi otomatik yayımlanmamalı. Bir dilin yükleme hatası diğer dilin başarılı durumunu silmemeli.

Uluslararası görünürlük için dil/ülke bazında başlık, kapak, tanıtım ve yayın saati deneyleri planlanmalı. Gerçek erişim, izleme süresi, etkileşim ve maliyet verileri elverdiği ölçüde karşılaştırılmalı. Yeni dil ekleme kararı bu sonuçlar ve üretim maliyetiyle değerlendirilmelidir.

### Tamamlanma kanıtı

Eşik’in izinli bir kesitinde Türkçe ve seçilen ikinci dil için doğrulanmış altyazı, iki dilde başlık/açıklama ve sosyal medya paketi hazırlanmalı. En az bir desteklenen platformda doğru dil alanı/izinin gerçekten yüklenmesi ve izleyici tarafından açılabilmesi doğrulanmalı. Seçilen bir konuşma örneğinde dublaj yolu ayrıca denenmeli. Kaynak metin/zaman değişikliği, eksik dil, hatalı çeviri, yinelenen yükleme ve kısmi platform hataları sınanmalı. Çok dilli kod testleri, gerçek dil kalitesi ve hesapta görünürlük kanıtları aynı bölüm sürümünde kaydedilmeli.

## GEL-023-08 · Alt sohbet alanı ve kalıcı çoklu sohbet pencereleri

*(Yer kararı geçti: harita ana ekran, sohbet onun üstünde taşınabilir pencere; bkz. [0.87-test.1](../surumler/0.87-test.1.md) L20.)*

**22 Kasım 2026 kullanıcı bildirimi ve kararı** Kullanıcı doğrudan ajanla konuşmak istediğinde boş pencere ve `item is not defined` hatası görüyor. Üstteki Meczup’la konuş girişi çok büyük, çok sayıda talimat/plan düğmesi içeren pencere açıyor. Kullanıcı mevcut alt sohbet alanından bütün sohbeti yürütmek, gerektiğinde boyutunu değiştirmek ve aynı anda birkaç oda/ajanla konuşmak istiyor.

**Durum** Kullanıcı ekranındaki kök neden kaynakta düzeltildi. Çoklu sohbet ve yeni arayüzün gerçek Chromium doğrulaması üstteki kaynak kayıtlarında vardır. Fiziksel MatePad/klavye kabulü açık. Ekran görüntüleri kullanıcının özel dosyalarında kalır. GitHub kaydı hata metnini ve gerekli davranışları içerir.

### Mevcut kod izleri

- `web/calisma.js` oda/ajan sohbet içeriğini ve mesaj işlemlerini, `web/meczup-dialogue.js` Meczup sohbetini, `web/masa.js` alt alanı, `web/personal-studio.js` üst günlük girişleri içerir.
- `web/atolye.js` tek `desk-dialog` kullanır. Pencere dışına basıp bırakmayı izleyen `pressedBackdrop/isDeskBackdrop` yolu `deskDialog.close()` çağırır. Bu davranış kullanıcı talebiyle değiştirilecek.
- Mevcut `adjustableWindow` taşıma/boyutlandırma mantığı uyumlu olduğu ölçüde yeniden kullanılmalı. Bir sohbet açıldığında diğerinin içeriğini değiştiren ortak pencere durumu çoklu sohbet için yeniden ele alınmalı.
- Ajan sohbeti normal arayüz girişinden açılarak `item is not defined` hatasının gerçek çağrı yığını yakalanmalı. Ekrandaki hatanın kesin kaynak satırı test edilmeden atanmış sayılmaz.

### Beklenen günlük kullanım

| Konu | Kullanıcı beklentisi ve kabul ölçütü |
| --- | --- |
| Alt sohbet alanı | Meczup’la yazışma, mesaj geçmişi, dosya ekleme ve ilgili sohbet işlemleri mevcut alt alanda kullanılmalı. Ayrı büyük pencere açmak zorunlu olmamalı. |
| Üst Meczup girişi | Giriş korunacaksa aynı alt sohbeti açmalı veya ona odaklanmalı. Aynı konuşmanın ikinci bir formunu oluşturmamalı. |
| Boyut ve yerleşim | Alt sohbet sürüklenerek büyütülüp küçültülebilmeli. Ayrılabilen oda/ajan pencereleri taşınabilmeli ve yeniden boyutlandırılabilmeli. Dokunmatik, kalem ve fareyle çalışmalı. |
| Çoklu sohbet | Örneğin Meczup, Müzik Odası ve bir Kurgu ajanı aynı anda açık tutulabilmeli. Pencereler ayrı boyutlandırılabilmeli ve aralarında odak değiştirilebilmeli. |
| Açık kalma | Başka odaya, çalışma alanına veya başka sohbet penceresine dokunmak mevcut sohbeti kapatmamalı. Kapatma yalnız açık Kapat/çarpı denetimiyle olmalı. |
| Küçültme ve geri açma | Küçültme konuşmayı sonlandırmamalı. Aynı hedefi yeniden açmak mevcut açık sohbeti öne getirmeli. Taslak, geçmiş, kaydırma konumu ve bekleyen yanıt korunmalı. |
| Mesaj hedefi | Her pencerenin Meczup/oda/ajan adı ve varsa eser kapsamı görünür olmalı. Yanıt ve ekler doğru konuşmada kalmalı. |
| Doğrudan ajan | Ajanla doğal sohbet normal girişinden açılmalı. Hata halinde boş panel yerine anlaşılır hata ve yeniden deneme yolu gösterilmeli, yazılan metin korunmalı. |
| Talimata dönüştürme | Her mesajın altında büyük sabit talimat düğmeleri yerine metin seçimi, dokunmatik uzun basma veya mesajın bağlam/üç nokta menüsü kullanılmalı. Kullanıcının ChatGPT ekranındaki yerel mesaj menüsü etkileşimi görsel referanstır. |
| Çoklu kesit | Ayrı mesajlardan seçilen kesitler mevcut talimat derleyicisine kaynak konuşma, mesaj ve oda/ajan kimliğiyle eklenebilmeli. Kaynak gösterimi ve kullanıcı düzenlemesi korunmalı. |
| Konuşarak karar verme | Kullanıcı konuşmada anlaşılmış içeriği açıkça talimat olarak almasını istediğinde ilgili taslak aynı sohbet içinde hazırlanabilmeli. Seçim veya sıradan sohbet kendiliğinden görev başlatmamalı. |
| Küçük işlemler | Model/bağlam, görev taslağı ve plan ayrıntıları ihtiyaç anında kompakt menü veya sohbet içi açılır bölümle erişilmeli. Her işlem ekranı örten yeni bir pencere gerektirmemeli. |
| Dar ekran/klavye | Tablet yatay/dikey ve küçük ekranda başlık, gönderme ve kapatma erişilebilir kalmalı. Sanal klavye yazı alanını kapatmamalı; pencereler görünür sınırların dışına kaybolmamalı. |

Sohbet oturumu, hedef oda/ajan ve eser kapsamıyla ayrı tutulmalı. Başka pencereye geçerken konuşma, ek, model tercihi veya bekleyen ücretli istek yanlış hedefe taşınmamalı. Pencereyi kapatıp yeniden açmak mesaj geçmişini silmemeli.

### Doğrulama

1. Kullanıcının doğrudan ajan girişini yeniden üret; hata kaydını yakala ve ajanla mesaj/yanıt zincirini tamamla.
2. Meczup + oda + iki ayrı ajan sohbetini birlikte aç. Taşı, boyutlandır, sırayla yaz, alan dışına ve odalar arasında dokun. Hepsinin açık ve doğru hedefte kaldığını doğrula.
3. Pencereyi yalnız kapatma denetimiyle kapat, yeniden aç ve geçmiş/taslağı kontrol et. Yanıt gelirken oda değiştir ve sonucun kaynak konuşmaya döndüğünü doğrula.
4. Hem kullanıcının hem ajanın mesajından kısmi metin seç. Bağlam menüsüyle taslağa al, farklı mesaj kesitlerini birleştir. Kaynak kimlikleri ve seçilen tam metin korunmalı.
5. Sıradan mesajın görev oluşturmadığını, açık talimat kararının mevcut görev akışına doğru kapsamla geçtiğini sınayarak eski sohbet/talimat regresyonlarını çalıştır.
6. Gerçek MatePad’de dokunma/kalem, ekran yönü ve sanal klavyeyle kabul et. Önceki 435 test bu yeni davranışın başarısı sayılmaz.

## GEL-023-09 · Otopilot ve kullanıcı video referansının incelemesi

22 Kasım 2026. Kullanıcı [YouTube videosunu](https://www.youtube.com/watch?v=fAg36nSHMac) ve [Otopilot deposunu](https://github.com/wj-sidiss/otopilot) incelememizi istedi.

**Kanıt düzeyi** Otopilot kaynak incelemesi `2c98f15da71a86d0986e7ea9d7547cd43770e872` revizyonunda yapıldı. package.json sürümü 1.27.0. README/mimari/ajan yönergeleri ile 24 seçili belge, kaynak ve test dosyası okundu. İnceleme üretim, film, çeviri, ses, kalite ve yayın odaklıdır. Bütün depo için eksiksiz güvenlik denetimi değildir. Paket kurulumu, ücretli çağrı, gerçek render veya test paketi çalıştırılmadı.

Video sayfasında başlık, kanal, açıklama ve 0:00–16:05 zaman kodlu döküm okundu. Görsel gösterimlerin tamamı izlenerek doğrulanmadı. Döküm otomatik metin hataları içeriyor. Tam metin GitHub'a kopyalanmadı.

### Video üzerinden çıkarılan fikirler

LaptopluGezgin'in yaklaşık 16 dakikalık videosu üç örnek sunuyor. 0:46–5:19 bölümünde alanına göre içerik öneren editör; 5:19–9:13 bölümünde zamanlanmış araştırma bülteni; 9:13–12:30 bölümünde hedef kitle/arama araştırmasından dijital dosya üretimi anlatılıyor. Atölye için alınacak fikir, sohbetle ihtiyaç belirleme, düzenli görev, kaynaklı araştırma, deneme çalıştırması ve dosyalı sonuçtur. Videodaki kazanç, ücret ve pazar büyüklüğü iddiaları bağımsız doğrulanmadı.

Kişisel uygulamaya yansıması Meczup Sanat editör rutini, sanat/fırsat bülteni ve gerçek eserlerden türeyen izinli dosyaların üretimidir. Başkalarına hizmet satma veya ticari Atölye bu incelemede yeni kod hedefi değildir.

### Otopilot kodunda görülenler ve Atölye karşılığı

| Kodda incelenen parça | Gözlenen davranış | Atölye'deki kullanım |
| --- | --- | --- |
| [Render yürütücüsü](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/render-ana.js) | Ses/görsel/altyazı/kapak/yayın dosyalarını tek işte birleştirir; girdi imzası aynıysa renderı atlar; düşük maliyetli önizleme yolu var. | Eşik dosyalarını tek bölüm işinde üretme; önce kısa önizleme, ardından kabul edilmiş ayarlarla final. Mevcut personal_runtime ve dosya sürümleri korunur. |
| [Altyazı çevirisi](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/altyazi-cevir.js) | Seçilen hedef dil için kaynak paragrafları Claude ile çevirir; paragraf sayısını kontrol eder; partiyi bölerek tekrar dener; eski çeviriyi yedekler. | GEL-023-07 dil paketinde çok hedef dil, kaynak özeti ve çeviri kalite kontrolü. Paragraf sayısının tutması anlam doğruluğunu kanıtlamaz. |
| [Film hattı](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/film.js) | Karakter kitabı, bölüm/sahne/diyalog, karaktere bağlı ses, klip istemleri, hazır kliplerden MP4/SRT ve isteğe bağlı dudak eşleme yolları var. | Ses ve Yankı / İz ve Gölge için karakter/mekân/ses/sahne planını mevcut scene_registry ile bağlama. |
| [Ücretli klip üretimi](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/vidiq-klip.js) | Kuru çalışma, kredi tahmini/sınırı, açık onay ve sağlayıcı iş kimliği takibi içerir. | Sağlayıcı adaptöründe Meczup'un onaylı iş bütçesi ve kalıcı çağrı makbuzuyla çalışma. Hesap ve fiyat erişimi ayrıca doğrulanır. |
| [Görsel kaynak/lisans](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/gorsel-lisans.js) ve [manifest](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/gorsel-manifest.js) | Kaynak metadatasından lisans sınıflama, NC/ND eleme, yazar/kaynak/atıf bilgisi ve seçilen varlık kaydı var. | Özellikle İz ve Gölge araştırmalarında kaynak dosyası, kullanım bilgisi ve açıklamaya gidecek atıfları aynı esere bağlama. Otomatik etiket tek başına hak incelemesini tamamlamaz. |
| [Sahne kontrolü](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/.claude/skills/cinecode/scripts/scene_check.py) ve [QC](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/.claude/skills/cinecode/scripts/qc.py) | FFmpeg ile sahne hareketi/ses/karanlık/donuk kare ve inceleme görselleri için ölçüm/çıktı araçları var. | Gerçek video denetçisi için temas levhası ve zaman kodlu örnek kareler, ses bulguları ve ölçümler hazırlama. |
| [Jüri referansı](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/.claude/skills/cinecode/references/jury.md) | Sohbet ajanının temas levhası ve sınırlı karelerden belirli sorulara zaman kodlu yanıt vermesini isteyen bir çalışma tarifi. | Bağımsız görsel denetçiyi gerçek model/araç çağrısına bağlama. Bu yönerge kendi başına otomatik çok kipli denetim servisi değildir. |
| [Müzik videosu referansı](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/.claude/skills/cinecode/references/music-video.md) | Kullanıcının şarkısı, ölçülmüş vuruş/ölçü ve doğrulanmış güfte zamanlarını kurguya bağlayan çalışma tarifi. | Eşik'te kendi master'ı ve güftesi üzerinden sahne ritmi; düşük güvenli zamanları işaretleme. Her parçanın sakin anlatım tercihi korunur. |
| [Ses motorları](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/ses-motor.js), [video seslendirme](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/video-seslendir.js) | Edge/Azure/Piper/VoxCPM/sistem sesi seçenekleri ve video üstüne anlatım yolları var. | İsteğe bağlı dublaj için açıkça seçilmiş motor, dil ve ses. Ücretsiz veya farklı sese otomatik geçiş yaratıcı kimlik/bütçe kararını aşmamalı. |
| [Yayın kaydı](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/panel-yayin.js), [yayın paketi](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/render-yayin.js) | Dosyalı paket hazırlar; kullanıcı yüklenen platform/URL'yi işaretler; yerel performans kaydından basit kıyas yapar. | Mevcut Atölye yayın tablolarına çıktı ve atıf bağlama. Otopilot'u eklemek YouTube otomatik yayımlamasını kendiliğinden sağlamaz. |
| [İş kuyruğu](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/lib/panel-kuyruk.js) | Kaydedilen kuyruğu yeniden başlangıçta duraklatır. | Mevcut Atölye yürütücüsünün kesinti/yeniden deneme ve kapsam kontrolleriyle eşleme. İkinci bağımsız iş defteri açılmamalı. |
| [Gerçek FFmpeg test örnekleri](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/test/render-uctan-uca.test.js) | Örnek render, bozuk ara dosya ve altyazı çizimi gibi regresyonlar tanımlı. | Aktarılan adaptör için benzer gerçek dosya testleri tasarlama. Test dosyasını okumak testin bu ortamda geçtiği anlamına gelmez. |

### Açık sınırlar ve uyarlama kararları

- README'deki anahtarsız yol, elle hazırlanmış senaryo/ücretsiz kaynaklar ve bazı ses seçenekleri içindir. Claude çeviri/senaryo, vidIQ klip ve diğer ücretli sağlayıcılar kendi yapılandırma/bütçesini ister.
- Arayüzün 15 dilde olması, bir eserin 15 dilde altyazı/açıklama/ses izinin yüklenmesi anlamına gelmez. İncelenen çeviri komutu seçili bir hedef dile dosya üretir. Atölye'nin en az iki dilli paket ve platformda görünürlük kabulü ayrıca uygulanmalıdır.
- Film hattında karakter görünümü metninin isteme eklenmesi tutarlılık mekanizmasının bir parçasıdır. Kimliğin tüm karelerde korunduğu ölçülmüş bir garanti bulunmadı.
- Film ses üretiminde var olan aynı adlı dosya tekrar kullanılabilir. Atölye'ye uyarlamada metin/ses/model/ayar özetiyle geçerlilik denetlenmeli. Eski dosya değişmiş metne sessizce bağlanmamalı.
- Hareket ölçümü veya temas levhası çıkarmak, şiirin anlatımını ve ses/görüntü anlamını değerlendiren denetçiyi tamamlamaz. Modelin gördüğü aralık ve gerçek bulgusu kaydedilmelidir.
- Node 22+ ve FFmpeg ile bilgisayarda çalışan üretim hattıdır. MatePad içinde bağımsız çalışma hedefi GEL-023-04 olarak açık kalır.
- Otopilot MIT lisansı bildirir. Cinecode ve diğer bileşenlerin atıf/lisans dosyaları [üçüncü taraf kaydında](https://github.com/wj-sidiss/otopilot/blob/2c98f15da71a86d0986e7ea9d7547cd43770e872/docs/ATIF-cinecode.md) gösterilir. Yeniden kullanılan kod ve kaynakların özgün bildirimleri korunmalıdır.

### Önerilen uygulama sırası

1. Mevcut bilgisayar yürütücüsüne seçili üretim araçları için sınırlandırılmış, sürümü sabit adaptör ekle. Otopilot panelini kullanıcının günlük akışına ikinci bir yönetim ekranı olarak taşımak gerekli değil.
2. Önce kullanıcının ses/görseliyle önizleme, ölçümlü kurgu, temiz SRT ve yayın paketi. Çıktıları aynı Atölye işi/teslim sürümüne bağla.
3. Türkçe ve seçilen ikinci dil paketi, atıflı görsel araştırma ve kısa platform varyantları.
4. Referans/karakter kitabı ve ücretli klip adaptörlerini gerçek hesap desteği ve onaylı kapsamla ekle. Bu çalışma Suno/Flow entegrasyonunu otomatik kapatmaz.
5. Bağımsız dosya denetimi, düzeltme ve gerçek yayına bağlantıyı GEL-023 bölüm döngüsü içinde tamamla.

**Durum** Kaynak incelemesi ve öneri. Otopilot henüz Atölye'ye kurulmadı veya bağlanmadı. Yeni ticari ürün, ücretli servis alımı, gerçek yayın ve özel eser aktarımı yapılmadı.

## GEL-023-10 · Kaynak incelemesinden ek tespit ve öneriler

22 Kasım 2026. Kullanıcı, önceki maddelere ek tespit ve önerilerimizi de bu kayda almamızı istedi. Bu bölüm asistanın önerilerini, mevcut kod dayanağını ve sınanabilir kabulünü içerir. **Durum öneri ve geliştirme kaydıdır.** Öncelikler asistan önerisidir. Mevcut kod yetenekleri yeniden sıfırdan yazılacak işler olarak değerlendirilmez.

İnceleme dayanakları mevcut uygulamadaki `work_context.py`, `local_studio_tools.py`, `personal_runtime.py`, `learning_loop.py`, `model_usage.py`, `archive_stream.py`, `backup_archive.py`, `scene_registry.py` ve `WorkshopService.java` ile GEL-023'ün önceki bulgularıdır. Kaynakta görülmeyen bir davranış bu tabloda kesin hata olarak etiketlenmez.

| Kimlik ve önerilen öncelik | Tespit | Öneri | Tamamlanma ölçütü |
| --- | --- | --- | --- |
| GEL-023-10A · İlk | Kullanıcı doğrudan ajanla konuşmada hata bildirdi. 435 testin geçmiş olması bu normal kullanım yolundaki sorunu yakalamadı. | En sık kullanılan girişleri ve kullanıcı adımlarını kapsayan küçük bir kullanım kabul paketi oluştur. Sohbet, iş verme, dosyalı teslim, düzeltme ve telefonda karar aynı örnekte yürüsün. GEL-023-08 ilk ele alınacak hata olsun. | Gerçek arayüz girişinden Meczup/oda/ajan konuşması, birden fazla açık pencere, metin seçimi ve göreve dönüşüm tamamlanır. Tarayıcı çalışma anı hataları test sonucuna yansır. |
| GEL-023-10B · İlk | `local_studio_tools.capabilities` çoğunlukla çalıştırılabilir programın PATH üzerinde bulunmasını ve model dosyasının varlığını ölçer. Bu kontrol gerçek dosyada işi bitirebilme kanıtı değildir. | İş öncesi kısa yetenek provası ekle. Codec, font/Türkçe karakter, OCR dili, ASR modeli, boş disk, dosya erişimi, PC bağlantısı ve kullanılacak hesap kapsamı işin gerektirdiği ölçüde kontrol edilsin. | Eksik bağımlılıklı örnek model/ücretli üretim başlamadan anlaşılır engel verir. Sağlıklı örnekte kısa deneme ve hangi cihazın işi yapacağı görülür. Ağ/API denemesi veri paylaşımı ve maliyet kapsamına uygun olur. |
| GEL-023-10C · İlk | Özgün ses/metin ve sürümler korunuyor. Otopilot gibi genel üretim araçlarının kendi ses/kurgu varsayımları bulunuyor. | Eserin yaratıcı kararlarını üretim planına açıkça bağla. Kaynak master, güfte, değişmesine izin verilen alanlar, vokal tercihleri, görsel kimlik ve dublaj tercihi tüm türevlere taşınsın. Yeni sağlayıcı veya ses seçimi bu kararlara göre değerlendirilsin. | Eşik için sakin/orta bölgede/anlaşılır vokal tercihi alt yazı, kesit, dublaj ve ses işlemlerinde görünür olur. Özgün master aynı kalır. Türevdeki yaratıcı sapma bulgu olarak gösterilir. |
| GEL-023-10D · Sonraki | `work_context.rank` normalize kelime örtüşmesi ve tarih sıralamasını kullanır. Eşleşmesi olmayan kayıtlar da sınır kadar dönebilir. Çok dilli anlam eşlemesi bu fonksiyonda bulunmuyor. | Global kanal planına uygun hafıza kabulü ekle. Onaylı eser adı/terim eşlemeleri ve ilgili iki dilli kavramlarla Türkçe kararları yabancı dildeki soruya getirme; düşük ilgili sonuçları gerekçesiyle sınırlama. | Türkçe kaydedilmiş eser kararı İngilizce soruda bulunur. İlgisiz son kayıt, eski değiştirilmiş karar veya başka ajanın özel kaydı bağlama girmez. Yeni ücretli arama/embedding seçimi ayrıca maliyetlendirilir. |
| GEL-023-10E · Sonraki | Çeviri, altyazı, sahne ve teslimler kaynak sürümüne bağlı. Çok sayıda dil/platform eklendikçe bir kaynak değişikliğinin etkisini tek yerde görmek zorlaşıyor. | Aynı eser içinde dosya/karar bağımlılıklarını görünür yap. Kaynak metin, ses, zamanlama, kapak veya görünürlük değiştiğinde hangi türev, denetim ve yayın taslağının güncelleneceği hesaplanabilsin. | Bir güfte satırının değişmesi ilgili dil metinlerini, altyazıyı ve gerekiyorsa dublajı güncelliğini yitirmiş gösterir. İlgisiz sahneler tekrar üretilmez. Sonradan değişen dosya eski onayla yayımlanmaz. |
| GEL-023-10F · Sonraki | Mevcut iş/model bütçesi ve tekil istek kaydı var. Çok dil, klip, düzeltme ve tanıtım üretimi toplam maliyeti ve yerel kaynak ihtiyacını büyütür. | Bölüm düzeyinde birleşik kaynak özeti ekle. Üretim, çeviri, denetim, yeniden deneme ve tanıtım hazırlığı için tahmin/ayrılmış/gerçekleşen maliyet; tahmini disk ve ağır işlem sırası görünür olsun. | Seçilen iki dil ve düzeltme turu aynı toplamda izlenir. Tekrar istek mükerrer ücrete dönüşmez. Bütçesi veya alanı yetersiz iş açık gerekçeyle bekler. Ağır render sayısı cihaz kapasitesine göre sınırlandırılır. |
| GEL-023-10G · Sonraki | Hedef, araç, teslim ve yayın durumları farklı kayıtlarla tutuluyor. Kullanıcının tekrar tekrar ekran dolaşması otomasyon amacını zayıflatıyor. | Meczup aynı bölüm için kısa bir durum anlatabilsin. Ne bitti, hangi dosya güncel, hangi engel var, kim çalışıyor ve kullanıcıdan tek hangi karar bekleniyor sorularını yanıtlasın. İlerleme ayrıntısı gerektiğinde açılsın. | Meczup’a bölümün durumunu sormak kayıtlarla tutarlı cevap verir. Tamamlandı, onaylandı, yüklendi ve kamuya yayımlandı durumları doğru kullanılır. Aynı engel için yinelenen bildirim üretilmez. |
| GEL-023-10H · Sonraki | Kesinti/yeniden deneme, özel yedek ve devir mekanizmaları var. PC üretimi ve sağlayıcılar eklendikçe hata kaynağını ve geri dönüşü anlamak zorlaşacak. | Yerel tanı özeti ve geri dönüş provası geliştir. Uygulama/kod sürümü, araç sürümü, başarısız adım, kaynak özeti ve önceki başarılı çıktıya dönüş görünür olsun. Geçici render dosyaları ile kalıcı master/teslimler işaretlensin. | Yedekten boş hedefe dönüldüğünde kayıt ve dosya özetleri doğrulanır; dış işler duraklatılır. Tanı çıktısı anahtar/özel eser metni içermez. Kullanıcı hangi geçici dosyanın ne kadar yer tuttuğunu görebilir ve seçerek temizleyebilir; onaylı eser dosyaları korunur. |

### Uygulama sırası ve kapsamın korunması

İlk sıra kullanıcının konuşabilmesi, işin çalışacağı ortamın anlaşılması ve yaratıcı kaynak kararlarının korunmasıdır. Sonra çok dilli hafıza, değişiklik etkisi, birleşik kaynak/maliyet görünümü ve Meczup'un kısa durum anlatımı gelir. Bu sıra asistanın önerisidir.

Her öneri önce ilgili mevcut yapı genişletilerek ele alınmalı. Örneğin kalıcı iş kimliği ve bütçe için `personal_runtime/model_usage/paid_requests`, hafıza için `work_context`, öğrenme için `learning_loop`, dosya sürümleri için mevcut teslim/varlık kayıtları kullanılmalı. Yeni bir iş defteri veya her öneri için yeni büyük yönetim ekranı oluşturmak gerekli değildir.

Çok dilli hafıza, üretim provası, bölüm maliyeti ve sahada hata sonrası geri dönüş ayrı testlerle değerlendirilmelidir. Performans ve kesintisiz çalışma iyileşmesi gerçek cihazda ölçülmeden tamamlandı sayılmaz.

## Geliştirme ve test sırası

1. Mevcut bölüm/eser/iş yapısına olay ve bağımlılık bağlama, ilgili oda planı, sürüm geçersizleştirme.
2. Dosya üzerinde çok kipli denetim, bulgu ve düzeltme döngüsü.
3. Platform başına üretilebilir varyant ve yayın paketi, tek bölüm önizlemesi ve onay.
4. Mevcut X/Reels yollarının bu pakete bağlanması, YouTube ve TikTok kamuya yayın yollarının resmi API/hesap desteğine göre tamamlanması.
5. Organik tanıtım, gerçek ölçüm ve öğrenme; izinli ücretli reklam ve topluluk adaptörlerinin ayrıca bağlanması.
6. Sahte dış servisli uçtan uca Eşik örneği, kesinti/tekrar/eski sürüm/çok platform hataları, tüm regresyonlar.
7. Aynı adayla gerçek hesap ve MatePad/telefon/yaratıcı kabul.

Bu kayıt 0.82'nin geniş vizyon açısından açık kalanlarını düzeltir. Sıradaki geliştirme işidir; mevcut imzalı paketin içine sonradan eklenmiş özellik sayılmaz.


## Tek hazırlık kapsamıyla çok odalı çalışma ve toplu insan incelemesi

`episode_workflow.py` yeni bir görev defteri oluşturmaz; mevcut `personal_runs`, süreli hedef, `company_jobs`, teslim, denetim ve rapor zincirini bölüm kimliğine bağlar. Dil/altyazı, platform bazlı sosyal metin, tanıtım/deney ve ölçüm planı seçilen mevcut oda/ajanlarda hazırlanır. Teknik dosya envanteri ve gerçek PCM ses ölçümü isteğe bağlı yerel adımlardır. İlgisiz/kapalı oda kendiliğinden açılmaz. Bir bölümde aynı anda ikinci açık hazırlık reddedilir.

Mevcut bölüm editöründeki tek seçimden roller, model, süre ve özgün metin/SRT paylaşımı belirlenir. Önizleme gerçek kapsam, her çağrının donmuş metni ve toplam üst tahmini gösterir. Tek karar seçili işleri mevcut yürütücüye verir. Her dil/rol ayrı kalıcı tekil istek kullanır; başarısız model yanıtını kaydetme aşaması tekrar ücrete dönüşmez. Model yalnız kendisine ayrılan çıktı slotlarını ve sürümlerini yazabilir; başka araç, eksik/fazladan slot, bağımlılık/tercih/yayın yetkisi üretemez. Kaynak dosya yerinde değişirse, plan/tercih/tarife/çıktı slotu değişirse eski yetkiyle yeni çağrı veya kabul engellenir. Odalar birbirinin taslağını incelenmiş veri olarak devralmaz; bu aşamadaki paralel hazırlıklar aynı onaylı bölüm kaynağını kullanır.

Bütün oda teslimleri hazır olduğunda dosyalar, dil metinleri ve SRT bağlantıları topluca gösterilir. Kullanıcının açık insan inceleme kararı mevcut teslim denetimlerini ve dil çıktısı incelemelerini tek veritabanı işlemi içinde kaydeder. Eski veya değişen bir çıktı hiçbir kısmın toplu kabul edilmesine izin vermez. Normal ajan→oda→Meczup rapor zinciri korunur. Bu karar yerel ZIP paket sabitlemesi veya platform yayını değildir. Düzeltme, mevcut teslim sürümleme yolunu kullanır; sınırsız otomatik model düzeltme döngüsü yoktur.

**Kanıt** Altı odaklı sentetik test geçti. Dokuz gerçek mevcut ekip işi/yedi taklit model çağrısı, iki dilde gerçek SRT/metin dosyaları, henüz insan kararı yokken bekleme, tek toplu kabul, normal çalıştırıcıyla tamamlanma, eski kaynakta model öncesi durma, modelin yetki dışı aracı ve değişmiş çıktıda toplu kabulün reddi sınandı. Yeni normal arayüz senaryosu tek hazırlık kararı ve toplu insan kararını sınar. Bütün regresyon ve tarayıcı sonucu beklenir. Tam yayın/ölçüm olay otomasyonu, uzun metinlerin bölümleyerek çevrilmesi, canlı platform ve fiziksel/yaratıcı kabul açık kalır.

**Önceki medya CI sonucu** `880630df3639bc7b1f5c174944008d8f31edf653`, [45025863893](https://github.com/meczupsanat/meczup-atolye/actions/runs/45025863893) üzerinde 483 Python, 0.64 kaynak geçişi ve 13 önceki tarayıcı senaryosundan geçti. Yeni medya tarayıcı senaryosu gerçek JPEG önizlemesini beklerken hata verdi. Kaynak incelemesi CSP'nin yerel blob görselleri engellediğini gösterdi; `img-src 'self' blob:` eklendi. Yalnız sentetik test için sayfa güvenliği kapatılmadı. Düzeltilmiş medya ve yeni çok odalı senaryo sonraki CI'da doğrulanacak.

## Bölümün tek yayın kararı · mevcut platform yürütücüleri

`episode_release.py` aynı incelenmiş bölüm paketinin çok dilli başlık/açıklama veya platform sosyal metinlerini, gerçek dosya özetini, tam hesap ve saatleri tek önizlemede toplar. Mevcut `publication`/takvim/yürütücü kayıtları kullanılır. Önizleme veritabanı savepoint'inde mevcut platform denetimleriyle prova edilir, gerçek taslak bırakmaz. Açık tek karar bütün hedefleri aynı işlemde planlar; aynı kapsam yeni önizlemeden tekrar onaylansa da mükerrer gönderim oluşturmaz. Bir platformun başarısızlığı diğer platformun gerçek durumunu silmez. Yeni paket eski gönderimi kendiliğinden yeniden başlatmaz.

Mevcut X herkese açık metin/medya, YouTube **gizli** MP4 yükleme, TikTok **gelen kutusu** teslimi ve elle dosyalı devir bağlandı. Her hedefin gerçek dış etkisi önizlemede gösterilir. Instagram otomatik Reels'in HTTPS kaynak koşulu korunur; yerel paket dosyasını doğrulanmamış uzak URL ile eşdeğer sayan yeni kısa yol yapılmadı. Bu bölüm kararı Instagram için elle dosyalı teslimi destekler. YouTube ayrı altyazı izleri/yerelleştirme/kamuya açma ve TikTok doğrudan kamuya yayın bu modülle tamamlandı sayılmaz. Reklam bütçesi, gönderi yanıtı veya yeni ücretli üretim yetkisi yoktur.

**Kanıt** Beş odaklı test geçti: önizlemede kalıcı yayın oluşmaması, iki dilli gerçek gövde, tam paket kimliği bağı, aynı kapsamda mükerrer kaydın önlenmesi, değişmiş paket/hesap/platform/dosya ve yinelenen hedefin reddi, gerçek MP4 ve taklit göndericiyle bir platform hatasının diğerinden bağımsızlığı. Tam regresyon ve genişletilmiş gerçek arayüz senaryosu sıradaki CI'da doğrulanacak.

**Hazırlık arayüzü düzeltmesi** Önceki kaynak `f7cb2268d9af5fcaa79a03b54319070b91461b24`, [45026699852](https://github.com/meczupsanat/meczup-atolye/actions/runs/45026699852): 489 Python, geçiş/kaynak ve 14/15 gerçek Chromium geçti. Medya önizlemesi düzeltmesi doğrulandı. Çok odalı senaryo eski durum kartında toplu inceleme düğmesini bulamadı. Açık hazırlık editöründeki durum kartları artık iki saniyede güncellenir; rol/model/süre ve yazılan alanlar korunur. İnsan inceleme formu açılınca otomatik kart değişimi durur. Düzeltilmiş senaryo ve yeni yayın kapsamı sonraki kaynakta doğrulanır.


## YouTube dil başlıkları ve gerçek ayrı SRT izleri

Yeni `youtube_languages.py`, yalnız yeni bölüm yayın önizlemesinde açıkça gösterilip onaylanan YouTube dil kapsamını kullanır. Eski gizli yükleme kararına sonradan altyazı yetkisi eklemez. Gizli videonun ilk yüklemesinde `snippet.defaultLanguage` ve `localizations` gönderilir. Ayrı SRT dosyaları özgün SHA-256, dil ve tekil iz adıyla gerçek captions.insert multipart isteğine girer. Ek OAuth kapsamı ve API kota maliyeti mevcut tek bölüm önizlemesinde görünür. Video gizli kalır; kamuya açma/zamanlama bu kaynakta henüz yoktur.

Uzak video kimliği yükleme sonucundan alınır. Kanal sahipliği, gizlilik ve dil metadata alanları tekrar okunur. Her dilin sağlayıcı kimliği/durumu ayrı kaydedilir. Yanıt kaybolursa aynı video veya altyazı yeniden yüklenmez; tekil adla mevcut iz okunur. Başlatılmış POST niyeti sunucu kesintisinden sonra belirsiz kalır. On üç durum sorgusu sınırı vardır. Kaynak/paket, hesap, uzak metadata/gizlilik veya altyazı kimliği değişirse aktarım durur. Yedekten dönüşte tamamlanmamış dil aktarımları duraklatılır. Gerçek sağlayıcının “serving” yanıtı dil/şiir/yaratıcı kalite için insan kabulü değildir. İzin veya sorgu sınırıyla engellenen aktarımın yeni kapsamla sürdürülmesi ve eski gizli videoların ayrıca yetkilendirilmesi açık takip işidir.

[Resmî videos.insert](https://developers.google.com/youtube/data/reference/rest/v3/videos/insert), [captions.insert](https://developers.google.com/youtube/data/reference/rest/v3/captions/insert) ve [captions.list](https://developers.google.com/youtube/data/reference/rest/v3/captions/list) 22 Kasım'da incelendi. Mevcut izinli YouTube oturumuna bağlandı; canlı hesap/özel dosya/ücretli model çağrısı yapılmadı.

**Önceki tam kaynak kanıtı** `9b32a41a7694ee100dc2335d90b3c007429f06c1`, [45027520328](https://github.com/meczupsanat/meczup-atolye/actions/runs/45027520328): **494 Python, 15 gerçek Chromium, JavaScript/kaynak denetimi ve gerçek 0.64 kaynaklı sentetik geçiş geçti.** Çok odalı durum yenilemesi ve tek çok dilli yayın kararı gerçek arayüzden doğrulandı. Ayrı genel Python CI koşusunda FFmpeg/ffprobe bulunmadığı için iki yeni medya senaryosu çalışamadı. Bu genel koşuya da gerçek medya/OCR/font ve Pillow bağımlılıkları eklendi; test atlanmadı.

**Yeni kaynak kanıtı ve ortam** Ortam erişimi kesilmeden önce altı YouTube dil testi ve beş yayın testi, toplam 11 odaklı test geçti. Gerçek SRT baytlarının multipart isteğinde bulunması, iki dilin ayrı izleri, kaynak/gizlilik değişimi, yanıt kaybında ikinci POST olmaması, kesinti ve geri yüklemede duraklama sınandı. Gerçek video metadata isteği için yedinci test eklendi. Son tam yerel test koşusunun sonucu ortam erişimi kesildiğinden okunamadı; başarılı diye kaydedilmedi. Sonraki kaynak GitHub bağlantısı üzerinden korunur; tam CI sonucu beklenecek. Fiziksel APK/hesap kabulü yapılmadı.

**Güncel kalanlar** YouTube kamuya açma/zamanlama ve engellenmiş dil aktarımını yeni kararla sürdürme; Instagram yerel dosyasının doğrulanmış erişilebilir aktarımı; TikTok doğrudan kamuya yayın; gerçek gönderi kimliklerinden 1/3/7 gün ölçüm, ülke/dil kırılımı ve gelecek bölüme öğrenme; organik kampanya/takvim bağları, izinli ücretli reklam ve yorum/topluluk adaptörleri; uzun metinlerin parçalı çevirisi; Suno resmî OAuth/gerçek araç şeması; Flow güncel model/hesap yetkisi; özgün karakter/animasyon üretimi; yerel Whisper kurulumu/gerçek Türkçe kabulü; bağımsız tablet medya araçları ve gerçek MatePad/telefon/eser/canlı hesap kabulü. Bu maddeler tamamlandı değildir. Ticari Atölye kapsam dışıdır.

Son incelemede iki küçük dayanıklılık düzeltmesi hazırlandı: toplu inceleme isteği hata verirse durum kartlarının yenilenmesi sürer; ardışık YouTube erişim/video/altyazı okumaları için iş kirası 15 dakikaya çıkarılır. Yeni kaynak CI'da doğrulanacak.

**YouTube dil kaynağı doğrulandı:** `034bde33f72f9523fd008b8271243cfbee60697a`, [45028662392](https://github.com/meczupsanat/meczup-atolye/actions/runs/45028662392) üzerinde **501 Python / 15 gerçek Chromium / gerçek 0.64 kaynaklı sentetik geçiş ve kaynak kontrolleri geçti**. Genel Python CI [45028666506](https://github.com/meczupsanat/meczup-atolye/actions/runs/45028666506) de başarılı; eksik ortam bağımlılıkları düzeltmesi doğrulandı. Son iki dayanıklılık düzenlemesi için ayrı son kaynak koşusu beklenecek.

## Bitmiş dosyanın geç insan incelemesi
Çalışma süresinin dolması yeni üretim yetkisini sonlandırır; değişmeyen, tamamlanmış teslimlerin sonradan insan tarafından incelenmesini engellemez. Toplu inceleme bu teslimleri süresi dolmuş çalışmada da kabul edebilir. Yeni/eski model çağrısı başlatmaz, süresi dolmuş hedefi yürütmeye geri almaz. Tamamlanmış model adımının tarihsel tarifesi, sonradan fiyat değişti diye dosyayı geçersiz kılmaz; bekleyen/yürüyen model çağrıları güncel tarife ve maliyet sınırıyla engellenmeye devam eder. Kaynak/plan/tercih/dosya/sürüm denetimleri korunur. Süre dolumu ve tarife değişimi sonrası tek insan kabulünü, ek model çağrısı olmamasını sınayan yeni test eklendi. CI sonucu beklenecek.


## Tek bölüm kararında isteğe bağlı YouTube kamuya açma · doğrulama bekler

Mevcut yayın kararına varsayılanı “gizli” olan son görünürlük seçimi eklendi. Açıkça “diller hazır olunca herkese açılsın” seçilirse ilk yükleme yine gizlidir; bütün dil izleri gerçek uzak kimlikleriyle serving olarak doğrulanınca `youtube_visibility.py` aynı videonun görünürlüğünü günceller. Planlanan saat aktarımın başlangıcıdır; video/altyazı işleme ve izin gecikmeleri nedeniyle kesin kamuya yayın dakikası garantisi verilmez. YouTube `publishAt` zamanlaması ve önceden yükleyerek tam yayın saatini hedefleme ayrıca açık kalır.

Kanal, dil metadata, gerçek dosya/paket, uzak altyazı kimliği ve güncel video etag yeniden denetlenir. Status güncellemesi mevcut lisans, gömme, istatistik ve çocuk/yapay içerik beyanlarını korur; diğer metadata bölümlerini yazmaz. Yeni bir video yüklenmez. PUT sonucu kaybolduğunda yalnız uzak görünürlük okunur; gizli görünüyorsa ikinci PUT otomatik yapılmaz. Yedek dönüşünde yeni görünürlük işi duraklatılır. Kullanıcı mevcut karar içinden gelecekteki YouTube dil/yayın işlemlerini durdurabilir; başlamış dış isteğin geri alınması veya uzaktaki izin silinmesi diye gösterilmez.

[Resmî videos.update](https://developers.google.com/youtube/data/reference/rest/v3/videos/update) güncel izin, 50 birim kota, mutable alanlar ve publishAt koşullarıyla incelendi. Sekiz yeni test; açık kapsam öncesi yayın yapılmaması, önce gizli yükleme, bütün dil izleri, kayıp yanıtta tekrar PUT olmaması, kaynak/iz değişimi, durdurma ve gerçek HTTP status gövdesinde alanların korunmasını sınar. Yeni kaynak CI sonucunu bekler; canlı hesaba yayın yapılmadı.

**Önceki kaynak sonucu:** `0eb36f12f42a9ea87e2c81e4d4a5b229a00ded87`, [45029543271](https://github.com/meczupsanat/meczup-atolye/actions/runs/45029543271) üzerinde 502 Python ve 14/15 Chromium geçti. Çok odalı senaryo hata verdi. Ortam erişilemez olduğundan ZIP logunu yerelde açmak mümkün olmadı; koşucu artık başarısız senaryonun tam çıktısını CI günlüğüne de yazar. Test atlanmadı veya başarısız sonuç başarılı sayılmadı. Yeni kaynakta bu hata ayrıca çözülecek.

## Ortam geri geldi · gerçek kaynak ve toplu karar doğrulaması
Yerel ortam yeniden kullanılabilir oldu. Önceki kaydedilmemiş dosyalara dokunulmadan ayrı çalışma ağacı oluşturuldu; GitHub `eaf05d99316c0859eb5d8c209221d5ade9726991` kaynağının gerçek Git ağacı `401f3b9e002e8d03342742361b574d1787f65af2` ile birebir eşleştirildi. Eski yerel index uzak dala yüklenmedi.

Bu kaynak CI'da 510 Python ve 14/15 Chromium'dan geçti. Hata günlüğü, çok odalı testin tüm çıktılarda `approved` durumunu göremediğini gösterdi. HTTP kabul yanıtından önce yalnız zorunlu dil paketinin hazır olmasını beklemek yeterli kabul edilmedi: tarayıcı testi artık tam kabul yanıtının 200 olmasını ve altı çıktı kimliğini de denetler; hata halinde gerçek slot/karar/güncellik ayrıntısını günlüğe yazar. Testin sonucunu geçirmek için çıktı sayısı veya onay şartı azaltılmadı.

Yeni iki HTTP testi, kararın ortasında eşzamanlı okumanın hiçbir kısmi insan kabulü görmediğini ve son inceleme hata verirse bütün teslim/dil kararlarının geri alındığını doğruladı. Dokuz çok odalı odaklı test geçti. Kamuya yayın zamanından önce açılmama da ayrıca sınandı; toplam 18 odaklı test geçti. Tam kaynak doğrulaması devam eder. Yerel Chromium hâlâ socket izni nedeniyle başlayamadığı için gerçek tarayıcı koşusu GitHub Actions'ta yapılır.

## Instagram yerel MP4 aktarımı ve son yayın öncesi kontrol
Güncel [Meta yayın kılavuzu](https://developers.facebook.com/documentation/instagram-platform/content-publishing) Facebook Login for Business için resumable yerel dosya aktarımını belgeliyor. Yerel dosyayı önce başka bir açık sunucuya koymak gerekmiyor. Mevcut profesyonel Instagram/Facebook Sayfası bağlantısına `instagram_start_local` eklendi: kapsayıcı kimliği ilk video baytından önce kaydedilir; gerçek MP4 yalnız sabit `rupload.facebook.com/ig-api-upload/v24.0/<id>` adresine OAuth başlığıyla aktarılır. Sağlayıcı yanıtındaki başka upload URL'si izlenmez.

Aynı bölüm kararında yerel paket dosyası ve çok dilli metinle Instagram Reels seçilebilir. Kaybolan aktarım yanıtından sonra yeni kapsayıcı veya ikinci dosya aktarımı başlatılmaz; kaydedilmiş kimliğin durumu okunur. Açık sağlayıcı reddi yayın hatasıdır, yayımlandı sayılmaz. Uzak durum okuması ile son media_publish arasına tekrar paket/teslim kanıtı kontrolü eklendi. Kullanıcı durum okuması sırasında da işlemi iptal edebilir; iptalden sonra son POST yapılmaz. Bunlar canlı hesapta yayın kanıtı değildir.

Yedi yerel sentetik test, gerçek native MP4 baytlarını/başlıklarını, kapsayıcı kaydını, tek aktarım/yayın, kayıp yanıt, sağlayıcı reddi, durum okuması sırasında değişen kaynak veya kullanıcı iptalini sınadı. Yeni gerçek arayüz senaryosu normal eser girişinden yerel dosya/hesap/iki dilli önizleme/tek karar ve dar ekranı sınar. Tam yeni kaynak CI sonucu beklenir.

**Önceki kaynak doğrulandı:** `44cac4c215728137cd4b970bf1c0f47dd1a2222c`, [45050677727](https://github.com/meczupsanat/meczup-atolye/actions/runs/45050677727) üzerinde **513 Python / 15 Chromium**, gerçek eski 0.64 kaynak geçişi ve kaynak kontrollerinden geçti. Tam kabul yanıtı doğrulanınca çok odalı tarayıcı senaryosu da geçti. Atomik HTTP/geri alma testleri korunur; başarısız eski koşular silinmedi.

## TikTok Direct Post gerçek erişim sınırı
[TikTok Direct Post](https://developers.tiktok.com/docs/en/content-posting-api-reference-direct-post) ve [Content Sharing Guidelines](https://developers.tiktok.com/docs/en/content-sharing-guidelines) güncel kaynakları incelendi. Doğrudan kamuya paylaşım, uygun video.publish erişimi/istemci denetimi ve kullanıcıya güncel creator_info seçeneklerinin gösterilmesini ister. Kılavuz, yalnız kişisel/ekip içi hesap yükleme aracını denetlenen istemcinin hedef kullanımı olarak kabul etmediğini açıkça yazar. Bu kişisel Atölye'de bir çağrı yazmak, uygun denetlenmiş istemci erişimi sağlamakla aynı şey değildir. Ticari/geniş kullanıcı ürünü açmadan bu şartın sağlandığı varsayılmaz. Onaylı istemci/gerçek erişim doğrulanmadan sahte bir "TikTok kamuya otomatik yayın tamamlandı" kaydı konulmayacak. Mevcut gelen kutusu/elle teslim yolu gerçek durumu korur; hesap/istemci erişimi için somut engel olarak izlenir. Kullanıcı adına canlı istek veya izin denetimi yapılmadı.

## Yayın sonrası gerçek 1/3/7 gün ölçümü · kodlandı, yeni CI bekler

`episode_feedback.py` mevcut bölüm yayın kararına varsayılanı kapalı ölçüm seçimi ekler. İlk destek YouTube kamuya yayın kapsamıdır. Kullanıcı 1/3/7 günlük dönemleri aynı dosya/kanal/görünürlük önizlemesinde seçer; eski karar yeni ölçüm yetkisi almaz. Her yayın için mevcut analiz odasında tek `company_jobs` görevi açılır; ölçüm tabloları yalnız dönem/sorgu takvimidir. Yeni model, reklam, gönderi veya ikinci görev sistemi yoktur. YouTube seçenekleri mevcut platform kartında katlanır; yeni üst menü eklenmez.

Dönem başlangıcı onay veya gizli yükleme saati değildir: mevcut yayın tarihçesinin ilk kamuya yayın gözlemi kullanılır. API tarihleri America/Los_Angeles takvim günleridir; ilk gün kısmi olabilir, kayan tam 24/72/168 saat diye sunulmaz. Yaz/kış saati kapanışı hesaplanır. Sistem saat dilimi dosyası olmayan Android için `tzdata==2026.6` Python paketine ve Gradle'a eklenir; bu henüz Android derleme kanıtı değildir.

`youtube_analytics.py` gerçek reports.query isteklerini günlük izlenme/tahmini dakika ve ülke boyutunda kurar. Her dönem en çok üç deneme; deneme başına en çok üç rapor sorgusu, ayrıca kanal/video erişim kontrolü vardır. İzin/ağ/veri gecikmesinde 24 saat sonra sınırlı tekrar yapılır. Eksik gün sıfır sayılmaz; üç denemeden sonra kısmi/başarısız kanıtla teslim edilir. Ülke izleyici dili değildir; dil gözlemi yoksa `null` kalır. Tahmini dakika tamamını izleme oranı diye çevrilmez.

Gerçek video/kanal, orijinal paket ve dosya özeti her kanıtta tutulur. Yeni bir yaratıcı sürüm eski videonun ölçümünü yeni videoya dönüştürmez. Aynı eserin aynı uzunluktaki önceki tam ölçümü SHA ile doğrulanarak betimleyici karşılaştırılır; farklı içerik/dil/ilk gün uzunluğu nedeniyle nedensellik çıkarılmaz. Deney önerisi taslaktır. Aynı eserin sonraki Performans Analisti plan önizlemesi yalnız sağlam/tam son altı gözlemi alabilir; başka oda veya esere kendiliğinden aktarılmaz. Beceri/yaratıcı tercih otomatik değiştirilmez.

Sorguların parametreleri, gerçek yanıtları ve SHA-256 özetleri yerel JSON dosyası olur. Tüm dönemler bitince mevcut dosyalı teslim ve paket yoluyla tek analiz sonucu insan denetimine sunulur. Otomatik insan kabulü yoktur. İptal sırasında dönen sonuç atılır; aktif kira eşzamanlı ikinci okumayı engeller. Son denemede kapanan çalıştırıcı dördüncü çağrı yapmaz. Yedekten dönüşte ölçümler duraklar. Değişen/eksik kanıt teslimi ve sonraki plan bağlamını engeller.

20 odaklı yerel test geçti: gerçek HTTP istek biçimi, sıfır/kısmi veri, kesirli dakika, ülke sayfalama, tarih ve yaz/kış saati, sistem tz dosyası olmadan fallback, eski kararın genişlememesi, üç deneme sınırı, iptal, eşzamanlı kira, son denemede kesinti, eski paket kimliği, yedek duraklaması, tek insan teslimi ve bozuk kanıtın dışlanması. Yeni gerçek arayüz senaryosu katlanmış seçeneklerden tek karar ve kimlik doğrulamalı rapor indirmeyi sınar; Chromium sonucu CI'da doğrulanacak. Canlı YouTube hesabı kullanılmadı.

Resmî dayanaklar: [kanal raporları](https://developers.google.com/youtube/analytics/channel_reports), [Pasifik günleri ve ülke boyutu](https://developers.google.com/youtube/analytics/dimensions), [reports.query](https://developers.google.com/youtube/analytics/reference/reports/query). Diğer platform ölçümleri, eserler arası seri öğrenmesi, dil bazlı gerçek izleyici ölçümü ve organik kampanya/topluluk/reklam akışları hâlâ açık.

## Aynı videodaki durmuş YouTube işlemleri için yeni sınırlı kapsam

Ölçüm kaynağı `3706658e858e7f80498d47ec78e1cacc9a05855c` [45054583135](https://github.com/meczupsanat/meczup-atolye/actions/runs/45054583135) üzerinde **540 Python ve 17 Chromium**, 0.64 kaynaklı sentetik geçiş ve kaynak kontrollerinden geçti. Yeni ölçüm senaryosunun gerçek arayüz kararı ve kimlik doğrulamalı dosya indirmesi de başarılı.

`youtube_recovery.py` mevcut yayın kartında durmuş/izin engelli/sorgu sınırına ulaşmış dil ve görünürlük kayıtlarını yeni 15 dakikalık HMAC önizlemesine bağlar. Kaynak paket, aynı video/kanal, SRT özetleri ve bütün iz durumları sabitlenir; devam eden kira veya arada değişen durum geçersiz kılar. Yeni karar mevcut tekil iz adı/kimlikleri için dil başına en çok 13 durum kontrolü verir. Bilinmeyen eski POST hiçbir zaman pending'e çevrilmez; yeni altyazı veya video yüklenmez. Bulunmayan/başarısız iz için platformda inceleme ve onarım gerekir.

Kamuya açmayı yeniden deneme varsayılan olarak kapalıdır. Yalnız özgün kapsam zaten public ise kullanıcı bu yeni önizlemede açıkça seçebilir. Mevcut bütün izler/metadata yeniden doğrulanır, aynı videoya en çok bir yeni PUT yapılabilir; önceki işlem zaten public ise yalnız okuma ile sonuç kaydedilir. Onay tekrarı yeni sayaç/PUT üretmez. Sadece iz kontrolü seçilirse eski public yetkisi otomatik yeniden canlanmaz. Bu karar iptal edilmiş ölçüm okumalarını veya reklam/başka yayın yetkisini açmaz.

Yedi odaklı test geçti: aynı izlerin POST olmadan bulunması, bilinmeyen/eksik izde POST olmaması, özel kapsamın public'e genişlememesi, kamuya açma seçiminin varsayılan kapalı olması, yeni kararın tekil kalması, aktif kira/değişmiş/eski önizleme ve iptal sonrası açık karar. Yeni gerçek arayüz senaryosu mevcut yayın kartından seçim değişince önizlemenin geçersizleşmesini, tek yeni kararı ve aynı özel video kaydını sınar. Son tam CI bekler.

Ayrıca ölçüm kaydı yalnız takvimdeki Yayımlandı etiketiyle başlatılamaz: aynı video/kanal için gerçek kamuya görünürlük gözlemi gerekir. SHA'sı bozulmuş ölçümün eski ders notu genel hafıza seçimi üzerinden doğrulama yolunu atlayamaz; gelecekteki analiz önizlemesine yalnız dosyası doğrulanmış gözlem girer. Ek negatif test geçti. Gerçek hesap veya dış üretim/yayın kullanılmadı.

## Ölçüm önizlemesinin kanıtını ücretli çağrı öncesi tekrar doğrulama
Analiz önizlemesine alınan gözlemlerin dosya kimliği/SHA'sı model kapsamına sabitlenir. Başlatma, gerçek ücretli çağrıdan hemen önce ve yanıt dosyası kaydedilmeden önce tekrar denetlenir. Önizleme sonrası değişen kanıtla ücretli çalışma açılmamasını sınayan yeni test geçti. Toplam yerel 549 Python geçti.

`96e03bd07fd77486877e23ea0dd1df890e090e9c` / [45055414638](https://github.com/meczupsanat/meczup-atolye/actions/runs/45055414638) üzerinde 548 Python ve 17/18 Chromium geçti. Yeni aynı-video kurtarma senaryosu başarılı; ölçüm ekranı beklenen ready/tek-deneme satırını göremedi. Önceki ölçüm kaynağında bu senaryo geçmişti; yeni hata başarılı sayılmaz. Test şartı gevşetilmeden gerçek kart metni, açık/kapalı durum, API durumu, sayfa hataları ve fixture günlüğü başarısızlıkta kaydedilir. Bu günlüğe göre hata çözülecek.

## Son tam doğrulama · eb85825
[https://github.com/meczupsanat/meczup-atolye/actions/runs/45056162586](https://github.com/meczupsanat/meczup-atolye/actions/runs/45056162586) üzerinde **549 Python testi ve 18 gerçek Chromium senaryosu**, gerçek 0.64 kaynaklı sentetik geçiş ve kaynak kontrolleri geçti. Aynı-video kurtarma ve ölçümün kimlik doğrulamalı kanıt indirmesi başarılı. Önceki ölçüm kartı zaman aşımı bu koşuda tekrarlanmadı; kök neden kesinleştirilmedi, ayrıntılı hata tanısı korunur. Canlı hesap/gerçek eser/cihaz kabulü, Android derlemesi ve imza yapılmadı. Kalan kod işleri güncel GEL-023-DURUM.md içinde; ticari kapsam eklenmedi.

## Uzun metin/SRT parçalı çeviri ve sınırlı seçili düzeltme · yeni kaynak

`episode_translation.py`, mevcut `personal_runs`/oda görevi/teslim yolunu kullanır. Yeni görev defteri yoktur. Mevcut bölüm düzenleyicisinin tek seçim alanına uzun çeviri eklenir; yeni ana menü veya büyük ayrı pencere açılmaz. Hedef dil ve kaynak metni/SRT seçilir, açık kaynak aktarımı ve bütün ilk çağrıların toplam üst maliyeti önizlenir. Tek hedef dilde en çok 30 parça; kaynak en çok 256 KB, metin çıktısı en çok 512 KB'dır. Mevcut bölümün süre/SRT kalite sınırları korunur; sığmayan kaynak sessizce kesilmez, çağrı öncesi engellenir.

Her parça kendi kaynak SHA/plan/sözlük/dil/sıra kimliğine, aynı hedef dil sözlüğüne ve iki komşu kaynak bağlamına bağlıdır. Model yalnız aynı sayıda metin döndürür; zaman, sıra, araç veya onay alanı üretemez. SRT zamanlarını ve sıra numaralarını sunucu birleştirir. Şiirde satır, kıta boşluğu ve girintiler sunucuda korunur. UTF-8 sözcük ortasından bayt kesilmez. Türkçe büyük/küçük harf ve iki satıra bölünmüş çok sözcüklü terim eşlemeleri kontrol edilir. Anlam/şiirsel ton/kültürel doğruluk insan incelemesidir, teknik kontrolden otomatik çıkarılmaz.

Her parça mevcut tekil ücretli istek makbuzuyla çalışır. Disk kaydı kesilirse aynı yanıt yerelden tekrar alınır; yeni model çağrısı yapılmaz. Eksik metin veya sözlük ihlali otomatik ücretli düzeltme döngüsü başlatmaz. Yalnız seçilmiş tamamlanmış/hatalı parçalar yeni gösterilen üst maliyet ve açık kararla düzeltilebilir; başarılı diğer parçaların dosyaları ve çağrıları korunur. Parça başına iki ek düzeltme sınırı, eski HMAC/aktif iş/teslim sürümü ve tekrar karar engelleri vardır. Henüz başlamamış ilk parçalar ilk kapsamda sürer; maliyeti düzeltme önizlemesinde ayrı görünür. Süre dolunca yeni model yetkisi kendiliğinden uzamaz. Eserin gerçekleşen/belirsiz ve diğer bekleyen model işleri toplam bütçede hesaba katılır.

Parça kanıtları SHA manifestli ZIP içinde, birleşik SRT/TXT ve taslak kanıtı mevcut ekip tesliminde sunulur. Uzun çeviri tam UTF-8 dosyasıdır; önizleme metniyle kısaltılıp tam çıktı kaybedilmez. Tek insan inceleme kararı mevcut teslim denetimini ve aynı dil çıktısı kararını tek veritabanı işlemi içinde kaydeder. Son inceleme hata verirse iki karar ve Meczup dönüş zinciri de geri alınır. Model veya teknik test kabul oluşturmaz. Gerçekleşmiş yayına/mesaja/reklama/dublaja yetki verilmez.

Çalışma sırasında kaynak, sözlük, hedef slot veya kanıt dosyası değişirse eski dosyayla birleştirme/kabul yapılmaz. İptal ve özel yedekten dönüş mevcut hedef/çalıştırıcı durdurma kurallarını kullanır. Arayüz durumu kısa yanıtla yeniler; kaynak metni ve model prompt'u her durum sorgusunda tekrar taşınmaz. Düzeltme/inceleme notu yazılırken form korunur.

16 odaklı yerel test; gerçek 64 KB üstü/800 satırlık SRT, uzun tam metin dosyası, bütün zamanların korunması, şiir satır/kıta/girintisi, toplam bekleyen bütçe, kaynak paylaşımı, eksik/yanlış model yanıtı, doğru sözlük, disk kesintisinde makbuz, seçili tek yeni çağrı ve aynı kalan diğer dosyalar, iki düzeltme sınırı, iptal, eski/yanlış karar ve atomik insan kabulü/geri alma geçti. Yeni gerçek tarayıcı senaryosu mevcut editörden kapsam/maliyet, ilk çağrılar, seçili tek düzeltme, özgün zamanlarla gerçek dosya indirme ve tek insan kabulünü sınar. Son tam kaynak/Chromium kanıtı CI'da doğrulanacak; gerçek eser veya ücretli model kullanılmadı.

### Çeviri başlatma ve erişilebilir parça seçimi kontrolü
Önizlemeden sonra hedef dil çıktısı başka bir işlemde değişmişse çeviri, yeni hedef/iş kaydı bile açmadan reddedilir. Düzeltme onayından önce değişen gerçek kaynak için ek negatif test geçti. 17 odaklı çeviri testi başarılı; toplam yerel son eski kaynak 565 testten geçti, yeni tam koşu/CI bekler. Parça seçimindeki erişilebilir ad, mevcut alan yardımcısının üstüne yazma davranışına uygun olarak görünür etiketle aynı kaynaktan verilir. Ticari etkisi yok.

## 23 Kasım · Gerçek arayüz hatalarının nedeni ve telefon çeviri kabulü

`b00e6beea15961302b4ba56ac4ba464c10a89a83` / [45065161533](https://github.com/meczupsanat/meczup-atolye/actions/runs/45065161533): 566 Python başarılı, 19 Chromium senaryosundan ikisi başarısızdır. Yeni çeviri listesi `work` değişkenini sorgudan okumadan kullanıyordu; gerçek GET yolu düzeltildi ve HTTP regresyonuna eklendi. Ölçüm kartının ayrıntılı günlüğü ise sunucuda delivered/ready/tek-deneme olmasına rağmen ekranda Planlandı/waiting_public kaldığını kanıtladı. Önceki aralıklı hatanın sadece zaman aşımı olduğu varsayılmadı.

Yayın geçmişi kartları artık aynı açık editörde güncellenir. İlk yayın formu, sonraki taslak alanları, açık kartlar ve kurtarma seçimi korunur. Eski istek yanıtı daha yeni okumanın üstüne yazmaz. İki saniyelik durum sorgusu üçüncü taraf API'si çağırmaz veya büyük medya dosyalarını tekrar SHA için okumaz; yanıt açıkça `source_checked:false` bildirir. Kaynağı doğrulayan önizleme/karar/yayın yolları değişmez. Son bilinen kaynak hatası hafif sorguyla başarılı sayılmaz veya silinmez. Yeni kontrollü tarayıcı senaryosu, ilk waiting_public kartı görülmeden sentetik sağlayıcıyı ilerletmez; aynı editörden çıkmadan delivered/ready'ye geçiş ve sonraki taslak zamanının korunması zorunludur. Test beklentisi azaltılmadı.

Çeviri modeline kaynak dili, kanal üslubu, mevcut kapsamlı yöntem/beceri ve yaratıcı tercih bağlamı görünür önizlemeyle verilir. Durum sorgusu bütün model prompt'larını veya yüzlerce altyazı satırını tekrar taşımaz. Telefon teslimine özgün kaynak SRT/TXT de Kaynak rolüyle bağlanır; kullanıcı hedefle kaynağı karşılaştırabilir. Mevcut bağımsız insan denetimi şartı korunur. Son telefon onayı aynı dosya/sürümdeki dil çıktısını da atomik kabul eder; dil incelemesi arada değişirse eski telefon HMAC'ı reddedilir. İş onaylı/dil çıktısı incelemesiz ayrışması oluşmaz. Sadece eşleştirilmiş telefon üzerinden yeni ücretli model yetkisi açılmaz.

18 çeviri odaklı test ve mevcut telefon/yayın testleriyle 35 odaklı kontrol geçti. Yeni tam Python/19 Chromium kaynağı ayrıca doğrulanacak. Eski başarısız koşular korunur; gerçek hesap, ücretli model ve özgün eser kullanılmadı.

Son yerel kaynak: 568 Python testi başarılı; kaynak/bellek/kişisel kapsam ve değişen JavaScript sözdizimi kontrolleri geçti. İnceleme alanında zaten görünen aynı dosyaların indirme düğmeleri ikinci kez eklenmez. Yeni kaynak için 19 Chromium senaryosu CI'da doğrulanacak. Bu sonuç Android/gerçek cihaz veya yaratıcı kabul değildir.


### 23 Kasım · Dar ekran ve çeviri çağrı sayısı
`f060705` / Actions `45080941409`: 568 Python başarılı, 17/19 Chromium. Ölçüm kartı açık editörde kendiliğinden yenilendi ve taslak korundu. Yeni yayın kaydı katmanındaki uzun kimlik/işlem metinleri dar ekranda sarılır; taşma kırpılarak gizlenmez. Çeviri senaryosunda çağrı sayısı için gerçek parça durumu ve yürütücü olayları hata kanıtına eklendi. Yerel aynı fixture + stdin/HTTP denemesi 10/10 ilk çağrı ve gerçek teslim üretti; tarayıcıdaki farklılık henüz çözülmüş sayılmaz. Yeni koşu bekler.


### 23 Kasım · Tarayıcı beklemesinin kök nedeni
`55cde3b` / [45081644200](https://github.com/meczupsanat/meczup-atolye/actions/runs/45081644200) üzerinde 568 Python geçti. Yayın kartının dar ekranı ve ölçüm kartının aynı editörde yenilenmesi geçti; çeviri testi erken çağrı sayısı assertion'ında durdu. Eklenen tanıda sunucu `running`, ilk parça `running`, kalanlar `pending` ve teslim boştu; test beklemesi bunlar bitmeden dönmüştü. [Playwright 1.56.1 kaynak kodu](https://github.com/microsoft/playwright/blob/v1.56.1/packages/playwright-core/src/server/frames.ts), `waitForFunction` içinde Promise nesnesini doğru kabul eden senkron predicate kontrolünü doğruladı. API'yi asenkron okuyan 11 bekleme, sonucu gerçekten await edip yalnız `true` sonucunda dönen süre sınırlı ortak yardımcıya taşındı. Sohbet, dil paketi, oda hazırlığı, ölçüm ve çeviri senaryolarındaki bütün aynı kullanım düzeltildi. Yanlış→yanlış→doğru, süre aşımı ve HTTP hata yayılımı Node ile sınanır. Beklenen çağrı sayısı veya dosya/kalite kontrolleri azaltılmadı. Yeni tam koşu bekler.


### 23 Kasım · Uzun çeviri ve tarayıcı kanıtı doğrulandı
`668e388c267b9c1d1527e6bcb8e787174294d5f8` / [45082285963](https://github.com/meczupsanat/meczup-atolye/actions/runs/45082285963): **568 Python, 19/19 Chromium**, gerçek 0.64 kaynak geçişi, kaynak/kişisel kapsam ve Node bekleme kontrolleri başarılı. Çeviride gerçek 800 cue, yalnız seçili parçada bir ek çağrı, diğer dosyaların korunması, gerçek dosya indirmesi ve tek atomik insan kabulü doğrulandı. Önceki başarısızlıkların kayıtları korunur.

### 23 Kasım · Bölüm olaylarından yerel organik hazırlık
`episode_promotion.py` ve mevcut bölüm editörü: yeni büyük pencere/görev defteri olmadan kayıtlı yayın kararı için açık, 1–90 gün süreli yerel kapsam. Aynı mevcut `campaigns`, `company_jobs`, denetlenen teslim, paket ve Meczup dönüş zinciri kullanılır. Paket hazır olayı Pazarlama'ya; aynı video/kanal gerçek YouTube public gözlemi Sosyal Medya'ya; aynı bölümün SHA-doğrulanmış hazır ölçümleri Pazarlama'ya yerel kaynak dosyası teslim eder. Yayın başına bu iki olay ve bir ilk planla kapsam üst sınırı hesaplanır; benzersiz olay bağı tekrar ve eşzamanlı döngüde ikinci iş oluşturmaz. Sabit 0/24/72 saat takvim önerisi, hedef diller ve onaylı kaynak çıktıları dosyadadır; gerçek yayın kaydı veya yeni uzman üretimi diye gösterilmez. Model çağrısı, yorum/post/reklam/harcama yetkisi yok. Kaynak/yayın/oda/ölçüm değişirse durur; süre, iptal ve yedek dönüşü korunur. 10 odaklı Python testi geçti. Yeni tam kaynağın 20 Chromium dahil CI sonucu beklenir. Diğer platform olay adaptörleri, bu teslimden onaylı gerçek yayın takvimine geçiş, özgün tanıtım üretimi/topluluk/reklam bağları hâlâ açık; GEL-023 tamamlandı sayılmaz.


Organik olay dosyası **görev girdisidir**: iş Açık kalır, bu kaynak dosyası uzman çıktısı veya kullanıcı kabulü bekleyen teslim olarak kaydedilmez. Böylece yalnız otomatik kaynak toplandığı için kullanıcıya üç ek kabul kararı çıkarılmaz. Uzman üretimi/gerçek yayın takvimine geçiş ayrı açık geliştirmedir; mevcut ücretli çalışma ve yayın sınırları korunur.

Olay durum sorgusu yalnız küçük kapsam özeti ve iş/kanıt bağlarını döndürür; donmuş tam yayın metinleri/bağlamı her iki saniyede tablete tekrar gönderilmez. Gerçek başlangıç ve olay yürütme dosya/paket doğrulamasını korur.


### 23 Kasım · Organik kaynak girdisi ve tam kod kanıtı
Kaynak `571e2e4a37197c6ec84316fa6cd512e4c8d04a38`, ağaç `8895806f875561a14920acc079ae11760c5ffec2`, [45083989447](https://github.com/meczupsanat/meczup-atolye/actions/runs/45083989447): **578 Python / 20 Chromium başarılı**. Gerçek 0.64 kaynaklı sentetik geçiş, kaynak/kişisel kapsam ve JS/Node kontrolleri geçti. Yeni tarayıcı senaryosu pasif önizleme, açık süreli yerel izin, üç gerçek olay girdisi, Açık kalan mevcut oda işleri ve boş uzman teslimleri, aynı editörde korunan taslak, fazladan yayın olmaması, 390 px ve açık durdurmayı sınadı. Aynı kaynağın genel PR kontrolleri de başarılı. Kalan kod ve gerçek erişim/kalite/cihaz kabulü GEL-023-DURUM.md içinde. APK/Android/imza yapılmadı.


### 23 Kasım · Kullanıcı tamamlama talimatı ve tanıtım üretim bağlantısı
Kullanıcı “hepsini bitirmeden durma” dedi. Ticari kapsam dışında mevcut GEL-023 açık kod işleri her küçük adımda yeniden devam izni istenmeden sürdürülür. Bu talimat gerçek harcama/yayın/özel eser aktarımı veya fiziksel kabul yapılmış sayılmaz.

`promotion_production.py`: olaydan açılmış **aynı oda işi** geçici hedef/bağlantı provasıyla kapsam/maliyet önizlemesine alınır; önizleme kalıcı hedef/ikinci görev oluşturmaz. Her seçili dil bir sınırlandırılmış model çağrısı; yapılandırılmış özgün platform metinleri ve deney taslağı gerçek JSON dosyasına dönüşür. Kaynak/sözlük, oda/ajan, dosya, eski metin ve kamuya/ölçüm kanıtları sabittir. Yanlış/eksik dil/platform/bağlantı alanları engellenir. Eski bölüm paketi taslak üretim sırasında değiştirilmez.

İsteğe bağlı 1–90 saniyelik gerçek MP4 aralığı; onaylı hedef dil SRT'si kırpılıp sıfıra kaydırılır, özgün ses korunur, görüntüye altyazı işlenir. Yatay 1280×720 ve dikey 720×1280 dosyalar yerel FFmpeg ile oluşur. Codec/altyazı filtresi/gerçek kaynak ve boş disk ücretli çağrı öncesinde sınanır; yerel ağır iş mevcut kapasite kirasını kullanır. Native işlem sırasında DB yazma kilidi tutulmaz. Tamamlanan kesitler kaynak özetiyle ayrı ayrı kalıcıdır; son kayıt/disk hatasında veya yalnız metin düzeltmesinde tekrar üretilmez. Başarılı dil metinleri tekrar ücretlendirilmez; seçili dile en çok iki ayrı onaylı ek düzeltme ve yeni teslim sürümü vardır.

Mevcut `episode_workflow` ile tek atomik toplu insan incelemesi. Sonrasında aynı metin/MP4/teslim/denetim/sürüm/hak/hesap ve gerçek gelecek saat için tek ayrı yayın kapsamı mevcut `publication` defterine aktarılır. X/Instagram mevcut canlı yürütücülerini, TikTok mevcut gelen kutusu yolunu, YouTube burada açıkça **dosyalı elle teslimi** kullanır. Başka yol desteklenmiş veya kamuya yayın olmuş sayılmaz. Son dosya/metin/hesap/inceleme değişimi dış yayın yürütücüsüne ulaşmadan durur; aynı yayın kararı yeni taslakta da yinelenmez; bekleyen tanıtım kayıtları durdurulabilir.

Sade mevcut bölüm editörü içinde katlanır üretim/düzeltme/yayın alanları; ayrı büyük pencere veya görev defteri yok. Model/üretim izni olay izninden türetilmez. Tam altyazı teknik cue dizileri Pazarlama bağlamına yığılmaz; dosya/sürüm/özet ve cue sayısı, seçili kesitte yalnız gerçek seçili SRT aralığı gösterilir. Uzun 800-cue kaynağın da bağlam boyutu denetlendi.

**Yerel kanıt:** 15 yeni tanıtım üretimi testi, önceki oda/olay kontrolleriyle **34 odaklı kontrol geçti**. Gerçek FFmpeg geometrisi/ses/süre/işlenmiş altyazı, aynı iş/tek inceleme, seçili düzeltmede diğer dil/kesitlerin korunması, kayıt hatasından ücretsiz yerel toparlanma, düşük disk/eksik codec'te sıfır model çağrısı, eşzamanlı DB yazması, eski/güncel yayın kararının kaynak guard'ı ve atomik inceleme sınandı. Yeni tam kaynak ve 21. Chromium senaryosu CI bekler. Gerçek model/hesap/özel eser veya cihaz kabulü yapılmadı. Kalan GEL-023 işleri sürdürülür.


### Tanıtım arayüzü · ilk tam koşu
`6af24c68dfdbbef329e8befbb7fd9bae2f8dd70a` / [45087780072](https://github.com/meczupsanat/meczup-atolye/actions/runs/45087780072): **593 Python başarılı; 20/21 Chromium**. Yeni senaryo gerçek üretilmiş 720×1280 MP4'ü çözüp oynattı; sonraki toplu inceleme geçişinde durdu. Nedeni: başlayan işi listede devre dışı bırakan durum yenilemesi, tüketilmiş önizlemeyle birlikte başarılı başlangıç mesajı/inceleme bağlantısını da siliyordu. Yalnız henüz bekleyen önizleme geçersizleştirilir; başarılı başlangıç bağlantısı korunur. Senaryo ayrıca kabul sonrası gerçekten yeniden çizilen bölüm editörünü bekler. Çağrı, gerçek medya, tek inceleme, takvim ve dar ekran beklentileri azaltılmadı. Yeni tam koşu bekler; diğer açıkları sürdür.


### 23 Kasım · Çeviri kilit yarışı düzeltmesi, Rues Orkestrası, Trend Radarı, Boyalı Kare 2.5D ve Genel Üretim MCP’si
Önceki `24a8431` kaynağındaki [45088506940](https://github.com/meczupsanat/meczup-atolye/actions/runs/45088506940) koşusunda `episode_translation_browser.cjs:57` (`400 !== 200`) hatasının kök nedeni doğrulandı: `personal_runtime.cycle()`, inceleme bekleyen (`awaiting_review`) boş işi sürekli arka plan kilidine alıp ayrı blokta bırakırken eşzamanlı düzeltme önizlemesini reddediyordu. Boş inceleme işleri kilit sahibi yazmadan denetlenecek şekilde düzeltildi ve eşzamanlı regresyon testi eklendi.

Aynı geliştirme turunda kullanıcının 23 Kasım esin kaynakları (RuesCommunity Orkestrası, Cinecode, Otopilot, Hermes Agent, Agents-Radar, Suno Resmî MCP) ve MatePad merkezli düşük bütçe hedefi doğrultusunda [ADR-021](../KARAR_GUNLUGU.md) kaydedildi ve kodlandı:
- `orchestra_ops.py`: 3 kademeli model seçimi (`ucuz/orta/güçlü`) + sınırlı Danışman, `E1–E3 × R1–R3` doğrulama matrisi, ücretsiz kaynaklarda %99 sert freni, bağımsız JSON denetçi (`ONAY`/`DUZELT`, dört komşu kontrolü) ve 5 satırlık özet rapor.
- `source_research.py`, `learning_loop.py`, `work_context.py`: *"Kaynak ne diyor / Benim yorumum"* ayrımıyla dürüst araştırmacı, çoklu kaynaktan onaylı trend/proje önerileri, iş sonrası onaylı beceri gelişim adayları ve SQLite FTS5 karma hafıza araması.
- `cinecode_studio.py`: Gerçek 16-bit PCM WAV ritim ızgarası (`beat_grid`), mevcut boyalı kareler üzerinde sıfır video kredisiyle 2.5D kamera/ışık/atmosfer hareketi, zorunlu **2 kare tarz onayı**, XSS’e karşı güvenli deterministik `film.html`, `.part` atomik FFmpeg MP4 (−14/−16 LUFS) ve 6 soruluk bağımsız görsel jüri.
- `mcp_tools.py` + `backup_archive.py`: OAuth PKCE (belirteçler yalnız bellekte), Suno Resmî MCP (`https://api.suno.com/mcp`) ve genel medya MCP şablonları (Higgsfield vb. için hazır), oda/ajan kapsamı, açık `allow_production` izni, dönen medyanın esere otomatik sürümlü dosya olarak aktarımı ve yedek dönüşünde dış üretim izninin otomatik duraklatılması.

**Tam CI doğrulaması (`8b436ed99117ffc6db4d269d628638c2c0aa2538`, ağaç `ac451aab03cca2026afdd1abf748120d55e9cc5a`):**
- [0.83 GEL-023 validation #45210383136](https://github.com/meczupsanat/meczup-atolye/actions/runs/45210383136) ve [Proje hafizasi ve Python regresyon #45210391253](https://github.com/meczupsanat/meczup-atolye/actions/runs/45210391253): **605/605 Python testi ve 22/22 gerçek Chromium tarayıcı senaryosu başarılı** (`episode_translation_browser.cjs`, `promotion_production_browser.cjs` ve yeni `orchestra_cinecode_browser.cjs` dahil). Gerçek 0.64 kaynaklı sentetik geçiş, JavaScript/Node ve proje belleği/kişisel kapsam kontrolleri geçti.
- Yeni 0.83 Android APK derlemesi/imzası, canlı Suno/YouTube/Instagram/X/TikTok hesap doğrulaması, fiziksel MatePad/telefon kabulü ve gerçek eser yaratıcı kalite kabulü henüz yapılmadı; GEL-023 bütünü kapalı sayılmaz. Ticari kod eklenmedi.


### 23 Kasım · Kalan tüm kod maddeleri ve mimari önerilerin tamamlanması (`61db57c`, ADR-022)
Kullanıcının *"kalan ne varsa yap, kendi önerilerini de kodlayabilirsin"* talimatıyla kalan tüm kişisel kod başlıkları tamamlandı:
- `model_usage.py`: Canlı Gemini çağrıları öncesi `orchestra_free_limits` %99 sert freni `reserve()` içine atomik bağlandı.
- `cinecode_studio.py` + `episode-studio.js`: Mevcut boyalı karelerle **Flow MP4/WebM kliplerini** aynı atomik `.part` −14/−16 LUFS FFmpeg kurgusunda birleştiren hibrit sahne düzenleme (`update_scenes`, sürüm artırma ve 2 kare onayını sıfırlama), MatePad WebView içinde anında çalışan yalıtılmış `<iframe sandbox="allow-scripts">` 2.5D oynatıcı ve 6 soruluk görsel jüri formu eklendi.
- `youtube_test.py` + `youtube_extras.py`: Ön yüklemeli zamanlı yayın (`publishAt`), küçük resim (`<= 2 MB` JPEG/PNG) + yineleme korumalı oynatma listesi (`playlistItems`), başarısız tek dil altyazısının yeni incelenmiş SRT ile onarımı ve kesinti/yedek sonrası ölçümün kalan dönemlerden sürdürülmesi eklendi.
- `growth_studio.py` + `episode_promotion.py` + `promotion_production.py` + `personal_runtime.py` + `backup_archive.py`: Çapraz eser seri bağlantısı ve SHA-doğrulanmış seri öğrenmesi (`Performans Analisti` bağlamına bağlı), X ve Instagram canlı olay adaptörleri, YouTube Shorts özel yükleme yolu, eksik veriyi sıfır saymayan çoklu platform ölçümleri, onaylı topluluk yanıt taslakları (otomatik göndermez) ve harcamasız bütçe tavanlı reklam planı (yedek dönüşünde duraklatılır) eklendi.
- `tablet/app/src/main/res/xml/network_security_config.xml` + `AndroidManifest.xml`: Açık HTTP yalnız `127.0.0.1` ve `localhost` ile sınırlandırıldı.

**Üçlü tam CI doğrulaması (`61db57c6a212da8acdde2ecd7c2c627fe4681ef7`):**
- [0.83 GEL-023 validation #45218519387](https://github.com/meczupsanat/meczup-atolye/actions/runs/45218519387): **610/610 Python testi ve 22/22 gerçek Chromium senaryosu başarılı** (dahili 2.5D `iframe` oynatıcı ve seri/ölçüm arayüzü dahil), gerçek 0.64 geçişi ve JS/Node/bellek kontrolleri geçti.
- [Proje hafizasi ve Python regresyon #45218537319](https://github.com/meczupsanat/meczup-atolye/actions/runs/45218537319): **610/610 Python ve bellek/sır koruması başarılı.**
- [0.83 imzasız Android APK derlemesi #45217160875](https://github.com/meczupsanat/meczup-atolye/actions/runs/45217160875) (`7afdb66`, `tablet/sunucu` ve `tablet/app` ağacı `61db57c` ile birebir aynı): Gradle 8.9 + Chaquopy 3.12 + `network_security_config.xml` + `zipalign` başarılı (`meczup-unsigned-build` çıktısı).
- **Kalan kabul sınırı:** İmzalama, fiziksel MatePad/telefon kurulumu, canlı hesaplar ve gerçek eser yaratıcı kalitesi en son toplu oturumda sınanacak. Ticari kod yok.
