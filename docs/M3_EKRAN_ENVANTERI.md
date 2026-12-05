# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **722** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **57** öğe kalktı.

Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): M3 sonu (6db7f1d) **756** → M3b-2 **727** → M3b-3 **725** → M3b-4 **722**.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 152 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 170 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 62 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 122 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 54 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 27 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
| çıktı | 48 | İzle, oynat, indir, kopyala: sahibin çıktıyı kendi kullanması. Kalır. |
| sonraki | 56 | Sıradaki bir maddenin kapsamında; ne olacağı gerekçede yazılı. |
| otomatik-adayı | 31 | Otomatiğe alınmalı ama bağlı olduğu ekran sıradaki bir maddede yeniden kuruluyor; madde numarası ve ne olacağı gerekçede. |

| Sonraki madde | Sayı |
|---|---|
| M10 | 10 |
| M11 | 30 |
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
| calisma.js | Kontrolü kaydet | M3b-3: dört alanlı platform kontrol formu; yerine 'Buldum / Bulamadım' iki dokunuşu (seyreltme). |
| calisma.js | Teyidi kaydet | M3b-3: model kullanımının sağlayıcı tutarını elle girme. Belirsiz kayıt 24 saat sonra çağrıdan önce ayrılan üst sınırla kendiliğinden kapanır (model_usage.settle_uncertain); tutarı bilinmeyen kapanmış kayıt bütçeyi kilitlemez. |
| episode-studio.js | Jüri değerlendirmesini kaydet | M3b-3: elle görsel jüri formu (ad, puan, 6 cevap, düzeltme). Aynı jüriyi 'Otomatik 6 Soruluk Görsel Jüri' düğmesi çalıştırır; jüri düzeltmelerini seçmek karar olarak kalır. |
| episode-studio.js | Yorumu dosyaya ekle | M3b-3 (sahip, 01:10 'Kalksın'): yorumu elle kopyalayıp ayrı listeye yazma; oradan çıkan yanıt da gönderilmiyordu. YouTube, X ve Instagram yorumları canlı yorum işçisiyle kendiliğinden gelir, Meczup yanıt taslağı yazar (community_sync). TikTok yorumları API'den alınamıyor. |
| episode-studio.js | Odaların hazırlığını birlikte önizle | M3b-4: önizleme ara adımı yalnız üst tahmin 0 USD ve eser metni gitmiyorsa kalkar; ücretliyse tutar ve onay aynı düğmenin ardından görünür. Düğme artık 'Hazırlığı başlat'. |
| episode-studio.js | Seçili tanıtım düzeltmesini önizle | M3b-4: önizleme ara adımı yalnız üst tahmin 0 USD ve eser metni gitmiyorsa kalkar; ücretliyse tutar ve onay aynı düğmenin ardından görünür. Düğme artık 'Seçili dillerde düzelt'. |
| episode-studio.js | Aynı video kontrol kapsamını gör | M3b-4: önizle → başlat ara adımı. Önizleme yalnız bilgi veriyordu (maliyet 0, dışarıya etkisi yok, eser metni gitmiyor); tek dokunuşa indi. Kontrol yeni video ya da altyazı oluşturmaz; düğme artık 'Aynı videoyu kontrol et'. |
| episode-studio.js | Bu sınırlı kontrol kapsamını başlat | M3b-4: önizle → başlat ara adımı. Önizleme yalnız bilgi veriyordu (maliyet 0, dışarıya etkisi yok, eser metni gitmiyor); tek dokunuşa indi. |
| episode-studio.js | Dil paketini birlikte önizle | M3b-4: önizle → başlat ara adımı. Önizleme yalnız bilgi veriyordu (maliyet 0, dışarıya etkisi yok, eser metni gitmiyor); tek dokunuşa indi. İncelenmiş çıktıları yerel pakete sabitler; engel varsa söylenir. Düğme artık 'Dil paketini sabitle'. |
| episode-studio.js | Bu yerel bölüm paketini sabitle | M3b-4: önizle → başlat ara adımı. Önizleme yalnız bilgi veriyordu (maliyet 0, dışarıya etkisi yok, eser metni gitmiyor); tek dokunuşa indi. |
| episode-studio.js | Yerel tanıtım kapsamını gör | M3b-4: önizle → başlat ara adımı. Önizleme yalnız bilgi veriyordu (maliyet 0, dışarıya etkisi yok, eser metni gitmiyor); tek dokunuşa indi. Yerel organik hazırlık, mevcut oda işleri; düğme artık 'Yerel tanıtım hazırlığını başlat'. |
| episode-studio.js | Bu yerel olay hazırlığını başlat | M3b-4: önizle → başlat ara adımı. Önizleme yalnız bilgi veriyordu (maliyet 0, dışarıya etkisi yok, eser metni gitmiyor); tek dokunuşa indi. |

## Gerekçeler

