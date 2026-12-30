# Ticari Atölye — yalnız tasarım ve gelecek analizi için etki günlüğü

## 2026-12-03 — Son hal S23 + S24 (PR #49): tek karar kavramı ve otomatik seri bağı

- **Kişisel Atölye'de gerçek değişiklik:** Kodlandı ve test edildi (`memory_unify.py`). Eski "Karar" notları otomatik olarak kapsamlı karara taşınıyor; oda sohbetinden karar tek dokunuşla kapsamlı kayıt; seri kararında adı geçen eser kendiliğinden seriye bağlanıyor, belirsizler soruluyor, her adım geri alınabilir.
- **Mevcut yetenek tekrar kullanılabilir mi?** "Kesin olanı otomatik yap, bildir, geri alınabilir bırak; yalnız belirsizi sor" göçü ve "kural kapsamı neden ulaşmıyor?" görünürlüğü soyut çekirdek fikirleridir.
- **Ticari ürün için olası değer (hipotez):** Çok eserli üreticilerde kuralların doğru esere ulaştığını gösteren uyarı, güven kazandıran bir özellik olabilir.
- **Başka kullanıcıya genelleştirme farkı:** Seri/eser ağacı her kullanıcıda farklı; öneri eşleşmesi ad tabanlı ve Türkçe katlamaya dayanıyor.
- **Henüz bilinmeyenler:** Gerçek veride yanlış öneri oranı.
- **Ticari kod durumu:** YAPILMADI
- **Gelecek analiz kararı:** Arşivle; geliştirme izni sayılmaz.

## GEL-025 · 0.85-test.1 (sürüm kodu 88) Yaşayan Otomasyon: Tasarı Aktif Radarı, 10 Odada 1/3/5 Saatlik Araştırma, Konuşarak Yönetim, Tek Tık Uzmanlaşma ve Meczup Çok Odalı Yayın Hattı

- **Kişisel Atölye’de gerçek değişiklik:** Kalıcı OAuth2 PKCE + çoklu sosyal hesap/oda eşlemesi (`social_accounts.py`), K4 3-katmanlı otonomi ve `model_usage.reserve()` içinde gerçek aylık/eser bütçe üst sınırı zorlaması (`autonomy_policy.py`, `model_usage.py`), `allow_full_text_ai` gizlilik kalkanı, 0-token kademeli model yönlendirme + `%99` dönem sıfırlaması + bağımsız JSON denetçi + sınırlı Danışman (`orchestra_ops.py`), `Atölye` karşısında canlı üst durum çubuğu (`oda · ajan · iş · onay`), 2026–2027 Diyanet dinî/resmî/kültürel/toplumsal takvim, **Tasarı Aktif Radarı (varsayılan 20 dk) → Meczup gürültü filtresi & çoklu oda yönlendirme (`route_topic_to_specialists`) → ilgili odaların anlık derin araştırması (`deep_research_for_room`)**, **10 odada seçilebilir `1/3/5 saat` periyodu + aç/kapa + çoklu oda anlık tarama**, **Meczup/Oda/Ajan sohbetinden konuşarak araştırma yönetimi (`handle_research_chat_command`)**, **ücretsiz model önceliği (`local_openai`/Ollama → `%99` frenli Gemini `Flash-Lite`)**, **tek tık beceri aktivasyonu + onaylı beceri ve araştırma uzmanlığının tüm yeni eserlere taşınması (`active_room_skills`, `list_room_lessons`)**, **görev anı `$0` canlı web araştırması (`live_task_research_brief`)**, **Radar İz Defteri (`character_radar_log`)**, 4 adımlı `Uzman Oda → Meczup → Tasarı & Kurgu → Sosyal Medya` yayın hattı (`pipeline_trace`), bağımsız çalışma/proje fikir önerileri (`✅ Onayla ve Odada Başlat`), yarışma/fırsat yakalama, onaylı özel uzman aktivasyonu, AI paylaşım revizyonu, onaylı yorum gönderimi, YouTube çoklu hesap + `.webm`, K11 global TTS dublaj, K14 uzak telefon yönetimi ve tüm kullanıcıya açık ekranlarda sıfır dış esin adı kodlandı ve test edildi.
- **Mevcut yetenek tekrar kullanılabilir mi?** Aktif radar odası → koordinatör çoklu oda dağıtımı → konuya özel anlık derin araştırma, konuşarak otomasyon yönetimi ve eserler arası taşınan ajan uzmanlığı soyut çekirdek fikirleridir.
- **Ticari ürün için olası değer (yalnız fikir):** Menüyle uğraşmadan tek cümleyle yönetilen ve sürekli radarda çalışan çok odalı sanat/üretim asistanı ileride ticari ürün analizinde değerlendirilebilir (yalnız fikir).
- **Ticari kod durumu:** YAPILMADI. Ticari hesap, ödeme, abonelik, canlı reklam harcaması veya çok kullanıcılı kod kesinlikle eklenmedi.

## GEL-024 · 0.84-test.1 (sürüm kodu 87) Yaşayan Atölye: Kalıcı şifreli kasa, Ben ↔ Meczup ↔ Oda ↔ Ajan canlı zinciri, 3-katmanlı klasör düzeni ve FFmpeg’siz 2.5D sesli video stüdyosu

- **Kişisel Atölye’de gerçek değişiklik:** `secret_store.py` (`AndroidKeyStore` + AES-256-GCM kasa) ve `/oauth/callback` ile tüm sağlayıcı anahtarlarının ve MCP belirteçlerinin yeniden başlatmalarda korunması; Google Gemini `2.5`/`3.x` modellerinin gerçek katalog eşlemesi ve `%99` ücretsiz kota yürütmesi; `atelier_hierarchy.py` ile `Ben → Meczup → İlgili Oda → İlgili Ajan` canlı koordinasyonu, oda-içi oda denetimi / odalar-arası Meczup denetimi, tek birleşik onay paketi ve 1 cümlelik düzeltme (`v(N+1)`) döngüsü; `room_files.py` ile `Meczup Havuzu → Odalar → Ajan Klasörleri` 3-katmanlı fiziksel klasör düzeni; 10 odada 36 uzman rol ve 13 yerleşik `SKILL.md`; `cinecode_studio.py` + `cinecode-player.js` + `media_container_probe.py` ile FFmpeg gerektirmeyen MatePad Canlı 2.5D Sesli Video (`.webm`), 6 Kare Ön Kontrol Kolajı ve JSON’suz otomatik kaba kurgu/sessizlik kırpma kodlandı.
- **Mevcut yetenek tekrar kullanılabilir mi?** İki kademeli devir denetimi (oda içi = oda, odalar arası = koordinatör), 3-katmanlı ortak havuz → oda → ajan klasör izolasyonu ve tarayıcı içi FFmpeg’siz `MediaRecorder` video motoru mimari fikir olarak soyuttur.
- **Ticari ürün için olası değer (yalnız fikir):** Tek cümlelik kullanıcı düzeltmesiyle yalnız ilgili uzman dalını yeniden çalıştıran ve tek onay paketinde sunan çok ajanlı iş akışı ileride ticari ürün analizinde değerlendirilebilir (yalnız fikir).
- **Ticari kod durumu:** YAPILMADI. Ticari hesap, ödeme, abonelik, canlı reklam harcaması veya çok kullanıcılı kod kesinlikle eklenmedi.

## GEL-023 · 0.83-test.4 (sürüm kodu 86) Tek akışta Meczup koordinasyonu, otomatik Gemini kipi ve 10 odada akıllı uzman yönlendirmesi

- **Kişisel Atölye’de gerçek değişiklik:** Meczup sohbetinde görünür eylem şeridi (`Dosya ekle`, `Meczup yönetsin`, `Çok odalı plan`, `Talimata çevir`, çevrimdışıyken `Gemini bağla`); `Meczup Planı`nda Türkçe oda adları + onaydan tek tık `personal_worker` otonom başlatma köprüsü; `showPersonalStudio` içinde hedefi kaybetmeden hızlı eser açma; oda/ajan sohbetinde Gemini bağlıyken otomatik canlı kip ve görünür `@Ajan` katılım çubuğu; 10 odanın tamamında `company_ops.pick_room_agent` + genişletilmiş `ROLE_SIGNALS` uzman seçimi kodlandı.
- **Ticari ürün için olası değer (yalnız fikir):** Tek sohbetten çok odalı plan → arka plan otonom yürütme → tek onay kartı akışı ileride ticari ürünün ana deneyimi için referans olabilir (yalnız fikir).
- **Ticari kod durumu:** YAPILMADI.

## GEL-023 · 0.83-test.3 (sürüm kodu 85) Esersiz oda/ajan sohbeti, Meczup dosya koordinasyonu, serbest sürükleme ve sade Eser Merkezi

- **Kişisel Atölye’de gerçek değişiklik:** `chat_scope()` ile eser açmadan doğrudan oda ve ajan sohbeti + sohbet başlığından tek tık `Görev ver` eklendi (`workspace_tools.py`, `atolye.py`, `calisma.js`); Meczup sohbetinin `#desk-bottom` `36dvh` kilidi kaldırılıp serbest sürüklenebilir yapıldı (`stil.css`); alt bardaki `Dosya ekle` düğmesi otomatik eser/oda çıkarımlı **Meczup’a dosya bırak** koordinasyon akışına dönüştürüldü (`masa.js`); yeni eserde türe göre otomatik oda seçimi ve Eser Merkezi’nde `Meczup’la bu eseri yönet` + kapalı `Gelişmiş / Manuel araçlar` sadeleştirmesi uygulandı (`calisma.js`, `project-center.js`).
- **Ticari ürün için olası değer (yalnız fikir):** Esersiz hızlı oda/ajan sohbeti ve Meczup’a tek dosyayla iş başlatma akışı ileride ticari üründe ilk karşılama deneyimini sadeleştirebilir (yalnız fikir).
- **Ticari kod durumu:** YAPILMADI.

