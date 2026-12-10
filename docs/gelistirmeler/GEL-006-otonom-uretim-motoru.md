# GEL-006 — Meczup Otonom Üretim Motoru: hedefe bağlı inisiyatif
Tarih: 2026-11-19
Durum: Gereksinim ve mimari tasarımı — uygulama kodu henüz yok
Öncelik: P1 (GEL-001 cihaz kabulü P0 olarak kalır)
İlgili: GEL-004 Talimat Derleyici, GEL-005 Görev Zinciri, GEL-002 Rehber

## Değişmez ürün ilkesi
**Meczup kullanıcının yerine hedef belirlemez; kullanıcının belirlediği hedefe ulaşmak için kendi yöntemlerini ve ara kararlarını geliştirir.** Kullanıcı ayrıntılı talimat vermeye zorlanmaz. Sistem verilen süre, bütçe, izin ve araçlar çerçevesinde araştırır, planlar, uzmanlara dağıtır, üretir, denetler, yeniden dener ve somut çıktılarla raporlar. Başarı, yalnız uzun faaliyet raporu veya gösterişli görselleştirme değildir.

## Neden
Rue/Ruescan paylaşımından alınan ilham: tek proje bağlamı, ortak veri, uzman ajanlar, yeniden kullanılabilir beceriler, onay kapıları, sonuç ölçümü ve az yönlendirmeyle ilerleme. Paylaşımda öne sürülen 60 dakikalık performans bağımsız olarak doğrulanmış bir ürün kıyaslaması değildir. Rue'nun kodunu kopyalamak değil, kişisel Meczup Atölye'nin amaçlarına uygun tasarım üretmek hedeflenir.

## Kullanıcı deneyimi
- Normal sohbet hiçbir zaman kendiliğinden görev başlatmaz.
- Açık talimat veya GEL-004 onaylanmış taslak: “Eşik videosunda iki saat çalış, mümkün olan en iyi sonucu getir.”
- Başlangıçta hedef, kabul ölçütleri, çalışma süresi, dış model harcama üst sınırı, kullanılabilir araçlar ve izinler bir defa görünür; belirsizlikler önemliyse sorulur, küçük tercihler Meczup tarafından yapılır.
- Çalışma sırasında kullanıcı canlı görev panosunda hangi oda/ajanda ne olduğunu, somut dosya/çıktı, kalite sonucu, engel, süre ve tüketimi görür; duraklat/iptal et/devam et.
- Süre bitiminde: tamamlanan çıktılar, kaynak ve sürüm bağlantıları, karşılaşılan sorunlar, ölçülen kalite, harcanan kaynak, eksik kalanlar, önerilen sonraki karar. “Çalıştım” iddiası kanıt olmadan başarı sayılmaz.

## Çekirdek modüller
1. **Hedef sözleşmesi:** goal, scope, work, acceptance_checks, duration_limit, cost_limit, permissions, stop_conditions, request_id, owner_approval_version. Hedef ile yöntemi ayır.
2. **Meczup orkestratörü:** görev grafı, bağımlılıklar, öncelikler, oda atamaları, ajan alt işleri, teslim doğrulama, yeniden planlama. Varsayılan yol kullanıcı→Meczup→oda→ajan→oda→Meczup→kullanıcı. Doğrudan oda/ajan istisnası açık işaretlenir.
3. **Proje beyni:** eser, kaynak, sürüm, hak, karar, çalışma geçmişi ve doğrulanmış bulgular; kaynak kimliği, güncellik, güven derecesi, erişim kapsamı. Ham sohbet, doğrulanmış karar ve öneri ayrı tutulur. Mühürlü kitap aslı değiştirilemez.
4. **Beceri kütüphanesi:** her ajan için yöntem, araçlar, girdi/çıktı şeması, kalite kontrolleri, sürüm, kaynağı, sahip onayı; paylaşılan beceriler için yetki ve uyumluluk. Geçmiş başarılı sonuç otomatik olarak genel kural yapılmaz.
5. **Güncel araştırma:** yalnız ihtiyaç halinde, izinli ağ/araç erişimiyle; kaynak, tarih, karşılaştırma, çelişki ve son kontrol kaydı. Güncel kaynak yoksa güncelmiş gibi davranma.
6. **Kalite kapıları:** teknik doğrulama, sanat hedefi, hak/atıf, kaynak doğruluğu, format, maliyet ve kullanıcı kabulü. Başarısızlıkta sınırlı düzeltme döngüsü; sonsuz döngü ve gereksiz maliyet yok.
7. **Yetki matrisi:** iç araştırma, taslak, yerel analiz ve geri alınabilir düzenleme sınırlar içinde otomatik; dış yayın, ücretli işlem, dış iletişim, özel dosya aktarımı, hesap yetkisi değişimi ve geri alınamaz işlem **açık kullanıcı onayı** ister. Onay sürüme, eyleme, hedefe, dosyaya ve limite bağlanır; kapsam genişlemesi yeni onay ister.
8. **Dayanıklı yürütme:** SQLite durum makinesi; kuyruk, kilit/lease, checkpoint, idempotent request_id, hata sonrası devam, güvenli iptal. Android uygulaması kapanınca arka planda çalışmanın OS kısıtları doğrulanmadan kesintisiz iki saat sözü verilmez. Sunucu/cihaz kapalıysa “durdu” olarak göster.
9. **Sonuç panosu:** hazırlık→araştırma→üretim→inceleme→onay→teslim durumları; işin sahibi, artefakt, kanıt, zaman, maliyet, kalan iş ve engel. Planlanan/ölçülen sonuçları ayır.
10. **Öğrenme döngüsü:** kullanıcı geri bildirimi öneri kaydına girer; yöntem/skill değişikliği sürümlü ve onaylıdır; geçmiş başarısızlıklar nedenleriyle izlenir.

