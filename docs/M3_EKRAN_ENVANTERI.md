# M3 · Ekran envanteri

Bu dosya `python3 scripts/ekran_envanteri.py --md` ile üretilir; elle düzenleme. Kararlar `docs/m3_ekran_kararlari.json` içinde; `tablet/test/test_m3_ekran_envanteri.py` her öğenin sınıflandığını ve kaldırılanların geri gelmediğini denetler.

Toplam **712** öğe (düğme, form, pencere, tarayıcı onay penceresi); M3'ten bu yana **74** öğe kalktı.

Sahibin karşısına çıkan öğe sayısı yalnız azalabilir (M3b, sahip 21:35): M3 sonu (6db7f1d) **756** → M3b-2 **727** → M3b-3 **725** → M3b-4 **722** → M3b-5b **717** → M4 **714** → M6 **713** → M7 **712**.

| Karar | Sayı | Anlamı |
|---|---|---|
| karar | 159 | Sahibin yargısı (onay, ret, düzeltme, yayın, harcama, silme, geri alınamaz iş). İ1'e göre ekranda kalır. |
| istek | 173 | Sahibin kendi başlattığı iş (görev, mesaj, dosya, not, yeni eser, kendi girdiği kayıt). Kalır. |
| vazgeç | 65 | Geri al / Tamam / Şimdilik değil / İptal: İ1'in tek dokunuşla geri alma deseni. Kalır. |
| gezinme | 127 | Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. |
| bağlantı | 54 | Hesap, anahtar, parola, eşleştirme: kimlik bilgisi sahipte, Atölye kendisi giremez. Kalır. |
| ayar | 22 | Sahibin kalıcı tercihi (eşik, kural, dublaj, takvim günü, tarama konusu). Kalır. |
| çıktı | 50 | İzle, oynat, indir, kopyala: sahibin çıktıyı kendi kullanması. Kalır. |
| sonraki | 33 | Sıradaki bir maddenin kapsamında; ne olacağı gerekçede yazılı. |
| otomatik-adayı | 29 | Otomatiğe alınmalı ama bağlı olduğu ekran sıradaki bir maddede yeniden kuruluyor; madde numarası ve ne olacağı gerekçede. |

| Sonraki madde | Sayı |
|---|---|
| M10 | 10 |
| M11 | 29 |
| M12 | 4 |
| M13 | 9 |
| M17 | 6 |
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

## Gerekçeler

