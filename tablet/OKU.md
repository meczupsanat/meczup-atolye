# Meczup Atölye Tablet · Android kaynak paketi

**Güncel sürüm ve test sayıları:** [project-state.json](../project-state.json). **Kurulum:** [KURULUM](../docs/KURULUM.md).

## Toplu geliştirme adayı 0.63-test.1 (tarihsel)

Paket `sanat.meczup.atolye`, versionCode **63**. Güncel kaynak ve test kanıtları
[durum raporunda](../docs/arsiv/DURUM_RAPORU.md), günlük kullanım ve taşıma adımları
[toplu geliştirme kılavuzunda](TOPLU_KULLANIM.md). Aşağıdaki eski sürüm notları
tarihsel kayıttır; güncel sürümü `app/build.gradle` belirler.

Android PDF okuyucu APK'ya pypdf 6.21.4 olarak dahil edilir. Şifreli yedek için
Android'in AES-GCM sağlayıcısı kullanılır. Masaüstünde isteğe bağlı PDF/şifreli
yedek özellikleri için `python3 -m pip install -r tablet/requirements.txt`
çalıştırılır; standart yerel sunucu diğer akışlarda ek Python paketi istemez.

Tablet projesi Chaquopy ile Python çalışma ortamını ve Atölye sunucusunu uygulama içine alır. **Atölye’yi başlat** düğmesi, Android bildirimli hizmetini başlatır ve yönetim ekranını uygulamanın içinde açar. Termux kurulumu gerekmez. Sunucu, ekran kapansa veya uygulama arka plana alınsa da Android hizmeti çalıştığı sürece işleyebilir. **Sunucuyu durdur** düğmesi ve bildirimdeki **Durdur** eylemi yeni iş alımını durdurur ve yürüyen işlemlerin bitmesi için en fazla 15 saniye bekler. Sonraki açılışta kesilen görev Görevler geçmişinde görünür. Teslimi belirsiz kalan gönderinin durumunu Yayın takviminden kontrol edin.

Yönetim ekranı tabletin kendi adresinde, telefon paneli yerel ağda ayrı portta çalışır. Telefonu sağdaki Ayarlar → Telefon bağlantısı üzerinden eşleştirin. Bu proje v13 tablet APK’sının `sanat.meczup.atolye` kimliğini ve uygulama özel alanındaki `Meczup` veri dizinini kullanır. Bu inceleme dalının test sürüm kodu 56, sürüm adı 0.56-test.1’dir; mevcut v55 APK ayrı kalır. Üstüne güncelleme için v13 ile aynı imzalama sertifikası gerekir.

## Son aşamada derleme ve cihaz doğrulaması

Android Studio’da bu klasörü açın. Derleme yapılandırması JDK 17, Gradle 8.9, Android SDK Platform 35 ve Chaquopy 17.2.0 kullanır. Paket ARM64 tablet ve x86_64 emülatör için yapılandırıldı. Google Maven ve Maven Central bağlantısı ilk derlemede gerekli.

**Build → Generate Signed App Bundle or APK → APK → release** yoluyla derleyin. İmza deposu olarak `Meczup_Atolye_Imza_Yedegi.p12` dosyasını seçin ve parolayı Android Studio’ya yerel olarak girin. İmzalı APK’yı yüklemeden önce her iki APK için `apksigner verify --verbose --print-certs APK_YOLU` çalıştırın. İmzalayan sertifikanın SHA-256 özeti v13 ile aynı olmalıdır. Cihazda yüklü v13’ü kaldırmadan imzalı APK’yı güncelleme olarak kurun.

Arşivde bulunan v13 APK’sının v2 imza bloğundan okunan sertifika özeti:
`d21fa92de8bf719fa9337bdcd92f1fc4acc66e03d01640918256b51973dfa29d`.

1. Atölye’yi başlatın. Yönetim ekranı uygulama içinde açılmalı.
2. Telefonu aynı Wi-Fi’da QR ile eşleştirip demo talimatı ve yayın onayı deneyin.
3. Tablet ekranını kilitleyin. Telefon bağlantısını ve zamanı gelen deneme işini kontrol edin.
4. Atölye’yi hem uygulama içinden hem Android bildiriminden durdurup yeniden başlatın. Kayıtların açıldığını, telefonun yeniden bağlandığını ve sıradaki deneme görevinin devam ettiğini kontrol edin.
5. Dosya seçimini, eser indirmeyi ve Suno briefi indirmeyi cihazda sınayın. Eser dosyası ve Suno briefi için Android dosya kaydetme ekranı açılmalı. Bu akış güncel bir Android System WebView gerektirir.
6. Bir deneme eseri ve sohbet kaydı oluşturun. Sunucu çalışırken **ZIP yedeği al** ile dosyayı kaydedin; dosya gece yedeğinin parolasıyla şifreli (`.meczup`) gelir. Dosya seçimini iptal etmeyi ve yedeği boş bir test kurulumunda içe aktarmayı da sınayın. Kayıtların ve eser dosyasının açıldığını kontrol edin.