## GEL-023 · 0.83-test.2 (sürüm kodu 84) MatePad önbellek, kompakt sohbet ve sade sol menü düzeltmeleri

- **Kişisel Atölye’de gerçek değişiklik:** Gerçek MatePad testinde eski `0.83-test.1` (kod 83) dosyalarının WebView önbelleğinde kalması ve açılışta otomatik klavye odağıyla açılan 250 px alt Meczup çubuğunun `Çalışma odaları`nı sıkıştırması giderildi (`TabletActivity.java` `LOAD_NO_CACHE` + `clearCache(true)`, `versionCode 84`, `chat-workspace.js` `autoFocus=false` + varsayılan `136px` kompakt yükseklik). Sol `Bugün` menüsündeki tekrar eden `Eserler ve sıradaki iş` / `İlk eserini aç` (`Eser ekle`) öğeleri kaldırıldı; `Rutinler ve kaynaklar` ile `Sağlayıcı durumları` yüzer `Çalışma araçları` menüsüne taşındı.
- **Ticari ürün için olası değer (yalnız fikir):** Ticari etkisi yok.
- **Ticari kod durumu:** YAPILMADI.

## GEL-023 · Gerçek MatePad ilk kurulum geri bildirimi ve masaüstü/tablet arayüz düzeltmeleri

- **Kişisel Atölye’de gerçek değişiklik:** İlk MatePad kurulumundan gelen geri bildirimle sol `Bugün` menüsü üst kontrolleri tam genişlikli ve okunaklı hâle getirildi; `Çalışma araçları` açılır menüsü odalar haritasını daraltmayan yüzer (floating) menüye dönüştürüldü; `Bugünkü çalışmalar` şeridi kaldırılıp `Bir hedef üzerinde çalış` düğmesi ve kısa durum özeti üst araç çubuğuna taşındı (`Çalışma odaları` tam yüksekliğe kavuştu); Tasarı Odası’ndaki manuel `Fed kaynak takibi` / `Fed duyurularını getir` düğmesi kaldırıldı ve Finans/Analiz odalarında TCMB + Fed + kayıtlı resmî akışları kapsayan **Otomatik piyasa ve makro takibi** görünümüne geçirildi.
- **Ticari ürün için olası değer (yalnız fikir):** Ticari etkisi yok.
- **Ticari kod durumu:** YAPILMADI.

## GEL-023 · Canlı %99 model freni, dahili 2.5D oynatıcı + Flow klip hibrit kurgu, YouTube yaşam döngüsü, seri öğrenmesi ve Android ağ güvenliği

- **Kişisel Atölye’de gerçek değişiklik:** `model_usage.reserve()` canlı Gemini çağrıları öncesi `orchestra_free_limits` %99 sert frenini atomik uyguluyor; `cinecode_studio.py` + `episode-studio.js` dahili yalıtılmış 2.5D `iframe` oynatıcı, sahne/Flow klip hibrit FFmpeg kurgusu ve 6 soruluk görsel jüri formunu kazandı; `youtube_extras.py` + `youtube_test.py` ön yüklemeli `publishAt`, küçük resim (`<=2 MB`), yineleme korumalı oynatma listesi, yeni SRT ile tek dil onarımı ve kesinti/yedek sonrası ölçüm sürdürmeyi ekledi; `growth_studio.py` + `episode_promotion.py` + `promotion_production.py` çapraz eser seri öğrenmesi, çoklu platform ölçüm/olay adaptörleri (X/Instagram/YouTube Shorts), onaylı topluluk yanıt taslakları ve harcamasız bütçe tavanlı reklam planını ekledi; Android `network_security_config.xml` ile açık HTTP yalnız `127.0.0.1`/`localhost` ile sınırlandı.
- **Ticari ürün için olası değer (yalnız fikir):** Çoklu platform ölçüm dürüstlüğü (*eksik veri sıfır değildir, ülke dil değildir*) ve bütçe tavanlı reklam planı ileride ticari üründe ayrı değerlendirilebilir.
- **Ticari kod durumu:** YAPILMADI. Ticari hesap, ödeme, abonelik, canlı reklam harcaması veya çok kiracılı kod eklenmedi.

## GEL-023 / ADR-021 · Rues orkestrası, trend radarı, uzmanlaşma, Boyalı Kare 2.5D ve genel üretim MCP’si

- **Kişisel Atölye’de gerçek değişiklik:** `personal_runtime` `awaiting_review` kilit çakışması düzeltildi; `orchestra_ops.py` (3 kademeli model yönlendirme, %99 ücretsiz limit freni, bağımsız JSON denetçi, sınırlı danışman), `source_research.py` (dürüst araştırmacı ve çoklu kaynak trend/proje önerisi), `learning_loop.py` (onaylı beceri gelişim adayı), `work_context.py` (SQLite FTS5 karma arama), `cinecode_studio.py` (WAV ritim ızgarası, 2 kare ön onaylı 2.5D HTML/MP4, 6 soruluk görsel jüri) ve `mcp_tools.py` (OAuth PKCE, oda/ajan kapsamlı üretim MCP ve otomatik medya aktarımı — Suno/Higgsfield uyumlu) kodlandı.
- **Ticari ürün için olası değer (yalnız fikir):** İşe göre model katmanlama, %99 ücretsiz freni ve genel MCP kapısı ileride çok kullanıcılı üründe maliyet kontrolü fikri olarak değerlendirilebilir.
- **Ticari kod durumu:** YAPILMADI. Ticari hesap, ödeme, abonelik, reklam veya çok kiracılı kod eklenmedi.

## GEL-023 · Gerçek medya örnekli uzman model görüşü

Kişisel eserin seçilmiş kare/ses aralığı, donmuş maliyet/veri kararıyla modele verilir; görüş kaynak sürümü ve telefon incelemesine bağlıdır. Güncel tarife/tavan doğrulaması eklendi. Ticari etkisi yok. Ticari çok kiracılı medya, abonelik veya ücretli ürün kodu eklenmedi.

## GEL-023-10F/10G/10H · Kişisel maliyet, kısa durum ve tanı

Var olan iş/model/harcama defterleriyle bölüm özeti, ağır yerel işlem sırası, metadata tanısı ve seçili geçici aktarım temizliği eklendi. Boş hedefte sentetik restore sınandı. Ticari etkisi yok; ticari gözlemleme/SaaS/ödeme kodu yok.

## GEL-023-07/10D/10E · Kişisel çok dilli bölüm ve bağımlılık kaydı

Mevcut eser/dosya/araç/yayın kayıtlarına çok dilli dosyalı bölüm paketi, dil/terim/inceleme bağımlılıkları ve tam paket kimliğine bağlı yayın doğrulaması eklendi. Ticari etkisi yok. Ticari kanal/hesap/abonelik/SaaS kodu eklenmedi.

## GEL-023-10C · Mevcut kişisel eser tercihinin üretim sürümüne bağlanması

Var olan eser tercihi/sürüm kaydı; çalışma önizlemesi, model alt araçları, PC yürütücüsü, dosyalı devir ve bağlı teslim onay/yayın doğrulamasına bağlandı. Güncel olmayan tercih ve yeni düzeltme sürümü sınandı. Ticari etkisi yok. Ticari profil/onboarding/hesap/ödeme kodu eklenmedi.

## GEL-023-10B/10D · Yerel üretim provası ve iki dilli hafıza

Mevcut kişisel çalışma önizlemesine kısa yerel codec/OCR/araç ve disk kontrolleri; mevcut hafıza erişimine sınırlı Türkçe–İngilizce kavram eşlemesi eklendi. Sonradan gelen sohbet yanıtı ve yeni taslağın korunması geliştirildi. Ticari etkisi yok. Ticari ürün, hesap/ödeme veya çok kullanıcılı erişim kodu eklenmedi.

## GEL-023 · 0.83 çoklu sohbet ve sade masa kodlaması

Doğrudan ajan sohbet hatası, alt Meczup alanı, kalıcı oda/ajan pencereleri, metin seçimi menüsü ve günlük iş listesinin yoğunluğu ele alındı. Ticari etkisi yok. Yeni ticari hesap/ödeme/ürün kodu eklenmedi.

## GEL-023-10 · Ek kişisel kullanım ve üretim önerileri

Kişisel sohbet kabulü, iş öncesi yetenek provası, yaratıcı kararların türevlere taşınması, çok dilli hafıza, bağımlılık etkisi, bölüm maliyeti ve hata sonrası devam önerileri kaydedildi. Ticari etkisi yok. Bu maddeler öneri/kabul kaydıdır.

## GEL-023-09 · Otopilot kaynak incelemesi

Kullanıcı referansları kişisel Meczup Sanat üretimi açısından incelendi. Bilgisayarda video üretim adaptörü, çeviri, kaynak/atıf ve gerçek dosya denetimi fikirleri GEL-023’e eklendi. Ticari etkisi yok. İnceleme aşamasında entegrasyon yapılmadı.

## GEL-023-08 · Kişisel çoklu sohbet arayüzü

Kullanıcının ekran görüntüsündeki doğrudan ajan sohbet hatası, alt sohbet alanının birleştirilmesi, taşınabilir/boyutlanabilir kalıcı sohbetler ve metin seçimine bağlı talimat menüsü gereksinimleri kaydedildi. Ticari etkisi yok. Kodlama ve cihaz doğrulaması açık.

