# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **603** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **100** öğe kalktı.

Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): M3 sonu (6db7f1d) **756** → M3b-2 **727** → M3b-3 **725** → M3b-4 **722** → M3b-5b **717** → M4 **714** → M6 **713** → M7 **712** → M8 **710** → M10 **709** → M11+M25 **707** → M13 **698** → M17-a **690** → M17-b **688** → M17-c1 **686** → M17-c2 **676** → M17-c3 **675** → M17-c4 **672** → M17-c5 **669** → M17-c6 **666** → M18-a **665** → M17-e1 **653** → M21-c **652** → L5 **651** → L19 **649** → L18 tek sanal portföy (eser içindeki iki portföy ekranı ve CSV strateji formu kalktı) **645** → L17 elle Suno briefi kalktı **644** → L17 elle dublaj metni formu kalktı **643** → L20 ana ekran **627** → L20 öteki ekranlar **610** → B6 başlangıç kararları onaysız **608** → C5 kabul üç adım, üst çubukta **605** → ADR-041 (haber başına tek paylaşım kartı) **603**.

Ekran bütçesi, sürüm başına (yol haritası 22; önceki sürümü gerekçesiz aşamaz): 0.86-test.2 **46** pencere, **94** form → 0.87-test.1 **46** pencere, **94** form → 0.87-test.2 **46** pencere, **94** form → 0.87-test.3 **46** pencere, **94** form → 0.87-test.4 **46** pencere, **94** form → 0.87-test.5 **46** pencere, **94** form → 0.87-test.6 **46** pencere, **94** form.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 158 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 142 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 65 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 107 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 49 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 17 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
| çıktı | 56 | İzle, oynat, indir, kopyala: sahibin çıktıyı kendi kullanması. Kalır. |
| sonraki | 9 | Sıradaki bir maddenin kapsamında; ne olacağı gerekçede yazılı. |
| otomatik-adayı | 0 | Otomatiğe alınmalı ama bağlı olduğu ekran sıradaki bir maddede yeniden kuruluyor; madde numarası ve ne olacağı gerekçede. |

| Sonraki madde | Sayı |
|---|---|
| M12 | 2 |
| M17 | 7 |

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
| automation-studio.js | Radar konularını kaydet | M3b-5b: ayrı kaydet düğmesi. Radar açık/kapalı ve sıklık zaten değişince kaydoluyordu; konular da alan bırakılınca (Enter) kendiliğinden kaydedilir. Bölüm artık Ayarlar → Kurallar ve kurulum'da. |
| automation-studio.js | Konuları kaydet | M3b-5b: her odanın ayrı 'Konuları kaydet' düğmesi. Açık/kapalı ve periyot zaten değişince kaydoluyordu; konular da alan bırakılınca kendiliğinden kaydedilir. |
| calisma.js | Günlük takibi aç | M3b-5b (kural 6: aynı işin iki adımı): Performans'ta 'sorgula ve kaydet' + 'Günlük takibi aç' tek adım oldu ('Bu videoyu esere bağla ve takip et'): ilk ölçüm alınır, video her gün kendiliğinden ölçülür (work_reporting.tracking_cycle). 'Takibi durdur' geri al olarak kalır. |
| calisma.js | Son 28 günü sorgula ve kaydet | M3b-5b: yerine tek adım 'Bu videoyu esere bağla ve takip et' (ilk ölçüm + günlük takip birlikte). Atölye dışında yüklenmiş bir videoyu esere bağlamanın tek yolu olduğu için tümden kaldırılmadı (gri değil, birleşti). |
| calisma.js | Son 28 günü sorgula | M3b-5b (kural 2): Yönetim'deki kanal düzeyindeki elle sorgu. Bölüm açılınca kanalın son 28 günü kendiliğinden okunur (salt okuma, 0 token); takipteki videolar zaten her gün kendiliğinden çekiliyor. |
| project-center.js | Bu WAV için 1 saatlik Döküm paylaşımını onayla | M3b-5b (kural 6: aynı işin dört adımı: paylaşım onayı + önizle + onay kutusu + başlat): tek karar 'Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı)'. Kapsam ve maliyet düğmenin üstünde yazılı; sunucudaki kilitler (paylaşım kaydı, imzalı önizleme, confirmed) aynen; paylaşım 'Paylaşım kararını iptal et' ile geri alınır. |
| project-center.js | Araç, kapsam ve maliyeti önizle | M3b-5b: döküm tek karara indi; önizleme tek dokunuşun içinde alınır ve sonuçla birlikte gösterilir (araç · model · maliyet notu). |
| project-center.js | Onaylı döküm çağrısını başlat | M3b-5b: döküm tek karara indi (yukarıdaki satır). |
| episode-studio.js | Ücretsiz %99 sınırını kaydet | M3b-5b (kural 7): genel bir ayar her eserin bölüm ekranındaydı; Ayarlar → Kurallar ve kurulum'a taşındı (calisma.js freeLimitControls). Bölüm ekranında yalnız durum kalır. |
| automation-studio.js | Yalnız … için güven | M4 (kural 6 + İ3): güven önerisi Bugün'de 'Kararını bekleyenler' altında tek dokunuşlu satır oldu (Güven ver / Hayır, uygulanınca özette Geri al). Açılır pencere (desk-dialog) kalktı; tüm platformlara genişletme Ayarlar → Kurallar ve kurulum'da kaldı. |
| automation-studio.js | Şimdilik onay bende kalsın | M4 (kural 6 + İ3): güven önerisi Bugün'de 'Kararını bekleyenler' altında tek dokunuşlu satır oldu (Güven ver / Hayır, uygulanınca özette Geri al). Açılır pencere (desk-dialog) kalktı; tüm platformlara genişletme Ayarlar → Kurallar ve kurulum'da kaldı. |
| automation-studio.js | Güven ver | M4 (kural 6): aynı güven kararı hem Bugün'de hem Ayarlar'daydı; karar Bugün'de tek dokunuş (owner_actions). Ayarlar'da durum 'kararın Bugün'de' ve tüm platformlara genişletme kaldı ('Tüm platformlar' düğmesinin adı 'Tüm platformlarda güven' oldu; pencere içindeki aynı adlı düğme kalktı). |
| automation-studio.js | Şimdilik değil | M4 (kural 6): Bugün'deki 'Hayır' ile aynı karar. |
| telefon.js | Güven ver | M4: telefonda güven önerisi de otomasyon önerisi kartında (owner_actions tek kaynak; düğme adı sunucudan: 'Güven ver'). |
| telefon.js | Şimdilik değil | M4: otomasyon önerisi kartındaki 'Hayır' ile aynı karar. |
| project-center.js | Bu kaynağı şimdi tara | M6: rutinler açıkken kaynak yarım saatte bir kendiliğinden taranıyor (atolye.research_worker → studio_automation.scan); kartta artık açık/kapalı durumu yazıyor. |
| kabul.js | Şimdilik değil | M7: yeni sürümün ilk açılışında kabul oturumu kendisi açılıyor (atolye.on_launch → acceptance_wizard.on_launch; Android ve masaüstü açılışı). Bugün'deki 'Başla / Şimdilik değil' kartı kalktı; ertelemek isteyen paneldeki Duraklat'ı kullanır (Bugün kartı yalnız duraklatılmış oturumda 'Sürdür'). |
| atolye.js | confirm | M8: onaylı kararla çelişen işte 'Bilerek devam et' window.confirm ile soruluyordu; Android kabuğu bu pencereyi göstermediği için cihazda soru hiç çıkmadan 'hayır' sayılıyordu. Yerine sayfa içi onay satırı (askInline); kabuk da onJsConfirm/onJsAlert'i yerel pencereyle karşılıyor. |
| hafiza.js | confirm | M8: başlangıç hafızasında 'Boş başla' window.confirm ile soruluyordu; Android kabuğu bu pencereyi göstermediği için cihazda soru hiç çıkmadan 'hayır' sayılıyordu. Yerine sayfa içi onay satırı (askInline); kabuk da onJsConfirm/onJsAlert'i yerel pencereyle karşılıyor. |
| masa.js | confirm | M8: çalışma notu silme window.confirm ile soruluyordu; Android kabuğu bu pencereyi göstermediği için cihazda soru hiç çıkmadan 'hayır' sayılıyordu. Yerine sayfa içi onay satırı (askInline); kabuk da onJsConfirm/onJsAlert'i yerel pencereyle karşılıyor. |
| kabul.js | confirm | M8: kabulde 'Baştan başla' window.confirm ile soruluyordu; Android kabuğu bu pencereyi göstermediği için cihazda soru hiç çıkmadan 'hayır' sayılıyordu. Yerine sayfa içi onay satırı (askInline); kabuk da onJsConfirm/onJsAlert'i yerel pencereyle karşılıyor. |
| gel005.js | Geliştirme izine not ekle | M10: eski 18 Kasım statik geliştirme listesi ve elle not formu kalktı; Gelişim ekranı canlı model öğrenme basamaklarına, S28 sahip dokunuşu karnesine, Sonraki tur kutusuna ve Hata kaydına bağlandı. |
| project-center.js | İncelenmiş kaynağı fırsata bağla | M25: fırsat bağlantısı doğrudan yararlı kaynağın üzerindeki tek dokunuşlu 'Fırsata bağla' düğmesine indirildi. |
| project-center.js | Güvenli yerel kuyruğu işle / görünümü yenile | M25: teknik kuyruk düğmesi yerine tek otomatik akış ve 'Diğer · yerel kuyruk' katmanı kullanılıyor. |
| episode-studio.js | Kalan ölçüm dönemlerini önizle | M11: iki aşamalı önizle+sürdür düğmesi tek dokunuşlu 'Kalan ölçüm dönemlerini sürdür' düğmesinde birleşti. |
| calisma.js | Sohbeti yeniden yükle | M13: oda sohbeti yüklenemeyince bağlantı gelince kendiliğinden yeniden yüklenir (olay + 5 sn yedek). |
| calisma.js | Portföyü yenile | M13: sanal portföy olayla (veritabanı değişince) kendisi yenilenir. |
| calisma.js | Üretim durumunu kontrol et | M13: bekleyen müzik üretimi kart açıkken yarım dakikada bir kendiliğinden sorulur. |
| calisma.js | Yönetimi yenile | M13: yönetim görünümü olayla yenilenir (sahip bir alana yazarken beklenir). |
| meczup-dialogue.js | Sohbeti yeniden yükle | M13: Meczup sohbeti yüklenemeyince bağlantı gelince kendiliğinden yeniden yüklenir. |
| project-center.js | Görünümü güncelle | M13: "Sıradaki işlem" ve "Durum" kartları olayla yerinde yenilenir; açık bölümler ve yazılan alanlar yerinde kalır. |
| project-center.js | Okuma ilerlemesini göster | M13: belge okuması sürerken ilerleme kendiliğinden görünür. |
| project-center.js | Metin geçmişini yeniden aç | M13: metin geçmişi bölüm açıkken olayla yerinde yenilenir. |
| telefon-teslim.js | Listeyi yenile | M13: telefondaki ekip teslimi listesi açıkken olayla kendisi yenilenir. |
| automation-studio.js | Bu ay için tek seferlik aşım onayı ver | L5 (Ö45): bütçe dolunca aşımı Meczup sohbette, Bugün'de ve telefon Onay'da sorar; sahip doğal dille cevaplar. |
| automation-studio.js | Eser başı ücretli model üst sınırı (USD) | L5 (soru 7, sahip 16 Aralık): eser başı 2 $ sınırı kalktı; yalnız aylık bütçe ve %80 barajı kalır. |
| project-center.js | Sağlayıcı durumları | L19 (Ö58): sağlayıcı durumu elle doldurulmaz; Atölye bağlantıların durumunu (bağlantı, son çağrı) Bağlantılar'da kendisi gösterir. Yerine "Dosya biçimleri". |
| project-center.js | Hesap doğrulama kaydını güncelle | L19 (Ö58): elle sağlayıcı doğrulama formu kalktı; durum kayıtlardan okunur. |
| automation-studio.js | Tarayıcıda tek tıkla bağlan | L19 (Ö41, Ö42, Ö58): bütün bağlantılar tek pencerede (Ayarlar → Bağlantılar); tek yol "Bağla". İstemci kimliği "Bağla"nın altında bir kez sorulur; odaya hesap da aynı düğmeyle. |
| personal-studio.js | Model bağlantılarını düzenle | L19 (Ö41, Ö42, Ö58): bütün bağlantılar tek pencerede (Ayarlar → Bağlantılar); tek yol "Bağla". Diğer modeller ve ses tarifesi Model satırının "elle yap"ında, ayrı pencere değil. |
| personal-studio.js | OAuth PKCE bağlantısı oluştur | L19 (Ö41, Ö42, Ö58): bütün bağlantılar tek pencerede (Ayarlar → Bağlantılar); tek yol "Bağla". MCP sunucusu Bağlantılar'da; hazır kalıplar "Bağla", adresle ekleme "elle yap"ta. |
| index.html | Bir hedef üzerinde çalış | L20 (Ö2): hedef Meczup'a yazılır; süren işleri üst çubuktaki durum düğmesi açar. |
| index.html | Ekip akışları | L20: 'İş Akışı' sekmesi Bugün'ün kopyasıydı; ekip akışı Eser merkezinden açılır. |

