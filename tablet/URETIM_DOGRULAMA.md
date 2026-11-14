# Üretim çıktısını saklama ve yerel kurtarma

Bu kılavuz v55 üzerine hazırlanan inceleme dalı içindir. Eski v55 APK'ya yeni kaynak kodu kendiliğinden aktarılmaz. Mevcut İş Akışı için [işlem kılavuzunu](IS_AKISI.md) da kullan.

## Eşik: üretim sonucu → Kurgu işlemi → altyazı → teslim

1. Deneme eserinde Müzisyen, Kurgu ve Sosyal Medya erişimini aç. Ses seçkisini dosyasıyla teslim et, denetle ve onayla. Sonraki Kurgu görevinin doğru ses sürümünü devraldığını kontrol et.
2. Kurgu görevine sırayla Kurgu ve Altyazı işlemleri ekle. Dış araç için araç/model, maliyet veya bilinmiyor seçimini kaydet. Ücretli işlem başlatma ve yeniden denemesi ayrıca onay bekler.
3. Kurgu işlemini sonuç bekler duruma getir. Denemede mevcut yerel bir dosya kullan; gerçek üretim yapma.
4. Onaylanmış deneme üretim teklifinde sonuç dosyasını seç. **Sonucun bağlanacağı ekip görevi** ve **Sonucun bağlanacağı işlem** alanlarından Kurgu'yu seç. Bekleyen altyazı, Kurgu sonucu olarak seçilemez.
5. Dosya kaydolur ve Kurgu tamamlanır. Ekip görevi henüz teslim/onay bekler duruma geçmez. Altyazı işlemini ayrı tamamla. Hata verdiyse yalnız altyazıyı yeniden dene; ses ve video dosyaları aynı kalmalı.
6. Tüm işlemler bitince videoyu son teslim dosyası seçerek ayrıca onaya sun, denetle ve onayla. Yayın hazırlığına aynı video sürümü devredilir. Yayın onayı ayrı kalır.

İşlem kaydı olmayan eski görevlerde üretim sonucu yüklemek, seçilmiş görevin teslimini açabilir. Aynı sonuç isteğinin tekrar gelmesi ikinci dosya veya teslim sürümü açmaz. Aynı teklif için farklı dosya içeriğiyle tekrar yükleme reddedilir.

## Lyria üretimi ve belirsiz sonuç

1. Eserin Müzik taslağı bölümünde briefi yaz, **Lyria üretimini önizle** düğmesini kullan. Bu adım Google'a üretim isteği göndermez.
2. Araç, model, 30 saniyelik süre, gönderilecek metin ve maliyet durumu görünür. Mevcut yayımlanmış tarife 0,04 USD/klip; hesapta fiilen harcanan tutarla otomatik mutabakat yapılmaz. Maliyet doğrulanamıyorsa bilinmiyor yazılır. Brief veya dosya adı değişirse yeniden önizle.
3. Gönderim/maliyet onayı işaretlenmeden üretim başlamaz. Testlerde sağlayıcı taklidi kullanılır; bu teslim sırasında gerçek üretim yapılmadı.
4. Her önizlemenin bir istek kimliği vardır. Aynı kimlikle yeniden gönderim mevcut durumu verir. Yeni kimlik ve onay olmadan ikinci sağlayıcı çağrısı yapılmaz.
5. Yanıt belirsiz veya sunucu kesilmişse **Üretim durumunu kontrol et** kullan. Bu eylem yerel kaydı okur. **Belirsiz** sonuçta yeni üretimden önce sağlayıcıdaki kullanımı kontrol et.

Üretilmiş ses önce kalıcı yerel dosyaya yazılır. Ekip/oda dosyalaması başarısız olsa da bu dosya silinmez. Müzisyen erişimi kapanmışsa eser ekranında indirilebilir; oda klasörü bağlantısı bekler. Yönetim ekranında da kurtarma gereken müzik istekleri bulunur.

## Kayıt veya bağlantı bekleyen dosya

- **Kayıt bekliyor:** tam dosya var, eser/üretim veritabanı kaydı tamamlanamadı. Sunucu açılışta yerelden kurtarmayı dener. Dış sağlayıcı çağırmaz.
- **Bağlantı bekliyor:** dosya saklandı; görev/işlem hedefi veya oda klasörü bağlantısı başarısız. Üretim kartından **Yerel kaydı ve işlem bağlantısını tamamla** kullan. Gerekiyorsa açık, sonuç bekleyen başka hedef seç veya yalnız dosyayı sakla. Tamamlanmış bağlantı değiştirilemez.
- **Alınıyor:** dosya yüklemesi sürüyor. İkinci yükleme veya kurtarma ilk yüklemeyi kesmez.
- **Yükleme kesildi:** tam dosya kaydedilmedi. Aynı üretim teklifinin dosyasını yeniden yükle; bu bir sağlayıcı üretimi değildir.
- **Belirsiz:** sağlayıcı çağrısının sonucu doğrulanamadı; otomatik tekrar yok. Geçerli yerel dosya varsa yerel kurtarma kullanılabilir.