## GEL-023-07 · Global ve çok dilli Meczup Sanat

Kullanıcının kişisel kanalları için çok dilli altyazı, isteğe bağlı dublaj, en az iki dilli yayın metinleri ve uluslararası tanıtım gereksinimleri belgelendi. Ticari etkisi yok. Uygulama geliştirmesi ve hesap kabulü açık.

## GEL-023 · Kişisel eser yayın döngüsü incelemesi

Meczup Sanat’ın Eşik bölümü üzerinden oda koordinasyonu, dosyaya dayalı denetim, kişisel hesaplardan yayın ve tanıtım açıkları belgelendi. Ticari etkisi yok. Bu kayıt inceleme ve geliştirme kapsamıdır.

## GEL-022 · Kişisel toplu tamamlama

Kullanıcı ticari Atölye'nin karıştırılmamasını açıkça istedi. Bu değişiklik yalnız mevcut kişisel Atölye'nin hafıza, araç yürütme, medya, devir ve günlük kullanımını kapsar. Ticari etkisi yok; ticari hesap, ödeme, reklam, onboarding veya SaaS kodu eklenmedi.

## GEL-021 · 21 Kasım kapsamlı ürün ve kaynak incelemesi

Kişisel Atölye'nin hedef, hafıza, yürütme, kalite ve günlük kullanım boşlukları kaynak/test kanıtıyla incelendi. Sonuç [kapsamlı raporda](../incelemeler/2026-11-21-kapsamli-proje-incelemesi.md). Az elle işlemle gerçek sonuç üretme ölçütü ticari ürün için ileride araştırılabilecek bir hipotezdir. Yeni özellik kodlanmadı, ticari kod etkisi yok. Kişisel tanışma/oda kurma ifadeleri ADR-017'ye göre netleştirildi. Ticari ürün ayrı gelecek kapsamı olarak kalır.

## GEL-020 · 0.81 birleşik kişisel üretim

Yerel sohbet seçimi, onaylı ekip planı ve üretim takibinin aynı kayıtlara
bağlanması kişisel Atölye içindir. Ticari uyarlamada onay ve teslim izi bir
tasarım fikri olarak değerlendirilebilir. Ticari kod etkisi yok.

**Sahibi:** Meczup Sanat / Meczup Atölye vizyonu  
**Durum:** **YALNIZ BELGELENDİRME. TİCARİ KODLAMA/DAĞITIM YOK.**  
**Karar tarihi:** 17 Kasım 2026

## Bu dosya neden var?
Bugün çalıştırdığımız ürün **kişisel Meczup Atölye'dir**. Her yeni özelliği önce gerçek ihtiyaçlarımız için tasarlar, kodlar ve test ederiz. Ticari sürüm olasılığını kaybetmemek için, **her kişisel geliştirme PR'ında** kısa bir ürün etkisi kaydı yazarız. Bunu geleceğe dönük bir fikir arşivi/analiz veri seti olarak kullanırız. Ticari hesabı, ödeme, çok kullanıcılı veri tabanı, reklam veya SaaS arayüzü kodlamak için izin değildir.

İlgili diğer dosyalar: [ticari ürün vizyonu](TICARI_ATOLYE_VIZYONU.md), [esin kaynakları](ESIN_KAYNAKLARI_2026-11-17.md), [ticari karşılama düşünce deneyi](../gelistirmeler/GEL-003-ticari-karsilama-pilotu.md), [dal politikası](../GIT_DAL_KORUMA_VE_PR_KURALI.md).

## Her yeni kişisel GEL / PR sonrasında bir kayıt
```md
### YYYY-AA-GG — GEL-XXX / sürüm / PR
- **Kişisel Atölye'de gerçek değişiklik:** (tasarlandı / kodlandı / test edildi / kullanıcı kabul etti)
- **Mevcut yetenek tekrar kullanılabilir mi?** (çekirdek/modül/kod yolu)
- **Ticari ürün için olası değer:** (olgu/hipotez ayrı)
- **Başka kullanıcıya genelleştirme farkı:** (hesap, veri sınırı, erişim, izin, UX vb.)
- **Henüz bilinmeyenler:** (kanıt/pazar/veri/maliyet)
- **Ticari kod durumu:** YAPILMADI
- **Gelecek analiz kararı:** arşivle / daha sonra araştır; geliştirme izni sayılmaz
```

## İlk temel kayıtlar

### 2026-11-17 — 0.64 mevcut kişisel çekirdek / GEL-001 açık
- **Kişisel gerçek durum:** 0.64-test.1 imzalı APK kullanıcı MatePad'inde açıldı; önceki eser/görev/dosyaların korunduğu kullanıcı tarafından bildirildi. Tam uçtan uca gerçek eser/telefon/geri yükleme kabulü bekliyor.
- **Yeniden kullanma ihtimali:** Meczup görev/uzman yönlendirmesi, Tasarı Odası fikir/proje planlama, oda/ajan katalogları, yerel hafıza, eser/dosya sürümleri, onaylı teslimler.
- **Ticari hipotez:** Bu bileşenler başka yaratıcı bireylerin çalışmalarında da faydalı olabilir.
- **Farklar/engeller:** Çok kullanıcıda kimlik, sahiplik ve veri izolasyonu; servis maliyeti; hukuki ve sağlayıcı koşulları; ilk kullanım sürtünmesi; gerçek müşteri değeri ve ödeme isteği henüz bilinmiyor.
- **Ticari kod durumu:** YAPILMADI. Mevcut 0.64 kodu yalnız kişisel çekirdeğin kanıtıdır.
- **Sonraki analiz:** Kullanıcı bugün ticari çalışma başlatmama kararı verdi. İleride kişisel kullanımın sonuçlarıyla değerlendirme yapılır.

### 2026-11-17 — GEL-002, 0.65 kişisel rehber taslağı (henüz kod yok)
- **Kişisel durum:** Meczup ve Tasarı'nın var olan rollerini koruyarak kısa kişiselleştirme, ihtiyaç çıkarma ve onaylı oda düzeni önerisi **planlandı; kodlanmadı**.
- **Ticari hipotez:** Kullanıcının adıyla açılan tanışma, ileride bağımsız kullanıcıların kendine göre Atölye kurmasını sağlayabilir.
- **Farklar/engeller:** İlk kullanıcı davranışı, veri izolasyonu, sınırlandırılmış genel rehber hafızası, fiyatlandırma ve kapasite maliyeti ayrı araştırılacak.
- **Ticari kod durumu:** YAPILMADI. Bu kayıt gelecek ürün tasarımını canlı tutar, uygulama aşaması açmaz.

### 2026-11-18 — GEL-004, ajan beceri kataloğu (kişisel 0.65-test.1 kaynak adayı)
- **Kişisel gerçek durum:** Ayrı dalda paketli ve yalnız **instruction-only** yeni beceriler, kullanıcı tarafından önerilip onaylanan yeni talimatlar, sürüm/SHA ile eski işin kaydı, eser/ajan kısıtları ve UI geliştirildi. [GEL-004](../gelistirmeler/GEL-004-agent-skills.md), taslak PR #19. Gerçek MatePad kabulü yok; otomatik test ve Android unsigned derleme ayrı.
- **Ticari olası değer (hipotez):** Farklı yaratıcı kullanıcının kendi uzmanına iş yöntemi oluşturması; taşınabilir talimat katalogları. **Ürün-pazar uyumu kanıtlanmadı.**
- **Ticari engeller:** Çok kullanıcılı veri izolasyonu, tarafsız izin/hukuk/telif, skill üreticisi güven modeli ve işletim maliyetleri ayrı çözülmeli.
- **Ticari kod durumu:** YAPILMADI. Bu kod yalnız kişisel Atölye içindir; ticari çok kullanıcı, ödeme, üyelik, hosting veya otomatik skill mağazası açılmadı.

### 2026-11-18 — GEL-005 / 0.66 kişisel Rehber, Esin Atlası ve gelişim kayıtları
- **Kişisel:** Ayrı dalda isteğe bağlı kişi profili/oda taslağı, Tasarı kaynak-esin atomları, karar-gelişim kayıtları; [GEL-005](../gelistirmeler/GEL-005-rehber-esin-karar-066.md). CI/gerçek cihaz seviyesi sürüm kaydından ayrıca kontrol edilir.
- **Ticari esin hipotezi:** Başka üreticiler için kişiye uygun oda tercihleri, doğrulanabilir araştırma kartları ve sürümlü beceriler değerli olabilir. Bu bir müşteri/gelir kanıtı değildir.
- **Ticari ihtiyaç ve engel:** Çok kullanıcı/tenant izolasyonu, yetkilendirme, lisans/telif, dış model maliyeti, zararlı skill güvenliği ve veri saklama ilkeleri ayrı çalışılmalı.
- **Ticari kod:** **YOK.** Web SaaS, hesap/abonelik/ödeme ve pazar pilotu yapılmadı.

### 2026-11-18 — kişisel ile ticari sınırın kesin ayrılması (ADR-017)
- **Kullanıcı düzeltmesi:** Tanışma soruları, ihtiyaçtan oda taslağı/kurulumu **yalnız gelecekteki ticari ürün** fikridir; kişisel sürüme yanlış taşınan prototipten çıkarıldı.
- **Kişisel gerçek kod:** Meczup zaten var; yerel kayıtlı eser, görev, hafıza ve kararları görür. Kullanıcı onaylı çalışma ilkeleri sürümlenir; harici modele paylaşım ayrı önizleme/onaylıdır.
- **Ticari hipotez:** İlk karşılama ve oda oluşturma akışı bu belgede tasarım olarak kalır; ticari yazılım/hesap/kullanıcı onboarding'i **kodlanmadı**.
- **Koruma:** Ticari fikri kişisel iş akışına dayatma; `GEL-003` ancak ayrı kullanıcı izni sonrası başlayabilir.

