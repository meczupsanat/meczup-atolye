# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **698** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **91** öğe kalktı.

Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): M3 sonu (6db7f1d) **756** → M3b-2 **727** → M3b-3 **725** → M3b-4 **722** → M3b-5b **717** → M4 **714** → M6 **713** → M7 **712** → M8 **710** → M10 **709** → M11+M25 **707** → M13 **698**.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 166 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 193 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 67 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 128 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 54 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 23 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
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

## Gerekçeler

- **G1** · karar: M8: sayfa içi onay satırının (askInline) evet düğmesi; window.confirm'ün yerini aldı (Sil, Boş başla, Bilerek devam et, Baştan başla): silme, kalıcı seçim ya da onaylı kararla çelişen işi bilerek sürdürme sahibin yargısı.
- **G2** · vazgeç: M8: sayfa içi onay satırının Vazgeç düğmesi (Esc de vazgeçer).
- **G3** · sonraki · M17: Açılır pencere (İ3). Atölye araçlarının hepsi tek pencerede (desk-dialog) açılıyor; ajan balonu ve sohbet çerçevesi sürüklenen pencere. Sayfa içi panele dönecek (yeni madde M17).
- **G4** · karar: M3b-3: platform cevabı belirsiz yayında sahibin gözü (platform API'si teslimi doğrulamadı). Eski dört alanlı form (sonuç, bağlantı, not, onay kutusu) yerine iki dokunuş; dokunuş teyit, not Atölye'nin kaydı.
- **G5** · bağlantı: Cihaz kodu girişi: kimlik bilgisi sahipte.
- **G6** · sonraki · M17: Telefon eşleştirme penceresinin kapatma formu (açılır pencere, İ3).
- **G7** · istek: Sahibin talimat, sohbet ve not kutusu.
- **G8** · gezinme: Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. (Eser içindekiler M11'de sadeleşir, pencereler M17'de sayfa içine iner.)
- **G9** · istek: Flow'da üretilecek sahneyi seçme (sahibin kendi Flow üretimi).
- **G10** · çıktı: Önceki odadan devralınan dosyayı indirme. Kalır.
- **G11** · istek: Sahibin izin verdiği MCP aracını çalıştırma formu (etiket aracın adıdır).
- **G12** · çıktı: M11: Geliştirici/teknik kanıt çıktıları ana görünümden çıkıp 'Diğer' altına indi; sahibin isteyince indirdiği ya da kopyaladığı çıktı.
- **G13** · karar: M7: kabul adımında sahibin yargısı. S29'dan beri yalnız sahipte kalan adımlar (bağlantılar, tek ekran bakışı) ve gerçek işte yaşanan olaylar sorulur; M7'den beri oturum açılmadan önceki kayıtlar (eski sürümün deneme verisi) olay sayılmaz, yargı istemez.
- **G14** · karar: M7: 'Hayır' denen adımın hata taslağı dışarı gidecek; tek dokunuş sahibin onayı (D14(f)).
- **G15** · vazgeç: M7: Atla (bu adım bana uymuyor) / Sonra (liste sonunda yeniden gelir) / Kapat (bitiş paneli ya da hata taslağı): tek dokunuşla bırakma.
- **G16** · çıktı: M7: kabul raporunu ya da onaylı taslağı sahip kendisi kullanır.
- **G17** · istek: M7: yeni sürümün ilk açılışında oturum kendisi açılır (Bugün'deki 'Başla' kalktı). Sürdür yalnız sahibin duraklattığı oturum için (Bugün kartı yalnız o zaman çıkar; Yönetim'de de); Başla yalnız bu sürüm kabul edildikten sonra yeniden yürütmek, Baştan başla yarım oturumu kapatıp yenisini açmak için (onay penceresi M8'de).
- **G18** · istek: M7: izlenen adım (henüz yaşanmamış olay ya da bekleyen denetim) kendiliğinden sorulmaz; sahip isterse şimdi cevaplar — ör. kullanmayacağı bir özelliği Atla ile kapatıp kabulü bitirmek.
- **G19** · gezinme: M7: kayan panelin hapı (küçült/aç), kenar değiştir, Duraklat (erteleme: eski 'Şimdilik değil'in karşılığı), Geri ve Yönetim'deki adım listesinde adıma gitme: iş yapmaz.
- **G20** · karar: Esin Atlası fikrine onay/ret kararı verme ya da Meczup onay zincirine aktarma (sahibin yargısı).
- **G21** · vazgeç: M6: kaynak başına 'Kaynak olayı' kartları kalktı (Bugün'de ve Rutinler'de tek satır). Okundu / Bir saat ertele yalnız sahibin kendi hatırlatmasında, son başvuru uyarısında ve rutin özetinde kalır: bildirimi kapatma ya da erteleme.
- **G22** · istek: M11: Eser ve Rutinler ekranlarındaki formlar ('Diğer' altında); sahibin kendi girdiği kayıt ya da iş.
- **G23** · karar: M11: Rutinler 'Diğer · yerel kuyruk' altındaki kuyruk denetimleri (Duraklat / Devam et / İptal et / Güvenli adımı yeniden dene).
- **G24** · sonraki · M12: Sonucu belirsiz istek (çift ücret riski) için güvenli tekrar sorgusu; M12'de 'Yarım kalan' tek satıra ve 'yeniden dene'ye iner.
- **G25** · sonraki · M12: Ek dosyanın modele gönderimi için açık onay (kişisel eser ücretsiz katmana gitmez kuralı). M12'de onay kartı ne/kimden/neden gösterir.
- **G26** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G27** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G28** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G29** · istek: M11 / M3-soru (2) / M3b-4: Maliyetsiz ara önizlemeler tek dokunuşa indi; kalanlar ücretli çağrı, dış yayın ya da eser metni kapsamını gösteren önizlemeler ile yerel oynatma/kolaj kontrolleridir (Eser ekranında 'Diğer' altında).
- **G30** · karar: M3-soru (2): Yalnız ücretli çağrıda (ücretli model, ücretli oda denetimi) ya da eser bağlamı ve kitap metni giderken görünür: harcama ve eser metni sahibin yargısı. Ücretsiz katmanda (0 $) görünmez; arayüz önizlemesiz çalıştırır, sunucu onay istemez (free_tier_call).
- **G31** · istek: M3-soru (2): Oda sohbetinde yalnız sahibin kendisinin açtığı "Göndermeden önce bağlamı ayrı önizle" ayarıyla görünür (varsayılan kapalı; mesaj doğrudan gider). Sahibin istediği önizleme.
- **G32** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G33** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G34** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G35** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G36** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G37** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:352 | düğme | «yesLabel» | karar | G1 |
| web/atolye.js:354 | düğme | «noLabel» | vazgeç | G2 |
| web/atolye.js:416 | düğme | Yeni çalışmayı başlat | karar | G36 |
| web/atolye.js:480 | düğme | Ekip teslimi · «…» | istek | G32 |
| web/atolye.js:497 | düğme | Öneriyi onayla | karar | G36 |
| web/atolye.js:498 | düğme | Düzeltme iste | karar | G36 |
| web/atolye.js:500 | düğme | Kaldığı yerden dene | karar | G36 |
| web/atolye.js:838 | pencere | deskDialog | sonraki · M17 | G3 |
| web/atolye.js:842 | pencere | agentBubble | sonraki · M17 | G3 |
| web/atolye.js:958 | düğme | Planı ve ek oda Gemini denetimini onayla / Bu bağlamla görevi aç | karar | G30 |
| web/atolye.js:1111 | düğme | «boş» | istek | G32 |
| web/atolye.js:1155 | düğme | «boş» | istek | G32 |
| web/atolye.js:1220 | düğme | «boş» | istek | G32 |
| web/atolye.js:1450 | düğme | Fırsat takibini aç | gezinme | G8 |
| web/automation-studio.js:56 | form | Bu ay için tek seferlik aşım onayı ver | ayar | G35 |
| web/automation-studio.js:80 | form | Otomasyon kurallarını kaydet | ayar | G35 |
| web/automation-studio.js:123 | form | Uzak telefon adresini kaydet | bağlantı | G34 |
| web/automation-studio.js:131 | düğme | Telefon eşleştirme ve QR ekranını aç | bağlantı | G34 |
| web/automation-studio.js:199 | düğme | Oda eşlemesini kaydet | istek | G32 |
| web/automation-studio.js:204 | düğme | Ana hesap yap | bağlantı | G34 |
| web/automation-studio.js:210 | düğme | Bağlantıyı kopar | bağlantı | G34 |
| web/automation-studio.js:230 | form | Tarayıcıda tek tıkla bağlan | bağlantı | G34 |
| web/automation-studio.js:266 | form | Hesabı kalıcı olarak ekle | bağlantı | G34 |
| web/automation-studio.js:510 | düğme | Kaldır | karar | G36 |
| web/automation-studio.js:529 | form | Gündem kaynağı ekle | ayar | G35 |
| web/automation-studio.js:551 | düğme | ✅ Onayla ve Odada Başlat | karar | G36 |
| web/automation-studio.js:560 | düğme | ⏸ Ertele | vazgeç | G37 |
| web/automation-studio.js:565 | düğme | ✕ Reddet | karar | G36 |
| web/automation-studio.js:590 | form | Takvime özel gün ekle | ayar | G35 |
| web/automation-studio.js:613 | düğme | Uzman önerisini onayla | karar | G36 |
| web/automation-studio.js:619 | düğme | Şimdilik kalsın | vazgeç | G37 |
| web/automation-studio.js:663 | düğme | Reels MP4 indir / 9:16 Kartı indir | çıktı | G33 |
| web/automation-studio.js:669 | düğme | ✅ Onayla ve Takvime Al | karar | G36 |
| web/automation-studio.js:679 | düğme | ✕ Reddet | karar | G36 |
| web/automation-studio.js:717 | düğme | Onayla ve Yanıtla | karar | G36 |
| web/automation-studio.js:723 | düğme | Kapat | gezinme | G8 |
| web/automation-studio.js:742 | form | Taslak oluştur | istek | G32 |
| web/automation-studio.js:802 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G33 |
| web/automation-studio.js:817 | düğme | ✅ Onayla ve Takvime Al | karar | G36 |
| web/automation-studio.js:826 | düğme | ↩ Düzeltme İste | karar | G36 |
| web/automation-studio.js:836 | düğme | ✕ Reddet | karar | G36 |
| web/automation-studio.js:872 | düğme | ✅ Onayla ve Odada Başlat | karar | G36 |
| web/automation-studio.js:881 | düğme | ⏸ Ertele | vazgeç | G37 |
| web/automation-studio.js:889 | düğme | ✕ Reddet | karar | G36 |
| web/automation-studio.js:916 | düğme | ✅ Beceri Önerisini Onayla | karar | G36 |
| web/automation-studio.js:924 | düğme | ✕ Reddet | karar | G36 |
| web/automation-studio.js:951 | düğme | ✅ Onayla ve Yanıtla | karar | G36 |
| web/automation-studio.js:957 | düğme | Kapat | gezinme | G8 |
| web/automation-studio.js:979 | düğme | ✅ Uzman önerisini onayla | karar | G36 |
| web/automation-studio.js:985 | düğme | Şimdilik kalsın | vazgeç | G37 |
| web/automation-studio.js:1029 | form | Eser ayarını elle kaydet | ayar | G35 |
| web/automation-studio.js:1054 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G35 |
| web/automation-studio.js:1061 | düğme | Otomatik kurala dön | ayar | G35 |
| web/automation-studio.js:1077 | düğme | Dublajı kapat / Dublajı aç | ayar | G35 |
| web/automation-studio.js:1078 | düğme | Varsayılana dön | ayar | G35 |
| web/automation-studio.js:1089 | form | Global dublaj ses kaydı üret (WAV) | karar | G36 |
| web/automation-studio.js:1102 | düğme | WAV indir | çıktı | G33 |
| web/automation-studio.js:1121 | düğme | Geri al | vazgeç | G37 |
| web/automation-studio.js:1159 | düğme | Tüm platformlarda güven | ayar | G35 |
| web/automation-studio.js:1161 | düğme | Güveni geri çek | ayar | G35 |
| web/automation-studio.js:1167 | düğme | Yeniden güven | ayar | G35 |
| web/automation-studio.js:1198 | düğme | Kaldır | karar | G36 |
| web/automation-studio.js:1205 | form | Kalıp ekle | ayar | G35 |
| web/automation-studio.js:1215 | form | Eşiği kaydet | ayar | G35 |
| web/calisma.js:39 | düğme | «label» | istek | G32 |
| web/calisma.js:53 | düğme | Son eser () «…» | istek | G32 |
| web/calisma.js:59 | düğme | Başka eser · Başlat | karar | G36 |
| web/calisma.js:61 | düğme | Yeni eser / araştırma | istek | G32 |
| web/calisma.js:109 | düğme | ← «…» | gezinme | G8 |
| web/calisma.js:148 | form | Eseri güncelle / Eseri oluştur | istek | G32 |
| web/calisma.js:189 | düğme | Eseri sil | karar | G36 |
| web/calisma.js:219 | düğme | «boş» | istek | G32 |
| web/calisma.js:272 | düğme | Tüm eserler | gezinme | G8 |
| web/calisma.js:272 | düğme | Oda erişimini düzenle | gezinme | G8 |
| web/calisma.js:273 | düğme | Ekip akışı | gezinme | G8 |
| web/calisma.js:274 | düğme | Kampanyalar ve çıkarımlar | gezinme | G8 |
| web/calisma.js:275 | düğme | Üretim teklifleri | gezinme | G8 |
| web/calisma.js:276 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/calisma.js:277 | düğme | Performans | gezinme | G8 |
| web/calisma.js:278 | düğme | Muhasebe | gezinme | G8 |
| web/calisma.js:285 | düğme | İndir | çıktı | G33 |
| web/calisma.js:289 | form | Dosyayı ekle | istek | G32 |
| web/calisma.js:297 | form | Bağlantıyı ekle | istek | G32 |
| web/calisma.js:303 | düğme | «roomNames[room]» | istek | G32 |
| web/calisma.js:386 | form | Değişikliği onayla | karar | G36 |
| web/calisma.js:400 | düğme | Sohbete dön | gezinme | G8 |
| web/calisma.js:415 | form | İş tanımını onaya sun | karar | G36 |
| web/calisma.js:429 | form | Kural önerisini hazırla | istek | G32 |
| web/calisma.js:445 | düğme | Sohbete dön | gezinme | G8 |
| web/calisma.js:457 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G35 |
| web/calisma.js:476 | form | Yeni beceriyi onaya sun | karar | G36 |
| web/calisma.js:497 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G36 |
| web/calisma.js:561 | düğme | Ajan iş tanımı ve kurallar | gezinme | G8 |
| web/calisma.js:563 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G8 |
| web/calisma.js:566 | düğme | Görev ver | istek | G32 |
| web/calisma.js:608 | form | Kaydı onayla | karar | G36 |
| web/calisma.js:629 | düğme | Yeni hafıza kaydı | istek | G32 |
| web/calisma.js:629 | düğme | Karar olarak kaydet | istek | G32 |
| web/calisma.js:634 | düğme | Yeni sürüm kaydet | istek | G32 |
| web/calisma.js:781 | düğme | Düzeltmeyi kurala dönüştür | karar | G36 |
| web/calisma.js:783 | düğme | Yanıttan beceri taslağı çıkar | istek | G32 |
| web/calisma.js:786 | düğme | Karar olarak kaydet | istek | G32 |
| web/calisma.js:790 | düğme | Yayın taslağına al | istek | G32 |
| web/calisma.js:793 | düğme | Kampanya taslağına al | istek | G32 |
| web/calisma.js:797 | düğme | Yanıtı ajan klasörüne kaydet | istek | G32 |
| web/calisma.js:800 | form | Dosyayı kaydet | istek | G32 |
| web/calisma.js:810 | düğme | Üretim teklifine al | istek | G32 |
| web/calisma.js:813 | düğme | Yanıtı teslim için düzenle | istek | G32 |
| web/calisma.js:816 | form | Bu metni onaya sun | karar | G36 |
| web/calisma.js:847 | düğme | «boş» | istek | G32 |
| web/calisma.js:852 | düğme | Gemini bağla | bağlantı | G34 |
| web/calisma.js:860 | düğme | @ «…» | istek | G32 |
| web/calisma.js:950 | form | Gönder | istek | G32 |
| web/calisma.js:977 | düğme | Çıkar | istek | G32 |
| web/calisma.js:990 | düğme | Gemini’ye gönder | istek | G31 |
| web/calisma.js:996 | düğme | Vazgeç | vazgeç | G37 |
| web/calisma.js:1041 | düğme | «directLabel» | istek | G32 |
| web/calisma.js:1115 | düğme | Coinbase fiyatını getir | istek | G32 |
| web/calisma.js:1121 | form | Sanal işlemi kaydet | istek | G32 |
| web/calisma.js:1157 | form | Geçmiş veride dene | istek | G32 |
| web/calisma.js:1181 | form | Arama ifadesini Crossref’e gönder | istek | G32 |
| web/calisma.js:1186 | düğme | Kaynak notu oluştur | istek | G32 |
| web/calisma.js:1208 | düğme | Kaynak notu oluştur | istek | G32 |
| web/calisma.js:1229 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G8 |
| web/calisma.js:1275 | form | YouTube kanalını doğrula | bağlantı | G34 |
| web/calisma.js:1288 | düğme | YouTube bağlantısını kaldır | bağlantı | G34 |
| web/calisma.js:1303 | form | YouTube’a özel yükle | istek | G32 |
| web/calisma.js:1354 | form | hesabını doğrula «…» | bağlantı | G34 |
| web/calisma.js:1370 | düğme | Bağlantıyı kaldır | bağlantı | G34 |
| web/calisma.js:1393 | düğme | Tüm yayınlara dön | gezinme | G8 |
| web/calisma.js:1394 | düğme | Yönetime dön | gezinme | G8 |
| web/calisma.js:1403 | form | Gemini anahtarını kaydet ve etkinleştir | bağlantı | G34 |
| web/calisma.js:1420 | form | Ücretli anahtarı kaydet | bağlantı | G34 |
| web/calisma.js:1433 | düğme | Ücretli anahtarı kaldır | bağlantı | G34 |
| web/calisma.js:1440 | düğme | Kayıtlı Gemini anahtarını kaldır | bağlantı | G34 |
| web/calisma.js:1449 | form | X hesabını doğrula | bağlantı | G34 |
| web/calisma.js:1457 | düğme | X bağlantısını kaldır | bağlantı | G34 |
| web/calisma.js:1574 | form | Onaya gönder | karar | G36 |
| web/calisma.js:1632 | düğme | Önceki yayın kaydını aç | gezinme | G8 |
| web/calisma.js:1663 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G36 |
| web/calisma.js:1673 | düğme | Düzenle | istek | G32 |
| web/calisma.js:1678 | düğme | İşlemi yeniden sıraya al | karar | G36 |
| web/calisma.js:1685 | düğme | İptal et | vazgeç | G37 |
| web/calisma.js:1704 | düğme | Buldum | karar | G4 |
| web/calisma.js:1704 | düğme | Bulamadım | karar | G4 |
| web/calisma.js:1708 | düğme | Yeni taslağa kopyala | çıktı | G33 |
| web/calisma.js:1718 | form | Yayın bağlantısını kaydet | istek | G32 |
| web/calisma.js:1729 | düğme | Yeni taslak üretimini durdur | karar | G36 |
| web/calisma.js:1768 | form | Fırsatı kaydet | istek | G32 |
| web/calisma.js:1815 | düğme | Kartı düzenle | istek | G32 |
| web/calisma.js:1825 | düğme | Görev aç | gezinme | G8 |
| web/calisma.js:1828 | düğme | Mevcut kampanya görevini aç | gezinme | G8 |
| web/calisma.js:1829 | düğme | Arşivden çıkar / Arşivle | karar | G36 |
| web/calisma.js:1866 | form | Kampanya görevini aç | gezinme | G8 |
| web/calisma.js:1908 | form | Veriyi getir | istek | G32 |
| web/calisma.js:1925 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G36 |
| web/calisma.js:1994 | düğme | Kaydet | istek | G32 |
| web/calisma.js:1995 | düğme | Hayır | karar | G36 |
| web/calisma.js:2000 | düğme | Geri al / Tamam | vazgeç | G37 |
| web/calisma.js:2011 | düğme | Ekle | karar | G36 |
| web/calisma.js:2012 | düğme | Hayır | karar | G36 |
| web/calisma.js:2017 | düğme | Tamam | vazgeç | G37 |
| web/calisma.js:2064 | düğme | «boş» | istek | G32 |
| web/calisma.js:2086 | düğme | Yeniden dene | karar | G36 |
| web/calisma.js:2094 | düğme | Geri al | vazgeç | G37 |
| web/calisma.js:2102 | düğme | Daha az göster / Tümünü göster | gezinme | G8 |
| web/calisma.js:2132 | düğme | Uygula | karar | G36 |
| web/calisma.js:2132 | düğme | Hayır | karar | G36 |
| web/calisma.js:2150 | düğme | Sohbet olarak kalsın | vazgeç | G37 |
| web/calisma.js:2155 | düğme | Başlat | karar | G36 |
| web/calisma.js:2271 | düğme | Bağlantıyı kaldır | bağlantı | G34 |
| web/calisma.js:2273 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G34 |
| web/calisma.js:2285 | düğme | Suno briefini indir | çıktı | G33 |
| web/calisma.js:2307 | düğme | Müzik çıktısını indir | çıktı | G33 |
| web/calisma.js:2316 | düğme | Yerel müzik kaydını kurtar | istek | G32 |
| web/calisma.js:2378 | form | Onaylı sürümü devret / Görevi aç | karar | G36 |
| web/calisma.js:2427 | düğme | Adımı aç | gezinme | G8 |
| web/calisma.js:2448 | düğme | Son başarılı dosyayı indir | çıktı | G33 |
| web/calisma.js:2452 | düğme | İşlem çıktısını indir | çıktı | G33 |
| web/calisma.js:2456 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G36 |
| web/calisma.js:2471 | düğme | Bu denemeyi onayla ve başlat | karar | G36 |
| web/calisma.js:2475 | düğme | Vazgeç | vazgeç | G37 |
| web/calisma.js:2517 | form | Kaynak ses aralığını sabitle | istek | G32 |
| web/calisma.js:2521 | düğme | Ajan iş tanımı ve kurallar | gezinme | G8 |
| web/calisma.js:2542 | düğme | Onaylı sesi indir | çıktı | G33 |
| web/calisma.js:2543 | düğme | Kampanya planı ve sonuçlar | gezinme | G8 |
| web/calisma.js:2546 | düğme | görevini aç «…» | istek | G32 |
| web/calisma.js:2558 | düğme | Devralınan dosya | çıktı | G10 |
| web/calisma.js:2573 | düğme | Paket dosyasını indir · «…» | çıktı | G33 |
| web/calisma.js:2578 | düğme | Sürüm dosyasını indir | çıktı | G33 |
| web/calisma.js:2617 | form | Sürümü onaya sun | karar | G36 |
| web/calisma.js:2624 | düğme | Bu görev için ajan çalışması başlat | karar | G36 |
| web/calisma.js:2640 | düğme | Üretim teklifi hazırla | karar | G36 |
| web/calisma.js:2644 | düğme | Sohbette çalış | gezinme | G8 |
| web/calisma.js:2653 | form | Düzeltmeye gönder | karar | G36 |
| web/calisma.js:2655 | düğme | Bu düzeltme için kural öner | karar | G36 |
| web/calisma.js:2669 | form | Bu sürümü onayla | karar | G36 |
| web/calisma.js:2671 | düğme | Bu sürümü onayla | karar | G36 |
| web/calisma.js:2677 | düğme | Yayın taslağı hazırla | karar | G36 |
| web/calisma.js:2742 | düğme | Bu ekip görevini aç | gezinme | G8 |
| web/calisma.js:2760 | düğme | «labels[action]» | istek | G32 |
| web/calisma.js:2782 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:2787 | düğme | Tüm ekip akışı | gezinme | G8 |
| web/calisma.js:2830 | form | Model bütçesini kaydet | ayar | G35 |
| web/calisma.js:2836 | düğme | Model sınırını kaldır | karar | G36 |
| web/calisma.js:2857 | düğme | Eserlere git | gezinme | G8 |
| web/calisma.js:2863 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:2874 | düğme | Yayın takviminde YouTube kanalını bağla | bağlantı | G34 |
| web/calisma.js:2880 | form | Bu videoyu esere bağla ve takip et | istek | G32 |
| web/calisma.js:2899 | düğme | Takibi durdur / Takibi yeniden aç | karar | G36 |
| web/calisma.js:2922 | düğme | Kampanya taslağına al | istek | G32 |
| web/calisma.js:2925 | düğme | Pazarlama ajanıyla değerlendir | karar | G36 |
| web/calisma.js:2929 | düğme | Esere Pazarlama erişimi ekle | istek | G32 |
| web/calisma.js:2990 | form | Takibe ekle | istek | G32 |
| web/calisma.js:3014 | düğme | «entry.document_name» | istek | G32 |
| web/calisma.js:3018 | form | Belgeyi güncelle | istek | G32 |
| web/calisma.js:3025 | düğme | Gerçekleşti olarak işaretle | karar | G36 |
| web/calisma.js:3026 | düğme | Takibi iptal et | karar | G36 |
| web/calisma.js:3047 | form | Dönemi göster | gezinme | G8 |
| web/calisma.js:3049 | düğme | Kampanyalar | gezinme | G8 |
| web/calisma.js:3050 | düğme | Proje bütçesi ve gider kaydı | gezinme | G8 |
| web/calisma.js:3055 | düğme | CSV olarak kaydet | çıktı | G33 |
| web/calisma.js:3096 | düğme | «work.title» | istek | G32 |
| web/calisma.js:3149 | düğme | «item.title» | istek | G32 |
| web/calisma.js:3155 | düğme | Yayın takvimine git | gezinme | G8 |
| web/calisma.js:3223 | form | Ücretsiz %99 sınırını kaydet | ayar | G35 |
| web/calisma.js:3242 | form | Kaynağı teslim sürümüne ekle | istek | G32 |
| web/calisma.js:3259 | form | Denetim sonucunu kaydet | istek | G32 |
| web/calisma.js:3326 | düğme | Kanıtı JSON olarak indir | çıktı | G12 |
| web/calisma.js:3334 | form | Değerlendirmeyi kaydet | istek | G32 |
| web/calisma.js:3373 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G32 |
| web/calisma.js:3413 | form | Çalıştır | karar | G36 |
| web/calisma.js:3435 | düğme | Ücretli çağrıyı onayla ve Gemini’ye gönder | karar | G30 |
| web/calisma.js:3451 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:3470 | form | Klasöre yerleştir | istek | G32 |
| web/calisma.js:3477 | düğme | İndir | çıktı | G33 |
| web/calisma.js:3489 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:3490 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/calisma.js:3508 | düğme | Araç seçeneği ekle | istek | G32 |
| web/calisma.js:3571 | düğme | Seçeneği kaldır | karar | G36 |
| web/calisma.js:3590 | form | Teklifi onaya sun | karar | G36 |
| web/calisma.js:3607 | düğme | Ajandan araç önerisi al | istek | G32 |
| web/calisma.js:3630 | düğme | Tüm teklifleri göster | gezinme | G8 |
| web/calisma.js:3711 | form | Bu seçeneği onayla | karar | G36 |
| web/calisma.js:3728 | form | Üretim sonucunu kaydet | karar | G36 |
| web/calisma.js:3746 | düğme | Teklifi iptal et | karar | G36 |
| web/calisma.js:3750 | düğme | · İndir «…» | çıktı | G33 |
| web/calisma.js:3756 | form | Yerel kaydı ve işlem bağlantısını tamamla | istek | G32 |
| web/chat-workspace.js:56 | düğme | − | istek | G32 |
| web/chat-workspace.js:67 | düğme | × | istek | G32 |
| web/chat-workspace.js:78 | düğme | «title» | istek | G32 |
| web/chat-workspace.js:98 | pencere | frame | sonraki · M17 | G3 |
| web/chat-workspace.js:198 | düğme | «action.label» | istek | G32 |
| web/chat-workspace.js:391 | düğme | Çalıştır | karar | G36 |
| web/chat-workspace.js:394 | düğme | Vazgeç | vazgeç | G37 |
| web/chat-workspace.js:425 | düğme | Kopyala | çıktı | G33 |
| web/chat-workspace.js:426 | düğme | Seslendir | çıktı | G33 |
| web/chat-workspace.js:427 | düğme | Talimata çevir | istek | G32 |
| web/chat-workspace.js:428 | düğme | Seç | istek | G32 |
| web/chat-workspace.js:484 | düğme | Derle | istek | G32 |
| web/chat-workspace.js:485 | düğme | Talimata çevir | istek | G32 |
| web/chat-workspace.js:487 | düğme | Bırak | vazgeç | G37 |
| web/cinecode-player.js:296 | düğme | 3B’yi yine dene | karar | G36 |
| web/cinecode-player.js:352 | düğme | ▶ Sesli Oynat / Duraklat | çıktı | G33 |
| web/cinecode-player.js:373 | düğme | ⏮ Başa sar | çıktı | G33 |
| web/cinecode-player.js:388 | düğme | 6 Kare Ön Kontrol Kolajı | istek | G29 |
| web/cinecode-player.js:413 | düğme | 🎬 Tablette Sesli Video Üret | karar | G36 |
| web/cinecode-player.js:532 | düğme | Canlı stüdyoyu kapat | gezinme | G8 |
| web/dis-servisler.js:22 | düğme | Google izinlerini genişlet (bir kez) | bağlantı | G34 |
| web/dis-servisler.js:52 | düğme | Gönder | istek | G32 |
| web/dis-servisler.js:57 | düğme | Sil | karar | G36 |
| web/dis-servisler.js:69 | form | Gmail'e taslak olarak koy | istek | G32 |
| web/dis-servisler.js:87 | form | Drive'da ara | istek | G32 |
| web/dis-servisler.js:94 | düğme | Esere al | istek | G32 |
| web/dis-servisler.js:127 | düğme | Kapat / Aç | gezinme | G8 |
| web/dis-servisler.js:134 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G34 |
| web/dis-servisler.js:152 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G34 |
| web/dis-servisler.js:160 | düğme | EVDS bağlantısını kaldır | bağlantı | G34 |
| web/dis-servisler.js:173 | form | Dağıtım paketini hazırla | istek | G32 |
| web/episode-studio.js:39 | düğme | Bu adıma geç | gezinme | G8 |
| web/episode-studio.js:43 | düğme | «lbl» | istek | G32 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G32 |
| web/episode-studio.js:145 | düğme | Tanı dosyasını indir | çıktı | G12 |
| web/episode-studio.js:150 | düğme | Seçili geçici dosyaları temizle | karar | G36 |
| web/episode-studio.js:184 | düğme | Hazırlığı başlat | karar | G36 |
| web/episode-studio.js:199 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G36 |
| web/episode-studio.js:210 | düğme | Bütün teslimleri birlikte incele | çıktı | G33 |
| web/episode-studio.js:222 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G36 |
| web/episode-studio.js:228 | düğme | Bu hazırlığı durdur | karar | G36 |
| web/episode-studio.js:271 | düğme | Bölümün yayın hedeflerini birlikte önizle | istek | G29 |
| web/episode-studio.js:281 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G36 |
| web/episode-studio.js:310 | düğme | Aynı videoyu kontrol et | istek | G32 |
| web/episode-studio.js:318 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G36 |
| web/episode-studio.js:353 | düğme | Dil paketini sabitle | istek | G32 |
| web/episode-studio.js:359 | düğme | Yerel paketi indir · «…» | çıktı | G33 |
| web/episode-studio.js:406 | düğme | Parçaları ve toplam çeviri maliyetini gör | istek | G29 |
| web/episode-studio.js:413 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G36 |
| web/episode-studio.js:434 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G33 |
| web/episode-studio.js:441 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G36 |
| web/episode-studio.js:449 | düğme | Seçili düzeltmenin yeni maliyetini gör | istek | G29 |
| web/episode-studio.js:453 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G36 |
| web/episode-studio.js:459 | düğme | Bu çeviriyi durdur | karar | G36 |
| web/episode-studio.js:481 | düğme | Yerel tanıtım hazırlığını başlat | karar | G36 |
| web/episode-studio.js:494 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G36 |
| web/episode-studio.js:529 | düğme | Tanıtım üretimini ve toplam maliyeti gör | istek | G29 |
| web/episode-studio.js:538 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G36 |
| web/episode-studio.js:541 | düğme | Toplu teslim incelemesine geç | gezinme | G8 |
| web/episode-studio.js:558 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G33 |
| web/episode-studio.js:564 | düğme | Seçili dillerde düzelt | istek | G32 |
| web/episode-studio.js:571 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G36 |
| web/episode-studio.js:589 | düğme | Gerçek tanıtım yayın hedeflerini gör | istek | G32 |
| web/episode-studio.js:594 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G36 |
| web/episode-studio.js:598 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G36 |
| web/episode-studio.js:642 | düğme | Devir özetini şimdi yenile | istek | G32 |
| web/episode-studio.js:646 | düğme | Devir özetini kopyala | çıktı | G12 |
| web/episode-studio.js:662 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G36 |
| web/episode-studio.js:673 | düğme | Onayla ve görev aç | karar | G36 |
| web/episode-studio.js:674 | düğme | Sonraya bırak | vazgeç | G37 |
| web/episode-studio.js:675 | düğme | Reddet | karar | G36 |
| web/episode-studio.js:717 | düğme | + Ek sahne / Flow klibi ekle | istek | G32 |
| web/episode-studio.js:737 | düğme | Kaldır | karar | G36 |
| web/episode-studio.js:746 | düğme | 2.5D sahne planını oluştur | istek | G32 |
| web/episode-studio.js:767 | düğme | Örnek karelerin tarzını onayla | karar | G36 |
| web/episode-studio.js:774 | düğme | 🎬 Canlı Sahne Stüdyosu & Sesli Video Üret / 🎬 Videoyu hazırla (Tablette 2.5D Sesli) | karar | G36 |
| web/episode-studio.js:781 | düğme | 2.5D HTML önizleme üret (sıfır kredi) | istek | G29 |
| web/episode-studio.js:787 | düğme | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | istek | G32 |
| web/episode-studio.js:794 | düğme | Üretilen Sesli WebM Videoyu İndir | çıktı | G33 |
| web/episode-studio.js:797 | düğme | Üretilen MP4 dosyasını indir | çıktı | G33 |
| web/episode-studio.js:809 | düğme | Burada oynat (2.5D) | çıktı | G33 |
| web/episode-studio.js:815 | düğme | Önizlemeyi kapat | gezinme | G8 |
| web/episode-studio.js:817 | düğme | 2.5D HTML önizlemeyi indir | çıktı | G33 |
| web/episode-studio.js:830 | düğme | ↑ Yukarı | istek | G32 |
| web/episode-studio.js:831 | düğme | ↓ Aşağı | istek | G32 |
| web/episode-studio.js:832 | düğme | Sahneyi sil | istek | G32 |
| web/episode-studio.js:856 | düğme | + Yeni sahne ekle | istek | G32 |
| web/episode-studio.js:860 | düğme | Sahne değişikliklerini kaydet | istek | G32 |
| web/episode-studio.js:872 | düğme | 🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G36 |
| web/episode-studio.js:891 | düğme | Seçili jüri düzeltmelerini işaretle | karar | G36 |
| web/episode-studio.js:926 | düğme | Seri oluştur ve eseri bağla | istek | G32 |
| web/episode-studio.js:943 | düğme | Ölçüm kaydı ekle | istek | G32 |
| web/episode-studio.js:959 | düğme | 🤖 Otomatik Yanıt Taslağı Üret | karar | G36 |
| web/episode-studio.js:963 | düğme | Taslağı kaydet | istek | G32 |
| web/episode-studio.js:965 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G36 |
| web/episode-studio.js:978 | düğme | Planı duraklat | karar | G36 |
| web/episode-studio.js:990 | düğme | Reklam planını önizle (harcama yapmaz) | istek | G29 |
| web/episode-studio.js:994 | düğme | Sınırlı reklam planını mühürle (harcama yapmaz) | karar | G36 |
| web/episode-studio.js:1023 | düğme | Zamanlı yayını önizle (publishAt) | istek | G29 |
| web/episode-studio.js:1026 | düğme | Zamanlı yayını onayla ve uygula | karar | G36 |
| web/episode-studio.js:1040 | düğme | Kapak / seri değişikliğini önizle | istek | G29 |
| web/episode-studio.js:1043 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G36 |
| web/episode-studio.js:1062 | düğme | Altyazı onarımını önizle | istek | G29 |
| web/episode-studio.js:1065 | düğme | Tek dil altyazı onarımını uygula | karar | G36 |
| web/episode-studio.js:1077 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G32 |
| web/finans.js:48 | düğme | Finans masası | gezinme | G8 |
| web/finans.js:50 | düğme | Tamam | vazgeç | G37 |
| web/finans.js:51 | düğme | Geri al | vazgeç | G37 |
| web/finans.js:64 | düğme | Geri çek | vazgeç | G37 |
| web/flow.js:42 | düğme | Geri al | vazgeç | G37 |
| web/flow.js:52 | düğme | Yine de yerleştir (kırpılır) | istek | G32 |
| web/flow.js:56 | düğme | Klibi çıkar | istek | G32 |
| web/flow.js:83 | düğme | İstemi kopyala | çıktı | G33 |
| web/flow.js:84 | düğme | Klibi getir | istek | G32 |
| web/flow.js:85 | düğme | Gerek yok | vazgeç | G37 |
| web/flow.js:99 | düğme | … · … · … sn | istek | G9 |
| web/flow.js:105 | düğme | Flow klibi değil | vazgeç | G37 |
| web/flow.js:117 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G37 |
| web/flow.js:123 | düğme | Tamam | vazgeç | G37 |
| web/flow.js:136 | düğme | Şimdilik değil | vazgeç | G37 |
| web/flow.js:147 | düğme | Anahtarı bağla | bağlantı | G34 |
| web/flow.js:152 | düğme | Şimdilik değil | vazgeç | G37 |
| web/flow.js:162 | düğme | Bu ay devam et | vazgeç | G37 |
| web/gel005.js:49 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | ayar | G35 |
| web/gel005.js:74 | düğme | Eserler | gezinme | G8 |
| web/gel005.js:90 | form | Kaynaklarda ara (isteğe bağlı) | istek | G32 |
| web/gel005.js:108 | düğme | Bu kaynağı Atlas’a kaydet | istek | G32 |
| web/gel005.js:130 | form | Kaynağı kaydet | istek | G32 |
| web/gel005.js:151 | form | Bağımsız esin kartını oluştur | istek | G32 |
| web/gel005.js:187 | düğme | «label» | karar | G20 |
| web/gel005.js:194 | düğme | 🚀 Tasarı paketine çevir ve Meczup’la sun | karar | G20 |
| web/hafiza.js:23 | düğme | Seçilenleri onaylı karar olarak yükle | karar | G36 |
| web/hafiza.js:30 | düğme | Yükleme, boş başla | vazgeç | G37 |
| web/hafiza.js:87 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G36 |
| web/hafiza.js:118 | düğme | Düzelt | karar | G36 |
| web/hafiza.js:119 | düğme | Geri al | vazgeç | G37 |
| web/hafiza.js:162 | düğme | Kapsamlı karara taşı | karar | G36 |
| web/hafiza.js:168 | düğme | Not olarak kalsın | vazgeç | G37 |
| web/hafiza.js:190 | düğme | Bağı kaldır | karar | G36 |
| web/hafiza.js:205 | düğme | Bağla | bağlantı | G34 |
| web/hafiza.js:210 | düğme | Bağlama | vazgeç | G37 |
| web/hafiza.js:223 | düğme | Seriye bağla | istek | G32 |
| web/hafiza.js:245 | düğme | Onayla | karar | G36 |
| web/hafiza.js:248 | düğme | Reddet | karar | G36 |
| web/hafiza.js:252 | düğme | Geri al | vazgeç | G37 |
| web/hafiza.js:256 | düğme | Yeniden geçerli yap | karar | G36 |
| web/hafiza.js:273 | form | Kararı onaylayıp kaydet | karar | G36 |
| web/hafiza.js:297 | düğme | Kapat | gezinme | G8 |
| web/hafiza.js:304 | form | Gündeme ekle | istek | G32 |
| web/hafiza.js:378 | düğme | «label» | istek | G32 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G34 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G34 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G37 |
| web/kabul.js:87 | düğme | Kabul / · «…» | gezinme | G19 |
| web/kabul.js:100 | düğme | «glyph» | gezinme | G19 |
| web/kabul.js:180 | düğme | Evet | karar | G13 |
| web/kabul.js:182 | düğme | Hayır | karar | G13 |
| web/kabul.js:184 | düğme | Atla | vazgeç | G15 |
| web/kabul.js:184 | düğme | Sonra | vazgeç | G15 |
| web/kabul.js:185 | düğme | Geri | gezinme | G19 |
| web/kabul.js:196 | düğme | Kabul / · Atölye izliyor «…» | gezinme | G19 |
| web/kabul.js:206 | düğme | ▾ | gezinme | G19 |
| web/kabul.js:216 | düğme | Şimdi sor | istek | G18 |
| web/kabul.js:234 | düğme | Kapat | vazgeç | G15 |
| web/kabul.js:250 | düğme | Raporu kopyala | çıktı | G16 |
| web/kabul.js:265 | düğme | Onayla ve kopyala | karar | G14 |
| web/kabul.js:271 | düğme | Yeniden kopyala | çıktı | G16 |
| web/kabul.js:274 | düğme | GitHub’a gönder | karar | G14 |
| web/kabul.js:280 | düğme | Kapat | vazgeç | G15 |
| web/kabul.js:310 | düğme | Sürdür | istek | G17 |
| web/kabul.js:330 | düğme | Sürdür / Başla | istek | G17 |
| web/kabul.js:332 | düğme | Baştan başla | istek | G17 |
| web/kabul.js:347 | düğme | · «…» | gezinme | G19 |
| web/kayitlar.js:76 | düğme | «note» | istek | G32 |
| web/kayitlar.js:89 | form | Kutuya ekle | istek | G32 |
| web/kayitlar.js:95 | düğme | Listeyi metin olarak kopyala | çıktı | G33 |
| web/kayitlar.js:126 | düğme | Hata taslağı | istek | G32 |
| web/kayitlar.js:134 | düğme | GitHub’a gönder | istek | G32 |
| web/kayitlar.js:139 | düğme | Yeniden aç / Yoksay | karar | G36 |
| web/kayitlar.js:159 | düğme | Bağlantıyı kaldır | bağlantı | G34 |
| web/kayitlar.js:164 | form | Bağla | bağlantı | G34 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G33 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G33 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G37 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G32 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G8 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G8 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G36 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G33 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | istek | G29 |
| web/kurgu.js:69 | düğme | kanıtını JSON indir «…» | çıktı | G12 |
| web/kurgu.js:91 | düğme | ·  sn «…» | istek | G32 |
| web/kurgu.js:122 | düğme | SRT sürelerini denetle ve ilk altyazıyı önizle | istek | G29 |
| web/kurgu.js:145 | düğme | Bu kayıt denemesini iptal et | vazgeç | G37 |
| web/kurgu.js:149 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G32 |
| web/kurgu.js:201 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G32 |
| web/kurgu.js:212 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G36 |
| web/kurgu.js:224 | düğme | Eserdeki WebM dosyasını indir | çıktı | G33 |
| web/kurgu.js:226 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | çıktı | G12 |
| web/kurgu.js:229 | düğme | Eserin dosyalarına git | gezinme | G8 |
| web/kurgu.js:232 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G37 |
| web/kurgu.js:253 | düğme | Gerçek WebM video dosyasını indir | çıktı | G33 |
| web/kurgu.js:255 | düğme | Kaynak ve kodlama manifestini JSON indir | çıktı | G12 |
| web/kurgu.js:278 | düğme | Kayıt kanıtını JSON indir | çıktı | G12 |
| web/kurgu.js:283 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G33 |
| web/kurgu.js:343 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G36 |
| web/kurgu.js:386 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G36 |
| web/masa.js:87 | form | Dosyayı Meczup Havuzuna Bırak | istek | G32 |
| web/masa.js:120 | düğme | 🎬 «…» | istek | G32 |
| web/masa.js:127 | düğme | 🚀 «…» | istek | G32 |
| web/masa.js:140 | düğme | 🚀 Meczup Yönetsin: Uçtan Uca Başlat | karar | G36 |
| web/masa.js:151 | düğme | 💬 Meczup’la Sohbette Konuş | gezinme | G8 |
| web/masa.js:155 | düğme | 📂 Eser Merkezini Aç | gezinme | G8 |
| web/masa.js:186 | düğme | · «…» | istek | G32 |
| web/masa.js:199 | düğme | Eser ekle | istek | G32 |
| web/masa.js:200 | düğme | «work.title» | istek | G32 |
| web/masa.js:210 | düğme | Sil | karar | G36 |
| web/meczup-dialogue.js:128 | düğme | «label» | istek | G32 |
| web/meczup-dialogue.js:169 | düğme | Başlat | karar | G36 |
| web/meczup-dialogue.js:188 | düğme | 🎙 | istek | G32 |
| web/meczup-dialogue.js:290 | düğme | ◉ «…» | istek | G32 |
| web/meczup-dialogue.js:302 | düğme | Son eser () «…» | istek | G32 |
| web/meczup-dialogue.js:307 | düğme | Bu esere geç | gezinme | G8 |
| web/meczup-dialogue.js:309 | düğme | Yeni eser / araştırma | istek | G32 |
| web/meczup-dialogue.js:310 | düğme | Serbest sohbet | vazgeç | G37 |
| web/meczup-dialogue.js:311 | düğme | Meczup seçsin | vazgeç | G37 |
| web/meczup-dialogue.js:349 | düğme | Aç | gezinme | G8 |
| web/meczup-dialogue.js:354 | düğme | Şimdilik değil | vazgeç | G37 |
| web/meczup-dialogue.js:480 | düğme | Yeniden dene | karar | G36 |
| web/meczup-dialogue.js:483 | düğme | Bırak | vazgeç | G37 |
| web/meczup-dialogue.js:561 | form | Meczup’a sohbet mesajı gönder | istek | G32 |
| web/meczup-dialogue.js:617 | düğme | Bu içeriği modele gönder | sonraki · M12 | G25 |
| web/meczup-dialogue.js:624 | düğme | Sohbete dön | gezinme | G8 |
| web/meczup-dialogue.js:674 | düğme | Dosya ekle | istek | G32 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G32 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G32 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G8 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G36 |
| web/pazarlama.js:130 | düğme | Kampanya ekip akışını aç | gezinme | G8 |
| web/pazarlama.js:147 | düğme | Kampanya planını onayla | karar | G36 |
| web/pazarlama.js:148 | düğme | Planı reddet | karar | G36 |
| web/pazarlama.js:161 | form | Kaydı ekle | istek | G32 |
| web/pazarlama.js:165 | düğme | Kampanyayı kapat | karar | G36 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G32 |
| web/personal-studio.js:28 | düğme | İlk eseri ekle | istek | G32 |
| web/personal-studio.js:99 | form | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | istek | G32 |
| web/personal-studio.js:135 | düğme | Geri al | vazgeç | G37 |
| web/personal-studio.js:168 | düğme | İndir: «…» | çıktı | G33 |
| web/personal-studio.js:175 | düğme | İndir: «…» | çıktı | G33 |
| web/personal-studio.js:195 | düğme | ✅ Paketi Onayla (Meczup Mührü) | karar | G36 |
| web/personal-studio.js:203 | düğme | ↩ Düzeltme İste (İlgili Odaya Gönder) | karar | G36 |
| web/personal-studio.js:212 | düğme | ⬆️ Meczup’a Devret (Çok Odalı) | karar | G36 |
| web/personal-studio.js:244 | düğme | Yaratıcı DNA kuralını kaydet | ayar | G35 |
| web/personal-studio.js:248 | düğme | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | istek | G32 |
| web/personal-studio.js:345 | düğme | Gemini / Model bağlantısını kur | bağlantı | G34 |
| web/personal-studio.js:363 | form | Çalışma kapsamını gör | istek | G29 |
| web/personal-studio.js:381 | düğme | Bu kapsamla çalışmaya başla | istek | G32 |
| web/personal-studio.js:426 | düğme | · «…» | istek | G32 |
| web/personal-studio.js:429 | düğme | İş devri paketini indir | çıktı | G12 |
| web/personal-studio.js:433 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G32 |
| web/personal-studio.js:434 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G8 |
| web/personal-studio.js:435 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G8 |
| web/personal-studio.js:436 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G8 |
| web/personal-studio.js:437 | düğme | İzinli dış okuma araçları | gezinme | G8 |
| web/personal-studio.js:438 | düğme | Sanal portföy ve ekstre mutabakatı | gezinme | G8 |
| web/personal-studio.js:462 | düğme | «out.name» | istek | G32 |
| web/personal-studio.js:465 | düğme | Sonucu incele · teslim v «…» | çıktı | G33 |
| web/personal-studio.js:469 | düğme | Düzeltme kapsamını hazırla | istek | G29 |
| web/personal-studio.js:470 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G36 |
| web/personal-studio.js:477 | düğme | Geri al | vazgeç | G37 |
| web/personal-studio.js:483 | düğme | «label» | istek | G32 |
| web/personal-studio.js:500 | form | Seçtiğim kaynağı içe aktar | istek | G32 |
| web/personal-studio.js:508 | form | Seçili bülten dosyasını aktar | istek | G32 |
| web/personal-studio.js:521 | form | Bu görsel kimliği ve referansı kaydet | istek | G32 |
| web/personal-studio.js:539 | form | Sahne tarifini kaydet | istek | G32 |
| web/personal-studio.js:576 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G34 |
| web/personal-studio.js:651 | düğme | Model bağlantılarını düzenle | bağlantı | G34 |
| web/personal-studio.js:651 | düğme | Ses dökümü tarifesini kaydet | ayar | G35 |
| web/personal-studio.js:681 | düğme | · «…» | istek | G32 |
| web/personal-studio.js:694 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G34 |
| web/personal-studio.js:703 | düğme | Bu uzak erişimi iptal et | bağlantı | G34 |
| web/personal-studio.js:711 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G34 |
| web/personal-studio.js:715 | düğme | Anahtarı kopyala | çıktı | G33 |
| web/personal-studio.js:716 | düğme | Anahtarı aktardım | bağlantı | G34 |
| web/personal-studio.js:740 | düğme | Beceri önerisine çevir (Onayla) | karar | G36 |
| web/personal-studio.js:741 | düğme | Adayı reddet | karar | G36 |
| web/personal-studio.js:748 | form | İncelenmek üzere beceri öner | istek | G32 |
| web/personal-studio.js:758 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G35 |
| web/personal-studio.js:766 | form | · / ( / ) | istek | G11 |
| web/personal-studio.js:771 | düğme | Bu içeriği seçili araca gönder | istek | G32 |
| web/personal-studio.js:772 | düğme | «out.name» | istek | G32 |
| web/personal-studio.js:794 | düğme | Şablon: «…» | istek | G32 |
| web/personal-studio.js:799 | düğme | Tek dokunuşla bağlan: «…» | bağlantı | G34 |
| web/personal-studio.js:803 | form | Bu sunucunun okuma araçlarını göster | gezinme | G8 |
| web/personal-studio.js:809 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G35 |
| web/personal-studio.js:821 | form | OAuth PKCE bağlantısı oluştur | bağlantı | G34 |
| web/personal-studio.js:824 | form | OAuth girişini tamamla | bağlantı | G34 |
| web/personal-studio.js:847 | form | Başlangıç sanal bakiyesini belirle | ayar | G35 |
| web/personal-studio.js:849 | form | Bu sanal işlemi kaydet | istek | G32 |
| web/personal-studio.js:851 | form | CSV ekstreyi kayıtlarla karşılaştır | istek | G32 |
| web/project-center.js:43 | düğme | İndir · «…» | çıktı | G33 |
| web/project-center.js:55 | form | «label» | istek | G22 |
| web/project-center.js:79 | düğme | Meczup’la bu eseri yönet | gezinme | G8 |
| web/project-center.js:84 | düğme | Tüm eserler | gezinme | G8 |
| web/project-center.js:135 | düğme | Seçili dosyaları ekle | istek | G32 |
| web/project-center.js:141 | düğme | Yüklemeyi iptal et | vazgeç | G37 |
| web/project-center.js:151 | düğme | ⚡ Uçtan uca zincir & onay paketi | istek | G32 |
| web/project-center.js:152 | düğme | Ekip akışı | gezinme | G8 |
| web/project-center.js:153 | düğme | Rutinler ve karar kutusu | gezinme | G8 |
| web/project-center.js:154 | düğme | Oda erişimini düzenle | gezinme | G8 |
| web/project-center.js:155 | düğme | Kampanyalar ve çıkarımlar | gezinme | G8 |
| web/project-center.js:156 | düğme | Üretim teklifleri | gezinme | G8 |
| web/project-center.js:157 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/project-center.js:158 | düğme | Performans | gezinme | G8 |
| web/project-center.js:159 | düğme | Muhasebe | gezinme | G8 |
| web/project-center.js:160 | düğme | Sağlayıcılar ve biçimler | gezinme | G8 |
| web/project-center.js:197 | düğme | Oda ve ajan dosyalarını ayrıntılı aç | gezinme | G8 |
| web/project-center.js:224 | düğme | Teslim paketini kaydet | istek | G32 |
| web/project-center.js:238 | düğme | Finans ve belge denetimi | gezinme | G8 |
| web/project-center.js:253 | düğme | ✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat | karar | G36 |
| web/project-center.js:276 | düğme | Belge okumasını iptal et | vazgeç | G37 |
| web/project-center.js:304 | düğme | Doğrulanmış ZIP’i geçici indirmeye aç | çıktı | G33 |
| web/project-center.js:319 | düğme | Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı) | karar | G36 |
| web/project-center.js:325 | düğme | Yerel sonucu kurtar (yeni çağrı yapmaz) | istek | G32 |
| web/project-center.js:326 | düğme | Paylaşım kararını iptal et | vazgeç | G37 |
| web/project-center.js:327 | düğme | Bu kayıtlı sonucu yerelden kurtar | istek | G32 |
| web/project-center.js:328 | düğme | Bu paylaşım kararını iptal et | vazgeç | G37 |
| web/project-center.js:365 | düğme | Fırsata bağla | karar | G36 |
| web/project-center.js:376 | düğme | Fırsatları göreve / kampanyaya çevir | gezinme | G8 |
| web/project-center.js:380 | düğme | İlgili eseri ve kararı aç | gezinme | G8 |
| web/project-center.js:380 | düğme | Okundu | vazgeç | G21 |
| web/project-center.js:380 | düğme | Bir saat ertele | vazgeç | G21 |
| web/project-center.js:383 | düğme | «label» | karar | G23 |
| web/project-center.js:393 | düğme | Yerel kullanım ölçümünü sil | istek | G32 |
| web/project-center.js:398 | düğme | Esere dön | gezinme | G8 |
| web/project-center.js:419 | düğme | Rutinler ve kaynaklar | gezinme | G8 |
| web/project-center.js:420 | düğme | Sağlayıcı durumları | gezinme | G8 |
| web/suno.js:26 | düğme | Bu ay devam et / Onayla ve üret | karar | G36 |
| web/suno.js:28 | düğme | İptal | vazgeç | G37 |
| web/suno.js:31 | düğme | «option.label» | istek | G32 |
| web/suno.js:33 | düğme | İptal | vazgeç | G37 |
| web/suno.js:38 | düğme | Sözleri kopyala | çıktı | G33 |
| web/suno.js:40 | düğme | Tarzı kopyala | çıktı | G33 |
| web/suno.js:42 | düğme | Tamam | vazgeç | G37 |
| web/suno.js:46 | düğme | Suno’yu bağla | bağlantı | G34 |
| web/suno.js:52 | düğme | Sürüm ’i indir «…» | çıktı | G33 |
| web/suno.js:57 | düğme | Şimdilik değil | vazgeç | G37 |
| web/suno.js:59 | düğme | «out.name» | istek | G32 |
| web/suno.js:60 | düğme | Geri al | vazgeç | G37 |
| web/suno.js:61 | düğme | Tamam | vazgeç | G37 |
| web/suno.js:63 | düğme | Tamam | vazgeç | G37 |
| web/suno.js:77 | düğme | «out.name» | istek | G32 |
| web/suno.js:78 | düğme | Geri al | vazgeç | G37 |
| web/suno.js:79 | düğme | Tamam | vazgeç | G37 |
| web/suno.js:101 | düğme | Bağlantıyı kaldır | bağlantı | G34 |
| web/suno.js:105 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G34 |
| web/suno.js:120 | düğme | Şimdilik değil | vazgeç | G37 |
| web/telefon-teslim.js:54 | düğme | Teslim v incele «…» | çıktı | G33 |
| web/telefon-teslim.js:68 | düğme | Teslim listesine dön | gezinme | G8 |
| web/telefon-teslim.js:69 | düğme | Güncel teslimi yeniden aç | gezinme | G8 |
| web/telefon-teslim.js:114 | düğme | Dosyayı incele · «…» | çıktı | G33 |
| web/telefon-teslim.js:138 | düğme | İndir · «…» | çıktı | G33 |
| web/telefon-teslim.js:168 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G26 |
| web/telefon-teslim.js:175 | form | İncelediğim v teslimini onayla «…» | karar | G36 |
| web/telefon-teslim.js:184 | form | Bu sürüm için düzeltme iste | karar | G36 |
| web/telefon.js:39 | düğme | Geri al / Tamam | vazgeç | G37 |
| web/telefon.js:45 | düğme | Ekle | karar | G36 |
| web/telefon.js:46 | düğme | Hayır | karar | G36 |
| web/telefon.js:51 | düğme | Tamam | vazgeç | G37 |
| web/telefon.js:102 | düğme | Düzeltmeyi gönder | karar | G36 |
| web/telefon.js:125 | düğme | Onayla | karar | G36 |
| web/telefon.js:127 | düğme | Düzelt | karar | G36 |
| web/telefon.js:151 | düğme | Yeniden dene | karar | G36 |
| web/telefon.js:152 | düğme | Geri al | vazgeç | G37 |
| web/telefon.js:160 | düğme | Teslim v incele «…» | çıktı | G33 |
| web/telefon.js:173 | düğme | Onayla | karar | G36 |
| web/telefon.js:178 | düğme | İptal et | vazgeç | G37 |
| web/telefon.js:199 | düğme | Onayla | karar | G36 |
| web/telefon.js:200 | düğme | Reddet | karar | G36 |
| web/telefon.js:211 | düğme | Yanıtla | karar | G36 |
| web/telefon.js:213 | düğme | Kapat | gezinme | G8 |
| web/telefon.js:221 | düğme | Onayla ve başlat | karar | G36 |
| web/telefon.js:223 | düğme | Ertele | vazgeç | G37 |
| web/telefon.js:224 | düğme | Reddet | karar | G36 |
| web/telefon.js:232 | düğme | Onayla | karar | G36 |
| web/telefon.js:233 | düğme | Kapat | gezinme | G8 |
| web/telefon.js:241 | düğme | Onayla | karar | G36 |
| web/telefon.js:242 | düğme | Reddet | karar | G36 |
| web/telefon.js:250 | düğme | Uygula | karar | G36 |
| web/telefon.js:252 | düğme | Hayır | karar | G36 |
| web/telefon.js:295 | düğme | Bildirimleri aç | bağlantı | G34 |
| web/yedek.js:29 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G34 |
| web/yedek.js:52 | düğme | · ZIP hazırla «…» | bağlantı | G34 |
| web/index.html:49 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G8 |
| web/index.html:50 | düğme | Model durumu… #model-status | gezinme | G8 |
| web/index.html:58 | düğme | Bağlan | bağlantı | G34 |
| web/index.html:66 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G34 |
| web/index.html:70 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G34 |
| web/index.html:73 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G34 |
| web/index.html:74 | düğme | Kapat | gezinme | G8 |
| web/index.html:82 | düğme | Meczup | gezinme | G8 |
| web/index.html:83 | düğme | Onay 0 | gezinme | G8 |
| web/index.html:87 | düğme | ☀Bugün #open-today | gezinme | G8 |
| web/index.html:103 | düğme | Görevler #open-tasks | gezinme | G8 |
| web/index.html:104 | düğme | Eserler #open-works | gezinme | G8 |
| web/index.html:105 | düğme | Meczup’un Hafızası #open-guide | gezinme | G8 |
| web/index.html:106 | düğme | Esin Atlası #open-atlas | gezinme | G8 |
| web/index.html:107 | düğme | Gelişim #open-development | gezinme | G8 |
| web/index.html:108 | düğme | Yayın takvimi #open-publication | gezinme | G8 |
| web/index.html:111 | düğme | Bir hedef üzerinde çalış #start-personal-work | istek | G32 |
| web/index.html:116 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G8 |
| web/index.html:116 | düğme | Odaya görev ver #assign-room | istek | G32 |
| web/index.html:116 | düğme | Odayla konuş #room-chat | gezinme | G8 |
| web/index.html:116 | düğme | Kampanyalar #room-marketing | gezinme | G8 |
| web/index.html:116 | düğme | Performans #room-analysis | gezinme | G8 |
| web/index.html:116 | düğme | Eser muhasebesi #room-ledger | gezinme | G8 |
| web/index.html:119 | düğme | Meczup #graph-hub | gezinme | G8 |
| web/index.html:132 | düğme | Tüm tarihler #agent-clear-date | gezinme | G8 |
| web/index.html:135 | düğme | Bu ajana görev ver #assign-agent | istek | G32 |
| web/index.html:136 | düğme | Sohbet et #agent-chat | gezinme | G8 |
| web/index.html:150 | düğme | Kaldır #clear-agent | karar | G36 |
| web/index.html:168 | düğme | Meczup’a gönder | istek | G32 |
| web/index.html:175 | düğme | ⚙Ayarlar #open-settings | gezinme | G8 |
| web/index.html:181 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G34 |
| web/index.html:202 | düğme | ZIP yedeği al #device-backup | bağlantı | G34 |
| web/index.html:203 | düğme | Sunucuyu durdur #device-stop | bağlantı | G34 |
| web/index.html:206 | düğme | Model ve platform bağlantıları #open-connections | gezinme | G8 |
| web/index.html:207 | düğme | Google raporları #open-google-reports | gezinme | G8 |
| web/index.html:208 | düğme | Kurallar ve kurulum #open-setup | gezinme | G8 |
| web/index.html:209 | düğme | Yönetim #open-management | gezinme | G8 |
| web/index.html:210 | düğme | Haftalık plan #open-weekly | gezinme | G8 |
| web/index.html:211 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G8 |
| web/index.html:217 | düğme | Meczup’la konuş | gezinme | G8 |
| web/index.html:218 | düğme | İş Akışı | gezinme | G8 |
| web/index.html:219 | düğme | Notlar | gezinme | G8 |
| web/index.html:224 | düğme | Dosya ekle #bottom-file | istek | G32 |
| web/index.html:226 | düğme | Sohbeti aç | gezinme | G8 |
| web/index.html:227 | düğme | Yeni talimat #toggle-composer | istek | G32 |
| web/index.html:231 | düğme | Ekip akışları #open-workflows | gezinme | G8 |
| web/index.html:236 | düğme | Kaydet | istek | G32 |
| web/index.html:243 | düğme | Tümü | gezinme | G8 |
| web/index.html:243 | düğme | Onaylar | gezinme | G8 |
| web/index.html:248 | düğme | Kapat #desk-close | gezinme | G8 |
| web/index.html:55 | form | #login | bağlantı | G5 |
| web/index.html:61 | pencere | #phone-pairing | sonraki · M17 | G3 |
| web/index.html:74 | form | #? | sonraki · M17 | G6 |
| web/index.html:149 | form | #task-form | istek | G7 |
| web/index.html:223 | form | #bottom-brief | istek | G7 |
| web/index.html:234 | form | #note-form | istek | G7 |
| web/index.html:246 | pencere | #desk-dialog | sonraki · M17 | G3 |
