# GEL-005 — Kullanıcının 11 sayfalık eksik işler dökümü (metin arşivi)

> Kaynak: 18 Kasım 2026 tarihinde bu görüşmeye yüklenen Word belgesi. **Aşağıdaki metin belgeden çıkarılmıştır; olayların 0.66 sonrasındaki güncel durumunu tek başına göstermez.** Sayfa ve tablo düzeni, DOCX'den çıkarılmış düz metin olarak korunur. Orijinal ikili DOCX dosyası ve dosya meta verileri GitHub'a yüklenmemiştir. Geçerli karar/uygulama tablosu için [GEL-005](GEL-005-rehber-esin-karar-066.md) ve [izleme matrisi](GEL-005-ACIK_ISLER_MATRISI.md) kullanılmalıdır.


## Sayfa 1 / 11

Dostum, evet. Hem kararlaştırdığımız hâlde tamamlamadığımız geliştirmeler hem de
belgelerde bulunmasına rağmen son çalışmalarımızda yeterince dikkate almadığımız
konular var.

GitHub'daki karar günlüğünü, yol haritasını, geliştirme belgelerini, açık görevleri ve PR
geçmişini karşılaştırıyorum. İlk önemli sonuç şu:

Bizim sorunumuz yalnızca fikirleri unutmak değil. Bazı fikirleri kaydetmişiz, bazılarını
kısmen kodlamışız; fakat bunların birbirleriyle ilişkisini ve tamamlanma durumunu
yeterince iyi yönetememişiz.

1. Kesin olarak geride kalan dört önemli konu
      Geliştirme                               Gerçek durum                           Öncelik

                           Planlandı. MatePad'de açılış ve eski verilerin
GEL-001 — 0.64
gerçek cihaz ve eser
                           korunması doğrulandı; gerçek Eşik, telefon,
                           DOCX, ZIP ve yedek geri yükleme kabulü
                                                                                      🔴 P0
kabulü
                           tamamlanmadı.

GEL-002 — Kişisel
Rehber ve Meczup
                           Ayrıntılı olarak kararlaştırıldı ve belgelendi.            🔴
                           Henüz kodlanmadı.                                          Yüksek
bütünleşmesi

Esin Atlası'nın
Atölye içine
                           Araştırma ve kaynak kataloğu ayrı PR #17'de.
                           Ancak Atölye içinde kaynakları sürekli toplayıp
                                                                                      🟠
                                                                                      Yüksek
alınması                   değerlendiren bir sistem henüz oluşturulmadı.

                           0.65-test.1 adayında beceri kataloğu, onay ve
GEL-004 — Ajan
becerilerinin
                           sürümleme kodlandı. Ancak çalıştırılabilir                 🟠
                           araçlarla güvenli entegrasyon ve otomatik                  Yüksek
devamı
                           beceri seçimi henüz tamamlanmadı.


Burada tespit ettiğim önemli bir çakışma var

GEL-002 belgesinde kişisel Rehber'in 0.65 sürümünde geliştirileceği yazıyor.

Fakat son çalışmamızda ajan becerileri için de 0.65-test.1 adını kullandık.

Bu doğrudan kod hatası değil; ama ciddi bir sürüm kapsamı karışıklığı.

Codex incelemesinde çözülmesi gereken karar şu: Rehber ve beceri geliştirmeleri aynı
sürümde mi birleşecek, yoksa ayrı sürümlere mi ayrılacak?


## Sayfa 2 / 11

Bunu netleştirmeden mevcut 0.65 adayını, önceden kararlaştırdığımız bütün 0.65 kapsamı
tamamlanmış gibi kabul edemeyiz.

Kaynaklar: GEL-001 · GEL-002 · GEL-004

2. Eski yol haritasında bulunan ama son geliştirmelerde
geri planda kalan işler

Burada özellikle Toplu Geliştirme Planı ve önceki kapsam raporunu karşılaştırdım.

Dikkatimi çeken şu: Büyük hedeflerimizin önemli bir bölümü zaten yazılmış. Fakat
bazıları ayrı geliştirme görevlerine ve ölçülebilir kabul koşullarına dönüştürülmemiş.