### 2026-11-18 — GEL-006 kişisel Meczup serbest sohbeti, ticari alan bağımsız
- **Kişisel kod:** “Meczup'la konuş” selamlaşma ve doğal sohbeti talimatla karıştırmayacak; kullanıcı seçili konuşmayı ayrı görev taslağına dönüştürebilecek. Hiyerarşik Meczup/oda/ajan kaydı korunur; 0.67 kaynak adayı ve PR #23. 186 test, Android unsigned build başarılı; cihaz kabulü yok.
- **Ticari olası değer:** İnsan sohbetinden güvenli, açık onaylı iş tanımı çıkarma; henüz müşteri kanıtı değil.
- **Kapsam ayrımı:** Ticari yeni kullanıcıyı tanıma/oda oluşturma hâlâ ayrı ürün vizyonudur. Burada ticari hesap, ödeme, çok kullanıcı veya pazar pilotu **kodlanmadı**.

### 2026-11-18 — GEL-007 güvenli kişisel görev yönlendirmesi
- **Kişisel kod:** Eserin izinli odaları dışında otomatik görev açılmaz; belirsiz çok odalı yönlendirme kullanıcıya bırakılır; doğrudan oda/ajan yolu yeniden denendiğinde korunur.
- **Ticari hipotez:** Denetlenebilir rol/yetki yönlendirmesi gelecekte önemlidir; bugünkü tek kullanıcılı kod, çok kiracılı yetki ve veri izolasyonu garantisi değildir.
- **Sınır:** Ticari karşılama, abonelik, ödeme veya hesap kodu eklenmedi (ADR-017).

### 2026-11-18 — GEL-008 oda teslim izi
- Kişisel Atölye görev adımlarının oda/ajan kayıtlarını izlenebilir yapar; gerçek eser doğrulamasını veya insan kabulünü taklit etmez. Gelecekte ticari sürümde denetim geçmişi değerli olabilir; tek kullanıcılı kod çok kullanıcılı hak yönetimi sayılmaz. **Ticari kodlama yapılmadı.**

### 2026-11-18 — GEL-009 isteğe bağlı kaynak keşfi
- Kişisel Atölye: Tasarı/Esin Atlası'na Crossref bibliyografik araması; açık seçilen DOI kaydı otomatik okumaya dönüştürülmez. Gelecekte ticari üründe araştırma kaynağı provenance gerekir, ancak ticari veri hizmeti, hesap veya ödeme geliştirilmedi. ADR-017 korunur.

### 2026-11-18 — GEL-010 ayrı oda değerlendirmesi
- Kişisel Atölye'de opsiyonel ücretli ikinci Gemini metin incelemesi, kullanıcı önizlemesi ve bütçe kontrolü tasarlandı. Ticari ürün için maliyet/denetim izinleri ileride faydalı olabilir; çok kullanıcılı izin, ödeme ve ticari kod YOK. ADR-017 geçerli.

### 2026-11-18 — GEL-011 kişisel Meczup planına açık onay
- **Kişisel kod:** Yalnız kullanıcının seçtiği esere bağlı iki–sekiz oda/ajan aşamasını değiştirilebilir taslak olarak gösterir. İmzalı açık onaydan sonra mevcut ekip teslim zinciri kullanılır; sohbet mesajı otomatik komut değildir.
- **Gelecek ticari hipotez:** Denetlenebilir çok kullanıcılı iş planı ve izin mekanizması ayrıca tasarlanmalıdır; mevcut yerel tek kullanıcılı akış o güvenlik sınırını sağlamaz.
- **Sınır:** Ticari onboarding, hesap, ödeme veya lisans geliştirilmedi (ADR-017).

### 2026-11-18 — GEL-012 izinli Gemini plan önerisi
- **Kişisel kod:** Yalnız kullanıcı hedefi ve mevcut oda/ajan adlarını dış modele açık onayla gönderip JSON **önerisi** alır. Kullanıcı ikinci onayla planın gerçekten açılmasına karar verir. Maliyet, belirsiz çağrı ve kanıtın modellenmesi gelecekte ticari ürüne fikir verebilir; çok kullanıcılı veri, hesap, reklam, abonelik, ödeme veya ticari onboarding yapılmadı. ADR-017 korunur.

### 2026-11-18 — GEL-013 yerel Meczup geri bildirim raporu
- Kişisel Atölye'de kullanıcının açtığı çok odalı planın mevcut oda/ajan çalışma çıktısı, bağımsız teslim incelemesi ve sonraki sahibi/kullanıcısı salt-okunur raporlanır. Çok kullanıcılı rol, hesap/abonelik, oturum aşırı veri izolasyonu veya ticari onboarding yapılmadı; ileride ticari ürün için ayrı tasarım gerekir (ADR-017).

### 2026-11-18 — GEL-014 Meczup sohbet güvenli istek sonuçları
- Kişisel Atölye'de sonucun belirsiz kaldığı ağ durumunda ücretli Gemini isteminin otomatik tekrarını önleyip başarılı istemi eski yanıttan karşılamak ve isteğin durumunu görünür kılmak geliştirildi. Gelecekte çok kullanıcılı ticari güvenilirlik için düşünülür; hesap, ödeme, fatura sağlayıcısı, çok kullanıcılı güvenlik veya ticari onboarding **kodlanmadı** (ADR-017).

### 2026-11-19 — GEL-015 gerçek iş durumu odaklı Meczup sohbeti
- **Yalnız kişisel Atölye:** Kullanıcının onaylı tek çok odalı planı, ayrı açık onayla Meczup sohbetindeki ücretli Gemini önizlemesine sınırlı durum verisi olarak eklenebilir. Dosya ve ajanın ham notu gönderilmez; yerel inceleme ücretsizdir. **Ticari çok kullanıcılı hesap, ödeme, onboarding ve işletme araçları geliştirilmedi** (ADR-017). Olası ticari uyarlama için ayrı kullanıcı/rol izolasyonu ve ücret kayıt incelemesi gerekir.

### 2026-11-19 — GEL-016 KURGU-04 yerel WebM dışa aktarma
Kişisel Atölye'deki mevcut KURGU-03 gerçek sentetik/izinli WAV akışından, sadece kullanıcının isteğiyle tarayıcı tarafında WebM görüntü+ses kaydı kodlama adayı. Sağlayıcıya dosya gönderme, bulut video kredisi, otomatik yayın, ticari hesap, ödeme, onboarding veya çok kiracılı yetki geliştirilmedi (ADR-017). İleri aşamada MP4/codec lisansları, mobil depolama/izinler ve cihaz kalitesi ayrı analize konu.

### 2026-11-19 — GEL-017 KURGU-05 gerçek WebM eser taslağı
Kişisel Atölye'de yerel gerçek video çıktılarını ayrı insan seçimiyle mevcut eser/yedek/oda taslağı düzenine bağlama ve kaynak SHA izini tutma geliştirildi. **Dış dosya gönderimi, sağlayıcı kredisi, para transferi, ticari abonelik/onboarding veya çok kullanıcılı erişim eklenmedi** (ADR-017). Genel ticari ürün için çok kullanıcı veri izolasyonu ve boyut/depolama tahsisi ayrıca tasarlanmalı.

### 2026-11-19 — GEL-018 KURGU-06 yerel gerçek WebM insan incelemesi
Kişisel Atölye'de var olan Eser Merkezi zaman kodlu yorum ve Kurgu oda işleri üzerinde açık kullanıcı eylemiyle kaydedilmiş videoyu oynatıp yorumlama ve istenirse odaya düzeltme iletme eklendi. Ticari çok kullanıcılı/ödeme/abonelik, üçüncü taraf video sağlayıcısı, otomatik yayın veya medya analizi için yeni yetki yoktur (ADR-017). Android WebView codec, pil/bellek, gerçek sanat dosyası ve haklar ayrıca kabul edilir.

### 2026-11-19 — GEL-019 KURGU-07 yerel videoya elle doğrulanmış SRT
Kişisel Atölye'de insanın kaynak sesin son karışımına göre düzenlediği SRT'yi mevcut 320×180 gerçek WebM karelerine yerel olarak yazma ve SRT'yi SHA-256 ile eserde saklama eklendi. Dış ASR/çeviri/model, otomatik telif tahmini, ücret, yayın, çok kullanıcılı onboarding veya ticari abonelik izni eklenmedi (ADR-017). Genel ürün için ses/metin mahremiyeti, kaynak izinleri, cihaz codec/UTF-8 kapasitesi ve çok kullanıcılı dosya izolasyonu ayrıca gerekli.


### 2026-11-20 — GEL-006 kişisel hedef ve görev bağlantısı
- **Kişisel durum:** Hedef sözleşmesi, adım planı, kanıtlı onay bağlantısı ve kullanıcı eylemiyle yeni şirket görevi açma geliştiriliyor; cihaz kabulü yapılmadı, gerçek otonom iş yürütücüsü yok.
- **Ticari hipotez:** Onaylı görev kökeni ve doğrulanabilir teslim zinciri ileride çok kullanıcılı üretim işlerinde değer sağlayabilir; pazar kanıtı yok.
- **Genelleştirme farkları:** Çok kullanıcılı erişim ve sahiplik, ödeme/onay sınırları, bağımsız veri alanları, işçi kapasitesi ve cihaz dışı yürütme ayrıca tasarlanmalı.
- **Ticari kod durumu:** YAPILMADI. Kişisel uygulamadaki bu değişiklik ticari ürünü geliştirme izni değildir.

