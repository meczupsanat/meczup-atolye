# 0.63-test.1 · Gündelik çalışma ve taşıma

Bu aday PR #7'nin `1808d156e70d592c37eed2fe40b432a91ebffcdb` tabanını ve
PR #1–#6 teslimlerini içerir. Ana plan [depoda](../docs/TOPLU_GELISTIRME_PLANI.md),
kabul ve sınırlamalar [durum raporunda](../docs/arsiv/DURUM_RAPORU.md).

## Eser merkezinde devam et

Ana ekranda **Eserler → eser adı** iki gezinme adımıdır. Bugün'deki ekip kartı
kararı doğrudan açar. Yeni eser merkezi sıradaki ekip işini, bekleyen kararı,
dosya/sürüm ilişkilerini ve kullanım kayıtlarını aynı yerde gösterir. Dosya
adına/kimliğine göre ara. Aynı kaynakları tekrar yüklemek gerekmez.

**Üretim** bölümünde mevcut yerel sahne planı, dökümden altyazı ve üç konuşmacılı
kurgu kontrolleri çalışır. Sonuç/okuma kanıtı ve bağımsız değerlendirme aynı
eser içindedir. Bunlar yaratıcı kaliteyi otomatik onaylamaz.

- Eşik altyazısında **Bağlı kurgu görevi** seçilirse doğru onaylı ses ve kaynak
  aralığı doldurulur; sunucu farklı kaynak/aralığı reddeder. 03–15 sn kaynak
  seçkisinin altyazısı 0–12 sn çıktı zaman çizelgesini kullanır.
- KURGU-03'te önce plan JSON'unu seç. A/B/C yalnız tek onaylı dosya özetiyle
  eşleşince dolar. Belirsiz seçim boş kalır. Yanlış/çift seçim gönderimden önce
  açıklanır. Sunucu aynı kontrolleri tekrar yapar.
- **Dosyalar** çoklu seçim/sürükleme, dosya başına 256 MB ve aktif yükleme iptali
  sağlar. Önceki tamamlanan dosyalar korunur. Yanıtı kaybolan aynı yükleme
  isteği ikinci dosya kaydı oluşturmaz. Belge okuma 16 MB; metinde 100000 karakter,
  PDF'de seçili en çok 20 sayfa. Okunan sayfa/alan ve kısmi okuma kayıtta görünür.
- **Zaman kodlu yorum** kaynak kimliği/özetine bağlıdır; aynı yorumdan oda görevi
  açılabilir. Metin dosyalarının farkı gösterilebilir.
- **Çok dosyalı teslim** güncel onaysız sürüme bir ana çıktı, ekler, altyazı,
  kaynak ve kapak ekler. Ek değişince eski telefon incelemesi geçersiz olur.
  Onaylı paket değiştirilemez; yeni teslim gerekir. Bağımsız denetimden sonra
  eklenecek dosyalar yeni sürüm/denetim gerektirir. Kontrol bekleyen haklar veya
  eksik eklerle onaylı yayın paketi oluşturulamaz.

## Üç yaratıcı iş

**Ses ve Yankı / Eşik:** onaylı ses sürümü+aralık → kurgu/altyazı → yerel önizleme
→ telefonda güncel teslim → ayrı yayın taslağı. **Yayın / bölüm / uzak ekip paketi**
içinde onaylı ana teslimi/sürümü ve bütün eklerini seç. Başlık, açıklama, kredi,
hak/yapay medya açıklaması, ülke/saat dilimi ve hedef platform manifestte taşınır.
Paket üretmek yayın yapmaz. Yerel final video renderı APK'da bulunmaz; mevcut
oynatılabilir video ve sesli kaba kurgu önizlemesi veya medya+zaman çizelgesiyle
harici editöre paket yolu vardır. Üretilmeyen video üretilmiş sayılmaz.

**İz ve Gölge:** ayrı A/B/C kayıtları, kaynak hakları/konuşmacı izni, düzenlenebilir
döküm, SRT/VTT, kaba kurgu WAV/HTML ve zaman çizelgesini aynı pakete seç. Sahne
kartında kaynak özeti, zaman, konuşmacı/bölüm, görsel referans, prompt/varyant ve
inceleme notu kaydet. Anlaşılabilirlik, geçiş, ritim, kaynak ve görsel tutarlılığı
ayrı insan incelemesiyle değerlendir. Genel paylaşım kararı ses klonlama izni değildir.

