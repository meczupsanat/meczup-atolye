# M17 · "İstek" inceleme listesi (sahibin kararı için)

Bu dosya `python3 scripts/m17_istek_listesi.py` ile üretilir; elle düzenleme. Öğeler güncel koddan (`scripts/ekran_envanteri.py`, "istek" sınıfı), karar satırları betikteki kurallardan.

**Toplam 193 öğe.** (M17 yazıldığında 173 idi; M4–M13 arası sınıflama ve yeni öğelerle bugün 193.) Sütunlar: ne başlatıyor · söylenerek yapılabilir mi · kime söylenir (Meczup'a mı, ilgili oda/ajan sohbetine mi) · neden.

| Söylenerek | Sayı | Anlamı |
| --- | --- | --- |
| Evet | 120 | Sohbette söylenince aynı iş olur; form/düğme "Elle seçenekler" altına iner. |
| Kısmen | 20 | Söylenebilir ama bir parça sahipte kalır (dosya, tutar, karar). |
| Hayır | 46 | Söylemenin kendisi, dosya seçimi ya da gezinme; söylenecek iş değil. |
| Sınıf yanlış | 7 | "İstek" değil: karar ya da çıktı sınıfına alınmalı (envanter düzeltmesi). |

Söylenebilenlerin (Evet + Kısmen) gideceği yer: Meczup 73 · Oda sohbeti 51 · Ajan sohbeti 12 · Oda ya da ajan sohbeti 4.

**Önce otomasyon (GEL-026 §1.2, sahip 8 Aralık):** para harcamayan, her zaman onay listesinde olmayan, sanatsal/hukuki son yargı istemeyen ve dış API'si olan işlem elle kalmaz. Bu ölçüyle **46 öğe söylemeye bile gerek kalmadan kendiliğinden** olabilir ("Kendiliğinden" sütunu). Geri kalan "Evet/Kısmen" öğeler senin isteğinle başlayan işlerdir (ne istediğini sen söylersin); onların formları da kapalı "Elle seçenekler" altına iner.

| # | Dosya:satır | Öğe | Ne başlatıyor | Kendiliğinden | Söylenerek | Kime | Neden |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | atolye.js:480 | Ekip teslimi · «…» | Görevden ekip teslimini açar | — | Hayır | — | Gezinme. |
| 2 | atolye.js:1111 | «boş» | Odaya / ajana dokunma, haritada seçim | — | Hayır | — | Gezinme (oda haritası). |
| 3 | atolye.js:1155 | «boş» | Odaya / ajana dokunma, haritada seçim | — | Hayır | — | Gezinme (oda haritası). |
| 4 | atolye.js:1220 | «boş» | Odaya / ajana dokunma, haritada seçim | — | Hayır | — | Gezinme (oda haritası). |
| 5 | automation-studio.js:199 | Oda eşlemesini kaydet | RSS kaynağını odaya eşler | Evet — Meczup kaynağı okurken ilgili odayı kendisi seçer. | Evet | Meczup | “Bu kaynak Finans'a gitsin” denir. |
| 6 | automation-studio.js:742 | Taslak oluştur | Yorum için yanıt taslağı oluşturur | Evet — Rutin yorumlara yanıt taslağı kendiliğinden yazılır (karar sende). | Evet | Oda sohbeti: Sosyal Medya | Rutin yorumlar zaten kendiliğinden; diğerleri “cevap yaz” denir. |
| 7 | calisma.js:39 | «label» | Ortak düğme yardımcısı (studioButton) | — | Hayır | — | Envanter yapıtı: yardımcı işlevin kendisi, ekranda tek öğe değil. |
| 8 | calisma.js:53 | Son eser () «…» | Eser belirsizken tek satır soru: son eser / yeni eser | — | Evet | Meczup | Cevap sohbette eser adıyla verilebilir. |
| 9 | calisma.js:61 | Yeni eser / araştırma | Eser belirsizken tek satır soru: son eser / yeni eser | — | Evet | Meczup | Cevap sohbette eser adıyla verilebilir. |
| 10 | calisma.js:148 | Eseri güncelle / Eseri oluştur | Eser kartını oluşturur / adını-türünü-odalarını değiştirir | — | Evet | Meczup | “Tecrit adında video eseri aç, Kurgu ve Müzik olsun” denebilir; form yedekte kalır. |
| 11 | calisma.js:219 | «boş» | Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma | — | Hayır | — | Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı). |
| 12 | calisma.js:289 | Dosyayı ekle | Esere dosya ekler | — | Hayır | — | Dosyayı yalnız sahip seçebilir; sohbette 📎 aynı işi yapar. |
| 13 | calisma.js:297 | Bağlantıyı ekle | Esere dış bağlantı (URL) ekler | — | Evet | Meczup | Bağlantı mesajla verilir: “şu videoyu Eşik'e ekle”. |
| 14 | calisma.js:303 | «roomNames[room]» | Eser kartından oda sohbetini açar | — | Hayır | — | Gezinme. |
| 15 | calisma.js:429 | Kural önerisini hazırla | Kurgu ajanı için kural önerisi hazırlar | Evet — Düzeltmelerinden kural/beceri/araç önerisi kendiliğinden çıkar (GEL-026-B). | Evet | Ajan sohbeti: Görsel ve Kurgu (ilgili ajan) | Ajanın kendi yöntemi; ajan sohbetinde “bunu kural yap” denir. |
| 16 | calisma.js:566 | Görev ver | Oda/ajana görev formu açar | — | Evet | Oda ya da ajan sohbeti | Sohbette emir kipiyle zaten görev olur; form yedekte. |
| 17 | calisma.js:629 | Yeni hafıza kaydı | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 18 | calisma.js:629 | Karar olarak kaydet | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 19 | calisma.js:634 | Yeni sürüm kaydet | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 20 | calisma.js:783 | Yanıttan beceri taslağı çıkar | Ajan cevabından beceri taslağı çıkarır | Evet — Düzeltmelerinden kural/beceri/araç önerisi kendiliğinden çıkar (GEL-026-B). | Evet | Ajan sohbeti | “Bu yöntemi beceri yap” ajan sohbetinde denir. |
| 21 | calisma.js:786 | Karar olarak kaydet | Hafızaya not / karar / sürüm yazar | — | Evet | Meczup | “Bunu karar olarak kaydet” denebilir; karar yine sahibin. |
| 22 | calisma.js:790 | Yayın taslağına al | Cevabı yayın taslağına aktarır | — | Evet | Oda sohbeti: Sosyal Medya | “Bunu X için taslak yap” Sosyal Medya sohbetinde. |
| 23 | calisma.js:793 | Kampanya taslağına al | Cevabı kampanya taslağına aktarır | — | Evet | Oda sohbeti: Pazarlama | Pazarlama odasının işi. |
| 24 | calisma.js:797 | Yanıtı ajan klasörüne kaydet | Ajan cevabını ajan klasörüne dosya olarak kaydeder | — | Evet | Ajan sohbeti | “Bunu taslaklarına kaydet” denebilir. |
| 25 | calisma.js:800 | Dosyayı kaydet | Ajan cevabını ajan klasörüne dosya olarak kaydeder | — | Evet | Ajan sohbeti | “Bunu taslaklarına kaydet” denebilir. |
| 26 | calisma.js:810 | Üretim teklifine al | Cevabı üretim teklifine çevirir | — | Evet | Meczup | Üretim teklifi işi Meczup üzerinden açılır. |
| 27 | calisma.js:813 | Yanıtı teslim için düzenle | Cevabı açık iş teslimine dönüştürür | — | Evet | Ajan sohbeti | Teslimi ajan yapar; “bunu teslim et” denir. |
| 28 | calisma.js:847 | «boş» | Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma | — | Hayır | — | Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı). |
| 29 | calisma.js:860 | @ «…» | Oda sohbetinde ajanı anar (@Ajan) | — | Hayır | — | Mesajın bir parçası; zaten yazarak yapılır. |
| 30 | calisma.js:950 | Gönder | Oda/ajan sohbetine mesaj gönderir | — | Hayır | — | Söylemenin kendisi. |
| 31 | calisma.js:977 | Çıkar | Önizlemeden bir hafıza kaydını çıkarır | — | Hayır | — | Ücretli gönderim önizlemesinin parçası (yalnız sahip seçerse görünür). |
| 32 | calisma.js:990 | Gemini’ye gönder | Önizlenen bağlamı modele gönderir | — | Hayır | — | Yalnız sahip “önizle” ayarını açtıysa; varsayılanda yok (M3-soru 2). |
| 33 | calisma.js:1041 | «directLabel» | ⚡ Oda/ajan görev olarak alsın (doğrudan zincir) | — | Evet | Oda ya da ajan sohbeti | Emir kipindeki mesaj zaten görev; düğme M17-A1'de kalkabilir. |
| 34 | calisma.js:1115 | Coinbase fiyatını getir | Anlık fiyat çeker | Evet — Finans masası fiyatı zaten kendisi çeker; ekranda güncel fiyat durur. | Evet | Oda sohbeti: Finans | “BTC fiyatı ne?” — Finans odası veriyi kendisi çeker. |
| 35 | calisma.js:1121 | Sanal işlemi kaydet | Sanal portföyde al/sat kaydı | — | Kısmen | Oda sohbeti: Finans | Sanal işlem söylenebilir; tutar ve yön sahibin kararı (al-sat şimdilik sanal). |
| 36 | calisma.js:1157 | Geçmiş veride dene | Stratejiyi geçmiş veride sınar | — | Evet | Oda sohbeti: Finans | “Bu stratejiyi son 1 yılda dene” denir. |
| 37 | calisma.js:1181 | Arama ifadesini Crossref’e gönder | Akademik kaynak araması | — | Evet | Oda sohbeti: Tasarı | Araştırma Tasarı Odası'nın işi. |
| 38 | calisma.js:1186 | Kaynak notu oluştur | Bulunan kaynaktan not oluşturur | Evet — Araştırmada bulunan kaynak, işe yararsa nota kendisi döner (M6 okuma gibi). | Evet | Oda sohbeti: Tasarı | “Şu kaynağı nota al” denir. |
| 39 | calisma.js:1208 | Kaynak notu oluştur | Bulunan kaynaktan not oluşturur | Evet — Araştırmada bulunan kaynak, işe yararsa nota kendisi döner (M6 okuma gibi). | Evet | Oda sohbeti: Tasarı | “Şu kaynağı nota al” denir. |
| 40 | calisma.js:1303 | YouTube’a özel yükle | Videoyu YouTube'a özel olarak yükler | — | Kısmen | Oda sohbeti: Sosyal Medya | Söylenebilir; yükleme dışa dönük işlem, onay kartı yine gelir. |
| 41 | calisma.js:1673 | Düzenle | Yayın / kart taslağını düzenleme ekranını açar | — | Evet | Oda sohbeti: Sosyal Medya | “Açıklamayı kısalt” denir; ekran yedekte. |
| 42 | calisma.js:1718 | Yayın bağlantısını kaydet | Yayımlanmış içeriğin bağlantısını kaydeder | Evet — Atölye'den yayımlanan içeriğin bağlantısı kendiliğinden kaydedilir. | Evet | Meczup | Bağlantı mesajla verilir. |
| 43 | calisma.js:1768 | Fırsatı kaydet | Fırsat / yarışma kaydı açar | Evet — Tasarı radarı ve oda taramaları yarışma/festival çağrısını fırsat defterine kendisi işler (GEL-025 K9). | Evet | Oda sohbeti: Analiz Masası | Fırsat takibi Analiz Masası'nın işi. |
| 44 | calisma.js:1815 | Kartı düzenle | Yayın / kart taslağını düzenleme ekranını açar | — | Evet | Oda sohbeti: Sosyal Medya | “Açıklamayı kısalt” denir; ekran yedekte. |
| 45 | calisma.js:1908 | Veriyi getir | Ölçüm verisini çeker | Evet — Atölye'den yayımlanan her video esere bağlanır, ölçümü kendiliğinden çekilir (M21). | Evet | Oda sohbeti: Analiz Masası | Ölçüm bağlı hesaptan çekilir (M21). |
| 46 | calisma.js:1994 | Kaydet | Model bildirimini kabul eder | — | Sınıf yanlış | — | Karar sınıfına alınmalı (bildirime evet). |
| 47 | calisma.js:2064 | «boş» | Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma | — | Hayır | — | Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı). |
| 48 | calisma.js:2316 | Yerel müzik kaydını kurtar | Yarım kalan müzik isteğinin yerel kaydını kurtarır | Evet — Takılan işi Meczup kendisi kurtarır (M26 ilkesi). | Evet | Oda sohbeti: Müzik Atölyesi | Meczup takılan işi kendisi kurtarmalı (M26 ilkesi). |
| 49 | calisma.js:2517 | Kaynak ses aralığını sabitle | Kurgu için kaynak ses aralığını sabitler | Evet — Teslimde kullanılan kaynak ve ses aralığı kendiliğinden bağlanır. | Evet | Oda sohbeti: Görsel ve Kurgu | “Vokal 0:12–1:40 arası” denir. |
| 50 | calisma.js:2546 | görevini aç «…» | Destek görevinin ekip işini açar | — | Hayır | — | Gezinme. |
| 51 | calisma.js:2760 | «labels[action]» | Açık işte teslim / düzelt / onayla eylemleri | — | Kısmen | Ajan sohbeti | Teslim ve düzeltme söylenebilir; onay karar sınıfında kalmalı. |
| 52 | calisma.js:2880 | Bu videoyu esere bağla ve takip et | Videoyu esere bağlar, ölçüm takibine alır | Evet — Atölye'den yayımlanan her video esere bağlanır, ölçümü kendiliğinden çekilir (M21). | Evet | Oda sohbeti: Analiz Masası | “Şu videoyu Eşik'e bağla, takip et” denir. |
| 53 | calisma.js:2922 | Kampanya taslağına al | Cevabı kampanya taslağına aktarır | — | Evet | Oda sohbeti: Pazarlama | Pazarlama odasının işi. |
| 54 | calisma.js:2929 | Esere Pazarlama erişimi ekle | Esere Pazarlama odasını açar | Evet — Meczup işe göre odayı kendisi açar (M2b'de var). | Evet | Meczup | Oda erişimini Meczup açar (işe göre kendisi de açıyor). |
| 55 | calisma.js:2990 | Takibe ekle | Videoyu esere bağlar, ölçüm takibine alır | Evet — Atölye'den yayımlanan her video esere bağlanır, ölçümü kendiliğinden çekilir (M21). | Evet | Oda sohbeti: Analiz Masası | “Şu videoyu Eşik'e bağla, takip et” denir. |
| 56 | calisma.js:3014 | «entry.document_name» | Muhasebe belgesini açar / günceller | — | Kısmen | Oda sohbeti: Muhasebe | Güncelleme söylenebilir; belge dosyası sahipten gelir. |
| 57 | calisma.js:3018 | Belgeyi güncelle | Muhasebe belgesini açar / günceller | — | Kısmen | Oda sohbeti: Muhasebe | Güncelleme söylenebilir; belge dosyası sahipten gelir. |
| 58 | calisma.js:3096 | «work.title» | Listeden eseri / yayını açar | — | Hayır | — | Gezinme. |
| 59 | calisma.js:3149 | «item.title» | Listeden eseri / yayını açar | — | Hayır | — | Gezinme. |
| 60 | calisma.js:3242 | Kaynağı teslim sürümüne ekle | Kaynak dosyayı teslim sürümüne bağlar | Evet — Teslimde kullanılan kaynak ve ses aralığı kendiliğinden bağlanır. | Evet | Ajan sohbeti | Teslimi hazırlayan ajanın işi. |
| 61 | calisma.js:3259 | Denetim sonucunu kaydet | Elle denetim / değerlendirme sonucu yazar | — | Kısmen | Oda sohbeti (ilgili oda) | Oda denetimi kendiliğinden; sahibin kendi değerlendirmesi söylenebilir. |
| 62 | calisma.js:3334 | Değerlendirmeyi kaydet | Elle denetim / değerlendirme sonucu yazar | — | Kısmen | Oda sohbeti (ilgili oda) | Oda denetimi kendiliğinden; sahibin kendi değerlendirmesi söylenebilir. |
| 63 | calisma.js:3373 | Sesi yerelde oku ve sahne planını kaydet | Sesten sahne planı çıkarır | Evet — Ses dosyası esere girince sahne planı kendiliğinden çıkar. | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; “sesten sahne planı çıkar”. |
| 64 | calisma.js:3470 | Klasöre yerleştir | Dosyayı oda/ajan klasörüne taşır | Evet — Dosya yüklenince türüne ve işe göre ilgili oda/ajan klasörüne kendisi yerleşir. | Evet | Meczup | “Bu dosya Kurgu'nun kaynaklarına” denir; çoğu zaman kendiliğinden. |
| 65 | calisma.js:3508 | Araç seçeneği ekle | Ajana üretim aracı ekler / araç önerisi ister | — | Evet | Ajan sohbeti | Ajanın kendi araç önerisi sohbetten. |
| 66 | calisma.js:3607 | Ajandan araç önerisi al | Ajana üretim aracı ekler / araç önerisi ister | Evet — Düzeltmelerinden kural/beceri/araç önerisi kendiliğinden çıkar (GEL-026-B). | Evet | Ajan sohbeti | Ajanın kendi araç önerisi sohbetten. |
| 67 | calisma.js:3756 | Yerel kaydı ve işlem bağlantısını tamamla | Uzak araç sonucunu yerel kayda bağlar | Evet — Takılan işi Meczup kendisi kurtarır (M26 ilkesi). | Hayır | — | Teknik kurtarma; Meczup kendisi yapmalı (otomatik adayı). |
| 68 | chat-workspace.js:56 | − | Sohbet penceresini küçültür / kapatır | — | Hayır | — | Pencere denetimi; iş başlatmaz (gezinme sınıfına alınmalı). |
| 69 | chat-workspace.js:67 | × | Sohbet penceresini küçültür / kapatır | — | Hayır | — | Pencere denetimi; iş başlatmaz (gezinme sınıfına alınmalı). |
| 70 | chat-workspace.js:78 | «title» | Açık sohbet sekmesine geçer | — | Hayır | — | Gezinme; iş başlatmaz. |
| 71 | chat-workspace.js:198 | «action.label» | Mesaj altı simgeleri (kopyala, alıntıla, talimata çevir…) | — | Kısmen | Meczup | Talimata çevirme söylenebilir; kopyala/alıntı sahibin kendi kullanımı. |
| 72 | chat-workspace.js:427 | Talimata çevir | Seçilen mesajları talimata çevirip işi başlatır | — | Evet | Meczup | Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3). |
| 73 | chat-workspace.js:428 | Seç | Sohbette mesaj seçme kipini açar | — | Hayır | — | Talimata çevirmenin ön adımı; seçimin kendisi söylenemez. |
| 74 | chat-workspace.js:484 | Derle | Seçilen mesajları talimata çevirip işi başlatır | — | Evet | Meczup | Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3). |
| 75 | chat-workspace.js:485 | Talimata çevir | Seçilen mesajları talimata çevirip işi başlatır | — | Evet | Meczup | Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3). |
| 76 | cinecode-player.js:388 | 6 Kare Ön Kontrol Kolajı | 6 kareden ön kontrol kolajı üretir | Evet — Kurgu zincirinde ön kontrol kolajı kendiliğinden üretilir. | Evet | Oda sohbeti: Görsel ve Kurgu | “Ön kontrol kolajını hazırla” denir; çoğu zaman zincir içinde kendiliğinden. |
| 77 | dis-servisler.js:52 | Gönder | Gmail taslağını gönderir | — | Hayır | — | Dışa gönderim: karar sınıfına alınmalı (yalnız sahip onayıyla). |
| 78 | dis-servisler.js:69 | Gmail'e taslak olarak koy | Gmail'e taslak koyar | — | Evet | Oda sohbeti: İş Birlikleri | Taslak yazımı odanın işi; gönderim sahipte. |
| 79 | dis-servisler.js:87 | Drive'da ara | Drive'da dosya arar / esere alır | — | Evet | Meczup | “Drive'da Eşik notlarını bul, esere ekle” denir. |
| 80 | dis-servisler.js:94 | Esere al | Drive'da dosya arar / esere alır | — | Evet | Meczup | “Drive'da Eşik notlarını bul, esere ekle” denir. |
| 81 | dis-servisler.js:173 | Dağıtım paketini hazırla | Müzik dağıtım paketini hazırlar | — | Evet | Oda sohbeti: Müzik Atölyesi | Müzik odasının işi. |
| 82 | episode-studio.js:43 | «lbl» | Bölüm stüdyosunda bölüme atlar | — | Hayır | — | Gezinme. |
| 83 | episode-studio.js:100 | Bu örneklerle uzman görüşünü al | Örneklerle uzman görüşü ister | — | Evet | Ajan sohbeti | İlgili ajana sorulur. |
| 84 | episode-studio.js:271 | Bölümün yayın hedeflerini birlikte önizle | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 85 | episode-studio.js:310 | Aynı videoyu kontrol et | Yüklenen videonun aynı olup olmadığını denetler | Evet — Vakti gelince ya da değişince kendisi yapılır. | Evet | Meczup | Denetim kendiliğinden olmalı (otomatik adayı). |
| 86 | episode-studio.js:353 | Dil paketini sabitle | Bölümün dil paketini dondurur | Evet — Sonucu onayladığında dil paketi kendiliğinden dondurulur. | Kısmen | Meczup | Söylenebilir; dondurma sahibin kararı (karar sınıfına yakın). |
| 87 | episode-studio.js:406 | Parçaları ve toplam çeviri maliyetini gör | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 88 | episode-studio.js:449 | Seçili düzeltmenin yeni maliyetini gör | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 89 | episode-studio.js:529 | Tanıtım üretimini ve toplam maliyeti gör | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 90 | episode-studio.js:564 | Seçili dillerde düzelt | Seçili dillerde çeviri düzeltmesi başlatır | — | Evet | Oda sohbeti: Yazı Atölyesi | “İngilizce altyazıda şu satırı düzelt” denir. |
| 91 | episode-studio.js:589 | Gerçek tanıtım yayın hedeflerini gör | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 92 | episode-studio.js:642 | Devir özetini şimdi yenile | Orkestra devir özetini yeniler | Evet — Vakti gelince ya da değişince kendisi yapılır. | Hayır | — | Elle yenileme: olayla kendiliğinden olmalı (M13'ün devamı, otomatik adayı). |
| 93 | episode-studio.js:717 | + Ek sahne / Flow klibi ekle | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 94 | episode-studio.js:746 | 2.5D sahne planını oluştur | 2.5D sahne planı / önizleme üretir | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi. |
| 95 | episode-studio.js:781 | 2.5D HTML önizleme üret (sıfır kredi) | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 96 | episode-studio.js:787 | Videoyu hazırla · Atomik MP4 (Bilgisayar FFmpeg) | MP4 üretimini başlatır (bilgisayar istasyonu) | — | Evet | Meczup | “Bölüm 2 videosunu hazırla” denir; istasyonu Meczup seçer. |
| 97 | episode-studio.js:830 | ↑ Yukarı | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 98 | episode-studio.js:831 | ↓ Aşağı | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 99 | episode-studio.js:832 | Sahneyi sil | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 100 | episode-studio.js:856 | + Yeni sahne ekle | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 101 | episode-studio.js:860 | Sahne değişikliklerini kaydet | Sahne listesini düzenler (ekle, sil, sırala) | — | Evet | Oda sohbeti: Görsel ve Kurgu | “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte. |
| 102 | episode-studio.js:926 | Seri oluştur ve eseri bağla | Seri açar ve eseri bağlar | — | Evet | Meczup | “Eşik'i Ses ve Yankı serisine bağla” denir. |
| 103 | episode-studio.js:943 | Ölçüm kaydı ekle | Elle ölçüm kaydı girer | Evet — Ölçüm bağlı hesaptan kendiliğinden çekilir (M21); API'siz rakam sende. | Kısmen | Oda sohbeti: Analiz Masası | Ölçüm bağlı hesaptan çekilince form kalkar (M21); o zamana kadar rakam sahipten. |
| 104 | episode-studio.js:963 | Taslağı kaydet | Bölüm metin taslağını kaydeder | — | Evet | Oda sohbeti: Yazı Atölyesi | Taslağı oda yazar; sahip düzeltmeyi söyler. |
| 105 | episode-studio.js:990 | Reklam planını önizle (harcama yapmaz) | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 106 | episode-studio.js:1023 | Zamanlı yayını önizle (publishAt) | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 107 | episode-studio.js:1040 | Kapak / seri değişikliğini önizle | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 108 | episode-studio.js:1062 | Altyazı onarımını önizle | Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti | Evet — Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir. | Evet | Meczup | Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir. |
| 109 | episode-studio.js:1077 | Kalan ölçüm dönemlerini sürdür | Kalan ölçüm dönemlerini sürdürür | Evet — Vakti gelince ya da değişince kendisi yapılır. | Evet | Meczup | Kendiliğinden olmalı (otomatik adayı). |
| 110 | flow.js:52 | Yine de yerleştir (kırpılır) | Yönü tutmayan Flow klibini yerleştirir / çıkarır | — | Kısmen | Oda sohbeti: Görsel ve Kurgu | Söylenebilir ama karar sahibin (karar sınıfına yakın). |
| 111 | flow.js:56 | Klibi çıkar | Yönü tutmayan Flow klibini yerleştirir / çıkarır | — | Kısmen | Oda sohbeti: Görsel ve Kurgu | Söylenebilir ama karar sahibin (karar sınıfına yakın). |
| 112 | flow.js:84 | Klibi getir | Flow klibini cihazdan getirir | — | Hayır | — | Dosyayı yalnız sahip seçebilir (Flow dışarıda üretilir). |
| 113 | flow.js:99 | … · … · … sn | Flow isteğinin ayrıntısını açar | — | Hayır | — | Gezinme. |
| 114 | gel005.js:90 | Kaynaklarda ara (isteğe bağlı) | Esin kaynaklarında arar | — | Evet | Oda sohbeti: Tasarı | Araştırma Tasarı'nın işi. |
| 115 | gel005.js:108 | Bu kaynağı Atlas’a kaydet | Kaynağı / esin kartını Atlas'a kaydeder | — | Evet | Meczup | “Bunu esin atlasına ekle” denir. |
| 116 | gel005.js:130 | Kaynağı kaydet | Kaynağı / esin kartını Atlas'a kaydeder | — | Evet | Meczup | “Bunu esin atlasına ekle” denir. |
| 117 | gel005.js:151 | Bağımsız esin kartını oluştur | Kaynağı / esin kartını Atlas'a kaydeder | — | Evet | Meczup | “Bunu esin atlasına ekle” denir. |
| 118 | hafiza.js:223 | Seriye bağla | Hafıza kaydını seriye / gündeme bağlar | Evet — Eser serinin adıyla anılınca kendiliğinden bağlanır. | Evet | Meczup | Söylenebilir. |
| 119 | hafiza.js:304 | Gündeme ekle | Hafıza kaydını seriye / gündeme bağlar | Evet — Gündem ve özel günler kendiliğinden izlenir (GEL-025 K9). | Evet | Meczup | Söylenebilir. |
| 120 | hafiza.js:378 | «label» | Hafıza şeridindeki hızlı eylemler | — | Kısmen | Meczup | Kayıt ekleme söylenebilir; silme/ayar sahipte. |
| 121 | kabul.js:216 | Şimdi sor | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 122 | kabul.js:310 | Sürdür | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 123 | kabul.js:330 | Sürdür / Başla | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 124 | kabul.js:332 | Baştan başla | Kabul sihirbazını sürdürür / yeniden başlatır | — | Hayır | — | Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın). |
| 125 | kayitlar.js:76 | «note» | Hata/öneri kaydında karar eylemleri | — | Sınıf yanlış | — | Karar sınıfına alınmalı. |
| 126 | kayitlar.js:89 | Kutuya ekle | Sonraki tur kutusuna / GitHub'a hata kaydı | Evet — Hata kaydı ve Sonraki tur kutusu kendiliğinden dolar (S20/S21 var). | Evet | Meczup | “Bunu hata olarak kaydet / GitHub'a gönder” denir; dışa gönderim onayla. |
| 127 | kayitlar.js:126 | Hata taslağı | Sonraki tur kutusuna / GitHub'a hata kaydı | Evet — Hata kaydı ve Sonraki tur kutusu kendiliğinden dolar (S20/S21 var). | Evet | Meczup | “Bunu hata olarak kaydet / GitHub'a gönder” denir; dışa gönderim onayla. |
| 128 | kayitlar.js:134 | GitHub’a gönder | Sonraki tur kutusuna / GitHub'a hata kaydı | — | Evet | Meczup | “Bunu hata olarak kaydet / GitHub'a gönder” denir; dışa gönderim onayla. |
| 129 | kurgu-review.js:99 | İzlediğim zaman koduna gözlem kaydet | İzlenen zaman koduna gözlem notu | — | Evet | Oda sohbeti: Görsel ve Kurgu | “1:20'de ışık sert” denir; zamanı oynatıcıdan sahip verir. |
| 130 | kurgu.js:62 | Sesli kaba kurgu önizlemesini aç | Kaba kurgu / altyazı denetimi / WebM üretimi | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 131 | kurgu.js:91 | ·  sn «…» | Kaba kurguda konuşmacı bölümüne atlar | — | Hayır | — | Oynatıcıda gezinme (çıktı sınıfına alınmalı). |
| 132 | kurgu.js:122 | SRT sürelerini denetle ve ilk altyazıyı önizle | Kaba kurgu / altyazı denetimi / WebM üretimi | Evet — Altyazı her teslimde kendiliğinden denetlenir. | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 133 | kurgu.js:149 | Yerelde gerçek WebM video kaydet · 320×180 | Kaba kurgu / altyazı denetimi / WebM üretimi | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 134 | kurgu.js:201 | Bu gerçek WebM videoyu eserin taslaklarına kaydet | Kaba kurgu / altyazı denetimi / WebM üretimi | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasının işi; önizleme sonucu sohbete gelir (M26). |
| 135 | masa.js:87 | Dosyayı Meczup Havuzuna Bırak | Dosyayı ortak havuza bırakır | — | Hayır | — | Dosyayı yalnız sahip seçer; sohbette 📎 aynı işi yapar. |
| 136 | masa.js:120 | 🎬 «…» | Masadaki öneriden üretim / zincir başlatır | — | Evet | Meczup | Öneri zaten Meczup'tan; “evet, başlat” denir. |
| 137 | masa.js:127 | 🚀 «…» | Masadaki öneriden üretim / zincir başlatır | — | Evet | Meczup | Öneri zaten Meczup'tan; “evet, başlat” denir. |
| 138 | masa.js:186 | · «…» | Alt akıştaki işi açar | — | Hayır | — | Gezinme. |
| 139 | masa.js:199 | Eser ekle | Yeni eser açar | — | Evet | Meczup | “Yeni eser aç: …” denir. |
| 140 | masa.js:200 | «work.title» | Eser seçer | — | Hayır | — | Gezinme. |
| 141 | meczup-dialogue.js:128 | «label» | Sohbet satırındaki iş düğmeleri (Başlat, Geri al, Yeniden dene…) | — | Evet | Meczup | M26 ile doğal cevap: “başlat”, “geri al”, “yeniden dene”. |
| 142 | meczup-dialogue.js:188 | 🎙 | Sesle mesaj (konuşmayı yazıya çevirir) | — | Hayır | — | Söylemenin sesli yolu. |
| 143 | meczup-dialogue.js:290 | ◉ «…» | Sohbetin bağlı olduğu eseri gösterir / değiştirir | — | Evet | Meczup | “Bundan sonra Tecrit üzerine konuşalım” denebilir; Meczup bağlamı kendisi değiştirir. |
| 144 | meczup-dialogue.js:302 | Son eser () «…» | Sohbet bağlamını son esere / yeni esere çevirir | — | Evet | Meczup | Eser adıyla söylenir; tek satır soru zaten sohbette. |
| 145 | meczup-dialogue.js:309 | Yeni eser / araştırma | Sohbet bağlamını son esere / yeni esere çevirir | — | Evet | Meczup | Eser adıyla söylenir; tek satır soru zaten sohbette. |
| 146 | meczup-dialogue.js:561 | Meczup’a sohbet mesajı gönder | Meczup'a mesaj gönderir | — | Hayır | — | Söylemenin kendisi bu düğme. |
| 147 | meczup-dialogue.js:674 | Dosya ekle | Sohbete dosya ekler (📎) | — | Hayır | — | Dosyayı yalnız sahip seçebilir (cihazdaki dosya). |
| 148 | pazarlama.js:32 | Kampanya brifini kaydet | Kampanya brifi yazar | — | Evet | Oda sohbeti: Pazarlama | Pazarlama odasının işi. |
| 149 | pazarlama.js:56 | Sonucu esere bağla | Kampanya sonucunu / harcamayı kaydeder | Evet — Kampanya sonucunu Meczup yazar, sen yalnız onaylarsın (M22). | Kısmen | Meczup | Sonucu Meczup yazar (M22); API'siz tutar (reklam harcaması) sahipten. |
| 150 | pazarlama.js:161 | Kaydı ekle | Kampanya sonucunu / harcamayı kaydeder | — | Kısmen | Meczup | Sonucu Meczup yazar (M22); API'siz tutar (reklam harcaması) sahipten. |
| 151 | personal-studio.js:17 | Eseri aç ve Meczup’la devam et | Eseri açar / ilk eseri ekler | — | Evet | Meczup | Söylenebilir. |
| 152 | personal-studio.js:28 | İlk eseri ekle | Eseri açar / ilk eseri ekler | — | Evet | Meczup | Söylenebilir. |
| 153 | personal-studio.js:99 | 🚀 Başla, Meczup Yönetsin (Oda & Ajan Zinciri) | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Sohbetteki emir aynı zinciri başlatır (M2). |
| 154 | personal-studio.js:248 | 📖 İlk Harften Son Notaya: Eserin Hikâyesini Derle | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Sohbetteki emir aynı zinciri başlatır (M2). |
| 155 | personal-studio.js:363 | Çalışma kapsamını gör | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Sohbetteki emir aynı zinciri başlatır (M2). |
| 156 | personal-studio.js:381 | Bu kapsamla çalışmaya başla | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Sohbetteki emir aynı zinciri başlatır (M2). |
| 157 | personal-studio.js:426 | · «…» | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 158 | personal-studio.js:433 | Seçili bülten kayıtlarını içe aktar | Bülten / kaynak dosyasını içe aktarır | — | Kısmen | Meczup | Dosya sahipten; içe aktarmayı Meczup yapar. |
| 159 | personal-studio.js:462 | «out.name» | Çıktı dosyasını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 160 | personal-studio.js:469 | Düzeltme kapsamını hazırla | Zinciri başlatır / kapsamı gösterir / hikâyeyi derler | — | Evet | Meczup | Sohbetteki emir aynı zinciri başlatır (M2). |
| 161 | personal-studio.js:483 | «label» | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 162 | personal-studio.js:500 | Seçtiğim kaynağı içe aktar | Bülten / kaynak dosyasını içe aktarır | — | Kısmen | Meczup | Dosya sahipten; içe aktarmayı Meczup yapar. |
| 163 | personal-studio.js:508 | Seçili bülten dosyasını aktar | Bülten / kaynak dosyasını içe aktarır | — | Kısmen | Meczup | Dosya sahipten; içe aktarmayı Meczup yapar. |
| 164 | personal-studio.js:521 | Bu görsel kimliği ve referansı kaydet | Görsel kimlik / sahne tarifi kaydeder | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasına söylenir. |
| 165 | personal-studio.js:539 | Sahne tarifini kaydet | Görsel kimlik / sahne tarifi kaydeder | — | Evet | Oda sohbeti: Görsel ve Kurgu | Kurgu odasına söylenir. |
| 166 | personal-studio.js:681 | · «…» | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 167 | personal-studio.js:748 | İncelenmek üzere beceri öner | Ajana beceri önerir | Evet — Ajan kendi becerisini kendiliğinden önerir (GEL-026-B). | Evet | Ajan sohbeti | Ajan kendi becerisini önerir. |
| 168 | personal-studio.js:766 | · / ( / ) | Koşu listesinde koşuyu açar / eylem | — | Hayır | — | Gezinme. |
| 169 | personal-studio.js:771 | Bu içeriği seçili araca gönder | İçeriği MCP aracına gönderir / şablon seçer | — | Evet | Meczup | “Suno'da üret” gibi söylenir; araç Meczup seçer. |
| 170 | personal-studio.js:772 | «out.name» | Çıktı dosyasını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 171 | personal-studio.js:794 | Şablon: «…» | İçeriği MCP aracına gönderir / şablon seçer | — | Evet | Meczup | “Suno'da üret” gibi söylenir; araç Meczup seçer. |
| 172 | personal-studio.js:849 | Bu sanal işlemi kaydet | Sanal işlem / ekstre karşılaştırma | — | Kısmen | Oda sohbeti: Finans | İşlem söylenebilir; ekstre dosyası sahipten. |
| 173 | personal-studio.js:851 | CSV ekstreyi kayıtlarla karşılaştır | Sanal işlem / ekstre karşılaştırma | — | Kısmen | Oda sohbeti: Finans | İşlem söylenebilir; ekstre dosyası sahipten. |
| 174 | project-center.js:55 | «label» | Eser merkezi form yardımcısı (projectForm) | — | Hayır | — | Envanter yapıtı: yardımcı işlev. |
| 175 | project-center.js:135 | Seçili dosyaları ekle | Esere toplu dosya ekler | — | Hayır | — | Dosyayı yalnız sahip seçer. |
| 176 | project-center.js:151 | ⚡ Uçtan uca zincir & onay paketi | Uçtan uca zinciri açar | — | Evet | Meczup | Sohbetteki emir aynı. |
| 177 | project-center.js:224 | Teslim paketini kaydet | Çok dosyalı teslim paketi kurar | Evet — Teslim gelince paket (ana çıktı, ekler, haklar) kendisi kurulur. | Evet | Ajan sohbeti | Paketi teslim eden ajan kurar. |
| 178 | project-center.js:325 | Yerel sonucu kurtar (yeni çağrı yapmaz) | Yarım kalan döküm sonucunu yerelden kurtarır | Evet — Takılan dökümü Meczup kendisi kurtarır (M26 ilkesi). | Evet | Meczup | Takılan işi Meczup kendisi kurtarmalı (M26 ilkesi). |
| 179 | project-center.js:327 | Bu kayıtlı sonucu yerelden kurtar | Yarım kalan döküm sonucunu yerelden kurtarır | Evet — Takılan dökümü Meczup kendisi kurtarır (M26 ilkesi). | Evet | Meczup | Takılan işi Meczup kendisi kurtarmalı (M26 ilkesi). |
| 180 | project-center.js:393 | Yerel kullanım ölçümünü sil | Yerel ölçüm kaydını siler | — | Sınıf yanlış | — | Karar sınıfına alınmalı (silme). |
| 181 | suno.js:31 | «option.label» | Suno sorusuna cevap verir | — | Evet | Oda sohbeti: Müzik Atölyesi | Cevap sohbette verilebilir. |
| 182 | suno.js:59 | «out.name» | Suno çıktısını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 183 | suno.js:77 | «out.name» | Suno çıktısını indirir | — | Sınıf yanlış | — | Çıktı sınıfına alınmalı. |
| 184 | index.html:111 | Bir hedef üzerinde çalış #start-personal-work | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 185 | index.html:116 | Odaya görev ver #assign-room | Odaya / ajana görev verir | — | Evet | Oda ya da ajan sohbeti | Emir kipindeki mesaj görev olur. |
| 186 | index.html:135 | Bu ajana görev ver #assign-agent | Odaya / ajana görev verir | — | Evet | Oda ya da ajan sohbeti | Emir kipindeki mesaj görev olur. |
| 187 | index.html:168 | Meczup’a gönder | Alt satırdan Meczup'a mesaj gönderir | — | Hayır | — | Söylemenin kendisi. |
| 188 | index.html:224 | Dosya ekle #bottom-file | Alt satırdan dosya ekler | — | Hayır | — | Dosyayı yalnız sahip seçer. |
| 189 | index.html:227 | Yeni talimat #toggle-composer | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 190 | index.html:236 | Kaydet | Masa notunu kaydeder | — | Evet | Meczup | “Not al: …” denir. |
| 191 | index.html:149 | #task-form | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 192 | index.html:223 | #bottom-brief | Hedef / talimat formu açar | — | Evet | Meczup | Meczup sohbetine yazmak aynı işi yapar; form yedekte. |
| 193 | index.html:234 | #note-form | Masa notunu kaydeder | — | Evet | Meczup | “Not al: …” denir. |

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