### 22 Kasım · GEL-023 tek kapsamlı kişisel bölüm hazırlığı
Mevcut kişisel ekip işleri ve süreli çalıştırıcıya çok odalı bağlantı, dar model çıktı yetkisi ve tek toplu insan incelemesi eklendi. Yeni ticari hesap, ödeme, reklam ürünü veya SaaS kodu yok. Gelecekte kişisel kapsamın ticari ürüne uyarlanması ayrı inceleme gerektirir. Gerçek yerel JPEG önizlemesinin CSP uyumu düzeltildi; ticari etkisi yok.

### 22 Kasım · GEL-023 kişisel bölüm yayın kararı
Onaylı çok dilli bölüm paketinin mevcut kişisel X/YouTube gizli/TikTok gelen kutusu/elle teslim takvimine tek kararla bağlanması ve mükerrer kapsamın engellenmesi eklendi. Hazırlık durum kartı form taslakları korunarak yenilenir. Ticari kod, müşteri hesabı veya yeni reklam harcaması yetkisi yok.

### 22 Kasım · GEL-023 kişisel YouTube dil aktarımı
Yeni kişisel bölüm kararına özgü dil metadata alanları, ayrı gerçek SRT izi, kalıcı belirsiz aktarım kontrolü ve yedek dönüşünde duraklama eklendi. Eski karara yetki genişletilmez. Ticari kod/ödeme/SaaS yok. CI medya bağımlılıkları tamamlandı; ticari etkisi yok.

### 22 Kasım · GEL-023 inceleme/kira dayanıklılığı
Başarısız toplu inceleme isteğinden sonra yerel durum yenilenmesi sürdürülür; YouTube ardışık doğrulamalarının kirası uzatılır. Ticari etkisi yok. Ortam kesintisinden sonra kısa GitHub devam kaydı ve gerçek CI kanıtları güncellendi.

### 22 Kasım · GEL-023 geç insan incelemesi
Süresi dolan üretimde tamamlanmış/geçerli dosyanın tek toplu insan kabulü korunur. Yeni model yetkisi veya harcama verilmez; tarihsel tarife ile gelecekteki çağrı tarifesi ayrılır. Ticari etkisi yok.

### 22 Kasım · GEL-023 kişisel YouTube görünürlüğü
Tek bölüm kararında isteğe bağlı, bütün dil izlerinden sonra kamuya açma ve yeni dış işleri durdurma eklendi. Varsayılan gizlidir. Ticari hesap/ödeme/reklam kodu yok. Gerçek hesap kabulü bekler.

### 22 Kasım · GEL-023 eşzamanlı toplu kabul ve yayın zamanı
Karar ortasında okuma ve son adım hatasında geri alma gerçek HTTP testleri eklendi; tarayıcı tam kabul yanıtını doğrular. YouTube erken kamuya yayın engeli sınandı. Ticari etkisi yok.

### 22 Kasım · GEL-023 Instagram yerel aktarımı
Kişisel profesyonel Instagram/Facebook Sayfası bağlantısından yerel MP4 aktarımı, kayıp yanıt ve son yayın öncesi kaynak/iptal kontrolü eklendi. Ticari ürün kodu yok. TikTok'un denetlenmiş istemci koşulu kişisel kapsamın tamamlanmış özelliği gibi sunulmadı; ticari ürün kararı verilmedi.

### 22 Kasım · GEL-023 kişisel yayın ölçümü ve kanıtlı analiz
Kişisel YouTube bölüm kararına isteğe bağlı, sınırlı 1/3/7 takvim günü okuması ve mevcut analiz görevi/insan teslimi eklendi. Aynı eserin sonraki analiz önizlemesi yalnız SHA-doğrulanmış gözlemleri alır. Eski yetki genişlemez. Android saat dilimi fallback bağımlılığı eklendi. Ticari ürün, müşteri hesabı, ödeme/SaaS veya reklam harcaması kodu yok; ticari uyarlama kararı verilmedi.

### 22 Kasım · GEL-023 kişisel aynı-video kurtarma ve kanıt bütünlüğü
Mevcut kişisel YouTube yayın kartına aynı izleri yeni sınırlı kararla kontrol ve yalnız özgün public kapsam için ayrı isteğe bağlı yeniden kamuya açma eklendi. Yeni video/altyazı POST'u veya ölçüm/reklam yetkisi açılmaz. Ölçümde gerçek kamuya yayın gözlemi ve hafıza üzerinden kanıt atlamama sertleştirildi. Ticari ürün/hesap/ödeme/SaaS kodu yok; ticari etkisi yok.

### 22 Kasım · GEL-023 analiz kanıtının çağrı anı kontrolü
Önizleme sonrası değişen ölçüm dosyası ücretli çağrı açamaz veya eski yanıtı güncel kanıt diye kaydedemez. Ticari etkisi yok. Bir başarısız ölçüm tarayıcı senaryosu gerçek kart/API ayrıntısıyla incelenir; başarı iddia edilmez.

### 22 Kasım · GEL-023 kişisel uzun çeviri ve seçili düzeltme
Mevcut kişisel oda/iş/teslim çalıştırıcısına kaynak ve sözlük kimlikli uzun metin/SRT parçaları, tek birleşik teslim, başarılı parçaları koruyan iki ek düzeltme sınırı ve tek atomik insan kabulü eklendi. Yeni genel menü/görev sistemi veya dış yayın/reklam/ödeme yetkisi yoktur. Ticari kod geliştirilmedi; ticari etkisi yok.

### Çeviri başlatma ve erişilebilir parça seçimi kontrolü
Önizlemeden sonra hedef dil çıktısı başka bir işlemde değişmişse çeviri, yeni hedef/iş kaydı bile açmadan reddedilir. Düzeltme onayından önce değişen gerçek kaynak için ek negatif test geçti. 17 odaklı çeviri testi başarılı; toplam yerel son eski kaynak 565 testten geçti, yeni tam koşu/CI bekler. Parça seçimindeki erişilebilir ad, mevcut alan yardımcısının üstüne yazma davranışına uygun olarak görünür etiketle aynı kaynaktan verilir. Ticari etkisi yok.

### 23 Kasım · GEL-023 çeviri/ölçüm arayüzü ve telefon kabulü
Çeviri listelemesinin gerçek HTTP yolu ve güncellenmeyen yayın/ölçüm kartları düzeltildi. Formlar korunarak hafif durum yenilemesi kullanılır; bu sorgu kaynak doğrulanmış gibi davranmaz. Telefon onayı aynı çeviri dil çıktısına ve kaynak/çıktı dosya çiftine bağlandı; bağımsız denetim şartı korunur. Üslup/yöntem bağlamı ve kısa durum yanıtları tamamlandı. Ticari etkisi yok; ticari ürün/ödeme/reklam kodu yok.


- 23 Kasım 2026 · GEL-023: Kişisel bölüm penceresinde uzun yayın metinlerini dar ekrana sardırma ve sentetik çeviri çağrı tanısı. Ticari etkisi yok; ticari kod/hesap/yetki eklenmedi.

- 23 Kasım 2026 · GEL-023: Asenkron tarayıcı kabul beklemelerinin gerçek API sonucu üzerinden sınanması. Ticari etkisi yok; yalnız kişisel test kanıtının doğruluğu düzeltildi.

- 23 Kasım 2026 · GEL-023: Kişisel bölüm olayı→mevcut organik kampanya/oda teslimi; süreli yerel izin ve benzersiz olay kaynağı. Ticari uygulama/hesap/reklam API'si eklenmedi. Olası ticari uyarlama ayrı yetki ve kaynak modeli incelemesi gerektiren fikir düzeyinde.

- GEL-023 organik olay dosyası iş girdisi olarak tutulur; uzman çıktısı/teslim diye etiketlenmez ve ek kullanıcı kabulü oluşturmaz. Ticari etkisi yok.

- GEL-023 olay durum sorgusu tablette tam bağlam yerine küçük özet döndürür; gerçek kapsam doğrulaması korunur. Ticari etkisi yok.

- 23 Kasım · GEL-023: Mevcut kişisel oda işindeki kaynak girdisini açık model/maliyet kapsamıyla özgün çok dilli metin ve gerçek altyazılı kesit üretimine, tek insan incelemesine ve kaynak bağlı mevcut yayın defterine aktarma. Yeni ticari hesap/reklam/ödeme/çok kullanıcılı kod yok. Olası ticari uyarlama ayrı kapsam, erişim ve maliyet modeli incelemesi gerektiren fikir düzeyinde tutulur.

- GEL-023: Başlamış üretimde yenilenen görev seçimi başarılı başlangıç/inceleme bağlantısını silmez; yalnız bekleyen kapsam önizlemesi geçersizleşir. Ticari etkisi yok.

