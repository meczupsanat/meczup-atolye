# Atölye kararları

Atölye, Meczup Sanat’ın eser üretimini, uzman ekip devirlerini, yayınını ve sonuç ölçümünü aynı iş kaydında birleştirir. İlk uçtan uca senaryolar Ses ve Yankı için Eşik kısa videosu ve İz ve Gölge için kaynaklı sanatçı dosyasıdır.

## Çalışma biçimi

- Tablet ve PC’de oda haritası ana çalışma alanıdır. Bugün ve Ayarlar kayar kenar çubuklarında açılır. Görevler, Eserler ve Yayın Takvimi üstte, talimat, İş Akışı ve Notlar alttadır. Telefon Bugün özeti, Talimat, Durum, görev onayı ve yayın onayı sunar.
- Eser, oda ve ajan erişimi ayrı kayıtlarla yönetilir. Oda klasörleri kaynak, taslak, teslim ve yöntemleri düzenler. Devir, onaylanan teslim sürümüne dayanır.
- İş akışı şablonları editlenebilir ekip görevleri açar. Bir teslim onaylandığında sıradaki adım devralır. Ajan görevinde kayda geçmiş adımlar hata sonrası yeni denemeye aktarılır.
- Google ile başlanır. Gemini metin işlerini destekler. Flow teklifleri aracı, modeli, ayarları ve tahmini krediyi veya kotayı gösterir. Kullanıcı seçimi onaylar. Sağlayıcı kimlik bilgileri, fiyat ve model erişimi ayrı yönetilir. Diğer sağlayıcılar ve MCP ihtiyaca göre ele alınır.
- Sunucu tablet içinde çalışabilir. Veri ZIP yedeğiyle taşınır. Kendi çalışma verisi, paylaşılabilir kaynak ve imza bilgileri ayrı tutulur.

## Açık işler

- MatePad ve telefonla v55 yerleşimi ve bu inceleme dalından derlenecek paket doğrulaması; canlı hesaplar açılmadan uçtan uca deneme.
- Onaylı ekip görevinin uygun ajana otomatik yürütülmesi ve otomatik dosyalama. Yeni şablonlar ve devirler mevcut görevleri açar.
- Flow üretimi bugün elle yürütülür. API üzerinden yürütme, sağlayıcı iş kimliğiyle sonuç takibi ve gerçek kredi mutabakatı açık.
- Gerçek hesaplarda yayın doğrulaması, ölçümün kampanyaya otomatik dönüşü ve deneme finans hesabıyla mutabakat.
- Hazır Python gerektirmeyen taşınabilir masaüstü dağıtımı, farklı ağlardan telefon bağlantısı ve market yayını.

## v55 üzerine üretim güvencesi

İşlem bazında devam etme ayrı dalda kayda alındı. Üretim sonucu dosyasını saklama,
işleme bağlama ve son teslimi onaya sunma ayrı adımlar oldu. Lyria'da tek istek
kimliği, maliyet/gönderim önizlemesi ve yerel çıktı kurtarma eklendi. Dosya ve onaylı
teslim sürümleri yeniden denemede korunur. Dış araçlar hâlâ elle çalıştırılır.

İlk takip sürümü Atölye açıkken yerel sunucuda çalışacak, kalıcı uygulama içi kartlar
kullanacak. Finans için Fed gelişmesi → kaynaklı değerlendirme → kayıt/bildirim;
içerik için takvim olayı → ilgili öneri → görev/taslak → kullanıcı onayı sıradadır.
Bu iki yeni zincir bu teslimde uygulanmadı. Canlı al-sat, kesintisiz servis, Claude,
GPT ve ihtiyaca göre MCP sonraki aşamalardır.

[Durum, kanıt ve öncelikler](DURUM_RAPORU.md) · [Kurtarma kılavuzu](../../tablet/URETIM_DOGRULAMA.md)


## 15 Kasım 2026 — fırsattan kampanyaya

0.56-test.1 MatePad'de açıldı ve telefon paneli bağlandı (kullanıcı doğrulaması).
Eşik ve Lyria cihaz sınamaları bekliyor. Yeni dalın tabanı PR #1 `59dbaeb`;
PR #1 değiştirilmeden açık tutulur. Bu turda yeni APK/sürüm artışı yok.