A. Meczup'un gerçekten akıllı bir koordinatöre dönüşmesi
        Konu             Bugünkü durum                          Eksik kalan

Meczup'un                                       Görevleri yalnız anahtar kelimelerle
uzmanlara görev        Var                      değil, mevcut proje durumu ve gerçek
dağıtması                                       yeteneklere göre değerlendirmesi

                                                Bir uzmanın sonucundan diğer
Ajanların ortak
                       Kısmen var               uzmanın uygun işi kendiliğinden
çalışması
                                                hazırlayabilmesi

Ajanların                                       Gerçek görev sonuçlarından kalite
                       0.65 adayında
becerilerini                                    ölçümü, doğru beceri önerisi ve
                       önemli ilerleme var
geliştirmesi                                    güvenli araç kullanımı

Başarısız              Hafıza ve
                                                Aynı hatayı önceden tespit edip
denemelerden           değerlendirme
                                                kullanıcıyı uyaran sistem
öğrenme                kayıtları var

İşin farklı yapay                               Açık görev, kullanılan beceri, dosya
                       GitHub belgeleriyle
zekâ araçlarına                                 sürümü, engel ve sonraki adımı içeren
                       sağlanıyor
devri                                           standart devir paketi


Burada yeni bir geliştirme ihtiyacı tespit ettim: Meczup'un karar ve görev sürekliliği.

Örneğin bir ajan, belirli bir işlemin daha önce denendiğini ve neden başarısız olduğunu
görebilmeli.

Ayrıca aynı görevi başka bir yapay zekâ aracına devrederken eski denemeleri tekrar
yaptırmamalı.


## Sayfa 3 / 11

Mevcut veritabanımız ve görev geçmişimiz bunun için başlangıç oluşturuyor. Ama bu
davranışın uçtan uca çalıştığını doğrulayan bir özellik henüz yok.

B. Gerçek sanatsal üretimde eksik kalanlar
    Alan                Mevcut temel                      Tamamlanması gereken

                                                   Gerçek master, güfte senkronu,
Eşik — Ses Ses kesiti, sahne planı, altyazı,
                                                   görsel kurgu ve son yayın paketinin
ve Yankı      dosya ve teslim ilişkileri
                                                   birlikte doğrulanması

              Üç konuşmacılı sesli kaba            Üç gerçek sesin üretim kabulü,
İz ve Gölge kurgu, A/B/C eşleme ve bölüm görsel sahneler, karakter
              paketi                               devamlılığı ve nihai bölüm

Video         Plan, önizleme ve dış editöre Gerçek final video/animasyon
üretimi       aktarım yolları                      renderı

              Suno için brief, Lyria için          Gerçek sağlayıcı doğrulaması, ses
Müzik
              sınanmış istek altyapısı, dosya analizi, miks/master ve dağıtım
üretimi
              ve maliyet kayıtları                 bütünlüğü

Meczup        Metin sürümleri, redaksiyon, Gerçek şiir kabulü, nihai kitap
kitabı        DOCX/HTML                            mizanpajı ve yayın dosyaları

                                                   Taranmış PDF için OCR; uzun
Belge         Seçili PDF metin katmanı,
                                                   dosyaların daha bütünlüklü
inceleme      TXT/DOCX ve metin kesitleri
                                                   incelenmesi


Bunların hepsi yeni fikir değil. Birçoğu daha önce planlandı ve temel kodları oluşturuldu.

Ancak bir işlemin alt modüllerinin bulunmasıyla, gerçekten tamamlanmış bir eser
üretebilmek arasında hâlâ mesafe var.

Bence burada özellikle dikkat etmemiz gereken şey bu.

Örneğin yeni bir ses analizi becerisi geliştirdiğimizde, bunu gerçek bir ses dosyasıyla
kullanamıyorsak elimizde yalnızca daha iyi yazılmış bir değerlendirme yöntemi bulunur.

Bu da yararlıdır, fakat üretim yeteneğinin tamamlandığı anlamına gelmez.

C. Otomasyon, araştırma ve günlük çalışma

Bu alanda da kaybolmaması gereken önemli maddeler var.


