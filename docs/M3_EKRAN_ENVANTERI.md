# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **649** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **98** öğe kalktı.

Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): M3 sonu (6db7f1d) **756** → M3b-2 **727** → M3b-3 **725** → M3b-4 **722** → M3b-5b **717** → M4 **714** → M6 **713** → M7 **712** → M8 **710** → M10 **709** → M11+M25 **707** → M13 **698** → M17-a **690** → M17-b **688** → M17-c1 **686** → M17-c2 **676** → M17-c3 **675** → M17-c4 **672** → M17-c5 **669** → M17-c6 **666** → M18-a **665** → M17-e1 **653** → M21-c **652** → L5 **651** → L19 **649**.

Ekran bütçesi, sürüm başına (yol haritası 22; önceki sürümü gerekçesiz aşamaz): 0.86-test.2 **47** pencere, **106** form.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 163 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 161 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 67 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 119 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 51 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 21 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
| çıktı | 59 | İzle, oynat, indir, kopyala: sahibin çıktıyı kendi kullanması. Kalır. |
| sonraki | 8 | Sıradaki bir maddenin kapsamında; ne olacağı gerekçede yazılı. |
| otomatik-adayı | 0 | Otomatiğe alınmalı ama bağlı olduğu ekran sıradaki bir maddede yeniden kuruluyor; madde numarası ve ne olacağı gerekçede. |

| Sonraki madde | Sayı |
|---|---|
| M12 | 2 |
| M17 | 6 |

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

## Gerekçeler