## Örnek Eşik pilotu
- Girdi: onaylı güfte, ses master'ı, sahne/figür tercihleri, dosya hakları; eksik gerçek dosya varsa göster.
- Tasarı/Araştırma odası: mevcut varlık envanteri, sahne planı, referans doğrulama.
- Müzik/Kurgu: zamanlama, altyazı, sahne taslakları, render için izinli araçlar.
- Kalite: dize uyumu, ses anlaşılabilirliği, süre, dosya bütünlüğü, hak kontrolü.
- Meczup: onay gerektiren kritik kararları toplar, nihai önizleme ve eksik listesini kullanıcıya sunar.
- Hiçbir aşamada olmayan master, render, ağ erişimi veya model entegrasyonu varmış gibi gösterilmez.

## Aşamalar ve teslimler
A. **Mevcut durum denetimi**: company_ops, workspace_tools, project_center, agent_evaluation, studio_automation, approval, maliyet, görev ve veri şemaları; mevcut kodu yeniden yazma.
B. **Hedef sözleşmesi + izin/süre/maliyet kapısı**: veri şeması, API, UI, test.
C. **Durum makinesi + oda/ajan görev grafı**: checkpoint, iptal, yeniden başlatma, idempotency; GEL-005 ile uyum.
D. **Ortak proje beyni + beceri kayıtları**: kaynak/sürüm/erişim, kalite şablonları.
E. **Araştırma ve kalite döngüsü**: kaynak kanıtı, sınırlandırılmış tekrar, maliyet.
F. **Canlı pano + sonuç raporu**: yalnız kanıtlı durumlar, çıktı bağlantıları.
G. **Eşik pilotu + gerçek cihaz kabulü**: test sonuçları, imzalı APK, MatePad/telefon onayı ayrı.

## Ölçülebilir kabul
- Tek cümlelik onaylı hedeften görev grafı ve somut teslim üretilir; her alt görev oda/ajan, giriş/çıkış ve kanıt taşır.
- İki saatlik limit dolduğunda yeni iş başlatılmaz; açık iş güvenli durur, rapor dürüstçe tamamlanan/kalan ayrımı yapar.
- Süre, harcama ve araç sınırları aşılamaz; onay bekleyen dış işlem otomatik gerçekleşmez.
- Aynı request_id iki kez gönderilince ikinci iş oluşmaz; çökme/yeniden açılışta tutarlı devam veya açık engel gösterilir.
- Model bağlantısı olmadan yerel planlama ve manuel akış çalışır; ücretli model kapalıysa ücretli çağrı yapılmaz.
- Yanlış/eskimiş araştırma kaynakları güncel diye işaretlenmez; her bulgu kaynağa bağlanır.
- Kullanıcı hedefi sabit kalırken yöntemler yeniden planlanabilir; kapsam genişlemesi için onay alınır.
- Eşik'in gerçek varlıkları olmadan sahte teslim veya sahte kalite puanı oluşturulmaz.
- Eski 0.64 verileri ve onayları korunur; tüm göçler geriye uyumlu ve testlidir.