- 23 Kasım 2026 · GEL-023 (0.83): Rues orkestra yönlendirmesi (3 kademe model, %99 ücretsiz freni, bağımsız JSON denetçi, tek tık `DEVIR` devir özeti ve ES-07 uydurma/aşırı güven regresyon takımı), Boyalı Kare + Cinecode 2.5D video motoru (PCM vuruş haritası, 2 kare onayı, atomik `-14/-16 LUFS` FFmpeg MP4, 6 soruluk jüri), genel OAuth PKCE + MCP üretim bağlayıcısı, etkileşimli YouTube ekleri (`publishAt`, kapak/seri `PL...`, tek dil SRT onarımı, ölçüm sürdürme), çapraz eser seri büyüme/bütçe tavanlı reklam planı (otomatik harcama yok), Android `network_security_config.xml` sertleştirmesi ve modern 3 boyutlu dokunsal arayüz dokunuşu eklendi. **Yalnız kişisel Meczup Atölye içindir; ticari kod, çok kiracılı hesap, ödeme/abonelik, SaaS veya canlı reklam harcaması eklenmedi.** Olası ticari uyarlama için çok kullanıcılı kota/OAuth izolasyonu, rol/harcama limitleri ve lisans incelemesi gerekir (yalnız fikir düzeyinde).
- 23 Kasım 2026 · GEL-023 (imzalama öncesi son eksikler): MCP OAuth PKCE arayüz girişi, bölüm editörü "Sıradaki tek adım" yönlendirme kartı + hızlı geçiş düğmeleri, yapısal yarışma/fırsat alanları (öncelik, AI koşulu, ücret, telif) + 7/3/1 gün tekil hatırlatıcı, Meczup Kitabı / Tam Bölüm iş akışı şablonları ve Android açılış ekranı tasarım dokunuşu eklendi. Ticari etkisi yok; ticari kod/hesap/ödeme eklenmedi.



