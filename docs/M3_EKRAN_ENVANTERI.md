# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **773** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'te **15** düğme kalktı.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 155 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 185 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 62 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 124 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 54 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 27 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
| çıktı | 48 | İzle, oynat, indir, kopyala: sahibin çıktıyı kendi kullanması. Kalır. |
| sonraki | 78 | Sıradaki bir maddenin kapsamında; ne olacağı gerekçede yazılı. |
| otomatik-adayı | 40 | Otomatiğe alınmalı ama bağlı olduğu ekran sıradaki bir maddede yeniden kuruluyor; madde numarası ve ne olacağı gerekçede. |

| Sonraki madde | Sayı |
|---|---|
| M10 | 10 |
| M11 | 38 |
| M12 | 5 |
| M13 | 10 |
| M17 | 6 |
| M3-soru | 20 |
| M6 | 3 |
| M7 | 21 |
| M8 | 5 |

## M3'te kalkanlar

| Dosya | Düğme | Neden |
|---|---|---|
| index.html | Yenile #today-refresh | Bugün 5 sn'de bir kendiliğinden yenileniyor. |
| index.html | Eşik örneği #example | Talimat kutusuna örnek metin dolduran deneme düğmesi; gerçek kullanımda işlevi yok. |
| calisma.js | Durumu yenile | Yayın listesi 10 sn'de bir kendiliğinden yenileniyor (telefonda da). |
| calisma.js | Gemini modellerini güncelle | Model listesi günde bir kendiliğinden güncelleniyor (gemini_catalog_tick; anahtar girilince de). |
| automation-studio.js | Bağlı hesap belirteçlerini şimdi yenile | Raporlama işçisi süresi dolmadan kendisi yeniliyor. |
| automation-studio.js | Tasarı radarını şimdi çalıştır | Araştırma işçisi seçilen aralıkla kendisi çalıştırıyor. |
| automation-studio.js | Seçili odaları şimdi tara | Odalar seçilen aralıkla kendiliğinden taranıyor (seçim kutularıyla birlikte kalktı). |
| automation-studio.js | Tüm aktif odaları şimdi tara | Aynı neden. |
| automation-studio.js | Bu odayı tara | Aynı neden. |
| automation-studio.js | RSS kaynaklarını şimdi tara | Açık RSS kaynakları vakti gelince kendiliğinden taranıyor. |
| automation-studio.js | Bağlı hesaplardan yeni yorumları şimdi tara | Yorumlar arka planda kendiliğinden taranıyor (raporlama işçisi). |
| dis-servisler.js | Takvimi şimdi eşitle | Saatte bir kendiliğinden; izin verildiği an ilk eşitleme 2 sn içinde. |
| episode-studio.js | Tek tık: Gemini ücretsiz %99 freni kur (1500/gün) | Fren Gemini bağlanınca ve ilk zincirde kendiliğinden kuruluyor. |
| episode-studio.js | Hazırlık durumunu yenile | Hazırlık listesi 2 sn'de bir kendiliğinden yenileniyor. |
| personal-studio.js | Durumu yenile | Çalışan zincir 1,8 sn'de bir kendiliğinden yenileniyor. |

## Gerekçeler