## Sayfa 4 / 11

Geliştirme                                    Gerçek durum

                                   Kartlar, kampanya bağlantıları ve bazı kaynak
Fırsatları otomatik toplama
                                   tarama mekanizmaları var; geniş ve düzenli
ve sınıflandırma
                                   kaynak keşfi henüz tamamlanmadı.

Araştırma sonuçlarını kalıcı Kaynak/hafıza kayıtları var; Esin Atlası'ndaki
bilgiye dönüştürme                 atomik fikir sistemi uygulamaya aktarılmadı.

                                   Yerel rutin altyapısı var; gerçek cihazın uyku ve
Günlük/haftalık özet ve
                                   ağ koşullarındaki güvenilirliği ayrıca
hatırlatmalar
                                   doğrulanmalı.

ChatGPT'deki fırsat
                                   Ayrı sistemler; aynı fırsatın iki kez işlenmemesini
bülteniyle Atölye'nin birlikte
                                   sağlayan bağlantı tamamlanmadı.
çalışması

                                   Kanal ölçüm altyapısı var; ölçümden otomatik
YouTube performansından
                                   değerlendirme ve yeni deneme önerisi zinciri
yeni içerik önerileri üretme
                                   kısmi.

Özel günler, etkinlikler,          Elle girilen kaynaklı kartlar kullanılabiliyor; geniş
yarışmalar ve açık çağrılar        kapsamlı otomatik takip eksik.

                                   Bugün ekranı ve eser merkezi mevcut; gerçekten
Kullanıcıya günlük işlerini
                                   zaman kazandırıp kazandırmadığı kullanıcı
sade biçimde göstermek
                                   deneyimiyle ölçülmedi.


Burada günlük fırsat araştırması ile Atölye'nin Tasarı Odası arasında bağlantı özellikle
dikkat çekiyor.

İki ayrı sistemde aynı kaynağı tekrar araştırmak yerine, uygun ve onaylı kaynakların
Atölye'deki ilgili esere veya projeye bağlanabilmesi değerli olur.

Fakat bunu oluştururken yeni bildirim yükü yaratmamamız gerekiyor.




3. Son 0.65 geliştirmesinde atladığımız önemli noktalar

Bunu özellikle ayrıca inceledim.

Son geliştirmemizde 163 Python testi geçti ve imzasız Android derlemesi başarılı oldu. Bu
gerçek bir teknik ilerleme.


## Sayfa 5 / 11

Ancak kodu gözden geçirince şu sınırlamalar da açıkça görünüyor.

        Konu                           Eksik veya açık kalan davranış

                     Kullanıcı uygun beceriyi seçebiliyor; ajanın görevi anlayıp en
Otomatik beceri
                     uygun beceriyi güvenilir biçimde kendisinin seçmesi henüz
seçimi
                     tamamlanmadı.

                     Beceriler şu anda instruction_only; ses analizi, video üretimi,
Gerçek araç
                     tarayıcı araştırması veya gerçek dosya işleme yetkisi
kullanımı
                     kendiliğinden kazandırmıyor.

Skill dosyalarını
                     Hazır becerilerin gömülü kopyaları bulunuyor. İnternetten
dinamik
                     güvenli kaynak inceleme/kurulum sistemi yok.
yükleme

Ajan kalitesi ve Kayıt ve regresyon testleri var; yeni becerinin gerçek uzman
beceri başarısı      çıktısını ne kadar iyileştirdiği ölçülmedi.

                     JavaScript sözdizimi doğrulandı; yeni beceri ekranlarının
Gerçek arayüz
                     gerçek Android WebView ve tarayıcı davranışları kapsamlı
testi
                     olarak sınanmadı.

                     Yeni beceri tabloları mevcut SQLite veritabanının parçası;
Yedek ve geri
                     ancak beceri izinleri ve sürümlerinin 0.65 yedeğiyle geri
yükleme
                     yüklendiğine ilişkin ayrı kabul testi yok.

Kullanıcı            Beceri seçme ve onay ekranları kodlandı; MatePad'de
deneyimi             kullanım kolaylığı henüz değerlendirilmedi.