- **G1** · istek: M17-c4: diske inmiş elle üretim sonucu kendiliğinden kaydedilir; bir işe bağlı değilse hangi işe bağlanacağı sahibin seçimidir, kapalı 'Elle seçenekler' altında kalır.
- **G2** · karar: M8: sayfa içi onay satırının (askInline) evet düğmesi; window.confirm'ün yerini aldı (Sil, Boş başla, Bilerek devam et, Baştan başla): silme, kalıcı seçim ya da onaylı kararla çelişen işi bilerek sürdürme sahibin yargısı.
- **G3** · vazgeç: M8: sayfa içi onay satırının Vazgeç düğmesi (Esc de vazgeçer).
- **G4** · sonraki · M17: Açılır pencere (İ3). Atölye araçlarının hepsi tek pencerede (desk-dialog) açılıyor; ajan balonu ve sohbet çerçevesi sürüklenen pencere. Sayfa içi panele dönecek (yeni madde M17).
- **G5** · karar: M3b-3: platform cevabı belirsiz yayında sahibin gözü (platform API'si teslimi doğrulamadı). Eski dört alanlı form (sonuç, bağlantı, not, onay kutusu) yerine iki dokunuş; dokunuş teyit, not Atölye'nin kaydı.
- **G6** · bağlantı: Cihaz kodu girişi: kimlik bilgisi sahipte.
- **G7** · sonraki · M17: Telefon eşleştirme penceresinin kapatma formu (açılır pencere, İ3).
- **G8** · istek: Sahibin talimat, sohbet ve not kutusu.
- **G9** · gezinme: Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. (Eser içindekiler M11'de sadeleşir, pencereler M17'de sayfa içine iner.)
- **G10** · istek: Flow'da üretilecek sahneyi seçme (sahibin kendi Flow üretimi).
- **G11** · çıktı: Önceki odadan devralınan dosyayı indirme. Kalır.
- **G12** · istek: Sahibin izin verdiği MCP aracını çalıştırma formu (etiket aracın adıdır).
- **G13** · çıktı: M11: Geliştirici/teknik kanıt çıktıları ana görünümden çıkıp 'Diğer' altına indi; sahibin isteyince indirdiği ya da kopyaladığı çıktı.
- **G14** · karar: M7: kabul adımında sahibin yargısı. S29'dan beri yalnız sahipte kalan adımlar (bağlantılar, tek ekran bakışı) ve gerçek işte yaşanan olaylar sorulur; M7'den beri oturum açılmadan önceki kayıtlar (eski sürümün deneme verisi) olay sayılmaz, yargı istemez.
- **G15** · karar: M7: 'Hayır' denen adımın hata taslağı dışarı gidecek; tek dokunuş sahibin onayı (D14(f)).
- **G16** · vazgeç: M7: Atla (bu adım bana uymuyor) / Sonra (liste sonunda yeniden gelir) / Kapat (bitiş paneli ya da hata taslağı): tek dokunuşla bırakma.
- **G17** · çıktı: M7: kabul raporunu ya da onaylı taslağı sahip kendisi kullanır.
- **G18** · istek: M7: yeni sürümün ilk açılışında oturum kendisi açılır (Bugün'deki 'Başla' kalktı). Sürdür yalnız sahibin duraklattığı oturum için (Bugün kartı yalnız o zaman çıkar; Yönetim'de de); Başla yalnız bu sürüm kabul edildikten sonra yeniden yürütmek, Baştan başla yarım oturumu kapatıp yenisini açmak için (onay penceresi M8'de).
- **G19** · istek: M7: izlenen adım (henüz yaşanmamış olay ya da bekleyen denetim) kendiliğinden sorulmaz; sahip isterse şimdi cevaplar — ör. kullanmayacağı bir özelliği Atla ile kapatıp kabulü bitirmek.
- **G20** · gezinme: M7: kayan panelin hapı (küçült/aç), kenar değiştir, Duraklat (erteleme: eski 'Şimdilik değil'in karşılığı), Geri ve Yönetim'deki adım listesinde adıma gitme: iş yapmaz.
- **G21** · karar: Esin Atlası fikrine onay/ret kararı verme ya da Meczup onay zincirine aktarma (sahibin yargısı).
- **G22** · vazgeç: M6: kaynak başına 'Kaynak olayı' kartları kalktı (Bugün'de ve Rutinler'de tek satır). Okundu / Bir saat ertele yalnız sahibin kendi hatırlatmasında, son başvuru uyarısında ve rutin özetinde kalır: bildirimi kapatma ya da erteleme.
- **G23** · istek: M11: Eser ve Rutinler ekranlarındaki formlar ('Diğer' altında); sahibin kendi girdiği kayıt ya da iş.
- **G24** · karar: M11: Rutinler 'Diğer · yerel kuyruk' altındaki kuyruk denetimleri (Duraklat / Devam et / İptal et / Güvenli adımı yeniden dene).
- **G25** · sonraki · M12: Sonucu belirsiz istek (çift ücret riski) için güvenli tekrar sorgusu; M12'de 'Yarım kalan' tek satıra ve 'yeniden dene'ye iner.
- **G26** · sonraki · M12: Ek dosyanın modele gönderimi için açık onay (kişisel eser ücretsiz katmana gitmez kuralı). M12'de onay kartı ne/kimden/neden gösterir.
- **G27** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G28** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G29** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G30** · istek: M11 / M3-soru (2) / M3b-4: Maliyetsiz ara önizlemeler tek dokunuşa indi; kalanlar ücretli çağrı, dış yayın ya da eser metni kapsamını gösteren önizlemeler ile yerel oynatma/kolaj kontrolleridir (Eser ekranında 'Diğer' altında).
- **G31** · karar: M3-soru (2): Yalnız ücretli çağrıda (ücretli model, ücretli oda denetimi) ya da eser bağlamı ve kitap metni giderken görünür: harcama ve eser metni sahibin yargısı. Ücretsiz katmanda (0 $) görünmez; arayüz önizlemesiz çalıştırır, sunucu onay istemez (free_tier_call).
- **G32** · istek: M3-soru (2): Oda sohbetinde yalnız sahibin kendisinin açtığı "Göndermeden önce bağlamı ayrı önizle" ayarıyla görünür (varsayılan kapalı; mesaj doğrudan gider). Sahibin istediği önizleme.
- **G33** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G34** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G35** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G36** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G37** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G38** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:351 | düğme | «yesLabel» | karar | G2 |
| web/atolye.js:353 | düğme | «noLabel» | vazgeç | G3 |
| web/atolye.js:415 | düğme | Yeni çalışmayı başlat | karar | G37 |
| web/atolye.js:479 | düğme | Ekip teslimi · «…» | istek | G33 |
| web/atolye.js:496 | düğme | Öneriyi onayla | karar | G37 |
| web/atolye.js:497 | düğme | Düzeltme iste | karar | G37 |
| web/atolye.js:499 | düğme | Kaldığı yerden dene | karar | G37 |
| web/atolye.js:807 | pencere | deskDialog | sonraki · M17 | G4 |
| web/atolye.js:811 | pencere | agentBubble | sonraki · M17 | G4 |
| web/atolye.js:958 | düğme | «boş» | istek | G33 |
| web/atolye.js:1002 | düğme | «boş» | istek | G33 |
| web/atolye.js:1084 | düğme | «boş» | istek | G33 |
| web/atolye.js:1213 | düğme | Fırsat takibini aç | gezinme | G9 |
| web/automation-studio.js:67 | form | Otomasyon kurallarını kaydet | ayar | G36 |
| web/automation-studio.js:108 | form | Uzak telefon adresini kaydet | bağlantı | G35 |
| web/automation-studio.js:116 | düğme | Telefon eşleştirme ve QR ekranını aç | bağlantı | G35 |
| web/automation-studio.js:165 | düğme | Ana hesap yap | bağlantı | G35 |
| web/automation-studio.js:170 | düğme | Bağlantıyı kopar | bağlantı | G35 |
| web/automation-studio.js:193 | form | Hesabı kalıcı olarak ekle | bağlantı | G35 |
| web/automation-studio.js:430 | düğme | Kaldır | karar | G37 |
| web/automation-studio.js:449 | form | Gündem kaynağı ekle | ayar | G36 |
| web/automation-studio.js:471 | düğme | ✅ Onayla ve Odada Başlat | karar | G37 |
| web/automation-studio.js:480 | düğme | ⏸ Ertele | vazgeç | G38 |
| web/automation-studio.js:485 | düğme | ✕ Reddet | karar | G37 |
| web/automation-studio.js:510 | form | Takvime özel gün ekle | ayar | G36 |
| web/automation-studio.js:533 | düğme | Uzman önerisini onayla | karar | G37 |
| web/automation-studio.js:539 | düğme | Şimdilik kalsın | vazgeç | G38 |
| web/automation-studio.js:583 | düğme | Reels MP4 indir / 9:16 Kartı indir | çıktı | G34 |
| web/automation-studio.js:589 | düğme | ✅ Onayla ve Takvime Al | karar | G37 |
| web/automation-studio.js:599 | düğme | ✕ Reddet | karar | G37 |
| web/automation-studio.js:637 | düğme | Onayla ve Yanıtla | karar | G37 |
| web/automation-studio.js:643 | düğme | Kapat | gezinme | G9 |
| web/automation-studio.js:663 | form | Taslak oluştur | istek | G33 |
| web/automation-studio.js:722 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G34 |
| web/automation-studio.js:737 | düğme | ✅ Onayla ve Takvime Al | karar | G37 |
| web/automation-studio.js:746 | düğme | ↩ Düzeltme İste | karar | G37 |
| web/automation-studio.js:758 | düğme | ✕ Reddet | karar | G37 |
| web/automation-studio.js:793 | düğme | ✅ Onayla ve Odada Başlat | karar | G37 |
| web/automation-studio.js:802 | düğme | ⏸ Ertele | vazgeç | G38 |
| web/automation-studio.js:810 | düğme | ✕ Reddet | karar | G37 |
| web/automation-studio.js:837 | düğme | ✅ Beceri Önerisini Onayla | karar | G37 |
| web/automation-studio.js:845 | düğme | ✕ Reddet | karar | G37 |
| web/automation-studio.js:872 | düğme | ✅ Onayla ve Yanıtla | karar | G37 |
| web/automation-studio.js:878 | düğme | Kapat | gezinme | G9 |
| web/automation-studio.js:900 | düğme | ✅ Uzman önerisini onayla | karar | G37 |
| web/automation-studio.js:906 | düğme | Şimdilik kalsın | vazgeç | G38 |
| web/automation-studio.js:950 | form | Eser ayarını elle kaydet | ayar | G36 |
| web/automation-studio.js:975 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G36 |
| web/automation-studio.js:982 | düğme | Otomatik kurala dön | ayar | G36 |
| web/automation-studio.js:998 | düğme | Dublajı kapat / Dublajı aç | ayar | G36 |
| web/automation-studio.js:999 | düğme | Varsayılana dön | ayar | G36 |
| web/automation-studio.js:1010 | form | Global dublaj ses kaydı üret (WAV) | karar | G37 |
| web/automation-studio.js:1028 | düğme | WAV indir | çıktı | G34 |
| web/automation-studio.js:1047 | düğme | Geri al | vazgeç | G38 |
| web/automation-studio.js:1085 | düğme | Tüm platformlarda güven | ayar | G36 |
| web/automation-studio.js:1087 | düğme | Güveni geri çek | ayar | G36 |
| web/automation-studio.js:1093 | düğme | Yeniden güven | ayar | G36 |
| web/automation-studio.js:1124 | düğme | Kaldır | karar | G37 |
| web/automation-studio.js:1131 | form | Kalıp ekle | ayar | G36 |
| web/automation-studio.js:1141 | form | Eşiği kaydet | ayar | G36 |
| web/calisma.js:39 | düğme | «label» | istek | G33 |
| web/calisma.js:72 | düğme | Son eser () «…» | istek | G33 |
| web/calisma.js:78 | düğme | Başka eser · Başlat | karar | G37 |
| web/calisma.js:80 | düğme | Yeni eser / araştırma | istek | G33 |
| web/calisma.js:152 | düğme | ← «…» | gezinme | G9 |
| web/calisma.js:229 | form | Eseri güncelle / Eseri oluştur | istek | G33 |
| web/calisma.js:275 | düğme | Eseri sil | karar | G37 |
| web/calisma.js:305 | düğme | «boş» | istek | G33 |
| web/calisma.js:425 | form | Değişikliği onayla | karar | G37 |
| web/calisma.js:439 | düğme | Sohbete dön | gezinme | G9 |
| web/calisma.js:454 | form | İş tanımını onaya sun | karar | G37 |
| web/calisma.js:468 | form | Kural önerisini hazırla | istek | G33 |
| web/calisma.js:485 | düğme | Sohbete dön | gezinme | G9 |
| web/calisma.js:497 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G36 |
| web/calisma.js:516 | form | Yeni beceriyi onaya sun | karar | G37 |
| web/calisma.js:537 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G37 |
| web/calisma.js:604 | düğme | Ajan iş tanımı ve kurallar | gezinme | G9 |
| web/calisma.js:606 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G9 |
| web/calisma.js:637 | form | Kaydı onayla | karar | G37 |
| web/calisma.js:658 | düğme | Yeni hafıza kaydı | istek | G33 |
| web/calisma.js:658 | düğme | Karar olarak kaydet | istek | G33 |
| web/calisma.js:663 | düğme | Yeni sürüm kaydet | istek | G33 |
| web/calisma.js:797 | düğme | Düzeltmeyi kurala dönüştür | karar | G37 |
| web/calisma.js:799 | düğme | Yanıttan beceri taslağı çıkar | istek | G33 |
| web/calisma.js:802 | düğme | Karar olarak kaydet | istek | G33 |
| web/calisma.js:806 | düğme | Yayın taslağına al | istek | G33 |
| web/calisma.js:809 | düğme | Kampanya taslağına al | istek | G33 |
| web/calisma.js:813 | düğme | Yanıtı ajan klasörüne kaydet | istek | G33 |
| web/calisma.js:816 | form | Dosyayı kaydet | istek | G33 |
| web/calisma.js:826 | düğme | Üretim teklifine al | istek | G33 |
| web/calisma.js:829 | düğme | Yanıtı teslim için düzenle | istek | G33 |
| web/calisma.js:832 | form | Bu metni onaya sun | karar | G37 |
| web/calisma.js:867 | düğme | «boş» | istek | G33 |
| web/calisma.js:872 | düğme | Gemini bağla | bağlantı | G35 |
| web/calisma.js:880 | düğme | @ «…» | istek | G33 |
| web/calisma.js:970 | form | Gönder | istek | G33 |
| web/calisma.js:990 | düğme | Çıkar | istek | G33 |
| web/calisma.js:1003 | düğme | Gemini’ye gönder | istek | G32 |
| web/calisma.js:1009 | düğme | Vazgeç | vazgeç | G38 |
| web/calisma.js:1103 | form | Sanal işlemi kaydet | istek | G33 |
| web/calisma.js:1139 | form | Geçmiş veride dene | istek | G33 |
| web/calisma.js:1163 | form | Arama ifadesini Crossref’e gönder | istek | G33 |
| web/calisma.js:1168 | düğme | Kaynak notu oluştur | istek | G33 |
| web/calisma.js:1208 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G9 |
| web/calisma.js:1254 | form | YouTube kanalını doğrula | bağlantı | G35 |
| web/calisma.js:1267 | düğme | YouTube bağlantısını kaldır | bağlantı | G35 |
| web/calisma.js:1282 | form | YouTube’a özel yükle | istek | G33 |
| web/calisma.js:1326 | form | Ücretsiz anahtarı değiştir / Ücretsiz anahtarı kaydet | bağlantı | G35 |
| web/calisma.js:1336 | düğme | Ücretsiz anahtarı kaldır | bağlantı | G35 |
| web/calisma.js:1343 | form | Ücretli anahtarı değiştir / Ücretli anahtarı kaydet | bağlantı | G35 |
| web/calisma.js:1353 | düğme | Ücretli anahtarı kaldır | bağlantı | G35 |
| web/calisma.js:1374 | form | X hesabını doğrula | bağlantı | G35 |
| web/calisma.js:1382 | düğme | X bağlantısını kaldır | bağlantı | G35 |
| web/calisma.js:1403 | form | hesabını doğrula «…» | bağlantı | G35 |
| web/calisma.js:1419 | düğme | Bağlantıyı kaldır | bağlantı | G35 |
| web/calisma.js:1442 | düğme | Tüm yayınlara dön | gezinme | G9 |
| web/calisma.js:1443 | düğme | Yönetime dön | gezinme | G9 |
| web/calisma.js:1547 | form | Onaya gönder | karar | G37 |
| web/calisma.js:1605 | düğme | Önceki yayın kaydını aç | gezinme | G9 |
| web/calisma.js:1636 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G37 |
| web/calisma.js:1646 | düğme | Düzenle | istek | G33 |
| web/calisma.js:1651 | düğme | İşlemi yeniden sıraya al | karar | G37 |
| web/calisma.js:1658 | düğme | İptal et | vazgeç | G38 |
| web/calisma.js:1677 | düğme | Buldum | karar | G5 |
| web/calisma.js:1677 | düğme | Bulamadım | karar | G5 |
| web/calisma.js:1681 | düğme | Yeni taslağa kopyala | çıktı | G34 |
| web/calisma.js:1691 | form | Yayın bağlantısını kaydet | istek | G33 |
| web/calisma.js:1703 | düğme | Yeni taslak üretimini durdur | karar | G37 |
| web/calisma.js:1742 | form | Fırsatı kaydet | istek | G33 |
| web/calisma.js:1790 | düğme | Kartı düzenle | istek | G33 |
| web/calisma.js:1800 | düğme | Görev aç | gezinme | G9 |
| web/calisma.js:1803 | düğme | Mevcut kampanya görevini aç | gezinme | G9 |
| web/calisma.js:1804 | düğme | Arşivden çıkar / Arşivle | karar | G37 |
| web/calisma.js:1841 | form | Kampanya görevini aç | gezinme | G9 |
| web/calisma.js:1872 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G37 |
| web/calisma.js:1916 | form | Veriyi getir | istek | G33 |
| web/calisma.js:2036 | düğme | Kaydet | istek | G33 |
| web/calisma.js:2037 | düğme | Hayır | karar | G37 |
| web/calisma.js:2042 | düğme | Geri al / Tamam | vazgeç | G38 |
| web/calisma.js:2053 | düğme | Ekle | karar | G37 |
| web/calisma.js:2054 | düğme | Hayır | karar | G37 |
| web/calisma.js:2059 | düğme | Tamam | vazgeç | G38 |
| web/calisma.js:2112 | düğme | «boş» | istek | G33 |
| web/calisma.js:2139 | düğme | Yeniden dene | karar | G37 |
| web/calisma.js:2151 | düğme | Geri al | vazgeç | G38 |
| web/calisma.js:2159 | düğme | Daha az göster / Tümünü göster | gezinme | G9 |
| web/calisma.js:2290 | düğme | Uygula | karar | G37 |
| web/calisma.js:2291 | düğme | Hayır | karar | G37 |
| web/calisma.js:2311 | düğme | Sohbet olarak kalsın | vazgeç | G38 |
| web/calisma.js:2316 | düğme | Başlat | karar | G37 |
| web/calisma.js:2437 | düğme | Bağlantıyı kaldır | bağlantı | G35 |
| web/calisma.js:2439 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G35 |
| web/calisma.js:2451 | düğme | Suno briefini indir | çıktı | G34 |
| web/calisma.js:2473 | düğme | Müzik çıktısını indir | çıktı | G34 |
| web/calisma.js:2561 | form | Onaylı sürümü devret / Görevi aç | karar | G37 |
| web/calisma.js:2610 | düğme | Adımı aç | gezinme | G9 |
| web/calisma.js:2631 | düğme | Son başarılı dosyayı indir | çıktı | G34 |
| web/calisma.js:2635 | düğme | İşlem çıktısını indir | çıktı | G34 |
| web/calisma.js:2639 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G37 |
| web/calisma.js:2654 | düğme | Bu denemeyi onayla ve başlat | karar | G37 |
| web/calisma.js:2658 | düğme | Vazgeç | vazgeç | G38 |
| web/calisma.js:2700 | form | Kaynak ses aralığını sabitle | istek | G33 |
| web/calisma.js:2706 | düğme | Ajan iş tanımı ve kurallar | gezinme | G9 |
| web/calisma.js:2727 | düğme | Onaylı sesi indir | çıktı | G34 |
| web/calisma.js:2728 | düğme | Kampanya planı ve sonuçlar | gezinme | G9 |
| web/calisma.js:2731 | düğme | görevini aç «…» | istek | G33 |
| web/calisma.js:2743 | düğme | Devralınan dosya | çıktı | G11 |
| web/calisma.js:2758 | düğme | Paket dosyasını indir · «…» | çıktı | G34 |
| web/calisma.js:2763 | düğme | Sürüm dosyasını indir | çıktı | G34 |
| web/calisma.js:2802 | form | Sürümü onaya sun | karar | G37 |
| web/calisma.js:2810 | düğme | Ajan çalışmasını başlat | karar | G37 |
| web/calisma.js:2839 | düğme | Üretim teklifi hazırla | karar | G37 |
| web/calisma.js:2843 | düğme | Sohbette çalış | gezinme | G9 |
| web/calisma.js:2852 | form | Düzeltmeye gönder | karar | G37 |
| web/calisma.js:2854 | düğme | Bu düzeltme için kural öner | karar | G37 |
| web/calisma.js:2868 | form | Bu sürümü onayla | karar | G37 |
| web/calisma.js:2870 | düğme | Bu sürümü onayla | karar | G37 |
| web/calisma.js:2876 | düğme | Yayın taslağı hazırla | karar | G37 |
| web/calisma.js:2941 | düğme | Bu ekip görevini aç | gezinme | G9 |
| web/calisma.js:2959 | düğme | «labels[action]» | istek | G33 |
| web/calisma.js:2981 | düğme | Esere dön | gezinme | G9 |
| web/calisma.js:2986 | düğme | Tüm ekip akışı | gezinme | G9 |
| web/calisma.js:3028 | form | Model bütçesini kaydet | ayar | G36 |
| web/calisma.js:3034 | düğme | Model sınırını kaldır | karar | G37 |
| web/calisma.js:3055 | düğme | Eserlere git | gezinme | G9 |
| web/calisma.js:3061 | düğme | Esere dön | gezinme | G9 |
| web/calisma.js:3072 | düğme | YouTube’u bağla | bağlantı | G35 |
| web/calisma.js:3078 | form | Bu videoyu esere bağla ve takip et | istek | G33 |
| web/calisma.js:3100 | düğme | Takibi durdur / Takibi yeniden aç | karar | G37 |
| web/calisma.js:3124 | düğme | Kampanya taslağına al | istek | G33 |
| web/calisma.js:3127 | düğme | Pazarlama ajanıyla değerlendir | karar | G37 |
| web/calisma.js:3198 | form | Takibe ekle | istek | G33 |
| web/calisma.js:3222 | düğme | «entry.document_name» | istek | G33 |
| web/calisma.js:3226 | form | Belgeyi güncelle | istek | G33 |
| web/calisma.js:3233 | düğme | Gerçekleşti olarak işaretle | karar | G37 |
| web/calisma.js:3234 | düğme | Takibi iptal et | karar | G37 |
| web/calisma.js:3255 | form | Dönemi göster | gezinme | G9 |
| web/calisma.js:3257 | düğme | Kampanyalar | gezinme | G9 |
| web/calisma.js:3258 | düğme | Proje bütçesi ve gider kaydı | gezinme | G9 |
| web/calisma.js:3263 | düğme | CSV olarak kaydet | çıktı | G34 |
| web/calisma.js:3304 | düğme | «work.title» | istek | G33 |
| web/calisma.js:3357 | düğme | «item.title» | istek | G33 |
| web/calisma.js:3363 | düğme | Yayın takvimine git | gezinme | G9 |
| web/calisma.js:3431 | form | Ücretsiz %99 sınırını kaydet | ayar | G36 |
| web/calisma.js:3450 | form | Kaynağı teslim sürümüne ekle | istek | G33 |
| web/calisma.js:3467 | form | Denetim sonucunu kaydet | istek | G33 |
| web/calisma.js:3537 | düğme | Kanıtı JSON olarak indir | çıktı | G13 |
| web/calisma.js:3545 | form | Değerlendirmeyi kaydet | istek | G33 |
| web/calisma.js:3584 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G33 |
| web/calisma.js:3628 | form | Çalıştır | karar | G37 |
| web/calisma.js:3650 | düğme | Ücretli çağrıyı onayla ve Gemini’ye gönder | karar | G31 |
| web/calisma.js:3666 | düğme | Esere dön | gezinme | G9 |
| web/calisma.js:3685 | form | Klasöre yerleştir | istek | G33 |
| web/calisma.js:3693 | düğme | İndir | çıktı | G34 |
| web/calisma.js:3705 | düğme | Esere dön | gezinme | G9 |
| web/calisma.js:3706 | düğme | Oda ve ajan dosyaları | gezinme | G9 |
| web/calisma.js:3724 | düğme | Araç seçeneği ekle | istek | G33 |
| web/calisma.js:3787 | düğme | Seçeneği kaldır | karar | G37 |
| web/calisma.js:3806 | form | Teklifi onaya sun | karar | G37 |
| web/calisma.js:3823 | düğme | Ajandan araç önerisi al | istek | G33 |
| web/calisma.js:3856 | düğme | Tüm teklifleri göster | gezinme | G9 |
| web/calisma.js:3937 | form | Bu seçeneği onayla | karar | G37 |
| web/calisma.js:3954 | form | Üretim sonucunu kaydet | karar | G37 |
| web/calisma.js:3972 | düğme | Teklifi iptal et | karar | G37 |
| web/calisma.js:3976 | düğme | · İndir «…» | çıktı | G34 |
| web/calisma.js:3984 | form | Sonucu seçilen işe bağla | istek | G1 |
| web/chat-workspace.js:56 | düğme | − | istek | G33 |
| web/chat-workspace.js:67 | düğme | × | istek | G33 |
| web/chat-workspace.js:78 | düğme | «title» | istek | G33 |
| web/chat-workspace.js:98 | pencere | frame | sonraki · M17 | G4 |
| web/chat-workspace.js:198 | düğme | «action.label» | istek | G33 |
| web/chat-workspace.js:391 | düğme | Çalıştır | karar | G37 |
| web/chat-workspace.js:394 | düğme | Vazgeç | vazgeç | G38 |
| web/chat-workspace.js:425 | düğme | Kopyala | çıktı | G34 |
| web/chat-workspace.js:426 | düğme | Seslendir | çıktı | G34 |
| web/chat-workspace.js:427 | düğme | Talimata çevir | istek | G33 |
| web/chat-workspace.js:428 | düğme | Seç | istek | G33 |
| web/chat-workspace.js:484 | düğme | Derle | istek | G33 |
| web/chat-workspace.js:485 | düğme | Talimata çevir | istek | G33 |
| web/chat-workspace.js:487 | düğme | Bırak | vazgeç | G38 |
| web/cinecode-player.js:299 | düğme | 3B’yi yine dene | karar | G37 |
| web/cinecode-player.js:355 | düğme | ▶ Sesli Oynat / Duraklat | çıktı | G34 |
| web/cinecode-player.js:376 | düğme | ⏮ Başa sar | çıktı | G34 |
| web/cinecode-player.js:417 | düğme | 🎬 Tablette Sesli Video Üret | karar | G37 |
| web/cinecode-player.js:536 | düğme | Canlı stüdyoyu kapat | gezinme | G9 |
| web/dis-servisler.js:17 | düğme | «label» | istek | G33 |
| web/dis-servisler.js:114 | düğme | Bağlantıyı kaldır | bağlantı | G35 |
| web/dis-servisler.js:118 | düğme | Bağla · «…» | istek | G33 |
| web/dis-servisler.js:126 | form | Bağla | bağlantı | G35 |
| web/dis-servisler.js:180 | düğme | Gönder | istek | G33 |
| web/dis-servisler.js:185 | düğme | Sil | karar | G37 |
| web/dis-servisler.js:197 | form | Gmail'e taslak olarak koy | istek | G33 |
| web/dis-servisler.js:215 | form | Drive'da ara | istek | G33 |
| web/dis-servisler.js:222 | düğme | Esere al | istek | G33 |
| web/dis-servisler.js:256 | düğme | Kapat / Aç | gezinme | G9 |
| web/dis-servisler.js:262 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G35 |
| web/dis-servisler.js:281 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G35 |
| web/dis-servisler.js:289 | düğme | EVDS bağlantısını kaldır | bağlantı | G35 |
| web/dis-servisler.js:302 | form | Dağıtım paketini hazırla | istek | G33 |
| web/episode-studio.js:39 | düğme | Bu adıma geç | gezinme | G9 |
| web/episode-studio.js:43 | düğme | «lbl» | istek | G33 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G33 |
| web/episode-studio.js:145 | düğme | Tanı dosyasını indir | çıktı | G13 |
| web/episode-studio.js:150 | düğme | Seçili geçici dosyaları temizle | karar | G37 |
| web/episode-studio.js:184 | düğme | Hazırlığı başlat | karar | G37 |
| web/episode-studio.js:199 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G37 |
| web/episode-studio.js:210 | düğme | Bütün teslimleri birlikte incele | çıktı | G34 |
| web/episode-studio.js:222 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G37 |
| web/episode-studio.js:228 | düğme | Bu hazırlığı durdur | karar | G37 |
| web/episode-studio.js:283 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G37 |
| web/episode-studio.js:314 | düğme | Aynı videoyu kontrol et | istek | G33 |
| web/episode-studio.js:322 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G37 |
| web/episode-studio.js:360 | düğme | Yerel paketi indir · «…» | çıktı | G34 |
| web/episode-studio.js:415 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G37 |
| web/episode-studio.js:436 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G34 |
| web/episode-studio.js:443 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G37 |
| web/episode-studio.js:456 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G37 |
| web/episode-studio.js:462 | düğme | Bu çeviriyi durdur | karar | G37 |
| web/episode-studio.js:484 | düğme | Yerel tanıtım hazırlığını başlat | karar | G37 |
| web/episode-studio.js:497 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G37 |
| web/episode-studio.js:542 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G37 |
| web/episode-studio.js:545 | düğme | Toplu teslim incelemesine geç | gezinme | G9 |
| web/episode-studio.js:563 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G34 |
| web/episode-studio.js:569 | düğme | Seçili dillerde düzelt | istek | G33 |
| web/episode-studio.js:576 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G37 |
| web/episode-studio.js:600 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G37 |
| web/episode-studio.js:604 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G37 |
| web/episode-studio.js:655 | düğme | Devir özetini kopyala | çıktı | G13 |
| web/episode-studio.js:671 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G37 |
| web/episode-studio.js:682 | düğme | Onayla ve görev aç | karar | G37 |
| web/episode-studio.js:683 | düğme | Sonraya bırak | vazgeç | G38 |
| web/episode-studio.js:684 | düğme | Reddet | karar | G37 |
| web/episode-studio.js:728 | düğme | + Ek sahne / Flow klibi ekle | istek | G33 |
| web/episode-studio.js:748 | düğme | Kaldır | karar | G37 |
| web/episode-studio.js:757 | düğme | 2.5D sahne planını oluştur | istek | G33 |
| web/episode-studio.js:778 | düğme | Örnek karelerin tarzını onayla | karar | G37 |
| web/episode-studio.js:785 | düğme | 🎬 Canlı Sahne Stüdyosu & Sesli Video Üret / 🎬 Videoyu hazırla (Tablette 2.5D Sesli) | karar | G37 |
| web/episode-studio.js:800 | düğme | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | istek | G33 |
| web/episode-studio.js:807 | düğme | Üretilen Sesli WebM Videoyu İndir | çıktı | G34 |
| web/episode-studio.js:810 | düğme | Üretilen MP4 dosyasını indir | çıktı | G34 |
| web/episode-studio.js:822 | düğme | Burada oynat (2.5D) | çıktı | G34 |
| web/episode-studio.js:828 | düğme | Önizlemeyi kapat | gezinme | G9 |
| web/episode-studio.js:830 | düğme | 2.5D HTML önizlemeyi indir | çıktı | G34 |
| web/episode-studio.js:843 | düğme | ↑ Yukarı | istek | G33 |
| web/episode-studio.js:844 | düğme | ↓ Aşağı | istek | G33 |
| web/episode-studio.js:845 | düğme | Sahneyi sil | istek | G33 |
| web/episode-studio.js:869 | düğme | + Yeni sahne ekle | istek | G33 |
| web/episode-studio.js:873 | düğme | Sahne değişikliklerini kaydet | istek | G33 |
| web/episode-studio.js:885 | düğme | 🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G37 |
| web/episode-studio.js:904 | düğme | Seçili jüri düzeltmelerini işaretle | karar | G37 |
| web/episode-studio.js:939 | düğme | Seri oluştur ve eseri bağla | istek | G33 |
| web/episode-studio.js:966 | düğme | 🤖 Otomatik Yanıt Taslağı Üret | karar | G37 |
| web/episode-studio.js:970 | düğme | Taslağı kaydet | istek | G33 |
| web/episode-studio.js:972 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G37 |
| web/episode-studio.js:985 | düğme | Planı duraklat | karar | G37 |
| web/episode-studio.js:1002 | düğme | Sınırlı reklam planını mühürle (harcama yapmaz) | karar | G37 |
| web/episode-studio.js:1036 | düğme | Zamanlı yayını onayla ve uygula | karar | G37 |
| web/episode-studio.js:1055 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G37 |
| web/episode-studio.js:1079 | düğme | Tek dil altyazı onarımını uygula | karar | G37 |
| web/episode-studio.js:1093 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G33 |
| web/finans.js:48 | düğme | Finans masası | gezinme | G9 |
| web/finans.js:50 | düğme | Tamam | vazgeç | G38 |
| web/finans.js:51 | düğme | Geri al | vazgeç | G38 |
| web/finans.js:64 | düğme | Geri çek | vazgeç | G38 |
| web/flow.js:42 | düğme | Geri al | vazgeç | G38 |
| web/flow.js:52 | düğme | Yine de yerleştir (kırpılır) | istek | G33 |
| web/flow.js:56 | düğme | Klibi çıkar | istek | G33 |
| web/flow.js:83 | düğme | İstemi kopyala | çıktı | G34 |
| web/flow.js:84 | düğme | Klibi getir | istek | G33 |
| web/flow.js:85 | düğme | Gerek yok | vazgeç | G38 |
| web/flow.js:99 | düğme | … · … · … sn | istek | G10 |
| web/flow.js:105 | düğme | Flow klibi değil | vazgeç | G38 |
| web/flow.js:117 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G38 |
| web/flow.js:123 | düğme | Tamam | vazgeç | G38 |
| web/flow.js:136 | düğme | Şimdilik değil | vazgeç | G38 |
| web/flow.js:147 | düğme | Anahtarı bağla | bağlantı | G35 |
| web/flow.js:152 | düğme | Şimdilik değil | vazgeç | G38 |
| web/flow.js:162 | düğme | Bu ay devam et | vazgeç | G38 |
| web/gel005.js:50 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | ayar | G36 |
| web/gel005.js:86 | düğme | Eserler | gezinme | G9 |
| web/gel005.js:110 | form | Kaynaklarda ara (isteğe bağlı) | istek | G33 |
| web/gel005.js:128 | düğme | Bu kaynağı Atlas’a kaydet | istek | G33 |
| web/gel005.js:152 | form | Kaynağı kaydet | istek | G33 |
| web/gel005.js:173 | form | Bağımsız esin kartını oluştur | istek | G33 |
| web/gel005.js:210 | düğme | «label» | karar | G21 |
| web/gel005.js:217 | düğme | 🚀 Tasarı paketine çevir ve Meczup’la sun | karar | G21 |
| web/hafiza.js:23 | düğme | Seçilenleri onaylı karar olarak yükle | karar | G37 |
| web/hafiza.js:30 | düğme | Yükleme, boş başla | vazgeç | G38 |
| web/hafiza.js:87 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G37 |
| web/hafiza.js:118 | düğme | Düzelt | karar | G37 |
| web/hafiza.js:119 | düğme | Geri al | vazgeç | G38 |
| web/hafiza.js:162 | düğme | Kapsamlı karara taşı | karar | G37 |
| web/hafiza.js:168 | düğme | Not olarak kalsın | vazgeç | G38 |
| web/hafiza.js:190 | düğme | Bağı kaldır | karar | G37 |
| web/hafiza.js:205 | düğme | Bağla | bağlantı | G35 |
| web/hafiza.js:210 | düğme | Bağlama | vazgeç | G38 |
| web/hafiza.js:224 | düğme | Seriye bağla | istek | G33 |
| web/hafiza.js:246 | düğme | Onayla | karar | G37 |
| web/hafiza.js:249 | düğme | Reddet | karar | G37 |
| web/hafiza.js:253 | düğme | Geri al | vazgeç | G38 |
| web/hafiza.js:257 | düğme | Yeniden geçerli yap | karar | G37 |
| web/hafiza.js:274 | form | Kararı onaylayıp kaydet | karar | G37 |
| web/hafiza.js:298 | düğme | Kapat | gezinme | G9 |
| web/hafiza.js:305 | form | Gündeme ekle | istek | G33 |
| web/hafiza.js:386 | düğme | «label» | istek | G33 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G35 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G35 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G38 |
| web/kabul.js:131 | düğme | Kabul / · «…» | gezinme | G20 |
| web/kabul.js:144 | düğme | «glyph» | gezinme | G20 |
| web/kabul.js:224 | düğme | Evet | karar | G14 |
| web/kabul.js:226 | düğme | Hayır | karar | G14 |
| web/kabul.js:228 | düğme | Atla | vazgeç | G16 |
| web/kabul.js:228 | düğme | Sonra | vazgeç | G16 |
| web/kabul.js:229 | düğme | Geri | gezinme | G20 |
| web/kabul.js:253 | düğme | Kabul / · Atölye izliyor «…» | gezinme | G20 |
| web/kabul.js:263 | düğme | ▾ | gezinme | G20 |
| web/kabul.js:273 | düğme | Şimdi sor | istek | G19 |
| web/kabul.js:291 | düğme | Kapat | vazgeç | G16 |
| web/kabul.js:307 | düğme | Raporu kopyala | çıktı | G17 |
| web/kabul.js:322 | düğme | Onayla ve kopyala | karar | G15 |
| web/kabul.js:328 | düğme | Yeniden kopyala | çıktı | G17 |
| web/kabul.js:331 | düğme | GitHub’a gönder | karar | G15 |
| web/kabul.js:337 | düğme | Kapat | vazgeç | G16 |
| web/kabul.js:367 | düğme | Sürdür | istek | G18 |
| web/kabul.js:387 | düğme | Sürdür / Başla | istek | G18 |
| web/kabul.js:389 | düğme | Baştan başla | istek | G18 |
| web/kabul.js:404 | düğme | · «…» | gezinme | G20 |
| web/kayitlar.js:93 | düğme | «note» | istek | G33 |
| web/kayitlar.js:107 | form | Kutuya ekle | istek | G33 |
| web/kayitlar.js:116 | düğme | Listeyi metin olarak kopyala | çıktı | G34 |
| web/kayitlar.js:157 | düğme | GitHub’a gönder | istek | G33 |
| web/kayitlar.js:162 | düğme | Yeniden aç / Yoksay | karar | G37 |
| web/kayitlar.js:182 | düğme | Bağlantıyı kaldır | bağlantı | G35 |
| web/kayitlar.js:187 | form | Bağla | bağlantı | G35 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G34 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G34 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G38 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G33 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G9 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G9 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G37 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G34 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | istek | G30 |
| web/kurgu.js:69 | düğme | kanıtını JSON indir «…» | çıktı | G13 |
| web/kurgu.js:91 | düğme | ·  sn «…» | istek | G33 |
| web/kurgu.js:149 | düğme | Bu kayıt denemesini iptal et | vazgeç | G38 |
| web/kurgu.js:153 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G33 |
| web/kurgu.js:205 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G33 |
| web/kurgu.js:216 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G37 |
| web/kurgu.js:228 | düğme | Eserdeki WebM dosyasını indir | çıktı | G34 |
| web/kurgu.js:230 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | çıktı | G13 |
| web/kurgu.js:233 | düğme | Eserin dosyalarına git | gezinme | G9 |
| web/kurgu.js:236 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G38 |
| web/kurgu.js:257 | düğme | Gerçek WebM video dosyasını indir | çıktı | G34 |
| web/kurgu.js:259 | düğme | Kaynak ve kodlama manifestini JSON indir | çıktı | G13 |
| web/kurgu.js:282 | düğme | Kayıt kanıtını JSON indir | çıktı | G13 |
| web/kurgu.js:287 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G34 |
| web/kurgu.js:347 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G37 |
| web/kurgu.js:390 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G37 |
| web/masa.js:86 | form | Dosyayı Meczup Havuzuna Bırak | istek | G33 |
| web/masa.js:119 | düğme | 🎬 «…» | istek | G33 |
| web/masa.js:126 | düğme | 🚀 «…» | istek | G33 |
| web/masa.js:139 | düğme | 🚀 Meczup Yönetsin: Uçtan Uca Başlat | karar | G37 |
| web/masa.js:150 | düğme | 💬 Meczup’la Sohbette Konuş | gezinme | G9 |
| web/masa.js:154 | düğme | 📂 Eser Merkezini Aç | gezinme | G9 |
| web/masa.js:185 | düğme | · «…» | istek | G33 |
| web/masa.js:198 | düğme | Eser ekle | istek | G33 |
| web/masa.js:199 | düğme | «work.title» | istek | G33 |
| web/masa.js:209 | düğme | Sil | karar | G37 |
| web/meczup-dialogue.js:116 | düğme | «label» | istek | G33 |
| web/meczup-dialogue.js:155 | düğme | Başlat | karar | G37 |
| web/meczup-dialogue.js:187 | düğme | 🎙 | istek | G33 |
| web/meczup-dialogue.js:289 | düğme | ◉ «…» | istek | G33 |
| web/meczup-dialogue.js:301 | düğme | Son eser () «…» | istek | G33 |
| web/meczup-dialogue.js:306 | düğme | Bu esere geç | gezinme | G9 |
| web/meczup-dialogue.js:308 | düğme | Yeni eser / araştırma | istek | G33 |
| web/meczup-dialogue.js:309 | düğme | Serbest sohbet | vazgeç | G38 |
| web/meczup-dialogue.js:310 | düğme | Meczup seçsin | vazgeç | G38 |
| web/meczup-dialogue.js:348 | düğme | Aç | gezinme | G9 |
| web/meczup-dialogue.js:353 | düğme | Şimdilik değil | vazgeç | G38 |
| web/meczup-dialogue.js:494 | düğme | Yeniden dene | karar | G37 |
| web/meczup-dialogue.js:497 | düğme | Bırak | vazgeç | G38 |
| web/meczup-dialogue.js:590 | form | Meczup’a sohbet mesajı gönder | istek | G33 |
| web/meczup-dialogue.js:641 | düğme | Bu içeriği modele gönder | sonraki · M12 | G26 |
| web/meczup-dialogue.js:648 | düğme | Sohbete dön | gezinme | G9 |
| web/meczup-dialogue.js:703 | düğme | Dosya ekle | istek | G33 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G33 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G33 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G9 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G37 |
| web/pazarlama.js:131 | düğme | Kampanya ekip akışını aç | gezinme | G9 |
| web/pazarlama.js:150 | düğme | Kampanya planını onayla | karar | G37 |
| web/pazarlama.js:151 | düğme | Planı reddet | karar | G37 |
| web/pazarlama.js:163 | form | Kaydı ekle | istek | G33 |
| web/pazarlama.js:167 | düğme | Kampanyayı kapat | karar | G37 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G33 |
| web/personal-studio.js:30 | düğme | İlk eseri ekle | istek | G33 |
| web/personal-studio.js:107 | form | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | istek | G33 |
| web/personal-studio.js:143 | düğme | Geri al | vazgeç | G38 |
| web/personal-studio.js:176 | düğme | İndir: «…» | çıktı | G34 |
| web/personal-studio.js:183 | düğme | İndir: «…» | çıktı | G34 |
| web/personal-studio.js:203 | düğme | ✅ Paketi Onayla (Meczup Mührü) | karar | G37 |
| web/personal-studio.js:215 | düğme | ↩ Düzeltme İste (İlgili Odaya Gönder) | karar | G37 |
| web/personal-studio.js:250 | düğme | Yaratıcı DNA kuralını kaydet | ayar | G36 |
| web/personal-studio.js:254 | düğme | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | istek | G33 |
| web/personal-studio.js:351 | düğme | Gemini / Model bağlantısını kur | bağlantı | G35 |
| web/personal-studio.js:369 | form | Çalışma kapsamını gör | istek | G30 |
| web/personal-studio.js:387 | düğme | Bu kapsamla çalışmaya başla | istek | G33 |
| web/personal-studio.js:432 | düğme | · «…» | istek | G33 |
| web/personal-studio.js:435 | düğme | İş devri paketini indir | çıktı | G13 |
| web/personal-studio.js:439 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G33 |
| web/personal-studio.js:440 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G9 |
| web/personal-studio.js:441 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G9 |
| web/personal-studio.js:442 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G9 |
| web/personal-studio.js:443 | düğme | İzinli dış okuma araçları | gezinme | G9 |
| web/personal-studio.js:444 | düğme | Sanal portföy ve ekstre mutabakatı | gezinme | G9 |
| web/personal-studio.js:469 | düğme | «out.name» | istek | G33 |
| web/personal-studio.js:472 | düğme | Sonucu incele · teslim v «…» | çıktı | G34 |
| web/personal-studio.js:476 | düğme | Düzeltme kapsamını hazırla | istek | G30 |
| web/personal-studio.js:477 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G37 |
| web/personal-studio.js:484 | düğme | Geri al | vazgeç | G38 |
| web/personal-studio.js:490 | düğme | «label» | istek | G33 |
| web/personal-studio.js:507 | form | Seçtiğim kaynağı içe aktar | istek | G33 |
| web/personal-studio.js:515 | form | Seçili bülten dosyasını aktar | istek | G33 |
| web/personal-studio.js:528 | form | Bu görsel kimliği ve referansı kaydet | istek | G33 |
| web/personal-studio.js:546 | form | Sahne tarifini kaydet | istek | G33 |
| web/personal-studio.js:584 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G35 |
| web/personal-studio.js:687 | düğme | · «…» | istek | G33 |
| web/personal-studio.js:700 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G35 |
| web/personal-studio.js:709 | düğme | Bu uzak erişimi iptal et | bağlantı | G35 |
| web/personal-studio.js:717 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G35 |
| web/personal-studio.js:721 | düğme | Anahtarı kopyala | çıktı | G34 |
| web/personal-studio.js:722 | düğme | Anahtarı aktardım | bağlantı | G35 |
| web/personal-studio.js:746 | düğme | Beceri önerisine çevir (Onayla) | karar | G37 |
| web/personal-studio.js:747 | düğme | Adayı reddet | karar | G37 |
| web/personal-studio.js:754 | form | İncelenmek üzere beceri öner | istek | G33 |
| web/personal-studio.js:764 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G36 |
| web/personal-studio.js:772 | form | · / ( / ) | istek | G12 |
| web/personal-studio.js:777 | düğme | Bu içeriği seçili araca gönder | istek | G33 |
| web/personal-studio.js:778 | düğme | «out.name» | istek | G33 |
| web/personal-studio.js:804 | form | Bu sunucunun okuma araçlarını göster | gezinme | G9 |
| web/personal-studio.js:810 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G36 |
| web/personal-studio.js:822 | form | İzin sayfasını hazırla | bağlantı | G35 |
| web/personal-studio.js:825 | form | Girişi tamamla | bağlantı | G35 |
| web/personal-studio.js:848 | form | Başlangıç sanal bakiyesini belirle | ayar | G36 |
| web/personal-studio.js:850 | form | Bu sanal işlemi kaydet | istek | G33 |
| web/personal-studio.js:852 | form | CSV ekstreyi kayıtlarla karşılaştır | istek | G33 |
| web/project-center.js:43 | düğme | İndir · «…» | çıktı | G34 |
| web/project-center.js:55 | form | «label» | istek | G23 |
| web/project-center.js:79 | düğme | Meczup’la bu eseri yönet | gezinme | G9 |
| web/project-center.js:84 | düğme | Tüm eserler | gezinme | G9 |
| web/project-center.js:135 | düğme | Seçili dosyaları ekle | istek | G33 |
| web/project-center.js:141 | düğme | Yüklemeyi iptal et | vazgeç | G38 |
| web/project-center.js:159 | düğme | Ekip akışı | gezinme | G9 |
| web/project-center.js:160 | düğme | Rutinler ve karar kutusu | gezinme | G9 |
| web/project-center.js:161 | düğme | Oda erişimini düzenle | gezinme | G9 |
| web/project-center.js:162 | düğme | Kampanyalar ve çıkarımlar | gezinme | G9 |
| web/project-center.js:163 | düğme | Üretim teklifleri | gezinme | G9 |
| web/project-center.js:164 | düğme | Oda ve ajan dosyaları | gezinme | G9 |
| web/project-center.js:165 | düğme | Performans | gezinme | G9 |
| web/project-center.js:166 | düğme | Muhasebe | gezinme | G9 |
| web/project-center.js:203 | düğme | Oda ve ajan dosyalarını ayrıntılı aç | gezinme | G9 |
| web/project-center.js:234 | düğme | Teslim paketini kaydet | istek | G33 |
| web/project-center.js:248 | düğme | Finans ve belge denetimi | gezinme | G9 |
| web/project-center.js:263 | düğme | ✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat | karar | G37 |
| web/project-center.js:286 | düğme | Belge okumasını iptal et | vazgeç | G38 |
| web/project-center.js:314 | düğme | Doğrulanmış ZIP’i geçici indirmeye aç | çıktı | G34 |
| web/project-center.js:329 | düğme | Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı) | karar | G37 |
| web/project-center.js:335 | düğme | Paylaşım kararını iptal et | vazgeç | G38 |
| web/project-center.js:338 | düğme | Bu paylaşım kararını iptal et | vazgeç | G38 |
| web/project-center.js:379 | düğme | Fırsata bağla | karar | G37 |
| web/project-center.js:390 | düğme | Fırsatları göreve / kampanyaya çevir | gezinme | G9 |
| web/project-center.js:394 | düğme | İlgili eseri ve kararı aç | gezinme | G9 |
| web/project-center.js:394 | düğme | Okundu | vazgeç | G22 |
| web/project-center.js:394 | düğme | Bir saat ertele | vazgeç | G22 |
| web/project-center.js:397 | düğme | «label» | karar | G24 |
| web/project-center.js:409 | düğme | Yerel kullanım ölçümünü sil | istek | G33 |
| web/project-center.js:414 | düğme | Esere dön | gezinme | G9 |
| web/project-center.js:435 | düğme | Rutinler ve kaynaklar | gezinme | G9 |
| web/project-center.js:436 | düğme | Dosya biçimleri | gezinme | G9 |
| web/suno.js:26 | düğme | Bu ay devam et / Onayla ve üret | karar | G37 |
| web/suno.js:28 | düğme | İptal | vazgeç | G38 |
| web/suno.js:31 | düğme | «option.label» | istek | G33 |
| web/suno.js:33 | düğme | İptal | vazgeç | G38 |
| web/suno.js:38 | düğme | Sözleri kopyala | çıktı | G34 |
| web/suno.js:40 | düğme | Tarzı kopyala | çıktı | G34 |
| web/suno.js:42 | düğme | Tamam | vazgeç | G38 |
| web/suno.js:46 | düğme | Suno’yu bağla | bağlantı | G35 |
| web/suno.js:52 | düğme | Sürüm ’i indir «…» | çıktı | G34 |
| web/suno.js:57 | düğme | Şimdilik değil | vazgeç | G38 |
| web/suno.js:59 | düğme | «out.name» | istek | G33 |
| web/suno.js:60 | düğme | Geri al | vazgeç | G38 |
| web/suno.js:61 | düğme | Tamam | vazgeç | G38 |
| web/suno.js:63 | düğme | Tamam | vazgeç | G38 |
| web/suno.js:77 | düğme | «out.name» | istek | G33 |
| web/suno.js:78 | düğme | Geri al | vazgeç | G38 |
| web/suno.js:79 | düğme | Tamam | vazgeç | G38 |
| web/suno.js:101 | düğme | Bağlantıyı kaldır | bağlantı | G35 |
| web/suno.js:105 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G35 |
| web/suno.js:120 | düğme | Şimdilik değil | vazgeç | G38 |
| web/telefon-teslim.js:54 | düğme | Teslim v incele «…» | çıktı | G34 |
| web/telefon-teslim.js:68 | düğme | Teslim listesine dön | gezinme | G9 |
| web/telefon-teslim.js:69 | düğme | Güncel teslimi yeniden aç | gezinme | G9 |
| web/telefon-teslim.js:114 | düğme | Dosyayı incele · «…» | çıktı | G34 |
| web/telefon-teslim.js:138 | düğme | İndir · «…» | çıktı | G34 |
| web/telefon-teslim.js:168 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G27 |
| web/telefon-teslim.js:175 | form | İncelediğim v teslimini onayla «…» | karar | G37 |
| web/telefon-teslim.js:184 | form | Bu sürüm için düzeltme iste | karar | G37 |
| web/telefon.js:39 | düğme | Geri al / Tamam | vazgeç | G38 |
| web/telefon.js:45 | düğme | Ekle | karar | G37 |
| web/telefon.js:46 | düğme | Hayır | karar | G37 |
| web/telefon.js:51 | düğme | Tamam | vazgeç | G38 |
| web/telefon.js:109 | düğme | Düzeltmeyi gönder | karar | G37 |
| web/telefon.js:132 | düğme | Onayla | karar | G37 |
| web/telefon.js:134 | düğme | Düzelt | karar | G37 |
| web/telefon.js:170 | düğme | Yeniden dene | karar | G37 |
| web/telefon.js:171 | düğme | Geri al | vazgeç | G38 |
| web/telefon.js:179 | düğme | Teslim v incele «…» | çıktı | G34 |
| web/telefon.js:192 | düğme | Onayla | karar | G37 |
| web/telefon.js:198 | düğme | İptal et | vazgeç | G38 |
| web/telefon.js:221 | düğme | Onayla | karar | G37 |
| web/telefon.js:222 | düğme | Reddet | karar | G37 |
| web/telefon.js:233 | düğme | Yanıtla | karar | G37 |
| web/telefon.js:235 | düğme | Kapat | gezinme | G9 |
| web/telefon.js:243 | düğme | Onayla ve başlat | karar | G37 |
| web/telefon.js:245 | düğme | Ertele | vazgeç | G38 |
| web/telefon.js:246 | düğme | Reddet | karar | G37 |
| web/telefon.js:254 | düğme | Onayla | karar | G37 |
| web/telefon.js:255 | düğme | Kapat | gezinme | G9 |
| web/telefon.js:263 | düğme | Onayla | karar | G37 |
| web/telefon.js:264 | düğme | Reddet | karar | G37 |
| web/telefon.js:272 | düğme | Uygula | karar | G37 |
| web/telefon.js:274 | düğme | Hayır | karar | G37 |
| web/telefon.js:317 | düğme | Bildirimleri aç | bağlantı | G35 |
| web/yedek.js:34 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G35 |
| web/yedek.js:64 | düğme | · Buraya geri yükle / · Şifreli dosya olarak indir | çıktı | G34 |
| web/index.html:50 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G9 |
| web/index.html:51 | düğme | Model durumu… #model-status | gezinme | G9 |
| web/index.html:59 | düğme | Bağlan | bağlantı | G35 |
| web/index.html:67 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G35 |
| web/index.html:71 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G35 |
| web/index.html:74 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G35 |
| web/index.html:75 | düğme | Kapat | gezinme | G9 |
| web/index.html:83 | düğme | Meczup | gezinme | G9 |
| web/index.html:84 | düğme | Onay 0 | gezinme | G9 |
| web/index.html:88 | düğme | ☀Bugün #open-today | gezinme | G9 |
| web/index.html:104 | düğme | Görevler #open-tasks | gezinme | G9 |
| web/index.html:105 | düğme | Eserler #open-works | gezinme | G9 |
| web/index.html:106 | düğme | Meczup’un Hafızası #open-guide | gezinme | G9 |
| web/index.html:107 | düğme | Esin Atlası #open-atlas | gezinme | G9 |
| web/index.html:108 | düğme | Gelişim #open-development | gezinme | G9 |
| web/index.html:109 | düğme | Yayın takvimi #open-publication | gezinme | G9 |
| web/index.html:112 | düğme | Bir hedef üzerinde çalış #start-personal-work | istek | G33 |
| web/index.html:117 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G9 |
| web/index.html:117 | düğme | Odayla konuş #room-chat | gezinme | G9 |
| web/index.html:117 | düğme | Kampanyalar #room-marketing | gezinme | G9 |
| web/index.html:117 | düğme | Performans #room-analysis | gezinme | G9 |
| web/index.html:117 | düğme | Eser muhasebesi #room-ledger | gezinme | G9 |
| web/index.html:120 | düğme | Meczup #graph-hub | gezinme | G9 |
| web/index.html:133 | düğme | Tüm tarihler #agent-clear-date | gezinme | G9 |
| web/index.html:136 | düğme | Sohbet et · iş ver #agent-chat | gezinme | G9 |
| web/index.html:151 | düğme | ⚙Ayarlar #open-settings | gezinme | G9 |
| web/index.html:157 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G35 |
| web/index.html:178 | düğme | ZIP yedeği al #device-backup | bağlantı | G35 |
| web/index.html:179 | düğme | Sunucuyu durdur #device-stop | bağlantı | G35 |
| web/index.html:182 | düğme | Bağlantılar #open-connections | gezinme | G9 |
| web/index.html:183 | düğme | Google raporları #open-google-reports | gezinme | G9 |
| web/index.html:184 | düğme | Kurallar ve kurulum #open-setup | gezinme | G9 |
| web/index.html:185 | düğme | Yönetim #open-management | gezinme | G9 |
| web/index.html:186 | düğme | Haftalık plan #open-weekly | gezinme | G9 |
| web/index.html:187 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G9 |
| web/index.html:193 | düğme | Meczup’la konuş | gezinme | G9 |
| web/index.html:194 | düğme | İş Akışı | gezinme | G9 |
| web/index.html:195 | düğme | Notlar | gezinme | G9 |
| web/index.html:200 | düğme | Dosya ekle #bottom-file | istek | G33 |
| web/index.html:202 | düğme | Sohbeti aç | gezinme | G9 |
| web/index.html:203 | düğme | Yeni talimat #toggle-composer | istek | G33 |
| web/index.html:207 | düğme | Ekip akışları #open-workflows | gezinme | G9 |
| web/index.html:212 | düğme | Kaydet | istek | G33 |
| web/index.html:219 | düğme | Tümü | gezinme | G9 |
| web/index.html:219 | düğme | Onaylar | gezinme | G9 |
| web/index.html:224 | düğme | Kapat #desk-close | gezinme | G9 |
| web/index.html:56 | form | #login | bağlantı | G6 |
| web/index.html:62 | pencere | #phone-pairing | sonraki · M17 | G4 |
| web/index.html:75 | form | #? | sonraki · M17 | G7 |
| web/index.html:199 | form | #bottom-brief | istek | G8 |
| web/index.html:210 | form | #note-form | istek | G8 |
| web/index.html:222 | pencere | #desk-dialog | sonraki · M17 | G4 |