[Chaquopy Gradle kılavuzu](https://chaquo.com/chaquopy/doc/current/android.html) · [Android hizmet başlatma kılavuzu](https://developer.android.com/develop/background-work/services/fgs/launch)

## Termux kayıtlarını aktarma (eski Termux kurulumundan geçiş)

Tablet uygulamasını kullanan için gerekmez: gece yedeği yeni tablette aynı parolayla kendiliğinden bulunur ve yerinde açılır.

1. Bu kaynak paketini ayrı bir dizine çıkarın. Termux’ta mevcut sunucuyu **Ctrl+C** ile durdurun.
2. Kaynak paketinin çıkarıldığı dizinden şu komutu çalıştırın. Farklı Atölye veri dizini kullanıyorsanız ilk yolu ona göre değiştirin.

   ```sh
   python sunucu/backup_archive.py ~/meczup-v35-test/deneme-verisi ~/storage/downloads/Meczup_Aktarim.zip
   ```

3. APK hazır olduğunda tablet uygulamasını açın ve **Atölye’yi başlat** düğmesine basmadan **Atölye yedeğini içe aktar** seçeneğini kullanın. İndirilenler'den `Meczup_Aktarim.zip` dosyasını seçin.
4. **Yedek aktarıldı** yazınca Atölye’yi başlatın. Eserlerin, sohbetlerin ve görevlerin göründüğünü kontrol edin. Telefonu yeniden eşleştirin ve gerekli platform hesaplarını yeniden bağlayın.

ZIP, SQLite anlık görüntüsünü ve kayıtlı eser dosyalarını içerir. Platform belirteç dosyaları ve telefon eşleştirmesi aktarılmaz. Uygulamanın veri dizini varsa üzerine yazılmaz. Aktarım mevcut yayın takvimini de taşır. Zamanı gelen denemeleri kontrollü yapmak için hesabı bağlamadan önce takvimi inceleyin.

Tablet uygulaması çalışırken **Ayarlar → Sunucu ve yedekleme → ZIP yedeği al** düğmesi gece yedeğinin parolasıyla şifrelenmiş bir yedek (`.meczup`) hazırlar; şifresiz yedek yoktur. Android dosya seçicisinden kaydetme konumunu seçin. Yedekleme için uygulama ek bir çevrimiçi servis kullanmaz.

Masaüstü doğrulaması için `python -m unittest discover -s test -v` çalıştırılabilir.

İşlemleri ayrı kaydetme, yalnız başarısız işlemi yeniden deneme ve denemeye özel
maliyet onayı için [İş Akışı kılavuzuna](IS_AKISI.md) bak.

Üretim ekranından sonucu seçili işleme bağlama ve Lyria'nın tek istek/yerel kurtarma
davranışı için [üretim doğrulama kılavuzunu](URETIM_DOGRULAMA.md) kullan. Yeni kaynak
değişiklikleri için paket yeniden derlenmeli; mevcut v55 APK aynı kalır.

## Masaüstü başlangıcı ve veri taşıma

Windows'ta Python 3.10 veya üstüyle `baslat.cmd` çalıştır. Linux ve macOS'ta `./baslat.sh` kullan. Terminalde gösterilen yerel adresi açıp bağlantı kodunu gir. Veriler başlatıcıların yanındaki `veri` klasöründe tutulur. Telefon panelini aynı ağda açmak için başlatıcıya `--lan` ekle.

Eski, şifresiz bir Android ZIP yedeğini masaüstüne almak için Atölye kapalıyken Python ile `sunucu/backup_archive.py` modülündeki `import_archive` işlevini kullan. Örneğin paket klasöründen:

```sh
python -c "import sys; sys.path.insert(0, 'sunucu'); from backup_archive import import_archive; import_archive('Meczup_Yedek.zip', 'veri')"
```

Linux ve macOS'ta komut `python3` olabilir. `veri` klasöründe mevcut Atölye kaydı varsa boş bir hedef seç. Masaüstü kaydını Android'e taşımak için Atölye kapalıyken `python sunucu/backup_archive.py veri Meczup_Yedek.zip` ile ZIP oluştur. Android'de **Atölye yedeğini içe aktar** seçeneğini kullan. Gerekli Google ve sosyal hesap bağlantılarını yeni cihazda yeniden kur.

**Google raporları** ekranı her sorguda ilgili API'ye ait OAuth erişim belirtecini kullanır. Search Console için `webmasters.readonly`, AdSense için `adsense.readonly`, Gmail sorgusu için `gmail.readonly` kapsamı kullanılır. Google Ads, `adwords` kapsamına ek olarak geliştirici belirteci ve gerekiyorsa yönetici müşteri kimliği ister. Erişim belirteçleri rapor ekranında saklanmaz. Bir rapor satırını veya e-posta önizlemesini ajan sohbetine aktardıktan sonra Gemini'ye gönderilecek içeriği ayrıca gözden geçirirsin.

İmzasız release test paketi ve ayrı imzalama için [MatePad test listesi](MATEPAD_TEST.md).