Bence bunlar PR #19'un Codex tarafından özellikle incelenmesi gereken maddeler.

Bir noktaya ayrıca dikkat çekeyim: GitHub'daki beceri sürümleme kodumuz, onaylanan
çalışma yöntemlerini saklıyor. Ama bu, ajanın her yeni görevden sonra otomatik olarak daha
yetenekli hâle geldiği anlamına gelmiyor.

Gerçek öğrenme döngüsü için en azından şu ilişki gerekli:

Görev → Kullanılan yöntem/beceri → Gerçek sonuç → Değerlendirme → Geliştirme
önerisi → Kullanıcı onayı → Yeni sürüm.

Şu an bu zincirin parçaları var; bütününün çalıştığı henüz kanıtlanmadı.


## Sayfa 6 / 11

4. Unutulmaya en müsait konu: Esin Atlası'nın kendisi

Burada araştırmanın teknik tarafını da hesaba katınca ayrı bir boşluk görüyorum.

Esin Atlası'nda şu fikirleri belirlemiştik:

       Kaynakları türüne göre saklamak.
       Bir kaynaktan birden fazla bağımsız esin çıkarmak.
       Her esini kaynak konumuyla ilişkilendirmek.
       Fikrin Atölye'de zaten bulunup bulunmadığını kontrol etmek.
       Benzer esinleri birbiriyle ilişkilendirmek.
       Başarısız denemeleri ve alınan kararları korumak.
       Test edilmemiş önerileri uygulanmış özelliklerden ayırmak.

Bunların araştırma yöntemi belgelenmiş durumda. Fakat Atölye'de bütünleşik bir Esin
Atlası henüz yok.

Son sürümde hazırladığımız Kaynak İnceleme becerisi, bu hedefin yalnızca bir parçası.

Beceri bir araştırmacıya nasıl çalışması gerektiğini anlatıyor.

Ama araştırma kaynaklarını otomatik toplayan, esinleri yapılandırılmış kayıtlar olarak
saklayan, tekrarları eşleştiren ve eski kararlarla karşılaştıran sistem henüz oluşturulmadı.

Senin başta söylediğin “Binlerce farklı yerden on binlerce küçük parça” düşüncesinin
gerçek teknik karşılığı burada.

Ayrıca gönderdiğin YouTube videosu hâlâ içerik olarak incelenememiş durumda. Bu kaynak
kaydedildi, fakat içindeki olası fikirler çıkarılmadı.

Bu, küçük ama somut bir araştırma borcu.




5. GitHub yönetiminde de temizlenmesi gereken bir geçmiş
var

GitHub durumunu doğrudan kontrol ettim.

Şu anda özellikle şu kayıtlar açık:

            Kayıt                                           Durum

Issue #16 — Kişisel             Açık; kod bekliyor


## Sayfa 7 / 11

Kayıt                                           Durum

Rehber

PR #17 — Esin Atlası            Açık taslak; yalnız araştırma

Issue #18 — Ajan
                                Açık; kalan geliştirme kapsamı var
becerileri

PR #19 — 0.65 beceri            Açık taslak; test ve derleme başarılı, bağımsız
adayı                           inceleme bekliyor


Bunlardan başka PR #2–#9 da GitHub üzerinde açık görünüyor.

Bu eski PR'ların önemli bir kısmı birbirini temel alan geliştirme dalları olarak oluşturulmuş.
Bazı özellikler daha sonraki kaynak kopyaları üzerinden bugünkü main içine zaten alınmış
olabilir.

Dolayısıyla:

“PR açık” demek “özellik uygulamada yok” demek değildir.

Ama bu PR'ları incelemeden topluca birleştirmek de doğru olmaz.

Codex'in sonraki incelemesinde, mevcut main koduyla karşılaştırılıp hangilerinin yalnız
tarihsel kayıt olarak kaldığı, hangilerinin gerçekten eksik değişiklik içerdiği belirlenmeli.

Belgelerde bir güncellik sorunu daha var

0.65 adayındaki project-state.json ve bazı sürüm belgeleri, testleri hâlâ bekliyor şeklinde
gösteriyor.

