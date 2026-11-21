# GEL-023 · Eşik bölümünün üretim, yayın ve öğrenme döngüsü

22 Kasım 2026. Kullanıcı örneği Eşik 1. bölümün hazır olduğunda sosyal medya, reklam/pazarlama, analiz ve görsel denetim dahil ilgili odaların kendiliğinden birlikte çalışmasıdır.

**Durum** Kaynak incelemesi ve kabul kapsamı kaydedildi. Aşağıdaki eksik bağlantılar henüz kodlanmadı. 0.82 otomatik testleri ve imzalı APK bu döngünün tamamlandığına kanıt oluşturmaz. İncelenen uygulama kaynağı `354c2e9b919c77a9e056de83013d488fb00f97b7`.

## Kodda doğrulanan mevcut durum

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

## Geliştirme ve test sırası

1. Mevcut bölüm/eser/iş yapısına olay ve bağımlılık bağlama, ilgili oda planı, sürüm geçersizleştirme.
2. Dosya üzerinde çok kipli denetim, bulgu ve düzeltme döngüsü.
3. Platform başına üretilebilir varyant ve yayın paketi, tek bölüm önizlemesi ve onay.
4. Mevcut X/Reels yollarının bu pakete bağlanması, YouTube ve TikTok kamuya yayın yollarının resmi API/hesap desteğine göre tamamlanması.
5. Organik tanıtım, gerçek ölçüm ve öğrenme; izinli ücretli reklam ve topluluk adaptörlerinin ayrıca bağlanması.
6. Sahte dış servisli uçtan uca Eşik örneği, kesinti/tekrar/eski sürüm/çok platform hataları, tüm regresyonlar.
7. Aynı adayla gerçek hesap ve MatePad/telefon/yaratıcı kabul.

Bu kayıt 0.82'nin geniş vizyon açısından açık kalanlarını düzeltir. Sıradaki geliştirme işidir; mevcut imzalı paketin içine sonradan eklenmiş özellik sayılmaz.