### 2026-11-25 — GEL-024 / 0.84-test.1 Yaşayan Atölye
- **Kişisel Atölye’de gerçek değişiklik:** Kalıcı şifreli kasa (`AndroidKeyStore`/AES-256-GCM), `Ben ↔ Meczup ↔ Oda ↔ Ajan` canlı hiyerarşisi + tek onay paketi, 3-katmanlı klasör havuzu ve FFmpeg’siz tablette 2.5D sesli `.webm` stüdyosu kodlandı ve otomatik testlerden geçti (`feature/GEL-024-yasayan-atolye-084`, taslak PR #47). Fiziksel kabul açık.
- **Ticari ürün için olası değer (hipotez):** Şifreli anahtar kasası, oda/ajan klasör disiplini ve masaüstü yazılım gerektirmeyen tablet içi 2.5D sesli video akışı, bağımsız üreticiler için çekici olabilir.
- **Genelleştirme farkı:** Çok kiracılı kullanıcı/dosya/anahtar izolasyonu, bulut/yerel depolama sınırları ve sağlayıcı kullanım koşulları ayrı tasarım gerektirir.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-01 — GEL-025 / 0.85-test.1 Yaşayan Otomasyon (`K1–K17`) ve Telif Takip Fikri (`K3`)
- **Kişisel Atölye’de gerçek değişiklik:** `K1–K17` kararları doğrultusunda kalıcı bağlantılar (`remember=True`, 1-tık OAuth2 PKCE, otomatik token yenileme + Meta 60 günlük uzatma, Android otomatik başlatma + `BootReceiver`, telefon HTTP kalıcılığı), K1 hibrit oda/Meczup denetimi, K4 3-katmanlı otonomi & aylık/eser bütçe sınırı & doğrudan Gemini Pro sohbeti & tek yayın-takvim onayı, K13 Mühürlü Kitap Kalkanı, K6 Rues **0-token** kademeli model yönlendirme (Meczup en güçlü canlı Pro; oda/ajanlar iş ağırlığına göre Pro/Flash/Flash-Lite; doğrudan oda/ajan işinde otomatik veya manuel model seçimi) + yerel Ollama (`local_openai`), K7 sıfır fazla üst düğme (K4/K14 Yönetim ve bütçe içinde, özel gün/yorumlar Yayın takvimi altında), K9 arka planda 6 Şubat/özel gün (Pro, 0 mükerrer) + günlük akış (Flash, 0 israf) + canlı yorumlar (Flash-Lite) doğrudan MatePad **Bugün → Onay bekliyor** ve Telefon **Onay** kutusuna, K10 çoklu sosyal hesap/oda eşlemesi, K11 global dil stratejisi + Gemini TTS WAV dublaj, K12 `1..8` konuşmacılı (solo dahil) kurgu ve K14 ev dışından telefon yönetimi (Tailscale/HTTPS + birleşik onay/talimat) kodlandı ve otomatik testlerden geçirildi (`feature/GEL-025-yasayan-otomasyon-085`).
- **Mevcut yetenek tekrar kullanılabilir mi?** 3-katmanlı otonomi politikası (`autonomy_policy`), 0 ekstra tokenli kademeli model seçimi (`choose_zero_token_stage_model`), çoklu sosyal hesap + OAuth PKCE yenileme katmanı (`social_accounts`), arka plan yaşayan marka/yorum motoru (`character_engine`, `community_sync`), global dublaj/altyazı seçicisi (`dubbing_studio`) ve mobil uzaktan onay/talimat kutusu mimari olarak kişisel çekirdekte olgunlaştı.
- **Ticari ürün için olası değer (hipotez):** Kişisel Atölye sorunsuz hâle geldikten sonra ticari sürüme geçildiğinde: (1) her üreticinin kendi 3-katmanlı bütçe/onay eşiğini belirleyebilmesi, (2) "bir kez bağla, kalıcı kalsın" OAuth/çoklu hesap yönetimi, (3) marka sesi/özel gün/yorum otomasyonu, (4) şiir-şarkı vs sohbet içerikleri için ayrışan global dil stratejisi, (5) telefondan tek tık onay/talimat ve (6) ileride eklenecek **Telif Takip Ajanı (`K3`)** yüksek ticari farklılaştırıcı adaylarıdır.
- **Başka kullanıcıya genelleştirme farkı:** Ticari çok kullanıcılı üründe OAuth uygulama onayları (Google/Meta/X/TikTok review), kullanıcı başına şifreli kasa/tenant izolasyonu, merkezi HTTPS tünel/relay güvenliği (Tailscale yerine), platform hız sınırları, ödeme/abonelik ve telif hukuku sorumluluk sınırları ayrıca tasarlanmalıdır.
- **Henüz bilinmeyenler:** Müşteri segmenti, fiyatlama, platform API onay maliyetleri ve bulut barındırma ekonomisi henüz analiz edilmedi.
- **Ticari kod durumu:** YAPILMADI (`K15` ve `ADR-017` uyarınca sıfır ticari kod; kişisel Atölye eksiksiz olana kadar yalnız proje notu olarak tutulur).
- **Gelecek analiz kararı:** Arşivle ve kişisel 0.85-test.1 kabulünden sonra değerlendir; geliştirme izni sayılmaz.

### 2026-12-03 — Son hal S1 + S2 + S18: güven sistemi, her zaman onay listesi, oda karnesi
- **Kişisel Atölye’de gerçek değişiklik:** Onay yükünü azaltan güven birimi (içerik türü × platform; düzeltmesiz onay dizisinden öneri, tek dokunuşla geri alma, olumsuz tepkide kendiliğinden geri çekme), kullanıcının onayladığı 10 sınıflık "her zaman onay" denetimi (yerel, 0 token) ve oda/ajan karnesini besleyen tek ölçüm defteri (`trust_system.py`) kodlandı.
- **Ticari ürün için olası değer (hipotez):** "Kendi kendine güven kazanan otomasyon" ve şeffaf karne, çok kullanıcılı üründe onboarding'in yerine geçebilecek ölçülebilir bir güven modeli olabilir.
- **Başka kullanıcıya genelleştirme farkı:** S2 sezgileri Türkçe ve bu kanalın içerik türlerine göre; dil, sektör ve hukuk bölgesine göre ayrı kural setleri gerekir.
- **Ticari kod durumu:** YAPILMADI (`K15`, `ADR-017`).

### 2026-12-04 — Son hal S16: uygulama içi kabul sihirbazı
- **Kişisel Atölye’de gerçek değişiklik:** Kurulumdan sonra Atölye sahibi 107 adımlık kabul listesinde engellemeyen bir panelle yürütüyor (Yap / Gördün mü? · Evet / Hayır / Not); sürüm, cihaz, zaman ve Atölye’nin kendi kanıtı kendiliğinden ekleniyor, adım sırasındaki hatalar o adıma bağlanıyor, yarım oturum kaldığı yerden sürüyor; sonunda rapor ve onaylı GitHub hata taslakları. Android yerel çökmeleri de hata kaydına giriyor.
- **Ticari ürün için olası değer (hipotez):** Sürüm başına "kullanıcı kabul oturumu" ve otomatik kanıtlı hata taslağı, destek yükünü azaltan bir ürün özelliği olabilir.
- **Başka kullanıcıya genelleştirme farkı:** Adım listesi bu kanalın eserlerine (Eşik, İz ve Gölge) ve cihaz düzenine (MatePad + telefon + istasyon) göre yazıldı; genel üründe adımlar kullanıcının kurulumundan üretilmeli.
- **Ticari kod durumu:** YAPILMADI (`K15`, `ADR-017`).

### 2026-12-06 — GEL-026 planlaması: kendi kendini geliştiren hafıza, esin mekanizmaları ve kişisel üretim hatları
- **Kişisel Atölye'de planlanan değişiklik (henüz kodlanmadı):** `SON_HAL.md` 8f (`M10`–`M21`) kapanışından hemen sonra ara kurulum yapılmadan uygulanmak üzere `GEL-026` belgelendi: düzenleme `diff`lerinden kural + altın örnek çıkarma, 5-iş karne kapısı ve otomatik geri çekme, gece uykusu öğrenmesi (`nightly_backup`), klasör başı `DURUM.md` özeti, etiketli kütüphane ve başarısız istem kara listesi, sahne kilidi (`Keep + Split`), ön-klişe yıkma + 0-token yayın öncesi teknik denetim (`Safe-Zone`, Türkçe karakter, kontrast) ile kişisel ekonomik bağımsızlık için 4 kişisel üretim yeteneği (dijital ürün/PDF paketi, çoklu konsept/niş hesap üslubu, zamanlı Gmail bülteni ve sektör/şikayet analizi → İş Birlikleri teklif taslağı).
- **Ticari ürün için olası değer (hipotez):** Düzenleme farklarından kendi becerisini güncelleyen hafıza mimarisi, yayın öncesi otomatik güvenli-alan denetimi ve 4 hazır üretim şablonu ileride başka yaratıcı/girişimci kullanıcılara sunulabilecek yüksek değerli şablon adaylarıdır.
- **Başka kullanıcıya genelleştirme farkı:** Çok kiracılı kullanıcı/veri/anahtar izolasyonu, platform bazlı pazar yeri entegrasyon izinleri, abonelik/fatura ve hukuki sorumluluk sınırları ayrı analiz gerektirir.
- **Ticari kod durumu:** YAPILMADI (`K15`, `ADR-013`, `ADR-017` uyarınca sıfır çok-kullanıcılı SaaS/abonelik kodu; planlanan 4 üretim hattı yalnız kişisel Atölye içindir).

### 2026-12-06 — M10 (Gelişim ekranı) + GEL-026-A4 (Model öğrenme merdiveni)
- **Kişisel Atölye'de gerçek değişiklik:** `GEL-026-A4` (`66d087e`) ile `model_learning.py` içindeki ölü `tier == 'strong'` koşulu tamir edildi, yaratıcı işler sabit tutulurken mekanik işler ve oda denetimi `Flash-Lite → 0-token yerel şablon` merdivenine bağlandı; `meczup_planner.py` Pro-altı kademe seçimi ve öğrenme karnesi kazandı. `M10` ile Gelişim ekranındaki eski 18 Kasım statik kayıt listesi ve elle not formu kaldırılıp canlı `/api/gelisim-durumu` öğrenme basamakları, `S28` dokunuş karnesi, Sonraki tur kutusu ve Hata kaydı tek yerde birleştirildi; `Meczup'un Hafızası` 4 katmanlı hafızayla birleşti.
- **Ticari ürün için olası değer (hipotez):** Kullanıcının model maliyet/şablon inişini ve sistem hata/dokunuş karnesini tek sade ekranda şeffaf görmesi, gelecekte çok kullanıcılı üründe güven ve maliyet anlatımı için referans olabilir.
- **Başka kullanıcıya genelleştirme farkı:** Başka kullanıcılarda model katman adları, yerel şablon kuralları ve gizlilik/maliyet eşikleri kiracı politikasına göre ayrılmalıdır.
- **Ticari kod durumu:** YAPILMADI (`K15`, `ADR-013`, `ADR-017` uyarınca sıfır ticari kod; değişiklik yalnız kişisel Atölye içindir).

### 2026-12-06 — M11 (Eserler ekranı) + M25 (Rutinler kaynak süzgeci)
- **Kişisel Atölye'de gerçek değişiklik:** Eser merkezi 4 öğeye (`Sıradaki işlem`, `Durum`, `Dosyalar`, kapalı `Diğer`) sadeleşti; teknik JSON/tanı indirmeleri kapalı katmanlara taşındı; `Eseri sil` ve ≥3 günlük boş eserler (`Senfoni` örneği) için Bugün/Telefon'da tek dokunuşla geri alınabilen `Sil` / `Geri al` (`owner_actions.bos_eser`) eklendi. Rutinler'de Meczup'un yararlı bulduğu kaynaklar üste, diğerleri kapalı `Diğer kaynaklar (N)` altına alındı; fırsat bağlantısı Meczup notuyla tek dokunuşa indirildi; bildirim başlıkları ve son tarama tarihi Türkçeleşti.
- **Ticari ürün için olası değer (hipotez):** Kalabalık eser/kaynak listelerinin tek katmanlı önceliklendirme ve geri alınabilir otomatik temizlik önerileriyle sadeleşmesi, gelecekte çok kullanıcılı üründe bilişsel yükü azaltan tasarım deseni olarak kullanılabilir.
- **Başka kullanıcıya genelleştirme farkı:** Korunan eser listesi (`Eşik`, `Tecrit`, `İz ve Gölge`, `Ses ve Yankı`) ve 3 günlük boş-eser eşiği bu Atölye'nin eser adlarına ve çalışma ritmine göre belirlendi; başka kullanıcılarda eser yaşam döngüsü kuralları ayrışmalıdır.
- **Ticari kod durumu:** YAPILMADI (`K15`, `ADR-013`, `ADR-017` uyarınca sıfır ticari kod; değişiklik yalnız kişisel Atölye içindir).


### 2026-12-12 — ADR-026 depo düzeni (tek `main`, arşiv etiketleri)
- **Kişisel Atölye'de gerçek değişiklik:** Kod değişmedi; yalnız GitHub düzeni ve devir belgeleri (PR #49 `main`e, eski dallar `arsiv/` etiketlerine).
- **Ticari kod durumu:** Ticari etkisi yok; ticari kod YAPILMADI.

### 2026-12-14 — Yol haritası A düzeltmeleri, 25, 29, 26, 27 (SON_HAL 8h)
- **Kişisel Atölye'de gerçek değişiklik:** hata kaydı, sihirbazda Geri, boş pencere nedeni, ses tarifesi, metin kesme, kart sadeleştirme, alaka süzgeci, sayı tutarlılığı, gece yedeği yeniden denemesi, Termux betiği, tasarım düzeni; model çağrısı tavanı, masaüstü paketi, Paylaş menüsü, yayın öncesi hak kapısı.
- **Ticari kod durumu:** Ticari etkisi yok; ticari kod YAPILMADI.

### 2026-12-14 — Yol haritası 19–24, 28 (SON_HAL 8h)
- **Kişisel Atölye'de gerçek değişiklik:** arayüz turu, aynı olay tek kart, görülüp geçilen kart önerisi, ekran bütçesi, "Bu sürümde ne değişti", Termux ile tek dokunuşla güncelleme, aylık öneri paketi → GitHub işi.
- **Ticari kod durumu:** Ticari etkisi yok; ticari kod YAPILMADI.

### 2026-12-14 — Yol haritası 8: eser belirsizse Atölye işe ad verir (SON_HAL 8h)
- Kişisel Atölye'de sohbetten verilen işte eser belirsizse yeni eser açılır, adını talimattan Atölye verir, sahibe söylenir ve ad satırdan değişir.
- Ticari ürün etkisi: yok (kod değişikliği yalnız kişisel Atölye'de).

### 2026-12-14 — Yol haritası A-Ek 34–38 (SON_HAL 8h)
- **Kişisel Atölye'de gerçek değişiklik:** temiz kurulumda yedekten geri yükleme ve gerçek hata nedeni, gece öğrenmesinde model çağrısı kilit dışında, PDF kaynakları ajana ulaşır, onaylı uzman çoklu yolda korunur, satış sözü tek başına PDF ürün kuralı açmaz.
- **Ticari kod durumu:** Ticari etkisi yok; ticari kod YAPILMADI.

### 2026-12-13/14 — GEL-027 (v2) ve ADR-028: Yaşayan Hafıza Sarayı, kendiliğinden belirginleşen iş sınıfları ve `0 token` yerel bilgi / kural mimarisi
- **Kişisel Atölye'de planlanan mimari yön (yalnız belge/tasarım, henüz kodlanmadı):** `PR #49` ve `PR #50` (`335583e`) üzerinde doğrulanan 5 çalışma zamanı düzeltmesi (`A-Ek`), sabit şablonlar yerine işin kendi amacı/verisiyle doğup belirginleştiğinde yerleşen yaşayan iş sınıfları, kalıcı `SQLite FTS5` yerel bilgi kasası, 10 odada *"önce kendi kasana bak"* yerel önceliği, `0 token / 0 $` açık veri kapıları (`Wikipedia/Wikidata`, `OpenAlex`, `Crossref`, `arXiv`) ve doğrudan ölçülebilir `Alak — Asr — İnşirah` yerel kuralları (`C-Ek`) ile ileri aşama şema konsolidasyonu (`D`) `GEL-027` v2, `ADR-028` ve `Kuruluş Felsefesi §9` altında belgelendi.
- **Ticari ürün için olası değer (hipotez):** Sabit sektör şablonları veya büyük gömülü veri paketleri yerine, kullanıcının işleri olgunlaştıkça kendi sınıf hafızasını ve yerel `FTS5` bilgi kasasını büyüten düşük API maliyetli mimari, ileride farklı disiplinlerden üreticilerin kendi kişisel çalışma ortamlarını kurabilmesi için güçlü bir tasarım hipotezidir.
- **Başka kullanıcıya genelleştirme farkı:** Çok kullanıcılı veri/hesap yalıtımı, kiracı bazlı hesaplama güvenliği, abonelik/kota faturalandırması ve kurumsal uyumluluk ayrı analiz ve açık yeni kullanıcı kararı gerektirir.
- **Ticari kod durumu:** YAPILMADI (`K15`, `ADR-013`, `ADR-017` uyarınca sıfır ticari kod; yalnız kişisel Atölye mimari analizi ve uygulama planı belgelendi).

### 2026-12-22 — L23: yaşayan hafıza (PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** klasörlerin içeriği kalıcı aranabilir dizinde, odalar işe başlarken önce buraya bakar; kaynağı olmayan iddia "doğrulanmalı", zamana bağlı bilgi son geçerlilik tarihli; açık veri kaynakları modelsiz aranır; benzer işler birikince iş sınıfı kendiliğinden belirginleşir ve tek dokunuşla dağıtılır.
- **Ticari ürün için olası değer (yalnız fikir):** Şablonsuz başlayıp kullanıcının işlerinden kendi sınıflarını çıkaran hafıza.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-23 — Düzeltme aşaması: kayıt (ADR-029, ADR-030), A16, A15 (PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** kararlar ve iki incelemenin özeti depoda; veritabanı kilidi tutulurken modele ve ağa çıkılmaz, model cevap vermeyince kalıp metin yazılmaz; yeni cihaz yedeği kabul eder.
- **Ticari kod durumu:** Ticari etkisi yok; ticari kod YAPILMADI.

### 2026-12-23 — Meczup hangi işten söz edildiğini anlar: A14, A12, A7 (ADR-031, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** iş ve eser adının bir parçasıyla bulunur; belirsizse sorulur, cevabı öğrenilir; "onu demedim" geri alır; getirilen metin bilinir ve modelsiz gösterilir.
- **Ticari ürün için olası değer (yalnız fikir):** Kullanıcının kendi söz dağarcığını sorduğu sorulardan öğrenen, modelsiz çalışan anlama katmanı.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-23 — Meczup ne istendiğini anlar: A1–A6, A13 (ADR-031, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** günlük söz bekleyen işe dokunmaz, yeni emir yeni iştir, yeni konu yeni eser açar, araştırma isteği iştir; kural emin değilse zaten yapılan sohbet çağrısında modele sorulur, karar sahibin; cevabı öğrenilir.
- **Ticari ürün için olası değer (yalnız fikir):** Dilin yapısından karar veren, emin olmadığında soran niyet katmanı.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-23 — Dışarı çıkan yazının ve kitabın kapıları: A8–A11, C6 (ADR-031, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** kitap koruması eserin adına değil metne bakar ve bütün çıkışlarda aynıdır; dinî hüküm taşıyan yazı güven olsa da sahibe gelir; karar ve kayıt adı söylenen esere yazılır.
- **Ticari ürün için olası değer (yalnız fikir):** Yayımlanmamış metni parmak izinden tanıyıp hangi yoldan çıkarsa çıksın tutan koruma.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-23 — Öğrenme ve kayıt gerçek metinden: B13 (PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** Meczup'un yürüttüğü işte teslim kaydına ajanın yazdığı metin geçer. Düzeltmeden çıkan kuralın örneği, ödeme vadesi, "Sonraki tur önerisi" ve durum kartı oradan beslenir.
- **Ticari ürün için olası değer (yalnız fikir):** Kullanıcının düzeltmesinden, öncesi ve sonrasıyla birlikte kural çıkaran öğrenme.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-23 — Defterler ve tek nüsha: C12, C4 (ADR-032, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** her ajanın, odanın ve Meczup'un okuduğu bir defteri var; tek düzeltme başka eserlerde de uygulanır; dosyalar kopyalanmaz, bağlantıyla görünür.
- **Ticari ürün için olası değer (yalnız fikir):** Kişiden ekibe, ekipten bütün kuruma yükselen, sahibinin söyleyerek yönettiği kurallar.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-23 — Odanın kendi verisi ve tekrar: B10, B11, B12, B8'in kuralı (ADR-033, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** her oda işe kendi kaydıyla başlar; model yokken elindekini getirir; aynı iş ve aynı soru ikinci kez modele gitmez; öğrenilen plan devreye girer; kaydı istemekten ibaret iş modelsiz yapılır.
- **Ticari ürün için olası değer (yalnız fikir):** Model çekilince de işe yarayan, kullanıldıkça daha az model harcayan odalar.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Hafıza sohbette, modelsiz cevap: B5, B9 (ADR-034, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** Meczup eski konuşmaları ve bilgi kasasını sohbette görür; model yokken ve kota doluyken kendi kaydından, rakamdan, kasadan ve açık kaynaktan cevap verir; bulamazsa söyler ve model açılınca döner.
- **Ticari ürün için olası değer (yalnız fikir):** Bağlantı ya da kota kesilince susmayan, bilmediğini söyleyip sonra dönen yardımcı.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Dört ilke: B1–B4 (ADR-035, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** yarım iş birikince yeni öneri durur, bekleyen hatırlatılır; ücretsiz kotadan sahibin payı ölçülerek ayrılır; çelişkide resmî ve akademik kaynak haberin önündedir; Meczup çelişkiyi söyler; model yokken söylenen karar sonradan sorulur.
- **Ticari ürün için olası değer (yalnız fikir):** Kullanıcının dikkatini ve kotasını koruyan, her fikri onaylamayan yardımcı.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Modelsiz hüküm, kararın yeri, geri alma (ADR-036, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** Meczup model yokken kayıttaki iki sayıyı ve sahibin koyduğu sınırı karşılaştırır, eski sözlerden yaş, sınıf ve süre hesaplar; seriye ve her yere söyleyerek karar verilir; sonradan sorulan karar telefonda da bekler.
- **Ticari ürün için olası değer (yalnız fikir):** Kullanıcının kendi kuralını hatırlatan ve dayanağını gösteren yardımcı.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Otuz ajan, sanat yalnız kendi serisinde, kütüphane on odada (ADR-037, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** altı ajan işi örtüşen ajana katıldı, kayıtları taşındı; 17 başlangıç kararı kendiliğinden yüklenir ve ajana ulaşır; sanat dışı işe sanat dili gitmez; her oda önce eldeki dosyaya bakar; düzeltmede önceki teslim bir kez gider.
- **Ticari ürün için olası değer (yalnız fikir):** Alanın kuralını ajanın mesleğinden ayıran yapı: aynı ekip farklı alanda çalışır.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Paylaşmaya yalnız açık evet, ajana söylenen emir (ADR-038, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** "tamam kalsın" ya da teşekkür paylaşma onayı sayılmaz; Meczup başlayamayacağı işi baştan söyler; "Yazar yazsın" denince iş başlar; konusu örtüşen yeni yazıda sorar; altyazı kararı istenen her videoda geçerlidir.
- **Ticari ürün için olası değer (yalnız fikir):** Geri alınamayan işlemde onayı dar okuyan sohbet.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Her platforma kendi metni, üç adımlık kabul (ADR-039, ADR-040, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** aynı metin platformlara kesilip dağıtılmaz; Threads ve Facebook kendi metnini alır; yeni yazılan metin sahibe gösterilmeden çıkmaz. Kabulde sahibe üç adım düşer, panel haritayı örtmez.
- **Ticari ürün için olası değer (yalnız fikir):** Kurulumda sistemin kendini denetlemesi; kullanıcıya yalnız bağlantı ve gerçek bir iş kalması.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-24 — Yerini seçen Meczup, tek paylaşım kartı, kurulum öncesi dört güvence (ADR-041, ADR-042, PR #56)
- **Kişisel Atölye'de gerçek değişiklik:** Meczup nerede konuşacağını kendisi seçer, haber başına tek onay kartı gelir, karttan çıkarılan yerden öğrenir. Kapanan uygulamanın işi hemen sürer; telefon kapısı gerekince açılır; bakarken bildirim gelmez; güncelleme parolası yalnız doğrulanan pakete verilir.
- **Ticari ürün için olası değer (yalnız fikir):** Kanal seçimini kullanıcının geri çevirdiklerinden öğrenen yayın akışı.
- **Ticari kod durumu:** YAPILMADI.


### 2026-12-31 — Zorlama yorumlar ve haber başlıkları çekildi (ADR-061 devamı)
- **Kişisel Atölye'de gerçek değişiklik:** eski sürümün habere uydurduğu fayda odalara kaynak olmaz; haber başlıkları ekranda dizilmez.
- **Ticari ürün için olası değer (yalnız fikir):** Kullanıcıya yalnız sonuca dönüşen bilgiyi göstermek.
- **Ticari kod durumu:** YAPILMADI.

### 2026-12-30 — Dışarıdan geleni önce yerel kod ayıklar (ADR-061)
- **Kişisel Atölye'de gerçek değişiklik:** yeri olmayan bulguya model çağrılmaz; sahibin onay ve retlerinden yerelde öğrenilir; işe yarayan bulgu kalıcıdır.
- **Ticari ürün için olası değer (yalnız fikir):** Kullanıcının kararlarıyla model maliyeti düşen gündem akışı.
- **Ticari kod durumu:** YAPILMADI.

### 2026-11-18 — Dış esin atlası, kişisel Atölye araştırması (kod yok)
- **Kişisel durum:** GitHub üzerindeki [esin atlası](ESIN_ATLASI_ILK_TARAMA_2026-11-18.md) Meczup/Tasarı'nın mevcut yönlendirme, hafıza, kaynaklı araştırma, sürümlü onay ve yaratıcı üretim alanlarında örnekleri inceler. Bu bir **araştırma seçkisidir**, özellik, APK, entegrasyon veya cihaz kabulü değil.
- **Ticari olası değer:** Kaynaktan küçük fikir çıkarma, kaynak/karar kanıtı ve güvenli iş devri başka kullanıcılar için de yararlı olabilir; kanıtlanmış müşteri değeri değildir.
- **Farklar/engeller:** Kullanıcı izolasyonu, medya/telif, kaynak erişimi ve maliyet koşulları gelecekte ayrıca araştırılmalı. Bugün yalnız kişisel uygulamaya odaklanılır.
- **Ticari kod durumu:** YAPILMADI. Yeni ticari görev/ödeme/üyelik geliştirmesi açılmadı.