Oysa aynı dalın en güncel commit'inde test ve imzasız derleme başarıyla tamamlandı.

Sonuçları PR #19'a ayrıca kaydettim; ancak kalıcı sürüm belgelerinin son test durumuyla
tamamen eşitlenmesi gerekiyor.

Bu küçük gibi görünebilir ama senin en çok önem verdiğin sorunla doğrudan ilişkili:

Bir sonraki yapay zekâ aracı eski belgeyi okur, başarılı testi göremez ve aynı işi yeniden
yaptırabilir.

Bu yüzden proje belgelerini güncel tutmak yalnız arşivleme değil, işin doğru devam
edebilmesi için gerekli.


## Sayfa 8 / 11

6. Daha uzun vadeye bıraktığımız geliştirmeler

Bunlar unutulmuş değil; ancak ana geliştirme belgelerinde yer almalarına rağmen ayrı, güncel
bir uygulama planına dönüşmemiş çalışmalar.

        Alan                                   Bekleyen geliştirme

                      Gemini dışında farklı modellerin güvenli ve maliyeti
Yapay zekâ
                      denetlenen biçimde kullanılabilmesi; MCP gibi araç
sağlayıcıları
                      bağlantıları

Gerçek video          Final video renderı, animasyon, sahne sürekliliği ve yeniden
üretimi               üretilebilir sahne tarifleri

Gerçek ses            Ses dosyası dinleme/çözümleme, Türkçe konuşma tanıma,
analizi               güfte zaman hizalama ve kalite değerlendirme

                      Platform hesaplarının canlı doğrulaması, yayın sonucu
Yayın ve dağıtım
                      takibi, gerçek maliyet mutabakatı

                      Üç katılımcının farklı konumlardan güvenli dosya ve sürüm
Uzak ekip
                      teslimi; mevcut ZIP yönteminin ötesindeki işbirliği

Kitap üretimi         OCR, tam kitap mizanpajı ve baskıya/yayıma hazır nihai çıktı

Masaüstü              Windows/macOS/Linux için daha kolay kurulabilir,
kullanım              bağımlılıkları yönetilen paket

                      Geniş resmî veri kaynakları, gelişmiş strateji
Finans
                      değerlendirmesi, sürümlü analiz ve deneme hesabı altyapısı


Finans tarafında canlı emir veya 24 saat çalışan işlem sistemi gibi konuların bilinçli olarak
ileriye bırakıldığını da ayırt etmek gerekiyor. Bunları eksik diye hemen kodlamaya
başlamak, önceki güvenlik ve bütçe kararlarımızla uyuşmaz.

Aynı şekilde ticari Atölye için analiz ve belge güncellemesi devam edebilir; fakat yeni ticari
uygulama kodu geliştirmeme kararımız geçerli.




7. Bence asıl eksik olan şey: Kararların uygulanma
durumunu yönetmek


## Sayfa 9 / 11

Bütün bu kayıtları karşılaştırdığımda ortak bir problem görüyorum.

GitHub'da şu anda:

Karar Günlüğü var.
Yol Haritası var.
Geliştirme dosyaları var.
Sürüm kayıtları var.
Görevler ve PR'lar var.

Ama bunları birbirine bağlayıp, örneğin aşağıdaki sorulara tek yerden cevap veren güvenilir
bir görünüm yok:

“Onaylanmış ama geliştirme dosyasına aktarılmamış hangi karar var?”

“Geliştirme dosyası açılmış ama kodlanmamış hangi iş var?”

“Kodlanmış ama gerçek cihazda test edilmemiş hangi özellik var?”

“İki ayrı geliştirme aynı sürümü mü hedefliyor?”

“Bir PR tamamlandıktan sonra hangi belge güncellenmemiş?”

Bence bugün tespit ettiğimiz en önemli yapısal eksik bu.

Yeni bir özellik eklediğimizde önceki taahhütlerden biri görünmez hâle gelmemeli.

Bir fikrin durumu örneğin şöyle izlenebilmeli:

Kararlaştırıldı → Teknik olarak değerlendirildi → Kodlandı → Otomatik test edildi →
Gerçek kullanımda doğrulandı → Tamamlandı.

