# Meczup Atölye — v55 üzerine kapsam ve doğrulama raporu

İnceleme tarihi: **14 Kasım 2026**. Taban: `main`, `2725c96293a5f14033eadcdcb2a39a419f7fe629`.
İnceleme dalı: [`codex/v55-uretim-guvencesi`](https://github.com/meczupsanat/meczup-atolye/tree/codex/v55-uretim-guvencesi).

Bu teslim, mevcut İş Akışı yamasını kayda alır; ücretli çıktının kaybolması, Eşik'in sonuç yükleme bağlantısı ve Lyria'da aynı isteğin iki üretime dönüşmesi sorunlarını düzeltir. Finans ve proaktif içerik için yeni otomatik akış geliştirilmedi. İlk takip sürümü, karar gereği Atölye açıkken yerel sunucuda çalışacak; kalıcı uygulama içi kartlar kullanacak.

## Kanıtın sınırı

- **Çalışıyor:** belirtilen yerel işlem sonucu veritabanına/dosyaya kaydediliyor ve ilgili sonraki adıma aktarılıyor; aşağıdaki testlerle doğrulanıyor.
- **Kısmen var:** işin bazı parçaları var, zincir veya otomasyon tamamlanmamış.
- **Eksik:** istenen davranışın kodu/bağlantısı yok.
- **Doğrulama gerekiyor:** kod var; cihaz, gerçek hesap, sağlayıcı erişimi veya çıktı kalitesi bu ortamda doğrulanmadı.
- **İleriye bırakıldı:** proje kararı gereği bu teslimde uygulanmıyor.

**46 Python testi** ve Chromium kontrolleri geçti. Testler yerel eser/ses/video temsilleri ve taklit sağlayıcılarla çalıştı. Gerçek emir, ücretli model çağrısı, yayın veya özel eser aktarımı yapılmadı. MP4 uzantılı test dosyaları gerçek video üretimi ya da oynatma kalitesi kanıtı değildir.

Kullanıcının v44 cihaz deneyimleri ile v55 APK derleme/imza eşleşmesi bildirimi önceki doğrulama bilgisi olarak kabul edildi; burada APK sertifikası veya MatePad davranışı yeniden ölçülmedi. Eski v53 tasarım önizlemesi güncel uygulamanın kanıtı sayılmadı.

## Bu teslimde düzelen kullanıcı akışları

| Sorun ve kullanıcı etkisi | Yeni davranış | Kanıt |
| --- | --- | --- |
| Kurgu işlemi sonuç beklerken üretim ekranından video yüklemek tüm işi teslim etmeye çalışıyor; altyazı bitmediği için yükleme reddediliyordu. | Kullanıcı sonuç bekleyen işlemi seçer. Video kaydedilir, yalnız Kurgu tamamlanır; altyazı ve son teslim ayrı kalır. | `test_generation_safety.test_esik_uploaded_edit_completes_only_selected_operation_then_retries_subtitles`; Chromium üretim formu |
| Yükleme sırasında görev durumu değişirse kabul edilen üretim dosyası kayıt/bağlantı hatasıyla silinebiliyordu. | Dosya ve maliyet kaydı işlem bağlantısından önce saklanır. Kart bekleyen bağlantıyı gösterir; yerel kurtarma yeni üretim yapmaz. | Aynı test modülünde `test_uploaded_result_survives_attachment_failure_and_recovers_locally`, `test_upload_database_failure_keeps_file_and_blocks_incomplete_backup` |
| Lyria üretimi sırasında Müzisyen erişimi kapatılırsa ücret kaydı kalıyor, ses kaydedilmiyordu. | Ses ilk eserde korunur; oda dosyalaması bekler. Eser ve Yönetim ekranından yerel kurtarma yapılır. | `test_music_room_closed_during_generation_keeps_result_and_charge` |
| Aynı Lyria HTTP isteği tekrar gelirse iki üretim ve iki kullanım oluşuyordu. | Kalıcı istek kimliği ve onay kaydıyla aynı istek mevcut durumu/çıktıyı döndürür. Belirsiz sonuç otomatik tekrarlanmaz. | `test_music_preview_consent_fingerprint_and_replay`, `test_concurrent_music_replay_does_not_generate_twice`, `test_ambiguous_music_outcome_is_not_automatically_retried` |
| Hazır dosya veritabanına kayıtlanamamışsa ZIP onu sessizce atlayabilirdi. | Dosya korunur; açılışta veya kullanıcı eylemiyle kayıt kurtarılır. Kurtarma tamamlanmadan eksik ZIP üretilmez. | `test_music_local_failure_recovery_backup_and_restart_never_reproduce` ve üretim sonucu yedek testi |

Uygulama ayrıntıları: [üretim sonucu yaşam döngüsü](../tablet/sunucu/production_results.py), [Lyria istekleri](../tablet/sunucu/music_generation.py), [HTTP bağlantısı](../tablet/sunucu/atolye.py), [kullanım/doğrulama kılavuzu](../tablet/URETIM_DOGRULAMA.md).

## Genel durum

| Başlık | Durum | Gerçek davranış, eksik ve dayanak |
| --- | --- | --- |
| Eser, oda ve ajan erişimi | Çalışıyor | `workspace_tools.project/scope`, eser kimliği ve oda seçimini doğrular; görev ve dosya işlemleri esere bağlanır. Yeni HTTP testleri farklı eser/işlem hedefini reddeder. |
| Görev → teslim → denetim → onay → devir | Çalışıyor | `company_ops`, `delivery_review`: teslim sürümü, kaynak ebeveyn sürümü ve dosya özeti saklanır. Ölçütlü teslim denetimden geçmeden onaylanamaz. İki Eşik testi doğru dosyayı sonraki odaya aktarır. |
| İşlem bazında hata ve yeniden deneme | Çalışıyor | `workflow_operations`, `test_workflow_operations`: hata adı/nedeni/son çıktı, denemeye özel onay, sıra, eşzamanlılık ve ZIP korunması. Dış araçların çalıştırılması elle, yerel deneme otomatik. |
| Tek talimattan uzmanların işi kendiliğinden yürütmesi | Kısmen var | `atolye.new_task/process/worker` ajan metin görevlerini yürütür. `company_ops.make_job` ise ayrı ekip kaydı açar; bu kaydı ajana otomatik çalıştıran köprü yok. Sohbetten teslim kaydı/dosyalama kullanıcıyla ilerler. |
| Tüm ajanların görev alması | Çalışıyor | `test_work_reporting.test_registered_roles_all_run_through_demo_worker` kayıtlı rolleri yerel işçiden geçirir. Bu, gerçek uzmanlık kalitesini veya dosya analizi yapıldığını kanıtlamaz. |
| Onaylı yöntemler ve uzman kalitesi | Kısmen var | `agent_evaluation` örnek, sürüm, değerlendirme ve puan kaydeder. Sabit gerçek eser örnekleriyle uzman bazında kalite kabul seti ve otomatik yöntem terfisi tamamlanmış değil. |
| Dosyalar ve oda klasörleri | Kısmen var | `room_files`: veri kökünde `Odalar/Oda/Ajan veya Oda ortak/Kaynaklar-Taslaklar-Teslimler-Yöntemler`; kalıcı asıl dosya `eser-dosyalari/kimlik`. Üretim sonuçları klasörlenir. Tüm ajan görev çıktılarının otomatik eser/teslim dosyasına dönüşmesi yok. |
| Dosyanın eser, görev ve sürüm izi | Kısmen var | Eser `assets.work`, teslim `company_deliveries`, işlem ve üretim sonucu tablolarında ilişki var. Genel dosya listesinde bütün bağlantıların tek görünümü ve çok dosyalı teslim paketi henüz yok. |
| Hafızanın sonraki işe bağlam olması | Çalışıyor | `workspace_tools.chat_context/save_turn`: tercih, yöntem, seçili kesit ve sohbet geçmişi; önizleme imzası bağlama bağlı. `test_capability_records.test_private_context_must_match_preview_before_model_call` değişmiş bağlamı reddeder ve referansları kaydeder. |
| Tüm dosya türlerini analiz etme | Kısmen var | Sohbet kesiti `.txt/.md/.csv/.srt/.vtt` ile sınırlı; en çok üç dosya ve dosya başına 12 KB kesit. Ses/video, PDF ve DOCX'in içerik olarak incelendiği varsayılamaz. Kaynak: `workspace_tools.chat_context`. |
| Dışarıya veri gönderme seçimi | Kısmen var | Sohbet önizlemesi, Lyria üretim onayı ve model denetim önizlemesi var. Her yeni otomatik iş için ayrıca gönderim kapsamı/onay tanımlanmalı; bağlam seçimi bir genel otomasyon izni sayılmıyor. |
| Gemini model kataloğu ve API bütçesi | Çalışıyor | `test_gemini_catalog`, `test_model_usage`: erişilen modeller, fiyatı kayıtlı model seçimi, rezervasyon, kesinti ve belirsiz kullanım teyidi. Gerçek anahtar ve hesap kotası ayrıca doğrulanmalı. |
| Google Flow görsel/video üretimi | Kısmen var | `production`: alternatif seçenek, desteklenen tarife, kredi veya görsel kotası, seçim onayı ve sonuç kaydı var. Çalıştırma dışarıda elle; sağlayıcı iş kimliği ve API'den sonuç/kredi mutabakatı yok. |
| Lyria ses taslağı | Doğrulama gerekiyor | İstek, maliyet önizlemesi, açık gönderim onayı, MP3 kaydı ve yerel kurtarma taklit sağlayıcıyla doğrulandı. Gerçek model erişimi, yanıt sözleşmesi ve üretim kalitesi canlı hesapta sınanmadı. |
| Suno | Kısmen var | `musicDraftControls` yalnız brief indirir. Suno'da üretim, dinleme ve revizyonun otomatik API zinciri yok. |
| Üretim maliyetleri | Kısmen var | Gemini USD bütçesi, Flow kredisi ve görsel kotası ayrı tutulur; bu teslim Lyria tek istek önizlemesini ekler. Hesaba özgü gerçek tarife/indirim/kota sorgusu yok; son incelemede ücretli sohbet/öneri ve ajan görevi için ortak istek kaydı eklendi. Metin çağrısının maliyeti önizlemede bilinmiyor olarak gösterilir. |
| Yayın takvimi ve yayın onayı | Çalışıyor | `workspace_tools.publication_action/advance_publications`, geçmiş ve belirsiz durum kaydı; `test_model_usage` geçmiş yayın saatinde yeni onay ister, `test_tablet_lifecycle` belirsiz gönderiyi yeniden yollamaz. Üretim onayı yayın onayı değildir. |
| Gerçek platform teslimi | Doğrulama gerekiyor | `social_posts`, `youtube_test`, `x_media`: YouTube özel yükleme, Instagram Reels, TikTok gelen kutusu taslağı ve X kod yolları var. Bu teslim gerçek hesap bağlantısı, yetki ve yayın doğrulaması yapmadı. |
| Yayından öğrenme | Kısmen var | `work_reporting`: bağlı YouTube kanalından ölçüm ve isteğe bağlı günlük takip; ölçüm kaydı aynı dönem için güncellenir. Sonucun otomatik kampanya/içerik önerisine dönüşmesi eksik. `test_work_reporting`. |
| Google raporları ve Gmail | Kısmen var | `google_reports`: Search Console, Ads, AdSense ve en çok beş Gmail ileti önizlemesi sorgulanır. Uygun OAuth kapsamı kullanıcıdan gelir; sonuç metni sohbet taslağına taşınabilir. Ortak sürekli rapor kaydı, otomatik yorum ve e-posta gönderimi yok. |
| Proaktif fırsat önerileri | Kısmen var | `opportunities`: kaynak, tarih, son tarih, not, arşiv ve `(başlık,url)` güncellemesi var. `test_capability_records` kaydı doğrular. Proje/sorumlu oda/öneri taslağı/göreve çevir bağlantısı ve düzenli fırsat tarayıcıları eksik. |
| Takvim, özel gün ve yıldönümü içerikleri | Eksik | Yayın tekrarları var; özel olay takvimi → önceden içerik önerisi → görev/taslak zinciri yok. |
| Kaynak tarama ve bildirim | Kısmen var | `research_worker` açıkça etkinleştirilen Fed kaynağını yaklaşık 30 dakikada tarar; `feed_watch` son on kaydı ve hatayı saklar. Kalıcı tekil olay/bildirim arşivi yok. `test_fed_snapshot_survives_source_error` hata durumunda son verinin korunduğunu gösterir. |
| Genel görev listesinde tamamlanan ajan adımları | Eksik | `/api/atolye` görev listesi `steps` döndürmüyor; `task_details` ve odaklanmış görev kartı döndürüyor. Kullanıcı liste kartında tamamlanan adım ayrıntılarını göremiyor. |
| Telefonda ajan görevi ve yayın onayı | Doğrulama gerekiyor | `PhoneHandler` ve telefon sekmeleri var. Kullanıcının önceki cihaz denemesi olumlu; yeni değişikliklerle MatePad/telefon kontrolü bekliyor. |
| Telefonda ekip teslimi onayı | Eksik | `PhoneHandler` ve `workspace_access` ekip uçlarını açmıyor. Ekip denetim/teslim onayı ana cihazdan yapılıyor. Ajan görevi onayı bu onayın yerine geçmiyor. |
| Claude, GPT, MCP ve mağaza dağıtımı | İleriye bırakıldı | Google ile ilerleme kararı korunuyor. MCP bağlayıcısı, başka model sağlayıcısı veya mağaza paketi eklenmedi. |

## Oda ve ajan zincirleri

Ortak temel: kayıtlı tüm roller metin görevi alabilir; eser/oda/ajan sohbetinde seçili metin, hafıza ve önceki konuşmayı kullanabilir. Ekip teslimini kullanıcı veya kayda geçirilen bağımsız denetçi değerlendirir. Denetçinin farklı adı olması gerçek uzman bağımsızlığına dair otomatik kimlik doğrulaması değildir. Aşağıdaki zincirlerin bütünü henüz otomatik değildir.

| Oda ve mevcut uzmanlıklar | Kullanılan girdi → kayıtlı çıktı → denetim/devir | Durum ve eksik |
| --- | --- | --- |
| Yazı: Şair, Yazar, Editör, Redaktör, Mizanpajcı, Kitap Yayıncısı | Metin kesiti ve tercih → sohbet/taslak, sürümlü ekip teslimi → kaynak/alinti kontrolleri, kullanıcı onayı → seçili oda | Kısmen var. DOCX/PDF mizanpajı, otomatik kitap paketi ve ödül/çağrı taraması yok. |
| Müzik: Müzisyen, Aranjör, Ses Prodüktörü, Müzik Yayıncısı | Güfte/brief/hafıza → metin önerisi, Suno briefi veya Lyria MP3 → kullanıcı dinleme/denetimi → onaylı ses sürümü Kurgu'ya | Kısmen var. Ajanın ses dosyasını dinleyerek analiz etmesi, otomatik miks ve dağıtım yok. Eşik devri yerel testli. |
| Görsel ve Kurgu: Ressam, Görsel Yönetmen, Video Kurgucusu | Onaylı kaynak sürümü, brief → Flow teklifi, elle üretilen dosya ve işlem çıktıları → denetim/onay → yayın hazırlığı | Kısmen var. Dosya/işlem/devir zinciri testli; gerçek render, altyazı oluşturma ve medya senkronu dış araca bağlı. |
| Tasarı: Proje Yürütücüsü, Araştırmacı | Talimat, Crossref bibliyografyası, kaynak kesitleri → plan/kaynak teslimi → bağımsız denetim → Redaktör/Kurgu | Kısmen var. Tam kaynak metni, otomatik kaynak doğrulama ve uçtan uca araştırma çalıştırıcısı yok. |
| Analiz: Performans Analisti, Gündem Editörü, Fırsat Takipçisi | YouTube ölçümleri veya seçili rapor satırı → yorum/metin ve ölçüm kaydı → kullanıcı → sonraki öneri elle | Kısmen var. Karşılaştırmalı kalite testi, kanal dışı trend bağlayıcıları ve otomatik öğrenme döngüsü eksik. |
| Sosyal Medya: Yayıncı, Koordinatör, YouTube, Instagram, TikTok, X | Onaylı teslim → metin/takvim taslağı → ayrı yayın onayı → durum/geçmiş | Kısmen var. Gerçek hesap testleri ve yorum ayıklama/yanıt döngüsü bekliyor. |
| Reklam ve Pazarlama: Strateji, SEO/GEO, ASO, Bütçe, AdSense, Tanıtım uzmanları | Rapor/brief → kampanya, bütçe ve sonuç kayıtları → bütçe/onay kararı → uygulama elle | Kısmen var. Sürekli fırsat taraması ve otomatik rapor-kampanya eşleşmesi yok. `marketing`, `google_reports`. |
| İş Birlikleri: Gelen Kutusu, İş Birliği, Sponsorluk sorumluları | İzinle seçilmiş Gmail önizlemesi veya kaynak → mesaj taslağı/ekip görevi → kullanıcı kararı | Kısmen var. Otomatik kişi/kurum keşfi, CRM zinciri ve mesaj gönderimi yok. |
| Finans: Makro Analist, Strateji Araştırmacısı | Fed duyurusu, CSV ve Coinbase fiyatı → metin değerlendirmesi, test sonucu, sanal portföy → kullanıcı | Kısmen var. Mikro/temel analiz veri modelleri, strateji sürümleri ve broker bağlantısı yok. |
| Muhasebe: Bütçe Takipçisi | Üretim/kampanya/model kayıtları ve isteğe bağlı belge → gelir/gider/ödeme/tahsilat/CSV → kullanıcı teyidi | Kısmen var. Banka hesap hareketi, otomatik belge eşleşmesi, çift kayıt/işlem mutabakatı yok. `work_reporting`. |

## Finans kapsamı ve erişilebilir ilk dilim

**Kısmen var:** CSV geriye dönük test iki hareketli ortalama, sonraki bar açılışı, tek maliyet girdisi, azami düşüş ve isteğe bağlı %30 doğrulama bölümü kullanır. Ayrı fiyat kayması, pozisyon boyutlandırma kuralı, farklı piyasa dönemi etiketleri ve sürümlü strateji deposu yok. Sonuç SQLite'a kaydolur; yeni finans kayıt testi bunu yeniden okur.

**Kısmen var:** sanal portföy Coinbase Exchange'in USD paritelerinden anlık fiyat alır. Güncellik, bakiye ve adet kontrolü ile yerel işlem kimliği vardır. Bu bir broker deneme hesabı değildir; gerçek borsaya emir göndermez. Aynı kimlik farklı işlem içeriğiyle gönderildiğinde içerik eşleşmesi ayrıca kontrol edilmiyor; gerçek emir bileşenine taşınmadan düzeltilmeli.

| Piyasa/veri | İlk kullanım ve bağımlılık | Durum |
| --- | --- | --- |
| ABD makro | Mevcut Fed resmî RSS ile duyuru kaydı. Sonraki dilimde olay arşivi, ilgili varlıklar ve kaynaklı senaryo kartı. Duyuru özeti otomatik yatırım tavsiyesi sayılmayacak. | Kısmen var |
| Kripto/USD | Mevcut Coinbase fiyat yolu ve yerel sanal portföy; ilk veri adaptörü olarak korunacak. İzleme listesi, çoklu zaman dilimi OHLCV ve protokol/token verisi ayrı işler. | Kısmen var |
| Türkiye makro, döviz, faiz | TCMB resmî açıklamaları ve EVDS aday kaynak. EVDS hesabı/API anahtarı, seri kimlikleri ve güncel servis sözleşmesi doğrulanmadan aktif bağlantı sayılmaz. | Eksik |
| ECB ve Avrupa makro | Resmî RSS aday kaynak; mevcut kodda adaptör yok. | Eksik |
| BIST ve yabancı hisseler | Kullanıcının CSV'siyle offline test mümkün; lisanslı/güncel fiyat, finansal tablo ve kurumsal açıklama bağlayıcıları seçilmemiş. KAP ve SEC birincil kaynak adaylarıdır. | Kısmen var |
| Değerli metaller, diğer döviz ve faiz verileri | Sağlayıcı, gecikme, lisans ve seri kapsamı doğrulanmalı; hazır adaptör yok. | Eksik |
| TradingView / Investing | Atölye'de adaptör yok. TradingView alarm alımı ve broker emir yürütme ayrı entegrasyonlar olacak. Investing erişim biçimi/sağlayıcı sözleşmesi ayrıca seçilmeli. | Eksik |
| Pine Script, strateji sürümleri ve sağlayıcı deneme hesabı | Kod/sürüm kaydı, gerçekçi test motoru ve hesap mutabakatından sonra. Mevcut yerel simülasyon sağlayıcı deneme hesabı olarak gösterilmeyecek. | Eksik |
| Canlı robot ve kesintisiz servis | Ayrı yürütücü, strateji sürümü onayı, pozisyon/günlük kayıp sınırı, veri bayatlamasında durma, tek emir kimliği, acil durdurma ve broker mutabakatı olmadan etkinleştirilmeyecek. | İleriye bırakıldı |

Bir webhook gelmediğinde Atölye yalnız kendi logundan o alarmın hiç oluşmadığını anlayamaz. Sonraki tasarım alınan alarm kimliğini, son teslim zamanını ve beklenen kaynak durumunu izleyecek; TradingView alarm günlüğüyle kontrol adımı sunacak. Resmî belge üç saniyelik yanıt sınırını ve teslimatın bazen başarısız olabileceğini bildiriyor. Yeniden gönderimler tekilleştirilecek. [TradingView](https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/) · [yeniden gönderim](https://www.tradingview.com/support/solutions/43000735201/)

## Proaktif içerik ve veri sınırları

- **Eksik:** trend/takvim olayı → Meczup'a uygun öneri → görev → başlık/metin/görsel brief → onay zinciri. Mevcut fırsat arşivinden tek işlemle görev açma yok.
- **Eksik:** odaların takip kaynakları, tetikleme koşulları, bildirim eşiği, sorumlu oda ve son tarih hatırlatmaları. Aynı gelişmenin farklı başlıklarla tekrar bildirilmesini önleyen ortak kaynak kimliği yok.
- **Kısmen var:** YouTube'un bağlı kanala ait performans ölçümleri. **Eksik:** YouTube trend bağlayıcısı. `mostPopular` müzik, film ve oyun listeleriyle sınırlı; genel Türkiye, edebiyat veya Reels trendi gibi sunulmayacak. [YouTube resmî kapsamı](https://developers.google.com/youtube/data/guides/implementation/videos)
- **Doğrulama gerekiyor:** Instagram keşif/etiket erişiminin hesap, API çeşidi ve uygulama izinlerine bağlı kapsamı. Bu incelemede Meta'nın [resmî etiket belgesine](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/hashtag-search) erişim 429 verdi; kesin güncel kota doğrulanmış sayılmadı. Kodda genel trend/etiket tarayıcısı yok.
- İlk proaktif içerik dilimi için kullanıcı tarafından girilmiş özel gün/takvim verisi seçilecek; kaynak, tarih, Meczup'a uygunluk gerekçesi, proje ve sorumlu oda kalıcı kartta tutulacak. Bu teslim yalnız bağımlılığı ve önceliği kaydeder.

## Kullanıcı etkisine göre kalan sıra

| Öncelik | Eksik ve kullanıcıya etkisi | Dayanak ve sonraki bağımlılık |
| --- | --- | --- |
| Giderildi | Son incelemede ücretli sohbet/öneri/görev tekrarları ve iki işçinin aynı görevi alması engellendi. Maliyet hesaplanamayan metin çağrıları bunu açıkça gösterir. | `paid_requests`, `atolye.worker`, `test_final_review`; aynı kimlikte aynı sonuç, farklı içerikte ret, belirsizde otomatik tekrar yok. |
| P1 | Gerçek sağlayıcı sonucu ve harcama mutabakatı yok; kullanıcı tahmin ile gerçekleşeni elle karşılaştırıyor. | `production`, `model_usage`; hesap erişimi ve sağlayıcı iş/harcama API'si doğrulaması. |
| P2 | Ekip görevi ajanın yürüttüğü işe otomatik bağlanmıyor; kullanıcı sonraki adımı tekrar tarif ediyor. | `company_ops.make_job` ile `atolye.worker` ayrı; kapsamlı bağlam/gönderim ve maliyet onayları korunarak köprü kurulmalı. |
| P2 | Genel görev listesi tamamlanan ajan adımlarını göstermiyor; telefonda ekip teslimi onayı yok. | `Handler.do_GET('/api/atolye')`, `task_details`, `workspace_access`, `PhoneHandler`; salt okunur özet ve sürüme bağlı ayrı ekip onay yüzeyi. |
| P2 | Fed son durum listesi kalıcı gelişme arşivi ve analiz kartı üretmiyor; kullanıcı gelişmenin önemini elle ayıklıyor. | `feed_watch`, `research_worker`; tekil olay kimliği, yayın tarihi/son başarılı çekim ayrımı, kalıcı bildirim ve onaylı analiz işi. |
| P2 | Fırsat kaydı göreve/taslağa dönüşmüyor; düzenli içerik fırsatları kaçabiliyor. | `opportunities.change`, `showOpportunities`; ortak olay kartı, oda/proje ilişkilendirme ve görev açma. |
| P2 | Daha ucuz Flow alternatifi süre/adet/sağlayıcıyla filtreleniyor; çözünürlük ve kalite eşdeğerliği otomatik denetlenmiyor. | `productionCard`; seçeneklerin hangi kalite koşuluyla daha uygun olduğu ayrıca gösterilmeli. |
| P3 | Finans araştırması veri sağlayıcıları, temel analiz, strateji sürümleri, fiyat kayması ve deneme hesabı entegrasyonu eksik. | `paper_portfolio`, `workspace_tools.backtest`; makro olay kaydı → veri katmanı → senaryo → sürümlü test → sağlayıcı deneme hesabı sırası. |
| P3 | Kaynak/çıktı dosyalarının tüm görev/teslim bağları ve otomatik ajan dosyalaması tek yerde görünmüyor. | `assets`, `company_deliveries`, `room_files`, işlem/üretim tabloları; ortak ilişki görünümü. |
| P3 | Tek klasörle her işletim sisteminde çalışacak masaüstü paketi yok; bağımlılık kurulumu kullanıcıya kalıyor. | Başlatıcılar Python ister; taşınabilir çalışma verisiyle uygulama dağıtımı ayrı paketlenmeli. |

Bu sıra önce çıktı kaybını ve mükerrer üretimi giderir. Ardından Eşik bağlantıları, finans olay kartı ve içerik fırsat kartı gelir. Canlı al-sat veya yeni model sağlayıcısı bu sırayı öne geçirmez.

## Cihazlar, taşıma ve paylaşım

| Hedef | Gerçek mevcut yol | Durum ve kontrol |
| --- | --- | --- |
| Android tablet | Chaquopy ile Python sunucusu ve WebView; APK kılavuzu kişisel ChatGPT Kitaplığı bağlantısı veriyor. | Doğrulama gerekiyor. Bu dal için kod 56 / `0.56-test.1` imzasız release APK derlendi. v55 üzerine kurulumdan önce mevcut anahtarla ayrıca imzalanmalı; cihaz testi bekliyor. |
| MatePad yerleşimi | Oda haritası, kayar Bugün/Ayarlar, alttaki konuş/İş Akışı/Notlar kodda var. | Doğrulama gerekiyor. Yatay ekran, taşınan düğmeler, klavye, dosya seçici ve arka plan davranışı cihazda sınanmalı. |
| Windows, macOS, Linux | Kaynak ZIP'i ve Python 3.10+ ile `tablet/baslat.cmd` veya `sh tablet/baslat.sh`. | Kısmen var. Hazır EXE/DMG veya Python içeren paket yok; bu ortamda üç işletim sistemi testi yapılmadı. |
| Android/iPhone/HarmonyOS telefon | Aynı ağda eşleştirilmiş tarayıcı paneli; ayrı telefon APK'sı yok. | Doğrulama gerekiyor. Gerçek tarayıcı, yeni eşleştirme ve oturum iptali kontrolü bekliyor. |
| iPadOS | Başka ana cihazdaki Atölye'ye tarayıcı paneliyle erişim; yerel sunucu paketi yok. | Kısmen var; Safari cihaz testi gerekiyor. |
| HarmonyOS ana cihaz | Android APK destekleyen cihazda APK uyumluluk denemesi; diğerlerinde başka ana cihaza tarayıcı paneli. | Doğrulama gerekiyor; yerel HarmonyOS paketi yok. |
| Farklı ağdan erişim / 24 saat servis | Ayrıca güvenli uzak erişim ve barındırma gerekiyor. | İleriye bırakıldı; ilk bildirim dilimi Atölye açıkken çalışacak. |
| Mağaza dağıtımı | Hazır mağaza yayını yok. | İleriye bırakıldı. |

**Kişisel yedek:** uygulamanın ZIP'i veritabanını ve kayıtlı dosyaları taşır; eserler, sohbetler ve onay metinleri içerir. Telefon eşleştirmesi temizlenir, hesap belirteç dosyaları dışarıda kalır. Yeni tablolar da taşınır; eski yedek ilk açılışta eklemeli şemayla açılır. `test_backup_archive`, `test_workflow_operations` ve yeni üretim kurtarma testleri dayanak.

**Paylaşılabilir kaynak:** yalnız GitHub commit ağacından ZIP alınmalı. Kişisel yedek, çalışma klasörü veya `veri`/`sunucu/Meczup` dizini kaynak paketine eklenmemeli. `.gitignore` bilinen veri dizinlerini, veritabanlarını, hesap ortam dosyalarını ve imza dosyalarını dışlar. Bu teslim GitHub'a yalnız açıkça seçilen kaynak/test/kılavuz dosyalarını gönderdi. Geliştirici için Python, başlatıcılar ve Android derleme bağımlılıkları kılavuzlarda bulunur.

**Kurulum paketi:** kaynak ZIP'i APK değildir. Mevcut APK bağlantısının farklı hesaplardan erişimi ayrıca kontrol edilmeli. Son incelemede tam JDK 17, Gradle 8.9 ve Android SDK 35 kurularak imzasız release derlendi. Paket kimliği ve sürümü `aapt`, imzasızlığı `apksigner` ile kontrol edildi. Kullanıcının kararıyla imzalama ayrı yapılacak; sertifika eşleşmesi burada doğrulanmadı. [Cihaz sırası](../tablet/DOGRULAMA.md) ve [kurulum kılavuzları](atolye/README.md) izlenmeli.

## Yeniden üretilebilir test komutları

Bu dalda değişen dosyalar:

| Grup | Dosyalar |
| --- | --- |
| Sunucu | `tablet/sunucu/atolye.py`, `company_ops.py`, `workflow_operations.py`, `music_generation.py`, `production.py`, `production_results.py`, `yedekle.py`, `paid_requests.py`, `durable_files.py` |
| Arayüz | `tablet/sunucu/web/calisma.js`, `atolye.js`, `index.html` |
| Test | `tablet/test/test_workflow_operations.py`, `test_generation_safety.py`, `test_capability_records.py`, `test_production.py`, `test_final_review.py`, `workflow_operations_browser.cjs` |
| Kılavuz ve rapor | `README.md`, `KARARLAR.md`, `docs/DURUM_RAPORU.md`, `tablet/OKU.md`, `tablet/DOGRULAMA.md`, `tablet/IS_AKISI.md`, `tablet/URETIM_DOGRULAMA.md`, `tablet/MATEPAD_TEST.md` |
| Kaynak paketinden kişisel veri dışlama | `.gitignore` |
| Android test paketi | `tablet/app/build.gradle`, `tablet/imzala_test_apk.sh` |

`tablet` klasöründe:

```sh
python -m unittest discover -s test -v
node test/workflow_operations_browser.cjs
```

İkinci komut Playwright ve Chromium ister; `CHROMIUM_PATH` değişkeniyle Chromium yolu seçilebilir. Tarayıcı testi gerçek kart/form kodunu sahte API ile çalıştırır. Donanım ve hesap doğrulaması yerine geçmez.

Yeni testler: `test_generation_safety.py` (13), `test_capability_records.py` (4). Önceki İş Akışı testleri (6) ve tabanın 15 testiyle ilk teslimde toplam **38**. Son incelemede `test_final_review.py` içindeki sekiz risk testiyle toplam **46**. Üretim testi aynı sonucu tekrar yüklemenin mevcut dosyayı döndürmesini, farklı içeriğin reddedilmesini de doğrular.

Resmî erişim araştırması: [Lyria ve fiyatlandırma](https://aistudio.google.com/docs/pricing#lyria-3), [Fed kaynakları](https://www.federalreserve.gov/feeds/feeds.htm), [ECB kaynakları](https://www.ecb.europa.eu/home/html/rss.en.html), [TCMB EVDS](https://evds3.tcmb.gov.tr/hakkinda), [Coinbase fiyat uç noktası](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-ticker). Bu belgelerin varlığı hesap veya canlı bağlantı testinin geçtiği anlamına gelmez.

## PR #1 son inceleme

Ücretli sohbet/öneri/görev tekrarları için `paid_requests` eklendi; görev alımı atomik hale getirildi. Android/POSIX dosya yeniden adlandırması dizin eşitlemesiyle kalıcılaştırılır. Eski sürüm onayı ve bekleyen sonucun yeni teslimi değiştirmesi yeni regresyon testinde reddedilir. Tarayıcı testi, taşıma hatası sonrası görev formunun aynı istek kimliğini koruduğunu da doğrular.

İmzasız APK kodu 56, adı `0.56-test.1`, paket kimliği `sanat.meczup.atolye`. [Kısa MatePad listesi](../tablet/MATEPAD_TEST.md). APK imzalama ayrı yapılacak; PR açık kalır.