## Tehditler / önlemler
- Prompt injection: araştırma ve dosya içeriği talimat değil veri; araç izinleri sunucu tarafında doğrulanır.
- Gizlilik: özel eserleri onaysız dış sağlayıcıya göndermeme, en az veri ilkesi, gizli anahtarları loglamama.
- Maliyet: çağrı önizleme, üst limit, durdurma, tüketim kayıtları.
- Kalite: kendi kendini puanlama tek kanıt değildir; otomatik test ve insan kabulü ayrılır.
- Cihaz: Android arka plan sınırları ve yerel ağ/telefon bağlantısı test edilmeden sürekli çalışma iddiası yok.

## Kod ve teslim durumu
Bu kayıt **tam ve kalıcı ürün yönü ile uygulama sözleşmesidir**, çalışan otonom motor değildir. Kod, test, APK ve gerçek Eşik kabulü sonraki ayrı commitlerde kanıtlanacaktır. Main'e doğrudan yazılmaz; test ve kullanıcı kabulü olmadan birleştirilmez.


## 2026-11-20 — Kod uygulaması ve doğrulama notu
- Geliştirme dalı: `feature/gel-006-otonom-uretim-motoru`; taslak PR #41. `main` değiştirilmedi.
- Kodlanan: süre ve yetki sözleşmesi, kalıcı hedef/adım planı, onaylı şirket görevine bağlama, sürüm bazlı teslim kanıtı, ilerleme kayıtları, rapor, sınırlı arayüz.
- Yeni açık kullanıcı eylemi: sıradaki bekleyen adım için Atölye'nin mevcut `company_ops.make_job` işleviyle görev oluşturma ve aynı istekte hedef adımına bağlama. Bu **görevi çalıştırmaz**; insanın açık talimatıyla iş kaydı açar.
- Otomatik regresyon: GitHub Actions #370 başarılı (önceki kod); son eklemeler için #376 sonucu ayrıca doğrulanmalı.
- Henüz yapılmayan: gerçek ajan yürütücüsü, kalıcı worker/lease, araştırma ve kalite döngüsü, ayrı dış işlem onayı, gerçek Eşik dosyalarıyla cihaz kabulü ve imzalı yeni APK. Tamamlandı denemez.
- Güvenlik sınırı: amaç/kabul kullanıcıya ait; harcama, yayın, dış iletişim ve dosya aktarımı otomatik açılmıyor.

### Birleştirme bağımlılığı
- PR #39 (GEL-004) seçilmiş sohbet parçalarından **yalnız görev taslağı** hazırlar; bu taslağın hedef sözleşmesine dönüştürülmesi henüz entegrasyon testinden geçmedi.
- PR #40 (GEL-005) şirket görevlerinin emir-komuta ve teslim zincirini tutar; bu dalın `company_ops.make_job` çağrısı ile birlikte birleştirilirken dispatch olaylarının tek kez yazıldığı doğrulanmalı.
- PR #41 (GEL-006) yalnız sıradaki adım için açık kullanıcı eylemiyle şirket görevi açar. **İş açılması ajan yürütülmesi veya üretim kanıtı değildir.**
- Üç PR tek başına yeşil olsa bile birleşik dalda Python/JS regresyon, SQLite veri göçü, yetki sınırı ve Android cihaz kabulü tekrarlanmalıdır.

## 2026-11-20 — Kalıcı iş lease altyapısı
- `autonomous_work_leases.py`: SQLite tabanlı tek sahipli adım lease kaydı, süresi dolan lease devri, her devirde artan fencing token, yenileme ve bırakma. Adımın atanmış olması, önceki adımların bitmiş olması, hedefin çalışıyor ve süre içinde olması sunucu SQL'iyle doğrulanır.
- `test_autonomous_work_leases.py`: çift sahipliği engelleme, eski token ile yenileme/bırakma yasağı, duraklatma, tamamlanmış adım ve geçersiz parametre testleri.
- Bu **bir yürütücü değildir**: lease alan işlem için henüz model çağrısı, araştırma, üretim, otomatik oda/ajan görevlendirmesi veya dosya teslimi başlatılmaz. Dış eylemler hâlâ yasak.
- Sıradaki kabul: gerçek worker, güvenli checkpoint ve çökme sonrası tekrar, birleşik PR testleri, gerçek cihaz ve Eşik pilotu.