- **G1** · sonraki · M8: window.confirm Android kabuğunda görünmüyor; sayfa içi onay satırına dönecek.
- **G2** · sonraki · M17: Açılır pencere (İ3). Atölye araçlarının hepsi tek pencerede (desk-dialog) açılıyor; ajan balonu ve sohbet çerçevesi sürüklenen pencere. Sayfa içi panele dönecek (yeni madde M17).
- **G3** · karar: M3b-3: platform cevabı belirsiz yayında sahibin gözü (platform API'si teslimi doğrulamadı). Eski dört alanlı form (sonuç, bağlantı, not, onay kutusu) yerine iki dokunuş; dokunuş teyit, not Atölye'nin kaydı.
- **G4** · bağlantı: Cihaz kodu girişi: kimlik bilgisi sahipte.
- **G5** · sonraki · M17: Telefon eşleştirme penceresinin kapatma formu (açılır pencere, İ3).
- **G6** · istek: Sahibin talimat, sohbet ve not kutusu.
- **G7** · sonraki · M10: Eski Gelişim ekranının girişi; M10'da kalkar ya da güncel duruma bağlanır.
- **G8** · gezinme: Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. (Eser içindekiler M11'de sadeleşir, pencereler M17'de sayfa içine iner.)
- **G9** · otomatik-adayı · M6: Kaynak, rutinler açıksa vakti gelince kendiliğinden taranıyor; rutinler kapalıyken tek yol bu. M6'da kaynak olayları tek satıra inerken rutin açık/kapalı durumu oraya taşınır ve düğme kalkar.
- **G10** · istek: Flow'da üretilecek sahneyi seçme (sahibin kendi Flow üretimi).
- **G11** · çıktı: Önceki odadan devralınan dosyayı indirme. Kalır.
- **G12** · istek: Sahibin izin verdiği MCP aracını çalıştırma formu (etiket aracın adıdır).
- **G13** · sonraki · M11: Geliştirici çıktısı (kanıt, manifest, tanı, devir). Eser ekranında ana görünümden çıkıp 'Diğer'e iner.
- **G14** · sonraki · M7: Kabul sihirbazı: M7'de kendisi başlar, deneme verisinden yargı istemez; adım düğmeleri orada sadeleşir.
- **G15** · sonraki · M10: Eski Gelişim ekranı: M10'da kalkar ya da güncel duruma (S28 + Sonraki tur) bağlanır.
- **G16** · sonraki · M6: 'Kaynak olayı' kartları M6'da tek satıra iner.
- **G17** · otomatik-adayı · M11: Ham iş kuyruğu denetimi (Duraklat / Devam et / İptal et / Yeniden dene, kuyruğu elle işle): iç adım. Kuyruk arka planda işleniyor; M11'de 'Diğer'e iner, elle işleme kalkar.
- **G18** · sonraki · M12: Sonucu belirsiz istek (çift ücret riski) için güvenli tekrar sorgusu; M12'de 'Yarım kalan' tek satıra ve 'yeniden dene'ye iner.
- **G19** · sonraki · M12: Ek dosyanın modele gönderimi için açık onay (kişisel eser ücretsiz katmana gitmez kuralı). M12'de onay kartı ne/kimden/neden gösterir.
- **G20** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G21** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G22** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G23** · otomatik-adayı · M11: İki adımlı 'önce önizle, sonra onayla' akışının ilk adımı. Önizleme kendiliğinden gösterilip tek onaya inmeli; eser ekranı M11'de yeniden kurulurken birleşir.
- **G24** · karar: M3-soru (2): Yalnız ücretli çağrıda (ücretli model, ücretli oda denetimi) ya da eser bağlamı ve kitap metni giderken görünür: harcama ve eser metni sahibin yargısı. Ücretsiz katmanda (0 $) görünmez; arayüz önizlemesiz çalıştırır, sunucu onay istemez (free_tier_call).
- **G25** · istek: M3-soru (2): Oda sohbetinde yalnız sahibin kendisinin açtığı "Göndermeden önce bağlamı ayrı önizle" ayarıyla görünür (varsayılan kapalı; mesaj doğrudan gider). Sahibin istediği önizleme.
- **G26** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G27** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G28** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G29** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G30** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G31** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:224 | düğme | Yeni çalışmayı başlat | karar | G30 |
| web/atolye.js:288 | düğme | Ekip teslimi · «…» | istek | G26 |
| web/atolye.js:305 | düğme | Öneriyi onayla | karar | G30 |
| web/atolye.js:306 | düğme | Düzeltme iste | karar | G30 |
| web/atolye.js:308 | düğme | Kaldığı yerden dene | karar | G30 |
| web/atolye.js:644 | pencere | deskDialog | sonraki · M17 | G2 |
| web/atolye.js:648 | pencere | agentBubble | sonraki · M17 | G2 |
| web/atolye.js:754 | düğme | Planı ve ek oda Gemini denetimini onayla / Bu bağlamla görevi aç | karar | G24 |
| web/atolye.js:907 | düğme | «boş» | istek | G26 |
| web/atolye.js:951 | düğme | «boş» | istek | G26 |
| web/atolye.js:1016 | düğme | «boş» | istek | G26 |
| web/atolye.js:1246 | düğme | Fırsat takibini aç | gezinme | G8 |
| web/atolye.js:157 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/automation-studio.js:56 | form | Bu ay için tek seferlik aşım onayı ver | ayar | G29 |
| web/automation-studio.js:80 | form | Otomasyon kurallarını kaydet | ayar | G29 |
| web/automation-studio.js:123 | form | Uzak telefon adresini kaydet | bağlantı | G28 |
| web/automation-studio.js:131 | düğme | Telefon eşleştirme ve QR ekranını aç | bağlantı | G28 |
| web/automation-studio.js:199 | düğme | Oda eşlemesini kaydet | istek | G26 |
| web/automation-studio.js:204 | düğme | Ana hesap yap | bağlantı | G28 |
| web/automation-studio.js:210 | düğme | Bağlantıyı kopar | bağlantı | G28 |
| web/automation-studio.js:230 | form | Tarayıcıda tek tıkla bağlan | bağlantı | G28 |
| web/automation-studio.js:266 | form | Hesabı kalıcı olarak ekle | bağlantı | G28 |
| web/automation-studio.js:378 | düğme | Radar konularını kaydet | ayar | G29 |
| web/automation-studio.js:453 | düğme | Konuları kaydet | ayar | G29 |
| web/automation-studio.js:501 | düğme | Kaldır | karar | G30 |
| web/automation-studio.js:520 | form | Gündem kaynağı ekle | ayar | G29 |
| web/automation-studio.js:540 | düğme | ✅ Onayla ve Odada Başlat | karar | G30 |
| web/automation-studio.js:549 | düğme | ⏸ Ertele | vazgeç | G31 |
| web/automation-studio.js:554 | düğme | ✕ Reddet | karar | G30 |
| web/automation-studio.js:578 | form | Takvime özel gün ekle | ayar | G29 |
| web/automation-studio.js:601 | düğme | Uzman önerisini onayla | karar | G30 |
| web/automation-studio.js:607 | düğme | Şimdilik kalsın | vazgeç | G31 |
| web/automation-studio.js:650 | düğme | Reels MP4 indir / 9:16 Kartı indir | çıktı | G27 |
| web/automation-studio.js:656 | düğme | ✅ Onayla ve Takvime Al | karar | G30 |
| web/automation-studio.js:666 | düğme | ✕ Reddet | karar | G30 |
| web/automation-studio.js:703 | düğme | Onayla ve Yanıtla | karar | G30 |
| web/automation-studio.js:709 | düğme | Kapat | gezinme | G8 |
| web/automation-studio.js:728 | form | Taslak oluştur | istek | G26 |
| web/automation-studio.js:787 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G27 |
| web/automation-studio.js:802 | düğme | ✅ Onayla ve Takvime Al | karar | G30 |
| web/automation-studio.js:811 | düğme | ↩ Düzeltme İste | karar | G30 |
| web/automation-studio.js:821 | düğme | ✕ Reddet | karar | G30 |
| web/automation-studio.js:857 | düğme | ✅ Onayla ve Odada Başlat | karar | G30 |
| web/automation-studio.js:866 | düğme | ⏸ Ertele | vazgeç | G31 |
| web/automation-studio.js:874 | düğme | ✕ Reddet | karar | G30 |
| web/automation-studio.js:901 | düğme | ✅ Beceri Önerisini Onayla | karar | G30 |
| web/automation-studio.js:909 | düğme | ✕ Reddet | karar | G30 |
| web/automation-studio.js:935 | düğme | ✅ Onayla ve Yanıtla | karar | G30 |
| web/automation-studio.js:941 | düğme | Kapat | gezinme | G8 |
| web/automation-studio.js:963 | düğme | ✅ Uzman önerisini onayla | karar | G30 |
| web/automation-studio.js:969 | düğme | Şimdilik kalsın | vazgeç | G31 |
| web/automation-studio.js:1013 | form | Eser ayarını elle kaydet | ayar | G29 |
| web/automation-studio.js:1038 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G29 |
| web/automation-studio.js:1045 | düğme | Otomatik kurala dön | ayar | G29 |
| web/automation-studio.js:1061 | düğme | Dublajı kapat / Dublajı aç | ayar | G29 |
| web/automation-studio.js:1062 | düğme | Varsayılana dön | ayar | G29 |
| web/automation-studio.js:1073 | form | Global dublaj ses kaydı üret (WAV) | karar | G30 |
| web/automation-studio.js:1086 | düğme | WAV indir | çıktı | G27 |
| web/automation-studio.js:1105 | düğme | Geri al | vazgeç | G31 |
| web/automation-studio.js:1141 | düğme | Güven ver | ayar | G29 |
| web/automation-studio.js:1142 | düğme | Tüm platformlar | gezinme | G8 |
| web/automation-studio.js:1143 | düğme | Şimdilik değil | vazgeç | G31 |
| web/automation-studio.js:1145 | düğme | Güveni geri çek | ayar | G29 |
| web/automation-studio.js:1151 | düğme | Yeniden güven | ayar | G29 |
| web/automation-studio.js:1182 | düğme | Kaldır | karar | G30 |
| web/automation-studio.js:1189 | form | Kalıp ekle | ayar | G29 |
| web/automation-studio.js:1199 | form | Eşiği kaydet | ayar | G29 |
| web/automation-studio.js:1292 | düğme | Yalnız  için güven «…» | ayar | G29 |
| web/automation-studio.js:1296 | düğme | Tüm platformlarda güven | ayar | G29 |
| web/automation-studio.js:1300 | düğme | Şimdilik onay bende kalsın | vazgeç | G31 |
| web/calisma.js:39 | düğme | «label» | istek | G26 |
| web/calisma.js:53 | düğme | Son eser () «…» | istek | G26 |
| web/calisma.js:59 | düğme | Başka eser · Başlat | karar | G30 |
| web/calisma.js:61 | düğme | Yeni eser / araştırma | istek | G26 |
| web/calisma.js:109 | düğme | ← «…» | gezinme | G8 |
| web/calisma.js:148 | form | Eseri güncelle / Eseri oluştur | istek | G26 |
| web/calisma.js:210 | düğme | «boş» | istek | G26 |
| web/calisma.js:263 | düğme | Tüm eserler | gezinme | G8 |
| web/calisma.js:263 | düğme | Oda erişimini düzenle | gezinme | G8 |
| web/calisma.js:264 | düğme | Ekip akışı | gezinme | G8 |
| web/calisma.js:265 | düğme | Kampanyalar ve çıkarımlar | gezinme | G8 |
| web/calisma.js:266 | düğme | Üretim teklifleri | gezinme | G8 |
| web/calisma.js:267 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/calisma.js:268 | düğme | Performans | gezinme | G8 |
| web/calisma.js:269 | düğme | Muhasebe | gezinme | G8 |
| web/calisma.js:276 | düğme | İndir | çıktı | G27 |
| web/calisma.js:280 | form | Dosyayı ekle | istek | G26 |
| web/calisma.js:288 | form | Bağlantıyı ekle | istek | G26 |
| web/calisma.js:294 | düğme | «roomNames[room]» | istek | G26 |
| web/calisma.js:377 | form | Değişikliği onayla | karar | G30 |
| web/calisma.js:391 | düğme | Sohbete dön | gezinme | G8 |
| web/calisma.js:406 | form | İş tanımını onaya sun | karar | G30 |
| web/calisma.js:420 | form | Kural önerisini hazırla | istek | G26 |
| web/calisma.js:436 | düğme | Sohbete dön | gezinme | G8 |
| web/calisma.js:448 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G29 |
| web/calisma.js:467 | form | Yeni beceriyi onaya sun | karar | G30 |
| web/calisma.js:488 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G30 |
| web/calisma.js:535 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G22 |
| web/calisma.js:548 | düğme | Ajan iş tanımı ve kurallar | gezinme | G8 |
| web/calisma.js:550 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G8 |
| web/calisma.js:553 | düğme | Görev ver | istek | G26 |
| web/calisma.js:595 | form | Kaydı onayla | karar | G30 |
| web/calisma.js:616 | düğme | Yeni hafıza kaydı | istek | G26 |
| web/calisma.js:616 | düğme | Karar olarak kaydet | istek | G26 |
| web/calisma.js:621 | düğme | Yeni sürüm kaydet | istek | G26 |
| web/calisma.js:767 | düğme | Düzeltmeyi kurala dönüştür | karar | G30 |
| web/calisma.js:769 | düğme | Yanıttan beceri taslağı çıkar | istek | G26 |
| web/calisma.js:772 | düğme | Karar olarak kaydet | istek | G26 |
| web/calisma.js:776 | düğme | Yayın taslağına al | istek | G26 |
| web/calisma.js:779 | düğme | Kampanya taslağına al | istek | G26 |
| web/calisma.js:783 | düğme | Yanıtı ajan klasörüne kaydet | istek | G26 |
| web/calisma.js:786 | form | Dosyayı kaydet | istek | G26 |
| web/calisma.js:796 | düğme | Üretim teklifine al | istek | G26 |
| web/calisma.js:799 | düğme | Yanıtı teslim için düzenle | istek | G26 |
| web/calisma.js:802 | form | Bu metni onaya sun | karar | G30 |
| web/calisma.js:832 | düğme | «boş» | istek | G26 |
| web/calisma.js:837 | düğme | Gemini bağla | bağlantı | G28 |
| web/calisma.js:845 | düğme | @ «…» | istek | G26 |
| web/calisma.js:934 | form | Gönder | istek | G26 |
| web/calisma.js:961 | düğme | Çıkar | istek | G26 |
| web/calisma.js:974 | düğme | Gemini’ye gönder | istek | G25 |
| web/calisma.js:980 | düğme | Vazgeç | vazgeç | G31 |
| web/calisma.js:1025 | düğme | «directLabel» | istek | G26 |
| web/calisma.js:1099 | düğme | Coinbase fiyatını getir | istek | G26 |
| web/calisma.js:1105 | form | Sanal işlemi kaydet | istek | G26 |
| web/calisma.js:1117 | düğme | Portföyü yenile | otomatik-adayı · M13 | G22 |
| web/calisma.js:1140 | form | Geçmiş veride dene | istek | G26 |
| web/calisma.js:1164 | form | Arama ifadesini Crossref’e gönder | istek | G26 |
| web/calisma.js:1169 | düğme | Kaynak notu oluştur | istek | G26 |
| web/calisma.js:1191 | düğme | Kaynak notu oluştur | istek | G26 |
| web/calisma.js:1212 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G8 |
| web/calisma.js:1258 | form | YouTube kanalını doğrula | bağlantı | G28 |
| web/calisma.js:1271 | düğme | YouTube bağlantısını kaldır | bağlantı | G28 |
| web/calisma.js:1286 | form | YouTube’a özel yükle | istek | G26 |
| web/calisma.js:1337 | form | hesabını doğrula «…» | bağlantı | G28 |
| web/calisma.js:1353 | düğme | Bağlantıyı kaldır | bağlantı | G28 |
| web/calisma.js:1376 | düğme | Tüm yayınlara dön | gezinme | G8 |
| web/calisma.js:1377 | düğme | Yönetime dön | gezinme | G8 |
| web/calisma.js:1386 | form | Gemini anahtarını kaydet ve etkinleştir | bağlantı | G28 |
| web/calisma.js:1403 | form | Ücretli anahtarı kaydet | bağlantı | G28 |
| web/calisma.js:1416 | düğme | Ücretli anahtarı kaldır | bağlantı | G28 |
| web/calisma.js:1423 | düğme | Kayıtlı Gemini anahtarını kaldır | bağlantı | G28 |
| web/calisma.js:1432 | form | X hesabını doğrula | bağlantı | G28 |
| web/calisma.js:1440 | düğme | X bağlantısını kaldır | bağlantı | G28 |
| web/calisma.js:1557 | form | Onaya gönder | karar | G30 |
| web/calisma.js:1615 | düğme | Önceki yayın kaydını aç | gezinme | G8 |
| web/calisma.js:1646 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G30 |
| web/calisma.js:1656 | düğme | Düzenle | istek | G26 |
| web/calisma.js:1661 | düğme | İşlemi yeniden sıraya al | karar | G30 |
| web/calisma.js:1668 | düğme | İptal et | vazgeç | G31 |
| web/calisma.js:1687 | düğme | Buldum | karar | G3 |
| web/calisma.js:1687 | düğme | Bulamadım | karar | G3 |
| web/calisma.js:1691 | düğme | Yeni taslağa kopyala | çıktı | G27 |
| web/calisma.js:1701 | form | Yayın bağlantısını kaydet | istek | G26 |
| web/calisma.js:1712 | düğme | Yeni taslak üretimini durdur | karar | G30 |
| web/calisma.js:1754 | form | Fırsatı kaydet | istek | G26 |
| web/calisma.js:1801 | düğme | Kartı düzenle | istek | G26 |
| web/calisma.js:1811 | düğme | Görev aç | gezinme | G8 |
| web/calisma.js:1814 | düğme | Mevcut kampanya görevini aç | gezinme | G8 |
| web/calisma.js:1815 | düğme | Arşivden çıkar / Arşivle | karar | G30 |
| web/calisma.js:1852 | form | Kampanya görevini aç | gezinme | G8 |
| web/calisma.js:1894 | form | Veriyi getir | istek | G26 |
| web/calisma.js:1911 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G30 |
| web/calisma.js:1978 | düğme | Kaydet | istek | G26 |
| web/calisma.js:1979 | düğme | Hayır | karar | G30 |
| web/calisma.js:1984 | düğme | Geri al / Tamam | vazgeç | G31 |
| web/calisma.js:1990 | düğme | Ekle | karar | G30 |
| web/calisma.js:1991 | düğme | Hayır | karar | G30 |
| web/calisma.js:1996 | düğme | Tamam | vazgeç | G31 |
| web/calisma.js:2043 | düğme | «boş» | istek | G26 |
| web/calisma.js:2063 | düğme | Yeniden dene | karar | G30 |
| web/calisma.js:2069 | düğme | Geri al | vazgeç | G31 |
| web/calisma.js:2077 | düğme | Daha az göster / Tümünü göster | gezinme | G8 |
| web/calisma.js:2112 | düğme | Sohbet olarak kalsın | vazgeç | G31 |
| web/calisma.js:2117 | düğme | Başlat | karar | G30 |
| web/calisma.js:2232 | düğme | Bağlantıyı kaldır | bağlantı | G28 |
| web/calisma.js:2234 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G28 |
| web/calisma.js:2246 | düğme | Suno briefini indir | çıktı | G27 |
| web/calisma.js:2268 | düğme | Müzik çıktısını indir | çıktı | G27 |
| web/calisma.js:2269 | düğme | Üretim durumunu kontrol et | otomatik-adayı · M13 | G22 |
| web/calisma.js:2273 | düğme | Yerel müzik kaydını kurtar | istek | G26 |
| web/calisma.js:2335 | form | Onaylı sürümü devret / Görevi aç | karar | G30 |
| web/calisma.js:2384 | düğme | Adımı aç | gezinme | G8 |
| web/calisma.js:2405 | düğme | Son başarılı dosyayı indir | çıktı | G27 |
| web/calisma.js:2409 | düğme | İşlem çıktısını indir | çıktı | G27 |
| web/calisma.js:2413 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G30 |
| web/calisma.js:2428 | düğme | Bu denemeyi onayla ve başlat | karar | G30 |
| web/calisma.js:2432 | düğme | Vazgeç | vazgeç | G31 |
| web/calisma.js:2474 | form | Kaynak ses aralığını sabitle | istek | G26 |
| web/calisma.js:2478 | düğme | Ajan iş tanımı ve kurallar | gezinme | G8 |
| web/calisma.js:2499 | düğme | Onaylı sesi indir | çıktı | G27 |
| web/calisma.js:2500 | düğme | Kampanya planı ve sonuçlar | gezinme | G8 |
| web/calisma.js:2503 | düğme | görevini aç «…» | istek | G26 |
| web/calisma.js:2515 | düğme | Devralınan dosya | çıktı | G11 |
| web/calisma.js:2530 | düğme | Paket dosyasını indir · «…» | çıktı | G27 |
| web/calisma.js:2535 | düğme | Sürüm dosyasını indir | çıktı | G27 |
| web/calisma.js:2574 | form | Sürümü onaya sun | karar | G30 |
| web/calisma.js:2581 | düğme | Bu görev için ajan çalışması başlat | karar | G30 |
| web/calisma.js:2597 | düğme | Üretim teklifi hazırla | karar | G30 |
| web/calisma.js:2601 | düğme | Sohbette çalış | gezinme | G8 |
| web/calisma.js:2610 | form | Düzeltmeye gönder | karar | G30 |
| web/calisma.js:2612 | düğme | Bu düzeltme için kural öner | karar | G30 |
| web/calisma.js:2626 | form | Bu sürümü onayla | karar | G30 |
| web/calisma.js:2628 | düğme | Bu sürümü onayla | karar | G30 |
| web/calisma.js:2634 | düğme | Yayın taslağı hazırla | karar | G30 |
| web/calisma.js:2699 | düğme | Bu ekip görevini aç | gezinme | G8 |
| web/calisma.js:2717 | düğme | «labels[action]» | istek | G26 |
| web/calisma.js:2739 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:2744 | düğme | Tüm ekip akışı | gezinme | G8 |
| web/calisma.js:2787 | form | Model bütçesini kaydet | ayar | G29 |
| web/calisma.js:2793 | düğme | Model sınırını kaldır | karar | G30 |
| web/calisma.js:2814 | düğme | Eserlere git | gezinme | G8 |
| web/calisma.js:2820 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:2831 | düğme | Yayın takviminde YouTube kanalını bağla | bağlantı | G28 |
| web/calisma.js:2835 | form | Son 28 günü sorgula ve kaydet | istek | G26 |
| web/calisma.js:2853 | düğme | Takibi durdur / Takibi yeniden aç | karar | G30 |
| web/calisma.js:2871 | düğme | Günlük takibi aç | gezinme | G8 |
| web/calisma.js:2885 | düğme | Kampanya taslağına al | istek | G26 |
| web/calisma.js:2888 | düğme | Pazarlama ajanıyla değerlendir | karar | G30 |
| web/calisma.js:2892 | düğme | Esere Pazarlama erişimi ekle | istek | G26 |
| web/calisma.js:2953 | form | Takibe ekle | istek | G26 |
| web/calisma.js:2977 | düğme | «entry.document_name» | istek | G26 |
| web/calisma.js:2981 | form | Belgeyi güncelle | istek | G26 |
| web/calisma.js:2988 | düğme | Gerçekleşti olarak işaretle | karar | G30 |
| web/calisma.js:2989 | düğme | Takibi iptal et | karar | G30 |
| web/calisma.js:3010 | form | Dönemi göster | gezinme | G8 |
| web/calisma.js:3012 | düğme | Kampanyalar | gezinme | G8 |
| web/calisma.js:3013 | düğme | Proje bütçesi ve gider kaydı | gezinme | G8 |
| web/calisma.js:3018 | düğme | CSV olarak kaydet | çıktı | G27 |
| web/calisma.js:3059 | düğme | «work.title» | istek | G26 |
| web/calisma.js:3094 | düğme | Yönetimi yenile | otomatik-adayı · M13 | G22 |
| web/calisma.js:3102 | düğme | «item.title» | istek | G26 |
| web/calisma.js:3108 | düğme | Yayın takvimine git | gezinme | G8 |
| web/calisma.js:3114 | düğme | Son 28 günü sorgula | istek | G26 |
| web/calisma.js:3151 | form | Kaynağı teslim sürümüne ekle | istek | G26 |
| web/calisma.js:3168 | form | Denetim sonucunu kaydet | istek | G26 |
| web/calisma.js:3235 | düğme | Kanıtı JSON olarak indir | sonraki · M11 | G13 |
| web/calisma.js:3242 | form | Değerlendirmeyi kaydet | istek | G26 |
| web/calisma.js:3281 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G26 |
| web/calisma.js:3321 | form | Çalıştır | karar | G30 |
| web/calisma.js:3343 | düğme | Ücretli çağrıyı onayla ve Gemini’ye gönder | karar | G24 |
| web/calisma.js:3359 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:3378 | form | Klasöre yerleştir | istek | G26 |
| web/calisma.js:3385 | düğme | İndir | çıktı | G27 |
| web/calisma.js:3397 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:3398 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/calisma.js:3416 | düğme | Araç seçeneği ekle | istek | G26 |
| web/calisma.js:3479 | düğme | Seçeneği kaldır | karar | G30 |
| web/calisma.js:3498 | form | Teklifi onaya sun | karar | G30 |
| web/calisma.js:3515 | düğme | Ajandan araç önerisi al | istek | G26 |
| web/calisma.js:3538 | düğme | Tüm teklifleri göster | gezinme | G8 |
| web/calisma.js:3619 | form | Bu seçeneği onayla | karar | G30 |
| web/calisma.js:3636 | form | Üretim sonucunu kaydet | karar | G30 |
| web/calisma.js:3654 | düğme | Teklifi iptal et | karar | G30 |
| web/calisma.js:3658 | düğme | · İndir «…» | çıktı | G27 |
| web/calisma.js:3664 | form | Yerel kaydı ve işlem bağlantısını tamamla | istek | G26 |
| web/chat-workspace.js:56 | düğme | − | istek | G26 |
| web/chat-workspace.js:67 | düğme | × | istek | G26 |
| web/chat-workspace.js:78 | düğme | «title» | istek | G26 |
| web/chat-workspace.js:98 | pencere | frame | sonraki · M17 | G2 |
| web/chat-workspace.js:198 | düğme | «action.label» | istek | G26 |
| web/chat-workspace.js:391 | düğme | Çalıştır | karar | G30 |
| web/chat-workspace.js:394 | düğme | Vazgeç | vazgeç | G31 |
| web/chat-workspace.js:425 | düğme | Kopyala | çıktı | G27 |
| web/chat-workspace.js:426 | düğme | Seslendir | çıktı | G27 |
| web/chat-workspace.js:427 | düğme | Talimata çevir | istek | G26 |
| web/chat-workspace.js:428 | düğme | Seç | istek | G26 |
| web/chat-workspace.js:484 | düğme | Derle | istek | G26 |
| web/chat-workspace.js:485 | düğme | Talimata çevir | istek | G26 |
| web/chat-workspace.js:487 | düğme | Bırak | vazgeç | G31 |
| web/cinecode-player.js:296 | düğme | 3B’yi yine dene | karar | G30 |
| web/cinecode-player.js:352 | düğme | ▶ Sesli Oynat / Duraklat | çıktı | G27 |
| web/cinecode-player.js:373 | düğme | ⏮ Başa sar | çıktı | G27 |
| web/cinecode-player.js:388 | düğme | 6 Kare Ön Kontrol Kolajı | otomatik-adayı · M11 | G23 |
| web/cinecode-player.js:413 | düğme | 🎬 Tablette Sesli Video Üret | karar | G30 |
| web/cinecode-player.js:532 | düğme | Canlı stüdyoyu kapat | gezinme | G8 |
| web/dis-servisler.js:22 | düğme | Google izinlerini genişlet (bir kez) | bağlantı | G28 |
| web/dis-servisler.js:52 | düğme | Gönder | istek | G26 |
| web/dis-servisler.js:57 | düğme | Sil | karar | G30 |
| web/dis-servisler.js:69 | form | Gmail'e taslak olarak koy | istek | G26 |
| web/dis-servisler.js:87 | form | Drive'da ara | istek | G26 |
| web/dis-servisler.js:94 | düğme | Esere al | istek | G26 |
| web/dis-servisler.js:127 | düğme | Kapat / Aç | gezinme | G8 |
| web/dis-servisler.js:134 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G28 |
| web/dis-servisler.js:152 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G28 |
| web/dis-servisler.js:160 | düğme | EVDS bağlantısını kaldır | bağlantı | G28 |
| web/dis-servisler.js:173 | form | Dağıtım paketini hazırla | istek | G26 |
| web/episode-studio.js:39 | düğme | Bu adıma geç | gezinme | G8 |
| web/episode-studio.js:43 | düğme | «lbl» | istek | G26 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G26 |
| web/episode-studio.js:144 | düğme | Tanı dosyasını indir | sonraki · M11 | G13 |
| web/episode-studio.js:148 | düğme | Seçili geçici dosyaları temizle | karar | G30 |
| web/episode-studio.js:182 | düğme | Hazırlığı başlat | karar | G30 |
| web/episode-studio.js:197 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G30 |
| web/episode-studio.js:208 | düğme | Bütün teslimleri birlikte incele | çıktı | G27 |
| web/episode-studio.js:220 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G30 |
| web/episode-studio.js:226 | düğme | Bu hazırlığı durdur | karar | G30 |
| web/episode-studio.js:270 | düğme | Bölümün yayın hedeflerini birlikte önizle | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:280 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G30 |
| web/episode-studio.js:309 | düğme | Aynı videoyu kontrol et | istek | G26 |
| web/episode-studio.js:317 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G30 |
| web/episode-studio.js:352 | düğme | Dil paketini sabitle | istek | G26 |
| web/episode-studio.js:358 | düğme | Yerel paketi indir · «…» | çıktı | G27 |
| web/episode-studio.js:405 | düğme | Parçaları ve toplam çeviri maliyetini gör | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:412 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G30 |
| web/episode-studio.js:433 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G27 |
| web/episode-studio.js:440 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G30 |
| web/episode-studio.js:448 | düğme | Seçili düzeltmenin yeni maliyetini gör | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:452 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G30 |
| web/episode-studio.js:458 | düğme | Bu çeviriyi durdur | karar | G30 |
| web/episode-studio.js:480 | düğme | Yerel tanıtım hazırlığını başlat | karar | G30 |
| web/episode-studio.js:493 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G30 |
| web/episode-studio.js:528 | düğme | Tanıtım üretimini ve toplam maliyeti gör | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:537 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G30 |
| web/episode-studio.js:540 | düğme | Toplu teslim incelemesine geç | gezinme | G8 |
| web/episode-studio.js:557 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G27 |
| web/episode-studio.js:563 | düğme | Seçili dillerde düzelt | istek | G26 |
| web/episode-studio.js:570 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G30 |
| web/episode-studio.js:588 | düğme | Gerçek tanıtım yayın hedeflerini gör | istek | G26 |
| web/episode-studio.js:593 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G30 |
| web/episode-studio.js:597 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G30 |
| web/episode-studio.js:623 | düğme | Ücretsiz %99 sınırını kaydet | ayar | G29 |
| web/episode-studio.js:644 | düğme | Devir özetini şimdi yenile | sonraki · M11 | G13 |
| web/episode-studio.js:648 | düğme | Devir özetini kopyala | sonraki · M11 | G13 |
| web/episode-studio.js:664 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G30 |
| web/episode-studio.js:675 | düğme | Onayla ve görev aç | karar | G30 |
| web/episode-studio.js:676 | düğme | Sonraya bırak | vazgeç | G31 |
| web/episode-studio.js:677 | düğme | Reddet | karar | G30 |
| web/episode-studio.js:719 | düğme | + Ek sahne / Flow klibi ekle | istek | G26 |
| web/episode-studio.js:739 | düğme | Kaldır | karar | G30 |
| web/episode-studio.js:748 | düğme | 2.5D sahne planını oluştur | istek | G26 |
| web/episode-studio.js:769 | düğme | Örnek karelerin tarzını onayla | karar | G30 |
| web/episode-studio.js:776 | düğme | 🎬 Canlı Sahne Stüdyosu & Sesli Video Üret / 🎬 Videoyu hazırla (Tablette 2.5D Sesli) | karar | G30 |
| web/episode-studio.js:783 | düğme | 2.5D HTML önizleme üret (sıfır kredi) | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:789 | düğme | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | istek | G26 |
| web/episode-studio.js:796 | düğme | Üretilen Sesli WebM Videoyu İndir | çıktı | G27 |
| web/episode-studio.js:799 | düğme | Üretilen MP4 dosyasını indir | çıktı | G27 |
| web/episode-studio.js:811 | düğme | Burada oynat (2.5D) | çıktı | G27 |
| web/episode-studio.js:817 | düğme | Önizlemeyi kapat | gezinme | G8 |
| web/episode-studio.js:819 | düğme | 2.5D HTML önizlemeyi indir | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:832 | düğme | ↑ Yukarı | istek | G26 |
| web/episode-studio.js:833 | düğme | ↓ Aşağı | istek | G26 |
| web/episode-studio.js:834 | düğme | Sahneyi sil | istek | G26 |
| web/episode-studio.js:858 | düğme | + Yeni sahne ekle | istek | G26 |
| web/episode-studio.js:862 | düğme | Sahne değişikliklerini kaydet | istek | G26 |
| web/episode-studio.js:874 | düğme | 🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G30 |
| web/episode-studio.js:893 | düğme | Seçili jüri düzeltmelerini işaretle | karar | G30 |
| web/episode-studio.js:928 | düğme | Seri oluştur ve eseri bağla | istek | G26 |
| web/episode-studio.js:945 | düğme | Ölçüm kaydı ekle | istek | G26 |
| web/episode-studio.js:961 | düğme | 🤖 Otomatik Yanıt Taslağı Üret | karar | G30 |
| web/episode-studio.js:965 | düğme | Taslağı kaydet | istek | G26 |
| web/episode-studio.js:967 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G30 |
| web/episode-studio.js:980 | düğme | Planı duraklat | karar | G30 |
| web/episode-studio.js:992 | düğme | Reklam planını önizle (harcama yapmaz) | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:996 | düğme | Sınırlı reklam planını mühürle (harcama yapmaz) | karar | G30 |
| web/episode-studio.js:1025 | düğme | Zamanlı yayını önizle (publishAt) | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:1028 | düğme | Zamanlı yayını onayla ve uygula | karar | G30 |
| web/episode-studio.js:1042 | düğme | Kapak / seri değişikliğini önizle | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:1045 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G30 |
| web/episode-studio.js:1064 | düğme | Altyazı onarımını önizle | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:1067 | düğme | Tek dil altyazı onarımını uygula | karar | G30 |
| web/episode-studio.js:1080 | düğme | Kalan ölçüm dönemlerini önizle | otomatik-adayı · M11 | G23 |
| web/episode-studio.js:1082 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G26 |
| web/finans.js:47 | düğme | Finans masası | gezinme | G8 |
| web/finans.js:49 | düğme | Tamam | vazgeç | G31 |
| web/finans.js:50 | düğme | Geri al | vazgeç | G31 |
| web/finans.js:63 | düğme | Geri çek | vazgeç | G31 |
| web/flow.js:41 | düğme | Geri al | vazgeç | G31 |
| web/flow.js:51 | düğme | Yine de yerleştir (kırpılır) | istek | G26 |
| web/flow.js:55 | düğme | Klibi çıkar | istek | G26 |
| web/flow.js:82 | düğme | İstemi kopyala | çıktı | G27 |
| web/flow.js:83 | düğme | Klibi getir | istek | G26 |
| web/flow.js:84 | düğme | Gerek yok | vazgeç | G31 |
| web/flow.js:98 | düğme | … · … · … sn | istek | G10 |
| web/flow.js:104 | düğme | Flow klibi değil | vazgeç | G31 |
| web/flow.js:116 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G31 |
| web/flow.js:122 | düğme | Tamam | vazgeç | G31 |
| web/flow.js:135 | düğme | Şimdilik değil | vazgeç | G31 |
| web/flow.js:146 | düğme | Anahtarı bağla | bağlantı | G28 |
| web/flow.js:151 | düğme | Şimdilik değil | vazgeç | G31 |
| web/flow.js:161 | düğme | Bu ay devam et | vazgeç | G31 |
| web/gel005.js:47 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | sonraki · M10 | G15 |
| web/gel005.js:71 | düğme | Eserler | sonraki · M10 | G15 |
| web/gel005.js:87 | form | Kaynaklarda ara (isteğe bağlı) | sonraki · M10 | G15 |
| web/gel005.js:105 | düğme | Bu kaynağı Atlas’a kaydet | sonraki · M10 | G15 |
| web/gel005.js:127 | form | Kaynağı kaydet | sonraki · M10 | G15 |
| web/gel005.js:148 | form | Bağımsız esin kartını oluştur | sonraki · M10 | G15 |
| web/gel005.js:184 | düğme | «label» | sonraki · M10 | G15 |
| web/gel005.js:191 | düğme | 🚀 Tasarı paketine çevir ve Meczup’la sun | sonraki · M10 | G15 |
| web/gel005.js:225 | form | Geliştirme izine not ekle | sonraki · M10 | G15 |
| web/hafiza.js:23 | düğme | Seçilenleri onaylı karar olarak yükle | karar | G30 |
| web/hafiza.js:30 | düğme | Yükleme, boş başla | vazgeç | G31 |
| web/hafiza.js:86 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G30 |
| web/hafiza.js:117 | düğme | Düzelt | karar | G30 |
| web/hafiza.js:118 | düğme | Geri al | vazgeç | G31 |
| web/hafiza.js:161 | düğme | Kapsamlı karara taşı | karar | G30 |
| web/hafiza.js:167 | düğme | Not olarak kalsın | vazgeç | G31 |
| web/hafiza.js:189 | düğme | Bağı kaldır | karar | G30 |
| web/hafiza.js:204 | düğme | Bağla | bağlantı | G28 |
| web/hafiza.js:209 | düğme | Bağlama | vazgeç | G31 |
| web/hafiza.js:222 | düğme | Seriye bağla | istek | G26 |
| web/hafiza.js:244 | düğme | Onayla | karar | G30 |
| web/hafiza.js:247 | düğme | Reddet | karar | G30 |
| web/hafiza.js:251 | düğme | Geri al | vazgeç | G31 |
| web/hafiza.js:255 | düğme | Yeniden geçerli yap | karar | G30 |
| web/hafiza.js:272 | form | Kararı onaylayıp kaydet | karar | G30 |
| web/hafiza.js:296 | düğme | Kapat | gezinme | G8 |
| web/hafiza.js:303 | form | Gündeme ekle | istek | G26 |
| web/hafiza.js:377 | düğme | «label» | istek | G26 |
| web/hafiza.js:31 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G28 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G28 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G31 |
| web/kabul.js:70 | düğme | Kabul / · «…» | sonraki · M7 | G14 |
| web/kabul.js:83 | düğme | «glyph» | sonraki · M7 | G14 |
| web/kabul.js:163 | düğme | Evet | sonraki · M7 | G14 |
| web/kabul.js:165 | düğme | Hayır | sonraki · M7 | G14 |
| web/kabul.js:167 | düğme | Atla | sonraki · M7 | G14 |
| web/kabul.js:167 | düğme | Sonra | sonraki · M7 | G14 |
| web/kabul.js:168 | düğme | Geri | sonraki · M7 | G14 |
| web/kabul.js:179 | düğme | Kabul / · Atölye izliyor «…» | sonraki · M7 | G14 |
| web/kabul.js:189 | düğme | ▾ | sonraki · M7 | G14 |
| web/kabul.js:199 | düğme | Şimdi sor | sonraki · M7 | G14 |
| web/kabul.js:217 | düğme | Kapat | sonraki · M7 | G14 |
| web/kabul.js:233 | düğme | Raporu kopyala | sonraki · M7 | G14 |
| web/kabul.js:248 | düğme | Onayla ve kopyala | sonraki · M7 | G14 |
| web/kabul.js:254 | düğme | Yeniden kopyala | sonraki · M7 | G14 |
| web/kabul.js:257 | düğme | GitHub’a gönder | sonraki · M7 | G14 |
| web/kabul.js:263 | düğme | Kapat | sonraki · M7 | G14 |
| web/kabul.js:296 | düğme | Sürdür / Başla | sonraki · M7 | G14 |
| web/kabul.js:297 | düğme | Şimdilik değil | sonraki · M7 | G14 |
| web/kabul.js:317 | düğme | Sürdür / Başla | sonraki · M7 | G14 |
| web/kabul.js:318 | düğme | Baştan başla | sonraki · M7 | G14 |
| web/kabul.js:330 | düğme | · «…» | sonraki · M7 | G14 |
| web/kabul.js:319 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/kayitlar.js:76 | düğme | «note» | istek | G26 |
| web/kayitlar.js:89 | form | Kutuya ekle | istek | G26 |
| web/kayitlar.js:95 | düğme | Listeyi metin olarak kopyala | çıktı | G27 |
| web/kayitlar.js:126 | düğme | Hata taslağı | istek | G26 |
| web/kayitlar.js:134 | düğme | GitHub’a gönder | istek | G26 |
| web/kayitlar.js:139 | düğme | Yeniden aç / Yoksay | karar | G30 |
| web/kayitlar.js:159 | düğme | Bağlantıyı kaldır | bağlantı | G28 |
| web/kayitlar.js:164 | form | Bağla | bağlantı | G28 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G27 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G27 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G31 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G26 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G8 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G8 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G30 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G27 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | otomatik-adayı · M11 | G23 |
| web/kurgu.js:68 | düğme | kanıtını JSON indir «…» | sonraki · M11 | G13 |
| web/kurgu.js:89 | düğme | ·  sn «…» | istek | G26 |
| web/kurgu.js:120 | düğme | SRT sürelerini denetle ve ilk altyazıyı önizle | otomatik-adayı · M11 | G23 |
| web/kurgu.js:143 | düğme | Bu kayıt denemesini iptal et | vazgeç | G31 |
| web/kurgu.js:147 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G26 |
| web/kurgu.js:199 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G26 |
| web/kurgu.js:210 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G30 |
| web/kurgu.js:222 | düğme | Eserdeki WebM dosyasını indir | çıktı | G27 |
| web/kurgu.js:224 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | sonraki · M11 | G13 |
| web/kurgu.js:227 | düğme | Eserin dosyalarına git | gezinme | G8 |
| web/kurgu.js:230 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G31 |
| web/kurgu.js:251 | düğme | Gerçek WebM video dosyasını indir | çıktı | G27 |
| web/kurgu.js:253 | düğme | Kaynak ve kodlama manifestini JSON indir | sonraki · M11 | G13 |
| web/kurgu.js:277 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G27 |
| web/kurgu.js:279 | düğme | Kayıt kanıtını JSON indir | sonraki · M11 | G13 |
| web/kurgu.js:339 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G30 |
| web/kurgu.js:382 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G30 |
| web/masa.js:87 | form | Dosyayı Meczup Havuzuna Bırak | istek | G26 |
| web/masa.js:120 | düğme | 🎬 «…» | istek | G26 |
| web/masa.js:127 | düğme | 🚀 «…» | istek | G26 |
| web/masa.js:140 | düğme | 🚀 Meczup Yönetsin: Uçtan Uca Başlat | karar | G30 |
| web/masa.js:151 | düğme | 💬 Meczup’la Sohbette Konuş | gezinme | G8 |
| web/masa.js:155 | düğme | 📂 Eser Merkezini Aç | gezinme | G8 |
| web/masa.js:186 | düğme | · «…» | istek | G26 |
| web/masa.js:199 | düğme | Eser ekle | istek | G26 |
| web/masa.js:200 | düğme | «work.title» | istek | G26 |
| web/masa.js:210 | düğme | Sil | karar | G30 |
| web/masa.js:211 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/meczup-dialogue.js:78 | düğme | «label» | istek | G26 |
| web/meczup-dialogue.js:119 | düğme | Başlat | karar | G30 |
| web/meczup-dialogue.js:138 | düğme | 🎙 | istek | G26 |
| web/meczup-dialogue.js:240 | düğme | ◉ «…» | istek | G26 |
| web/meczup-dialogue.js:252 | düğme | Son eser () «…» | istek | G26 |
| web/meczup-dialogue.js:257 | düğme | Bu esere geç | gezinme | G8 |
| web/meczup-dialogue.js:259 | düğme | Yeni eser / araştırma | istek | G26 |
| web/meczup-dialogue.js:260 | düğme | Serbest sohbet | vazgeç | G31 |
| web/meczup-dialogue.js:261 | düğme | Meczup seçsin | vazgeç | G31 |
| web/meczup-dialogue.js:299 | düğme | Aç | gezinme | G8 |
| web/meczup-dialogue.js:304 | düğme | Şimdilik değil | vazgeç | G31 |
| web/meczup-dialogue.js:353 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G22 |
| web/meczup-dialogue.js:434 | düğme | Bu isteğin durumunu kontrol et | sonraki · M12 | G18 |
| web/meczup-dialogue.js:498 | form | Meczup’a sohbet mesajı gönder | istek | G26 |
| web/meczup-dialogue.js:541 | düğme | Bu içeriği modele gönder | sonraki · M12 | G19 |
| web/meczup-dialogue.js:547 | düğme | Bu gönderimin durumunu kontrol et | sonraki · M12 | G18 |
| web/meczup-dialogue.js:548 | düğme | Sohbete dön | gezinme | G8 |
| web/meczup-dialogue.js:576 | düğme | Dosya ekle | istek | G26 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G26 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G26 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G8 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G30 |
| web/pazarlama.js:130 | düğme | Kampanya ekip akışını aç | gezinme | G8 |
| web/pazarlama.js:147 | düğme | Kampanya planını onayla | karar | G30 |
| web/pazarlama.js:148 | düğme | Planı reddet | karar | G30 |
| web/pazarlama.js:161 | form | Kaydı ekle | istek | G26 |
| web/pazarlama.js:165 | düğme | Kampanyayı kapat | karar | G30 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G26 |
| web/personal-studio.js:28 | düğme | İlk eseri ekle | istek | G26 |
| web/personal-studio.js:99 | form | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | istek | G26 |
| web/personal-studio.js:135 | düğme | Geri al | vazgeç | G31 |
| web/personal-studio.js:168 | düğme | İndir: «…» | çıktı | G27 |
| web/personal-studio.js:175 | düğme | İndir: «…» | çıktı | G27 |
| web/personal-studio.js:195 | düğme | ✅ Paketi Onayla (Meczup Mührü) | karar | G30 |
| web/personal-studio.js:203 | düğme | ↩ Düzeltme İste (İlgili Odaya Gönder) | karar | G30 |
| web/personal-studio.js:212 | düğme | ⬆️ Meczup’a Devret (Çok Odalı) | karar | G30 |
| web/personal-studio.js:244 | düğme | Yaratıcı DNA kuralını kaydet | ayar | G29 |
| web/personal-studio.js:248 | düğme | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | istek | G26 |
| web/personal-studio.js:345 | düğme | Gemini / Model bağlantısını kur | bağlantı | G28 |
| web/personal-studio.js:363 | form | Çalışma kapsamını gör | otomatik-adayı · M11 | G23 |
| web/personal-studio.js:381 | düğme | Bu kapsamla çalışmaya başla | istek | G26 |
| web/personal-studio.js:426 | düğme | · «…» | istek | G26 |
| web/personal-studio.js:429 | düğme | İş devri paketini indir | sonraki · M11 | G13 |
| web/personal-studio.js:433 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G26 |
| web/personal-studio.js:434 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G8 |
| web/personal-studio.js:435 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G8 |
| web/personal-studio.js:436 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G8 |
| web/personal-studio.js:437 | düğme | İzinli dış okuma araçları | gezinme | G8 |
| web/personal-studio.js:438 | düğme | Sanal portföy ve ekstre mutabakatı | gezinme | G8 |
| web/personal-studio.js:462 | düğme | «out.name» | istek | G26 |
| web/personal-studio.js:465 | düğme | Sonucu incele · teslim v «…» | çıktı | G27 |
| web/personal-studio.js:469 | düğme | Düzeltme kapsamını hazırla | otomatik-adayı · M11 | G23 |
| web/personal-studio.js:470 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G30 |
| web/personal-studio.js:477 | düğme | Geri al | vazgeç | G31 |
| web/personal-studio.js:483 | düğme | «label» | istek | G26 |
| web/personal-studio.js:500 | form | Seçtiğim kaynağı içe aktar | istek | G26 |
| web/personal-studio.js:508 | form | Seçili bülten dosyasını aktar | istek | G26 |
| web/personal-studio.js:521 | form | Bu görsel kimliği ve referansı kaydet | istek | G26 |
| web/personal-studio.js:539 | form | Sahne tarifini kaydet | istek | G26 |
| web/personal-studio.js:576 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G28 |
| web/personal-studio.js:651 | düğme | Model bağlantılarını düzenle | bağlantı | G28 |
| web/personal-studio.js:651 | düğme | Ses dökümü tarifesini kaydet | ayar | G29 |
| web/personal-studio.js:681 | düğme | · «…» | istek | G26 |
| web/personal-studio.js:694 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G28 |
| web/personal-studio.js:703 | düğme | Bu uzak erişimi iptal et | bağlantı | G28 |
| web/personal-studio.js:711 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G28 |
| web/personal-studio.js:715 | düğme | Anahtarı kopyala | çıktı | G27 |
| web/personal-studio.js:716 | düğme | Anahtarı aktardım | bağlantı | G28 |
| web/personal-studio.js:740 | düğme | Beceri önerisine çevir (Onayla) | karar | G30 |
| web/personal-studio.js:741 | düğme | Adayı reddet | karar | G30 |
| web/personal-studio.js:748 | form | İncelenmek üzere beceri öner | istek | G26 |
| web/personal-studio.js:758 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G29 |
| web/personal-studio.js:766 | form | · / ( / ) | istek | G12 |
| web/personal-studio.js:771 | düğme | Bu içeriği seçili araca gönder | istek | G26 |
| web/personal-studio.js:772 | düğme | «out.name» | istek | G26 |
| web/personal-studio.js:794 | düğme | Şablon: «…» | istek | G26 |
| web/personal-studio.js:799 | düğme | Tek dokunuşla bağlan: «…» | bağlantı | G28 |
| web/personal-studio.js:803 | form | Bu sunucunun okuma araçlarını göster | gezinme | G8 |
| web/personal-studio.js:809 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G29 |
| web/personal-studio.js:821 | form | OAuth PKCE bağlantısı oluştur | bağlantı | G28 |
| web/personal-studio.js:824 | form | OAuth girişini tamamla | bağlantı | G28 |
| web/personal-studio.js:847 | form | Başlangıç sanal bakiyesini belirle | ayar | G29 |
| web/personal-studio.js:849 | form | Bu sanal işlemi kaydet | istek | G26 |
| web/personal-studio.js:851 | form | CSV ekstreyi kayıtlarla karşılaştır | istek | G26 |
| web/project-center.js:20 | düğme | İndir · «…» | çıktı | G27 |
| web/project-center.js:32 | form | «label» | otomatik-adayı · M11 | G17 |
| web/project-center.js:56 | düğme | Meczup’la bu eseri yönet | gezinme | G8 |
| web/project-center.js:61 | düğme | ⚡ Uçtan uca zincir & onay paketi | istek | G26 |
| web/project-center.js:62 | düğme | Ekip akışı | gezinme | G8 |
| web/project-center.js:63 | düğme | Rutinler ve karar kutusu | gezinme | G8 |
| web/project-center.js:63 | düğme | Tüm eserler | gezinme | G8 |
| web/project-center.js:66 | düğme | Oda erişimini düzenle | gezinme | G8 |
| web/project-center.js:67 | düğme | Kampanyalar ve çıkarımlar | gezinme | G8 |
| web/project-center.js:68 | düğme | Üretim teklifleri | gezinme | G8 |
| web/project-center.js:68 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/project-center.js:69 | düğme | Performans | gezinme | G8 |
| web/project-center.js:69 | düğme | Muhasebe | gezinme | G8 |
| web/project-center.js:70 | düğme | Sağlayıcılar ve biçimler | gezinme | G8 |
| web/project-center.js:76 | düğme | Yeni görev / devir | gezinme | G8 |
| web/project-center.js:114 | düğme | Seçili dosyaları ekle | istek | G26 |
| web/project-center.js:120 | düğme | Yüklemeyi iptal et | vazgeç | G31 |
| web/project-center.js:155 | düğme | Oda ve ajan dosyalarını ayrıntılı aç | gezinme | G8 |
| web/project-center.js:170 | düğme | Teslim paketini kaydet | istek | G26 |
| web/project-center.js:184 | düğme | Finans ve belge denetimi | gezinme | G8 |
| web/project-center.js:195 | düğme | «label» | otomatik-adayı · M11 | G17 |
| web/project-center.js:197 | düğme | Görünümü güncelle | otomatik-adayı · M13 | G22 |
| web/project-center.js:202 | düğme | ✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat | karar | G30 |
| web/project-center.js:219 | düğme | Okuma ilerlemesini göster | otomatik-adayı · M13 | G22 |
| web/project-center.js:220 | düğme | Belge okumasını iptal et | vazgeç | G31 |
| web/project-center.js:224 | düğme | Metin geçmişini yeniden aç | otomatik-adayı · M13 | G22 |
| web/project-center.js:243 | düğme | Doğrulanmış ZIP’i geçici indirmeye aç | çıktı | G27 |
| web/project-center.js:254 | düğme | Bu WAV için 1 saatlik Döküm paylaşımını onayla | karar | G30 |
| web/project-center.js:255 | düğme | Araç, kapsam ve maliyeti önizle | otomatik-adayı · M11 | G23 |
| web/project-center.js:257 | düğme | Onaylı döküm çağrısını başlat | karar | G30 |
| web/project-center.js:258 | düğme | Yerel sonucu kurtar (yeni çağrı yapmaz) | istek | G26 |
| web/project-center.js:259 | düğme | Paylaşım kararını iptal et | vazgeç | G31 |
| web/project-center.js:260 | düğme | Bu kayıtlı sonucu yerelden kurtar | istek | G26 |
| web/project-center.js:261 | düğme | Bu paylaşım kararını iptal et | vazgeç | G31 |
| web/project-center.js:280 | düğme | Bu kaynağı şimdi tara | otomatik-adayı · M6 | G9 |
| web/project-center.js:284 | düğme | Fırsatları göreve / kampanyaya çevir | gezinme | G8 |
| web/project-center.js:287 | düğme | İlgili eseri ve kararı aç | gezinme | G8 |
| web/project-center.js:287 | düğme | Okundu | sonraki · M6 | G16 |
| web/project-center.js:287 | düğme | Bir saat ertele | sonraki · M6 | G16 |
| web/project-center.js:288 | düğme | «label» | otomatik-adayı · M11 | G17 |
| web/project-center.js:289 | düğme | Güvenli yerel kuyruğu işle / görünümü yenile | otomatik-adayı · M11 | G17 |
| web/project-center.js:297 | düğme | Yerel kullanım ölçümünü sil | istek | G26 |
| web/project-center.js:302 | düğme | Esere dön | gezinme | G8 |
| web/project-center.js:323 | düğme | Rutinler ve kaynaklar | gezinme | G8 |
| web/project-center.js:324 | düğme | Sağlayıcı durumları | gezinme | G8 |
| web/suno.js:25 | düğme | Bu ay devam et / Onayla ve üret | karar | G30 |
| web/suno.js:27 | düğme | İptal | vazgeç | G31 |
| web/suno.js:30 | düğme | «option.label» | istek | G26 |
| web/suno.js:32 | düğme | İptal | vazgeç | G31 |
| web/suno.js:37 | düğme | Sözleri kopyala | çıktı | G27 |
| web/suno.js:39 | düğme | Tarzı kopyala | çıktı | G27 |
| web/suno.js:41 | düğme | Tamam | vazgeç | G31 |
| web/suno.js:45 | düğme | Suno’yu bağla | bağlantı | G28 |
| web/suno.js:51 | düğme | Sürüm ’i indir «…» | çıktı | G27 |
| web/suno.js:56 | düğme | Şimdilik değil | vazgeç | G31 |
| web/suno.js:58 | düğme | «out.name» | istek | G26 |
| web/suno.js:59 | düğme | Geri al | vazgeç | G31 |
| web/suno.js:60 | düğme | Tamam | vazgeç | G31 |
| web/suno.js:62 | düğme | Tamam | vazgeç | G31 |
| web/suno.js:75 | düğme | «out.name» | istek | G26 |
| web/suno.js:76 | düğme | Geri al | vazgeç | G31 |
| web/suno.js:77 | düğme | Tamam | vazgeç | G31 |
| web/suno.js:99 | düğme | Bağlantıyı kaldır | bağlantı | G28 |
| web/suno.js:103 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G28 |
| web/suno.js:118 | düğme | Şimdilik değil | vazgeç | G31 |
| web/telefon-teslim.js:47 | düğme | Listeyi yenile | otomatik-adayı · M13 | G21 |
| web/telefon-teslim.js:53 | düğme | Teslim v incele «…» | çıktı | G27 |
| web/telefon-teslim.js:67 | düğme | Teslim listesine dön | gezinme | G8 |
| web/telefon-teslim.js:68 | düğme | Güncel teslimi yeniden aç | gezinme | G8 |
| web/telefon-teslim.js:113 | düğme | Dosyayı incele · «…» | çıktı | G27 |
| web/telefon-teslim.js:137 | düğme | İndir · «…» | çıktı | G27 |
| web/telefon-teslim.js:167 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G20 |
| web/telefon-teslim.js:174 | form | İncelediğim v teslimini onayla «…» | karar | G30 |
| web/telefon-teslim.js:183 | form | Bu sürüm için düzeltme iste | karar | G30 |
| web/telefon.js:38 | düğme | Geri al / Tamam | vazgeç | G31 |
| web/telefon.js:44 | düğme | Ekle | karar | G30 |
| web/telefon.js:45 | düğme | Hayır | karar | G30 |
| web/telefon.js:50 | düğme | Tamam | vazgeç | G31 |
| web/telefon.js:99 | düğme | Düzeltmeyi gönder | karar | G30 |
| web/telefon.js:122 | düğme | Onayla | karar | G30 |
| web/telefon.js:124 | düğme | Düzelt | karar | G30 |
| web/telefon.js:148 | düğme | Yeniden dene | karar | G30 |
| web/telefon.js:149 | düğme | Geri al | vazgeç | G31 |
| web/telefon.js:157 | düğme | Teslim v incele «…» | çıktı | G27 |
| web/telefon.js:170 | düğme | Onayla | karar | G30 |
| web/telefon.js:175 | düğme | İptal et | vazgeç | G31 |
| web/telefon.js:196 | düğme | Onayla | karar | G30 |
| web/telefon.js:197 | düğme | Reddet | karar | G30 |
| web/telefon.js:208 | düğme | Yanıtla | karar | G30 |
| web/telefon.js:210 | düğme | Kapat | gezinme | G8 |
| web/telefon.js:218 | düğme | Onayla ve başlat | karar | G30 |
| web/telefon.js:220 | düğme | Ertele | vazgeç | G31 |
| web/telefon.js:221 | düğme | Reddet | karar | G30 |
| web/telefon.js:229 | düğme | Onayla | karar | G30 |
| web/telefon.js:230 | düğme | Kapat | gezinme | G8 |
| web/telefon.js:238 | düğme | Onayla | karar | G30 |
| web/telefon.js:239 | düğme | Reddet | karar | G30 |
| web/telefon.js:247 | düğme | Güven ver | ayar | G29 |
| web/telefon.js:249 | düğme | Şimdilik değil | vazgeç | G31 |
| web/telefon.js:292 | düğme | Bildirimleri aç | bağlantı | G28 |
| web/yedek.js:29 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G28 |
| web/yedek.js:52 | düğme | · ZIP hazırla «…» | bağlantı | G28 |
| web/index.html:48 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G8 |
| web/index.html:49 | düğme | Model durumu… #model-status | gezinme | G8 |
| web/index.html:57 | düğme | Bağlan | bağlantı | G28 |
| web/index.html:65 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G28 |
| web/index.html:69 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G28 |
| web/index.html:72 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G28 |
| web/index.html:73 | düğme | Kapat | gezinme | G8 |
| web/index.html:81 | düğme | Meczup | gezinme | G8 |
| web/index.html:82 | düğme | Onay 0 | gezinme | G8 |
| web/index.html:86 | düğme | ☀Bugün #open-today | gezinme | G8 |
| web/index.html:102 | düğme | Görevler #open-tasks | gezinme | G8 |
| web/index.html:103 | düğme | Eserler #open-works | gezinme | G8 |
| web/index.html:104 | düğme | Meczup’un Hafızası #open-guide | gezinme | G8 |
| web/index.html:105 | düğme | Esin Atlası #open-atlas | gezinme | G8 |
| web/index.html:106 | düğme | Gelişim #open-development | sonraki · M10 | G7 |
| web/index.html:107 | düğme | Yayın takvimi #open-publication | gezinme | G8 |
| web/index.html:110 | düğme | Bir hedef üzerinde çalış #start-personal-work | istek | G26 |
| web/index.html:115 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G8 |
| web/index.html:115 | düğme | Odaya görev ver #assign-room | istek | G26 |
| web/index.html:115 | düğme | Odayla konuş #room-chat | gezinme | G8 |
| web/index.html:115 | düğme | Kampanyalar #room-marketing | gezinme | G8 |
| web/index.html:115 | düğme | Performans #room-analysis | gezinme | G8 |
| web/index.html:115 | düğme | Eser muhasebesi #room-ledger | gezinme | G8 |
| web/index.html:118 | düğme | Meczup #graph-hub | gezinme | G8 |
| web/index.html:131 | düğme | Tüm tarihler #agent-clear-date | gezinme | G8 |
| web/index.html:134 | düğme | Bu ajana görev ver #assign-agent | istek | G26 |
| web/index.html:135 | düğme | Sohbet et #agent-chat | gezinme | G8 |
| web/index.html:149 | düğme | Kaldır #clear-agent | karar | G30 |
| web/index.html:167 | düğme | Meczup’a gönder | istek | G26 |
| web/index.html:174 | düğme | ⚙Ayarlar #open-settings | gezinme | G8 |
| web/index.html:180 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G28 |
| web/index.html:193 | düğme | ZIP yedeği al #device-backup | bağlantı | G28 |
| web/index.html:194 | düğme | Sunucuyu durdur #device-stop | bağlantı | G28 |
| web/index.html:197 | düğme | Model ve platform bağlantıları #open-connections | gezinme | G8 |
| web/index.html:198 | düğme | Google raporları #open-google-reports | gezinme | G8 |
| web/index.html:199 | düğme | Yönetim ve bütçe #open-management | gezinme | G8 |
| web/index.html:200 | düğme | Haftalık plan #open-weekly | gezinme | G8 |
| web/index.html:201 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G8 |
| web/index.html:207 | düğme | Meczup’la konuş | gezinme | G8 |
| web/index.html:208 | düğme | İş Akışı | gezinme | G8 |
| web/index.html:209 | düğme | Notlar | gezinme | G8 |
| web/index.html:214 | düğme | Dosya ekle #bottom-file | istek | G26 |
| web/index.html:216 | düğme | Sohbeti aç | gezinme | G8 |
| web/index.html:217 | düğme | Yeni talimat #toggle-composer | istek | G26 |
| web/index.html:221 | düğme | Ekip akışları #open-workflows | gezinme | G8 |
| web/index.html:226 | düğme | Kaydet | istek | G26 |
| web/index.html:233 | düğme | Tümü | gezinme | G8 |
| web/index.html:233 | düğme | Onaylar | gezinme | G8 |
| web/index.html:238 | düğme | Kapat #desk-close | gezinme | G8 |
| web/index.html:54 | form | #login | bağlantı | G4 |
| web/index.html:60 | pencere | #phone-pairing | sonraki · M17 | G2 |
| web/index.html:73 | form | #? | sonraki · M17 | G5 |
| web/index.html:148 | form | #task-form | istek | G6 |
| web/index.html:213 | form | #bottom-brief | istek | G6 |
| web/index.html:224 | form | #note-form | istek | G6 |
| web/index.html:236 | pencere | #desk-dialog | sonraki · M17 | G2 |
