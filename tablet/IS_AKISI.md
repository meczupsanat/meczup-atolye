# İşlem bazında devam etme

İş Akışı → Ekip akışları altında açık ekip görevini aç. **İşlem ekle** ile Kurgu,
Altyazı gibi işleri sırayla kaydet. Eski görevler ve teslim sürümleri korunur;
veritabanına işlem ve deneme tabloları ilk açılışta eklenir.

- **Dış araç**: Araç ve modeli, ücret durumunu, biliniyorsa tahmini maliyeti ve
  birimini gir. Başlatma sonrasında işlem **Sonuç bekleniyor** durumunda kalır.
  Aracı elle çalıştır; çıktı dosyasını esere ekleyip işlem kartından seç veya hata
  nedenini kaydet. Atölye bu yoldan sağlayıcı API'sine istek göndermez.
- **Yerel deneme**: Dosya adını ve deneme içeriğini gir. Uygulama yalnız yerel
  deneme dosyası oluşturur. Bu seçenek ses/video üretmez, deşifre yapmaz ve
  sağlayıcı kredisi harcamaz. Gerçek üretim çıktısı olarak kullanılmamalıdır.

Hata kartında işlem adı, hata nedeni ve önceki başarılı çıktının dosyası görünür.
**Yeniden dene** yalnız bu işlemi başlatır; sonraki işlemleri kendiliğinden
çalıştırmaz. Önceki dosyalar, ekip onayları ve teslim sürümleri değişmez. Hatalı
işlem Bugün listesinde takılan işler arasında görünür.

Ücretli veya maliyeti bilinmeyen işlemde başlatma ve her yeniden deneme önce araç
ve maliyet önizlemesini açar. Boş tahmin **Maliyet bilinmiyor** olarak gösterilir;
sıfır tahminden ayrıdır. Kullanıcının o denemeyi ayrıca onaylaması gerekir. Önceki
denemenin onayı tekrar kullanılamaz. Tahmin, sağlayıcıdan otomatik alınmaz; kaydı
açan kişi tarafından girilir. Gerçek harcama mutabakatı mevcut üretim teklifi
ekranındadır; işlem onayı tek başına bir harcama kaydı oluşturmaz.

Tamamlanan işlem yeniden başlatılamaz. Tüm işlemler tamamlanınca mevcut **Sürümü
onaya sun** ve denetim/onay akışı kullanılır. Video dosyasını teslim olarak seç;
altyazı dosyası işlem çıktısında ayrıca korunur. Onaylı video sonraki ekibe
devredilir, yayın için mevcut kullanıcı onayı gerekir.

Sunucu yerel işlem sırasında kapanırsa sadece o işlem hatalı kaydedilir. Dış
araçta sonuç bekleyen işlem yeniden başlatılmaz; sağlayıcıdaki sonucu önce kontrol
et. İşlemler, deneme onayları ve çıktı dosyaları mevcut ZIP yedeğiyle taşınır.

## Doğrulama

`tablet` klasöründe `python -m unittest discover -s test -v` çalıştır. Eşik testi
ses seçkisinin ikinci sürümünü onaylatır, Kurgu'ya devreder, kurgu çıktısından sonra
altyazıyı hataya düşürür ve yalnız altyazıyı yeniden dener. Dosyaları, teslimleri,
denetimleri ve ücret onayını denetler. Testler gerçek sağlayıcı erişimini engeller.

Playwright ve Chromium kuruluysa `node test/workflow_operations_browser.cjs`
hata kartını ve kullanıcı onayını gerçek tarayıcıda, sahte API ile doğrular.
Gerekirse `CHROMIUM_PATH` ile Chromium yolunu belirt.