## Gerekçeler

- **G1** · gezinme: L20: Meczup penceresini küçültme ve alt satırdan açma; iş yapmaz.
- **G2** · istek: M17-c4: diske inmiş elle üretim sonucu kendiliğinden kaydedilir; bir işe bağlı değilse hangi işe bağlanacağı sahibin seçimidir, kapalı 'Elle seçenekler' altında kalır.
- **G3** · karar: M8: sayfa içi onay satırının (askInline) evet düğmesi; window.confirm'ün yerini aldı (Sil, Boş başla, Bilerek devam et, Baştan başla): silme, kalıcı seçim ya da onaylı kararla çelişen işi bilerek sürdürme sahibin yargısı.
- **G4** · vazgeç: M8: sayfa içi onay satırının Vazgeç düğmesi (Esc de vazgeçer).
- **G5** · sonraki · M17: Açılır pencere (İ3). Atölye araçlarının hepsi tek pencerede (desk-dialog) açılıyor; ajan balonu ve sohbet çerçevesi sürüklenen pencere. Sayfa içi panele dönecek (yeni madde M17).
- **G6** · karar: M3b-3: platform cevabı belirsiz yayında sahibin gözü (platform API'si teslimi doğrulamadı). Eski dört alanlı form (sonuç, bağlantı, not, onay kutusu) yerine iki dokunuş; dokunuş teyit, not Atölye'nin kaydı.
- **G7** · bağlantı: Cihaz kodu girişi: kimlik bilgisi sahipte.
- **G8** · sonraki · M17: Telefon eşleştirme penceresinin kapatma formu (açılır pencere, İ3).
- **G9** · istek: Sahibin talimat, sohbet ve not kutusu.
- **G10** · gezinme: Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. (Eser içindekiler M11'de sadeleşir, pencereler M17'de sayfa içine iner.)
- **G11** · istek: Flow'da üretilecek sahneyi seçme (sahibin kendi Flow üretimi).
- **G12** · çıktı: Önceki odadan devralınan dosyayı indirme. Kalır.
- **G13** · istek: Sahibin izin verdiği MCP aracını çalıştırma formu (etiket aracın adıdır).
- **G14** · çıktı: M11: Geliştirici/teknik kanıt çıktıları ana görünümden çıkıp 'Diğer' altına indi; sahibin isteyince indirdiği ya da kopyaladığı çıktı.
- **G15** · karar: M7: kabul adımında sahibin yargısı. S29'dan beri yalnız sahipte kalan adımlar (bağlantılar, tek ekran bakışı) ve gerçek işte yaşanan olaylar sorulur; M7'den beri oturum açılmadan önceki kayıtlar (eski sürümün deneme verisi) olay sayılmaz, yargı istemez.
- **G16** · karar: M7: 'Hayır' denen adımın hata taslağı dışarı gidecek; tek dokunuş sahibin onayı (D14(f)).
- **G17** · vazgeç: M7: Atla (bu adım bana uymuyor) / Sonra (liste sonunda yeniden gelir) / Kapat (bitiş paneli ya da hata taslağı): tek dokunuşla bırakma.
- **G18** · çıktı: M7: kabul raporunu ya da onaylı taslağı sahip kendisi kullanır.
- **G19** · istek: M7: yeni sürümün ilk açılışında oturum kendisi açılır (Bugün'deki 'Başla' kalktı). Sürdür yalnız sahibin duraklattığı oturum için (Bugün kartı yalnız o zaman çıkar; Yönetim'de de); Başla yalnız bu sürüm kabul edildikten sonra yeniden yürütmek, Baştan başla yarım oturumu kapatıp yenisini açmak için (onay penceresi M8'de).
- **G20** · istek: M7: izlenen adım (henüz yaşanmamış olay ya da bekleyen denetim) kendiliğinden sorulmaz; sahip isterse şimdi cevaplar — ör. kullanmayacağı bir özelliği Atla ile kapatıp kabulü bitirmek.
- **G21** · gezinme: M7: kayan panelin hapı (küçült/aç), kenar değiştir, Duraklat (erteleme: eski 'Şimdilik değil'in karşılığı), Geri ve Yönetim'deki adım listesinde adıma gitme: iş yapmaz.
- **G22** · karar: Esin Atlası fikrine onay/ret kararı verme ya da Meczup onay zincirine aktarma (sahibin yargısı).
- **G23** · vazgeç: M6: kaynak başına 'Kaynak olayı' kartları kalktı (Bugün'de ve Rutinler'de tek satır). Okundu / Bir saat ertele yalnız sahibin kendi hatırlatmasında, son başvuru uyarısında ve rutin özetinde kalır: bildirimi kapatma ya da erteleme.
- **G24** · istek: M11: Eser ve Rutinler ekranlarındaki formlar ('Diğer' altında); sahibin kendi girdiği kayıt ya da iş.
- **G25** · karar: M11: Rutinler 'Diğer · yerel kuyruk' altındaki kuyruk denetimleri (Duraklat / Devam et / İptal et / Güvenli adımı yeniden dene).
- **G26** · sonraki · M12: Sonucu belirsiz istek (çift ücret riski) için güvenli tekrar sorgusu; M12'de 'Yarım kalan' tek satıra ve 'yeniden dene'ye iner.
- **G27** · sonraki · M12: Ek dosyanın modele gönderimi için açık onay (kişisel eser ücretsiz katmana gitmez kuralı). M12'de onay kartı ne/kimden/neden gösterir.
- **G28** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G29** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G30** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G31** · istek: M11 / M3-soru (2) / M3b-4: Maliyetsiz ara önizlemeler tek dokunuşa indi; kalanlar ücretli çağrı, dış yayın ya da eser metni kapsamını gösteren önizlemeler ile yerel oynatma/kolaj kontrolleridir (Eser ekranında 'Diğer' altında).
- **G32** · karar: M3-soru (2): Yalnız ücretli çağrıda (ücretli model, ücretli oda denetimi) ya da eser bağlamı ve kitap metni giderken görünür: harcama ve eser metni sahibin yargısı. Ücretsiz katmanda (0 $) görünmez; arayüz önizlemesiz çalıştırır, sunucu onay istemez (free_tier_call).
- **G33** · istek: M3-soru (2): Oda sohbetinde yalnız sahibin kendisinin açtığı "Göndermeden önce bağlamı ayrı önizle" ayarıyla görünür (varsayılan kapalı; mesaj doğrudan gider). Sahibin istediği önizleme.
- **G34** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G35** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G36** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G37** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G38** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G39** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:412 | düğme | «yesLabel» | karar | G3 |
| web/atolye.js:414 | düğme | «noLabel» | vazgeç | G4 |
| web/atolye.js:476 | düğme | Yeni çalışmayı başlat | karar | G38 |
| web/atolye.js:540 | düğme | Ekip teslimi · «…» | istek | G34 |
| web/atolye.js:557 | düğme | Öneriyi onayla | karar | G38 |
| web/atolye.js:558 | düğme | Düzeltme iste | karar | G38 |
| web/atolye.js:560 | düğme | Kaldığı yerden dene | karar | G38 |
| web/atolye.js:886 | pencere | deskDialog | sonraki · M17 | G5 |
| web/atolye.js:890 | pencere | agentBubble | sonraki · M17 | G5 |
| web/atolye.js:1067 | düğme | «boş» | istek | G34 |
| web/atolye.js:1114 | düğme | «boş» | istek | G34 |
| web/atolye.js:1192 | düğme | «boş» | istek | G34 |
| web/atolye.js:1358 | düğme | Fırsat takibini aç | gezinme | G10 |
| web/automation-studio.js:58 | form | Kuralları kaydet | istek | G34 |
| web/automation-studio.js:114 | düğme | Ana hesap yap | bağlantı | G36 |
| web/automation-studio.js:119 | düğme | Bağlantıyı kopar | bağlantı | G36 |
| web/automation-studio.js:142 | form | Hesabı kalıcı olarak ekle | bağlantı | G36 |
| web/automation-studio.js:299 | düğme | Kaldır | karar | G38 |
| web/automation-studio.js:318 | form | Gündem kaynağı ekle | ayar | G37 |
| web/automation-studio.js:340 | düğme | Onayla ve Odada Başlat | karar | G38 |
| web/automation-studio.js:349 | düğme | Ertele | vazgeç | G39 |
| web/automation-studio.js:354 | düğme | Reddet | karar | G38 |
| web/automation-studio.js:384 | form | Takvime özel gün ekle | ayar | G37 |
| web/automation-studio.js:407 | düğme | Uzman önerisini onayla | karar | G38 |
| web/automation-studio.js:413 | düğme | Şimdilik kalsın | vazgeç | G39 |
| web/automation-studio.js:438 | düğme | Aç | gezinme | G10 |
| web/automation-studio.js:486 | düğme | Onayla ve Yanıtla | karar | G38 |
| web/automation-studio.js:492 | düğme | Kapat | gezinme | G10 |
| web/automation-studio.js:512 | form | Taslak oluştur | istek | G34 |
| web/automation-studio.js:558 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G35 |
| web/automation-studio.js:610 | düğme | Onayla ve Takvime Al | karar | G38 |
| web/automation-studio.js:619 | düğme | Düzeltme İste | karar | G38 |
| web/automation-studio.js:629 | düğme | Reddet | karar | G38 |
| web/automation-studio.js:664 | düğme | Onayla ve Odada Başlat | karar | G38 |
| web/automation-studio.js:673 | düğme | Ertele | vazgeç | G39 |
| web/automation-studio.js:681 | düğme | Reddet | karar | G38 |
| web/automation-studio.js:708 | düğme | Beceri Önerisini Onayla | karar | G38 |
| web/automation-studio.js:716 | düğme | Reddet | karar | G38 |
| web/automation-studio.js:743 | düğme | Onayla ve Yanıtla | karar | G38 |
| web/automation-studio.js:749 | düğme | Kapat | gezinme | G10 |
| web/automation-studio.js:771 | düğme | Uzman önerisini onayla | karar | G38 |
| web/automation-studio.js:777 | düğme | Şimdilik kalsın | vazgeç | G39 |
| web/automation-studio.js:824 | form | Eser ayarını elle kaydet | ayar | G37 |
| web/automation-studio.js:849 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G37 |
| web/automation-studio.js:856 | düğme | Otomatik kurala dön | ayar | G37 |
| web/automation-studio.js:872 | düğme | Dublajı kapat / Dublajı aç | ayar | G37 |
| web/automation-studio.js:873 | düğme | Varsayılana dön | ayar | G37 |
| web/automation-studio.js:903 | düğme | WAV indir | çıktı | G35 |
| web/automation-studio.js:922 | düğme | Geri al | vazgeç | G39 |
| web/automation-studio.js:960 | düğme | Tüm platformlarda güven | ayar | G37 |
| web/automation-studio.js:962 | düğme | Güveni geri çek | ayar | G37 |
| web/automation-studio.js:968 | düğme | Yeniden güven | ayar | G37 |
| web/automation-studio.js:999 | düğme | Kaldır | karar | G38 |
| web/automation-studio.js:1006 | form | Kalıp ekle | ayar | G37 |
| web/automation-studio.js:1016 | form | Eşiği kaydet | ayar | G37 |
| web/calisma.js:39 | düğme | «label» | istek | G34 |
| web/calisma.js:72 | düğme | Son eser () «…» | istek | G34 |
| web/calisma.js:78 | düğme | Başka eser · Başlat | karar | G38 |
| web/calisma.js:80 | düğme | Yeni eser / araştırma | istek | G34 |
| web/calisma.js:155 | düğme | ← «…» | gezinme | G10 |
| web/calisma.js:232 | form | Eseri güncelle / Eseri oluştur | istek | G34 |
| web/calisma.js:278 | düğme | Eseri sil | karar | G38 |
| web/calisma.js:307 | düğme | «boş» | istek | G34 |
| web/calisma.js:424 | form | Değişikliği onayla | karar | G38 |
| web/calisma.js:438 | düğme | Sohbete dön | gezinme | G10 |
| web/calisma.js:453 | form | İş tanımını onaya sun | karar | G38 |
| web/calisma.js:467 | form | Kural önerisini hazırla | istek | G34 |
| web/calisma.js:484 | düğme | Sohbete dön | gezinme | G10 |
| web/calisma.js:496 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G37 |
| web/calisma.js:515 | form | Yeni beceriyi onaya sun | karar | G38 |
| web/calisma.js:536 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G38 |
| web/calisma.js:602 | düğme | Ajan iş tanımı ve kurallar | gezinme | G10 |
| web/calisma.js:604 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G10 |
| web/calisma.js:635 | form | Kaydı onayla | karar | G38 |
| web/calisma.js:656 | düğme | Yeni hafıza kaydı | istek | G34 |
| web/calisma.js:656 | düğme | Karar olarak kaydet | istek | G34 |
| web/calisma.js:661 | düğme | Yeni sürüm kaydet | istek | G34 |
| web/calisma.js:795 | düğme | Düzeltmeyi kurala dönüştür | karar | G38 |
| web/calisma.js:797 | düğme | Yanıttan beceri taslağı çıkar | istek | G34 |
| web/calisma.js:800 | düğme | Karar olarak kaydet | istek | G34 |
| web/calisma.js:804 | düğme | Yayın taslağına al | istek | G34 |
| web/calisma.js:807 | düğme | Kampanya taslağına al | istek | G34 |
| web/calisma.js:811 | düğme | Yanıtı ajan klasörüne kaydet | istek | G34 |
| web/calisma.js:814 | form | Dosyayı kaydet | istek | G34 |
| web/calisma.js:824 | düğme | Üretim teklifine al | istek | G34 |
| web/calisma.js:827 | düğme | Yanıtı teslim için düzenle | istek | G34 |
| web/calisma.js:830 | form | Bu metni onaya sun | karar | G38 |
| web/calisma.js:866 | düğme | Gemini bağla | bağlantı | G36 |
| web/calisma.js:874 | düğme | @ «…» | istek | G34 |
| web/calisma.js:964 | form | Gönder | istek | G34 |
| web/calisma.js:984 | düğme | Çıkar | istek | G34 |
| web/calisma.js:997 | düğme | Gemini’ye gönder | istek | G33 |
| web/calisma.js:1003 | düğme | Vazgeç | vazgeç | G39 |
| web/calisma.js:1065 | form | Arama ifadesini Crossref’e gönder | istek | G34 |
| web/calisma.js:1070 | düğme | Kaynak notu oluştur | istek | G34 |
| web/calisma.js:1110 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G10 |
| web/calisma.js:1156 | form | YouTube kanalını doğrula | bağlantı | G36 |
| web/calisma.js:1169 | düğme | YouTube bağlantısını kaldır | bağlantı | G36 |
| web/calisma.js:1184 | form | YouTube’a özel yükle | istek | G34 |
| web/calisma.js:1228 | form | Ücretsiz anahtarı değiştir / Ücretsiz anahtarı kaydet | bağlantı | G36 |
| web/calisma.js:1238 | düğme | Ücretsiz anahtarı kaldır | bağlantı | G36 |
| web/calisma.js:1245 | form | Ücretli anahtarı değiştir / Ücretli anahtarı kaydet | bağlantı | G36 |
| web/calisma.js:1255 | düğme | Ücretli anahtarı kaldır | bağlantı | G36 |
| web/calisma.js:1276 | form | X hesabını doğrula | bağlantı | G36 |
| web/calisma.js:1284 | düğme | X bağlantısını kaldır | bağlantı | G36 |
| web/calisma.js:1305 | form | hesabını doğrula «…» | bağlantı | G36 |
| web/calisma.js:1321 | düğme | Bağlantıyı kaldır | bağlantı | G36 |
| web/calisma.js:1343 | düğme | ‹ | gezinme | G10 |
| web/calisma.js:1343 | düğme | › | gezinme | G10 |
| web/calisma.js:1374 | düğme | Tüm yayınlara dön | gezinme | G10 |
| web/calisma.js:1375 | düğme | Yönetime dön | gezinme | G10 |
| web/calisma.js:1480 | form | Onaya gönder | karar | G38 |
| web/calisma.js:1551 | düğme | Önceki yayın kaydını aç | gezinme | G10 |
| web/calisma.js:1570 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G38 |
| web/calisma.js:1580 | düğme | Düzenle | istek | G34 |
| web/calisma.js:1585 | düğme | İşlemi yeniden sıraya al | karar | G38 |
| web/calisma.js:1592 | düğme | Onay bekliyor / İptal et / Onayı geri al | karar | G38 |
| web/calisma.js:1612 | düğme | Buldum | karar | G6 |
| web/calisma.js:1612 | düğme | Bulamadım | karar | G6 |
| web/calisma.js:1616 | düğme | Yeni taslağa kopyala | çıktı | G35 |
| web/calisma.js:1630 | düğme | Kaydet | istek | G34 |
| web/calisma.js:1642 | düğme | Yeni taslak üretimini durdur | karar | G38 |
| web/calisma.js:1681 | form | Fırsatı kaydet | istek | G34 |
| web/calisma.js:1729 | düğme | Kartı düzenle | istek | G34 |
| web/calisma.js:1739 | düğme | Görev aç | gezinme | G10 |
| web/calisma.js:1742 | düğme | Mevcut kampanya görevini aç | gezinme | G10 |
| web/calisma.js:1743 | düğme | Arşivden çıkar / Arşivle | karar | G38 |
| web/calisma.js:1780 | form | Kampanya görevini aç | gezinme | G10 |
| web/calisma.js:1811 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G38 |
| web/calisma.js:1855 | form | Veriyi getir | istek | G34 |
| web/calisma.js:1978 | düğme | Kaydet | istek | G34 |
| web/calisma.js:1979 | düğme | Hayır | karar | G38 |
| web/calisma.js:1984 | düğme | Geri al / Tamam | vazgeç | G39 |
| web/calisma.js:1995 | düğme | Ekle | karar | G38 |
| web/calisma.js:1996 | düğme | Hayır | karar | G38 |
| web/calisma.js:2001 | düğme | Tamam | vazgeç | G39 |
| web/calisma.js:2054 | düğme | «boş» | istek | G34 |
| web/calisma.js:2081 | düğme | Yeniden dene | karar | G38 |
| web/calisma.js:2093 | düğme | Geri al | vazgeç | G39 |
| web/calisma.js:2101 | düğme | Daha az göster / Tümünü göster | gezinme | G10 |
| web/calisma.js:2248 | düğme | Uygula | karar | G38 |
| web/calisma.js:2249 | düğme | Hayır | karar | G38 |
| web/calisma.js:2269 | düğme | Sohbet olarak kalsın | vazgeç | G39 |
| web/calisma.js:2274 | düğme | Başlat | karar | G38 |
| web/calisma.js:2399 | düğme | Bağlantıyı kaldır | bağlantı | G36 |
| web/calisma.js:2401 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G36 |
| web/calisma.js:2424 | düğme | Müzik çıktısını indir | çıktı | G35 |
| web/calisma.js:2512 | form | Onaylı sürümü devret / Görevi aç | karar | G38 |
| web/calisma.js:2561 | düğme | Adımı aç | gezinme | G10 |
| web/calisma.js:2582 | düğme | Son başarılı dosyayı indir | çıktı | G35 |
| web/calisma.js:2586 | düğme | İşlem çıktısını indir | çıktı | G35 |
| web/calisma.js:2590 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G38 |
| web/calisma.js:2605 | düğme | Bu denemeyi onayla ve başlat | karar | G38 |
| web/calisma.js:2609 | düğme | Vazgeç | vazgeç | G39 |
| web/calisma.js:2644 | form | Kaynak ses aralığını sabitle | istek | G34 |
| web/calisma.js:2650 | düğme | Ajan iş tanımı ve kurallar | gezinme | G10 |
| web/calisma.js:2668 | düğme | Onaylı sesi indir | çıktı | G35 |
| web/calisma.js:2669 | düğme | Kampanya planı ve sonuçlar | gezinme | G10 |
| web/calisma.js:2672 | düğme | görevini aç «…» | istek | G34 |
| web/calisma.js:2684 | düğme | Devralınan dosya | çıktı | G12 |
| web/calisma.js:2698 | düğme | Paket dosyasını indir · «…» | çıktı | G35 |
| web/calisma.js:2703 | düğme | Sürüm dosyasını indir | çıktı | G35 |
| web/calisma.js:2742 | form | Sürümü onaya sun | karar | G38 |
| web/calisma.js:2750 | düğme | Ajan çalışmasını başlat | karar | G38 |
| web/calisma.js:2779 | düğme | Üretim teklifi hazırla | karar | G38 |
| web/calisma.js:2783 | düğme | Sohbette çalış | gezinme | G10 |
| web/calisma.js:2792 | form | Düzeltmeye gönder | karar | G38 |
| web/calisma.js:2794 | düğme | Bu düzeltme için kural öner | karar | G38 |
| web/calisma.js:2808 | form | Bu sürümü onayla | karar | G38 |
| web/calisma.js:2810 | düğme | Bu sürümü onayla | karar | G38 |
| web/calisma.js:2816 | düğme | Yayın taslağı hazırla | karar | G38 |
| web/calisma.js:2881 | düğme | Bu ekip görevini aç | gezinme | G10 |
| web/calisma.js:2899 | düğme | «labels[action]» | istek | G34 |
| web/calisma.js:2921 | düğme | Esere dön | gezinme | G10 |
| web/calisma.js:2926 | düğme | Tüm ekip akışı | gezinme | G10 |
| web/calisma.js:2959 | düğme | Bu sınırı kaldır | karar | G38 |
| web/calisma.js:2978 | düğme | Eserlere git | gezinme | G10 |
| web/calisma.js:2984 | düğme | Esere dön | gezinme | G10 |
| web/calisma.js:2995 | düğme | YouTube’u bağla | bağlantı | G36 |
| web/calisma.js:3001 | form | Bu videoyu esere bağla ve takip et | istek | G34 |
| web/calisma.js:3023 | düğme | Takibi durdur / Takibi yeniden aç | karar | G38 |
| web/calisma.js:3047 | düğme | Kampanya taslağına al | istek | G34 |
| web/calisma.js:3050 | düğme | Pazarlama ajanıyla değerlendir | karar | G38 |
| web/calisma.js:3115 | form | Takibe ekle | istek | G34 |
| web/calisma.js:3139 | düğme | «entry.document_name» | istek | G34 |
| web/calisma.js:3143 | form | Belgeyi güncelle | istek | G34 |
| web/calisma.js:3150 | düğme | Gerçekleşti olarak işaretle | karar | G38 |
| web/calisma.js:3151 | düğme | Takibi iptal et | karar | G38 |
| web/calisma.js:3172 | form | Dönemi göster | gezinme | G10 |
| web/calisma.js:3174 | düğme | Kampanyalar | gezinme | G10 |
| web/calisma.js:3175 | düğme | Proje bütçesi ve gider kaydı | gezinme | G10 |
| web/calisma.js:3180 | düğme | CSV olarak kaydet | çıktı | G35 |
| web/calisma.js:3222 | düğme | «work.title» | istek | G34 |
| web/calisma.js:3260 | düğme | «item.title» | istek | G34 |
| web/calisma.js:3310 | düğme | Dosya biçimleri | gezinme | G10 |
| web/calisma.js:3340 | form | Kaynağı teslim sürümüne ekle | istek | G34 |
| web/calisma.js:3357 | form | Denetim sonucunu kaydet | istek | G34 |
| web/calisma.js:3427 | düğme | Ölçüm kaydını indir | çıktı | G35 |
| web/calisma.js:3435 | form | Değerlendirmeyi kaydet | istek | G34 |
| web/calisma.js:3474 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G34 |
| web/calisma.js:3518 | form | Çalıştır | karar | G38 |
| web/calisma.js:3540 | düğme | Ücretli çağrıyı onayla ve Gemini’ye gönder | karar | G32 |
| web/calisma.js:3556 | düğme | Esere dön | gezinme | G10 |
| web/calisma.js:3575 | form | Klasöre yerleştir | istek | G34 |
| web/calisma.js:3583 | düğme | İndir | çıktı | G35 |
| web/calisma.js:3595 | düğme | Esere dön | gezinme | G10 |
| web/calisma.js:3596 | düğme | Oda ve ajan dosyaları | gezinme | G10 |
| web/calisma.js:3614 | düğme | Araç seçeneği ekle | istek | G34 |
| web/calisma.js:3677 | düğme | Seçeneği kaldır | karar | G38 |
| web/calisma.js:3696 | form | Teklifi onaya sun | karar | G38 |
| web/calisma.js:3713 | düğme | Ajandan araç önerisi al | istek | G34 |
| web/calisma.js:3746 | düğme | Tüm teklifleri göster | gezinme | G10 |
| web/calisma.js:3827 | form | Bu seçeneği onayla | karar | G38 |
| web/calisma.js:3844 | form | Üretim sonucunu kaydet | karar | G38 |
| web/calisma.js:3861 | düğme | Teklifi iptal et | karar | G38 |
| web/calisma.js:3865 | düğme | · İndir «…» | çıktı | G35 |
| web/calisma.js:3873 | form | Sonucu seçilen işe bağla | istek | G2 |
| web/chat-workspace.js:54 | düğme | − | istek | G34 |
| web/chat-workspace.js:60 | düğme | × | istek | G34 |
| web/chat-workspace.js:85 | pencere | frame | sonraki · M17 | G5 |
| web/chat-workspace.js:170 | düğme | «action.label» | istek | G34 |
| web/chat-workspace.js:372 | düğme | Çalıştır | karar | G38 |
| web/chat-workspace.js:375 | düğme | Vazgeç | vazgeç | G39 |
| web/chat-workspace.js:406 | düğme | Kopyala | çıktı | G35 |
| web/chat-workspace.js:407 | düğme | Seslendir | çıktı | G35 |
| web/chat-workspace.js:408 | düğme | Talimata çevir | istek | G34 |
| web/chat-workspace.js:409 | düğme | Seç | istek | G34 |
| web/chat-workspace.js:469 | düğme | Derle | istek | G34 |
| web/chat-workspace.js:470 | düğme | Talimata çevir | istek | G34 |
| web/chat-workspace.js:472 | düğme | Bırak | vazgeç | G39 |
| web/cinecode-player.js:301 | düğme | 3B’yi yine dene | karar | G38 |
| web/cinecode-player.js:357 | düğme | Sesli Oynat / Duraklat | çıktı | G35 |
| web/cinecode-player.js:378 | düğme | ⏮ Başa sar | çıktı | G35 |
| web/cinecode-player.js:549 | düğme | Tablette Sesli Video Üret | karar | G38 |
| web/cinecode-player.js:551 | düğme | Canlı stüdyoyu kapat | gezinme | G10 |
| web/dis-servisler.js:17 | düğme | «label» | istek | G34 |
| web/dis-servisler.js:124 | düğme | Bağlantıyı kaldır | bağlantı | G36 |
| web/dis-servisler.js:128 | düğme | Bağla · «…» | istek | G34 |
| web/dis-servisler.js:136 | form | Bağla | bağlantı | G36 |
| web/dis-servisler.js:190 | düğme | Gönder | istek | G34 |
| web/dis-servisler.js:195 | düğme | Sil | karar | G38 |
| web/dis-servisler.js:207 | form | Gmail'e taslak olarak koy | istek | G34 |
| web/dis-servisler.js:225 | form | Drive'da ara | istek | G34 |
| web/dis-servisler.js:232 | düğme | Esere al | istek | G34 |
| web/dis-servisler.js:265 | düğme | Kapat / Aç | gezinme | G10 |
| web/dis-servisler.js:271 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G36 |
| web/dis-servisler.js:290 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G36 |
| web/dis-servisler.js:298 | düğme | EVDS bağlantısını kaldır | bağlantı | G36 |
| web/dis-servisler.js:311 | form | Dağıtım paketini hazırla | istek | G34 |
| web/episode-studio.js:44 | düğme | Bu adıma geç | gezinme | G10 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G34 |
| web/episode-studio.js:145 | düğme | Tanı dosyasını indir | çıktı | G14 |
| web/episode-studio.js:150 | düğme | Seçili geçici dosyaları temizle | karar | G38 |
| web/episode-studio.js:184 | düğme | Hazırlığı başlat | karar | G38 |
| web/episode-studio.js:199 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G38 |
| web/episode-studio.js:210 | düğme | Bütün teslimleri birlikte incele | çıktı | G35 |
| web/episode-studio.js:222 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G38 |
| web/episode-studio.js:228 | düğme | Bu hazırlığı durdur | karar | G38 |
| web/episode-studio.js:283 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G38 |
| web/episode-studio.js:314 | düğme | Aynı videoyu kontrol et | istek | G34 |
| web/episode-studio.js:322 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G38 |
| web/episode-studio.js:360 | düğme | Yerel paketi indir · «…» | çıktı | G35 |
| web/episode-studio.js:415 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G38 |
| web/episode-studio.js:436 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G35 |
| web/episode-studio.js:443 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G38 |
| web/episode-studio.js:456 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G38 |
| web/episode-studio.js:462 | düğme | Bu çeviriyi durdur | karar | G38 |
| web/episode-studio.js:484 | düğme | Yerel tanıtım hazırlığını başlat | karar | G38 |
| web/episode-studio.js:497 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G38 |
| web/episode-studio.js:542 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G38 |
| web/episode-studio.js:545 | düğme | Toplu teslim incelemesine geç | gezinme | G10 |
| web/episode-studio.js:563 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G35 |
| web/episode-studio.js:569 | düğme | Seçili dillerde düzelt | istek | G34 |
| web/episode-studio.js:576 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G38 |
| web/episode-studio.js:600 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G38 |
| web/episode-studio.js:604 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G38 |
| web/episode-studio.js:617 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G38 |
| web/episode-studio.js:628 | düğme | Onayla ve görev aç | karar | G38 |
| web/episode-studio.js:629 | düğme | Sonraya bırak | vazgeç | G39 |
| web/episode-studio.js:630 | düğme | Reddet | karar | G38 |
| web/episode-studio.js:674 | düğme | + Ek sahne / Flow klibi ekle | istek | G34 |
| web/episode-studio.js:694 | düğme | Kaldır | karar | G38 |
| web/episode-studio.js:703 | düğme | 2.5D sahne planını oluştur | istek | G34 |
| web/episode-studio.js:724 | düğme | Örnek karelerin tarzını onayla | karar | G38 |
| web/episode-studio.js:731 | düğme | Canlı Sahne Stüdyosu & Sesli Video Üret / Videoyu hazırla (Tablette 2.5D Sesli) | karar | G38 |
| web/episode-studio.js:748 | düğme | Videoyu indir | çıktı | G35 |
| web/episode-studio.js:751 | düğme | Üretilen MP4 dosyasını indir | çıktı | G35 |
| web/episode-studio.js:763 | düğme | Burada oynat (2.5D) | çıktı | G35 |
| web/episode-studio.js:769 | düğme | Önizlemeyi kapat | gezinme | G10 |
| web/episode-studio.js:771 | düğme | 2.5D HTML önizlemeyi indir | çıktı | G35 |
| web/episode-studio.js:784 | düğme | ↑ Yukarı | istek | G34 |
| web/episode-studio.js:785 | düğme | ↓ Aşağı | istek | G34 |
| web/episode-studio.js:786 | düğme | Sahneyi sil | istek | G34 |
| web/episode-studio.js:810 | düğme | + Yeni sahne ekle | istek | G34 |
| web/episode-studio.js:814 | düğme | Sahne değişikliklerini kaydet | istek | G34 |
| web/episode-studio.js:826 | düğme | Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G38 |
| web/episode-studio.js:845 | düğme | Seçili düzeltmeleri uygula | karar | G38 |
| web/episode-studio.js:880 | düğme | Seri oluştur ve eseri bağla | istek | G34 |
| web/episode-studio.js:907 | düğme | Otomatik Yanıt Taslağı Üret | karar | G38 |
| web/episode-studio.js:911 | düğme | Taslağı kaydet | istek | G34 |
| web/episode-studio.js:913 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G38 |
| web/episode-studio.js:926 | düğme | Planı duraklat | karar | G38 |
| web/episode-studio.js:943 | düğme | Reklam planını kaydet (harcama yapmaz) | istek | G34 |
| web/episode-studio.js:977 | düğme | Zamanlı yayını onayla ve uygula | karar | G38 |
| web/episode-studio.js:996 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G38 |
| web/episode-studio.js:1020 | düğme | Tek dil altyazı onarımını uygula | karar | G38 |
| web/episode-studio.js:1034 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G34 |
| web/finans.js:50 | düğme | Raporu oku | gezinme | G10 |
| web/finans.js:51 | düğme | Tamam | vazgeç | G39 |
| web/finans.js:52 | düğme | Geri al | vazgeç | G39 |
| web/finans.js:66 | düğme | Geri çek | vazgeç | G39 |
| web/finans.js:104 | düğme | Finans masası | gezinme | G10 |
| web/finans.js:177 | form | Geçmişte dene | istek | G34 |
| web/flow.js:68 | düğme | Geri al | vazgeç | G39 |
| web/flow.js:78 | düğme | Yine de yerleştir (kırpılır) | istek | G34 |
| web/flow.js:82 | düğme | Klibi çıkar | istek | G34 |
| web/flow.js:111 | düğme | İstemi kopyala | çıktı | G35 |
| web/flow.js:116 | düğme | Klibi getir | istek | G34 |
| web/flow.js:117 | düğme | Gerek yok | vazgeç | G39 |
| web/flow.js:131 | düğme | … · … · … sn | istek | G11 |
| web/flow.js:137 | düğme | Flow klibi değil | vazgeç | G39 |
| web/flow.js:149 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G39 |
| web/flow.js:155 | düğme | Tamam | vazgeç | G39 |
| web/flow.js:168 | düğme | Şimdilik değil | vazgeç | G39 |
| web/flow.js:179 | düğme | Anahtarı bağla | bağlantı | G36 |
| web/flow.js:184 | düğme | Şimdilik değil | vazgeç | G39 |
| web/flow.js:194 | düğme | Bu ay devam et | vazgeç | G39 |
| web/gel005.js:30 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | ayar | G37 |
| web/gel005.js:107 | form | Kaynaklarda ara (isteğe bağlı) | istek | G34 |
| web/gel005.js:125 | düğme | Bu kaynağı Atlas’a kaydet | istek | G34 |
| web/gel005.js:147 | form | Kaynağı kaydet | istek | G34 |
| web/gel005.js:168 | form | Bağımsız esin kartını oluştur | istek | G34 |
| web/gel005.js:204 | düğme | «label» | karar | G22 |
| web/gel005.js:211 | düğme | Tasarı Odası’na iş olarak ver | karar | G22 |
| web/hafiza.js:52 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G38 |
| web/hafiza.js:83 | düğme | Düzelt | karar | G38 |
| web/hafiza.js:84 | düğme | Geri al | vazgeç | G39 |
| web/hafiza.js:127 | düğme | Kapsamlı karara taşı | karar | G38 |
| web/hafiza.js:133 | düğme | Not olarak kalsın | vazgeç | G39 |
| web/hafiza.js:155 | düğme | Bağı kaldır | karar | G38 |
| web/hafiza.js:170 | düğme | Bağla | bağlantı | G36 |
| web/hafiza.js:175 | düğme | Bağlama | vazgeç | G39 |
| web/hafiza.js:189 | düğme | Seriye bağla | istek | G34 |
| web/hafiza.js:211 | düğme | Onayla | karar | G38 |
| web/hafiza.js:214 | düğme | Reddet | karar | G38 |
| web/hafiza.js:218 | düğme | Geri al | vazgeç | G39 |
| web/hafiza.js:222 | düğme | Yeniden geçerli yap | karar | G38 |
| web/hafiza.js:239 | form | Kararı onaylayıp kaydet | karar | G38 |
| web/hafiza.js:263 | düğme | Kapat | gezinme | G10 |
| web/hafiza.js:270 | form | Gündeme ekle | istek | G34 |
| web/hafiza.js:363 | düğme | Hafıza önerisi bekliyor · «…» | istek | G34 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G36 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G36 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G39 |
| web/kabul.js:116 | düğme | «boş» | gezinme | G21 |
| web/kabul.js:140 | düğme | «label» | gezinme | G21 |
| web/kabul.js:219 | düğme | Evet | karar | G15 |
| web/kabul.js:221 | düğme | Hayır | karar | G15 |
| web/kabul.js:223 | düğme | Atla | vazgeç | G17 |
| web/kabul.js:223 | düğme | Sonra | vazgeç | G17 |
| web/kabul.js:224 | düğme | Geri | gezinme | G21 |
| web/kabul.js:251 | düğme | Kapat | vazgeç | G17 |
| web/kabul.js:267 | düğme | Raporu kopyala | çıktı | G18 |
| web/kabul.js:282 | düğme | Onayla ve kopyala | karar | G16 |
| web/kabul.js:288 | düğme | Yeniden kopyala | çıktı | G18 |
| web/kabul.js:291 | düğme | GitHub’a gönder | karar | G16 |
| web/kabul.js:297 | düğme | Kapat | vazgeç | G17 |
| web/kabul.js:326 | düğme | Sürdür | istek | G19 |
| web/kabul.js:346 | düğme | Sürdür / Başla | istek | G19 |
| web/kabul.js:348 | düğme | Baştan başla | istek | G19 |
| web/kabul.js:363 | düğme | · «…» | gezinme | G21 |
| web/kayitlar.js:96 | düğme | «note» | istek | G34 |
| web/kayitlar.js:112 | form | Kutuya ekle | istek | G34 |
| web/kayitlar.js:121 | düğme | Listeyi metin olarak kopyala | çıktı | G35 |
| web/kayitlar.js:173 | düğme | GitHub’a gönder | istek | G34 |
| web/kayitlar.js:178 | düğme | Yeniden aç / Yoksay | karar | G38 |
| web/kayitlar.js:199 | düğme | Bağlantıyı kaldır | bağlantı | G36 |
| web/kayitlar.js:204 | form | Bağla | bağlantı | G36 |
| web/kendi-kurgu.js:62 | düğme | Klibi izle | çıktı | G35 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G35 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G35 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G39 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G34 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G10 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G10 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G38 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G35 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | istek | G31 |
| web/kurgu.js:69 | düğme | kanıtını JSON indir «…» | çıktı | G14 |
| web/kurgu.js:91 | düğme | ·  sn «…» | istek | G34 |
| web/kurgu.js:149 | düğme | Bu kayıt denemesini iptal et | vazgeç | G39 |
| web/kurgu.js:153 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G34 |
| web/kurgu.js:205 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G34 |
| web/kurgu.js:216 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G38 |
| web/kurgu.js:228 | düğme | Eserdeki WebM dosyasını indir | çıktı | G35 |
| web/kurgu.js:230 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | çıktı | G14 |
| web/kurgu.js:233 | düğme | Eserin dosyalarına git | gezinme | G10 |
| web/kurgu.js:236 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G39 |
| web/kurgu.js:257 | düğme | Gerçek WebM video dosyasını indir | çıktı | G35 |
| web/kurgu.js:259 | düğme | Kaynak ve kodlama manifestini JSON indir | çıktı | G14 |
| web/kurgu.js:282 | düğme | Kayıt kanıtını JSON indir | çıktı | G14 |
| web/kurgu.js:287 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G35 |
| web/kurgu.js:347 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G38 |
| web/kurgu.js:390 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G38 |
| web/masa.js:57 | pencere | chatBox | sonraki · M17 | G5 |
| web/masa.js:108 | düğme | Sil | karar | G38 |
| web/meczup-dialogue.js:117 | düğme | «label» | istek | G34 |
| web/meczup-dialogue.js:156 | düğme | Başlat | karar | G38 |
| web/meczup-dialogue.js:188 | düğme | Sesle söyle | istek | G34 |
| web/meczup-dialogue.js:308 | düğme | ◉ «…» | istek | G34 |
| web/meczup-dialogue.js:320 | düğme | Son eser () «…» | istek | G34 |
| web/meczup-dialogue.js:325 | düğme | Bu esere geç | gezinme | G10 |
| web/meczup-dialogue.js:327 | düğme | Yeni eser / araştırma | istek | G34 |
| web/meczup-dialogue.js:328 | düğme | Serbest sohbet | vazgeç | G39 |
| web/meczup-dialogue.js:329 | düğme | Meczup seçsin | vazgeç | G39 |
| web/meczup-dialogue.js:367 | düğme | Aç | gezinme | G10 |
| web/meczup-dialogue.js:372 | düğme | Şimdilik değil | vazgeç | G39 |
| web/meczup-dialogue.js:550 | düğme | Yeniden dene | karar | G38 |
| web/meczup-dialogue.js:553 | düğme | Bırak | vazgeç | G39 |
| web/meczup-dialogue.js:648 | form | Meczup’a sohbet mesajı gönder | istek | G34 |
| web/meczup-dialogue.js:704 | düğme | Bu içeriği modele gönder | sonraki · M12 | G27 |
| web/meczup-dialogue.js:711 | düğme | Sohbete dön | gezinme | G10 |
| web/meczup-dialogue.js:765 | düğme | Dosya ekle | istek | G34 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G34 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G34 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G10 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G38 |
| web/pazarlama.js:131 | düğme | Kampanya ekip akışını aç | gezinme | G10 |
| web/pazarlama.js:150 | düğme | Kampanya planını onayla | karar | G38 |
| web/pazarlama.js:151 | düğme | Planı reddet | karar | G38 |
| web/pazarlama.js:163 | form | Kaydı ekle | istek | G34 |
| web/pazarlama.js:167 | düğme | Kampanyayı kapat | karar | G38 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G34 |
| web/personal-studio.js:30 | düğme | İlk eseri ekle | istek | G34 |
| web/personal-studio.js:83 | düğme | Geri al | vazgeç | G39 |
| web/personal-studio.js:114 | düğme | İndir: «…» | çıktı | G35 |
| web/personal-studio.js:121 | düğme | İndir: «…» | çıktı | G35 |
| web/personal-studio.js:135 | düğme | Onayla | karar | G38 |
| web/personal-studio.js:147 | düğme | Düzeltme iste | karar | G38 |
| web/personal-studio.js:182 | düğme | Üslubu kaydet | ayar | G37 |
| web/personal-studio.js:186 | düğme | Eserin hikâyesini derle | istek | G34 |
| web/personal-studio.js:281 | düğme | Gemini / Model bağlantısını kur | bağlantı | G36 |
| web/personal-studio.js:299 | form | Çalışma kapsamını gör | istek | G31 |
| web/personal-studio.js:314 | düğme | Bu kapsamla çalışmaya başla | istek | G34 |
| web/personal-studio.js:359 | düğme | · «…» | istek | G34 |
| web/personal-studio.js:362 | düğme | İş devri paketini indir | çıktı | G14 |
| web/personal-studio.js:365 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G34 |
| web/personal-studio.js:366 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G10 |
| web/personal-studio.js:367 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G10 |
| web/personal-studio.js:368 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G10 |
| web/personal-studio.js:369 | düğme | İzinli dış okuma araçları | gezinme | G10 |
| web/personal-studio.js:394 | düğme | «out.name» | istek | G34 |
| web/personal-studio.js:397 | düğme | Sonucu incele · teslim v «…» | çıktı | G35 |
| web/personal-studio.js:401 | düğme | Düzeltme kapsamını hazırla | istek | G31 |
| web/personal-studio.js:402 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G38 |
| web/personal-studio.js:409 | düğme | Geri al | vazgeç | G39 |
| web/personal-studio.js:415 | düğme | «label» | istek | G34 |
| web/personal-studio.js:432 | form | Seçtiğim kaynağı içe aktar | istek | G34 |
| web/personal-studio.js:440 | form | Seçili bülten dosyasını aktar | istek | G34 |
| web/personal-studio.js:453 | form | Bu görsel kimliği ve referansı kaydet | istek | G34 |
| web/personal-studio.js:471 | form | Sahne tarifini kaydet | istek | G34 |
| web/personal-studio.js:509 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G36 |
| web/personal-studio.js:571 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G36 |
| web/personal-studio.js:580 | düğme | Bu uzak erişimi iptal et | bağlantı | G36 |
| web/personal-studio.js:588 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G36 |
| web/personal-studio.js:592 | düğme | Anahtarı kopyala | çıktı | G35 |
| web/personal-studio.js:593 | düğme | Anahtarı aktardım | bağlantı | G36 |
| web/personal-studio.js:617 | düğme | Beceri önerisine çevir (Onayla) | karar | G38 |
| web/personal-studio.js:618 | düğme | Adayı reddet | karar | G38 |
| web/personal-studio.js:625 | form | İncelenmek üzere beceri öner | istek | G34 |
| web/personal-studio.js:635 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G37 |
| web/personal-studio.js:643 | form | · / ( / ) | istek | G13 |
| web/personal-studio.js:648 | düğme | Bu içeriği seçili araca gönder | istek | G34 |
| web/personal-studio.js:649 | düğme | «out.name» | istek | G34 |
| web/personal-studio.js:675 | form | Bu sunucunun okuma araçlarını göster | gezinme | G10 |
| web/personal-studio.js:681 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G37 |
| web/personal-studio.js:693 | form | İzin sayfasını hazırla | bağlantı | G36 |
| web/personal-studio.js:696 | form | Girişi tamamla | bağlantı | G36 |
| web/project-center.js:43 | düğme | İndir · «…» | çıktı | G35 |
| web/project-center.js:55 | form | «label» | istek | G24 |
| web/project-center.js:79 | düğme | Meczup’la bu eseri yönet | gezinme | G10 |
| web/project-center.js:94 | düğme | Onay bekliyor / Sonucu incele / İşi aç | karar | G38 |
| web/project-center.js:137 | düğme | Yüklemeyi iptal et | vazgeç | G39 |
| web/project-center.js:165 | düğme | Ekip akışı | gezinme | G10 |
| web/project-center.js:166 | düğme | Oda erişimini düzenle | gezinme | G10 |
| web/project-center.js:167 | düğme | Üretim teklifleri | gezinme | G10 |
| web/project-center.js:168 | düğme | Oda ve ajan dosyaları | gezinme | G10 |
| web/project-center.js:214 | düğme | Teslim paketini kaydet | istek | G34 |
| web/project-center.js:230 | düğme | Finans ve belge denetimi | gezinme | G10 |
| web/project-center.js:256 | düğme | Belge okumasını iptal et | vazgeç | G39 |
| web/project-center.js:289 | düğme | Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı) | karar | G38 |
| web/project-center.js:295 | düğme | Paylaşım kararını iptal et | vazgeç | G39 |
| web/project-center.js:298 | düğme | Bu paylaşım kararını iptal et | vazgeç | G39 |
| web/project-center.js:336 | düğme | Fırsata bağla | karar | G38 |
| web/project-center.js:350 | düğme | İlgili eseri ve kararı aç | gezinme | G10 |
| web/project-center.js:350 | düğme | Okundu | vazgeç | G23 |
| web/project-center.js:350 | düğme | Bir saat ertele | vazgeç | G23 |
| web/project-center.js:354 | düğme | «label» | karar | G25 |
| web/project-center.js:366 | düğme | Yerel kullanım ölçümünü sil | istek | G34 |
| web/project-center.js:371 | düğme | Esere dön | gezinme | G10 |
| web/project-center.js:392 | düğme | Rutinler | gezinme | G10 |
| web/suno.js:26 | düğme | Bu ay devam et / Onayla ve üret | karar | G38 |
| web/suno.js:28 | düğme | İptal | vazgeç | G39 |
| web/suno.js:31 | düğme | «option.label» | istek | G34 |
| web/suno.js:33 | düğme | İptal | vazgeç | G39 |
| web/suno.js:38 | düğme | Sözleri kopyala | çıktı | G35 |
| web/suno.js:40 | düğme | Tarzı kopyala | çıktı | G35 |
| web/suno.js:42 | düğme | Tamam | vazgeç | G39 |
| web/suno.js:46 | düğme | Suno’yu bağla | bağlantı | G36 |
| web/suno.js:52 | düğme | Sürüm ’i indir «…» | çıktı | G35 |
| web/suno.js:57 | düğme | Şimdilik değil | vazgeç | G39 |
| web/suno.js:59 | düğme | «out.name» | istek | G34 |
| web/suno.js:60 | düğme | Geri al | vazgeç | G39 |
| web/suno.js:61 | düğme | Tamam | vazgeç | G39 |
| web/suno.js:63 | düğme | Tamam | vazgeç | G39 |
| web/suno.js:77 | düğme | «out.name» | istek | G34 |
| web/suno.js:78 | düğme | Geri al | vazgeç | G39 |
| web/suno.js:79 | düğme | Tamam | vazgeç | G39 |
| web/suno.js:101 | düğme | Bağlantıyı kaldır | bağlantı | G36 |
| web/suno.js:105 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G36 |
| web/suno.js:115 | düğme | Şimdilik değil | vazgeç | G39 |
| web/telefon-teslim.js:54 | düğme | Teslim v incele «…» | çıktı | G35 |
| web/telefon-teslim.js:68 | düğme | Teslim listesine dön | gezinme | G10 |
| web/telefon-teslim.js:69 | düğme | Güncel teslimi yeniden aç | gezinme | G10 |
| web/telefon-teslim.js:114 | düğme | Dosyayı incele · «…» | çıktı | G35 |
| web/telefon-teslim.js:138 | düğme | İndir · «…» | çıktı | G35 |
| web/telefon-teslim.js:168 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G28 |
| web/telefon-teslim.js:175 | form | İncelediğim v teslimini onayla «…» | karar | G38 |
| web/telefon-teslim.js:184 | form | Bu sürüm için düzeltme iste | karar | G38 |
| web/telefon.js:39 | düğme | Geri al / Tamam | vazgeç | G39 |
| web/telefon.js:45 | düğme | Ekle | karar | G38 |
| web/telefon.js:46 | düğme | Hayır | karar | G38 |
| web/telefon.js:51 | düğme | Tamam | vazgeç | G39 |
| web/telefon.js:109 | düğme | Düzeltmeyi gönder | karar | G38 |
| web/telefon.js:132 | düğme | Onayla | karar | G38 |
| web/telefon.js:134 | düğme | Düzelt | karar | G38 |
| web/telefon.js:170 | düğme | Yeniden dene | karar | G38 |
| web/telefon.js:171 | düğme | Geri al | vazgeç | G39 |
| web/telefon.js:179 | düğme | Teslim v incele «…» | çıktı | G35 |
| web/telefon.js:192 | düğme | Onayla | karar | G38 |
| web/telefon.js:198 | düğme | İptal et | vazgeç | G39 |
| web/telefon.js:223 | düğme | Onayla | karar | G38 |
| web/telefon.js:224 | düğme | Reddet | karar | G38 |
| web/telefon.js:235 | düğme | Yanıtla | karar | G38 |
| web/telefon.js:237 | düğme | Kapat | gezinme | G10 |
| web/telefon.js:245 | düğme | Onayla ve başlat | karar | G38 |
| web/telefon.js:247 | düğme | Ertele | vazgeç | G39 |
| web/telefon.js:248 | düğme | Reddet | karar | G38 |
| web/telefon.js:256 | düğme | Onayla | karar | G38 |
| web/telefon.js:257 | düğme | Kapat | gezinme | G10 |
| web/telefon.js:265 | düğme | Onayla | karar | G38 |
| web/telefon.js:266 | düğme | Reddet | karar | G38 |
| web/telefon.js:274 | düğme | Uygula | karar | G38 |
| web/telefon.js:276 | düğme | Hayır | karar | G38 |
| web/telefon.js:319 | düğme | Bildirimleri aç | bağlantı | G36 |
| web/yedek.js:36 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G36 |
| web/yedek.js:67 | düğme | · Buraya geri yükle / · Şifreli dosya olarak indir | çıktı | G35 |
| web/index.html:52 | düğme | Görevler #open-tasks | gezinme | G10 |
| web/index.html:53 | düğme | Eserler #open-works | gezinme | G10 |
| web/index.html:54 | düğme | Meczup’un Hafızası #open-guide | gezinme | G10 |
| web/index.html:55 | düğme | Esin Atlası #open-atlas | gezinme | G10 |
| web/index.html:56 | düğme | Gelişim #open-development | gezinme | G10 |
| web/index.html:57 | düğme | Yayın takvimi #open-publication | gezinme | G10 |
| web/index.html:58 | düğme | Haftalık plan #open-weekly | gezinme | G10 |
| web/index.html:59 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G10 |
| web/index.html:60 | düğme | Google raporları #open-google-reports | gezinme | G10 |
| web/index.html:63 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G10 |
| web/index.html:64 | düğme | Model durumu… #model-status | gezinme | G10 |
| web/index.html:72 | düğme | Bağlan | bağlantı | G36 |
| web/index.html:80 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G36 |
| web/index.html:84 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G36 |
| web/index.html:87 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G36 |
| web/index.html:88 | düğme | Kapat | gezinme | G10 |
| web/index.html:96 | düğme | Meczup | gezinme | G10 |
| web/index.html:97 | düğme | Onay 0 | gezinme | G10 |
| web/index.html:101 | düğme | Bugün #open-today | gezinme | G10 |
| web/index.html:117 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G10 |
| web/index.html:117 | düğme | Odayla konuş #room-chat | gezinme | G10 |
| web/index.html:117 | düğme | Kampanyalar #room-marketing | gezinme | G10 |
| web/index.html:117 | düğme | Performans #room-analysis | gezinme | G10 |
| web/index.html:117 | düğme | Eser muhasebesi #room-ledger | gezinme | G10 |
| web/index.html:122 | düğme | Meczup #graph-hub | gezinme | G10 |
| web/index.html:136 | düğme | Sohbet et · iş ver #agent-chat | gezinme | G10 |
| web/index.html:152 | düğme | Meczup’la konuş | gezinme | G10 |
| web/index.html:153 | düğme | Notlar | gezinme | G10 |
| web/index.html:154 | düğme | − #meczup-close | gezinme | G1 |
| web/index.html:156 | düğme | MeczupSohbeti aç #meczup-peek | gezinme | G1 |
| web/index.html:161 | düğme | Kaydet | istek | G34 |
| web/index.html:167 | düğme | Ayarlar #open-settings | gezinme | G10 |
| web/index.html:171 | düğme | Bağlantılar #open-connections | gezinme | G10 |
| web/index.html:175 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G36 |
| web/index.html:178 | düğme | Kurallar ve kurulum #open-setup | gezinme | G10 |
| web/index.html:199 | düğme | ZIP yedeği al #device-backup | bağlantı | G36 |
| web/index.html:200 | düğme | Sunucuyu durdur #device-stop | bağlantı | G36 |
| web/index.html:203 | düğme | Yönetim #open-management | gezinme | G10 |
| web/index.html:209 | düğme | Tümü | gezinme | G10 |
| web/index.html:209 | düğme | Onaylar | gezinme | G10 |
| web/index.html:215 | düğme | Kapat #desk-close | gezinme | G10 |
| web/index.html:69 | form | #login | bağlantı | G7 |
| web/index.html:75 | pencere | #phone-pairing | sonraki · M17 | G5 |
| web/index.html:88 | form | #? | sonraki · M17 | G8 |
| web/index.html:159 | form | #note-form | istek | G9 |
| web/index.html:213 | pencere | #desk-dialog | sonraki · M17 | G5 |