Disk dolması veya sağlayıcı yanıtı gelmeden bağlantı kesilmesi halinde elde tam bir dosya olmayabilir. Uygulama bu durumda var olmayan bir çıktıyı kurtardığını söylemez; yeni ücretli isteği kendiliğinden başlatmaz.

## Yedek, API ve uyumluluk

Yedeğe başlamadan bekleyen kayıtları yerelden kurtar. Tam dosyası olup `assets` kaydı olmayan üretim varsa ZIP eksik hazırlanmak yerine açıklayıcı hata verir. Kurtarılan ses/video ve yeni istek tabloları mevcut ZIP biçimiyle taşınır. Hesap belirteçleri ve telefon eşleştirmesi taşınmaz. Kişisel ZIP'i kaynak kodu paketi olarak paylaşma.

Yeni tablolar `music_requests` ve `production_results` ilk açılışta eklenir. Var olan görev/teslim/onay tablolarının sürümleri yeniden yazılmaz. Eski veriler için yeni üretim veya otomatik yayın başlatılmaz.

Ana cihaz API'si:

| Uç | Amaç |
| --- | --- |
| `POST /api/muzik-onizle` | `work/name/prompt` ile yerel önizleme; `request_id`, onay, model ve maliyet döner. |
| `POST /api/muzik-uret` | Aynı içerik + `request_id/approval/consent:true`; tekrarlar aynı istek durumunu döndürür. Eski yalnız `consent` gövdeleri artık yeterli değildir. |
| `GET /api/muzik-istek?id=…` veya `?work=…` | Yerel durum/çıktı veya eser istek listesi. |
| `POST /api/muzik-kurtar` | `id` ile yalnız yerel kayıt ve dosyalama kurtarma. |
| `POST /api/eser-dosya?...` | Mevcut ikili yükleme. Teklifli sonuçta `job`, gerektiğinde `operation/operation_attempt`; işlemsiz eski görevde `job_version`. |
| `POST /api/uretim-sonuc-bagla` | `id` olarak teklif kimliği; isteğe bağlı güncel hedef bilgisiyle yerel kayıt/bağlantı kurtarma. |

Yeni API'ler mevcut ana cihaz kimlik doğrulamasını kullanır. Telefon paneline yeni üretim veya ekip onayı yetkisi eklenmedi. Aynı kimlikle değiştirilmiş içerik, eski işlem denemesi ve farklı eserin hedefi reddedilir. Dosyası kaydedilmiş ama bağlantısı bekleyen cevaplarda `state/error` alanlarını kontrol et; başarılı HTTP cevabı her zaman teslimin onaylandığı anlamına gelmez.

Son PR incelemesinde ücretli sohbet, üretim önerisi ve Gemini ajan görevi oluşturma
istekleri de kalıcı `request_id` ile tekilleştirildi. Sohbette önizlemenin verdiği
kimlik ve onay birlikte kullanılır. Öneri ve görevde istemci aynı gönderim tekrarında
aynı kimliği korur. Bitmiş isteğin sonucu döner; süren veya belirsiz isteğin tekrarı
yeni çağrı yapmaz. Aynı kimlikle farklı içerik reddedilir. Bu alanı göndermeyen
eski ücretli istemciler güvenli biçimde reddedilir. Yerel/demo işlemleri etkilenmez.

Görev işçileri SQLite'ta atomik olarak görev alır. Tamamlanan dosya yeniden adlandırması
POSIX/Android'de dizin eşitlemesiyle kalıcılaştırılır; eşitleme hatasında mevcut dosya
silinmeden yerel kayıt kurtarması beklenir. [MatePad kısa testi](MATEPAD_TEST.md).

## Yerel ve cihaz doğrulaması

`tablet` klasöründe `python -m unittest discover -s test -v` ve Playwright/Chromium kuruluysa `node test/workflow_operations_browser.cjs` çalıştır. Yeni hata senaryoları ve maliyetler tamamen deneme verisidir.

MatePad'de yeni kaynaklardan derlenmiş paketle dosya seçici, video indirme, onay ekranı, klavye, yatay yerleşim, hizmeti durdurma/açma ve ZIP aktarımını kontrol et. Canlı Lyria/Flow hesabı erişimi, gerçek medya kalitesi ve sağlayıcı harcama mutabakatı bu teslimde yapılmadı; ayrı hesap doğrulamasıdır.
