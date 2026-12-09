# M17 · "İstek" inceleme listesi (sahibin kararı için)

Bu dosya `python3 scripts/m17_istek_listesi.py` ile üretilir; elle düzenleme. Öğeler güncel koddan (`scripts/ekran_envanteri.py`, "istek" sınıfı), karar satırları betikteki kurallardan.

**Toplam 160 öğe.** (M17 yazıldığında 173 idi; M4–M13 arası sınıflama ve yeni öğelerle bugün 160.) Sütunlar: ne başlatıyor · söylenerek yapılabilir mi · kime söylenir (Meczup'a mı, ilgili oda/ajan sohbetine mi) · neden.

| Söylenerek | Sayı | Anlamı |
| --- | --- | --- |
| Evet | 93 | Sohbette söylenince aynı iş olur; form/düğme "Elle seçenekler" altına iner. |
| Kısmen | 19 | Söylenebilir ama bir parça sahipte kalır (dosya, tutar, karar). |
| Hayır | 41 | Söylemenin kendisi, dosya seçimi ya da gezinme; söylenecek iş değil. |
| Sınıf yanlış | 7 | "İstek" değil: karar ya da çıktı sınıfına alınmalı (envanter düzeltmesi). |

Söylenebilenlerin (Evet + Kısmen) gideceği yer: Meczup 57 · Oda sohbeti 43 · Ajan sohbeti 12.

**Önce otomasyon (GEL-026 §1.2, sahip 8 Aralık):** para harcamayan, her zaman onay listesinde olmayan, sanatsal/hukuki son yargı istemeyen ve dış API'si olan işlem elle kalmaz. Bu ölçüyle **21 öğe söylemeye bile gerek kalmadan kendiliğinden** olabilir ("Kendiliğinden" sütunu). Geri kalan "Evet/Kısmen" öğeler senin isteğinle başlayan işlerdir (ne istediğini sen söylersin); onların formları da kapalı "Elle seçenekler" altına iner.

| # | Dosya:satır | Öğe | Ne başlatıyor | Kendiliğinden | Söylenerek | Kime | Neden |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | atolye.js:473 | Ekip teslimi · «…» | Görevden ekip teslimini açar | — | Hayır | — | Gezinme. |
| 2 | atolye.js:958 | «boş» | Odaya / ajana dokunma, haritada seçim | — | Hayır | — | Gezinme (oda haritası). |
| 3 | atolye.js:1002 | «boş» | Odaya / ajana dokunma, haritada seçim | — | Hayır | — | Gezinme (oda haritası). |
| 4 | atolye.js:1066 | «boş» | Odaya / ajana dokunma, haritada seçim | — | Hayır | — | Gezinme (oda haritası). |
| 5 | automation-studio.js:745 | Taslak oluştur | Yorum için yanıt taslağı oluşturur | Evet — Yapıldı (M17-c6): gündem ve rutin yorum taslakları kendisi yazılır; belirli bir konu Elle’de. | Evet | Oda sohbeti: Sosyal Medya | Rutin yorumlar zaten kendiliğinden; diğerleri “cevap yaz” denir. |
| 6 | calisma.js:39 | «label» | Ortak düğme yardımcısı (studioButton) | — | Hayır | — | Envanter yapıtı: yardımcı işlevin kendisi, ekranda tek öğe değil. |
| 7 | calisma.js:72 | Son eser () «…» | Eser belirsizken tek satır soru: son eser / yeni eser | — | Evet | Meczup | Cevap sohbette eser adıyla verilebilir. |
| 8 | calisma.js:80 | Yeni eser / araştırma | Eser belirsizken tek satır soru: son eser / yeni eser | — | Evet | Meczup | Cevap sohbette eser adıyla verilebilir. |
| 9 | calisma.js:167 | Eseri güncelle / Eseri oluştur | Eser kartını oluşturur / adını-türünü-odalarını değiştirir | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Tecrit adında video eseri aç, Kurgu ve Müzik olsun” denebilir; form yedekte kalır. |
| 10 | calisma.js:238 | «boş» | Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma | — | Hayır | — | Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı). |
| 11 | calisma.js:401 | Kural önerisini hazırla | Kurgu ajanı için kural önerisi hazırlar | Evet — Yapıldı (B1): benzer 3 düzeltmenden somut kural + altın örnek kendiliğinden çıkar, Bugün'de tek dokunuşla onaylanır; elle yazmak Elle’de. | Evet | Ajan sohbeti: Görsel ve Kurgu (ilgili ajan) | Ajanın kendi yöntemi; ajan sohbetinde “bunu kural yap” denir. |
| 12 | calisma.js:588 | Yeni hafıza kaydı | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 13 | calisma.js:588 | Karar olarak kaydet | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 14 | calisma.js:593 | Yeni sürüm kaydet | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 15 | calisma.js:729 | Yanıttan beceri taslağı çıkar | Ajan cevabından beceri taslağı çıkarır | Evet — Yapıldı (B1): benzer 3 düzeltmenden somut kural + altın örnek kendiliğinden çıkar, Bugün'de tek dokunuşla onaylanır; elle yazmak Elle’de. | Evet | Ajan sohbeti | “Bu yöntemi beceri yap” ajan sohbetinde denir. |
| 16 | calisma.js:732 | Karar olarak kaydet | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 17 | calisma.js:736 | Yayın taslağına al | Cevabı yayın taslağına aktarır | — | Evet | Oda sohbeti: Sosyal Medya | “Bunu X için taslak yap” Sosyal Medya sohbetinde. |
| 18 | calisma.js:739 | Kampanya taslağına al | Cevabı kampanya taslağına aktarır | — | Evet | Oda sohbeti: Pazarlama | Pazarlama odasının işi. |
| 19 | calisma.js:743 | Yanıtı ajan klasörüne kaydet | Ajan cevabını ajan klasörüne dosya olarak kaydeder | — | Evet | Ajan sohbeti | “Bunu taslaklarına kaydet” denebilir. |
| 20 | calisma.js:746 | Dosyayı kaydet | Ajan cevabını ajan klasörüne dosya olarak kaydeder | — | Evet | Ajan sohbeti | “Bunu taslaklarına kaydet” denebilir. |
| 21 | calisma.js:756 | Üretim teklifine al | Cevabı üretim teklifine çevirir | — | Evet | Meczup | Üretim teklifi işi Meczup üzerinden açılır. |
| 22 | calisma.js:759 | Yanıtı teslim için düzenle | Cevabı açık iş teslimine dönüştürür | — | Evet | Ajan sohbeti | Teslimi ajan yapar; “bunu teslim et” denir. |
| 23 | calisma.js:797 | «boş» | Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma | — | Hayır | — | Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı). |
| 24 | calisma.js:810 | @ «…» | Oda sohbetinde ajanı anar (@Ajan) | — | Hayır | — | Mesajın bir parçası; zaten yazarak yapılır. |
| 25 | calisma.js:900 | Gönder | Oda/ajan sohbetine mesaj gönderir | — | Hayır | — | Söylemenin kendisi. |
| 26 | calisma.js:920 | Çıkar | Önizlemeden bir hafıza kaydını çıkarır | — | Hayır | — | Ücretli gönderim önizlemesinin parçası (yalnız sahip seçerse görünür). |
| 27 | calisma.js:933 | Gemini’ye gönder | Önizlenen bağlamı modele gönderir | — | Hayır | — | Yalnız sahip “önizle” ayarını açtıysa; varsayılanda yok (M3-soru 2). |
| 28 | calisma.js:1033 | Sanal işlemi kaydet | Sanal portföyde al/sat kaydı | — | Kısmen | Oda sohbeti: Finans | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Sanal işlem söylenebilir; tutar ve yön sahibin kararı (al-sat şimdilik sanal). |
| 29 | calisma.js:1069 | Geçmiş veride dene | Stratejiyi geçmiş veride sınar | — | Evet | Oda sohbeti: Finans | “Bu stratejiyi son 1 yılda dene” denir. |
| 30 | calisma.js:1093 | Arama ifadesini Crossref’e gönder | Akademik kaynak araması | — | Evet | Oda sohbeti: Tasarı | Araştırma Tasarı Odası'nın işi. |
| 31 | calisma.js:1098 | Kaynak notu oluştur | Bulunan kaynaktan not oluşturur | Evet — Yapıldı (M17-c5): Fed/gündem kaynaklarını Meczup kendisi okur (ders + Esin Atlası); sahibin kendi akademik aramasındaki seçim tek dokunuşla nota döner. | Evet | Oda sohbeti: Tasarı | “Şu kaynağı nota al” denir. |
| 32 | calisma.js:1212 | YouTube’a özel yükle | Videoyu YouTube'a özel olarak yükler | — | Kısmen | Oda sohbeti: Sosyal Medya | Söylenebilir; yükleme dışa dönük işlem, onay kartı yine gelir. |
| 33 | calisma.js:1582 | Düzenle | Yayın / kart taslağını düzenleme ekranını açar | — | Evet | Oda sohbeti: Sosyal Medya | “Açıklamayı kısalt” denir; ekran yedekte. |
| 34 | calisma.js:1627 | Yayın bağlantısını kaydet | Yayımlanmış içeriğin bağlantısını kaydeder | Evet — Yapıldı (M21-b): API'li yayının bağlantısı kendiliğinden kaydedilir; elle yayında Meczup sorar. | Evet | Meczup | Yapıldı (M21-b): Meczup bağlantıyı sohbette ve Bugün'de sorar, cevaptaki bağlantı kaydedilir (YouTube ise takibe de girer); form kapalı “Elle seçenekler” altında. |
| 35 | calisma.js:1678 | Fırsatı kaydet | Fırsat / yarışma kaydı açar | Evet — Yapıldı (M17-c6): radar ve oda taramaları çağrıları kendisi işler (GEL-025 K9); kendin eklemek/düzeltmek Elle’de. | Evet | Oda sohbeti: Analiz Masası | Fırsat takibi Analiz Masası'nın işi. |
| 36 | calisma.js:1726 | Kartı düzenle | Yayın / kart taslağını düzenleme ekranını açar | — | Evet | Oda sohbeti: Sosyal Medya | “Açıklamayı kısalt” denir; ekran yedekte. |
| 37 | calisma.js:1852 | Veriyi getir | Google raporunu çeker | Evet — Yapıldı (M21-d): Google raporları bağlı hesaptan kendiliğinden gelir; sohbette istenince de getirilir. | Evet | Meczup | Yapıldı (M21-d): Search Console, AdSense, Gmail (ve geliştirici belirteci bir kez verilmişse Google Ads) bağlı Google hesabından kendiliğinden gelir, belirteç istenmez; sohbette istenince getirilir; belirli sorgu formu kapalı “Elle seçenekler” altında. |
| 38 | calisma.js:1920 | Kaydet | Model bildirimini kabul eder | — | Sınıf yanlış | — | Karar sınıfına alınmalı (bildirime evet). |
| 39 | calisma.js:1990 | «boş» | Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma | — | Hayır | — | Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı). |
| 40 | calisma.js:2474 | Kaynak ses aralığını sabitle | Kurgu için kaynak ses aralığını sabitler | Evet — Yapıldı (M17-c5): kampanya işinin fırsat kaynağı teslime kendisi bağlanır; aralık seçilmezse ses bütünüyle kullanılır. Başka kaynak ya da bölüm seçmek Elle’de. | Evet | Oda sohbeti: Görsel ve Kurgu | “Vokal 0:12–1:40 arası” denir. |
| 41 | calisma.js:2505 | görevini aç «…» | Destek görevinin ekip işini açar | — | Hayır | — | Gezinme. |
| 42 | calisma.js:2733 | «labels[action]» | Açık işte teslim / düzelt / onayla eylemleri | — | Kısmen | Ajan sohbeti | Teslim ve düzeltme söylenebilir; onay karar sınıfında kalmalı. |
| 43 | calisma.js:2852 | Bu videoyu esere bağla ve takip et | Videoyu esere bağlar, ölçüm takibine alır | Evet — Yapıldı (M21-a): Atölye'den yayımlanan her video esere bağlanır, ölçümü kendiliğinden çekilir. | Evet | Oda sohbeti: Analiz Masası | Yapıldı (M21-a): Atölye'den yayımlanan video kendiliğinden esere bağlanır ve takibe girer; başka video sohbette verilince bağlanır; form kapalı “Elle seçenekler” altında. |
| 44 | calisma.js:2898 | Kampanya taslağına al | Cevabı kampanya taslağına aktarır | — | Evet | Oda sohbeti: Pazarlama | Pazarlama odasının işi. |
| 45 | calisma.js:2972 | Takibe ekle | Ödeme / tahsilat vadesini takibe ekler (eser muhasebesi; video değil) | — | Evet | Meczup | Yapıldı (M29): İş Birlikleri ve Pazarlama ajanları anlaşma/teklif/faturadaki vadeyi kendileri kaydeder; sahip sohbette söyleyince Meczup kaydeder (eksikse tek satır sorar, “geri al” siler); vade yaklaşınca/geçince tek satır hatırlatma; form kapalı “Elle seçenekler” altında. |
| 46 | calisma.js:2996 | «entry.document_name» | Muhasebe belgesini açar / günceller | — | Kısmen | Oda sohbeti: Muhasebe | Güncelleme söylenebilir; belge dosyası sahipten gelir. |
| 47 | calisma.js:3000 | Belgeyi güncelle | Muhasebe belgesini açar / günceller | — | Kısmen | Oda sohbeti: Muhasebe | Güncelleme söylenebilir; belge dosyası sahipten gelir. |
| 48 | calisma.js:3078 | «work.title» | Listeden eseri / yayını açar | — | Hayır | — | Gezinme. |
| 49 | calisma.js:3131 | «item.title» | Listeden eseri / yayını açar | — | Hayır | — | Gezinme. |
| 50 | calisma.js:3224 | Kaynağı teslim sürümüne ekle | Kaynak dosyayı teslim sürümüne bağlar | Evet — Yapıldı (M17-c5): kampanya işinin fırsat kaynağı teslime kendisi bağlanır; aralık seçilmezse ses bütünüyle kullanılır. Başka kaynak ya da bölüm seçmek Elle’de. | Evet | Ajan sohbeti | Teslimi hazırlayan ajanın işi. |
| 51 | calisma.js:3241 | Denetim sonucunu kaydet | Elle denetim / değerlendirme sonucu yazar | — | Kısmen | Oda sohbeti (ilgili oda) | Oda denetimi kendiliğinden; sahibin kendi değerlendirmesi söylenebilir. |
| 52 | calisma.js:3319 | Değerlendirmeyi kaydet | Elle denetim / değerlendirme sonucu yazar | — | Kısmen | Oda sohbeti (ilgili oda) | Oda denetimi kendiliğinden; sahibin kendi değerlendirmesi söylenebilir. |
| 53 | calisma.js:3358 | Sesi yerelde oku ve sahne planını kaydet | Sesten sahne planı çıkarır | Evet — Yapıldı (M17-c5): üretimde sahne planı film tahtasında sesten kendisi çıkar; KURGU-01 ajan denemesi Elle’de. | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; “sesten sahne planı çıkar”. |
| 54 | calisma.js:3459 | Klasöre yerleştir | Dosyayı oda/ajan klasörüne taşır | Evet — Yapıldı (M17-c5): yüklenen dosya türüne ve eserin odalarına göre kendisi yerleşir; değiştirmek “Elle seçenekler · klasörü değiştir”. | Evet | Meczup | “Bu dosya Kurgu'nun kaynaklarına” denir; çoğu zaman kendiliğinden. |
| 55 | calisma.js:3498 | Araç seçeneği ekle | Ajana üretim aracı ekler / araç önerisi ister | — | Evet | Ajan sohbeti | Ajanın kendi araç önerisi sohbetten. |
| 56 | calisma.js:3597 | Ajandan araç önerisi al | Ajana üretim aracı ekler / araç önerisi ister | Evet — Yapıldı (B1): brief hazır gelince ajanın araç önerisi kendiliğinden alınır; düğme Elle’de. | Evet | Ajan sohbeti | Ajanın kendi araç önerisi sohbetten. |
| 57 | calisma.js:3758 | Sonucu seçilen işe bağla | Kaydı kendiliğinden tamamlanan elle üretim sonucunu seçilen işe bağlar | — | Kısmen | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Kayıt kendiliğinden (M17-c4); hangi işe bağlanacağı sahibin seçimi, “bu sonucu Kurgu işine bağla” denebilir. |
| 58 | chat-workspace.js:56 | − | Sohbet penceresini küçültür / kapatır | — | Hayır | — | Pencere denetimi; iş başlatmaz (gezinme sınıfına alınmalı). |
| 59 | chat-workspace.js:67 | × | Sohbet penceresini küçültür / kapatır | — | Hayır | — | Pencere denetimi; iş başlatmaz (gezinme sınıfına alınmalı). |
| 60 | chat-workspace.js:78 | «title» | Açık sohbet sekmesine geçer | — | Hayır | — | Gezinme; iş başlatmaz. |
| 61 | chat-workspace.js:198 | «action.label» | Mesaj altı simgeleri (kopyala, alıntıla, talimata çevir…) | — | Kısmen | Meczup | Talimata çevirme söylenebilir; kopyala/alıntı sahibin kendi kullanımı. |
| 62 | chat-workspace.js:427 | Talimata çevir | Seçilen mesajları talimata çevirip işi başlatır | — | Evet | Meczup | Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3). |
| 63 | chat-workspace.js:428 | Seç | Sohbette mesaj seçme kipini açar | — | Hayır | — | Talimata çevirmenin ön adımı; seçimin kendisi söylenemez. |
| 64 | chat-workspace.js:484 | Derle | Seçilen mesajları talimata çevirip işi başlatır | — | Evet | Meczup | Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3). |
| 65 | chat-workspace.js:485 | Talimata çevir | Seçilen mesajları talimata çevirip işi başlatır | — | Evet | Meczup | Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3). |
| 66 | dis-servisler.js:52 | Gönder | Gmail taslağını gönderir | — | Hayır | — | Dışa gönderim: karar sınıfına alınmalı (yalnız sahip onayıyla). |
| 67 | dis-servisler.js:69 | Gmail'e taslak olarak koy | Gmail'e taslak koyar | — | Evet | Oda sohbeti: İş Birlikleri | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Taslak yazımı odanın işi; gönderim sahipte. |
| 68 | dis-servisler.js:87 | Drive'da ara | Drive'da dosya arar / esere alır | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Drive'da Eşik notlarını bul, esere ekle” denir. |
| 69 | dis-servisler.js:94 | Esere al | Drive'da dosya arar / esere alır | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Drive'da Eşik notlarını bul, esere ekle” denir. |
| 70 | dis-servisler.js:173 | Dağıtım paketini hazırla | Müzik dağıtım paketini hazırlar | — | Evet | Oda sohbeti: Müzik Atölyesi | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Müzik odasının işi. |
| 71 | episode-studio.js:43 | «lbl» | Bölüm stüdyosunda bölüme atlar | — | Hayır | — | Gezinme. |
| 72 | episode-studio.js:100 | Bu örneklerle uzman görüşünü al | Örneklerle uzman görüşü ister | — | Evet | Ajan sohbeti | İlgili ajana sorulur. |
| 73 | episode-studio.js:314 | Aynı videoyu kontrol et | Yüklenen videonun aynı olup olmadığını denetler | Evet — Vakti gelince ya da değişince kendisi yapılır. | Evet | Meczup | Denetim kendiliğinden olmalı (otomatik adayı). |
| 74 | episode-studio.js:569 | Seçili dillerde düzelt | Seçili dillerde çeviri düzeltmesi başlatır | — | Evet | Oda sohbeti: Yazı Atölyesi | “İngilizce altyazıda şu satırı düzelt” denir. |
| 75 | episode-studio.js:728 | + Ek sahne / Flow klibi ekle | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 76 | episode-studio.js:757 | 2.5D sahne planını oluştur | 2.5D sahne planı / önizleme üretir | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi. |
| 77 | episode-studio.js:800 | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | MP4 üretimini başlatır (bilgisayar istasyonu) | — | Evet | Meczup | “Bölüm 2 videosunu hazırla” denir; istasyonu Meczup seçer. |
| 78 | episode-studio.js:843 | ↑ Yukarı | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 79 | episode-studio.js:844 | ↓ Aşağı | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 80 | episode-studio.js:845 | Sahneyi sil | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 81 | episode-studio.js:869 | + Yeni sahne ekle | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 82 | episode-studio.js:873 | Sahne değişikliklerini kaydet | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 83 | episode-studio.js:939 | Seri oluştur ve eseri bağla | Seri açar ve eseri bağlar | — | Evet | Meczup | “Eşik'i Ses ve Yankı serisine bağla” denir. |
| 84 | episode-studio.js:970 | Taslağı kaydet | Bölüm metin taslağını kaydeder | — | Evet | Oda sohbeti: Yazı Atölyesi | Taslağı oda yazar; sahip düzeltmeyi söyler. |
| 85 | episode-studio.js:1093 | Kalan ölçüm dönemlerini sürdür | Kalan ölçüm dönemlerini sürdürür | Evet — Vakti gelince ya da değişince kendisi yapılır. | Evet | Meczup | Kendiliğinden olmalı (otomatik adayı). |
| 86 | flow.js:52 | Yine de yerleştir (kırpılır) | Yönü tutmayan Flow klibini yerleştirir / çıkarır | — | Kısmen | Oda sohbeti: Görsel ve Kurgu | Söylenebilir ama karar sahibin (karar sınıfına yakın). |
| 87 | flow.js:56 | Klibi çıkar | Yönü tutmayan Flow klibini yerleştirir / çıkarır | — | Kısmen | Oda sohbeti: Görsel ve Kurgu | Söylenebilir ama karar sahibin (karar sınıfına yakın). |
| 88 | flow.js:84 | Klibi getir | Flow klibini cihazdan getirir | — | Hayır | — | Dosyayı yalnız sahip seçebilir (Flow dışarıda üretilir). |
| 89 | flow.js:99 | … · … · … sn | Flow isteğinin ayrıntısını açar | — | Hayır | — | Gezinme. |
| 90 | gel005.js:90 | Kaynaklarda ara (isteğe bağlı) | Esin kaynaklarında arar | — | Evet | Oda sohbeti: Tasarı | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Araştırma Tasarı'nın işi. |
| 91 | gel005.js:108 | Bu kaynağı Atlas’a kaydet | Kaynağı / esin kartını Atlas'a kaydeder | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. “Bunu esin atlasına ekle” denir. |
| 92 | gel005.js:132 | Kaynağı kaydet | Kaynağı / esin kartını Atlas'a kaydeder | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. “Bunu esin atlasına ekle” denir. |
| 93 | gel005.js:153 | Bağımsız esin kartını oluştur | Kaynağı / esin kartını Atlas'a kaydeder | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. “Bunu esin atlasına ekle” denir. |
| 94 | hafiza.js:224 | Seriye bağla | Hafıza kaydını seriye / gündeme bağlar | Evet — Yapıldı (M17-c6): adı seriyi taşıyan eser kendisi bağlanır (auto_link); adı geçmeyeni bağlamak Elle’de. | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Söylenebilir. |
| 95 | hafiza.js:305 | Gündeme ekle | Hafıza kaydını seriye / gündeme bağlar | Evet — Yapıldı (M17-c6): gündem ve özel günler kendiliğinden izlenir (K9); kendi gündem kaydın Elle’de. | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Söylenebilir. |
| 96 | hafiza.js:382 | «label» | Hafıza şeridindeki hızlı eylemler | — | Kısmen | Meczup | Kayıt ekleme söylenebilir; silme/ayar sahipte. |
| 97 | kabul.js:216 | Şimdi sor | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 98 | kabul.js:310 | Sürdür | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 99 | kabul.js:330 | Sürdür / Başla | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 100 | kabul.js:332 | Baştan başla | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 101 | kayitlar.js:76 | «note» | Hata/öneri kaydında karar eylemleri | — | Sınıf yanlış | — | Karar sınıfına alınmalı. |
| 102 | kayitlar.js:89 | Kutuya ekle | Sonraki tur kutusuna / GitHub'a hata kaydı | Evet — Yapıldı (M17-c6): kutu kendisi dolar, kendi fikrin Elle’de; hata taslağı bölüm açılınca kendisi yazılır. | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu hata olarak kaydet / GitHub'a gönder” denir; dışa gönderim onayla. |
| 103 | kayitlar.js:139 | GitHub’a gönder | Sonraki tur kutusuna / GitHub'a hata kaydı | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu hata olarak kaydet / GitHub'a gönder” denir; dışa gönderim onayla. |
| 104 | kurgu-review.js:99 | İzlediğim zaman koduna gözlem kaydet | İzlenen zaman koduna gözlem notu | — | Evet | Oda sohbeti: Görsel ve Kurgu | “1:20'de ışık sert” denir; zamanı oynatıcıdan sahip verir. |
| 105 | kurgu.js:62 | Sesli kaba kurgu önizlemesini aç | Kaba kurgu / altyazı denetimi / WebM üretimi | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 106 | kurgu.js:91 | ·  sn «…» | Kaba kurguda konuşmacı bölümüne atlar | — | Hayır | — | Oynatıcıda gezinme (çıktı sınıfına alınmalı). |
| 107 | kurgu.js:153 | Yerelde gerçek WebM video kaydet · 320×180 | Kaba kurgu / altyazı denetimi / WebM üretimi | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 108 | kurgu.js:205 | Bu gerçek WebM videoyu eserin taslaklarına kaydet | Kaba kurgu / altyazı denetimi / WebM üretimi | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 109 | masa.js:86 | Dosyayı Meczup Havuzuna Bırak | Dosyayı ortak havuza bırakır | — | Hayır | — | Dosyayı yalnız sahip seçer; sohbette 📎 aynı işi yapar. |
| 110 | masa.js:119 | 🎬 «…» | Masadaki öneriden üretim / zincir başlatır | — | Evet | Meczup | Öneri zaten Meczup'tan; “evet, başlat” denir. |
| 111 | masa.js:126 | 🚀 «…» | Masadaki öneriden üretim / zincir başlatır | — | Evet | Meczup | Öneri zaten Meczup'tan; “evet, başlat” denir. |
| 112 | masa.js:185 | · «…» | Alt akıştaki işi açar | — | Hayır | — | Gezinme. |
| 113 | masa.js:198 | Eser ekle | Yeni eser açar | — | Evet | Meczup | Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Yeni eser aç: …” denir. |
| 114 | masa.js:199 | «work.title» | Eser seçer | — | Hayır | — | Gezinme. |
| 115 | meczup-dialogue.js:116 | «label» | Sohbet satırındaki iş düğmeleri (Başlat, Geri al, Yeniden dene…) | — | Evet | Meczup | M26 ile doğal cevap: “başlat”, “geri al”, “yeniden dene”. |
| 116 | meczup-dialogue.js:176 | 🎙 | Sesle mesaj (konuşmayı yazıya çevirir) | — | Hayır | — | Söylemenin sesli yolu. |
| 117 | meczup-dialogue.js:278 | ◉ «…» | Sohbetin bağlı olduğu eseri gösterir / değiştirir | — | Evet | Meczup | “Bundan sonra Tecrit üzerine konuşalım” denebilir; Meczup bağlamı kendisi değiştirir. |
| 118 | meczup-dialogue.js:290 | Son eser () «…» | Sohbet bağlamını son esere / yeni esere çevirir | — | Evet | Meczup | Eser adıyla söylenir; tek satır soru zaten sohbette. |
| 119 | meczup-dialogue.js:297 | Yeni eser / araştırma | Sohbet bağlamını son esere / yeni esere çevirir | — | Evet | Meczup | Eser adıyla söylenir; tek satır soru zaten sohbette. |
| 120 | meczup-dialogue.js:549 | Meczup’a sohbet mesajı gönder | Meczup'a mesaj gönderir | — | Hayır | — | Söylemenin kendisi bu düğme. |
| 121 | meczup-dialogue.js:657 | Dosya ekle | Sohbete dosya ekler (📎) | — | Hayır | — | Dosyayı yalnız sahip seçebilir (cihazdaki dosya). |
| 122 | pazarlama.js:32 | Kampanya brifini kaydet | Kampanya brifi yazar | — | Evet | Oda sohbeti: Pazarlama | Pazarlama odasının işi. |
| 123 | pazarlama.js:56 | Sonucu esere bağla | Kampanya sonucunu / harcamayı kaydeder | Evet — Yapıldı (M22): kampanya sonucunu Meczup yazar, sen yalnız onaylarsın. | Kısmen | Meczup | Yapıldı (M22): sonucu ve çıkarımı Meczup YouTube ölçümünden yazar, sen Bugün'de ya da sohbette onaylarsın; harcama/gelir sohbette söylenir ya da Meczup sorarken ister; form kapalı “Elle seçenekler” altında. |
| 124 | pazarlama.js:163 | Kaydı ekle | Kampanya sonucunu / harcamayı kaydeder | — | Kısmen | Meczup | Yapıldı (M22): sonucu ve çıkarımı Meczup YouTube ölçümünden yazar, sen Bugün'de ya da sohbette onaylarsın; harcama/gelir sohbette söylenir ya da Meczup sorarken ister; form kapalı “Elle seçenekler” altında. |
| 125 | personal-studio.js:17 | Eseri aç ve Meczup’la devam et | Eseri açar / ilk eseri ekler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Söylenebilir. |
| 126 | personal-studio.js:30 | İlk eseri ekle | Eseri açar / ilk eseri ekler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Söylenebilir. |
| 127 | personal-studio.js:106 | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Sohbetteki emir aynı zinciri başlatır (M2). |
| 128 | personal-studio.js:249 | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Sohbetteki emir aynı zinciri başlatır (M2). |
| 129 | personal-studio.js:364 | Çalışma kapsamını gör | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Sohbetteki emir aynı zinciri başlatır (M2). |
| 130 | personal-studio.js:382 | Bu kapsamla çalışmaya başla | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Sohbetteki emir aynı zinciri başlatır (M2). |
| 131 | personal-studio.js:427 | · «…» | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 132 | personal-studio.js:434 | Seçili bülten kayıtlarını içe aktar | Bülten / kaynak dosyasını içe aktarır | — | Kısmen | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Dosya sahipten; içe aktarmayı Meczup yapar. |
| 133 | personal-studio.js:464 | «out.name» | Çıktı dosyasını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 134 | personal-studio.js:471 | Düzeltme kapsamını hazırla | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Sohbetteki emir aynı zinciri başlatır (M2). |
| 135 | personal-studio.js:485 | «label» | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 136 | personal-studio.js:502 | Seçtiğim kaynağı içe aktar | Bülten / kaynak dosyasını içe aktarır | — | Kısmen | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Dosya sahipten; içe aktarmayı Meczup yapar. |
| 137 | personal-studio.js:510 | Seçili bülten dosyasını aktar | Bülten / kaynak dosyasını içe aktarır | — | Kısmen | Meczup | Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Dosya sahipten; içe aktarmayı Meczup yapar. |
| 138 | personal-studio.js:523 | Bu görsel kimliği ve referansı kaydet | Görsel kimlik / sahne tarifi kaydeder | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasına söylenir. |
| 139 | personal-studio.js:541 | Sahne tarifini kaydet | Görsel kimlik / sahne tarifi kaydeder | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasına söylenir. |
| 140 | personal-studio.js:679 | · «…» | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 141 | personal-studio.js:746 | İncelenmek üzere beceri öner | Ajana beceri önerir | Evet — Yapıldı (B1): ajanın kural/beceri önerisi düzeltmelerinden kendiliğinden çıkar; elle önermek Elle’de. | Evet | Ajan sohbeti | Ajan kendi becerisini önerir. |
| 142 | personal-studio.js:764 | · / ( / ) | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 143 | personal-studio.js:769 | Bu içeriği seçili araca gönder | İçeriği MCP aracına gönderir / şablon seçer | — | Evet | Meczup | “Suno'da üret” gibi söylenir; araç Meczup seçer. |
| 144 | personal-studio.js:770 | «out.name» | Çıktı dosyasını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 145 | personal-studio.js:792 | Şablon: «…» | İçeriği MCP aracına gönderir / şablon seçer | — | Evet | Meczup | “Suno'da üret” gibi söylenir; araç Meczup seçer. |
| 146 | personal-studio.js:847 | Bu sanal işlemi kaydet | Sanal işlem / ekstre karşılaştırma | — | Kısmen | Oda sohbeti: Finans | İşlem söylenebilir; ekstre dosyası sahipten. |
| 147 | personal-studio.js:849 | CSV ekstreyi kayıtlarla karşılaştır | Sanal işlem / ekstre karşılaştırma | — | Kısmen | Oda sohbeti: Finans | İşlem söylenebilir; ekstre dosyası sahipten. |
| 148 | project-center.js:55 | «label» | Eser merkezi form yardımcısı (projectForm) | — | Hayır | — | Envanter yapıtı: yardımcı işlev. |
| 149 | project-center.js:135 | Seçili dosyaları ekle | Esere toplu dosya ekler | — | Hayır | — | Dosyayı yalnız sahip seçer. |
| 150 | project-center.js:234 | Teslim paketini kaydet | Çok dosyalı teslim paketi kurar | Evet — Yapıldı (M17-c5): ajan teslimi tek dosya, paket gerekmez; sahibin dosyalarıyla paket Elle’de, roller dosya türünden kendisi dolar. | Evet | Ajan sohbeti | Paketi teslim eden ajan kurar. |
| 151 | project-center.js:403 | Yerel kullanım ölçümünü sil | Yerel ölçüm kaydını siler | — | Sınıf yanlış | — | Karar sınıfına alınmalı (silme). |
| 152 | suno.js:31 | «option.label» | Suno sorusuna cevap verir | — | Evet | Oda sohbeti: Müzik Atölyesi | Cevap sohbette verilebilir. |
| 153 | suno.js:59 | «out.name» | Suno çıktısını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 154 | suno.js:77 | «out.name» | Suno çıktısını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 155 | index.html:111 | Bir hedef üzerinde çalış #start-personal-work | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 156 | index.html:199 | Dosya ekle #bottom-file | Alt satırdan dosya ekler | — | Hayır | — | Dosyayı yalnız sahip seçer. |
| 157 | index.html:202 | Yeni talimat #toggle-composer | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 158 | index.html:211 | Kaydet | Masa notunu kaydeder | — | Evet | Meczup | “Not al: …” denir. |
| 159 | index.html:198 | #bottom-brief | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 160 | index.html:209 | #note-form | Masa notunu kaydeder | — | Evet | Meczup | “Not al: …” denir. |

