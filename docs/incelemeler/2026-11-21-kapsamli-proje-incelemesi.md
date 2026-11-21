# Meczup Atölye kapsamlı proje incelemesi

**21 Kasım 2026 · GEL-021 · Kaynak incelemesi ve geliştirme önerisi**

İncelenen aday, [PR #42](https://github.com/meczupsanat/meczup-atolye/pull/42) üzerindeki `165158c4ab552d276dad83272658c1f5f2ff74ac`. APK'nın uygulama kaynağı `23149e74fb98a99987867786512eaab4bda6a141`. `main` kaynağı `30f0257bb40333daff909ec6696b25e02eb0938c`. İnceleme sırasında uygulama kodu, APK ve ana dal değiştirilmedi. Bu raporun önerileri uygulanmış özellik veya kabul edilmiş yeni ürün kararı sayılmaz.

## 1. Genel değerlendirme

**Atölye'nin eser, dosya, sürüm, görev, teslim ve onay altyapısı ciddi biçimde gelişmiş. Kullanıcının hedefi doğrultusunda az müdahaleyle üretim yapan Meczup deneyimi ise henüz tamamlanmış değil.** Bugünkü temel, kişisel üretimi kayıt altına alan ve pek çok işlemi ayrı ayrı yapabilen bir çalışma sistemi. Kullanıcının görevi tarif edip anlamlı bir sonuç bekleyebileceği bütünleşik çalışma döngüsünde boşluklar var.

Ekrandaki düğmelerin artması bu boşluğun görünür sonucu. Plan önerme, planı aktarma, onaylama, hedefe bağlama, taslak üretme, metin kontrolü, teslim önizleme, ekip denetimine gönderme, insan denetimi, teslim onayı ve hedef durumunu eşitleme ayrı kullanıcı işlemlerine dönüşmüş. Bazı ayrımlar gerçek maliyet ve dış etkiyi koruyor. Bazıları ise sistemin kendi içinde yürütebileceği işi kullanıcıya taşıyor.

391 Python testinin geçmesi önemli bir teknik kanıt. Bu testlerin önemli bölümü veri bütünlüğü, izin, sürüm ve tekrar davranışını ölçüyor. Bu sonuç, Meczup'un iyi bir sahne tasarladığını, gerçek şarkıyı anlamlandırdığını veya kullanıcıya zaman kazandırdığını tek başına göstermiyor. Ürün kabulünü bu ikinci grupta da ölçmek gerekiyor.

**Önerilen yön, mevcut çekirdeği kullanarak bir gerçek hedefin baştan sona daha az elle işlemle tamamlanması.** İlk hedef Eşik'in seçilmiş kısa bir bölümü. Ortak hafıza, yürütücü, teslim ve günlük arayüz bu hedef üzerinde birlikte ele alınmalı. Her yeni fikir için ayrı ekran veya sürüm açılması, bu hedefe göre değerlendirilmelidir.

## 2. Ne amaçlıyoruz?

Meczup Sanat özgün şiir, güfte, şarkı ve anlatıların üretim kimliği. Atölye bu üretimin yanında araştırma, planlama, ekip işi, arşiv, fırsat ve yayın hazırlığını üstlenen kişisel yardımcı olmalı. Kullanıcının yaratıcı iradesi, eserin aslı ve dış etki doğuran kararları korunmalı. Kullanıcı zamanını teknik formlara, aynı bağlamı yeniden anlatmaya ve ekranlar arasında veri taşımaya harcamamalı.

| Üretim hattı | Korunacak amaç | İlk anlamlı doğrulama |
| --- | --- | --- |
| Ses ve Yankı | Özgün eserin düşünceden güfteye, sese, görsele ve dinleyiciye uzanan süreci | Eşik'in gerçek sesinden seçilmiş kısa, izlenebilir ve değerlendirilebilir teslim |
| İz ve Gölge | Sanatçı ve eser anlatıları, üç gerçek katılımcının uzaktan kaydı, gölge/figür/animasyon anlatımı | Üç gerçek sesle anlaşılır kısa bölüm ve kaynaklı sahne çizelgesi |
| Meczup kitabı | Altı bölüm ve 60 şiirlik mühürlü asıl korunurken çalışma nüshasının düzenlenmesi | Gerçek bir şiirin dize, boşluk, Türkçe karakter ve italiklerini koruyan redaksiyon/çıktı |
| Tasarı ve araştırma | Fikri eleştirmek, kaynak incelemek, esin çıkarmak ve küçük deneyle sınamak | Tek kaynaktan kanıtlı bir esin, mevcut yetenekle eşleme ve gerekçeli deney kararı |
| Yayın ve sürdürülebilirlik | Üretimi uygun biçimde hazırlamak, doğru fırsata bağlamak ve sonuçtan öğrenmek | Bir doğru sürümün hak, açıklama, altyazı ve ölçüm planıyla yayın hazırlığı |

Eşik, Tecrit, İç Çöküş, İnsan ve Memleket, Vahdet ve Bekleyiş ve Kalan Ses güncel yaratıcı omurgada korunuyor. On şarkılık süreç anlatısı, derleme film ve şiirlerden onarlı üretim grupları uzun vadeli yöndür. Bu ölçek, bugünkü pilotun tamamlandığı anlamına gelmez.

Koordinasyon yolu kullanıcı → Meczup → oda → ajan ve geri dönüş ajan → oda → Meczup → kullanıcı. Kullanıcı doğrudan oda veya ajana da gidebilir. Normal sohbet kendiliğinden görev başlatmaz. Açık görev kararı, seçilmiş sohbet parçaları veya konuşmada kararlaştırılmış hedef ayrı iş olarak alınabilir.

**Kişisel ve ticari kapsam ayrı.** Kişisel Atölye zaten kurulmuş bir çalışma alanı. Kullanıcıyı yeniden tanıma ve ihtiyaçtan oda kurma bu sürümün gereksinimi değil. ADR-017 bunu açıkça düzeltiyor. Başka üreticilere yönelik kişiselleştirme, lisans, abonelik, reklam ve çok kullanıcı düşünceleri ticari vizyon olarak saklanıyor. Bugünkü kod hedefi kişisel üretim.

## 3. İncelemenin kapsamı ve kanıt düzeyi

Güncel adayın 299 dosyası alındı ve tamamının Git blob özeti doğrulandı. Ağaçta 69 sunucu Python modülü, 14 ön yüz JavaScript dosyası, 56 Python test dosyası ve 95 Markdown belgesi bulunuyor. Ürün pusulası, kuruluş gerekçesi, karar günlüğü, toplu geliştirme planı, 11 sayfalık eski eksik dökümü, GEL kayıtları, sürüm kayıtları ve yeni otonomi belgeleri karşılaştırıldı. Yürütme, bağlam/hafıza, plan, teslim, medya, beceri, araştırma, yedek ve Android başlangıç yolları ayrıca izlendi.

GitHub dal ve PR envanteri çıkarıldı. Güncel entegrasyondan ayrışan araştırma dalı ve 0.69–0.71 alternatiflerinin belgeleri de okundu. Bütün tarihsel dalların her satırına yeniden hata denetimi yapıldığı iddia edilmiyor. Güncel kaynağa taşınmış tarihsel özellikler için mevcut kod ve regresyon esas alındı.

| Kontrol | Bu incelemede elde edilen sonuç | Sınırı |
| --- | --- | --- |
| Python regresyon | **391/391 geçti**, yerelde yeniden çalıştırıldı | Gerçek sağlayıcı ve özgün eser kalitesi çoğunlukla taklit/örnek veriden ayrı |
| Ön yüz | **14 JS dosyasının sözdizimi geçti**, açık sohbet komutu Node testi geçti | Görsel kullanım veya WebView kabulü değil |
| Kalıcı proje kaydı | `check_project_memory.py` geçti | Belge yolu/sürüm/biçim kontrolü, bütün cümlelerin güncellik denetimi değil |
| Beş bağımsız davranış sondası | Eski hafıza sınırı, otonom bağlam eksikliği, varsayılan metin kontrolü, onay bekleme çıkışı ve gelişim kaydı durumu yeniden üretildi | Geçici örnek veritabanı, dış hizmet çağrısı yok |
| Son GitHub CI | [44900171910](https://github.com/meczupsanat/meczup-atolye/actions/runs/44900171910) başarılı | `165158c` üzerinde Python, gerçek 0.64 kodunun örnek veri geçişi, JS ve proje kaydı adımları |
| Chromium | Mevcut 10 senaryo denendi, tarayıcı başlangıcı ortamın `socket() Operation not permitted` hatasında durdu | Bu oturumda **10/10 geçti denemez**. Uygulama adımlarına ulaşan bir başarısızlık saptanmadı |
| Önceki tarayıcı/Android kanıtı | 0.81 sürüm kaydında yerel 10 Chromium ve Android release başarısı mevcut | Bu oturumda Android yeniden derlenmedi. Son CI'nin yeşil olması bu iki kontrolü yeniden çalıştırmış sayılmaz |
| Teslim edilen APK | SHA-256 `9966a8d13518412274da370ac0190459a623b6ffb20d755cc6e7975b98b25f3d` eşleşti | İmza doğrulaması sürüm kaydında. Yerel dosya bütünlüğü cihaz kabulü değil |
| APK içeriği | Arşivdeki erişilebilir 27 uygulama kaynağı/varlığı güncel ağaçla birebir, fark yok | Python modülleri bytecode olarak paketli. Bu kontrol tek başına bütün derlemenin yeniden üretilebilirlik kanıtı değil |
| MatePad / telefon / gerçek eser | Tam 0.81 kabul kaydı henüz yok | Paylaşılan ekran görüntüsü ana ekranı gösteriyor, sürüm ve bütün veri geçişini kanıtlamıyor |

Kaynaklar arasında [0.81 sürüm kaydı](../surumler/0.81-test.1.md), [GEL-020 entegrasyon kararı](../gelistirmeler/GEL-020-birlesik-uretim-ve-064-gecisi.md) ve [yeniden üretilebilir sondalar](kanitlar/audit_probes.py) bulunuyor. Sondalar depo kökünde `python3 docs/incelemeler/kanitlar/audit_probes.py .` ile çalışır. Sonuç [JSON kaydında](kanitlar/audit-probes.json).

## 4. Bugün nerede duruyoruz?

**Güncel teslim adayı 0.81-test.1, paket `sanat.meczup.atolye`, sürüm kodu 81.** PR #42 taslak ve açık. PR #39–#41'in ilgili kodları bu adayda bütünleştirilmiş, ancak bu PR'ların GitHub üzerinde hâlâ açık görünmesi normal bir tarihsel kayıt sorunu. Ana dala birleştirilmiş bir 0.81 yok. Son açık kullanıcı kurulum kaydı 0.64'e ait, 0.81'in toplu cihaz kabulü ayrı kaydedilmeli.

| Alan | Güncel kaynakta bulunan yetenek | Kalan iş |
| --- | --- | --- |
| Normal Meczup sohbeti | Ayrı sohbet kaydı, isteğe bağlı gerçek Gemini, önizleme, yanıt kurtarma, mükerrer çağrı engeli | Yerel kip yalnız kayıt/standart yanıt. Daha doğal günlük giriş ve uzun dönemden ilgili bağlamı bulma |
| Sohbetten talimat | Seçilmiş çoklu parçaları kayda doğrulatma, sürümlü derleme, plan kaynağına dondurma | Doğrudan taslak, çoklu derleyici ve plan yollarının ortak, anlaşılır kullanıcı akışı |
| Koordinasyon | İzinli oda/ajan atama, doğrudan yollar, olay zinciri, sıralı çok odalı plan | Bağlı işin kendiliğinden uygun yürütücüde çalışması ve kontrollü yeniden planlama |
| Plan önerisi | Gemini'den isteğe bağlı, doğrulanan JSON plan önerisi | Öneri bağlamı hedef ve izinli odalarla sınırlı. Eserin tam üretim durumu/varlıklarıyla yetkili planlama |
| Hedef takibi | Süre, izin, adımlar, kalıcı kayıt, lease, checkpoint, taslak ve teslim köprüsü | Sürekli çalışan hedef döngüsü ve tek çalışma izni altında sınırlı iç ilerleme |
| Ücretli taslak | Ayrı onayla bir Gemini çağrısı, eser bütçesi, önceki taslak kontrolü | Hedef düzeyinde ortak tüketim görünümü, bağlam/skill bütünleşmesi, otomatik güvenli yerel adımlar |
| Teslim ve telefon | Dosya/sürüm özeti, güncel denetim, eski kararın reddi, sınırlı telefon yüzeyi | 0.81 gerçek cihaz/telefon oturumu, günlük karar kutusunda bütünleşik sunum |
| Eser merkezi | Dosyalar, metin sürümleri, paket, kaynak izi, yorumlar, görev ve paylaşım kayıtları | Dosya geldiğinde doğru eser/adım önerisi, daha az yeniden seçim ve gezinme |
| Ajan becerileri | Üç hazır talimat becerisi, kullanıcı becerisi, sürüm/fark/onay ve kapsam | Otomatik uygun beceri seçimi, gerçek araç bağlantısı ve ölçülen kalite geri beslemesi |
| Hafıza | Yerel eser/oda/ajan kayıtları, kişisel onaylı ilkeler, bazı yollarda seçili bağlam | Ortak ve tutarlı bağlam oluşturucu, eski ilgili kararı/hata nedenini bulma |
| Esin Atlası | Kaynak, tekil fikir, kanıt, karar ve Crossref künye araması | İzinli kaynak içeriğini okuma, anlamlı esin çıkarma, mevcut kod/deneyle karşılaştırma |
| Günlük rutinler | Kalıcı yerel kuyruk, dosya özeti kontrolü, RSS/Atom, sessiz saat, uygulama içi günlük/haftalık bildirim | Özet bugün çoğunlukla açık iş sayısı. Gerçek öncelik sentezi ve uyku/ağ güvenilirliği |
| Fırsat ve kampanya | Kaynaklı kart, eser bağlantısı, kampanya/ekip akışı, denetim ve sonuç kaydı | Geniş ve düzenli güvenilir kaynak kapsamı, ChatGPT bülteniyle tekrar üretmeyen aktarım |
| Ses | Gerçek PCM okuma, enerji/süre ölçümü, kesit, üç WAV kaba kurgu | Sıkıştırılmış biçimler, anlamlı ses değerlendirmesi ve gerçek Türkçe kalite kabulü |
| Döküm / altyazı | Elle doğrulanmış metni enerjiye göre hizalama, SRT/VTT, ayrı izinli Gemini WAV adaptörü | Adaptörün canlı Türkçe doğruluğu ve ses maliyeti. Yerel hizalama ASR sayılmamalı |
| Video | Gerçek WebM/Opus, konuşmacı kartları, SRT'yi karelere işleme, arşiv, oynatma ve zaman kodlu yorum | Gerçek sahne/görsel varlıkları, karakter devamlılığı, bütün şarkı/bölüm ve nihai yayın biçimi |
| Kitap | DOCX/TXT/seçili PDF metni, sürüm farkı, italik/dize koruma, DOCX/HTML çıktı | Gerçek şiir kabulü, OCR, kapsamlı mizanpaj ve basım provası |
| Sağlayıcı / yayın | Gemini/Lyria ve sosyal platformlar için kod/adaptör, istek defteri, bazı sonuç sorgulama yolları | Canlı hesap kapsamı, ücret/kota, dosya sonucu ve platform bazında kabul kanıtı |
| Suno / Flow | Brif → dışarıda üretim → dönen sonucu ve maliyeti ilişkilendirme | Otomatik entegrasyon varmış gibi kullanılmamalı. Mevcut elle yol öncelikle sadeleştirilmeli |
| Finans / muhasebe | Kaynaklı analiz temeli, CSV strateji denemesi, sanal portföy, gider ve model kullanım kayıtları | Kaynak ve belge kapsamı genişletilebilir. Canlı broker/robot bilinçli gelecek kapsamı |
| Yedek / taşıma | Manifest, SHA, eski ZIP, boş hedefe geri yükleme, AES-GCM özel yedek, dış işleri duraklatma | Gerçek Android geri yükleme, büyüyen medya hacmi ve sınırların erken gösterilmesi |
| Cihazlar | Android yerel Python/HTTP/WebView, foreground servis, ayrı telefon dinleyicisi, masaüstü başlatıcı | Gerçek MatePad yaşam döngüsü, WebView codec desteği, uyku/ağ ve daha kolay masaüstü paket |

Bu tablo geçmiş 0.66 dökümünü güncelliyor. Örneğin “hiç video dosyası üretilmiyor” artık doğru değil. “Nihai animasyon/film üretimi tamamlandı” da mevcut kanıtın ötesinde. Oda kayıtları, ikinci model görüşü, teknik dosya denetimi ve insanın sanatsal kabulü farklı düzeyler olarak korunmalı.

## 5. Öncelikli bulgular

### F-01 · Hedefi başlatmak, hedef üzerinde sürekli üretim başlatmıyor

**Yüksek ürün açığı.** `integrated_production.attach` onaylı planı hedefe bağlar. `autonomous_live_runner.run_once` açık onaylı tek model taslağı üretir. `atolye.worker` ise `tasks` kuyruğunu işler. Android ve masaüstü başlangıcında yayın, araştırma ve raporlama döngüleri var, sürekli hedef yürütücüsü başlatılmıyor. GEL-020 de bunu açıkça kaydediyor.

Kullanıcı iki saat verdiğinde sistemin kendi içinde plan → üretim → kontrol → düzeltme → sonuç akışını yürüttüğü bir davranış yok. `Çalışıyor` hedef durumu, o anda gerçekten çalışan bir süreç bulunduğunu göstermeye yetmiyor. Hedef panosundaki çok sayıda eylem bu boşluğu elle dolduruyor.

**Devam işi** mevcut hedef/adım/lease kayıtlarını kullanan kalıcı, sınırlı bir yürütme döngüsü. Güvenli yerel adımlar kendiliğinden ilerlemeli, eksik gerçek girdi ve gerçek dış etki açık engel/karar olarak dönmeli. Çalışıyor, bekliyor, durdu ve sonuç hazır durumları gerçek yürütme kanıtıyla ayrılmalı.

### F-02 · Aynı Meczup için birden fazla bağlam yolu var

**Yüksek kalite ve süreklilik açığı.** `workspace_tools.chat_context` hafıza, yöntem, seçilmiş metin ve beceri bağlamı oluşturabiliyor. `meczup_dialogue.context` son sekiz turu ve seçime bağlı sınırlı ortak özeti kullanıyor. `autonomous_model_bridge.prompt` hedef, kabul ölçütü, adım brifi ve önceki teslimin sürüm numarasını ekliyor. Onaylı kişisel ilkeleri, skill kataloğunu, ilgili hafızayı ve önceki teslimin gerçek metnini aynı yoldan almıyor.

Sondada kayıtlı kişisel ilke ve eser kararı otonom isteme girmedi. Bu, modelin bilmediği ayrıntıları görev brifinden tahmin etmesine neden olabilir. Sadece oda veya ajan adını yazmak o uzmanlığın yöntemini ve araçlarını bağlamıyor.

**Devam işi** eser, hedef, kaynak sürümleri, ilgili kararlar, izinli beceriler ve önceki teslim için ortak bir bağlam sözleşmesi. Veri kapsamı ve dış paylaşım izni korunmalı. Bütün arşivi her çağrıya eklemek yerine görevle ilgili kayıtlar seçilmeli ve kullanılan sürüm saklanmalı.

### F-03 · Kayıt saklanıyor, ilgili eski kayıt her zaman bulunamıyor

**Yüksek süreklilik açığı.** Meczup ortak bağlamına en son 18 karar/yöntem/açık soru giriyor. Sondada 20 aktif ortak karar kaydedildi. En eski karar soru içinde açıkça anıldığı hâlde içeriği isteme alınmadı. Bu kayıt silinmesi değil, ilgili eski kaydın bulunup geri çağrılmaması.

Kullanıcının sohbetler arasında yaşadığı bağlam kaybının daha küçük bir benzeri uygulama içinde oluşabilir. Son kayıtları sınırlamak makul, fakat soru ve esere göre eski bir kararın geri getirilmesi de gerekiyor.

**Devam işi** mevcut SQLite kayıtlarında eser/konu/kaynak temelli arama, geçerli karar ve geçersiz kılınan sürüm ayrımı, başarısız denemenin nedeni ve ilgili teslimle bağ. İlk çözüm için ayrı pahalı bir hafıza hizmeti şart değil. Doğru kayıt bulunamadığında eksiklik açık görünmeli.

### F-04 · Günlük arayüz, sistemin iç aşamalarını kullanıcıya taşıyor

**Yüksek kullanım açığı.** Ekran görüntüsündeki yedi üst giriş, üç alt sekme, iki sohbet/talimat girişi ve açık ayar sütunu ayrı işler olarak algılanıyor. Sohbetin her tarafında talimat taslağı/derleyici eylemleri var. Hedef paneli ayrıca plan, bağlama, taslak, kontrol, teslim ve eşitleme formları sunuyor.

`/api/bugun` zaten farklı iş türlerini tek kuyrukta topluyor. Üstteki çalışan ajan sayacı ise yalnız `tasks` üzerinden hesaplanıyor. Sayacın ölçtüğü şey dar, kullanıcının “Atölye'de ne sürüyor?” sorusu daha geniş. Örnek ekrandaki sıfır sayısından içeride hiçbir ekip işi olmadığı çıkarılamaz.

**Önerilen günlük görünüm** Meczup sohbeti, devam eden eser/işler ve karar bekleyen sonuçlar. Aynı hedefteki ilerleme ve çıktı sohbetin yanında görülebilmeli. Oda haritası ve doğrudan oda/ajan erişimi korunmalı. Ayarlar, hafıza, kaynak atlası, gelişim ve teknik kontroller gerektiğinde açılabilir. Bu bir arayüz önerisi, onaylanmış son ekran tasarımı değil. [Issue #43](https://github.com/meczupsanat/meczup-atolye/issues/43) bu ihtiyacı kaydediyor.

### F-05 · Metin kontrolü ile gerçek kalite kontrolü arasındaki mesafe büyük

**Yüksek kabul açığı.** Varsayılan `autonomous_draft_reviews.review` kuralı bir karakter ve boş zorunlu ifade listesi. Sondada `x` kontrolü geçti. Aynı anda ekip işi hâlâ `Açık` kaldı, yani bu kontrol nihai onayı tek başına vermiyor. Mevcut koruma bu açıdan doğru çalışıyor.

Fakat “metin kontrolü geçti” anlamlı bir sahne planı, kaynak doğruluğu, ses tercihine uyum veya işin tamamlanması değil. Model denetimi de gerçek ses/video incelemesine eşit değil.

**Devam işi** dar üretim türüne göre ölçülebilir kontroller. Sahne taslağında kaynak aralığı, süre toplamı, gerekli varlıklar ve gerekçeler, şiirde dize/biçim farkı, araştırmada kaynak/konum/erişim kanıtı. Kullanıcının nihai yaratıcı kararı ayrı kalmalı. Kalite düşerse sınırlı düzeltme döngüsü önceki sürümü korumalı.

### F-06 · “Onay beklet” durumunun devam yolu tamamlanmamış

**Somut iş akışı kusuru.** `autonomous_goals.transition` hedefi `awaiting_approval` durumuna alabiliyor. `resume` yalnız `paused` durumundan geçerli. Arayüz onay bekleyen hedefte yalnız iptal sunuyor. Sonda `request_approval → resume` yolunda `Invalid state transition` üretti. Sunucuda bu hedef durumunu çözen ayrı kapsamlı onay yolu bulunmuyor.

**Devam işi** beklenen kararın gerçek eylemini tanımlamak ve onun onay/ret sonucuyla aynı hedefe güvenli dönüş sağlamak. Henüz desteklenmeyen bir onay türünde kullanıcıyı çıkışı olmayan duruma sokan kontrol gösterilmemeli. Mevcut teslim onaylarıyla bu hedef durumunun ilişkisi açıklaştırılmalı.

### F-07 · Kalıcı proje hafızasında eski ve güncel gerçekler yan yana

**Yüksek devir açığı.** Yol haritası başta 0.81'i söylüyor, daha aşağıdaki “Şu anda” bölümü 0.64'ü ve farklı bir “tek sıradaki iş”i anlatıyor. Bazı GEL belgelerinin başında kod yok yazarken sonunda uygulama notları var. ADR-017 kişisel onboarding'i kaldırdığı hâlde ürün pusulasında eski kişisel rehber/oda taslağı ifadeleri kalmış.

Uygulamadaki `development_register.ITEMS` eski statüler içeriyor. `RENDER` hâlâ `not_implemented`, GEL-020 yok. `INSERT OR IGNORE` mevcut kayıtları yeni başlangıç verisiyle güncellemiyor. Bu yüzden yalnız kod listesini düzeltmek eski kullanıcı veritabanını düzeltmeyecek. Kullanıcının eklediği kanıt/notlar korunarak sürümlü bir güncelleme gerekir.

GEL-004, GEL-005 ve GEL-006 numaraları farklı konular için tekrar kullanılmış. Bu geçmiş kayıtlar silinmemeli, tam dosya adı veya konu kimliğiyle ayrılmalı. Çok sayıda açık, birbirinin üstüne kurulmuş PR da aynı özelliğin yeniden yapılmasına yol açabilir.

**Bu incelemenin belge katkısı** güncel raporu başlangıç yoluna bağlamak, ayrı araştırma belgesini erişilebilir kılmak ve eski kişisel onboarding ifadesini ADR-017'ye göre netleştirmek. Uygulamadaki gelişim verisi bu belgelerle kendiliğinden değişmedi. Sonraki geliştirmede bir yetenek matrisi kod, otomatik test, cihaz, gerçek eser ve canlı hesap kanıtını ayrı sütunlarda taşımalı.

### F-08 · Gerçek video var, hedeflenen görsel üretim henüz yok

**Yaratıcı teslim açığı.** `kurgu-webm.js` gerçek video ve sesi kodluyor. KURGU-03 kaynağından 320×180 konuşmacı kartları üretiliyor. SRT video karelerine çizilebiliyor, dosya ve kaynakları arşivlenip yeniden oynatılabiliyor. Bu ilerleme korunmalı.

Yerel yol en fazla 120 saniyelik kaba kurgu çıktısına yönelik. Ekran arka plana geçerse kayıt iptal ediliyor. Bu nedenle mevcut yolu iki saat boyunca arka planda bütün bir şarkı/film üreten işlem gibi planlamak uygun değil. Gerçek sahne görselleri, karakter ve mekân devamlılığı, nihai video biçimi ve tam bölüm süresi hâlâ ayrı üretim işi.

**Devam işi** önce Eşik'in kısa aralığı için onaylı görsel/sahne varlıklarını ve ses/altyazı zaman çizelgesini tek teslimde birleştirmek. Tabletin desteklediği önizleme yolu korunmalı. Ağır render gereksinimi çıkarsa gerçek donanıma göre masaüstü yürütme yolu değerlendirilmeli, yalnız tam erişim vermek yeterli kabul edilmemeli.

### F-09 · Araştırma ve beceri kayıtları, bağımsız araç kullanan ajan döngüsüne henüz bağlanmıyor

**Kısmi yetenek.** Esin Atlası kaynak ve fikir kartlarını tutuyor. Crossref keşfi bibliyografik kayıt getiriyor, tam içerik okumuyor. Beceri sistemi `instruction_only`, izinli talimatları seçili sohbet/göreve ekliyor. Kaynak okuma, medya işleme veya bir aracı çalıştırma yetkisini kendiliğinden kazandırmıyor.

**Devam işi** bir dar araç sözleşmesiyle başlamak. Örneğin izinli kaynak metnini incele → konumlu gözlem çıkar → mevcut eser/yetenekle karşılaştır → küçük deney öner. Aynı işte kullanılabilir yerel analiz ve belge araçları seçilebilmeli. Geniş, denetimsiz skill kurulumu veya bütün interneti tarama ilk koşul değil.

### F-10 · Harcama, sağlayıcı ve dosya sınırları hedef akışında daha görünür olmalı

Mevcut `model_usage` ve `paid_requests` rezervasyon, belirsiz sonuç ve tekrar engelleri sağlıyor. Otonom Gemini yolu pozitif eser USD bütçesini ve her çağrı için ayrı onayı istiyor. Buna karşılık hedef sözleşmesindeki `budget_cents/spent_cents` ile modelin eser kullanım defteri ortak hedef tüketimine bağlanmış değil. Kullanıcı iki saatlik hedefin toplam ne tükettiğini tek yerde göremeyebilir.

Gemini WAV adaptörü gerçek ses paylaşımı için kodlanmış. Ancak ses maliyeti bilinmediğinde üst sınır hesaplanamıyor. Pozitif bütçeli `model_usage.reserve(..., maximum=None)` bu çağrıyı durduruyor. Adaptör varlığı, bütçeli ve canlı Türkçe dökümün kabul edildiği anlamına gelmiyor. Suno/Flow elle üretim yolu da aynı şekilde açıkça gösterilmeli.

Şifreli yedek 128 MB ile sınırlı. Tek eser dosyası ve toplam ZIP sınırı bundan farklı. Video/ses arşivi büyüdükçe bu sınır kullanıcıya yedekleme sonunda sürpriz olmamalı. Gerçek Android kripto/restore ve medya hacmi ayrıca ölçülmeli.

**Devam işi** hedefte süre, tahmin, rezervasyon, bilinen harcama, belirsiz tutar ve kalan sınırı ortak göstermek. Dosya, cihaz ve sağlayıcı destekleri işlem öncesi görünmeli. Güncel tarife veya hesap yetkisi bu kaynak incelemesinde canlı hizmetten doğrulanmadı.

## 6. Ayrı dallardaki yeni fikirler ve doğru yerleri

Önemli araştırma belgesi `research/atolye-esin-taramasi-20261118` dalındaki [ilk Esin Atlası taraması](../urun/ESIN_ATLASI_ILK_TARAMA_2026-11-18.md). PR #42 ağacında bu dosya yoktu, buna rağmen gelişim kaydı ona işaret ediyordu. Bu belge inceleme dalına araştırma niteliği korunarak taşındı. Oradaki dış ürün ve başarı iddiaları bu incelemede yeniden doğrulanmadı. Bunlar seçilecek deneyler için kaynak adaylarıdır.

| Saklanan fikir | Bugün bulunan karşılık | Eksik / önerilen kullanım |
| --- | --- | --- |
| ES-01 · Eski hatayı ve karar nedenini hatırlama | Hafıza, görev/olay/teslim kayıtları | İlgili geçmişi gerçekten geri çağırma ve geçerlilik/sürüm bağı. F-02/F-03 kapsamında |
| ES-02 · Kaynak → atomik esin → mevcut yetenek → deney | Atlas tabloları ve künye araması | İzinli gerçek içerik okuma, konumlu çıkarım ve mevcut uygulamayla eşleme. F-09 kapsamında |
| ES-03 · Kesinti ve onaydan aynı işe dönme | İstek defterleri, sürümlü teslim, lease ve checkpoint | Hedef yürütücüsüne bütünleştirme, onay bekleme çıkışını tamamlama. F-01/F-06 kapsamında |
| ES-04 · Üç sahnede aynı karakter ve oda | Sahne sürekliliği talimat becerisi, kaynak dosya sürümleri | Gerçek referans/önceki onaylı kare bağı ve görsel kalite deneyi. F-08 kapsamında |
| ES-05 · Eşik kısa aralığında hızlı altyazı düzeltme | SRT/VTT, zaman kodlu yorum, insan SRT'sini videoya işleme | Gerçek şarkı üstünde zaman ve sözcük uyumu. İlk yaratıcı pilotta |
| ES-06 · Hangi model, hangi izin, hangi bedel | Model kullanım defteri, önizlemeler, istek kimliği | Hedefe bağlı ortak tüketim ve sonuç görünümü. F-10 kapsamında |
| ES-07 · Yanlış yönlendirme ve aşırı özgüven regresyonu | Ajan değerlendirme ve kapsam testleri | Kaynak uydurma, olmayan işi yaptı deme, eski karar kullanma için örnek kalite seti |
| Başka modele/araca devretme | GitHub proje merkezi ve kayıtlı iş geçmişi | Hedef, kaynak sürümü, kullanılan yöntem, denenmiş yol, kanıt, engel ve tek sonraki adımı taşıyan kısa devir paketi |
| Rue/Ruescan yönelimi | Süreli hedef ve oda/ajan düzeni | Az yönlendirmeyle somut çıktı ve ölçülen kalite. Paylaşımdaki performans sayıları Atölye kanıtı sayılmıyor |

0.69 gerçek oda AI denetimi ve 0.70 açık sohbet komutu alternatifleri de incelendi. GEL-020, oda denetiminin seçilen #29 hattından geldiğini ve #26 açık komut davranışının taşındığını kaydediyor. Bunları tekrar ayrı özellik olarak inşa etmek gerekmiyor. Alternatif akıllı yönlendirme dalındaki ek ücretli öneri yolu ise seçilen ortak planlama hattının yerine otomatik alınmamalı.

Orijinal 11 sayfalık dökümdeki büyük gruplar da kaybolmadı. Koordinasyon, gerçek sanat üretimi, araştırma, beceri/öğrenme, devir, günlük kullanım, yayın ölçümü, OCR/mizanpaj, uzak ekip, masaüstü ve finans bu raporun matrisine alındı. Ticari ürün ve canlı finansın bilinçli erteleme statüsü korunuyor.

## 7. Doğru devam sırası

### Birinci paket · Güncel gerçeği ve geliştirme tabanını sabitle

Bu rapor, kaynak SHA'sı ve test sonuçları kalıcı başlangıç noktasına bağlanır. 0.81'in cihazda hangi sürüm olduğu ve veri korunması mevcut kabul oturumunda kaydedilir. Tam cihaz kabulü için kullanıcıya tekrar tekrar APK kurulumu yaptırılmaz. Kısa bir açılış/veri kontrolü ile bütün modüllerin son kabulü birbirine karıştırılmaz.

Açık eski PR'lar topluca birleştirilmez. Güncel kodda bulunanlar, alternatif kalanlar ve yalnız araştırma olanlar işaretlenir. Eski GEL ve sürüm kayıtları tarihsel olarak korunur. Bir sonraki araca yalnız ana dalı vermek yetmez, güncel inceleme ve entegrasyon dalı da belirtilir.

### İkinci paket · Tek hedefte çalışan Meczup akışını tamamla

**Önerilen tek geliştirme kapsamı** Eşik'in kısa aralığı üzerinde Meczup merkezli çalışma. Aynı mevcut iş kimlikleriyle ilerleyen yürütücü, ilgili hafıza/beceri bağlamı, anlamlı kontrol ve tek sonuç kartı birlikte tamamlanır. Arayüzde günlük giriş bu akışı açar. İç adımları kullanıcıya ayrı ayrı yaptıran formlar teknik ayrıntıda kalabilir.

İlk örnek hedef, “Eşik'in seçtiğim kısa bölümünde, onaylı ses ve güfteyle bir önizleme ve eksik listesi hazırla.” Kullanıcı hedefi, kullanılacak gerçek varlıkları ve çalışma sınırlarını belirler. Meczup kayıtlı dosyaları kullanarak yerel analiz, taslak, kontrol ve raporu ilerletir. Araç olmayan adımda yaptığı işi ve eksik girdiyi doğru söyler. Sonuçta çalışır önizleme veya somut dosya, kaynak sürümleri, kontroller ve tek anlamlı sonraki karar bulunur.

Bu paket F-01, F-02, F-03, F-04, F-05 ve F-06'yı pilotun gerektirdiği ölçüde ele alır. Bütün hafıza teknolojilerini, bütün sağlayıcıları veya bütün odaları aynı anda tamamlamayı şart koşmaz.

Yetki tasarımı için öneri, kullanıcıca açıkça seçilmiş süre/araç/dosya/bütçe kapsamındaki geri alınabilir iç işlemleri tek çalışma kararıyla yürütmek. Mevcut kurallar bugün her ücretli çağrı için ayrı onay istiyor. Bu davranışı değiştirmek ayrı açık kapsam kararı gerektirir. Gerçek yayın, dış mesaj, özel dosya aktarımı ve kapsam dışı harcama kendiliğinden yetkilendirilmez. Sadeleşme, mevcut denetim bilgisini koruyarak yapılır.

### Üçüncü paket · Bir toplu cihaz ve gerçek eser kabulü

Geliştirme ortamındaki otomatik kontroller tamamlanınca tek imzalı aday hazırlanır. MatePad ve telefon aynı kabul oturumunda kullanılır. Eşik'in gerçek kısa teslimi, eski veriler, yeniden açılış, yedek/restore ve doğru sürüm kararı birlikte doğrulanır. Gerçek cihaz davranışı ancak o aşamada kapanır.

Sonra aynı çekirdeğin üç gerçek sesli İz ve Gölge pilotunda ve bir şiirde tekrarlanması önerilir. Bu sırada ortaya çıkan ortak boşluklar geliştirilir. Başlangıçtaki bütün uzun vadeli fikirleri tamamlamayı beklemek, kullanıcının bütçe ve zaman hedefiyle uyuşmuyor.

## 8. Pilotun bitiş ölçütleri

“%99 hazır” yerine aşağıdaki sonuçların kanıtı kullanılmalı. Başarı yeni düğme veya toplam test sayısıyla ölçülmemeli.

| Ölçüt | Gerekli gözlem |
| --- | --- |
| Sohbet ayrımı | Merhaba ve fikir tartışması iş açmıyor. Açık hedef doğru eser ve işe bağlanıyor |
| Bağlam | Eski ama ilgili onaylı karar bulunuyor. Yetkisiz oda notu ve ilgisiz eser dışarı taşınmıyor |
| Başlatma | Hedef onayından sonra en az bir anlamlı üretim adımı ek teknik form doldurtmadan ilerliyor |
| Gerçek çıktı | Dosya/önizleme açılıyor, hangi kaynak/sürüm/aralıktan üretildiği görülebiliyor |
| Kalite | İşe özgü kontrol gerçekten çalışıyor. Eksik kalite veya kaynak kanıtı açıkça gösteriliyor |
| Düzeltme | Sınırlı düzeltme aynı hedefte yeni sürüm üretiyor, önceki onaylı dosya korunuyor |
| Kesinti | Yeniden açılış aynı iş ve kayıtlara dönüyor, belirsiz dış çağrı otomatik yinelenmiyor |
| Karar | Sonuç tek karttan inceleniyor. Telefonda eski sürüm reddediliyor, güncel karar bir kez yansıyor |
| Süre ve tüketim | Süre bitince yeni iş başlamıyor. Bilinen/belirsiz tüketim ve eksik iş raporda ayrılıyor |
| Günlük kullanım | Kayıtlı eserde sıradaki işe en fazla iki gezinme adımında ulaşma hedefi ölçülüyor. Elle tekrar girilen bilgiler ve karar sayısı önceki akışla karşılaştırılıyor |
| Koruma | Eski görev/dosya ilişkileri ve geri yükleme korunuyor. Yeni kayıtlar gerçek kabul yapılmadan tamamlandı sayılmıyor |

Yazılım davranışlarının örnek verili otomatik senaryoları geliştirilebilir. Gerçek sesin sanatsal uygunluğu, MatePad WebView ve telefon/ağ davranışı tek fiziksel oturumda ayrıca doğrulanır. Ölçümlerin yerel tutulması yeterli, dış analitik hizmeti gerekmiyor.

## 9. Şimdilik korunacak gelecek listesi

Öncelikli pilotun arkasında gerçek görsel sahne ve devamlılık üretimi, uzun video ve uygun nihai biçim, gerçek Türkçe döküm/güfte hizalama, müzikte miks/master değerlendirmesi, bütün kitap OCR/mizanpajı, başka modeller/araç bağlantıları, farklı ağdaki ekip teslimi, kolay masaüstü paketi, geniş fırsat keşfi, ChatGPT bülteni aktarımı ve YouTube ölçümünden yeni deneme önerileri duruyor.

Finansın geniş resmî veri kaynakları, daha gelişmiş strateji/sanal portföy ve olası ayrı yürütücüsü kendi bağımlılıklarıyla saklanmalı. Canlı emir/para hareketi ve ticari çok kullanıcılı ürün bu pilotun geliştirme kapsamı değil. Geleceğe bırakılan her fikir için uygulama durumu ve yeniden değerlendirme nedeni görünür olmalı.

## 10. Sonraki kodlama oturumuna devir

1. `AGENTS.md`, `project-state.json`, bu rapor, GEL-020 ve Issue #43 ile başla. Güncel uygulama tabanı `165158c`, APK kaynağı `23149e7`. Ana dal 0.64 referansında kalıyor.
2. Yeni işi ayrı dalda geliştir. Aynı işi temsil eden `tasks`, `company_jobs`, hedef ve teslim kayıtları için yeni paralel sistem kurma. Mevcut bağları kullan.
3. Önce onay bekleme çıkışı ve bağlam/iş durumu açıklarını düzelt. Sonra sınırlı yürütücü ile günlük akışı Eşik pilotunda birleştir. Hedefin gerçekten çalıştığını kanıtlayan test yaz.
4. Gerçek model/medya kalitesini taklit sağlayıcı testinden ayır. 391 regresyon, JS, proje kaydı, 0.64 geçişi ve uygun ortamda tarayıcı/Android kontrollerini tamamla. Yeni davranışların senaryolarını ekle.
5. Tek aday ve kısa toplu kabul listesi üret. İmza, kaynak, dosya özeti, cihaz, eser ve canlı hesap kanıtlarını ayrı kaydet. Ana dalı otomatik birleştirme.

**Bu incelemenin açık sonucu** mevcut geliştirmeler değerli ve büyük ölçüde korunmalı. Bir sonraki teslimin değeri, Meczup'un aynı gerçek işte kullanıcıdan daha az işlem isteyerek daha iyi ve izlenebilir bir sonuç getirmesiyle ölçülmeli.

## Kaynak kodu başvuru dizini

| Bulgu | Birincil uygulama kaynağı |
| --- | --- |
| F-01 | [Plan/hedef köprüsü](../../tablet/sunucu/integrated_production.py), [tek çağrılık yürütücü](../../tablet/sunucu/autonomous_live_runner.py), [Android başlatma](../../tablet/sunucu/android_atolye.py) |
| F-02/F-03 | [Otonom istem](../../tablet/sunucu/autonomous_model_bridge.py), [Meczup sohbet bağlamı](../../tablet/sunucu/meczup_dialogue.py), [oda/ajan bağlamı](../../tablet/sunucu/workspace_tools.py) |
| F-04 | [Hedef ve ekip ekranları](../../tablet/sunucu/web/calisma.js), [çok odalı plan](../../tablet/sunucu/web/meczup-plan.js), [ana sayaç](../../tablet/sunucu/web/atolye.js) |
| F-05/F-06 | [Taslak kontrolü](../../tablet/sunucu/autonomous_draft_reviews.py), [hedef durum geçişleri](../../tablet/sunucu/autonomous_goals.py) |
| F-07 | [Gelişim başlangıç verisi ve okuma yolu](../../tablet/sunucu/development_register.py) |
| F-08 | [Yerel WebM kaydı](../../tablet/sunucu/web/kurgu-webm.js), [SRT](../../tablet/sunucu/kurgu_captions.py), [video arşivi](../../tablet/sunucu/kurgu_webm_archive.py) |
| F-09 | [Beceri sistemi](../../tablet/sunucu/agent_skills.py), [Esin Atlası](../../tablet/sunucu/inspiration_atlas.py) |
| F-10 | [Model bütçesi](../../tablet/sunucu/model_usage.py), [ses adaptörü](../../tablet/sunucu/media_adapters.py), [özel yedek](../../tablet/sunucu/archive_crypto.py) |