Öncelik, açık devir dosyası bütünlüğü kontrolü ve Eşik fırsat kartı → kampanya
zinciridir. Kullanıcı tarafından girilen kaynak/sinyal kapsamı, eser ve onaylı
ses sürümü sabitlenir. Analiz, Pazarlama, Kurgu ve Sosyal Medya mevcut ekip
kayıtlarında ilerler; kitle/görsel hazırlığı bağımsızdır. Kaynak metinleri veya
plan onayı üretim, reklam harcaması ya da yayın yetkisi vermez. Üç talimat yolu
eser seçildiğinde ortak ekip kaydına bağlanır; ajan metin onayı ekip teslimini
onaylamaz. Sonuç ve çıkarım esere bağlı saklanıp sonraki brifte seçilebilir.

Düzenli kaynak takibi, telefondan ekip onayı ve finansın resmî olay → kaynaklı
analiz → kalıcı bildirim akışı sonraki sıradadır. Atölye açıkken yerel takip
kararı korunur. Gerçek reklam/emir/yayın ve kesintisiz servis bu turun dışındadır.

[Uygulanan akış ve deneme sırası](../../tablet/FIRSATTAN_KAMPANYAYA.md).


## Görsel ve Kurgu uzmanlaşma pilotu

Taban imzalı 0.57-test.1 kaynağı `6cb7f5f`; PR #1 ve #2 birleştirilmeden
`codex/kurgu-uzmanlasma` dalında devam edilir. Kullanıcının sorunsuz cihaz
kullanımı, tüm ayrı senaryoların geçtiği şeklinde yorumlanmaz.

İş tanımı görüşmesi onaylandığında mevcut ajan yöntemlerine yeni sürüm ekler.
Düzeltme görev, eser veya ajan geneli kapsamıyla önerilir; eski/yeni metin ve
kapsam onaylanmadan mevcut hafıza değişmez. Aynı konu için görev > eser > ajan
önceliği uygulanır; fark görünür. Yeni görev seçilen bağlamı önizletir; geçmiş
görev/teslim yöntemi sonradan değişmez. Kural, dosya erişimi veya harcama/yayın
izni sayılmaz. Otomatik düzeltmeden gizli kalıcı öğrenme yapılmaz.

Pilot normal görev, ekip kartı ve sohbet akışlarına bağlıdır; yeni medya
üretim servisi değildir. Telefon ekip sürümü/dosya inceleme ve ayrı teslim onayı
henüz yoktur; sıradaki öncelik budur. Finans bildirimi, kaynak rutinleri ve diğer
oda uzmanlıkları mevcut yol haritasında kalır. Bu turda yeni APK hazırlanmaz.

[Kullanım, kabul testi ve MatePad kontrolü](../../tablet/AJAN_UZMANLASMA.md).


## Telefon ekip teslimi ve uygulamalı kurgu değerlendirmesi

PR #3 `9d48524` değiştirilmeden ayrı build dalında 58 / 0.58-test.1 imzasız
pilot APK'sı hazırlandı (`6a6da24`). Aynı paket kimliği korunur; eski anahtar ve
sertifika referansı bulunmadığından imzalama ayrı yapılır. APK telefon ekip
onayı kodunu içermez. Telefon çalışması bundan sonra ayrı
`codex/telefon-ekip-onayi` dalına alınır. Önceki üç PR birleştirilmez/değiştirilmez.

Telefon bekleyen teslimi ve sürüme bağlı dosyayı inceleyip aynı sürüme onay veya
gerekçeli düzeltme verebilir. Genel ekip düzenleme açılmaz. İnceleme doğrulaması,
kalıcı istek kimliği, mevcut teslim karar yolu ve tek SQLite işlemi kullanılır.
Bağımsız denetim, kampanya planı, harcama ve yayın kararları ayrıdır.

Sonraki iş Video Kurgucusu için uygulamalı KURGU-01 Eşik sahne planı,
KURGU-02 zamanlanmış altyazı ve KURGU-03 üç konuşmacılı İz ve Gölge kaba kurgudur.
Doğru girdi/sürüm, gerekçeli karar ve gerçek teknik kontrol kanıtı aranır.
Tercih/kapsam testleri kurgu becerisi puanına sayılmaz. Üç görev planlandı;
gerekli örnek kayıt ve bağımsız referanslarla henüz çalıştırılıp puanlanmadı.

[Telefon akışı](../../tablet/TELEFONDAN_EKIP_ONAYI.md) · [Uygulamalı değerlendirme kaydı](../../tablet/VIDEO_KURGU_YETKINLIK.md).