## Ek · Eser ekranındaki "Diğer" (sahip, 8 Aralık: "bir birini doğuran pencere/düğme/form")

Bunlar envanterde "gezinme" (iş başlatmıyor, başka ekran açıyor); M17'ye öneri olarak eklendi, **senin onayınla** kodlanır. Hedef: eser tek sayfa, ayrı ekran açılmaz, en çok bir katman katlanır; eserden bir işe en çok 2 dokunuş.

| Diğer'deki ekran | Ne olur (önce otomasyon) |
| --- | --- |
| ⚡ Uçtan uca zincir & onay paketi | Kalkar: işin durumu sohbet satırında, sonuç sohbete gelir (M26). |
| Ekip akışı | Eser sayfasında küçük "Son işler" bölümü (çalışan / sonucu gelen); ayrıntı Meczup'a sorulur. |
| Rutinler ve karar kutusu | Kalkar: rutinler kendiliğinden çalışıyor, kararlar zaten Bugün'de. Ayar "Elle seçenekler"de. |
| Oda erişimini düzenle | Kalkar: Meczup işe göre odayı kendisi açıyor; istersen "Pazarlama'yı aç" dersin. |
| Kampanyalar ve çıkarımlar | Sonucu Meczup yazar (M22); sayfada tek satır "son kampanya: …". |
| Üretim teklifleri | Bekleyen teklif varsa Bugün'de karar; ekran kalkar. |
| Oda ve ajan dosyaları | Dosyalar bölümü yeter; klasöre yerleştirme kendiliğinden. Ayrıntı "Elle seçenekler"de. |
| Performans | Ölçüm kendiliğinden çekilir (M21); sayfada tek satır özet, Meczup haftalık söyler. |
| Muhasebe | Sayfada tek satır (bu ay gelir/gider); girişler sohbetten ya da belgeyle. |
| Sağlayıcılar ve biçimler | Eserle ilgisi yok: Ayarlar'a taşınır. |
| Bölüm stüdyosu, üretim, belgeler, klasörler, gelişmiş araçlar | Otomatik olanlar (yukarıdaki "Kendiliğinden" sütunu) kalkar; kalanlar tek kapalı "Elle seçenekler" altında. |