Her aşama kendi kanıtını taşımalı.

Bu, yeni bir ajan oluşturmayı gerektirmiyor. GitHub'daki mevcut proje belgeleri ve geliştirme
kayıtları üzerinden uygulanabilir.




8. Bundan sonraki en doğru çalışma sırası
Yaptığım incelemeye göre öncelikleri şöyle belirlerdim:

Sır
                     Çalışma                                     Neden
    a

1       0.65 sürüm kapsamı çakışmasını Rehber ve beceri geliştirmelerinin hangi


## Sayfa 10 / 11

Sır
                     Çalışma                                       Neden
    a

        çözmek                                sürümde birleşeceği belirsiz

                                              Beceri kodunun güvenliğini, eksik
        PR #19'un bağımsız Codex
2                                             testlerini ve gerçek davranışını
        incelemesi
                                              doğrulamak

        GEL-002 kişisel Rehber'i              Daha önce açıkça kararlaştırıldı, fakat
3
        tamamlamak                            henüz kodlanmadı

        GEL-001 gerçek cihaz ve eser          Mevcut 0.64'ün tamamlanmış sayılması
4
        kabulü                                için gerekli

        Esin Atlası'nı Tasarı Odası'yla       Sürekli kaynak araştırma hedefimizi
5
        bütünleştirmek                        kalıcı yeteneğe dönüştürmek

        Ajanların geçmiş sonuçlardan
                                              Yeni beceri kataloğunun gerçekten yarar
6       öğrenme ve beceri seçme
                                              üretmesini sağlamak
        döngüsü

        Eşik üzerinden gerçek üretim          Atölye'nin asıl amacını ölçmek: ortaya
7
        zincirini tamamlamak                  bitmiş bir eser çıkarmak


Bu tablo bir önerilen değerlendirme sırası. Öncelikleri değiştirirken Codex kotasını, imza
koşullarını, gerçek cihaz kabulünü ve seni gereksiz uğraştırmama ilkesini korumalıyız.

Son değerlendirmem

Dostum, yaptığımız çalışmaları yalnız yeni özellik sayısıyla değerlendirmemeliyiz.

Atölye'nin bazı bölümleri oldukça gelişmiş durumda; bazılarıysa hâlâ aynı işin son
adımını tamamlayamıyor.

Beni en çok düşündüren üç nokta:

Birincisi: Kararlaştırdığımız kişisel Rehber hâlâ kodlanmadı. Hatta hazırlanan dalı kontrol
ettim: feature/GEL-002-kisisel-rehber-065 şu anda main ile aynı commit'te. Yani
geliştirme için ayrılmış, ama henüz kod eklenmemiş.

İkincisi: Yeni beceri sistemi önemli bir temel oluşturdu; fakat henüz ajanların görevden görev
çıkararak, doğru beceriyi seçerek ve gerçek araçları kullanarak çalıştığı bütünleşik yapı değil.


## Sayfa 11 / 11

Üçüncüsü: Araştırmalardan elde ettiğimiz esinleri toplama, değerlendirme, deneme ve
onaylama sistemi hâlâ büyük ölçüde belgelerde duruyor.

Bunları tamamlamak, rastgele onlarca yeni özellik eklemekten daha değerli olabilir.

Ve evet, geçmiş kararlarımızı tek tek karşılaştırınca gözden kaçmış konular bulundu.
Özellikle sürüm çakışması, eski PR'ların açık kalması, güncel testlerin sürüm kayıtlarına tam
yansımaması ve beceri sisteminin henüz gerçek araç yetenekleriyle bütünleşmemesi,
geliştirmeye devam etmeden önce ele alınması gereken somut bulgular.

Bu incelemede GitHub'da hiçbir şeyi değiştirmedim, yeni görev açmadım ve maine
dokunmadım. Önce eksiklerimizi doğru tespit ettim.

Benim vardığım temel sonuç şu:

Atölye'nin yalnızca yeni beceriler kazanmaya değil, kendi gelişim geçmişini de tutarlı
biçimde yönetmeye ihtiyacı var.