- **G1** · sonraki · M8: window.confirm Android kabuğunda görünmüyor; sayfa içi onay satırına dönecek.
- **G2** · sonraki · M17: Açılır pencere (İ3). Atölye araçlarının hepsi tek pencerede (desk-dialog) açılıyor; ajan balonu ve sohbet çerçevesi sürüklenen pencere. Sayfa içi panele dönecek (yeni madde M17).
- **G3** · karar: M3b-3: platform cevabı belirsiz yayında sahibin gözü (platform API'si teslimi doğrulamadı). Eski dört alanlı form (sonuç, bağlantı, not, onay kutusu) yerine iki dokunuş; dokunuş teyit, not Atölye'nin kaydı.
- **G4** · bağlantı: Cihaz kodu girişi: kimlik bilgisi sahipte.
- **G5** · sonraki · M17: Telefon eşleştirme penceresinin kapatma formu (açılır pencere, İ3).
- **G6** · istek: Sahibin talimat, sohbet ve not kutusu.
- **G7** · sonraki · M10: Eski Gelişim ekranının girişi; M10'da kalkar ya da güncel duruma bağlanır.
- **G8** · gezinme: Bölüm açma, geri dönme, sekme. İş yapmaz; kalır. (Eser içindekiler M11'de sadeleşir, pencereler M17'de sayfa içine iner.)
- **G9** · istek: Flow'da üretilecek sahneyi seçme (sahibin kendi Flow üretimi).
- **G10** · çıktı: Önceki odadan devralınan dosyayı indirme. Kalır.
- **G11** · istek: Sahibin izin verdiği MCP aracını çalıştırma formu (etiket aracın adıdır).
- **G12** · sonraki · M11: Geliştirici çıktısı (kanıt, manifest, tanı, devir). Eser ekranında ana görünümden çıkıp 'Diğer'e iner.
- **G13** · karar: M7: kabul adımında sahibin yargısı. S29'dan beri yalnız sahipte kalan adımlar (bağlantılar, tek ekran bakışı) ve gerçek işte yaşanan olaylar sorulur; M7'den beri oturum açılmadan önceki kayıtlar (eski sürümün deneme verisi) olay sayılmaz, yargı istemez.
- **G14** · karar: M7: 'Hayır' denen adımın hata taslağı dışarı gidecek; tek dokunuş sahibin onayı (D14(f)).
- **G15** · vazgeç: M7: Atla (bu adım bana uymuyor) / Sonra (liste sonunda yeniden gelir) / Kapat (bitiş paneli ya da hata taslağı): tek dokunuşla bırakma.
- **G16** · çıktı: M7: kabul raporunu ya da onaylı taslağı sahip kendisi kullanır.
- **G17** · istek: M7: yeni sürümün ilk açılışında oturum kendisi açılır (Bugün'deki 'Başla' kalktı). Sürdür yalnız sahibin duraklattığı oturum için (Bugün kartı yalnız o zaman çıkar; Yönetim'de de); Başla yalnız bu sürüm kabul edildikten sonra yeniden yürütmek, Baştan başla yarım oturumu kapatıp yenisini açmak için (onay penceresi M8'de).
- **G18** · istek: M7: izlenen adım (henüz yaşanmamış olay ya da bekleyen denetim) kendiliğinden sorulmaz; sahip isterse şimdi cevaplar — ör. kullanmayacağı bir özelliği Atla ile kapatıp kabulü bitirmek.
- **G19** · gezinme: M7: kayan panelin hapı (küçült/aç), kenar değiştir, Duraklat (erteleme: eski 'Şimdilik değil'in karşılığı), Geri ve Yönetim'deki adım listesinde adıma gitme: iş yapmaz.
- **G20** · sonraki · M10: Eski Gelişim ekranı: M10'da kalkar ya da güncel duruma (S28 + Sonraki tur) bağlanır.
- **G21** · vazgeç: M6: kaynak başına 'Kaynak olayı' kartları kalktı (Bugün'de ve Rutinler'de tek satır). Okundu / Bir saat ertele yalnız sahibin kendi hatırlatmasında, son başvuru uyarısında ve rutin özetinde kalır: bildirimi kapatma ya da erteleme.
- **G22** · otomatik-adayı · M11: Ham iş kuyruğu denetimi (Duraklat / Devam et / İptal et / Yeniden dene, kuyruğu elle işle): iç adım. Kuyruk arka planda işleniyor; M11'de 'Diğer'e iner, elle işleme kalkar.
- **G23** · sonraki · M12: Sonucu belirsiz istek (çift ücret riski) için güvenli tekrar sorgusu; M12'de 'Yarım kalan' tek satıra ve 'yeniden dene'ye iner.
- **G24** · sonraki · M12: Ek dosyanın modele gönderimi için açık onay (kişisel eser ücretsiz katmana gitmez kuralı). M12'de onay kartı ne/kimden/neden gösterir.
- **G25** · sonraki · M12: Cevabı alınamayan kararın güvenli tekrar sorgusu (çift karar riski); kendiliğinden tekrar M13 olay akışıyla gelir.
- **G26** · otomatik-adayı · M13: Telefon teslim listesi kendiliğinden yenilenmiyor; M13'te değişiklik damgasıyla kendisi yenilenir, düğme kalkar.
- **G27** · otomatik-adayı · M13: Elle yenileme. Bu görünümlerin kendiliğinden yenilenen bir karşılığı henüz yok; M13'te olay tabanlı yenilemeyle düğme kalkar.
- **G28** · otomatik-adayı · M11: İki adımlı 'önce önizle, sonra onayla' akışının ilk adımı. Önizleme kendiliğinden gösterilip tek onaya inmeli; eser ekranı M11'de yeniden kurulurken birleşir.
- **G29** · karar: M3-soru (2): Yalnız ücretli çağrıda (ücretli model, ücretli oda denetimi) ya da eser bağlamı ve kitap metni giderken görünür: harcama ve eser metni sahibin yargısı. Ücretsiz katmanda (0 $) görünmez; arayüz önizlemesiz çalıştırır, sunucu onay istemez (free_tier_call).
- **G30** · istek: M3-soru (2): Oda sohbetinde yalnız sahibin kendisinin açtığı "Göndermeden önce bağlamı ayrı önizle" ayarıyla görünür (varsayılan kapalı; mesaj doğrudan gider). Sahibin istediği önizleme.
- **G31** · istek: Sahibin kendi başlattığı iş, kendi girdiği kayıt ya da seçim. Kalır; eser ekranındakiler M11'de 'sıradaki iş / dosyalar / durum' dışında 'Diğer'e iner.
- **G32** · çıktı: Sahibin çıktıyı izlemesi, indirmesi ya da kopyalaması. Kalır.
- **G33** · bağlantı: Hesap, anahtar, parola, eşleştirme, cihaz: kimlik bilgisi ya da cihaz kararı sahipte. Kalır.
- **G34** · ayar: Sahibin kalıcı tercihi: eşik, kural, bütçe sınırı, güven, izin, takvim günü, tarama konusu, dublaj. Kalır (güven/izin İ1'in 'güveniyorum dediğinde onay kalksın' kuralının anahtarıdır).
- **G35** · karar: Sahibin yargısı: onay, ret, düzeltme, harcama ya da iş başlatma, silme, durdurma, yayın. İ1'e göre ekranda kalır (S28 dokunuş sayacı bunları sayar; tekrar edenler M4'te güven/otomatik önerisine döner).
- **G36** · vazgeç: Geri al / Tamam / vazgeç: İ1'in tek dokunuşla geri alma ya da 'hayır' seçeneği. Kalır.

## Öğeler

| Yer | Tür | Etiket | Karar | Gerekçe |
|---|---|---|---|---|
| web/atolye.js:224 | düğme | Yeni çalışmayı başlat | karar | G35 |
| web/atolye.js:288 | düğme | Ekip teslimi · «…» | istek | G31 |
| web/atolye.js:305 | düğme | Öneriyi onayla | karar | G35 |
| web/atolye.js:306 | düğme | Düzeltme iste | karar | G35 |
| web/atolye.js:308 | düğme | Kaldığı yerden dene | karar | G35 |
| web/atolye.js:644 | pencere | deskDialog | sonraki · M17 | G2 |
| web/atolye.js:648 | pencere | agentBubble | sonraki · M17 | G2 |
| web/atolye.js:754 | düğme | Planı ve ek oda Gemini denetimini onayla / Bu bağlamla görevi aç | karar | G29 |
| web/atolye.js:907 | düğme | «boş» | istek | G31 |
| web/atolye.js:951 | düğme | «boş» | istek | G31 |
| web/atolye.js:1016 | düğme | «boş» | istek | G31 |
| web/atolye.js:1246 | düğme | Fırsat takibini aç | gezinme | G8 |
| web/atolye.js:157 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/automation-studio.js:56 | form | Bu ay için tek seferlik aşım onayı ver | ayar | G34 |
| web/automation-studio.js:80 | form | Otomasyon kurallarını kaydet | ayar | G34 |
| web/automation-studio.js:123 | form | Uzak telefon adresini kaydet | bağlantı | G33 |
| web/automation-studio.js:131 | düğme | Telefon eşleştirme ve QR ekranını aç | bağlantı | G33 |
| web/automation-studio.js:199 | düğme | Oda eşlemesini kaydet | istek | G31 |
| web/automation-studio.js:204 | düğme | Ana hesap yap | bağlantı | G33 |
| web/automation-studio.js:210 | düğme | Bağlantıyı kopar | bağlantı | G33 |
| web/automation-studio.js:230 | form | Tarayıcıda tek tıkla bağlan | bağlantı | G33 |
| web/automation-studio.js:266 | form | Hesabı kalıcı olarak ekle | bağlantı | G33 |
| web/automation-studio.js:510 | düğme | Kaldır | karar | G35 |
| web/automation-studio.js:529 | form | Gündem kaynağı ekle | ayar | G34 |
| web/automation-studio.js:551 | düğme | ✅ Onayla ve Odada Başlat | karar | G35 |
| web/automation-studio.js:560 | düğme | ⏸ Ertele | vazgeç | G36 |
| web/automation-studio.js:565 | düğme | ✕ Reddet | karar | G35 |
| web/automation-studio.js:590 | form | Takvime özel gün ekle | ayar | G34 |
| web/automation-studio.js:613 | düğme | Uzman önerisini onayla | karar | G35 |
| web/automation-studio.js:619 | düğme | Şimdilik kalsın | vazgeç | G36 |
| web/automation-studio.js:663 | düğme | Reels MP4 indir / 9:16 Kartı indir | çıktı | G32 |
| web/automation-studio.js:669 | düğme | ✅ Onayla ve Takvime Al | karar | G35 |
| web/automation-studio.js:679 | düğme | ✕ Reddet | karar | G35 |
| web/automation-studio.js:717 | düğme | Onayla ve Yanıtla | karar | G35 |
| web/automation-studio.js:723 | düğme | Kapat | gezinme | G8 |
| web/automation-studio.js:742 | form | Taslak oluştur | istek | G31 |
| web/automation-studio.js:802 | düğme | Reels MP4 indir / 9:16 Meczup Kartını indir | çıktı | G32 |
| web/automation-studio.js:817 | düğme | ✅ Onayla ve Takvime Al | karar | G35 |
| web/automation-studio.js:826 | düğme | ↩ Düzeltme İste | karar | G35 |
| web/automation-studio.js:836 | düğme | ✕ Reddet | karar | G35 |
| web/automation-studio.js:872 | düğme | ✅ Onayla ve Odada Başlat | karar | G35 |
| web/automation-studio.js:881 | düğme | ⏸ Ertele | vazgeç | G36 |
| web/automation-studio.js:889 | düğme | ✕ Reddet | karar | G35 |
| web/automation-studio.js:916 | düğme | ✅ Beceri Önerisini Onayla | karar | G35 |
| web/automation-studio.js:924 | düğme | ✕ Reddet | karar | G35 |
| web/automation-studio.js:951 | düğme | ✅ Onayla ve Yanıtla | karar | G35 |
| web/automation-studio.js:957 | düğme | Kapat | gezinme | G8 |
| web/automation-studio.js:979 | düğme | ✅ Uzman önerisini onayla | karar | G35 |
| web/automation-studio.js:985 | düğme | Şimdilik kalsın | vazgeç | G36 |
| web/automation-studio.js:1029 | form | Eser ayarını elle kaydet | ayar | G34 |
| web/automation-studio.js:1054 | düğme | Eski kalkana dön (tam metin kapalı) | ayar | G34 |
| web/automation-studio.js:1061 | düğme | Otomatik kurala dön | ayar | G34 |
| web/automation-studio.js:1077 | düğme | Dublajı kapat / Dublajı aç | ayar | G34 |
| web/automation-studio.js:1078 | düğme | Varsayılana dön | ayar | G34 |
| web/automation-studio.js:1089 | form | Global dublaj ses kaydı üret (WAV) | karar | G35 |
| web/automation-studio.js:1102 | düğme | WAV indir | çıktı | G32 |
| web/automation-studio.js:1121 | düğme | Geri al | vazgeç | G36 |
| web/automation-studio.js:1159 | düğme | Tüm platformlarda güven | ayar | G34 |
| web/automation-studio.js:1161 | düğme | Güveni geri çek | ayar | G34 |
| web/automation-studio.js:1167 | düğme | Yeniden güven | ayar | G34 |
| web/automation-studio.js:1198 | düğme | Kaldır | karar | G35 |
| web/automation-studio.js:1205 | form | Kalıp ekle | ayar | G34 |
| web/automation-studio.js:1215 | form | Eşiği kaydet | ayar | G34 |
| web/calisma.js:39 | düğme | «label» | istek | G31 |
| web/calisma.js:53 | düğme | Son eser () «…» | istek | G31 |
| web/calisma.js:59 | düğme | Başka eser · Başlat | karar | G35 |
| web/calisma.js:61 | düğme | Yeni eser / araştırma | istek | G31 |
| web/calisma.js:109 | düğme | ← «…» | gezinme | G8 |
| web/calisma.js:148 | form | Eseri güncelle / Eseri oluştur | istek | G31 |
| web/calisma.js:210 | düğme | «boş» | istek | G31 |
| web/calisma.js:263 | düğme | Tüm eserler | gezinme | G8 |
| web/calisma.js:263 | düğme | Oda erişimini düzenle | gezinme | G8 |
| web/calisma.js:264 | düğme | Ekip akışı | gezinme | G8 |
| web/calisma.js:265 | düğme | Kampanyalar ve çıkarımlar | gezinme | G8 |
| web/calisma.js:266 | düğme | Üretim teklifleri | gezinme | G8 |
| web/calisma.js:267 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/calisma.js:268 | düğme | Performans | gezinme | G8 |
| web/calisma.js:269 | düğme | Muhasebe | gezinme | G8 |
| web/calisma.js:276 | düğme | İndir | çıktı | G32 |
| web/calisma.js:280 | form | Dosyayı ekle | istek | G31 |
| web/calisma.js:288 | form | Bağlantıyı ekle | istek | G31 |
| web/calisma.js:294 | düğme | «roomNames[room]» | istek | G31 |
| web/calisma.js:377 | form | Değişikliği onayla | karar | G35 |
| web/calisma.js:391 | düğme | Sohbete dön | gezinme | G8 |
| web/calisma.js:406 | form | İş tanımını onaya sun | karar | G35 |
| web/calisma.js:420 | form | Kural önerisini hazırla | istek | G31 |
| web/calisma.js:436 | düğme | Sohbete dön | gezinme | G8 |
| web/calisma.js:448 | form | Bu eser için izni kapat / Bu eser için izin ver | ayar | G34 |
| web/calisma.js:467 | form | Yeni beceriyi onaya sun | karar | G35 |
| web/calisma.js:488 | form | Beceriyi onayla ve bu eserde etkinleştir | karar | G35 |
| web/calisma.js:535 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G27 |
| web/calisma.js:548 | düğme | Ajan iş tanımı ve kurallar | gezinme | G8 |
| web/calisma.js:550 | düğme | Ajanın beceri kataloğu ve izinleri | gezinme | G8 |
| web/calisma.js:553 | düğme | Görev ver | istek | G31 |
| web/calisma.js:595 | form | Kaydı onayla | karar | G35 |
| web/calisma.js:616 | düğme | Yeni hafıza kaydı | istek | G31 |
| web/calisma.js:616 | düğme | Karar olarak kaydet | istek | G31 |
| web/calisma.js:621 | düğme | Yeni sürüm kaydet | istek | G31 |
| web/calisma.js:767 | düğme | Düzeltmeyi kurala dönüştür | karar | G35 |
| web/calisma.js:769 | düğme | Yanıttan beceri taslağı çıkar | istek | G31 |
| web/calisma.js:772 | düğme | Karar olarak kaydet | istek | G31 |
| web/calisma.js:776 | düğme | Yayın taslağına al | istek | G31 |
| web/calisma.js:779 | düğme | Kampanya taslağına al | istek | G31 |
| web/calisma.js:783 | düğme | Yanıtı ajan klasörüne kaydet | istek | G31 |
| web/calisma.js:786 | form | Dosyayı kaydet | istek | G31 |
| web/calisma.js:796 | düğme | Üretim teklifine al | istek | G31 |
| web/calisma.js:799 | düğme | Yanıtı teslim için düzenle | istek | G31 |
| web/calisma.js:802 | form | Bu metni onaya sun | karar | G35 |
| web/calisma.js:832 | düğme | «boş» | istek | G31 |
| web/calisma.js:837 | düğme | Gemini bağla | bağlantı | G33 |
| web/calisma.js:845 | düğme | @ «…» | istek | G31 |
| web/calisma.js:935 | form | Gönder | istek | G31 |
| web/calisma.js:962 | düğme | Çıkar | istek | G31 |
| web/calisma.js:975 | düğme | Gemini’ye gönder | istek | G30 |
| web/calisma.js:981 | düğme | Vazgeç | vazgeç | G36 |
| web/calisma.js:1026 | düğme | «directLabel» | istek | G31 |
| web/calisma.js:1100 | düğme | Coinbase fiyatını getir | istek | G31 |
| web/calisma.js:1106 | form | Sanal işlemi kaydet | istek | G31 |
| web/calisma.js:1118 | düğme | Portföyü yenile | otomatik-adayı · M13 | G27 |
| web/calisma.js:1141 | form | Geçmiş veride dene | istek | G31 |
| web/calisma.js:1165 | form | Arama ifadesini Crossref’e gönder | istek | G31 |
| web/calisma.js:1170 | düğme | Kaynak notu oluştur | istek | G31 |
| web/calisma.js:1192 | düğme | Kaynak notu oluştur | istek | G31 |
| web/calisma.js:1213 | düğme | Tüm piyasa ve rutin kaynaklarını yönet | gezinme | G8 |
| web/calisma.js:1259 | form | YouTube kanalını doğrula | bağlantı | G33 |
| web/calisma.js:1272 | düğme | YouTube bağlantısını kaldır | bağlantı | G33 |
| web/calisma.js:1287 | form | YouTube’a özel yükle | istek | G31 |
| web/calisma.js:1338 | form | hesabını doğrula «…» | bağlantı | G33 |
| web/calisma.js:1354 | düğme | Bağlantıyı kaldır | bağlantı | G33 |
| web/calisma.js:1377 | düğme | Tüm yayınlara dön | gezinme | G8 |
| web/calisma.js:1378 | düğme | Yönetime dön | gezinme | G8 |
| web/calisma.js:1387 | form | Gemini anahtarını kaydet ve etkinleştir | bağlantı | G33 |
| web/calisma.js:1404 | form | Ücretli anahtarı kaydet | bağlantı | G33 |
| web/calisma.js:1417 | düğme | Ücretli anahtarı kaldır | bağlantı | G33 |
| web/calisma.js:1424 | düğme | Kayıtlı Gemini anahtarını kaldır | bağlantı | G33 |
| web/calisma.js:1433 | form | X hesabını doğrula | bağlantı | G33 |
| web/calisma.js:1441 | düğme | X bağlantısını kaldır | bağlantı | G33 |
| web/calisma.js:1558 | form | Onaya gönder | karar | G35 |
| web/calisma.js:1616 | düğme | Önceki yayın kaydını aç | gezinme | G8 |
| web/calisma.js:1647 | düğme | Zamanlanan özel yüklemeyi onayla / Reels’in Instagram’da yayımlanmasını onayla / Videonun TikTok gelen kutusuna gönderilmesini onayla / Bu gönderinin otomatik yayınını onayla / Bu taslağı onayla | karar | G35 |
| web/calisma.js:1657 | düğme | Düzenle | istek | G31 |
| web/calisma.js:1662 | düğme | İşlemi yeniden sıraya al | karar | G35 |
| web/calisma.js:1669 | düğme | İptal et | vazgeç | G36 |
| web/calisma.js:1688 | düğme | Buldum | karar | G3 |
| web/calisma.js:1688 | düğme | Bulamadım | karar | G3 |
| web/calisma.js:1692 | düğme | Yeni taslağa kopyala | çıktı | G32 |
| web/calisma.js:1702 | form | Yayın bağlantısını kaydet | istek | G31 |
| web/calisma.js:1713 | düğme | Yeni taslak üretimini durdur | karar | G35 |
| web/calisma.js:1755 | form | Fırsatı kaydet | istek | G31 |
| web/calisma.js:1802 | düğme | Kartı düzenle | istek | G31 |
| web/calisma.js:1812 | düğme | Görev aç | gezinme | G8 |
| web/calisma.js:1815 | düğme | Mevcut kampanya görevini aç | gezinme | G8 |
| web/calisma.js:1816 | düğme | Arşivden çıkar / Arşivle | karar | G35 |
| web/calisma.js:1853 | form | Kampanya görevini aç | gezinme | G8 |
| web/calisma.js:1895 | form | Veriyi getir | istek | G31 |
| web/calisma.js:1912 | düğme | Yanıt taslağı hazırla / Pazarlamada değerlendir | karar | G35 |
| web/calisma.js:1980 | düğme | Kaydet | istek | G31 |
| web/calisma.js:1981 | düğme | Hayır | karar | G35 |
| web/calisma.js:1986 | düğme | Geri al / Tamam | vazgeç | G36 |
| web/calisma.js:1997 | düğme | Ekle | karar | G35 |
| web/calisma.js:1998 | düğme | Hayır | karar | G35 |
| web/calisma.js:2003 | düğme | Tamam | vazgeç | G36 |
| web/calisma.js:2050 | düğme | «boş» | istek | G31 |
| web/calisma.js:2071 | düğme | Yeniden dene | karar | G35 |
| web/calisma.js:2079 | düğme | Geri al | vazgeç | G36 |
| web/calisma.js:2087 | düğme | Daha az göster / Tümünü göster | gezinme | G8 |
| web/calisma.js:2117 | düğme | Uygula | karar | G35 |
| web/calisma.js:2117 | düğme | Hayır | karar | G35 |
| web/calisma.js:2135 | düğme | Sohbet olarak kalsın | vazgeç | G36 |
| web/calisma.js:2140 | düğme | Başlat | karar | G35 |
| web/calisma.js:2256 | düğme | Bağlantıyı kaldır | bağlantı | G33 |
| web/calisma.js:2258 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G33 |
| web/calisma.js:2270 | düğme | Suno briefini indir | çıktı | G32 |
| web/calisma.js:2292 | düğme | Müzik çıktısını indir | çıktı | G32 |
| web/calisma.js:2293 | düğme | Üretim durumunu kontrol et | otomatik-adayı · M13 | G27 |
| web/calisma.js:2297 | düğme | Yerel müzik kaydını kurtar | istek | G31 |
| web/calisma.js:2359 | form | Onaylı sürümü devret / Görevi aç | karar | G35 |
| web/calisma.js:2408 | düğme | Adımı aç | gezinme | G8 |
| web/calisma.js:2429 | düğme | Son başarılı dosyayı indir | çıktı | G32 |
| web/calisma.js:2433 | düğme | İşlem çıktısını indir | çıktı | G32 |
| web/calisma.js:2437 | düğme | Hata / Yeniden dene / İşlemi başlat | karar | G35 |
| web/calisma.js:2452 | düğme | Bu denemeyi onayla ve başlat | karar | G35 |
| web/calisma.js:2456 | düğme | Vazgeç | vazgeç | G36 |
| web/calisma.js:2498 | form | Kaynak ses aralığını sabitle | istek | G31 |
| web/calisma.js:2502 | düğme | Ajan iş tanımı ve kurallar | gezinme | G8 |
| web/calisma.js:2523 | düğme | Onaylı sesi indir | çıktı | G32 |
| web/calisma.js:2524 | düğme | Kampanya planı ve sonuçlar | gezinme | G8 |
| web/calisma.js:2527 | düğme | görevini aç «…» | istek | G31 |
| web/calisma.js:2539 | düğme | Devralınan dosya | çıktı | G10 |
| web/calisma.js:2554 | düğme | Paket dosyasını indir · «…» | çıktı | G32 |
| web/calisma.js:2559 | düğme | Sürüm dosyasını indir | çıktı | G32 |
| web/calisma.js:2598 | form | Sürümü onaya sun | karar | G35 |
| web/calisma.js:2605 | düğme | Bu görev için ajan çalışması başlat | karar | G35 |
| web/calisma.js:2621 | düğme | Üretim teklifi hazırla | karar | G35 |
| web/calisma.js:2625 | düğme | Sohbette çalış | gezinme | G8 |
| web/calisma.js:2634 | form | Düzeltmeye gönder | karar | G35 |
| web/calisma.js:2636 | düğme | Bu düzeltme için kural öner | karar | G35 |
| web/calisma.js:2650 | form | Bu sürümü onayla | karar | G35 |
| web/calisma.js:2652 | düğme | Bu sürümü onayla | karar | G35 |
| web/calisma.js:2658 | düğme | Yayın taslağı hazırla | karar | G35 |
| web/calisma.js:2723 | düğme | Bu ekip görevini aç | gezinme | G8 |
| web/calisma.js:2741 | düğme | «labels[action]» | istek | G31 |
| web/calisma.js:2763 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:2768 | düğme | Tüm ekip akışı | gezinme | G8 |
| web/calisma.js:2811 | form | Model bütçesini kaydet | ayar | G34 |
| web/calisma.js:2817 | düğme | Model sınırını kaldır | karar | G35 |
| web/calisma.js:2838 | düğme | Eserlere git | gezinme | G8 |
| web/calisma.js:2844 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:2855 | düğme | Yayın takviminde YouTube kanalını bağla | bağlantı | G33 |
| web/calisma.js:2861 | form | Bu videoyu esere bağla ve takip et | istek | G31 |
| web/calisma.js:2880 | düğme | Takibi durdur / Takibi yeniden aç | karar | G35 |
| web/calisma.js:2903 | düğme | Kampanya taslağına al | istek | G31 |
| web/calisma.js:2906 | düğme | Pazarlama ajanıyla değerlendir | karar | G35 |
| web/calisma.js:2910 | düğme | Esere Pazarlama erişimi ekle | istek | G31 |
| web/calisma.js:2971 | form | Takibe ekle | istek | G31 |
| web/calisma.js:2995 | düğme | «entry.document_name» | istek | G31 |
| web/calisma.js:2999 | form | Belgeyi güncelle | istek | G31 |
| web/calisma.js:3006 | düğme | Gerçekleşti olarak işaretle | karar | G35 |
| web/calisma.js:3007 | düğme | Takibi iptal et | karar | G35 |
| web/calisma.js:3028 | form | Dönemi göster | gezinme | G8 |
| web/calisma.js:3030 | düğme | Kampanyalar | gezinme | G8 |
| web/calisma.js:3031 | düğme | Proje bütçesi ve gider kaydı | gezinme | G8 |
| web/calisma.js:3036 | düğme | CSV olarak kaydet | çıktı | G32 |
| web/calisma.js:3077 | düğme | «work.title» | istek | G31 |
| web/calisma.js:3112 | düğme | Yönetimi yenile | otomatik-adayı · M13 | G27 |
| web/calisma.js:3120 | düğme | «item.title» | istek | G31 |
| web/calisma.js:3126 | düğme | Yayın takvimine git | gezinme | G8 |
| web/calisma.js:3194 | form | Ücretsiz %99 sınırını kaydet | ayar | G34 |
| web/calisma.js:3213 | form | Kaynağı teslim sürümüne ekle | istek | G31 |
| web/calisma.js:3230 | form | Denetim sonucunu kaydet | istek | G31 |
| web/calisma.js:3297 | düğme | Kanıtı JSON olarak indir | sonraki · M11 | G12 |
| web/calisma.js:3304 | form | Değerlendirmeyi kaydet | istek | G31 |
| web/calisma.js:3343 | form | Sesi yerelde oku ve sahne planını kaydet | istek | G31 |
| web/calisma.js:3383 | form | Çalıştır | karar | G35 |
| web/calisma.js:3405 | düğme | Ücretli çağrıyı onayla ve Gemini’ye gönder | karar | G29 |
| web/calisma.js:3421 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:3440 | form | Klasöre yerleştir | istek | G31 |
| web/calisma.js:3447 | düğme | İndir | çıktı | G32 |
| web/calisma.js:3459 | düğme | Esere dön | gezinme | G8 |
| web/calisma.js:3460 | düğme | Oda ve ajan dosyaları | gezinme | G8 |
| web/calisma.js:3478 | düğme | Araç seçeneği ekle | istek | G31 |
| web/calisma.js:3541 | düğme | Seçeneği kaldır | karar | G35 |
| web/calisma.js:3560 | form | Teklifi onaya sun | karar | G35 |
| web/calisma.js:3577 | düğme | Ajandan araç önerisi al | istek | G31 |
| web/calisma.js:3600 | düğme | Tüm teklifleri göster | gezinme | G8 |
| web/calisma.js:3681 | form | Bu seçeneği onayla | karar | G35 |
| web/calisma.js:3698 | form | Üretim sonucunu kaydet | karar | G35 |
| web/calisma.js:3716 | düğme | Teklifi iptal et | karar | G35 |
| web/calisma.js:3720 | düğme | · İndir «…» | çıktı | G32 |
| web/calisma.js:3726 | form | Yerel kaydı ve işlem bağlantısını tamamla | istek | G31 |
| web/chat-workspace.js:56 | düğme | − | istek | G31 |
| web/chat-workspace.js:67 | düğme | × | istek | G31 |
| web/chat-workspace.js:78 | düğme | «title» | istek | G31 |
| web/chat-workspace.js:98 | pencere | frame | sonraki · M17 | G2 |
| web/chat-workspace.js:198 | düğme | «action.label» | istek | G31 |
| web/chat-workspace.js:391 | düğme | Çalıştır | karar | G35 |
| web/chat-workspace.js:394 | düğme | Vazgeç | vazgeç | G36 |
| web/chat-workspace.js:425 | düğme | Kopyala | çıktı | G32 |
| web/chat-workspace.js:426 | düğme | Seslendir | çıktı | G32 |
| web/chat-workspace.js:427 | düğme | Talimata çevir | istek | G31 |
| web/chat-workspace.js:428 | düğme | Seç | istek | G31 |
| web/chat-workspace.js:484 | düğme | Derle | istek | G31 |
| web/chat-workspace.js:485 | düğme | Talimata çevir | istek | G31 |
| web/chat-workspace.js:487 | düğme | Bırak | vazgeç | G36 |
| web/cinecode-player.js:296 | düğme | 3B’yi yine dene | karar | G35 |
| web/cinecode-player.js:352 | düğme | ▶ Sesli Oynat / Duraklat | çıktı | G32 |
| web/cinecode-player.js:373 | düğme | ⏮ Başa sar | çıktı | G32 |
| web/cinecode-player.js:388 | düğme | 6 Kare Ön Kontrol Kolajı | otomatik-adayı · M11 | G28 |
| web/cinecode-player.js:413 | düğme | 🎬 Tablette Sesli Video Üret | karar | G35 |
| web/cinecode-player.js:532 | düğme | Canlı stüdyoyu kapat | gezinme | G8 |
| web/dis-servisler.js:22 | düğme | Google izinlerini genişlet (bir kez) | bağlantı | G33 |
| web/dis-servisler.js:52 | düğme | Gönder | istek | G31 |
| web/dis-servisler.js:57 | düğme | Sil | karar | G35 |
| web/dis-servisler.js:69 | form | Gmail'e taslak olarak koy | istek | G31 |
| web/dis-servisler.js:87 | form | Drive'da ara | istek | G31 |
| web/dis-servisler.js:94 | düğme | Esere al | istek | G31 |
| web/dis-servisler.js:127 | düğme | Kapat / Aç | gezinme | G8 |
| web/dis-servisler.js:134 | düğme | Meta izinlerini genişlet (Facebook Sayfası, bir kez) | bağlantı | G33 |
| web/dis-servisler.js:152 | form | Anahtarı değiştir ve dene / Kaydet ve dene | bağlantı | G33 |
| web/dis-servisler.js:160 | düğme | EVDS bağlantısını kaldır | bağlantı | G33 |
| web/dis-servisler.js:173 | form | Dağıtım paketini hazırla | istek | G31 |
| web/episode-studio.js:39 | düğme | Bu adıma geç | gezinme | G8 |
| web/episode-studio.js:43 | düğme | «lbl» | istek | G31 |
| web/episode-studio.js:100 | düğme | Bu örneklerle uzman görüşünü al | istek | G31 |
| web/episode-studio.js:144 | düğme | Tanı dosyasını indir | sonraki · M11 | G12 |
| web/episode-studio.js:148 | düğme | Seçili geçici dosyaları temizle | karar | G35 |
| web/episode-studio.js:182 | düğme | Hazırlığı başlat | karar | G35 |
| web/episode-studio.js:197 | düğme | Bu kapsamla bütün hazırlığı başlat | karar | G35 |
| web/episode-studio.js:208 | düğme | Bütün teslimleri birlikte incele | çıktı | G32 |
| web/episode-studio.js:220 | düğme | Bu teslimlere tek inceleme kararı ver | karar | G35 |
| web/episode-studio.js:226 | düğme | Bu hazırlığı durdur | karar | G35 |
| web/episode-studio.js:270 | düğme | Bölümün yayın hedeflerini birlikte önizle | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:280 | düğme | Listelenen yayın kapsamını tek kararla planla | karar | G35 |
| web/episode-studio.js:309 | düğme | Aynı videoyu kontrol et | istek | G31 |
| web/episode-studio.js:317 | düğme | Yeni YouTube dil, yayın ve ölçüm işlemlerini durdur | karar | G35 |
| web/episode-studio.js:352 | düğme | Dil paketini sabitle | istek | G31 |
| web/episode-studio.js:358 | düğme | Yerel paketi indir · «…» | çıktı | G32 |
| web/episode-studio.js:405 | düğme | Parçaları ve toplam çeviri maliyetini gör | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:412 | düğme | Bu parçalı çeviri kapsamını başlat | karar | G35 |
| web/episode-studio.js:433 | düğme | Birleşik çeviriyi ve kanıtlarını incele | çıktı | G32 |
| web/episode-studio.js:440 | düğme | Bu çeviriye tek inceleme kararı ver | karar | G35 |
| web/episode-studio.js:448 | düğme | Seçili düzeltmenin yeni maliyetini gör | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:452 | düğme | Yalnız bu parça düzeltmelerini başlat | karar | G35 |
| web/episode-studio.js:458 | düğme | Bu çeviriyi durdur | karar | G35 |
| web/episode-studio.js:480 | düğme | Yerel tanıtım hazırlığını başlat | karar | G35 |
| web/episode-studio.js:493 | düğme | Yeni yerel tanıtım işlerini durdur | karar | G35 |
| web/episode-studio.js:528 | düğme | Tanıtım üretimini ve toplam maliyeti gör | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:537 | düğme | Bu kapsamla mevcut işlerde tanıtım üret | karar | G35 |
| web/episode-studio.js:540 | düğme | Toplu teslim incelemesine geç | gezinme | G8 |
| web/episode-studio.js:557 | düğme | Tanıtımın toplu teslimlerini incele | çıktı | G32 |
| web/episode-studio.js:563 | düğme | Seçili dillerde düzelt | istek | G31 |
| web/episode-studio.js:570 | düğme | Yalnız bu tanıtım dillerini yeniden üret | karar | G35 |
| web/episode-studio.js:588 | düğme | Gerçek tanıtım yayın hedeflerini gör | istek | G31 |
| web/episode-studio.js:593 | düğme | Bu tanıtım metni ve dosyalarını tek kararla planla | karar | G35 |
| web/episode-studio.js:597 | düğme | Bekleyen tanıtım yayınlarını durdur | karar | G35 |
| web/episode-studio.js:641 | düğme | Devir özetini şimdi yenile | sonraki · M11 | G12 |
| web/episode-studio.js:645 | düğme | Devir özetini kopyala | sonraki · M11 | G12 |
| web/episode-studio.js:661 | düğme | Kaynaklardan trend ve proje önerisi üret | karar | G35 |
| web/episode-studio.js:672 | düğme | Onayla ve görev aç | karar | G35 |
| web/episode-studio.js:673 | düğme | Sonraya bırak | vazgeç | G36 |
| web/episode-studio.js:674 | düğme | Reddet | karar | G35 |
| web/episode-studio.js:716 | düğme | + Ek sahne / Flow klibi ekle | istek | G31 |
| web/episode-studio.js:736 | düğme | Kaldır | karar | G35 |
| web/episode-studio.js:745 | düğme | 2.5D sahne planını oluştur | istek | G31 |
| web/episode-studio.js:766 | düğme | Örnek karelerin tarzını onayla | karar | G35 |
| web/episode-studio.js:773 | düğme | 🎬 Canlı Sahne Stüdyosu & Sesli Video Üret / 🎬 Videoyu hazırla (Tablette 2.5D Sesli) | karar | G35 |
| web/episode-studio.js:780 | düğme | 2.5D HTML önizleme üret (sıfır kredi) | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:786 | düğme | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | istek | G31 |
| web/episode-studio.js:793 | düğme | Üretilen Sesli WebM Videoyu İndir | çıktı | G32 |
| web/episode-studio.js:796 | düğme | Üretilen MP4 dosyasını indir | çıktı | G32 |
| web/episode-studio.js:808 | düğme | Burada oynat (2.5D) | çıktı | G32 |
| web/episode-studio.js:814 | düğme | Önizlemeyi kapat | gezinme | G8 |
| web/episode-studio.js:816 | düğme | 2.5D HTML önizlemeyi indir | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:829 | düğme | ↑ Yukarı | istek | G31 |
| web/episode-studio.js:830 | düğme | ↓ Aşağı | istek | G31 |
| web/episode-studio.js:831 | düğme | Sahneyi sil | istek | G31 |
| web/episode-studio.js:855 | düğme | + Yeni sahne ekle | istek | G31 |
| web/episode-studio.js:859 | düğme | Sahne değişikliklerini kaydet | istek | G31 |
| web/episode-studio.js:871 | düğme | 🤖 Otomatik 6 Soruluk Görsel Jüri Çalıştır | karar | G35 |
| web/episode-studio.js:890 | düğme | Seçili jüri düzeltmelerini işaretle | karar | G35 |
| web/episode-studio.js:925 | düğme | Seri oluştur ve eseri bağla | istek | G31 |
| web/episode-studio.js:942 | düğme | Ölçüm kaydı ekle | istek | G31 |
| web/episode-studio.js:958 | düğme | 🤖 Otomatik Yanıt Taslağı Üret | karar | G35 |
| web/episode-studio.js:962 | düğme | Taslağı kaydet | istek | G31 |
| web/episode-studio.js:964 | düğme | Yanıtı onayla (otomatik göndermez) | karar | G35 |
| web/episode-studio.js:977 | düğme | Planı duraklat | karar | G35 |
| web/episode-studio.js:989 | düğme | Reklam planını önizle (harcama yapmaz) | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:993 | düğme | Sınırlı reklam planını mühürle (harcama yapmaz) | karar | G35 |
| web/episode-studio.js:1022 | düğme | Zamanlı yayını önizle (publishAt) | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:1025 | düğme | Zamanlı yayını onayla ve uygula | karar | G35 |
| web/episode-studio.js:1039 | düğme | Kapak / seri değişikliğini önizle | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:1042 | düğme | Kapak / seri işlemini onayla ve uygula | karar | G35 |
| web/episode-studio.js:1061 | düğme | Altyazı onarımını önizle | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:1064 | düğme | Tek dil altyazı onarımını uygula | karar | G35 |
| web/episode-studio.js:1077 | düğme | Kalan ölçüm dönemlerini önizle | otomatik-adayı · M11 | G28 |
| web/episode-studio.js:1079 | düğme | Kalan ölçüm dönemlerini sürdür | istek | G31 |
| web/finans.js:47 | düğme | Finans masası | gezinme | G8 |
| web/finans.js:49 | düğme | Tamam | vazgeç | G36 |
| web/finans.js:50 | düğme | Geri al | vazgeç | G36 |
| web/finans.js:63 | düğme | Geri çek | vazgeç | G36 |
| web/flow.js:41 | düğme | Geri al | vazgeç | G36 |
| web/flow.js:51 | düğme | Yine de yerleştir (kırpılır) | istek | G31 |
| web/flow.js:55 | düğme | Klibi çıkar | istek | G31 |
| web/flow.js:82 | düğme | İstemi kopyala | çıktı | G32 |
| web/flow.js:83 | düğme | Klibi getir | istek | G31 |
| web/flow.js:84 | düğme | Gerek yok | vazgeç | G36 |
| web/flow.js:98 | düğme | … · … · … sn | istek | G9 |
| web/flow.js:104 | düğme | Flow klibi değil | vazgeç | G36 |
| web/flow.js:116 | düğme | Geri al (Flow’un özgün sesi) | vazgeç | G36 |
| web/flow.js:122 | düğme | Tamam | vazgeç | G36 |
| web/flow.js:135 | düğme | Şimdilik değil | vazgeç | G36 |
| web/flow.js:146 | düğme | Anahtarı bağla | bağlantı | G33 |
| web/flow.js:151 | düğme | Şimdilik değil | vazgeç | G36 |
| web/flow.js:161 | düğme | Bu ay devam et | vazgeç | G36 |
| web/gel005.js:47 | form | Çalışma ilkelerimi yeni sürüm olarak kaydet | sonraki · M10 | G20 |
| web/gel005.js:71 | düğme | Eserler | sonraki · M10 | G20 |
| web/gel005.js:87 | form | Kaynaklarda ara (isteğe bağlı) | sonraki · M10 | G20 |
| web/gel005.js:105 | düğme | Bu kaynağı Atlas’a kaydet | sonraki · M10 | G20 |
| web/gel005.js:127 | form | Kaynağı kaydet | sonraki · M10 | G20 |
| web/gel005.js:148 | form | Bağımsız esin kartını oluştur | sonraki · M10 | G20 |
| web/gel005.js:184 | düğme | «label» | sonraki · M10 | G20 |
| web/gel005.js:191 | düğme | 🚀 Tasarı paketine çevir ve Meczup’la sun | sonraki · M10 | G20 |
| web/gel005.js:225 | form | Geliştirme izine not ekle | sonraki · M10 | G20 |
| web/hafiza.js:23 | düğme | Seçilenleri onaylı karar olarak yükle | karar | G35 |
| web/hafiza.js:30 | düğme | Yükleme, boş başla | vazgeç | G36 |
| web/hafiza.js:86 | form | Düzeltilmiş kararı kaydet / Kararı kaydet | karar | G35 |
| web/hafiza.js:117 | düğme | Düzelt | karar | G35 |
| web/hafiza.js:118 | düğme | Geri al | vazgeç | G36 |
| web/hafiza.js:161 | düğme | Kapsamlı karara taşı | karar | G35 |
| web/hafiza.js:167 | düğme | Not olarak kalsın | vazgeç | G36 |
| web/hafiza.js:189 | düğme | Bağı kaldır | karar | G35 |
| web/hafiza.js:204 | düğme | Bağla | bağlantı | G33 |
| web/hafiza.js:209 | düğme | Bağlama | vazgeç | G36 |
| web/hafiza.js:222 | düğme | Seriye bağla | istek | G31 |
| web/hafiza.js:244 | düğme | Onayla | karar | G35 |
| web/hafiza.js:247 | düğme | Reddet | karar | G35 |
| web/hafiza.js:251 | düğme | Geri al | vazgeç | G36 |
| web/hafiza.js:255 | düğme | Yeniden geçerli yap | karar | G35 |
| web/hafiza.js:272 | form | Kararı onaylayıp kaydet | karar | G35 |
| web/hafiza.js:296 | düğme | Kapat | gezinme | G8 |
| web/hafiza.js:303 | form | Gündeme ekle | istek | G31 |
| web/hafiza.js:377 | düğme | «label» | istek | G31 |
| web/hafiza.js:31 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/istasyon.js:21 | düğme | Eşleşmeyi kaldır | bağlantı | G33 |
| web/istasyon.js:25 | düğme | Başka bilgisayar ekle / Bilgisayarı eşle | bağlantı | G33 |
| web/istasyon.js:45 | düğme | Geri al | vazgeç | G36 |
| web/kabul.js:71 | düğme | Kabul / · «…» | gezinme | G19 |
| web/kabul.js:84 | düğme | «glyph» | gezinme | G19 |
| web/kabul.js:164 | düğme | Evet | karar | G13 |
| web/kabul.js:166 | düğme | Hayır | karar | G13 |
| web/kabul.js:168 | düğme | Atla | vazgeç | G15 |
| web/kabul.js:168 | düğme | Sonra | vazgeç | G15 |
| web/kabul.js:169 | düğme | Geri | gezinme | G19 |
| web/kabul.js:180 | düğme | Kabul / · Atölye izliyor «…» | gezinme | G19 |
| web/kabul.js:190 | düğme | ▾ | gezinme | G19 |
| web/kabul.js:200 | düğme | Şimdi sor | istek | G18 |
| web/kabul.js:218 | düğme | Kapat | vazgeç | G15 |
| web/kabul.js:234 | düğme | Raporu kopyala | çıktı | G16 |
| web/kabul.js:249 | düğme | Onayla ve kopyala | karar | G14 |
| web/kabul.js:255 | düğme | Yeniden kopyala | çıktı | G16 |
| web/kabul.js:258 | düğme | GitHub’a gönder | karar | G14 |
| web/kabul.js:264 | düğme | Kapat | vazgeç | G15 |
| web/kabul.js:294 | düğme | Sürdür | istek | G17 |
| web/kabul.js:314 | düğme | Sürdür / Başla | istek | G17 |
| web/kabul.js:315 | düğme | Baştan başla | istek | G17 |
| web/kabul.js:327 | düğme | · «…» | gezinme | G19 |
| web/kabul.js:316 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/kayitlar.js:76 | düğme | «note» | istek | G31 |
| web/kayitlar.js:89 | form | Kutuya ekle | istek | G31 |
| web/kayitlar.js:95 | düğme | Listeyi metin olarak kopyala | çıktı | G32 |
| web/kayitlar.js:126 | düğme | Hata taslağı | istek | G31 |
| web/kayitlar.js:134 | düğme | GitHub’a gönder | istek | G31 |
| web/kayitlar.js:139 | düğme | Yeniden aç / Yoksay | karar | G35 |
| web/kayitlar.js:159 | düğme | Bağlantıyı kaldır | bağlantı | G33 |
| web/kayitlar.js:164 | form | Bağla | bağlantı | G33 |
| web/kurgu-review.js:37 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G32 |
| web/kurgu-review.js:40 | düğme | Kaydedilmiş gerçek WebM’yi aç ve izle | çıktı | G32 |
| web/kurgu-review.js:78 | düğme | Bu yoruma atla | vazgeç | G36 |
| web/kurgu-review.js:99 | form | İzlediğim zaman koduna gözlem kaydet | istek | G31 |
| web/kurgu-review.js:121 | düğme | Oluşan Kurgu görevini aç | gezinme | G8 |
| web/kurgu-review.js:129 | düğme | Oynatıcıyı kapat | gezinme | G8 |
| web/kurgu.js:35 | form | Altyazıyı yerelde üret ve kaydet | karar | G35 |
| web/kurgu.js:61 | düğme | İndir · «…» | çıktı | G32 |
| web/kurgu.js:62 | düğme | Sesli kaba kurgu önizlemesini aç | otomatik-adayı · M11 | G28 |
| web/kurgu.js:68 | düğme | kanıtını JSON indir «…» | sonraki · M11 | G12 |
| web/kurgu.js:89 | düğme | ·  sn «…» | istek | G31 |
| web/kurgu.js:120 | düğme | SRT sürelerini denetle ve ilk altyazıyı önizle | otomatik-adayı · M11 | G28 |
| web/kurgu.js:143 | düğme | Bu kayıt denemesini iptal et | vazgeç | G36 |
| web/kurgu.js:147 | düğme | Yerelde gerçek WebM video kaydet · 320×180 | istek | G31 |
| web/kurgu.js:199 | düğme | Bu gerçek WebM videoyu eserin taslaklarına kaydet | istek | G31 |
| web/kurgu.js:210 | düğme | Kaynak özetiyle esere bağlamayı ayrıca onayla | karar | G35 |
| web/kurgu.js:222 | düğme | Eserdeki WebM dosyasını indir | çıktı | G32 |
| web/kurgu.js:224 | düğme | Sunucuda doğrulanmış kaynak manifestini indir | sonraki · M11 | G12 |
| web/kurgu.js:227 | düğme | Eserin dosyalarına git | gezinme | G8 |
| web/kurgu.js:230 | düğme | Yalnız dosyayı bırak; kaynak bağı kurma | vazgeç | G36 |
| web/kurgu.js:251 | düğme | Gerçek WebM video dosyasını indir | çıktı | G32 |
| web/kurgu.js:253 | düğme | Kaynak ve kodlama manifestini JSON indir | sonraki · M11 | G12 |
| web/kurgu.js:277 | düğme | Kaydedilmiş WebM dosyasını indir | çıktı | G32 |
| web/kurgu.js:279 | düğme | Kayıt kanıtını JSON indir | sonraki · M11 | G12 |
| web/kurgu.js:339 | düğme | Otomatik kurguyu üret ve sessizlikleri kırp | karar | G35 |
| web/kurgu.js:382 | form | Üç konuşmacılı kurguyu üret ve kaydet | karar | G35 |
| web/masa.js:87 | form | Dosyayı Meczup Havuzuna Bırak | istek | G31 |
| web/masa.js:120 | düğme | 🎬 «…» | istek | G31 |
| web/masa.js:127 | düğme | 🚀 «…» | istek | G31 |
| web/masa.js:140 | düğme | 🚀 Meczup Yönetsin: Uçtan Uca Başlat | karar | G35 |
| web/masa.js:151 | düğme | 💬 Meczup’la Sohbette Konuş | gezinme | G8 |
| web/masa.js:155 | düğme | 📂 Eser Merkezini Aç | gezinme | G8 |
| web/masa.js:186 | düğme | · «…» | istek | G31 |
| web/masa.js:199 | düğme | Eser ekle | istek | G31 |
| web/masa.js:200 | düğme | «work.title» | istek | G31 |
| web/masa.js:210 | düğme | Sil | karar | G35 |
| web/masa.js:211 | tarayıcı penceresi | confirm | sonraki · M8 | G1 |
| web/meczup-dialogue.js:78 | düğme | «label» | istek | G31 |
| web/meczup-dialogue.js:119 | düğme | Başlat | karar | G35 |
| web/meczup-dialogue.js:138 | düğme | 🎙 | istek | G31 |
| web/meczup-dialogue.js:240 | düğme | ◉ «…» | istek | G31 |
| web/meczup-dialogue.js:252 | düğme | Son eser () «…» | istek | G31 |
| web/meczup-dialogue.js:257 | düğme | Bu esere geç | gezinme | G8 |
| web/meczup-dialogue.js:259 | düğme | Yeni eser / araştırma | istek | G31 |
| web/meczup-dialogue.js:260 | düğme | Serbest sohbet | vazgeç | G36 |
| web/meczup-dialogue.js:261 | düğme | Meczup seçsin | vazgeç | G36 |
| web/meczup-dialogue.js:299 | düğme | Aç | gezinme | G8 |
| web/meczup-dialogue.js:304 | düğme | Şimdilik değil | vazgeç | G36 |
| web/meczup-dialogue.js:356 | düğme | Sohbeti yeniden yükle | otomatik-adayı · M13 | G27 |
| web/meczup-dialogue.js:437 | düğme | Bu isteğin durumunu kontrol et | sonraki · M12 | G23 |
| web/meczup-dialogue.js:502 | form | Meczup’a sohbet mesajı gönder | istek | G31 |
| web/meczup-dialogue.js:545 | düğme | Bu içeriği modele gönder | sonraki · M12 | G24 |
| web/meczup-dialogue.js:551 | düğme | Bu gönderimin durumunu kontrol et | sonraki · M12 | G23 |
| web/meczup-dialogue.js:552 | düğme | Sohbete dön | gezinme | G8 |
| web/meczup-dialogue.js:580 | düğme | Dosya ekle | istek | G31 |
| web/pazarlama.js:32 | form | Kampanya brifini kaydet | istek | G31 |
| web/pazarlama.js:56 | form | Sonucu esere bağla | istek | G31 |
| web/pazarlama.js:80 | düğme | Eserlere git | gezinme | G8 |
| web/pazarlama.js:104 | form | Planı onaya sun | karar | G35 |
| web/pazarlama.js:130 | düğme | Kampanya ekip akışını aç | gezinme | G8 |
| web/pazarlama.js:147 | düğme | Kampanya planını onayla | karar | G35 |
| web/pazarlama.js:148 | düğme | Planı reddet | karar | G35 |
| web/pazarlama.js:161 | form | Kaydı ekle | istek | G31 |
| web/pazarlama.js:165 | düğme | Kampanyayı kapat | karar | G35 |
| web/personal-studio.js:17 | form | Eseri aç ve Meczup’la devam et | istek | G31 |
| web/personal-studio.js:28 | düğme | İlk eseri ekle | istek | G31 |
| web/personal-studio.js:99 | form | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | istek | G31 |
| web/personal-studio.js:135 | düğme | Geri al | vazgeç | G36 |
| web/personal-studio.js:168 | düğme | İndir: «…» | çıktı | G32 |
| web/personal-studio.js:175 | düğme | İndir: «…» | çıktı | G32 |
| web/personal-studio.js:195 | düğme | ✅ Paketi Onayla (Meczup Mührü) | karar | G35 |
| web/personal-studio.js:203 | düğme | ↩ Düzeltme İste (İlgili Odaya Gönder) | karar | G35 |
| web/personal-studio.js:212 | düğme | ⬆️ Meczup’a Devret (Çok Odalı) | karar | G35 |
| web/personal-studio.js:244 | düğme | Yaratıcı DNA kuralını kaydet | ayar | G34 |
| web/personal-studio.js:248 | düğme | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | istek | G31 |
| web/personal-studio.js:345 | düğme | Gemini / Model bağlantısını kur | bağlantı | G33 |
| web/personal-studio.js:363 | form | Çalışma kapsamını gör | otomatik-adayı · M11 | G28 |
| web/personal-studio.js:381 | düğme | Bu kapsamla çalışmaya başla | istek | G31 |
| web/personal-studio.js:426 | düğme | · «…» | istek | G31 |
| web/personal-studio.js:429 | düğme | İş devri paketini indir | sonraki · M11 | G12 |
| web/personal-studio.js:433 | düğme | Seçili bülten kayıtlarını içe aktar | istek | G31 |
| web/personal-studio.js:434 | düğme | Görsel kimlik ve sahne reçeteleri | gezinme | G8 |
| web/personal-studio.js:435 | düğme | Kaynaklı ölçümlerden deney önerileri | gezinme | G8 |
| web/personal-studio.js:436 | düğme | Kanıtlı öğrenme ve beceri önerileri | gezinme | G8 |
| web/personal-studio.js:437 | düğme | İzinli dış okuma araçları | gezinme | G8 |
| web/personal-studio.js:438 | düğme | Sanal portföy ve ekstre mutabakatı | gezinme | G8 |
| web/personal-studio.js:462 | düğme | «out.name» | istek | G31 |
| web/personal-studio.js:465 | düğme | Sonucu incele · teslim v «…» | çıktı | G32 |
| web/personal-studio.js:469 | düğme | Düzeltme kapsamını hazırla | otomatik-adayı · M11 | G28 |
| web/personal-studio.js:470 | düğme | Engeli giderdim · kaldığı yerden dene | karar | G35 |
| web/personal-studio.js:477 | düğme | Geri al | vazgeç | G36 |
| web/personal-studio.js:483 | düğme | «label» | istek | G31 |
| web/personal-studio.js:500 | form | Seçtiğim kaynağı içe aktar | istek | G31 |
| web/personal-studio.js:508 | form | Seçili bülten dosyasını aktar | istek | G31 |
| web/personal-studio.js:521 | form | Bu görsel kimliği ve referansı kaydet | istek | G31 |
| web/personal-studio.js:539 | form | Sahne tarifini kaydet | istek | G31 |
| web/personal-studio.js:576 | form | Modeli, tarifeyi ve bağlantıyı kaydet | bağlantı | G33 |
| web/personal-studio.js:651 | düğme | Model bağlantılarını düzenle | bağlantı | G33 |
| web/personal-studio.js:651 | düğme | Ses dökümü tarifesini kaydet | ayar | G34 |
| web/personal-studio.js:681 | düğme | · «…» | istek | G31 |
| web/personal-studio.js:694 | form | Mevcut yetkilerle çalışmaya devam et | bağlantı | G33 |
| web/personal-studio.js:703 | düğme | Bu uzak erişimi iptal et | bağlantı | G33 |
| web/personal-studio.js:711 | form | Yalnız bu adım için süreli anahtar oluştur | bağlantı | G33 |
| web/personal-studio.js:715 | düğme | Anahtarı kopyala | çıktı | G32 |
| web/personal-studio.js:716 | düğme | Anahtarı aktardım | bağlantı | G33 |
| web/personal-studio.js:740 | düğme | Beceri önerisine çevir (Onayla) | karar | G35 |
| web/personal-studio.js:741 | düğme | Adayı reddet | karar | G35 |
| web/personal-studio.js:748 | form | İncelenmek üzere beceri öner | istek | G31 |
| web/personal-studio.js:758 | form | Kontrol ettiğim ses tarifesini kaydet | ayar | G34 |
| web/personal-studio.js:766 | form | · / ( / ) | istek | G11 |
| web/personal-studio.js:771 | düğme | Bu içeriği seçili araca gönder | istek | G31 |
| web/personal-studio.js:772 | düğme | «out.name» | istek | G31 |
| web/personal-studio.js:794 | düğme | Şablon: «…» | istek | G31 |
| web/personal-studio.js:799 | düğme | Tek dokunuşla bağlan: «…» | bağlantı | G33 |
| web/personal-studio.js:803 | form | Bu sunucunun okuma araçlarını göster | gezinme | G8 |
| web/personal-studio.js:809 | düğme | Seçtiklerimi izin listesine kaydet | ayar | G34 |
| web/personal-studio.js:821 | form | OAuth PKCE bağlantısı oluştur | bağlantı | G33 |
| web/personal-studio.js:824 | form | OAuth girişini tamamla | bağlantı | G33 |
| web/personal-studio.js:847 | form | Başlangıç sanal bakiyesini belirle | ayar | G34 |
| web/personal-studio.js:849 | form | Bu sanal işlemi kaydet | istek | G31 |
| web/personal-studio.js:851 | form | CSV ekstreyi kayıtlarla karşılaştır | istek | G31 |
| web/project-center.js:20 | düğme | İndir · «…» | çıktı | G32 |
| web/project-center.js:32 | form | «label» | otomatik-adayı · M11 | G22 |
| web/project-center.js:56 | düğme | Meczup’la bu eseri yönet | gezinme | G8 |
| web/project-center.js:61 | düğme | ⚡ Uçtan uca zincir & onay paketi | istek | G31 |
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
| web/project-center.js:114 | düğme | Seçili dosyaları ekle | istek | G31 |
| web/project-center.js:120 | düğme | Yüklemeyi iptal et | vazgeç | G36 |
| web/project-center.js:155 | düğme | Oda ve ajan dosyalarını ayrıntılı aç | gezinme | G8 |
| web/project-center.js:170 | düğme | Teslim paketini kaydet | istek | G31 |
| web/project-center.js:184 | düğme | Finans ve belge denetimi | gezinme | G8 |
| web/project-center.js:195 | düğme | «label» | otomatik-adayı · M11 | G22 |
| web/project-center.js:197 | düğme | Görünümü güncelle | otomatik-adayı · M13 | G27 |
| web/project-center.js:202 | düğme | ✍ Yazı Atölyesi (Şair & Redaktör) zincirini başlat | karar | G35 |
| web/project-center.js:219 | düğme | Okuma ilerlemesini göster | otomatik-adayı · M13 | G27 |
| web/project-center.js:220 | düğme | Belge okumasını iptal et | vazgeç | G36 |
| web/project-center.js:224 | düğme | Metin geçmişini yeniden aç | otomatik-adayı · M13 | G27 |
| web/project-center.js:243 | düğme | Doğrulanmış ZIP’i geçici indirmeye aç | çıktı | G32 |
| web/project-center.js:258 | düğme | Bu WAV’ı Google’a gönder ve dökümü başlat (1 çağrı) | karar | G35 |
| web/project-center.js:264 | düğme | Yerel sonucu kurtar (yeni çağrı yapmaz) | istek | G31 |
| web/project-center.js:265 | düğme | Paylaşım kararını iptal et | vazgeç | G36 |
| web/project-center.js:266 | düğme | Bu kayıtlı sonucu yerelden kurtar | istek | G31 |
| web/project-center.js:267 | düğme | Bu paylaşım kararını iptal et | vazgeç | G36 |
| web/project-center.js:294 | düğme | Fırsatları göreve / kampanyaya çevir | gezinme | G8 |
| web/project-center.js:297 | düğme | İlgili eseri ve kararı aç | gezinme | G8 |
| web/project-center.js:297 | düğme | Okundu | vazgeç | G21 |
| web/project-center.js:297 | düğme | Bir saat ertele | vazgeç | G21 |
| web/project-center.js:298 | düğme | «label» | otomatik-adayı · M11 | G22 |
| web/project-center.js:299 | düğme | Güvenli yerel kuyruğu işle / görünümü yenile | otomatik-adayı · M11 | G22 |
| web/project-center.js:307 | düğme | Yerel kullanım ölçümünü sil | istek | G31 |
| web/project-center.js:312 | düğme | Esere dön | gezinme | G8 |
| web/project-center.js:333 | düğme | Rutinler ve kaynaklar | gezinme | G8 |
| web/project-center.js:334 | düğme | Sağlayıcı durumları | gezinme | G8 |
| web/suno.js:25 | düğme | Bu ay devam et / Onayla ve üret | karar | G35 |
| web/suno.js:27 | düğme | İptal | vazgeç | G36 |
| web/suno.js:30 | düğme | «option.label» | istek | G31 |
| web/suno.js:32 | düğme | İptal | vazgeç | G36 |
| web/suno.js:37 | düğme | Sözleri kopyala | çıktı | G32 |
| web/suno.js:39 | düğme | Tarzı kopyala | çıktı | G32 |
| web/suno.js:41 | düğme | Tamam | vazgeç | G36 |
| web/suno.js:45 | düğme | Suno’yu bağla | bağlantı | G33 |
| web/suno.js:51 | düğme | Sürüm ’i indir «…» | çıktı | G32 |
| web/suno.js:56 | düğme | Şimdilik değil | vazgeç | G36 |
| web/suno.js:58 | düğme | «out.name» | istek | G31 |
| web/suno.js:59 | düğme | Geri al | vazgeç | G36 |
| web/suno.js:60 | düğme | Tamam | vazgeç | G36 |
| web/suno.js:62 | düğme | Tamam | vazgeç | G36 |
| web/suno.js:75 | düğme | «out.name» | istek | G31 |
| web/suno.js:76 | düğme | Geri al | vazgeç | G36 |
| web/suno.js:77 | düğme | Tamam | vazgeç | G36 |
| web/suno.js:99 | düğme | Bağlantıyı kaldır | bağlantı | G33 |
| web/suno.js:103 | düğme | Suno’yu yeniden bağla / Suno’yu bağla | bağlantı | G33 |
| web/suno.js:118 | düğme | Şimdilik değil | vazgeç | G36 |
| web/telefon-teslim.js:47 | düğme | Listeyi yenile | otomatik-adayı · M13 | G26 |
| web/telefon-teslim.js:53 | düğme | Teslim v incele «…» | çıktı | G32 |
| web/telefon-teslim.js:67 | düğme | Teslim listesine dön | gezinme | G8 |
| web/telefon-teslim.js:68 | düğme | Güncel teslimi yeniden aç | gezinme | G8 |
| web/telefon-teslim.js:113 | düğme | Dosyayı incele · «…» | çıktı | G32 |
| web/telefon-teslim.js:137 | düğme | İndir · «…» | çıktı | G32 |
| web/telefon-teslim.js:167 | düğme | Karar sonucunu kontrol et | sonraki · M12 | G25 |
| web/telefon-teslim.js:174 | form | İncelediğim v teslimini onayla «…» | karar | G35 |
| web/telefon-teslim.js:183 | form | Bu sürüm için düzeltme iste | karar | G35 |
| web/telefon.js:38 | düğme | Geri al / Tamam | vazgeç | G36 |
| web/telefon.js:44 | düğme | Ekle | karar | G35 |
| web/telefon.js:45 | düğme | Hayır | karar | G35 |
| web/telefon.js:50 | düğme | Tamam | vazgeç | G36 |
| web/telefon.js:99 | düğme | Düzeltmeyi gönder | karar | G35 |
| web/telefon.js:122 | düğme | Onayla | karar | G35 |
| web/telefon.js:124 | düğme | Düzelt | karar | G35 |
| web/telefon.js:148 | düğme | Yeniden dene | karar | G35 |
| web/telefon.js:149 | düğme | Geri al | vazgeç | G36 |
| web/telefon.js:157 | düğme | Teslim v incele «…» | çıktı | G32 |
| web/telefon.js:170 | düğme | Onayla | karar | G35 |
| web/telefon.js:175 | düğme | İptal et | vazgeç | G36 |
| web/telefon.js:196 | düğme | Onayla | karar | G35 |
| web/telefon.js:197 | düğme | Reddet | karar | G35 |
| web/telefon.js:208 | düğme | Yanıtla | karar | G35 |
| web/telefon.js:210 | düğme | Kapat | gezinme | G8 |
| web/telefon.js:218 | düğme | Onayla ve başlat | karar | G35 |
| web/telefon.js:220 | düğme | Ertele | vazgeç | G36 |
| web/telefon.js:221 | düğme | Reddet | karar | G35 |
| web/telefon.js:229 | düğme | Onayla | karar | G35 |
| web/telefon.js:230 | düğme | Kapat | gezinme | G8 |
| web/telefon.js:238 | düğme | Onayla | karar | G35 |
| web/telefon.js:239 | düğme | Reddet | karar | G35 |
| web/telefon.js:247 | düğme | Uygula | karar | G35 |
| web/telefon.js:249 | düğme | Hayır | karar | G35 |
| web/telefon.js:292 | düğme | Bildirimleri aç | bağlantı | G33 |
| web/yedek.js:29 | form | Parolayı değiştir / Parolayı kaydet | bağlantı | G33 |
| web/yedek.js:52 | düğme | · ZIP hazırla «…» | bağlantı | G33 |
| web/index.html:48 | düğme | Durum kontrol ediliyor… #atelier-live-status | gezinme | G8 |
| web/index.html:49 | düğme | Model durumu… #model-status | gezinme | G8 |
| web/index.html:57 | düğme | Bağlan | bağlantı | G33 |
| web/index.html:65 | düğme | Yeni QR oluştur #create-phone-pairing | bağlantı | G33 |
| web/index.html:69 | düğme | Adresi kaydet #save-phone-remote | bağlantı | G33 |
| web/index.html:72 | düğme | Telefon erişimini kaldır #revoke-phone-pairing | bağlantı | G33 |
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
| web/index.html:110 | düğme | Bir hedef üzerinde çalış #start-personal-work | istek | G31 |
| web/index.html:115 | düğme | ← Tüm odalar #back-to-rooms | gezinme | G8 |
| web/index.html:115 | düğme | Odaya görev ver #assign-room | istek | G31 |
| web/index.html:115 | düğme | Odayla konuş #room-chat | gezinme | G8 |
| web/index.html:115 | düğme | Kampanyalar #room-marketing | gezinme | G8 |
| web/index.html:115 | düğme | Performans #room-analysis | gezinme | G8 |
| web/index.html:115 | düğme | Eser muhasebesi #room-ledger | gezinme | G8 |
| web/index.html:118 | düğme | Meczup #graph-hub | gezinme | G8 |
| web/index.html:131 | düğme | Tüm tarihler #agent-clear-date | gezinme | G8 |
| web/index.html:134 | düğme | Bu ajana görev ver #assign-agent | istek | G31 |
| web/index.html:135 | düğme | Sohbet et #agent-chat | gezinme | G8 |
| web/index.html:149 | düğme | Kaldır #clear-agent | karar | G35 |
| web/index.html:167 | düğme | Meczup’a gönder | istek | G31 |
| web/index.html:174 | düğme | ⚙Ayarlar #open-settings | gezinme | G8 |
| web/index.html:180 | düğme | Telefonu eşleştir #pair-phone | bağlantı | G33 |
| web/index.html:193 | düğme | ZIP yedeği al #device-backup | bağlantı | G33 |
| web/index.html:194 | düğme | Sunucuyu durdur #device-stop | bağlantı | G33 |
| web/index.html:197 | düğme | Model ve platform bağlantıları #open-connections | gezinme | G8 |
| web/index.html:198 | düğme | Google raporları #open-google-reports | gezinme | G8 |
| web/index.html:199 | düğme | Kurallar ve kurulum #open-setup | gezinme | G8 |
| web/index.html:200 | düğme | Yönetim #open-management | gezinme | G8 |
| web/index.html:201 | düğme | Haftalık plan #open-weekly | gezinme | G8 |
| web/index.html:202 | düğme | Gündem ve Fırsatlar #open-bulletin | gezinme | G8 |
| web/index.html:208 | düğme | Meczup’la konuş | gezinme | G8 |
| web/index.html:209 | düğme | İş Akışı | gezinme | G8 |
| web/index.html:210 | düğme | Notlar | gezinme | G8 |
| web/index.html:215 | düğme | Dosya ekle #bottom-file | istek | G31 |
| web/index.html:217 | düğme | Sohbeti aç | gezinme | G8 |
| web/index.html:218 | düğme | Yeni talimat #toggle-composer | istek | G31 |
| web/index.html:222 | düğme | Ekip akışları #open-workflows | gezinme | G8 |
| web/index.html:227 | düğme | Kaydet | istek | G31 |
| web/index.html:234 | düğme | Tümü | gezinme | G8 |
| web/index.html:234 | düğme | Onaylar | gezinme | G8 |
| web/index.html:239 | düğme | Kapat #desk-close | gezinme | G8 |
| web/index.html:54 | form | #login | bağlantı | G4 |
| web/index.html:60 | pencere | #phone-pairing | sonraki · M17 | G2 |
| web/index.html:73 | form | #? | sonraki · M17 | G5 |
| web/index.html:148 | form | #task-form | istek | G6 |
| web/index.html:214 | form | #bottom-brief | istek | G6 |
| web/index.html:225 | form | #note-form | istek | G6 |
| web/index.html:237 | pencere | #desk-dialog | sonraki · M17 | G2 |