**Meczup:** Redaktör erişimi olan eserde metin yaz veya TXT/DOCX/PDF'den alan
oku → düzenlenebilir metin sürümü → değişiklik farkı → ayrı inceleyicinin üslup/
hak notuyla redaksiyon onayı → DOCX ve okunabilir HTML. Eski kaynak/sürüm açılır.
PDF metin katmanını okur; OCR ve kitap mizanpajı/edebî değerlendirme otomasyonu yoktur.
Eser/seri bölümünde Bekleyiş, alt eser ve üretim şablonu/tercihleri kaydedilir;
tercih geçmişi veritabanında sürümlenir. Ajanın uyguladığı kurallar için mevcut
**Ajan uzmanlaşması** onayları esas alınır; profil notu tek başına model izni değildir.

## Kaynak ve yerel rutin

Eserden veya Bugün'den **Rutinler ve karar kutusu** açılır. Rutinler başlangıçta
kapalıdır. İsteğe bağlı günlük özet yerel 08:00 sonrası ilk çevrimde, haftalık
plan haftanın ilk uygun çevriminde tekilleştirilir. Sessiz saatler, gizli önizleme,
odak saatleri, kişisel/eser hatırlatması, okundu/ertele ve kuyruk duraklat/devam/
iptal seçenekleri vardır. Dosya geldiğinde teknik özet kontrolü, teslimde karar
bildirimi aynı kalıcı güvenli kuyruğa girer. Bildirim ilgili esere açılır.

RSS/Atom kaynağı veya elle bağlantı/takvim olayı ekle → kaynak tarihini ve sinyal
kapsamını incele → esere/odaya bağla → mevcut Fırsatlar ekranından kampanya görevi
aç. Aynı olay tek kart, aynı kart/eser tek görev zinciri oluşturur. Kaynak revizyonu
güncellenir; kesintide son geçerli veri kalır. Kaynak tarihi verilmemişse ilk
görülme tarihi kullanıldığı açıkça yazılır. YouTube kendi kanal ölçümünden ayrı
bir hipotez/yeni deneme önerilebilir. API'den alınmayan tutunma/CTR uydurulmaz.

Kuyruk ücretli üretim, emir, reklam veya yayın çalıştıramaz. Sunucu/Android hizmeti
canlıyken işler; kapalı cihaz ve OS uyku/ağ kısıtlarında saat garantisi yoktur.
Kesintide güvenli iş devam eder, haricî belirsiz işlemler yeniden gönderilmez.
Uzak ekiple önce seçilmiş dosyalı ZIP kullanılır; genel İnternet sunucusu açılmaz.
Telefon eşleştirmesi/ip­tali mevcut Ayarlar yolunda kalır. Kişisel/finans kayıtları
telefonun dar teslim API'sine açılmaz.

## Döküm, sağlayıcı ve maliyet

**Sağlayıcılar ve biçimler** test kanıtıyla gerçek hesap kanıtını ayrı gösterir.
Hesap doğrulaması kullanıcı tarih/izin/kota notuyla kaydedilir; anahtar bulunması
hesabın bütün modellere erişebildiğinin kanıtı değildir.

Ücretsiz yerel altyazı, kullanıcının dökümünü hizalar. İsteğe bağlı Gemini WAV
dökümünde önce tek WAV için süreli/iptal edilebilir **Döküm** paylaşımını onayla;
ardından model, adet=1, veri kapsamı ve **maliyet bilinmiyor** önizlemesini incele.
Ayrı üretim onayı olmadan çağrı başlamaz. Sınırlı API bütçesinde üst maliyet
bilinmediği için çağrı engellenir. Gerçek Türkçe/model erişimi canlı kabul bekler.
Zaman aşımı yeni çağrı üretmez; ham yanıt diskteyse yalnız **yerel sonucu kurtar**.
Maliyet Yönetim'deki mevcut kullanım mutabakatı veya Muhasebe kaydıyla teyit edilir.

