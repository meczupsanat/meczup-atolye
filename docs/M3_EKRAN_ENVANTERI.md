# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **727** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **45** öğe kalktı.

Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): M3 sonu (6db7f1d) **756** → M3b-2 **727**.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 151 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 171 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 62 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 122 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 54 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 27 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
| çıktı | 48 | İzle, oynat, indir, kopyala: sahibin çıktıyı kendi kullanması. Kalır. |
| sonraki | 56 | Sıradaki bir maddenin kapsamında; ne olacağı gerekçede yazılı. |
| otomatik-adayı | 36 | Otomatiğe alınmalı ama bağlı olduğu ekran sıradaki bir maddede yeniden kuruluyor; madde numarası ve ne olacağı gerekçede. |

| Sonraki madde | Sayı |
|---|---|
| M10 | 10 |
| M11 | 35 |
| M12 | 4 |
| M13 | 9 |
| M17 | 6 |
| M6 | 3 |
| M7 | 21 |
| M8 | 4 |

## Kalkanlar

| Dosya | Öğe | Neden |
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
| index.html | Meczup Planı #open-meczup-plan | M3-soru (1), sahip 21:35: eski elle plan ekranı kalktı; süreci Meczup kuruyor (M2b), özel yol Meczup'a söylenir (M3-soru (3)). |
| meczup-dialogue.js | Plan olarak aç | M3-soru (1): taslağı eski elle plan ekranına aktarıyordu; taslak artık "Talimata çevir" ile Meczup'a gider. |
| meczup-dialogue.js | Seçili planın durumunu önce yerelde göster | M3-soru (1): yalnız eski elle plan ekranının açtığı planları gösteriyordu; yeni plan açılmıyor. İşin durumu sohbetteki canlı iş satırında (M2). |
| calisma.js | Zinciri başlat | M3b-2: elle görev zinciri formu (adım ekle/kaldır, şablon, zinciri başlat). Süreci Meczup kurar (M2b), özel yol Meczup'a söylenir (M3-soru (3)). |
| calisma.js | Adım ekle | M3b-2: elle görev zinciri formu (adım ekle/kaldır, şablon, zinciri başlat). Süreci Meczup kurar (M2b), özel yol Meczup'a söylenir (M3-soru (3)). |
| calisma.js | Adımı kaldır | M3b-2: elle görev zinciri formu (adım ekle/kaldır, şablon, zinciri başlat). Süreci Meczup kurar (M2b), özel yol Meczup'a söylenir (M3-soru (3)). |
| calisma.js | Şablonu yükle | M3b-2: elle görev zinciri formu (adım ekle/kaldır, şablon, zinciri başlat). Süreci Meczup kurar (M2b), özel yol Meczup'a söylenir (M3-soru (3)). Bu düğmenin window.confirm'u da kalktı. |
| calisma.js | İşlemi kaydet | M3b-2: elle işlem ekleme ve dış araç sonucunu elle kaydetme. İşlemleri Meczup'un zinciri ve bağlı araçlar (MCP) açar ve sonucu kendisi kaydeder; eski elle işlemler yalnız deneme verisinde. |
| calisma.js | İşlem çıktısını kaydet | M3b-2: elle işlem ekleme ve dış araç sonucunu elle kaydetme. İşlemleri Meczup'un zinciri ve bağlı araçlar (MCP) açar ve sonucu kendisi kaydeder; eski elle işlemler yalnız deneme verisinde. |
| calisma.js | İşlemi hatalı olarak kaydet | M3b-2: elle işlem ekleme ve dış araç sonucunu elle kaydetme. İşlemleri Meczup'un zinciri ve bağlı araçlar (MCP) açar ve sonucu kendisi kaydeder; eski elle işlemler yalnız deneme verisinde. |
| calisma.js | Hedef sözleşmesi oluştur | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Plan teslimlerini eşitle | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Adımları kaydet | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Görevi bağla | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Bu adım için yeni görev aç | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Yerel çalışma metnini taslak olarak kaydet | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Taslağı ücretsiz metin kontrolünden geçir | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Teslim metnini önizle | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Ekip denetimine gönder (açık onay) | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Taslağı üret | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Ücretli çağrıyı onayla | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Onaylı teslimi doğrula | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | İlerleme kaydet | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Hedefi tamamla | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Plan ve görev bağlantıları | M3b-2 (sahip, 21:35): Ekip akışındaki elle hedef tezgâhı. Hedefleri Meczup'un zinciri açar; adımları süreli yürütücü kendisi eşitler, yürütür ve kapatır (personal_runtime → integrated_production.sync). Ekranda durum, adımlar (bölüm açılınca), Başlat/Duraklat/Sürdür/İptal ve onay kararı kalır. |
| calisma.js | Yöntemi kaydet | M3b-2: elle ajan yöntemi formu. Ajan yöntemi düzeltme ve onaylardan öğrenilir (M2c, ajan uzmanlaşması); kayıtlı yöntemler okunur kalır. |
| calisma.js | İncelemeyi kaydet | M3b-2: elle hafıza incelemesi (not + sonraki tarih). Hafıza düzeltmesi Meczup'un Hafızası'nda karar; işaretli kayıtlar okunur kalır. |
| calisma.js | Ölçümü kaydet | M3b-2: elle ölçüm formu. Platform ölçümlerini rapor işçisi takipteki videolar için kendiliğinden çeker (Performans); eski elle ölçümler okunur kalır. |
| calisma.js | Örneği kaydet | M3b-2: elle değerlendirme örneği. Örnekler Kurgu araçlarının kendi koşularından gelir. |
| calisma.js | Karşılaştırma sonucunu kaydet | M3b-2: başka araçta üretilen yanıtı elle yazma. Koşular Atölye'nin kendi çalıştırmasıyla kaydedilir; sahip yalnız sonucu değerlendirir. |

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
- **G19** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G20** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G21** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G22** · otomatik-adayı · M11: İki adımlı 'önce önizle, sonra onayla' akışının ilk adımı. Önizleme kendiliğinden gösterilip tek onaya inmeli; eser ekranı M11'de yeniden kurulurken birleşir.
- **G23** · karar: M3-soru (2): Yalnız ücretli çağrıda (ücretli model, ücretli oda denetimi) ya da eser bağlamı ve kitap metni giderken görünür: harcama ve eser metni sahibin yargısı. Ücretsiz katmanda (0 $) görünmez; arayüz önizlemesiz çalıştırır, sunucu onay istemez (free_tier_call).
- **G24** · istek: M3-soru (2): Oda sohbetinde yalnız sahibin kendisinin açtığı "Göndermeden önce bağlamı ayrı önizle" ayarıyla görünür (varsayılan kapalı; mesaj doğrudan gider). Sahibin istediği önizleme.
- **G25** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G26** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G27** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G28** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G29** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G30** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:224 | düğme | Yeni çalışmayı başlat | karar | G29 |
| web/atolye.js:288 | düğme | Ekip teslimi · «…» | istek | G25 |
| web/atolye.js:305 | düğme | Öneriyi onayla | karar | G29 |
| web/atolye.js:306 | düğme | Düzeltme iste | karar | G29 |
| web/atolye.js:308 | düğme | Kaldığı yerden dene | karar | G29 |
| web/atolye.js:644 | pencere | deskDialog | sonraki · M17 | G2 |
| web/atolye.js:648 | pencere | agentBubble | sonraki · M17 | G2 |
| web/atolye.js:747 | düğme | Planı ve ek oda Gemini denetimini onayla / Bu bağlamla görevi aç | karar | G23 |
| web/atolye.js:900 | düğme | «boş» | istek | G25 |
| web/atolye.js:944 | düğme | «boş» | istek | G25 |
| web/atolye.js:1009 | düğme | «boş» | istek | G25 |
| web/atolye.js:1239 | düğme | Fırsat takibini aç | gezinme | G7 |
| web/atolye.js:157 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/automation-studio.js:56 | form | Bu ay için tek seferlik aşım onayı ver | ayar | G28 |
| web/automation-studio.js:80 | form | Otomasyon kurallarını kaydet | ayar | G28 |
| web/automation-studio.js:123 | form | Uzak telefon adresini kaydet | bağlantı | G27 |
| web/automation-studio.js:131 | düğme | Telefon eşleştirme ve QR ekranını aç | bağlantı | G27 |
| web/automation-studio.js:199 | düğme | Oda eşlemesini kaydet | istek | G25 |
| web/automation-studio.js:204 | düğme | Ana hesap yap | bağlantı | G27 |
| web/automation-studio.js:210 | düğme | Bağlantıyı kopar | bağlantı | G27 |
| web/automation-studio.js:230 | form | Tarayıcıda tek tıkla bağlan | bağlantı | G27 |
| web/automation-studio.js:266 | form | Hesabı kalıcı olarak ekle | bağlantı | G27 |
| web/automation-studio.js:378 | düğme | Radar konularını kaydet | ayar | G28 |
| web/automation-studio.js:453 | düğme | Konuları kaydet | ayar | G28 |
| web/automation-studio.js:501 | düğme | Kaldır | karar | G29 |
| web/automation-studio.js:520 | form | Gündem kaynağı ekle | ayar | G28 |
| web/automation-studio.js:540 | düğme | ✅ Onayla ve Odada Başlat | karar | G29 |
| web/automation-studio.js:549 | düğme | ⏸ Ertele | vazgeç | G30 |
| web/automation-studio.js:554 | düğme | ✕ Reddet | karar | G29 |
| web/automation-studio.js:578 | form | Takvime özel gün ekle | ayar | G28 |
| web/automation-studio.js:601 | düğme | Uzman önerisini onayla | karar | G29 |
| web/automation-studio.js:607 | düğme | Şimdilik kalsın | vazgeç | G30 |
| web/automation-studio.js:650 | düğme | Reels MP4 indir / 9:16 Kartı indir | çıktı | G26 |
| web/automation-studio.js:656 | düğme | ✅ Onayla ve Takvime Al | karar | G29 |
| web/automation-studio.js:666 | düğme | ✕ Reddet | karar | G29 |
| web/automation-studio.js:703 | düğme | Onayla ve Yanıtla | karar | G29 |
| web/automation-studio.js:709 | düğme | Kapat | gezinme | G7 |
| web/automation-studio.js:728 | form | Taslak oluştur | istek | G25 |
| web/automation-studio.js:787 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G26 |
| web/automation-studio.js:802 | düğme | ✅ Onayla ve Takvime Al | karar | G29 |
| web/automation-studio.js:811 | düğme | ↩ Düzeltme İste | karar | G29 |
| web/automation-studio.js:821 | düğme | ✕ Reddet | karar | G29 |
| web/automation-studio.js:857 | düğme | ✅ Onayla ve Odada Başlat | karar | G29 |
| web/automation-studio.js:866 | düğme | ⏸ Ertele | vazgeç | G30 |
| web/automation-studio.js:874 | düğme | ✕ Reddet | karar | G29 |
| web/automation-studio.js:901 | düğme | ✅ Beceri Önerisini Onayla | karar | G29 |
| web/automation-studio.js:909 | düğme | ✕ Reddet | karar | G29 |
| web/automation-studio.js:935 | düğme | ✅ Onayla ve Yanıtla | karar | G29 |
| web/automation-studio.js:941 | düğme | Kapat | gezinme | G7 |
| web/automation-studio.js:963 | düğme | ✅ Uzman önerisini onayla | karar | G29 |
| web/automation-studio.js:969 | düğme | Şimdilik kalsın | vazgeç | G30 |
| web/automation-studio.js:1013 | form | Eser ayarını elle kaydet | ayar | G28 |
| web/automation-studio.js:1038 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G28 |
| web/automation-studio.js:1045 | düğme | Otomatik kurala dön | ayar | G28 |
| web/automation-studio.js:1061 | düğme | Dublajı kapat / Dublajı aç | ayar | G28 |
| web/automation-studio.js:1062 | düğme | Varsayılana dön | ayar | G28 |
| web/automation-studio.js:1073 | form | Global dublaj ses kaydı üret (WAV) | karar | G29 |
| web/automation-studio.js:1086 | düğme | WAV indir | çıktı | G26 |
| web/automation-studio.js:1105 | düğme | Geri al | vazgeç | G30 |
| web/automation-studio.js:1141 | düğme | Güven ver | ayar | G28 |
| web/automation-studio.js:1142 | düğme | Tüm platformlar | gezinme | G7 |
| web/automation-studio.js:1143 | düğme | Şimdilik değil | vazgeç | G30 |
| web/automation-studio.js:1145 | düğme | Güveni geri çek | ayar | G28 |
| web/automation-studio.js:1151 | düğme | Yeniden güven | ayar | G28 |
| web/automation-studio.js:1182 | düğme | Kaldır | karar | G29 |
| web/automation-studio.js:1189 | form | Kalıp ekle | ayar | G28 |
| web/automation-studio.js:1199 | form | Eşiği kaydet | ayar | G28 |
| web/automation-studio.js:1292 | düğme | Yalnız  için güven «…» | ayar | G28 |
| web/automation-studio.js:1296 | düğme | Tüm platformlarda güven | ayar | G28 |
| web/automation-studio.js:1300 | düğme | Şimdilik onay bende kalsın | vazgeç | G30 |
| web/calisma.js:39 | düğme | «label» | istek | G25 |
| web/calisma.js:53 | düğme | Son eser () «…» | istek | G25 |
| web/calisma.js:59 | düğme | Başka eser · Başlat | karar | G29 |
| web/calisma.js:61 | düğme | Yeni eser / araştırma | istek | G25 |
| web/calisma.js:109 | düğme | ← «…» | gezinme | G7 |
| web/calisma.js:148 | form | Eseri güncelle / Eseri oluştur | istek | G25 |
| web/calisma.js:210 | düğme | «boş» | istek | G25 |
| web/calisma.js:263 | düğme | Tüm eserler | gezinme | G7 |
| web/calisma.js:263 | düğme | Oda erişimini düzenle | gezinme | G7 |
| web/calisma.js:264 | düğme | Ekip akışı | gezinme | G7 |
| web/calisma.js:265 | düğme | Kampanyalar ve çıkarımlar | gezinme | G7 |
| web/calisma.js:266 | düğme | Üretim teklifleri | gezinme | G7 |
| web/calisma.js:267 | düğme | Oda ve ajan dosyaları | gezinme | G7 |
| web/calisma.js:268 | düğme | Performans | gezinme | G7 |
| web/calisma.js:269 | düğme | Muhasebe | gezinme | G7 |
| web/calisma.js:276 | düğme | İndir | çıktı | G26 |
| web/calisma.js:280 | form | Dosyayı ekle | istek | G25 |
| web/calisma.js:288 | form | Bağlantıyı ekle | istek | G25 |
| web/calisma.js:294 | düğme | «roomNames[room]» | istek | G25 |
| web/calisma.js:377 | form | Değişikliği onayla | karar | G29 |
| web/calisma.js:391 | düğme | Sohbete dön | gezinme | G7 |
| web/calisma.js:406 | form | İş tanımını onaya sun | karar | G29 |
| web/calisma.js:420 | form | Kural önerisini hazırla | istek | G25 |
| web/calisma.js:436 | düğme | Sohbete dön | gezinme | G7 |
| web/calisma.js:448 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G28 |
| web/calisma.js:467 | form | Yeni beceriyi onaya sun | karar | G29 |
| web/calisma.js:488 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G29 |
| web/calisma.js:535 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G21 |
| web/calisma.js:548 | düğme | Ajan iş tanımı ve kurallar | gezinme | G7 |
| web/calisma.js:550 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G7 |
| web/calisma.js:553 | düğme | Görev ver | istek | G25 |
| web/calisma.js:595 | form | Kaydı onayla | karar | G29 |
| web/calisma.js:616 | düğme | Yeni hafıza kaydı | istek | G25 |
| web/calisma.js:616 | düğme | Karar olarak kaydet | istek | G25 |
| web/calisma.js:621 | düğme | Yeni sürüm kaydet | istek | G25 |
| web/calisma.js:767 | düğme | Düzeltmeyi kurala dönüştür | karar | G29 |
| web/calisma.js:769 | düğme | Yanıttan beceri taslağı çıkar | istek | G25 |
| web/calisma.js:772 | düğme | Karar olarak kaydet | istek | G25 |
| web/calisma.js:776 | düğme | Yayın taslağına al | istek | G25 |
| web/calisma.js:779 | düğme | Kampanya taslağına al | istek | G25 |
| web/calisma.js:783 | düğme | Yanıtı ajan klasörüne kaydet | istek | G25 |
| web/calisma.js:786 | form | Dosyayı kaydet | istek | G25 |
| web/calisma.js:796 | düğme | Üretim teklifine al | istek | G25 |
| web/calisma.js:799 | düğme | Yanıtı teslim için düzenle | istek | G25 |
| web/calisma.js:802 | form | Bu metni onaya sun | karar | G29 |
| web/calisma.js:832 | düğme | «boş» | istek | G25 |
| web/calisma.js:837 | düğme | Gemini bağla | bağlantı | G27 |
| web/calisma.js:845 | düğme | @ «…» | istek | G25 |
| web/calisma.js:935 | form | Gönder | istek | G25 |
| web/calisma.js:962 | düğme | Çıkar | istek | G25 |
| web/calisma.js:975 | düğme | Gemini’ye gönder | istek | G24 |
| web/calisma.js:981 | düğme | Vazgeç | vazgeç | G30 |
| web/calisma.js:1026 | düğme | «directLabel» | istek | G25 |
| web/calisma.js:1100 | düğme | Coinbase fiyatını getir | istek | G25 |
| web/calisma.js:1106 | form | Sanal işlemi kaydet | istek | G25 |
| web/calisma.js:1118 | düğme | Portföyü yenile | otomatik-adayı · M13 | G21 |
| web/calisma.js:1141 | form | Geçmiş veride dene | istek | G25 |
| web/calisma.js:1165 | form | Arama ifadesini Crossref’e gönder | istek | G25 |
| web/calisma.js:1170 | düğme | Kaynak notu oluştur | istek | G25 |
| web/calisma.js:1192 | düğme | Kaynak notu oluştur | istek | G25 |
| web/calisma.js:1213 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G7 |
| web/calisma.js:1259 | form | YouTube kanalını doğrula | bağlantı | G27 |
| web/calisma.js:1272 | düğme | YouTube bağlantısını kaldır | bağlantı | G27 |
| web/calisma.js:1287 | form | YouTube’a özel yükle | istek | G25 |
| web/calisma.js:1338 | form | hesabını doğrula «…» | bağlantı | G27 |
| web/calisma.js:1354 | düğme | Bağlantıyı kaldır | bağlantı | G27 |
| web/calisma.js:1377 | düğme | Tüm yayınlara dön | gezinme | G7 |
| web/calisma.js:1378 | düğme | Yönetime dön | gezinme | G7 |
| web/calisma.js:1387 | form | Gemini anahtarını kaydet ve etkinleştir | bağlantı | G27 |
| web/calisma.js:1404 | form | Ücretli anahtarı kaydet | bağlantı | G27 |
| web/calisma.js:1417 | düğme | Ücretli anahtarı kaldır | bağlantı | G27 |
| web/calisma.js:1424 | düğme | Kayıtlı Gemini anahtarını kaldır | bağlantı | G27 |
| web/calisma.js:1433 | form | X hesabını doğrula | bağlantı | G27 |
| web/calisma.js:1441 | düğme | X bağlantısını kaldır | bağlantı | G27 |
| web/calisma.js:1558 | form | Onaya gönder | karar | G29 |
| web/calisma.js:1617 | düğme | Önceki yayın kaydını aç | gezinme | G7 |
| web/calisma.js:1648 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G29 |
| web/calisma.js:1658 | düğme | Düzenle | istek | G25 |
| web/calisma.js:1663 | düğme | İşlemi yeniden sıraya al | karar | G29 |
| web/calisma.js:1670 | düğme | İptal et | vazgeç | G30 |
| web/calisma.js:1686 | form | Kontrolü kaydet | istek | G25 |
| web/calisma.js:1698 | düğme | Yeni taslağa kopyala | çıktı | G26 |
| web/calisma.js:1708 | form | Yayın bağlantısını kaydet | istek | G25 |
| web/calisma.js:1719 | düğme | Yeni taslak üretimini durdur | karar | G29 |
| web/calisma.js:1761 | form | Fırsatı kaydet | istek | G25 |
| web/calisma.js:1808 | düğme | Kartı düzenle | istek | G25 |
| web/calisma.js:1818 | düğme | Görev aç | gezinme | G7 |
| web/calisma.js:1821 | düğme | Mevcut kampanya görevini aç | gezinme | G7 |
| web/calisma.js:1822 | düğme | Arşivden çıkar / Arşivle | karar | G29 |
| web/calisma.js:1859 | form | Kampanya görevini aç | gezinme | G7 |
| web/calisma.js:1901 | form | Veriyi getir | istek | G25 |
| web/calisma.js:1918 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G29 |
| web/calisma.js:1985 | düğme | Kaydet | istek | G25 |
| web/calisma.js:1986 | düğme | Hayır | karar | G29 |
| web/calisma.js:1991 | düğme | Geri al / Tamam | vazgeç | G30 |
| web/calisma.js:1997 | düğme | Ekle | karar | G29 |
| web/calisma.js:1998 | düğme | Hayır | karar | G29 |
| web/calisma.js:2003 | düğme | Tamam | vazgeç | G30 |
| web/calisma.js:2050 | düğme | «boş» | istek | G25 |
| web/calisma.js:2070 | düğme | Yeniden dene | karar | G29 |
| web/calisma.js:2076 | düğme | Geri al | vazgeç | G30 |
| web/calisma.js:2084 | düğme | Daha az göster / Tümünü göster | gezinme | G7 |
| web/calisma.js:2119 | düğme | Sohbet olarak kalsın | vazgeç | G30 |
| web/calisma.js:2124 | düğme | Başlat | karar | G29 |
| web/calisma.js:2239 | düğme | Bağlantıyı kaldır | bağlantı | G27 |
| web/calisma.js:2241 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G27 |
| web/calisma.js:2253 | düğme | Suno briefini indir | çıktı | G26 |
| web/calisma.js:2275 | düğme | Müzik çıktısını indir | çıktı | G26 |
| web/calisma.js:2276 | düğme | Üretim durumunu kontrol et | otomatik-adayı · M13 | G21 |
| web/calisma.js:2280 | düğme | Yerel müzik kaydını kurtar | istek | G25 |
| web/calisma.js:2342 | form | Onaylı sürümü devret / Görevi aç | karar | G29 |
| web/calisma.js:2391 | düğme | Adımı aç | gezinme | G7 |
| web/calisma.js:2412 | düğme | Son başarılı dosyayı indir | çıktı | G26 |
| web/calisma.js:2416 | düğme | İşlem çıktısını indir | çıktı | G26 |
| web/calisma.js:2420 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G29 |
| web/calisma.js:2435 | düğme | Bu denemeyi onayla ve başlat | karar | G29 |
| web/calisma.js:2439 | düğme | Vazgeç | vazgeç | G30 |
| web/calisma.js:2481 | form | Kaynak ses aralığını sabitle | istek | G25 |
| web/calisma.js:2485 | düğme | Ajan iş tanımı ve kurallar | gezinme | G7 |
| web/calisma.js:2506 | düğme | Onaylı sesi indir | çıktı | G26 |
| web/calisma.js:2507 | düğme | Kampanya planı ve sonuçlar | gezinme | G7 |
| web/calisma.js:2510 | düğme | görevini aç «…» | istek | G25 |
| web/calisma.js:2522 | düğme | Devralınan dosya | çıktı | G10 |
| web/calisma.js:2537 | düğme | Paket dosyasını indir · «…» | çıktı | G26 |
| web/calisma.js:2542 | düğme | Sürüm dosyasını indir | çıktı | G26 |
| web/calisma.js:2581 | form | Sürümü onaya sun | karar | G29 |
| web/calisma.js:2588 | düğme | Bu görev için ajan çalışması başlat | karar | G29 |
| web/calisma.js:2604 | düğme | Üretim teklifi hazırla | karar | G29 |
| web/calisma.js:2608 | düğme | Sohbette çalış | gezinme | G7 |
| web/calisma.js:2617 | form | Düzeltmeye gönder | karar | G29 |
| web/calisma.js:2619 | düğme | Bu düzeltme için kural öner | karar | G29 |
| web/calisma.js:2633 | form | Bu sürümü onayla | karar | G29 |
| web/calisma.js:2635 | düğme | Bu sürümü onayla | karar | G29 |
| web/calisma.js:2641 | düğme | Yayın taslağı hazırla | karar | G29 |
| web/calisma.js:2706 | düğme | Bu ekip görevini aç | gezinme | G7 |
| web/calisma.js:2724 | düğme | «labels[action]» | istek | G25 |
| web/calisma.js:2746 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:2751 | düğme | Tüm ekip akışı | gezinme | G7 |
| web/calisma.js:2794 | form | Model bütçesini kaydet | ayar | G28 |
| web/calisma.js:2800 | düğme | Model sınırını kaldır | karar | G29 |
| web/calisma.js:2816 | form | Teyidi kaydet | karar | G29 |
| web/calisma.js:2832 | düğme | Eserlere git | gezinme | G7 |
| web/calisma.js:2838 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:2849 | düğme | Yayın takviminde YouTube kanalını bağla | bağlantı | G27 |
| web/calisma.js:2853 | form | Son 28 günü sorgula ve kaydet | istek | G25 |
| web/calisma.js:2871 | düğme | Takibi durdur / Takibi yeniden aç | karar | G29 |
| web/calisma.js:2889 | düğme | Günlük takibi aç | gezinme | G7 |
| web/calisma.js:2903 | düğme | Kampanya taslağına al | istek | G25 |
| web/calisma.js:2906 | düğme | Pazarlama ajanıyla değerlendir | karar | G29 |
| web/calisma.js:2910 | düğme | Esere Pazarlama erişimi ekle | istek | G25 |
| web/calisma.js:2971 | form | Takibe ekle | istek | G25 |
| web/calisma.js:2995 | düğme | «entry.document_name» | istek | G25 |
| web/calisma.js:2999 | form | Belgeyi güncelle | istek | G25 |
| web/calisma.js:3006 | düğme | Gerçekleşti olarak işaretle | karar | G29 |
| web/calisma.js:3007 | düğme | Takibi iptal et | karar | G29 |
| web/calisma.js:3028 | form | Dönemi göster | gezinme | G7 |
| web/calisma.js:3030 | düğme | Kampanyalar | gezinme | G7 |
| web/calisma.js:3031 | düğme | Proje bütçesi ve gider kaydı | gezinme | G7 |
| web/calisma.js:3036 | düğme | CSV olarak kaydet | çıktı | G26 |
| web/calisma.js:3077 | düğme | «work.title» | istek | G25 |
| web/calisma.js:3112 | düğme | Yönetimi yenile | otomatik-adayı · M13 | G21 |
| web/calisma.js:3120 | düğme | «item.title» | istek | G25 |
| web/calisma.js:3126 | düğme | Yayın takvimine git | gezinme | G7 |
| web/calisma.js:3132 | düğme | Son 28 günü sorgula | istek | G25 |
| web/calisma.js:3169 | form | Kaynağı teslim sürümüne ekle | istek | G25 |
| web/calisma.js:3186 | form | Denetim sonucunu kaydet | istek | G25 |
| web/calisma.js:3253 | düğme | Kanıtı JSON olarak indir | sonraki · M11 | G12 |
| web/calisma.js:3260 | form | Değerlendirmeyi kaydet | istek | G25 |
| web/calisma.js:3299 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G25 |
| web/calisma.js:3339 | form | Çalıştır | karar | G29 |
| web/calisma.js:3361 | düğme | Ücretli çağrıyı onayla ve Gemini’ye gönder | karar | G23 |
| web/calisma.js:3377 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:3396 | form | Klasöre yerleştir | istek | G25 |
| web/calisma.js:3403 | düğme | İndir | çıktı | G26 |
| web/calisma.js:3415 | düğme | Esere dön | gezinme | G7 |
| web/calisma.js:3416 | düğme | Oda ve ajan dosyaları | gezinme | G7 |
| web/calisma.js:3434 | düğme | Araç seçeneği ekle | istek | G25 |
| web/calisma.js:3497 | düğme | Seçeneği kaldır | karar | G29 |
| web/calisma.js:3516 | form | Teklifi onaya sun | karar | G29 |
| web/calisma.js:3533 | düğme | Ajandan araç önerisi al | istek | G25 |
| web/calisma.js:3556 | düğme | Tüm teklifleri göster | gezinme | G7 |
| web/calisma.js:3627 | form | Bu seçeneği onayla | karar | G29 |
| web/calisma.js:3642 | form | Üretim sonucunu kaydet | karar | G29 |
| web/calisma.js:3660 | düğme | Teklifi iptal et | karar | G29 |
| web/calisma.js:3664 | düğme | · İndir «…» | çıktı | G26 |
| web/calisma.js:3670 | form | Yerel kaydı ve işlem bağlantısını tamamla | istek | G25 |
| web/chat-workspace.js:56 | düğme | − | istek | G25 |
| web/chat-workspace.js:67 | düğme | × | istek | G25 |
| web/chat-workspace.js:78 | düğme | «title» | istek | G25 |
| web/chat-workspace.js:98 | pencere | frame | sonraki · M17 | G2 |
| web/chat-workspace.js:198 | düğme | «action.label» | istek | G25 |
| web/chat-workspace.js:391 | düğme | Çalıştır | karar | G29 |
| web/chat-workspace.js:394 | düğme | Vazgeç | vazgeç | G30 |
| web/chat-workspace.js:425 | düğme | Kopyala | çıktı | G26 |
| web/chat-workspace.js:426 | düğme | Seslendir | çıktı | G26 |
| web/chat-workspace.js:427 | düğme | Talimata çevir | istek | G25 |
| web/chat-workspace.js:428 | düğme | Seç | istek | G25 |
| web/chat-workspace.js:484 | düğme | Derle | istek | G25 |
| web/chat-workspace.js:485 | düğme | Talimata çevir | istek | G25 |
| web/chat-workspace.js:487 | düğme | Bırak | vazgeç | G30 |
| web/cinecode-player.js:296 | düğme | 3B’yi yine dene | karar | G29 |
| web/cinecode-player.js:352 | düğme | ▶ Sesli Oynat / Duraklat | çıktı | G26 |
| web/cinecode-player.js:373 | düğme | ⏮ Başa sar | çıktı | G26 |
| web/cinecode-player.js:388 | düğme | 6 Kare Ön Kontrol Kolajı | otomatik-adayı · M11 | G22 |
| web/cinecode-player.js:413 | düğme | 🎬 Tablette Sesli Video Üret | karar | G29 |
| web/cinecode-player.js:532 | düğme | Canlı stüdyoyu kapat | gezinme | G7 |
| web/dis-servisler.js:22 | düğme | Google izinlerini genişlet (bir kez) | bağlantı | G27 |
| web/dis-servisler.js:52 | düğme | Gönder | istek | G25 |
| web/dis-servisler.js:57 | düğme | Sil | karar | G29 |
| web/dis-servisler.js:69 | form | Gmail'e taslak olarak koy | istek | G25 |
| web/dis-servisler.js:87 | form | Drive'da ara | istek | G25 |
| web/dis-servisler.js:94 | düğme | Esere al | istek | G25 |
| web/dis-servisler.js:127 | düğme | Kapat / Aç | gezinme | G7 |
| web/dis-servisler.js:134 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G27 |
| web/dis-servisler.js:152 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G27 |
| web/dis-servisler.js:160 | düğme | EVDS bağlantısını kaldır | bağlantı | G27 |
| web/dis-servisler.js:173 | form | Dağıtım paketini hazırla | istek | G25 |
| web/episode-studio.js:39 | düğme | Bu adıma geç | gezinme | G7 |
| web/episode-studio.js:43 | düğme | «lbl» | istek | G25 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G25 |
| web/episode-studio.js:144 | düğme | Tanı dosyasını indir | sonraki · M11 | G12 |
| web/episode-studio.js:148 | düğme | Seçili geçici dosyaları temizle | karar | G29 |
| web/episode-studio.js:181 | düğme | Odaların hazırlığını birlikte önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:191 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G29 |
| web/episode-studio.js:205 | düğme | Bütün teslimleri birlikte incele | çıktı | G26 |
| web/episode-studio.js:217 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G29 |
| web/episode-studio.js:223 | düğme | Bu hazırlığı durdur | karar | G29 |
| web/episode-studio.js:267 | düğme | Bölümün yayın hedeflerini birlikte önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:277 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G29 |
| web/episode-studio.js:306 | düğme | Aynı video kontrol kapsamını gör | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:309 | düğme | Bu sınırlı kontrol kapsamını başlat | karar | G29 |
| web/episode-studio.js:316 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G29 |
| web/episode-studio.js:350 | düğme | Dil paketini birlikte önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:356 | düğme | Bu yerel bölüm paketini sabitle | istek | G25 |
| web/episode-studio.js:360 | düğme | Yerel paketi indir · «…» | çıktı | G26 |
| web/episode-studio.js:407 | düğme | Parçaları ve toplam çeviri maliyetini gör | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:414 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G29 |
| web/episode-studio.js:435 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G26 |
| web/episode-studio.js:442 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G29 |
| web/episode-studio.js:450 | düğme | Seçili düzeltmenin yeni maliyetini gör | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:454 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G29 |
| web/episode-studio.js:460 | düğme | Bu çeviriyi durdur | karar | G29 |
| web/episode-studio.js:481 | düğme | Yerel tanıtım kapsamını gör | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:485 | düğme | Bu yerel olay hazırlığını başlat | karar | G29 |
| web/episode-studio.js:497 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G29 |
| web/episode-studio.js:532 | düğme | Tanıtım üretimini ve toplam maliyeti gör | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:541 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G29 |
| web/episode-studio.js:544 | düğme | Toplu teslim incelemesine geç | gezinme | G7 |
| web/episode-studio.js:561 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G26 |
| web/episode-studio.js:567 | düğme | Seçili tanıtım düzeltmesini önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:570 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G29 |
| web/episode-studio.js:588 | düğme | Gerçek tanıtım yayın hedeflerini gör | istek | G25 |
| web/episode-studio.js:593 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G29 |
| web/episode-studio.js:597 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G29 |
| web/episode-studio.js:623 | düğme | Ücretsiz %99 sınırını kaydet | ayar | G28 |
| web/episode-studio.js:644 | düğme | Devir özetini şimdi yenile | sonraki · M11 | G12 |
| web/episode-studio.js:648 | düğme | Devir özetini kopyala | sonraki · M11 | G12 |
| web/episode-studio.js:664 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G29 |
| web/episode-studio.js:675 | düğme | Onayla ve görev aç | karar | G29 |
| web/episode-studio.js:676 | düğme | Sonraya bırak | vazgeç | G30 |
| web/episode-studio.js:677 | düğme | Reddet | karar | G29 |
| web/episode-studio.js:719 | düğme | + Ek sahne / Flow klibi ekle | istek | G25 |
| web/episode-studio.js:739 | düğme | Kaldır | karar | G29 |
| web/episode-studio.js:748 | düğme | 2.5D sahne planını oluştur | istek | G25 |
| web/episode-studio.js:769 | düğme | Örnek karelerin tarzını onayla | karar | G29 |
| web/episode-studio.js:776 | düğme | 🎬 Canlı Sahne Stüdyosu & Sesli Video Üret / 🎬 Videoyu hazırla (Tablette 2.5D Sesli) | karar | G29 |
| web/episode-studio.js:783 | düğme | 2.5D HTML önizleme üret (sıfır kredi) | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:789 | düğme | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | istek | G25 |
| web/episode-studio.js:796 | düğme | Üretilen Sesli WebM Videoyu İndir | çıktı | G26 |
| web/episode-studio.js:799 | düğme | Üretilen MP4 dosyasını indir | çıktı | G26 |
| web/episode-studio.js:811 | düğme | Burada oynat (2.5D) | çıktı | G26 |
| web/episode-studio.js:817 | düğme | Önizlemeyi kapat | gezinme | G7 |
| web/episode-studio.js:819 | düğme | 2.5D HTML önizlemeyi indir | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:832 | düğme | ↑ Yukarı | istek | G25 |
| web/episode-studio.js:833 | düğme | ↓ Aşağı | istek | G25 |
| web/episode-studio.js:834 | düğme | Sahneyi sil | istek | G25 |
| web/episode-studio.js:858 | düğme | + Yeni sahne ekle | istek | G25 |
| web/episode-studio.js:862 | düğme | Sahne değişikliklerini kaydet | istek | G25 |
| web/episode-studio.js:874 | düğme | 🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G29 |
| web/episode-studio.js:893 | düğme | Seçili jüri düzeltmelerini işaretle | karar | G29 |
| web/episode-studio.js:904 | düğme | Jüri değerlendirmesini kaydet | istek | G25 |
| web/episode-studio.js:937 | düğme | Seri oluştur ve eseri bağla | istek | G25 |
| web/episode-studio.js:954 | düğme | Ölçüm kaydı ekle | istek | G25 |
| web/episode-studio.js:970 | düğme | 🤖 Otomatik Yanıt Taslağı Üret | karar | G29 |
| web/episode-studio.js:974 | düğme | Taslağı kaydet | istek | G25 |
| web/episode-studio.js:976 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G29 |
| web/episode-studio.js:982 | düğme | Yorumu dosyaya ekle | istek | G25 |
| web/episode-studio.js:994 | düğme | Planı duraklat | karar | G29 |
| web/episode-studio.js:1006 | düğme | Reklam planını önizle (harcama yapmaz) | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:1010 | düğme | Sınırlı reklam planını mühürle (harcama yapmaz) | karar | G29 |
| web/episode-studio.js:1039 | düğme | Zamanlı yayını önizle (publishAt) | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:1042 | düğme | Zamanlı yayını onayla ve uygula | karar | G29 |
| web/episode-studio.js:1056 | düğme | Kapak / seri değişikliğini önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:1059 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G29 |
| web/episode-studio.js:1078 | düğme | Altyazı onarımını önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:1081 | düğme | Tek dil altyazı onarımını uygula | karar | G29 |
| web/episode-studio.js:1094 | düğme | Kalan ölçüm dönemlerini önizle | otomatik-adayı · M11 | G22 |
| web/episode-studio.js:1096 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G25 |
| web/finans.js:47 | düğme | Finans masası | gezinme | G7 |
| web/finans.js:49 | düğme | Tamam | vazgeç | G30 |
| web/finans.js:50 | düğme | Geri al | vazgeç | G30 |
| web/finans.js:63 | düğme | Geri çek | vazgeç | G30 |
| web/flow.js:41 | düğme | Geri al | vazgeç | G30 |
| web/flow.js:51 | düğme | Yine de yerleştir (kırpılır) | istek | G25 |
| web/flow.js:55 | düğme | Klibi çıkar | istek | G25 |
| web/flow.js:82 | düğme | İstemi kopyala | çıktı | G26 |
| web/flow.js:83 | düğme | Klibi getir | istek | G25 |
| web/flow.js:84 | düğme | Gerek yok | vazgeç | G30 |
| web/flow.js:98 | düğme | … · … · … sn | istek | G9 |
| web/flow.js:104 | düğme | Flow klibi değil | vazgeç | G30 |
| web/flow.js:116 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G30 |
| web/flow.js:122 | düğme | Tamam | vazgeç | G30 |
| web/flow.js:135 | düğme | Şimdilik değil | vazgeç | G30 |
| web/flow.js:146 | düğme | Anahtarı bağla | bağlantı | G27 |
| web/flow.js:151 | düğme | Şimdilik değil | vazgeç | G30 |
| web/flow.js:161 | düğme | Bu ay devam et | vazgeç | G30 |
| web/gel005.js:47 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | sonraki · M10 | G14 |
| web/gel005.js:71 | düğme | Eserler | sonraki · M10 | G14 |
| web/gel005.js:87 | form | Kaynaklarda ara (isteğe bağlı) | sonraki · M10 | G14 |
| web/gel005.js:105 | düğme | Bu kaynağı Atlas’a kaydet | sonraki · M10 | G14 |
| web/gel005.js:127 | form | Kaynağı kaydet | sonraki · M10 | G14 |
| web/gel005.js:148 | form | Bağımsız esin kartını oluştur | sonraki · M10 | G14 |
| web/gel005.js:184 | düğme | «label» | sonraki · M10 | G14 |
| web/gel005.js:191 | düğme | 🚀 Tasarı paketine çevir ve Meczup’la sun | sonraki · M10 | G14 |
| web/gel005.js:225 | form | Geliştirme izine not ekle | sonraki · M10 | G14 |
| web/hafiza.js:23 | düğme | Seçilenleri onaylı karar olarak yükle | karar | G29 |
| web/hafiza.js:30 | düğme | Yükleme, boş başla | vazgeç | G30 |
| web/hafiza.js:86 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G29 |
| web/hafiza.js:117 | düğme | Düzelt | karar | G29 |
| web/hafiza.js:118 | düğme | Geri al | vazgeç | G30 |
| web/hafiza.js:161 | düğme | Kapsamlı karara taşı | karar | G29 |
| web/hafiza.js:167 | düğme | Not olarak kalsın | vazgeç | G30 |
| web/hafiza.js:189 | düğme | Bağı kaldır | karar | G29 |
| web/hafiza.js:204 | düğme | Bağla | bağlantı | G27 |
| web/hafiza.js:209 | düğme | Bağlama | vazgeç | G30 |
| web/hafiza.js:222 | düğme | Seriye bağla | istek | G25 |
| web/hafiza.js:244 | düğme | Onayla | karar | G29 |
| web/hafiza.js:247 | düğme | Reddet | karar | G29 |
| web/hafiza.js:251 | düğme | Geri al | vazgeç | G30 |
| web/hafiza.js:255 | düğme | Yeniden geçerli yap | karar | G29 |
| web/hafiza.js:272 | form | Kararı onaylayıp kaydet | karar | G29 |
| web/hafiza.js:296 | düğme | Kapat | gezinme | G7 |
| web/hafiza.js:303 | form | Gündeme ekle | istek | G25 |
| web/hafiza.js:377 | düğme | «label» | istek | G25 |
| web/hafiza.js:31 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G27 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G27 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G30 |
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
| web/kayitlar.js:76 | düğme | «note» | istek | G25 |
| web/kayitlar.js:89 | form | Kutuya ekle | istek | G25 |
| web/kayitlar.js:95 | düğme | Listeyi metin olarak kopyala | çıktı | G26 |
| web/kayitlar.js:126 | düğme | Hata taslağı | istek | G25 |
| web/kayitlar.js:134 | düğme | GitHub’a gönder | istek | G25 |
| web/kayitlar.js:139 | düğme | Yeniden aç / Yoksay | karar | G29 |
| web/kayitlar.js:159 | düğme | Bağlantıyı kaldır | bağlantı | G27 |
| web/kayitlar.js:164 | form | Bağla | bağlantı | G27 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G26 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G26 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G30 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G25 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G7 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G7 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G29 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G26 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | otomatik-adayı · M11 | G22 |
| web/kurgu.js:68 | düğme | kanıtını JSON indir «…» | sonraki · M11 | G12 |
| web/kurgu.js:89 | düğme | ·  sn «…» | istek | G25 |
| web/kurgu.js:120 | düğme | SRT sürelerini denetle ve ilk altyazıyı önizle | otomatik-adayı · M11 | G22 |
| web/kurgu.js:143 | düğme | Bu kayıt denemesini iptal et | vazgeç | G30 |
| web/kurgu.js:147 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G25 |
| web/kurgu.js:199 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G25 |
| web/kurgu.js:210 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G29 |
| web/kurgu.js:222 | düğme | Eserdeki WebM dosyasını indir | çıktı | G26 |
| web/kurgu.js:224 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | sonraki · M11 | G12 |
| web/kurgu.js:227 | düğme | Eserin dosyalarına git | gezinme | G7 |
| web/kurgu.js:230 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G30 |
| web/kurgu.js:251 | düğme | Gerçek WebM video dosyasını indir | çıktı | G26 |
| web/kurgu.js:253 | düğme | Kaynak ve kodlama manifestini JSON indir | sonraki · M11 | G12 |
| web/kurgu.js:277 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G26 |
| web/kurgu.js:279 | düğme | Kayıt kanıtını JSON indir | sonraki · M11 | G12 |
| web/kurgu.js:339 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G29 |
| web/kurgu.js:382 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G29 |
| web/masa.js:87 | form | Dosyayı Meczup Havuzuna Bırak | istek | G25 |
| web/masa.js:120 | düğme | 🎬 «…» | istek | G25 |
| web/masa.js:127 | düğme | 🚀 «…» | istek | G25 |
| web/masa.js:140 | düğme | 🚀 Meczup Yönetsin: Uçtan Uca Başlat | karar | G29 |
| web/masa.js:151 | düğme | 💬 Meczup’la Sohbette Konuş | gezinme | G7 |
| web/masa.js:155 | düğme | 📂 Eser Merkezini Aç | gezinme | G7 |
| web/masa.js:186 | düğme | · «…» | istek | G25 |
| web/masa.js:199 | düğme | Eser ekle | istek | G25 |
| web/masa.js:200 | düğme | «work.title» | istek | G25 |
| web/masa.js:210 | düğme | Sil | karar | G29 |
| web/masa.js:211 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/meczup-dialogue.js:78 | düğme | «label» | istek | G25 |
| web/meczup-dialogue.js:119 | düğme | Başlat | karar | G29 |
| web/meczup-dialogue.js:138 | düğme | 🎙 | istek | G25 |
| web/meczup-dialogue.js:240 | düğme | ◉ «…» | istek | G25 |
| web/meczup-dialogue.js:252 | düğme | Son eser () «…» | istek | G25 |
| web/meczup-dialogue.js:257 | düğme | Bu esere geç | gezinme | G7 |
| web/meczup-dialogue.js:259 | düğme | Yeni eser / araştırma | istek | G25 |
| web/meczup-dialogue.js:260 | düğme | Serbest sohbet | vazgeç | G30 |
| web/meczup-dialogue.js:261 | düğme | Meczup seçsin | vazgeç | G30 |
| web/meczup-dialogue.js:299 | düğme | Aç | gezinme | G7 |
| web/meczup-dialogue.js:304 | düğme | Şimdilik değil | vazgeç | G30 |
| web/meczup-dialogue.js:353 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G21 |
| web/meczup-dialogue.js:434 | düğme | Bu isteğin durumunu kontrol et | sonraki · M12 | G17 |
| web/meczup-dialogue.js:500 | form | Meczup’a sohbet mesajı gönder | istek | G25 |
| web/meczup-dialogue.js:543 | düğme | Bu içeriği modele gönder | sonraki · M12 | G18 |
| web/meczup-dialogue.js:549 | düğme | Bu gönderimin durumunu kontrol et | sonraki · M12 | G17 |
| web/meczup-dialogue.js:550 | düğme | Sohbete dön | gezinme | G7 |
| web/meczup-dialogue.js:578 | düğme | Dosya ekle | istek | G25 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G25 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G25 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G7 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G29 |
| web/pazarlama.js:130 | düğme | Kampanya ekip akışını aç | gezinme | G7 |
| web/pazarlama.js:147 | düğme | Kampanya planını onayla | karar | G29 |
| web/pazarlama.js:148 | düğme | Planı reddet | karar | G29 |
| web/pazarlama.js:161 | form | Kaydı ekle | istek | G25 |
| web/pazarlama.js:165 | düğme | Kampanyayı kapat | karar | G29 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G25 |
| web/personal-studio.js:28 | düğme | İlk eseri ekle | istek | G25 |
| web/personal-studio.js:99 | form | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | istek | G25 |
| web/personal-studio.js:135 | düğme | Geri al | vazgeç | G30 |
| web/personal-studio.js:168 | düğme | İndir: «…» | çıktı | G26 |
| web/personal-studio.js:175 | düğme | İndir: «…» | çıktı | G26 |
| web/personal-studio.js:195 | düğme | ✅ Paketi Onayla (Meczup Mührü) | karar | G29 |
| web/personal-studio.js:203 | düğme | ↩ Düzeltme İste (İlgili Odaya Gönder) | karar | G29 |
| web/personal-studio.js:212 | düğme | ⬆️ Meczup’a Devret (Çok Odalı) | karar | G29 |
| web/personal-studio.js:244 | düğme | Yaratıcı DNA kuralını kaydet | ayar | G28 |
| web/personal-studio.js:248 | düğme | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | istek | G25 |
| web/personal-studio.js:345 | düğme | Gemini / Model bağlantısını kur | bağlantı | G27 |
| web/personal-studio.js:363 | form | Çalışma kapsamını gör | otomatik-adayı · M11 | G22 |
| web/personal-studio.js:381 | düğme | Bu kapsamla çalışmaya başla | istek | G25 |
| web/personal-studio.js:426 | düğme | · «…» | istek | G25 |
| web/personal-studio.js:429 | düğme | İş devri paketini indir | sonraki · M11 | G12 |
| web/personal-studio.js:433 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G25 |
| web/personal-studio.js:434 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G7 |
| web/personal-studio.js:435 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G7 |
| web/personal-studio.js:436 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G7 |
| web/personal-studio.js:437 | düğme | İzinli dış okuma araçları | gezinme | G7 |
| web/personal-studio.js:438 | düğme | Sanal portföy ve ekstre mutabakatı | gezinme | G7 |
| web/personal-studio.js:462 | düğme | «out.name» | istek | G25 |
| web/personal-studio.js:465 | düğme | Sonucu incele · teslim v «…» | çıktı | G26 |
| web/personal-studio.js:469 | düğme | Düzeltme kapsamını hazırla | otomatik-adayı · M11 | G22 |
| web/personal-studio.js:470 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G29 |
| web/personal-studio.js:477 | düğme | Geri al | vazgeç | G30 |
| web/personal-studio.js:483 | düğme | «label» | istek | G25 |
| web/personal-studio.js:500 | form | Seçtiğim kaynağı içe aktar | istek | G25 |
| web/personal-studio.js:508 | form | Seçili bülten dosyasını aktar | istek | G25 |
| web/personal-studio.js:521 | form | Bu görsel kimliği ve referansı kaydet | istek | G25 |
| web/personal-studio.js:539 | form | Sahne tarifini kaydet | istek | G25 |
| web/personal-studio.js:576 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G27 |
| web/personal-studio.js:651 | düğme | Model bağlantılarını düzenle | bağlantı | G27 |
| web/personal-studio.js:651 | düğme | Ses dökümü tarifesini kaydet | ayar | G28 |
| web/personal-studio.js:681 | düğme | · «…» | istek | G25 |
| web/personal-studio.js:694 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G27 |
| web/personal-studio.js:703 | düğme | Bu uzak erişimi iptal et | bağlantı | G27 |
| web/personal-studio.js:711 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G27 |
| web/personal-studio.js:715 | düğme | Anahtarı kopyala | çıktı | G26 |
| web/personal-studio.js:716 | düğme | Anahtarı aktardım | bağlantı | G27 |
| web/personal-studio.js:740 | düğme | Beceri önerisine çevir (Onayla) | karar | G29 |
| web/personal-studio.js:741 | düğme | Adayı reddet | karar | G29 |
| web/personal-studio.js:748 | form | İncelenmek üzere beceri öner | istek | G25 |
| web/personal-studio.js:758 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G28 |
| web/personal-studio.js:766 | form | · / ( / ) | istek | G11 |
| web/personal-studio.js:771 | düğme | Bu içeriği seçili araca gönder | istek | G25 |
| web/personal-studio.js:772 | düğme | «out.name» | istek | G25 |
| web/personal-studio.js:794 | düğme | Şablon: «…» | istek | G25 |
| web/personal-studio.js:799 | düğme | Tek dokunuşla bağlan: «…» | bağlantı | G27 |
| web/personal-studio.js:803 | form | Bu sunucunun okuma araçlarını göster | gezinme | G7 |
| web/personal-studio.js:809 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G28 |
| web/personal-studio.js:821 | form | OAuth PKCE bağlantısı oluştur | bağlantı | G27 |
| web/personal-studio.js:824 | form | OAuth girişini tamamla | bağlantı | G27 |
| web/personal-studio.js:847 | form | Başlangıç sanal bakiyesini belirle | ayar | G28 |
| web/personal-studio.js:849 | form | Bu sanal işlemi kaydet | istek | G25 |
| web/personal-studio.js:851 | form | CSV ekstreyi kayıtlarla karşılaştır | istek | G25 |
| web/project-center.js:20 | düğme | İndir · «…» | çıktı | G26 |
| web/project-center.js:32 | form | «label» | otomatik-adayı · M11 | G16 |
| web/project-center.js:56 | düğme | Meczup’la bu eseri yönet | gezinme | G7 |
| web/project-center.js:61 | düğme | ⚡ Uçtan uca zincir & onay paketi | istek | G25 |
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
| web/project-center.js:114 | düğme | Seçili dosyaları ekle | istek | G25 |
| web/project-center.js:120 | düğme | Yüklemeyi iptal et | vazgeç | G30 |
| web/project-center.js:155 | düğme | Oda ve ajan dosyalarını ayrıntılı aç | gezinme | G7 |
| web/project-center.js:170 | düğme | Teslim paketini kaydet | istek | G25 |
| web/project-center.js:184 | düğme | Finans ve belge denetimi | gezinme | G7 |
| web/project-center.js:195 | düğme | «label» | otomatik-adayı · M11 | G16 |
| web/project-center.js:197 | düğme | Görünümü güncelle | otomatik-adayı · M13 | G21 |
| web/project-center.js:202 | düğme | ✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat | karar | G29 |
| web/project-center.js:219 | düğme | Okuma ilerlemesini göster | otomatik-adayı · M13 | G21 |
| web/project-center.js:220 | düğme | Belge okumasını iptal et | vazgeç | G30 |
| web/project-center.js:224 | düğme | Metin geçmişini yeniden aç | otomatik-adayı · M13 | G21 |
| web/project-center.js:243 | düğme | Doğrulanmış ZIP’i geçici indirmeye aç | çıktı | G26 |
| web/project-center.js:254 | düğme | Bu WAV için 1 saatlik Döküm paylaşımını onayla | karar | G29 |
| web/project-center.js:255 | düğme | Araç, kapsam ve maliyeti önizle | otomatik-adayı · M11 | G22 |
| web/project-center.js:257 | düğme | Onaylı döküm çağrısını başlat | karar | G29 |
| web/project-center.js:258 | düğme | Yerel sonucu kurtar (yeni çağrı yapmaz) | istek | G25 |
| web/project-center.js:259 | düğme | Paylaşım kararını iptal et | vazgeç | G30 |
| web/project-center.js:260 | düğme | Bu kayıtlı sonucu yerelden kurtar | istek | G25 |
| web/project-center.js:261 | düğme | Bu paylaşım kararını iptal et | vazgeç | G30 |
| web/project-center.js:280 | düğme | Bu kaynağı şimdi tara | otomatik-adayı · M6 | G8 |
| web/project-center.js:284 | düğme | Fırsatları göreve / kampanyaya çevir | gezinme | G7 |
| web/project-center.js:287 | düğme | İlgili eseri ve kararı aç | gezinme | G7 |
| web/project-center.js:287 | düğme | Okundu | sonraki · M6 | G15 |
| web/project-center.js:287 | düğme | Bir saat ertele | sonraki · M6 | G15 |
| web/project-center.js:288 | düğme | «label» | otomatik-adayı · M11 | G16 |
| web/project-center.js:289 | düğme | Güvenli yerel kuyruğu işle / görünümü yenile | otomatik-adayı · M11 | G16 |
| web/project-center.js:297 | düğme | Yerel kullanım ölçümünü sil | istek | G25 |
| web/project-center.js:302 | düğme | Esere dön | gezinme | G7 |
| web/project-center.js:323 | düğme | Rutinler ve kaynaklar | gezinme | G7 |
| web/project-center.js:324 | düğme | Sağlayıcı durumları | gezinme | G7 |
| web/suno.js:25 | düğme | Bu ay devam et / Onayla ve üret | karar | G29 |
| web/suno.js:27 | düğme | İptal | vazgeç | G30 |
| web/suno.js:30 | düğme | «option.label» | istek | G25 |
| web/suno.js:32 | düğme | İptal | vazgeç | G30 |
| web/suno.js:37 | düğme | Sözleri kopyala | çıktı | G26 |
| web/suno.js:39 | düğme | Tarzı kopyala | çıktı | G26 |
| web/suno.js:41 | düğme | Tamam | vazgeç | G30 |
| web/suno.js:45 | düğme | Suno’yu bağla | bağlantı | G27 |
| web/suno.js:51 | düğme | Sürüm ’i indir «…» | çıktı | G26 |
| web/suno.js:56 | düğme | Şimdilik değil | vazgeç | G30 |
| web/suno.js:58 | düğme | «out.name» | istek | G25 |
| web/suno.js:59 | düğme | Geri al | vazgeç | G30 |
| web/suno.js:60 | düğme | Tamam | vazgeç | G30 |
| web/suno.js:62 | düğme | Tamam | vazgeç | G30 |
| web/suno.js:75 | düğme | «out.name» | istek | G25 |
| web/suno.js:76 | düğme | Geri al | vazgeç | G30 |
| web/suno.js:77 | düğme | Tamam | vazgeç | G30 |
| web/suno.js:99 | düğme | Bağlantıyı kaldır | bağlantı | G27 |
| web/suno.js:103 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G27 |
| web/suno.js:118 | düğme | Şimdilik değil | vazgeç | G30 |
| web/telefon-teslim.js:47 | düğme | Listeyi yenile | otomatik-adayı · M13 | G20 |
| web/telefon-teslim.js:53 | düğme | Teslim v incele «…» | çıktı | G26 |
| web/telefon-teslim.js:67 | düğme | Teslim listesine dön | gezinme | G7 |
| web/telefon-teslim.js:68 | düğme | Güncel teslimi yeniden aç | gezinme | G7 |
| web/telefon-teslim.js:113 | düğme | Dosyayı incele · «…» | çıktı | G26 |
| web/telefon-teslim.js:137 | düğme | İndir · «…» | çıktı | G26 |
| web/telefon-teslim.js:167 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G19 |
| web/telefon-teslim.js:174 | form | İncelediğim v teslimini onayla «…» | karar | G29 |
| web/telefon-teslim.js:183 | form | Bu sürüm için düzeltme iste | karar | G29 |
| web/telefon.js:38 | düğme | Geri al / Tamam | vazgeç | G30 |
| web/telefon.js:44 | düğme | Ekle | karar | G29 |
| web/telefon.js:45 | düğme | Hayır | karar | G29 |
| web/telefon.js:50 | düğme | Tamam | vazgeç | G30 |
| web/telefon.js:99 | düğme | Düzeltmeyi gönder | karar | G29 |
| web/telefon.js:122 | düğme | Onayla | karar | G29 |
| web/telefon.js:124 | düğme | Düzelt | karar | G29 |
| web/telefon.js:148 | düğme | Yeniden dene | karar | G29 |
| web/telefon.js:149 | düğme | Geri al | vazgeç | G30 |
| web/telefon.js:157 | düğme | Teslim v incele «…» | çıktı | G26 |
| web/telefon.js:170 | düğme | Onayla | karar | G29 |
| web/telefon.js:175 | düğme | İptal et | vazgeç | G30 |
| web/telefon.js:196 | düğme | Onayla | karar | G29 |
| web/telefon.js:197 | düğme | Reddet | karar | G29 |
| web/telefon.js:208 | düğme | Yanıtla | karar | G29 |
| web/telefon.js:210 | düğme | Kapat | gezinme | G7 |
| web/telefon.js:218 | düğme | Onayla ve başlat | karar | G29 |
| web/telefon.js:220 | düğme | Ertele | vazgeç | G30 |
| web/telefon.js:221 | düğme | Reddet | karar | G29 |
| web/telefon.js:229 | düğme | Onayla | karar | G29 |
| web/telefon.js:230 | düğme | Kapat | gezinme | G7 |
| web/telefon.js:238 | düğme | Onayla | karar | G29 |
| web/telefon.js:239 | düğme | Reddet | karar | G29 |
| web/telefon.js:247 | düğme | Güven ver | ayar | G28 |
| web/telefon.js:249 | düğme | Şimdilik değil | vazgeç | G30 |
| web/telefon.js:292 | düğme | Bildirimleri aç | bağlantı | G27 |
| web/yedek.js:29 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G27 |
| web/yedek.js:52 | düğme | · ZIP hazırla «…» | bağlantı | G27 |
| web/index.html:48 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G7 |
| web/index.html:49 | düğme | Model durumu… #model-status | gezinme | G7 |
| web/index.html:57 | düğme | Bağlan | bağlantı | G27 |
| web/index.html:65 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G27 |
| web/index.html:69 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G27 |
| web/index.html:72 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G27 |
| web/index.html:73 | düğme | Kapat | gezinme | G7 |
| web/index.html:81 | düğme | Meczup | gezinme | G7 |
| web/index.html:82 | düğme | Onay 0 | gezinme | G7 |
| web/index.html:86 | düğme | ☀Bugün #open-today | gezinme | G7 |
| web/index.html:102 | düğme | Görevler #open-tasks | gezinme | G7 |
| web/index.html:103 | düğme | Eserler #open-works | gezinme | G7 |
| web/index.html:104 | düğme | Meczup’un Hafızası #open-guide | gezinme | G7 |
| web/index.html:105 | düğme | Esin Atlası #open-atlas | gezinme | G7 |
| web/index.html:106 | düğme | Gelişim #open-development | sonraki · M10 | G6 |
| web/index.html:107 | düğme | Yayın takvimi #open-publication | gezinme | G7 |
| web/index.html:110 | düğme | Bir hedef üzerinde çalış #start-personal-work | istek | G25 |
| web/index.html:115 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G7 |
| web/index.html:115 | düğme | Odaya görev ver #assign-room | istek | G25 |
| web/index.html:115 | düğme | Odayla konuş #room-chat | gezinme | G7 |
| web/index.html:115 | düğme | Kampanyalar #room-marketing | gezinme | G7 |
| web/index.html:115 | düğme | Performans #room-analysis | gezinme | G7 |
| web/index.html:115 | düğme | Eser muhasebesi #room-ledger | gezinme | G7 |
| web/index.html:118 | düğme | Meczup #graph-hub | gezinme | G7 |
| web/index.html:131 | düğme | Tüm tarihler #agent-clear-date | gezinme | G7 |
| web/index.html:134 | düğme | Bu ajana görev ver #assign-agent | istek | G25 |
| web/index.html:135 | düğme | Sohbet et #agent-chat | gezinme | G7 |
| web/index.html:149 | düğme | Kaldır #clear-agent | karar | G29 |
| web/index.html:167 | düğme | Meczup’a gönder | istek | G25 |
| web/index.html:174 | düğme | ⚙Ayarlar #open-settings | gezinme | G7 |
| web/index.html:180 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G27 |
| web/index.html:190 | düğme | ZIP yedeği al #device-backup | bağlantı | G27 |
| web/index.html:191 | düğme | Sunucuyu durdur #device-stop | bağlantı | G27 |
| web/index.html:194 | düğme | Model ve platform bağlantıları #open-connections | gezinme | G7 |
| web/index.html:195 | düğme | Google raporları #open-google-reports | gezinme | G7 |
| web/index.html:196 | düğme | Yönetim ve bütçe #open-management | gezinme | G7 |
| web/index.html:197 | düğme | Haftalık plan #open-weekly | gezinme | G7 |
| web/index.html:198 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G7 |
| web/index.html:204 | düğme | Meczup’la konuş | gezinme | G7 |
| web/index.html:205 | düğme | İş Akışı | gezinme | G7 |
| web/index.html:206 | düğme | Notlar | gezinme | G7 |
| web/index.html:211 | düğme | Dosya ekle #bottom-file | istek | G25 |
| web/index.html:213 | düğme | Sohbeti aç | gezinme | G7 |
| web/index.html:214 | düğme | Yeni talimat #toggle-composer | istek | G25 |
| web/index.html:218 | düğme | Ekip akışları #open-workflows | gezinme | G7 |
| web/index.html:223 | düğme | Kaydet | istek | G25 |
| web/index.html:230 | düğme | Tümü | gezinme | G7 |
| web/index.html:230 | düğme | Onaylar | gezinme | G7 |
| web/index.html:235 | düğme | Kapat #desk-close | gezinme | G7 |
| web/index.html:54 | form | #login | bağlantı | G3 |
| web/index.html:60 | pencere | #phone-pairing | sonraki · M17 | G2 |
| web/index.html:73 | form | #? | sonraki · M17 | G4 |
| web/index.html:148 | form | #task-form | istek | G5 |
| web/index.html:210 | form | #bottom-brief | istek | G5 |
| web/index.html:221 | form | #note-form | istek | G5 |
| web/index.html:233 | pencere | #desk-dialog | sonraki · M17 | G2 |