- **G1** · sonraki · M8: window.confirm Android kabuğunda görünmüyor; sayfa içi onay satırına dönecek.
- **G2** · sonraki · M17: Açılır pencere (İ3). Atölye araçlarının hepsi tek pencerede (desk-dialog) açılıyor; ajan balonu ve sohbet çerçevesi sürüklenen pencere. Sayfa içi panele dönecek (yeni madde M17).
- **G3** · bağlantı: Cihaz kodu girişi: kimlik bilgisi sahipte.
- **G4** · sonraki · M17: Telefon eşleştirme penceresinin kapatma formu (açılır pencere, İ3).
- **G5** · istek: Sahibin talimat, sohbet ve not kutusu.
- **G6** · sonraki · M10: Eski Gelişim ekranının girişi; M10'da kalkar ya da güncel duruma bağlanır.
- **G7** · gezinme: Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. (Eser içindekiler M11'de sadeleşir, pencereler M17'de sayfa içine iner.)
- **G8** · otomatik-adayı · M6: Kaynak, rutinler açıksa vakti gelince kendiliğinden taranıyor; rutinler kapalıyken tek yol bu. M6'da kaynak olayları tek satıra inerken rutin açık/kapalı durumu oraya taşınır ve düğme kalkar.
- **G9** · istek: Flow'da üretilecek sahneyi seçme (sahibin kendi Flow üretimi).
- **G10** · çıktı: Önceki odadan devralınan dosyayı indirme. Kalır.
- **G11** · istek: Sahibin izin verdiği MCP aracını çalıştırma formu (etiket aracın adıdır).
- **G12** · sonraki · M11: Geliştirici çıktısı (kanıt, manifest, tanı, devir). Eser ekranında ana görünümden çıkıp 'Diğer'e iner.
- **G13** · sonraki · M7: Kabul sihirbazı: M7'de kendisi başlar, deneme verisinden yargı istemez; adım düğmeleri orada sadeleşir.
- **G14** · sonraki · M10: Eski Gelişim ekranı: M10'da kalkar ya da güncel duruma (S28 + Sonraki tur) bağlanır.
- **G15** · sonraki · M6: 'Kaynak olayı' kartları M6'da tek satıra iner.
- **G16** · otomatik-adayı · M11: Ham iş kuyruğu denetimi (Duraklat / Devam et / İptal et / Yeniden dene, kuyruğu elle işle): iç adım. Kuyruk arka planda işleniyor; M11'de 'Diğer'e iner, elle işleme kalkar.
- **G17** · sonraki · M12: Sonucu belirsiz istek (çift ücret riski) için güvenli tekrar sorgusu; M12'de 'Yarım kalan' tek satıra ve 'yeniden dene'ye iner.
- **G18** · sonraki · M12: Ek dosyanın modele gönderimi için açık onay (kişisel eser ücretsiz katmana gitmez kuralı). M12'de onay kartı ne/kimden/neden gösterir.
- **G19** · sonraki · M3-soru: Eski elle plan ekranına (Meczup Planı) götürür; M2b'den sonra süreci Meczup kuruyor. Kaldırılması sahibe soruldu.
- **G20** · sonraki · M3-soru: Meczup Planı (GEL-011, odaları sahibin seçtiği elle plan): M2b'den sonra süreci Meczup kuruyor. Ekranın kalkması sahibe soruldu; cevaba göre kalkar ya da 'Diğer'e iner.
- **G21** · sonraki · M3-soru: Meczup Planı ekranının girişi; sahibin cevabına bağlı.
- **G22** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G23** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G24** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G25** · otomatik-adayı · M11: İki adımlı 'önce önizle, sonra onayla' akışının ilk adımı. Önizleme kendiliğinden gösterilip tek onaya inmeli; eser ekranı M11'de yeniden kurulurken birleşir.
- **G26** · sonraki · M3-soru: Tek model çağrısı için açık onay. Ücretsiz katmanda (0 $) bu onay İ1'e aykırı; ücretli çağrıda ve kişisel eser metninde kalmalı. Sahibe soruldu.
- **G27** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G28** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G29** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G30** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G31** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G32** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:214 | düğme | Yeni çalışmayı başlat | karar | G31 |
| web/atolye.js:277 | düğme | Ekip teslimi · «…» | istek | G27 |
| web/atolye.js:294 | düğme | Öneriyi onayla | karar | G31 |
| web/atolye.js:295 | düğme | Düzeltme iste | karar | G31 |
| web/atolye.js:297 | düğme | Kaldığı yerden dene | karar | G31 |
| web/atolye.js:632 | pencere | deskDialog | sonraki · M17 | G2 |
| web/atolye.js:636 | pencere | agentBubble | sonraki · M17 | G2 |
| web/atolye.js:729 | düğme | Planı ve ek oda Gemini denetimini onayla / Bu bağlamla görevi aç | sonraki · M3-soru | G26 |
| web/atolye.js:880 | düğme | «boş» | istek | G27 |
| web/atolye.js:924 | düğme | «boş» | istek | G27 |
| web/atolye.js:989 | düğme | «boş» | istek | G27 |
| web/atolye.js:1219 | düğme | Fırsat takibini aç | gezinme | G7 |
| web/atolye.js:157 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/automation-studio.js:56 | form | Bu ay için tek seferlik aşım onayı ver | ayar | G30 |
| web/automation-studio.js:80 | form | Otomasyon kurallarını kaydet | ayar | G30 |
| web/automation-studio.js:123 | form | Uzak telefon adresini kaydet | bağlantı | G29 |
| web/automation-studio.js:131 | düğme | Telefon eşleştirme ve QR ekranını aç | bağlantı | G29 |
| web/automation-studio.js:199 | düğme | Oda eşlemesini kaydet | istek | G27 |
| web/automation-studio.js:204 | düğme | Ana hesap yap | bağlantı | G29 |
| web/automation-studio.js:210 | düğme | Bağlantıyı kopar | bağlantı | G29 |
| web/automation-studio.js:230 | form | Tarayıcıda tek tıkla bağlan | bağlantı | G29 |
| web/automation-studio.js:266 | form | Hesabı kalıcı olarak ekle | bağlantı | G29 |
| web/automation-studio.js:378 | düğme | Radar konularını kaydet | ayar | G30 |
| web/automation-studio.js:453 | düğme | Konuları kaydet | ayar | G30 |
| web/automation-studio.js:501 | düğme | Kaldır | karar | G31 |
| web/automation-studio.js:520 | form | Gündem kaynağı ekle | ayar | G30 |
| web/automation-studio.js:540 | düğme | ✅ Onayla ve Odada Başlat | karar | G31 |
| web/automation-studio.js:549 | düğme | ⏸ Ertele | vazgeç | G32 |
| web/automation-studio.js:554 | düğme | ✕ Reddet | karar | G31 |
| web/automation-studio.js:578 | form | Takvime özel gün ekle | ayar | G30 |
| web/automation-studio.js:601 | düğme | Uzman önerisini onayla | karar | G31 |
| web/automation-studio.js:607 | düğme | Şimdilik kalsın | vazgeç | G32 |
| web/automation-studio.js:650 | düğme | Reels MP4 indir / 9:16 Kartı indir | çıktı | G28 |
| web/automation-studio.js:656 | düğme | ✅ Onayla ve Takvime Al | karar | G31 |
| web/automation-studio.js:666 | düğme | ✕ Reddet | karar | G31 |
| web/automation-studio.js:703 | düğme | Onayla ve Yanıtla | karar | G31 |
| web/automation-studio.js:709 | düğme | Kapat | gezinme | G7 |
| web/automation-studio.js:728 | form | Taslak oluştur | istek | G27 |
| web/automation-studio.js:787 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G28 |
| web/automation-studio.js:802 | düğme | ✅ Onayla ve Takvime Al | karar | G31 |
| web/automation-studio.js:811 | düğme | ↩ Düzeltme İste | karar | G31 |
| web/automation-studio.js:821 | düğme | ✕ Reddet | karar | G31 |
| web/automation-studio.js:857 | düğme | ✅ Onayla ve Odada Başlat | karar | G31 |
| web/automation-studio.js:866 | düğme | ⏸ Ertele | vazgeç | G32 |
| web/automation-studio.js:874 | düğme | ✕ Reddet | karar | G31 |
| web/automation-studio.js:901 | düğme | ✅ Beceri Önerisini Onayla | karar | G31 |
| web/automation-studio.js:909 | düğme | ✕ Reddet | karar | G31 |
| web/automation-studio.js:935 | düğme | ✅ Onayla ve Yanıtla | karar | G31 |
| web/automation-studio.js:941 | düğme | Kapat | gezinme | G7 |
| web/automation-studio.js:963 | düğme | ✅ Uzman önerisini onayla | karar | G31 |
| web/automation-studio.js:969 | düğme | Şimdilik kalsın | vazgeç | G32 |
| web/automation-studio.js:1013 | form | Eser ayarını elle kaydet | ayar | G30 |
| web/automation-studio.js:1038 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G30 |
| web/automation-studio.js:1045 | düğme | Otomatik kurala dön | ayar | G30 |
| web/automation-studio.js:1061 | düğme | Dublajı kapat / Dublajı aç | ayar | G30 |
| web/automation-studio.js:1062 | düğme | Varsayılana dön | ayar | G30 |
| web/automation-studio.js:1073 | form | Global dublaj ses kaydı üret (WAV) | karar | G31 |
| web/automation-studio.js:1086 | düğme | WAV indir | çıktı | G28 |
| web/automation-studio.js:1105 | düğme | Geri al | vazgeç | G32 |
| web/automation-studio.js:1141 | düğme | Güven ver | ayar | G30 |
| web/automation-studio.js:1142 | düğme | Tüm platformlar | gezinme | G7 |
| web/automation-studio.js:1143 | düğme | Şimdilik değil | vazgeç | G32 |
| web/automation-studio.js:1145 | düğme | Güveni geri çek | ayar | G30 |
| web/automation-studio.js:1151 | düğme | Yeniden güven | ayar | G30 |
| web/automation-studio.js:1182 | düğme | Kaldır | karar | G31 |
| web/automation-studio.js:1189 | form | Kalıp ekle | ayar | G30 |
| web/automation-studio.js:1199 | form | Eşiği kaydet | ayar | G30 |
| web/automation-studio.js:1292 | düğme | Yalnız  için güven «…» | ayar | G30 |
| web/automation-studio.js:1296 | düğme | Tüm platformlarda güven | ayar | G30 |
| web/automation-studio.js:1300 | düğme | Şimdilik onay bende kalsın | vazgeç | G32 |
| web/calisma.js:39 | düğme | «label» | istek | G27 |
| web/calisma.js:53 | düğme | Son eser () «…» | istek | G27 |
| web/calisma.js:59 | düğme | Başka eser · Başlat | karar | G31 |
| web/calisma.js:61 | düğme | Yeni eser / araştırma | istek | G27 |
| web/calisma.js:109 | düğme | ← «…» | gezinme | G7 |
| web/calisma.js:148 | form | Eseri güncelle / Eseri oluştur | istek | G27 |
| web/calisma.js:210 | düğme | «boş» | istek | G27 |
| web/calisma.js:263 | düğme | Tüm eserler | gezinme | G7 |
| web/calisma.js:263 | düğme | Oda erişimini düzenle | gezinme | G7 |
| web/calisma.js:264 | düğme | Ekip akışı | gezinme | G7 |
| web/calisma.js:265 | düğme | Kampanyalar ve çıkarımlar | gezinme | G7 |
| web/calisma.js:266 | düğme | Üretim teklifleri | gezinme | G7 |
| web/calisma.js:267 | düğme | Oda ve ajan dosyaları | gezinme | G7 |
| web/calisma.js:268 | düğme | Performans | gezinme | G7 |
| web/calisma.js:269 | düğme | Muhasebe | gezinme | G7 |
| web/calisma.js:276 | düğme | İndir | çıktı | G28 |
| web/calisma.js:280 | form | Dosyayı ekle | istek | G27 |
| web/calisma.js:288 | form | Bağlantıyı ekle | istek | G27 |
| web/calisma.js:294 | düğme | «roomNames[room]» | istek | G27 |
| web/calisma.js:377 | form | Değişikliği onayla | karar | G31 |
| web/calisma.js:391 | düğme | Sohbete dön | gezinme | G7 |
| web/calisma.js:406 | form | İş tanımını onaya sun | karar | G31 |
| web/calisma.js:420 | form | Kural önerisini hazırla | istek | G27 |
| web/calisma.js:436 | düğme | Sohbete dön | gezinme | G7 |
| web/calisma.js:448 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G30 |
| web/calisma.js:467 | form | Yeni beceriyi onaya sun | karar | G31 |
| web/calisma.js:488 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G31 |
| web/calisma.js:535 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G24 |
| web/calisma.js:548 | düğme | Ajan iş tanımı ve kurallar | gezinme | G7 |
| web/calisma.js:550 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G7 |
| web/calisma.js:553 | düğme | Görev ver | istek | G27 |
| web/calisma.js:595 | form | Kaydı onayla | karar | G31 |
| web/calisma.js:616 | düğme | Yeni hafıza kaydı | istek | G27 |
| web/calisma.js:616 | düğme | Karar olarak kaydet | istek | G27 |
| web/calisma.js:621 | düğme | Yeni sürüm kaydet | istek | G27 |
| web/calisma.js:767 | düğme | Düzeltmeyi kurala dönüştür | karar | G31 |
| web/calisma.js:769 | düğme | Yanıttan beceri taslağı çıkar | istek | G27 |
| web/calisma.js:772 | düğme | Karar olarak kaydet | istek | G27 |
| web/calisma.js:776 | düğme | Yayın taslağına al | istek | G27 |
| web/calisma.js:779 | düğme | Kampanya taslağına al | istek | G27 |
| web/calisma.js:783 | düğme | Yanıtı ajan klasörüne kaydet | istek | G27 |
| web/calisma.js:786 | form | Dosyayı kaydet | istek | G27 |
| web/calisma.js:796 | düğme | Üretim teklifine al | istek | G27 |
| web/calisma.js:799 | düğme | Yanıtı teslim için düzenle | istek | G27 |
| web/calisma.js:802 | form | Bu metni onaya sun | karar | G31 |
| web/calisma.js:832 | düğme | «boş» | istek | G27 |
| web/calisma.js:837 | düğme | Gemini bağla | bağlantı | G29 |
| web/calisma.js:845 | düğme | @ «…» | istek | G27 |
| web/calisma.js:935 | form | Gönder | istek | G27 |
| web/calisma.js:962 | düğme | Çıkar | istek | G27 |
| web/calisma.js:975 | düğme | Gemini’ye gönder | sonraki · M3-soru | G26 |
| web/calisma.js:981 | düğme | Vazgeç | vazgeç | G32 |
| web/calisma.js:1026 | düğme | «directLabel» | istek | G27 |
| web/calisma.js:1100 | düğme | Coinbase fiyatını getir | istek | G27 |
| web/calisma.js:1106 | form | Sanal işlemi kaydet | istek | G27 |
| web/calisma.js:1118 | düğme | Portföyü yenile | otomatik-adayı · M13 | G24 |
| web/calisma.js:1141 | form | Geçmiş veride dene | istek | G27 |
| web/calisma.js:1165 | form | Arama ifadesini Crossref’e gönder | istek | G27 |
| web/calisma.js:1170 | düğme | Kaynak notu oluştur | istek | G27 |
| web/calisma.js:1192 | düğme | Kaynak notu oluştur | istek | G27 |
| web/calisma.js:1213 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G7 |
| web/calisma.js:1259 | form | YouTube kanalını doğrula | bağlantı | G29 |
| web/calisma.js:1272 | düğme | YouTube bağlantısını kaldır | bağlantı | G29 |
| web/calisma.js:1287 | form | YouTube’a özel yükle | istek | G27 |
| web/calisma.js:1338 | form | hesabını doğrula «…» | bağlantı | G29 |
| web/calisma.js:1354 | düğme | Bağlantıyı kaldır | bağlantı | G29 |
| web/calisma.js:1377 | düğme | Tüm yayınlara dön | gezinme | G7 |
| web/calisma.js:1378 | düğme | Yönetime dön | gezinme | G7 |
| web/calisma.js:1387 | form | Gemini anahtarını kaydet ve etkinleştir | bağlantı | G29 |
| web/calisma.js:1404 | form | Ücretli anahtarı kaydet | bağlantı | G29 |
| web/calisma.js:1417 | düğme | Ücretli anahtarı kaldır | bağlantı | G29 |
| web/calisma.js:1424 | düğme | Kayıtlı Gemini anahtarını kaldır | bağlantı | G29 |
| web/calisma.js:1433 | form | X hesabını doğrula | bağlantı | G29 |
| web/calisma.js:1441 | düğme | X bağlantısını kaldır | bağlantı | G29 |
| web/calisma.js:1558 | form | Onaya gönder | karar | G31 |
| web/calisma.js:1617 | düğme | Önceki yayın kaydını aç | gezinme | G7 |
| web/calisma.js:1648 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G31 |
| web/calisma.js:1658 | düğme | Düzenle | istek | G27 |
| web/calisma.js:1663 | düğme | İşlemi yeniden sıraya al | karar | G31 |
| web/calisma.js:1670 | düğme | İptal et | vazgeç | G32 |
| web/calisma.js:1686 | form | Kontrolü kaydet | istek | G27 |
| web/calisma.js:1698 | düğme | Yeni taslağa kopyala | çıktı | G28 |
| web/calisma.js:1708 | form | Yayın bağlantısını kaydet | istek | G27 |
| web/calisma.js:1719 | düğme | Yeni taslak üretimini durdur | karar | G31 |
| web/calisma.js:1761 | form | Fırsatı kaydet | istek | G27 |
| web/calisma.js:1808 | düğme | Kartı düzenle | istek | G27 |
| web/calisma.js:1818 | düğme | Görev aç | gezinme | G7 |
| web/calisma.js:1821 | düğme | Mevcut kampanya görevini aç | gezinme | G7 |
| web/calisma.js:1822 | düğme | Arşivden çıkar / Arşivle | karar | G31 |
| web/calisma.js:1859 | form | Kampanya görevini aç | gezinme | G7 |
| web/calisma.js:1901 | form | Veriyi getir | istek | G27 |
| web/calisma.js:1918 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G31 |
| web/calisma.js:1985 | düğme | Kaydet | istek | G27 |
| web/calisma.js:1986 | düğme | Hayır | karar | G31 |
| web/calisma.js:1991 | düğme | Geri al / Tamam | vazgeç | G32 |
| web/calisma.js:1997 | düğme | Ekle | karar | G31 |
| web/calisma.js:1998 | düğme | Hayır | karar | G31 |
| web/calisma.js:2003 | düğme | Tamam | vazgeç | G32 |
| web/calisma.js:2050 | düğme | «boş» | istek | G27 |
| web/calisma.js:2070 | düğme | Yeniden dene | karar | G31 |
| web/calisma.js:2076 | düğme | Geri al | vazgeç | G32 |
| web/calisma.js:2084 | düğme | Daha az göster / Tümünü göster | gezinme | G7 |
| web/calisma.js:2119 | düğme | Sohbet olarak kalsın | vazgeç | G32 |
| web/calisma.js:2124 | düğme | Başlat | karar | G31 |
| web/calisma.js:2239 | düğme | Bağlantıyı kaldır | bağlantı | G29 |
| web/calisma.js:2241 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G29 |
| web/calisma.js:2253 | düğme | Suno briefini indir | çıktı | G28 |
| web/calisma.js:2275 | düğme | Müzik çıktısını indir | çıktı | G28 |
| web/calisma.js:2276 | düğme | Üretim durumunu kontrol et | otomatik-adayı · M13 | G24 |
| web/calisma.js:2280 | düğme | Yerel müzik kaydını kurtar | istek | G27 |
| web/calisma.js:2342 | form | Onaylı sürümü devret / Görevi aç | karar | G31 |
| web/calisma.js:2391 | düğme | Adımı aç | gezinme | G7 |
| web/calisma.js:2404 | form | Zinciri başlat | karar | G31 |
| web/calisma.js:2408 | düğme | Adım ekle | istek | G27 |
| web/calisma.js:2426 | düğme | Adımı kaldır | karar | G31 |
| web/calisma.js:2443 | düğme | Şablonu yükle | istek | G27 |
| web/calisma.js:2524 | form | İşlemi kaydet | istek | G27 |
| web/calisma.js:2549 | düğme | Son başarılı dosyayı indir | çıktı | G28 |
| web/calisma.js:2553 | düğme | İşlem çıktısını indir | çıktı | G28 |
| web/calisma.js:2557 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G31 |
| web/calisma.js:2572 | düğme | Bu denemeyi onayla ve başlat | karar | G31 |
| web/calisma.js:2576 | düğme | Vazgeç | vazgeç | G32 |
| web/calisma.js:2586 | form | İşlem çıktısını kaydet | istek | G27 |
| web/calisma.js:2593 | form | İşlemi hatalı olarak kaydet | karar | G31 |
| web/calisma.js:2631 | form | Kaynak ses aralığını sabitle | istek | G27 |
| web/calisma.js:2635 | düğme | Ajan iş tanımı ve kurallar | gezinme | G7 |
| web/calisma.js:2656 | düğme | Onaylı sesi indir | çıktı | G28 |
| web/calisma.js:2657 | düğme | Kampanya planı ve sonuçlar | gezinme | G7 |
| web/calisma.js:2660 | düğme | görevini aç «…» | istek | G27 |
| web/calisma.js:2672 | düğme | Devralınan dosya | çıktı | G10 |
| web/calisma.js:2687 | düğme | Paket dosyasını indir · «…» | çıktı | G28 |
| web/calisma.js:2692 | düğme | Sürüm dosyasını indir | çıktı | G28 |
| web/calisma.js:2731 | form | Sürümü onaya sun | karar | G31 |
| web/calisma.js:2738 | düğme | Bu görev için ajan çalışması başlat | karar | G31 |
| web/calisma.js:2754 | düğme | Üretim teklifi hazırla | karar | G31 |
| web/calisma.js:2758 | düğme | Sohbette çalış | gezinme | G7 |
| web/calisma.js:2767 | form | Düzeltmeye gönder | karar | G31 |
| web/calisma.js:2769 | düğme | Bu düzeltme için kural öner | karar | G31 |
| web/calisma.js:2783 | form | Bu sürümü onayla | karar | G31 |
| web/calisma.js:2785 | düğme | Bu sürümü onayla | karar | G31 |
| web/calisma.js:2791 | düğme | Yayın taslağı hazırla | karar | G31 |
| web/calisma.js:2813 | form | Hedef sözleşmesi oluştur | karar | G31 |
| web/calisma.js:2860 | düğme | Plan teslimlerini eşitle | otomatik-adayı · M13 | G24 |
| web/calisma.js:2866 | form | Adımları kaydet | istek | G27 |
| web/calisma.js:2886 | form | Görevi bağla | istek | G27 |
| web/calisma.js:2894 | form | Bu adım için yeni görev aç | gezinme | G7 |
| web/calisma.js:2909 | düğme | Bu ekip görevini aç | gezinme | G7 |
| web/calisma.js:2916 | form | Yerel çalışma metnini taslak olarak kaydet | istek | G27 |
| web/calisma.js:2937 | form | Taslağı ücretsiz metin kontrolünden geçir | istek | G27 |
| web/calisma.js:2958 | düğme | Teslim metnini önizle | otomatik-adayı · M11 | G25 |
| web/calisma.js:2965 | düğme | Ekip denetimine gönder (açık onay) | karar | G31 |
| web/calisma.js:2993 | form | Gemini metnini ve maliyet kapsamını önizle | otomatik-adayı · M11 | G25 |
| web/calisma.js:3000 | düğme | Bu metinle tek Gemini çağrısını onayla | sonraki · M3-soru | G26 |
| web/calisma.js:3020 | form | Onaylı teslimi doğrula | karar | G31 |
| web/calisma.js:3031 | form | İlerleme kaydet | istek | G27 |
| web/calisma.js:3044 | form | Hedefi tamamla | karar | G31 |
| web/calisma.js:3060 | düğme | Plan ve görev bağlantıları | gezinme | G7 |
| web/calisma.js:3070 | düğme | «labels[action]» | istek | G27 |
| web/calisma.js:3092 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:3097 | düğme | Tüm ekip akışı | gezinme | G7 |
| web/calisma.js:3118 | form | Yöntemi kaydet | istek | G27 |
| web/calisma.js:3132 | form | Kaydet | istek | G27 |
| web/calisma.js:3161 | form | Model bütçesini kaydet | ayar | G30 |
| web/calisma.js:3167 | düğme | Model sınırını kaldır | karar | G31 |
| web/calisma.js:3183 | form | Teyidi kaydet | karar | G31 |
| web/calisma.js:3199 | düğme | Eserlere git | gezinme | G7 |
| web/calisma.js:3205 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:3216 | düğme | Yayın takviminde YouTube kanalını bağla | bağlantı | G29 |
| web/calisma.js:3220 | form | Son 28 günü sorgula ve kaydet | istek | G27 |
| web/calisma.js:3238 | düğme | Takibi durdur / Takibi yeniden aç | karar | G31 |
| web/calisma.js:3256 | düğme | Günlük takibi aç | gezinme | G7 |
| web/calisma.js:3270 | düğme | Kampanya taslağına al | istek | G27 |
| web/calisma.js:3273 | düğme | Pazarlama ajanıyla değerlendir | karar | G31 |
| web/calisma.js:3277 | düğme | Esere Pazarlama erişimi ekle | istek | G27 |
| web/calisma.js:3338 | form | Takibe ekle | istek | G27 |
| web/calisma.js:3362 | düğme | «entry.document_name» | istek | G27 |
| web/calisma.js:3366 | form | Belgeyi güncelle | istek | G27 |
| web/calisma.js:3373 | düğme | Gerçekleşti olarak işaretle | karar | G31 |
| web/calisma.js:3374 | düğme | Takibi iptal et | karar | G31 |
| web/calisma.js:3395 | form | Dönemi göster | gezinme | G7 |
| web/calisma.js:3397 | düğme | Kampanyalar | gezinme | G7 |
| web/calisma.js:3398 | düğme | Proje bütçesi ve gider kaydı | gezinme | G7 |
| web/calisma.js:3403 | düğme | CSV olarak kaydet | çıktı | G28 |
| web/calisma.js:3444 | düğme | «work.title» | istek | G27 |
| web/calisma.js:3479 | düğme | Yönetimi yenile | otomatik-adayı · M13 | G24 |
| web/calisma.js:3487 | düğme | «item.title» | istek | G27 |
| web/calisma.js:3493 | düğme | Yayın takvimine git | gezinme | G7 |
| web/calisma.js:3499 | düğme | Son 28 günü sorgula | istek | G27 |
| web/calisma.js:3536 | form | Kaynağı teslim sürümüne ekle | istek | G27 |
| web/calisma.js:3553 | form | Denetim sonucunu kaydet | istek | G27 |
| web/calisma.js:3575 | form | İncelemeyi kaydet | istek | G27 |
| web/calisma.js:3608 | form | Ölçümü kaydet | istek | G27 |
| web/calisma.js:3629 | form | Örneği kaydet | istek | G27 |
| web/calisma.js:3664 | düğme | Kanıtı JSON olarak indir | sonraki · M11 | G12 |
| web/calisma.js:3671 | form | Değerlendirmeyi kaydet | istek | G27 |
| web/calisma.js:3694 | form | Karşılaştırma sonucunu kaydet | istek | G27 |
| web/calisma.js:3722 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G27 |
| web/calisma.js:3760 | form | Gönderilecek içeriği önizle | otomatik-adayı · M11 | G25 |
| web/calisma.js:3769 | düğme | Onayla ve Gemini’ye gönder | sonraki · M3-soru | G26 |
| web/calisma.js:3796 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:3815 | form | Klasöre yerleştir | istek | G27 |
| web/calisma.js:3822 | düğme | İndir | çıktı | G28 |
| web/calisma.js:3834 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:3835 | düğme | Oda ve ajan dosyaları | gezinme | G7 |
| web/calisma.js:3853 | düğme | Araç seçeneği ekle | istek | G27 |
| web/calisma.js:3916 | düğme | Seçeneği kaldır | karar | G31 |
| web/calisma.js:3935 | form | Teklifi onaya sun | karar | G31 |
| web/calisma.js:3948 | düğme | Ajandan araç önerisi al | istek | G27 |
| web/calisma.js:3965 | düğme | Tüm teklifleri göster | gezinme | G7 |
| web/calisma.js:4036 | form | Bu seçeneği onayla | karar | G31 |
| web/calisma.js:4051 | form | Üretim sonucunu kaydet | karar | G31 |
| web/calisma.js:4069 | düğme | Teklifi iptal et | karar | G31 |
| web/calisma.js:4073 | düğme | · İndir «…» | çıktı | G28 |
| web/calisma.js:4079 | form | Yerel kaydı ve işlem bağlantısını tamamla | istek | G27 |
| web/calisma.js:2446 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/chat-workspace.js:56 | düğme | − | istek | G27 |
| web/chat-workspace.js:67 | düğme | × | istek | G27 |
| web/chat-workspace.js:78 | düğme | «title» | istek | G27 |
| web/chat-workspace.js:98 | pencere | frame | sonraki · M17 | G2 |
| web/chat-workspace.js:198 | düğme | «action.label» | istek | G27 |
| web/chat-workspace.js:391 | düğme | Çalıştır | karar | G31 |
| web/chat-workspace.js:394 | düğme | Vazgeç | vazgeç | G32 |
| web/chat-workspace.js:425 | düğme | Kopyala | çıktı | G28 |
| web/chat-workspace.js:426 | düğme | Seslendir | çıktı | G28 |
| web/chat-workspace.js:427 | düğme | Talimata çevir | istek | G27 |
| web/chat-workspace.js:428 | düğme | Seç | istek | G27 |
| web/chat-workspace.js:484 | düğme | Derle | istek | G27 |
| web/chat-workspace.js:485 | düğme | Talimata çevir | istek | G27 |
| web/chat-workspace.js:487 | düğme | Bırak | vazgeç | G32 |
| web/cinecode-player.js:296 | düğme | 3B’yi yine dene | karar | G31 |
| web/cinecode-player.js:352 | düğme | ▶ Sesli Oynat / Duraklat | çıktı | G28 |
| web/cinecode-player.js:373 | düğme | ⏮ Başa sar | çıktı | G28 |
| web/cinecode-player.js:388 | düğme | 6 Kare Ön Kontrol Kolajı | otomatik-adayı · M11 | G25 |
| web/cinecode-player.js:413 | düğme | 🎬 Tablette Sesli Video Üret | karar | G31 |
| web/cinecode-player.js:532 | düğme | Canlı stüdyoyu kapat | gezinme | G7 |
| web/dis-servisler.js:22 | düğme | Google izinlerini genişlet (bir kez) | bağlantı | G29 |
| web/dis-servisler.js:52 | düğme | Gönder | istek | G27 |
| web/dis-servisler.js:57 | düğme | Sil | karar | G31 |
| web/dis-servisler.js:69 | form | Gmail'e taslak olarak koy | istek | G27 |
| web/dis-servisler.js:87 | form | Drive'da ara | istek | G27 |
| web/dis-servisler.js:94 | düğme | Esere al | istek | G27 |
| web/dis-servisler.js:127 | düğme | Kapat / Aç | gezinme | G7 |
| web/dis-servisler.js:134 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G29 |
| web/dis-servisler.js:152 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G29 |
| web/dis-servisler.js:160 | düğme | EVDS bağlantısını kaldır | bağlantı | G29 |
| web/dis-servisler.js:173 | form | Dağıtım paketini hazırla | istek | G27 |
| web/episode-studio.js:39 | düğme | Bu adıma geç | gezinme | G7 |
| web/episode-studio.js:43 | düğme | «lbl» | istek | G27 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G27 |
| web/episode-studio.js:144 | düğme | Tanı dosyasını indir | sonraki · M11 | G12 |
| web/episode-studio.js:148 | düğme | Seçili geçici dosyaları temizle | karar | G31 |
| web/episode-studio.js:181 | düğme | Odaların hazırlığını birlikte önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:191 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G31 |
| web/episode-studio.js:205 | düğme | Bütün teslimleri birlikte incele | çıktı | G28 |
| web/episode-studio.js:217 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G31 |
| web/episode-studio.js:223 | düğme | Bu hazırlığı durdur | karar | G31 |
| web/episode-studio.js:267 | düğme | Bölümün yayın hedeflerini birlikte önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:277 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G31 |
| web/episode-studio.js:306 | düğme | Aynı video kontrol kapsamını gör | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:309 | düğme | Bu sınırlı kontrol kapsamını başlat | karar | G31 |
| web/episode-studio.js:316 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G31 |
| web/episode-studio.js:350 | düğme | Dil paketini birlikte önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:356 | düğme | Bu yerel bölüm paketini sabitle | istek | G27 |
| web/episode-studio.js:360 | düğme | Yerel paketi indir · «…» | çıktı | G28 |
| web/episode-studio.js:407 | düğme | Parçaları ve toplam çeviri maliyetini gör | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:414 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G31 |
| web/episode-studio.js:435 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G28 |
| web/episode-studio.js:442 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G31 |
| web/episode-studio.js:450 | düğme | Seçili düzeltmenin yeni maliyetini gör | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:454 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G31 |
| web/episode-studio.js:460 | düğme | Bu çeviriyi durdur | karar | G31 |
| web/episode-studio.js:481 | düğme | Yerel tanıtım kapsamını gör | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:485 | düğme | Bu yerel olay hazırlığını başlat | karar | G31 |
| web/episode-studio.js:497 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G31 |
| web/episode-studio.js:532 | düğme | Tanıtım üretimini ve toplam maliyeti gör | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:541 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G31 |
| web/episode-studio.js:544 | düğme | Toplu teslim incelemesine geç | gezinme | G7 |
| web/episode-studio.js:561 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G28 |
| web/episode-studio.js:567 | düğme | Seçili tanıtım düzeltmesini önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:570 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G31 |
| web/episode-studio.js:588 | düğme | Gerçek tanıtım yayın hedeflerini gör | istek | G27 |
| web/episode-studio.js:593 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G31 |
| web/episode-studio.js:597 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G31 |
| web/episode-studio.js:623 | düğme | Ücretsiz %99 sınırını kaydet | ayar | G30 |
| web/episode-studio.js:644 | düğme | Devir özetini şimdi yenile | sonraki · M11 | G12 |
| web/episode-studio.js:648 | düğme | Devir özetini kopyala | sonraki · M11 | G12 |
| web/episode-studio.js:664 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G31 |
| web/episode-studio.js:675 | düğme | Onayla ve görev aç | karar | G31 |
| web/episode-studio.js:676 | düğme | Sonraya bırak | vazgeç | G32 |
| web/episode-studio.js:677 | düğme | Reddet | karar | G31 |
| web/episode-studio.js:719 | düğme | + Ek sahne / Flow klibi ekle | istek | G27 |
| web/episode-studio.js:739 | düğme | Kaldır | karar | G31 |
| web/episode-studio.js:748 | düğme | 2.5D sahne planını oluştur | istek | G27 |
| web/episode-studio.js:769 | düğme | Örnek karelerin tarzını onayla | karar | G31 |
| web/episode-studio.js:776 | düğme | 🎬 Canlı Sahne Stüdyosu & Sesli Video Üret / 🎬 Videoyu hazırla (Tablette 2.5D Sesli) | karar | G31 |
| web/episode-studio.js:783 | düğme | 2.5D HTML önizleme üret (sıfır kredi) | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:789 | düğme | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | istek | G27 |
| web/episode-studio.js:796 | düğme | Üretilen Sesli WebM Videoyu İndir | çıktı | G28 |
| web/episode-studio.js:799 | düğme | Üretilen MP4 dosyasını indir | çıktı | G28 |
| web/episode-studio.js:811 | düğme | Burada oynat (2.5D) | çıktı | G28 |
| web/episode-studio.js:817 | düğme | Önizlemeyi kapat | gezinme | G7 |
| web/episode-studio.js:819 | düğme | 2.5D HTML önizlemeyi indir | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:832 | düğme | ↑ Yukarı | istek | G27 |
| web/episode-studio.js:833 | düğme | ↓ Aşağı | istek | G27 |
| web/episode-studio.js:834 | düğme | Sahneyi sil | istek | G27 |
| web/episode-studio.js:858 | düğme | + Yeni sahne ekle | istek | G27 |
| web/episode-studio.js:862 | düğme | Sahne değişikliklerini kaydet | istek | G27 |
| web/episode-studio.js:874 | düğme | 🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G31 |
| web/episode-studio.js:893 | düğme | Seçili jüri düzeltmelerini işaretle | karar | G31 |
| web/episode-studio.js:904 | düğme | Jüri değerlendirmesini kaydet | istek | G27 |
| web/episode-studio.js:937 | düğme | Seri oluştur ve eseri bağla | istek | G27 |
| web/episode-studio.js:954 | düğme | Ölçüm kaydı ekle | istek | G27 |
| web/episode-studio.js:970 | düğme | 🤖 Otomatik Yanıt Taslağı Üret | karar | G31 |
| web/episode-studio.js:974 | düğme | Taslağı kaydet | istek | G27 |
| web/episode-studio.js:976 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G31 |
| web/episode-studio.js:982 | düğme | Yorumu dosyaya ekle | istek | G27 |
| web/episode-studio.js:994 | düğme | Planı duraklat | karar | G31 |
| web/episode-studio.js:1006 | düğme | Reklam planını önizle (harcama yapmaz) | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:1010 | düğme | Sınırlı reklam planını mühürle (harcama yapmaz) | karar | G31 |
| web/episode-studio.js:1039 | düğme | Zamanlı yayını önizle (publishAt) | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:1042 | düğme | Zamanlı yayını onayla ve uygula | karar | G31 |
| web/episode-studio.js:1056 | düğme | Kapak / seri değişikliğini önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:1059 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G31 |
| web/episode-studio.js:1078 | düğme | Altyazı onarımını önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:1081 | düğme | Tek dil altyazı onarımını uygula | karar | G31 |
| web/episode-studio.js:1094 | düğme | Kalan ölçüm dönemlerini önizle | otomatik-adayı · M11 | G25 |
| web/episode-studio.js:1096 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G27 |
| web/finans.js:47 | düğme | Finans masası | gezinme | G7 |
| web/finans.js:49 | düğme | Tamam | vazgeç | G32 |
| web/finans.js:50 | düğme | Geri al | vazgeç | G32 |
| web/finans.js:63 | düğme | Geri çek | vazgeç | G32 |
| web/flow.js:41 | düğme | Geri al | vazgeç | G32 |
| web/flow.js:51 | düğme | Yine de yerleştir (kırpılır) | istek | G27 |
| web/flow.js:55 | düğme | Klibi çıkar | istek | G27 |
| web/flow.js:82 | düğme | İstemi kopyala | çıktı | G28 |
| web/flow.js:83 | düğme | Klibi getir | istek | G27 |
| web/flow.js:84 | düğme | Gerek yok | vazgeç | G32 |
| web/flow.js:98 | düğme | … · … · … sn | istek | G9 |
| web/flow.js:104 | düğme | Flow klibi değil | vazgeç | G32 |
| web/flow.js:116 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G32 |
| web/flow.js:122 | düğme | Tamam | vazgeç | G32 |
| web/flow.js:135 | düğme | Şimdilik değil | vazgeç | G32 |
| web/flow.js:146 | düğme | Anahtarı bağla | bağlantı | G29 |
| web/flow.js:151 | düğme | Şimdilik değil | vazgeç | G32 |
| web/flow.js:161 | düğme | Bu ay devam et | vazgeç | G32 |
| web/gel005.js:47 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | sonraki · M10 | G14 |
| web/gel005.js:71 | düğme | Eserler | sonraki · M10 | G14 |
| web/gel005.js:87 | form | Kaynaklarda ara (isteğe bağlı) | sonraki · M10 | G14 |
| web/gel005.js:105 | düğme | Bu kaynağı Atlas’a kaydet | sonraki · M10 | G14 |
| web/gel005.js:127 | form | Kaynağı kaydet | sonraki · M10 | G14 |
| web/gel005.js:148 | form | Bağımsız esin kartını oluştur | sonraki · M10 | G14 |
| web/gel005.js:184 | düğme | «label» | sonraki · M10 | G14 |
| web/gel005.js:191 | düğme | 🚀 Tasarı paketine çevir ve Meczup’la sun | sonraki · M10 | G14 |
| web/gel005.js:225 | form | Geliştirme izine not ekle | sonraki · M10 | G14 |
| web/hafiza.js:23 | düğme | Seçilenleri onaylı karar olarak yükle | karar | G31 |
| web/hafiza.js:30 | düğme | Yükleme, boş başla | vazgeç | G32 |
| web/hafiza.js:86 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G31 |
| web/hafiza.js:117 | düğme | Düzelt | karar | G31 |
| web/hafiza.js:118 | düğme | Geri al | vazgeç | G32 |
| web/hafiza.js:161 | düğme | Kapsamlı karara taşı | karar | G31 |
| web/hafiza.js:167 | düğme | Not olarak kalsın | vazgeç | G32 |
| web/hafiza.js:189 | düğme | Bağı kaldır | karar | G31 |
| web/hafiza.js:204 | düğme | Bağla | bağlantı | G29 |
| web/hafiza.js:209 | düğme | Bağlama | vazgeç | G32 |
| web/hafiza.js:222 | düğme | Seriye bağla | istek | G27 |
| web/hafiza.js:244 | düğme | Onayla | karar | G31 |
| web/hafiza.js:247 | düğme | Reddet | karar | G31 |
| web/hafiza.js:251 | düğme | Geri al | vazgeç | G32 |
| web/hafiza.js:255 | düğme | Yeniden geçerli yap | karar | G31 |
| web/hafiza.js:272 | form | Kararı onaylayıp kaydet | karar | G31 |
| web/hafiza.js:296 | düğme | Kapat | gezinme | G7 |
| web/hafiza.js:303 | form | Gündeme ekle | istek | G27 |
| web/hafiza.js:377 | düğme | «label» | istek | G27 |
| web/hafiza.js:31 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G29 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G29 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G32 |
| web/kabul.js:70 | düğme | Kabul / · «…» | sonraki · M7 | G13 |
| web/kabul.js:83 | düğme | «glyph» | sonraki · M7 | G13 |
| web/kabul.js:163 | düğme | Evet | sonraki · M7 | G13 |
| web/kabul.js:165 | düğme | Hayır | sonraki · M7 | G13 |
| web/kabul.js:167 | düğme | Atla | sonraki · M7 | G13 |
| web/kabul.js:167 | düğme | Sonra | sonraki · M7 | G13 |
| web/kabul.js:168 | düğme | Geri | sonraki · M7 | G13 |
| web/kabul.js:179 | düğme | Kabul / · Atölye izliyor «…» | sonraki · M7 | G13 |
| web/kabul.js:189 | düğme | ▾ | sonraki · M7 | G13 |
| web/kabul.js:199 | düğme | Şimdi sor | sonraki · M7 | G13 |
| web/kabul.js:217 | düğme | Kapat | sonraki · M7 | G13 |
| web/kabul.js:233 | düğme | Raporu kopyala | sonraki · M7 | G13 |
| web/kabul.js:248 | düğme | Onayla ve kopyala | sonraki · M7 | G13 |
| web/kabul.js:254 | düğme | Yeniden kopyala | sonraki · M7 | G13 |
| web/kabul.js:257 | düğme | GitHub’a gönder | sonraki · M7 | G13 |
| web/kabul.js:263 | düğme | Kapat | sonraki · M7 | G13 |
| web/kabul.js:296 | düğme | Sürdür / Başla | sonraki · M7 | G13 |
| web/kabul.js:297 | düğme | Şimdilik değil | sonraki · M7 | G13 |
| web/kabul.js:317 | düğme | Sürdür / Başla | sonraki · M7 | G13 |
| web/kabul.js:318 | düğme | Baştan başla | sonraki · M7 | G13 |
| web/kabul.js:330 | düğme | · «…» | sonraki · M7 | G13 |
| web/kabul.js:319 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/kayitlar.js:76 | düğme | «note» | istek | G27 |
| web/kayitlar.js:89 | form | Kutuya ekle | istek | G27 |
| web/kayitlar.js:95 | düğme | Listeyi metin olarak kopyala | çıktı | G28 |
| web/kayitlar.js:126 | düğme | Hata taslağı | istek | G27 |
| web/kayitlar.js:134 | düğme | GitHub’a gönder | istek | G27 |
| web/kayitlar.js:139 | düğme | Yeniden aç / Yoksay | karar | G31 |
| web/kayitlar.js:159 | düğme | Bağlantıyı kaldır | bağlantı | G29 |
| web/kayitlar.js:164 | form | Bağla | bağlantı | G29 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G28 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G28 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G32 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G27 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G7 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G7 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G31 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G28 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | otomatik-adayı · M11 | G25 |
| web/kurgu.js:68 | düğme | kanıtını JSON indir «…» | sonraki · M11 | G12 |
| web/kurgu.js:89 | düğme | ·  sn «…» | istek | G27 |
| web/kurgu.js:120 | düğme | SRT sürelerini denetle ve ilk altyazıyı önizle | otomatik-adayı · M11 | G25 |
| web/kurgu.js:143 | düğme | Bu kayıt denemesini iptal et | vazgeç | G32 |
| web/kurgu.js:147 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G27 |
| web/kurgu.js:199 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G27 |
| web/kurgu.js:210 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G31 |
| web/kurgu.js:222 | düğme | Eserdeki WebM dosyasını indir | çıktı | G28 |
| web/kurgu.js:224 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | sonraki · M11 | G12 |
| web/kurgu.js:227 | düğme | Eserin dosyalarına git | gezinme | G7 |
| web/kurgu.js:230 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G32 |
| web/kurgu.js:251 | düğme | Gerçek WebM video dosyasını indir | çıktı | G28 |
| web/kurgu.js:253 | düğme | Kaynak ve kodlama manifestini JSON indir | sonraki · M11 | G12 |
| web/kurgu.js:277 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G28 |
| web/kurgu.js:279 | düğme | Kayıt kanıtını JSON indir | sonraki · M11 | G12 |
| web/kurgu.js:339 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G31 |
| web/kurgu.js:382 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G31 |
| web/masa.js:87 | form | Dosyayı Meczup Havuzuna Bırak | istek | G27 |
| web/masa.js:120 | düğme | 🎬 «…» | istek | G27 |
| web/masa.js:127 | düğme | 🚀 «…» | istek | G27 |
| web/masa.js:140 | düğme | 🚀 Meczup Yönetsin: Uçtan Uca Başlat | karar | G31 |
| web/masa.js:151 | düğme | 💬 Meczup’la Sohbette Konuş | gezinme | G7 |
| web/masa.js:155 | düğme | 📂 Eser Merkezini Aç | gezinme | G7 |
| web/masa.js:186 | düğme | · «…» | istek | G27 |
| web/masa.js:199 | düğme | Eser ekle | istek | G27 |
| web/masa.js:200 | düğme | «work.title» | istek | G27 |
| web/masa.js:210 | düğme | Sil | karar | G31 |
| web/masa.js:211 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/meczup-dialogue.js:78 | düğme | «label» | istek | G27 |
| web/meczup-dialogue.js:119 | düğme | Başlat | karar | G31 |
| web/meczup-dialogue.js:138 | düğme | 🎙 | istek | G27 |
| web/meczup-dialogue.js:240 | düğme | ◉ «…» | istek | G27 |
| web/meczup-dialogue.js:252 | düğme | Son eser () «…» | istek | G27 |
| web/meczup-dialogue.js:257 | düğme | Bu esere geç | gezinme | G7 |
| web/meczup-dialogue.js:259 | düğme | Yeni eser / araştırma | istek | G27 |
| web/meczup-dialogue.js:260 | düğme | Serbest sohbet | vazgeç | G32 |
| web/meczup-dialogue.js:261 | düğme | Meczup seçsin | vazgeç | G32 |
| web/meczup-dialogue.js:299 | düğme | Aç | gezinme | G7 |
| web/meczup-dialogue.js:304 | düğme | Şimdilik değil | vazgeç | G32 |
| web/meczup-dialogue.js:352 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G24 |
| web/meczup-dialogue.js:383 | düğme | Plan olarak aç | sonraki · M3-soru | G19 |
| web/meczup-dialogue.js:444 | düğme | Bu isteğin durumunu kontrol et | sonraki · M12 | G17 |
| web/meczup-dialogue.js:510 | düğme | Seçili planın durumunu önce yerelde göster | sonraki · M12 | G17 |
| web/meczup-dialogue.js:538 | form | Meczup’a sohbet mesajı gönder | istek | G27 |
| web/meczup-dialogue.js:585 | düğme | Bu içeriği modele gönder | sonraki · M12 | G18 |
| web/meczup-dialogue.js:591 | düğme | Bu gönderimin durumunu kontrol et | sonraki · M12 | G17 |
| web/meczup-dialogue.js:592 | düğme | Sohbete dön | gezinme | G7 |
| web/meczup-dialogue.js:620 | düğme | Dosya ekle | istek | G27 |
| web/meczup-plan.js:16 | düğme | Eser aç / odaları düzenle | sonraki · M3-soru | G20 |
| web/meczup-plan.js:61 | düğme | Bu adımı kaldır | sonraki · M3-soru | G20 |
| web/meczup-plan.js:105 | düğme | Meczup’un oda → ajan → kullanıcı geri bildirim raporunu aç | sonraki · M3-soru | G20 |
| web/meczup-plan.js:124 | düğme | Teslim dosyasını indir | sonraki · M3-soru | G20 |
| web/meczup-plan.js:140 | düğme | Otonom yürüt (Meczup yönetsin) | sonraki · M3-soru | G20 |
| web/meczup-plan.js:143 | düğme | Onaylı planı üretim takibine bağla | sonraki · M3-soru | G20 |
| web/meczup-plan.js:154 | form | Planı önizle · henüz görev açılmaz | sonraki · M3-soru | G20 |
| web/meczup-plan.js:159 | düğme | Bu planı onayla ve ilk oda işini aç | sonraki · M3-soru | G20 |
| web/meczup-plan.js:166 | düğme | Meczup şimdi arka planda başlatsın (Otonom yürüt) | sonraki · M3-soru | G20 |
| web/meczup-plan.js:188 | düğme | Oda adımı ekle | sonraki · M3-soru | G20 |
| web/meczup-plan.js:214 | düğme | Gönderilecek plan metnini ve maliyetini önizle | sonraki · M3-soru | G20 |
| web/meczup-plan.js:222 | düğme | Bu hedefi Gemini’ye gönder · maliyet oluşabilir | sonraki · M3-soru | G20 |
| web/meczup-plan.js:236 | düğme | Bu öneriyi düzenlenebilir plan taslağına aktar | sonraki · M3-soru | G20 |
| web/meczup-plan.js:264 | düğme | Gemini bağla | sonraki · M3-soru | G20 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G27 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G27 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G7 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G31 |
| web/pazarlama.js:130 | düğme | Kampanya ekip akışını aç | gezinme | G7 |
| web/pazarlama.js:147 | düğme | Kampanya planını onayla | karar | G31 |
| web/pazarlama.js:148 | düğme | Planı reddet | karar | G31 |
| web/pazarlama.js:161 | form | Kaydı ekle | istek | G27 |
| web/pazarlama.js:165 | düğme | Kampanyayı kapat | karar | G31 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G27 |
| web/personal-studio.js:28 | düğme | İlk eseri ekle | istek | G27 |
| web/personal-studio.js:99 | form | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | istek | G27 |
| web/personal-studio.js:135 | düğme | Geri al | vazgeç | G32 |
| web/personal-studio.js:168 | düğme | İndir: «…» | çıktı | G28 |
| web/personal-studio.js:175 | düğme | İndir: «…» | çıktı | G28 |
| web/personal-studio.js:195 | düğme | ✅ Paketi Onayla (Meczup Mührü) | karar | G31 |
| web/personal-studio.js:203 | düğme | ↩ Düzeltme İste (İlgili Odaya Gönder) | karar | G31 |
| web/personal-studio.js:212 | düğme | ⬆️ Meczup’a Devret (Çok Odalı) | karar | G31 |
| web/personal-studio.js:244 | düğme | Yaratıcı DNA kuralını kaydet | ayar | G30 |
| web/personal-studio.js:248 | düğme | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | istek | G27 |
| web/personal-studio.js:345 | düğme | Gemini / Model bağlantısını kur | bağlantı | G29 |
| web/personal-studio.js:363 | form | Çalışma kapsamını gör | otomatik-adayı · M11 | G25 |
| web/personal-studio.js:381 | düğme | Bu kapsamla çalışmaya başla | istek | G27 |
| web/personal-studio.js:426 | düğme | · «…» | istek | G27 |
| web/personal-studio.js:429 | düğme | İş devri paketini indir | sonraki · M11 | G12 |
| web/personal-studio.js:433 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G27 |
| web/personal-studio.js:434 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G7 |
| web/personal-studio.js:435 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G7 |
| web/personal-studio.js:436 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G7 |
| web/personal-studio.js:437 | düğme | İzinli dış okuma araçları | gezinme | G7 |
| web/personal-studio.js:438 | düğme | Sanal portföy ve ekstre mutabakatı | gezinme | G7 |
| web/personal-studio.js:462 | düğme | «out.name» | istek | G27 |
| web/personal-studio.js:465 | düğme | Sonucu incele · teslim v «…» | çıktı | G28 |
| web/personal-studio.js:469 | düğme | Düzeltme kapsamını hazırla | otomatik-adayı · M11 | G25 |
| web/personal-studio.js:470 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G31 |
| web/personal-studio.js:477 | düğme | Geri al | vazgeç | G32 |
| web/personal-studio.js:483 | düğme | «label» | istek | G27 |
| web/personal-studio.js:500 | form | Seçtiğim kaynağı içe aktar | istek | G27 |
| web/personal-studio.js:508 | form | Seçili bülten dosyasını aktar | istek | G27 |
| web/personal-studio.js:521 | form | Bu görsel kimliği ve referansı kaydet | istek | G27 |
| web/personal-studio.js:539 | form | Sahne tarifini kaydet | istek | G27 |
| web/personal-studio.js:576 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G29 |
| web/personal-studio.js:651 | düğme | Model bağlantılarını düzenle | bağlantı | G29 |
| web/personal-studio.js:651 | düğme | Ses dökümü tarifesini kaydet | ayar | G30 |
| web/personal-studio.js:681 | düğme | · «…» | istek | G27 |
| web/personal-studio.js:694 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G29 |
| web/personal-studio.js:703 | düğme | Bu uzak erişimi iptal et | bağlantı | G29 |
| web/personal-studio.js:711 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G29 |
| web/personal-studio.js:715 | düğme | Anahtarı kopyala | çıktı | G28 |
| web/personal-studio.js:716 | düğme | Anahtarı aktardım | bağlantı | G29 |
| web/personal-studio.js:740 | düğme | Beceri önerisine çevir (Onayla) | karar | G31 |
| web/personal-studio.js:741 | düğme | Adayı reddet | karar | G31 |
| web/personal-studio.js:748 | form | İncelenmek üzere beceri öner | istek | G27 |
| web/personal-studio.js:758 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G30 |
| web/personal-studio.js:766 | form | · / ( / ) | istek | G11 |
| web/personal-studio.js:771 | düğme | Bu içeriği seçili araca gönder | istek | G27 |
| web/personal-studio.js:772 | düğme | «out.name» | istek | G27 |
| web/personal-studio.js:794 | düğme | Şablon: «…» | istek | G27 |
| web/personal-studio.js:799 | düğme | Tek dokunuşla bağlan: «…» | bağlantı | G29 |
| web/personal-studio.js:803 | form | Bu sunucunun okuma araçlarını göster | gezinme | G7 |
| web/personal-studio.js:809 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G30 |
| web/personal-studio.js:821 | form | OAuth PKCE bağlantısı oluştur | bağlantı | G29 |
| web/personal-studio.js:824 | form | OAuth girişini tamamla | bağlantı | G29 |
| web/personal-studio.js:847 | form | Başlangıç sanal bakiyesini belirle | ayar | G30 |
| web/personal-studio.js:849 | form | Bu sanal işlemi kaydet | istek | G27 |
| web/personal-studio.js:851 | form | CSV ekstreyi kayıtlarla karşılaştır | istek | G27 |
| web/project-center.js:20 | düğme | İndir · «…» | çıktı | G28 |
| web/project-center.js:32 | form | «label» | otomatik-adayı · M11 | G16 |
| web/project-center.js:56 | düğme | Meczup’la bu eseri yönet | gezinme | G7 |
| web/project-center.js:61 | düğme | ⚡ Uçtan uca zincir & onay paketi | istek | G27 |
| web/project-center.js:62 | düğme | Ekip akışı | gezinme | G7 |
| web/project-center.js:63 | düğme | Rutinler ve karar kutusu | gezinme | G7 |
| web/project-center.js:63 | düğme | Tüm eserler | gezinme | G7 |
| web/project-center.js:66 | düğme | Oda erişimini düzenle | gezinme | G7 |
| web/project-center.js:67 | düğme | Kampanyalar ve çıkarımlar | gezinme | G7 |
| web/project-center.js:68 | düğme | Üretim teklifleri | gezinme | G7 |
| web/project-center.js:68 | düğme | Oda ve ajan dosyaları | gezinme | G7 |
| web/project-center.js:69 | düğme | Performans | gezinme | G7 |
| web/project-center.js:69 | düğme | Muhasebe | gezinme | G7 |
| web/project-center.js:70 | düğme | Sağlayıcılar ve biçimler | gezinme | G7 |
| web/project-center.js:76 | düğme | Yeni görev / devir | gezinme | G7 |
| web/project-center.js:114 | düğme | Seçili dosyaları ekle | istek | G27 |
| web/project-center.js:120 | düğme | Yüklemeyi iptal et | vazgeç | G32 |
| web/project-center.js:155 | düğme | Oda ve ajan dosyalarını ayrıntılı aç | gezinme | G7 |
| web/project-center.js:170 | düğme | Teslim paketini kaydet | istek | G27 |
| web/project-center.js:184 | düğme | Finans ve belge denetimi | gezinme | G7 |
| web/project-center.js:195 | düğme | «label» | otomatik-adayı · M11 | G16 |
| web/project-center.js:197 | düğme | Görünümü güncelle | otomatik-adayı · M13 | G24 |
| web/project-center.js:202 | düğme | ✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat | karar | G31 |
| web/project-center.js:219 | düğme | Okuma ilerlemesini göster | otomatik-adayı · M13 | G24 |
| web/project-center.js:220 | düğme | Belge okumasını iptal et | vazgeç | G32 |
| web/project-center.js:224 | düğme | Metin geçmişini yeniden aç | otomatik-adayı · M13 | G24 |
| web/project-center.js:243 | düğme | Doğrulanmış ZIP’i geçici indirmeye aç | çıktı | G28 |
| web/project-center.js:254 | düğme | Bu WAV için 1 saatlik Döküm paylaşımını onayla | karar | G31 |
| web/project-center.js:255 | düğme | Araç, kapsam ve maliyeti önizle | otomatik-adayı · M11 | G25 |
| web/project-center.js:257 | düğme | Onaylı döküm çağrısını başlat | karar | G31 |
| web/project-center.js:258 | düğme | Yerel sonucu kurtar (yeni çağrı yapmaz) | istek | G27 |
| web/project-center.js:259 | düğme | Paylaşım kararını iptal et | vazgeç | G32 |
| web/project-center.js:260 | düğme | Bu kayıtlı sonucu yerelden kurtar | istek | G27 |
| web/project-center.js:261 | düğme | Bu paylaşım kararını iptal et | vazgeç | G32 |
| web/project-center.js:280 | düğme | Bu kaynağı şimdi tara | otomatik-adayı · M6 | G8 |
| web/project-center.js:284 | düğme | Fırsatları göreve / kampanyaya çevir | gezinme | G7 |
| web/project-center.js:287 | düğme | İlgili eseri ve kararı aç | gezinme | G7 |
| web/project-center.js:287 | düğme | Okundu | sonraki · M6 | G15 |
| web/project-center.js:287 | düğme | Bir saat ertele | sonraki · M6 | G15 |
| web/project-center.js:288 | düğme | «label» | otomatik-adayı · M11 | G16 |
| web/project-center.js:289 | düğme | Güvenli yerel kuyruğu işle / görünümü yenile | otomatik-adayı · M11 | G16 |
| web/project-center.js:297 | düğme | Yerel kullanım ölçümünü sil | istek | G27 |
| web/project-center.js:302 | düğme | Esere dön | gezinme | G7 |
| web/project-center.js:323 | düğme | Rutinler ve kaynaklar | gezinme | G7 |
| web/project-center.js:324 | düğme | Sağlayıcı durumları | gezinme | G7 |
| web/suno.js:25 | düğme | Bu ay devam et / Onayla ve üret | karar | G31 |
| web/suno.js:27 | düğme | İptal | vazgeç | G32 |
| web/suno.js:30 | düğme | «option.label» | istek | G27 |
| web/suno.js:32 | düğme | İptal | vazgeç | G32 |
| web/suno.js:37 | düğme | Sözleri kopyala | çıktı | G28 |
| web/suno.js:39 | düğme | Tarzı kopyala | çıktı | G28 |
| web/suno.js:41 | düğme | Tamam | vazgeç | G32 |
| web/suno.js:45 | düğme | Suno’yu bağla | bağlantı | G29 |
| web/suno.js:51 | düğme | Sürüm ’i indir «…» | çıktı | G28 |
| web/suno.js:56 | düğme | Şimdilik değil | vazgeç | G32 |
| web/suno.js:58 | düğme | «out.name» | istek | G27 |
| web/suno.js:59 | düğme | Geri al | vazgeç | G32 |
| web/suno.js:60 | düğme | Tamam | vazgeç | G32 |
| web/suno.js:62 | düğme | Tamam | vazgeç | G32 |
| web/suno.js:75 | düğme | «out.name» | istek | G27 |
| web/suno.js:76 | düğme | Geri al | vazgeç | G32 |
| web/suno.js:77 | düğme | Tamam | vazgeç | G32 |
| web/suno.js:99 | düğme | Bağlantıyı kaldır | bağlantı | G29 |
| web/suno.js:103 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G29 |
| web/suno.js:118 | düğme | Şimdilik değil | vazgeç | G32 |
| web/telefon-teslim.js:47 | düğme | Listeyi yenile | otomatik-adayı · M13 | G23 |
| web/telefon-teslim.js:53 | düğme | Teslim v incele «…» | çıktı | G28 |
| web/telefon-teslim.js:67 | düğme | Teslim listesine dön | gezinme | G7 |
| web/telefon-teslim.js:68 | düğme | Güncel teslimi yeniden aç | gezinme | G7 |
| web/telefon-teslim.js:113 | düğme | Dosyayı incele · «…» | çıktı | G28 |
| web/telefon-teslim.js:137 | düğme | İndir · «…» | çıktı | G28 |
| web/telefon-teslim.js:167 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G22 |
| web/telefon-teslim.js:174 | form | İncelediğim v teslimini onayla «…» | karar | G31 |
| web/telefon-teslim.js:183 | form | Bu sürüm için düzeltme iste | karar | G31 |
| web/telefon.js:38 | düğme | Geri al / Tamam | vazgeç | G32 |
| web/telefon.js:44 | düğme | Ekle | karar | G31 |
| web/telefon.js:45 | düğme | Hayır | karar | G31 |
| web/telefon.js:50 | düğme | Tamam | vazgeç | G32 |
| web/telefon.js:99 | düğme | Düzeltmeyi gönder | karar | G31 |
| web/telefon.js:122 | düğme | Onayla | karar | G31 |
| web/telefon.js:124 | düğme | Düzelt | karar | G31 |
| web/telefon.js:148 | düğme | Yeniden dene | karar | G31 |
| web/telefon.js:149 | düğme | Geri al | vazgeç | G32 |
| web/telefon.js:157 | düğme | Teslim v incele «…» | çıktı | G28 |
| web/telefon.js:170 | düğme | Onayla | karar | G31 |
| web/telefon.js:175 | düğme | İptal et | vazgeç | G32 |
| web/telefon.js:196 | düğme | Onayla | karar | G31 |
| web/telefon.js:197 | düğme | Reddet | karar | G31 |
| web/telefon.js:208 | düğme | Yanıtla | karar | G31 |
| web/telefon.js:210 | düğme | Kapat | gezinme | G7 |
| web/telefon.js:218 | düğme | Onayla ve başlat | karar | G31 |
| web/telefon.js:220 | düğme | Ertele | vazgeç | G32 |
| web/telefon.js:221 | düğme | Reddet | karar | G31 |
| web/telefon.js:229 | düğme | Onayla | karar | G31 |
| web/telefon.js:230 | düğme | Kapat | gezinme | G7 |
| web/telefon.js:238 | düğme | Onayla | karar | G31 |
| web/telefon.js:239 | düğme | Reddet | karar | G31 |
| web/telefon.js:247 | düğme | Güven ver | ayar | G30 |
| web/telefon.js:249 | düğme | Şimdilik değil | vazgeç | G32 |
| web/telefon.js:292 | düğme | Bildirimleri aç | bağlantı | G29 |
| web/yedek.js:29 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G29 |
| web/yedek.js:52 | düğme | · ZIP hazırla «…» | bağlantı | G29 |
| web/index.html:49 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G7 |
| web/index.html:50 | düğme | Model durumu… #model-status | gezinme | G7 |
| web/index.html:58 | düğme | Bağlan | bağlantı | G29 |
| web/index.html:66 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G29 |
| web/index.html:70 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G29 |
| web/index.html:73 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G29 |
| web/index.html:74 | düğme | Kapat | gezinme | G7 |
| web/index.html:82 | düğme | Meczup | gezinme | G7 |
| web/index.html:83 | düğme | Onay 0 | gezinme | G7 |
| web/index.html:87 | düğme | ☀Bugün #open-today | gezinme | G7 |
| web/index.html:103 | düğme | Görevler #open-tasks | gezinme | G7 |
| web/index.html:104 | düğme | Eserler #open-works | gezinme | G7 |
| web/index.html:105 | düğme | Meczup’un Hafızası #open-guide | gezinme | G7 |
| web/index.html:106 | düğme | Meczup Planı #open-meczup-plan | sonraki · M3-soru | G21 |
| web/index.html:107 | düğme | Esin Atlası #open-atlas | gezinme | G7 |
| web/index.html:108 | düğme | Gelişim #open-development | sonraki · M10 | G6 |
| web/index.html:109 | düğme | Yayın takvimi #open-publication | gezinme | G7 |
| web/index.html:112 | düğme | Bir hedef üzerinde çalış #start-personal-work | istek | G27 |
| web/index.html:117 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G7 |
| web/index.html:117 | düğme | Odaya görev ver #assign-room | istek | G27 |
| web/index.html:117 | düğme | Odayla konuş #room-chat | gezinme | G7 |
| web/index.html:117 | düğme | Kampanyalar #room-marketing | gezinme | G7 |
| web/index.html:117 | düğme | Performans #room-analysis | gezinme | G7 |
| web/index.html:117 | düğme | Eser muhasebesi #room-ledger | gezinme | G7 |
| web/index.html:120 | düğme | Meczup #graph-hub | gezinme | G7 |
| web/index.html:133 | düğme | Tüm tarihler #agent-clear-date | gezinme | G7 |
| web/index.html:136 | düğme | Bu ajana görev ver #assign-agent | istek | G27 |
| web/index.html:137 | düğme | Sohbet et #agent-chat | gezinme | G7 |
| web/index.html:151 | düğme | Kaldır #clear-agent | karar | G31 |
| web/index.html:170 | düğme | Meczup’a gönder | istek | G27 |
| web/index.html:177 | düğme | ⚙Ayarlar #open-settings | gezinme | G7 |
| web/index.html:183 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G29 |
| web/index.html:193 | düğme | ZIP yedeği al #device-backup | bağlantı | G29 |
| web/index.html:194 | düğme | Sunucuyu durdur #device-stop | bağlantı | G29 |
| web/index.html:197 | düğme | Model ve platform bağlantıları #open-connections | gezinme | G7 |
| web/index.html:198 | düğme | Google raporları #open-google-reports | gezinme | G7 |
| web/index.html:199 | düğme | Yönetim ve bütçe #open-management | gezinme | G7 |
| web/index.html:200 | düğme | Haftalık plan #open-weekly | gezinme | G7 |
| web/index.html:201 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G7 |
| web/index.html:207 | düğme | Meczup’la konuş | gezinme | G7 |
| web/index.html:208 | düğme | İş Akışı | gezinme | G7 |
| web/index.html:209 | düğme | Notlar | gezinme | G7 |
| web/index.html:214 | düğme | Dosya ekle #bottom-file | istek | G27 |
| web/index.html:216 | düğme | Sohbeti aç | gezinme | G7 |
| web/index.html:217 | düğme | Yeni talimat #toggle-composer | istek | G27 |
| web/index.html:221 | düğme | Ekip akışları #open-workflows | gezinme | G7 |
| web/index.html:226 | düğme | Kaydet | istek | G27 |
| web/index.html:233 | düğme | Tümü | gezinme | G7 |
| web/index.html:233 | düğme | Onaylar | gezinme | G7 |
| web/index.html:238 | düğme | Kapat #desk-close | gezinme | G7 |
| web/index.html:55 | form | #login | bağlantı | G3 |
| web/index.html:61 | pencere | #phone-pairing | sonraki · M17 | G2 |
| web/index.html:74 | form | #? | sonraki · M17 | G4 |
| web/index.html:150 | form | #task-form | istek | G5 |
| web/index.html:213 | form | #bottom-brief | istek | G5 |
| web/index.html:224 | form | #note-form | istek | G5 |
| web/index.html:236 | pencere | #desk-dialog | sonraki · M17 | G2 |