Flow/Suno: mevcut üretim teklifi/brief → araçta elle üret → dönen dosyayı seçili
teklif/işleme kaydet → gerçekleşen kullanım. Flow kredisi, abonelik kotası,
Gemini USD ve teyitli harcama ayrı tutulur. Lyria'nın mevcut tek istek/yerel
kurtarma denetimleri korunur. Gerçek reklam/yayın/üretim burada test edilmedi.

## Finans ve muhasebe

Finans erişimli eserde resmî kaynak olayını seç → etkilenen varlıklar, gerekçeli
değerlendirme, karşı tez ve güncellik sonu → kalıcı bildirim/kayıt. Kaynak değişince
veya süre dolunca değerlendirme bayat işaretlenir. Kaynak verisi öneri/onay değildir.
Fed RSS ve tarihli CSV yolu hazır; TCMB/EVDS hesabı/lisansı ve diğer piyasa verileri
ayrıca doğrulanır. Strateji sürümü, CSV özeti, dönem dışı bölüm, komisyon/kayma
ve aynı sonucu yeniden üretme kaydı tutulur. Mevcut Coinbase/sanal portföy
yerel simülasyondur; testte fiyat sağlayıcısı taklit edildi, gerçek emir yoktur.

Muhasebede belge özeti veya tutar/karşı taraf tekrarında ikinci gider yerine
eşleştirme önerisi çıkar. Belge giderleri ortak muhasebe raporunda görünür.
Tahmin, rezervasyon, sağlayıcı bildirimi ve teyitli kullanım; birim, para birimi
ve kur/kaynak notuyla ayrıdır. Banka mutabakatı/ödeme aktarımı otomatik yapılmaz.

## Yedekle, dene ve taşı

1. Güncellemeden önce mevcut kurulumdan ZIP al; uygulamayı kaldırma. Anahtarı
   güvenli imzalama ortamında tut. Farklı imzalı/imzasız APK doğrudan güncelleme değildir.
2. Eser merkezi **Özel yedek** ile düz ZIP veya en az 10 karakterli parolayla
   AES-256-GCM özel yedek oluştur. Tarayıcı yolu 128 MB; büyük düz ZIP için
   Android Ayarlar veya masaüstü streaming yolu. Parola yedekte/depoda saklanmaz.
3. Arşivi deneme esere ekleyip **deneme doğrulaması** yap: manifest, SHA-256,
   SQLite ve tahmini alan denetlenir. Eski manifest­siz ZIP desteklenir.
4. Yeni/boş Android kurulumda yedeği seç, normal ZIP için parolayı boş bırak;
   şifreli yedekte parolayı gir. Mevcut verinin üstüne geri yüklenmez. Android
   AES-GCM ve belge seçicisi yeni adayda fiziksel kabul bekler.
5. Masaüstü: Python 3.10+, isteğe bağlı `pip install -r tablet/requirements.txt`;
   `python tablet/sunucu/backup_archive.py Yedek.meczup BOS_HEDEF --import`.
   Parola güvenli terminal girişinden sorulur. Sonra `python tablet/sunucu/atolye.py
   --data-dir BOS_HEDEF`. Windows için `tablet/baslat.cmd`, macOS/Linux için
   `sh tablet/baslat.sh` kendi `tablet/veri` klasörünü açar.
6. Geri yükleme boş hedefe atomiktir; hata/boş alan yoksa mevcut veri korunur.
   Eşleştirme, OAuth/API sırları ve imza anahtarı taşınmaz. Yeniden hesap bağla;
   dış takvimleri ve süreli paylaşım kararlarını yeniden incele. Otomatik dış
   işler geri yüklemede duraklatılır.

Kişisel yedek tüm çalışma verisidir. Ekip ZIP'i yalnız seçili eser dosyalarıdır.
Paylaşılabilir kaynak paketi GitHub'daki izlenen dosyalardan hazırlanır; veri,
hesaplar ve imza anahtarı içermez. Android yerel APK; masaüstü Python kaynağı;
iOS/iPadOS yerel sunucu paketi yok, çalışan ana Atölye'ye tarayıcı paneli vardır.
HarmonyOS'ta Android uyumluluğu cihaz/OS sürümüne bağlıdır. Mağaza, broker deneme
hesabı ve bağımsız 24 saat yürütücü ayrı yetki/dağıtım aşamalarıdır.
