# GEL-027 — Yaşayan Hafıza Sarayı, Evrensel İrade Çarpanı ve `Alak — Asr — İnşirah` Yerel (`0 Token`) Algoritmaları

**Tarih:** 2026-12-13  
**Durum:** **Öneri / Kapsamlı Mimari Analiz ve Evrim Planı (Kodlanmadı — `SON_HAL 8f Dİ-2` kurulum ve ilk yayın kabulü sırası korunur)**  
**Başlangıç kaynak:** `docs/son-hal-plani-20261203 @ 1f2f6e9` (`0.86-test.2`, `versionCode: 90`)  
**Öncelik:** Faz 0 kusur kalkanı **P0** (kurulum ve ilk üretim güvenliği); Faz 1–2 evrensel çekirdek evrimi **P1** (`PR #49` → `main` birleşmesi sonrası)  
**Bağlı karar ve felsefe:** [ADR-026](../KARAR_GUNLUGU.md), [Kuruluş Felsefesi §9](../KURULUS_FELSEFESI.md)

---

## 1. Kurucu Amaç, Felsefi Pusula ve Bağlayıcı Kırmızı Çizgiler

### 1.1. Tarihsel Dönüşüm ve Atölye'nin Gerçek Kimliği
Modern sanayi ve bürokrasi düzeni, icra yükünü gerekçe göstererek bilgiyi önce alana sonra dar alt-dallara bölmüş; edebiyattan teknik araştırmaya, finansal analizden ürün geliştirmeye, eğitimden ticari operasyona kadar birden çok sahada düşünen ve üreten çok yönlü insanları iş çıkarmak için ekiplere, kurumlara ve başkalarının takvimine mecbur bırakmıştır. Yapay zekâ araçları dar icra işçiliği darboğazını ortadan kaldırdığı için ibre yeniden **anlam, çapraz-disiplin sezgisi ve irade** sahibi insana dönmüştür.

Meczup Atölye belirli bir sanat serisini ya da tek tip medya formatını üretmekle sınırlı bir araç değildir. Başlangıçtaki hazır kitaplar, kitap şarkıları ve güfteler Atölye'nin nihai sınırı değil; **sistemi gerçek üretim yükü altında çalıştırarak hataları yakalamak ve Atölye'yi sahada olgunlaştırmak için seçilmiş hazır başlangıç yakıtıdır**.

### 1.2. `Alak — Asr — İnşirah` Yasası ve `Mîzân` Mührü
1. **`Alak` — Doğru Okuma, Kalemle Hafıza ve Tutunulan Şeyle Ahlaklanma:**
   > *"İnsan her zaman boşlukta tutunma ihtiyacı duyan bir varlıktır ve tutunduğun şeyler ölçüsünde ahlaklanırsın."*
   - Hem insan hem de onu temsil eden yaşayan sistem neye tutunursa onun karakterini (*ahlakını*) alır. Atölye günlük sığ gürültüye, tıklama tuzağına, pohpohlamaya veya *"her şeyi biliyorum, kendi kendime yeterim"* kibrine (`istağnâ` — yapay zekâda uydurma kesinlik ve halüsinasyon) tutunmaz. Birincil kaynakları anlamlandırarak **okur (`İkra'`)**, uçucu düşünceyi **kalemle (kanıtlı, sürümlü hafıza kartlarıyla)** zapt eder ve kanıtın yetmediği yerde sınırını açıkça söyler.
2. **`Asr` — Eriyen Ömür Sermayesine Merhamet, Hakikat Eleştirisi ve Sebat:**
   > *"Sermayesi eriyen bu zavallıya merhamet edin."*
   - İnsanın geri gelmeyen tek sermayesi saniye saniye eriyen zamanıdır. Yazılımdaki her gereksiz adım, her bürokratik ekran, her tekrarlı angarya ve doğrulanmamış her gürültü bu eriyen sermayeden çalar. Bilgi tek başına ziyandan (`husr`) kurtarmaz: Atölye sağlam ilke çekirdeğini korur, gerçek fayda üreten **somut icraya (`salih amel`)** odaklanır, sahibini onaylamak yerine **gerçeği ve hatayı (`hakkı tavsiye`)** hatırlatır ve fikirlerin günlük rüzgârlarda savrulmadan olgunlaşması için **sebat (`sabrı tavsiye`)** disipliniyle çalışır.
3. **`İnşirah` — Beli Büken Yükü İndirme ve Tamamlama Ritmi:**
   - Çok yönlü zihnin en büyük tehlikesi bilgisizlik değil, biriken fikir ve sorumlulukların beli bükmesidir (`vizr`). Atölye operasyonel yükü sahibin sırtından alır, darboğazın tam içindeki kolaylığı açar ve aynı anda 20 yarım işin altında ezmek yerine **bir işi tamamlayıp masayı boşaltma ve dinçlikle bir sonrakine koyulma (`fe izâ ferağte fensab`)** ritmini ve merkez gayeyi korur.
4. **`Mîzân` — Ölçü ve Kanıt Sorumluluğu:** Doğrulanmamış bilginin ardına düşmeme ve hesapta/tartıda ölçüyü aşmama ilkesi tüm değerlendirme ve hesap araçlarının denetim mührüdür.

### 1.3. Bağlayıcı Dört Kırmızı Çizgi
1. **Tek Karakter = Meczup (Yeni Karakter Yok):** Meczup'un önüne ya da yanına kesinlikle ikinci bir karakter eklenmez. Hafıza Sarayı'nın tek merkezi, tek muhatabı ve orkestra şefi bizzat **Meczup**'tur; 10 oda ve uzman ajanlar onun kendi Hafıza Sarayı'ndaki mekânlar ve öğelerdir.
2. **Sıfır APK Şişmesi (`< 0.3 MB`) ve Yerel LLM Bilgisayarı Zorunluluğu Olmaması:** Uygulamanın içine büyük hazır veri/ansiklopedi paketleri gömülmez (`~42.4 MB` APK boyutu korunur) ve ayrı bir GPU bilgisayarı şart koşulmaz; yerel çalışma zamanı doğrudan MatePad üzerindeki Chaquopy Python 3.12 + SQLite FTS5 motorudur.
3. **Sıfır Geriye Gidiş (Eklemeli Evrim):** `0.86-test.2` ile kazanılmış hiçbir çalışan özellik, veri tablosu veya otomatik test (`1436` Python + `50` tarayıcı senaryosu + `0.64`/`0.83` göçleri) kırılarak yeniden yazılmaz; her geliştirme geriye dönük tam uyumlu katman olarak eklenir.
4. **`SON_HAL 8f Dİ-2` ve `K15` Disiplini:** Kurulum ve ilk gerçek yayın kabulü tamamlanana dek yeni özellik kodlaması açılmaz (yalnız Faz 0 dar çalışma zamanı kusurları ele alınabilir); kod hedefi yalnızca kişisel Atölye'dir (sıfır ticari SaaS kodu).

---

## 2. `0.86-test.2 @ 1f2f6e9` Tam Kaynak Denetimi (Dosya ve Satır Kanıtları)

`tablet/sunucu/` altındaki **178 Python modülü (64.907 satır)**, **328 SQLite tablo tanımı**, `tablet/sunucu/web/` altındaki **31 özel JS dosyası (16.207 satır)** ve Android Java katmanı doğrudan incelendiğinde tespit edilen bulgular:

### 2.1. Acil Çalışma Zamanı Kusurları (Faz 0 Kapsamı)
1. **HarmonyOS / Android (`SDK < 33`) Temiz Kurulumda Yedek Geri Yükleme Kilitlenmesi (Catch-22):**
   - `tablet/app/src/main/java/sanat/meczup/tablet/TabletActivity.java:450-455` içinde `Build.VERSION.SDK_INT < 33` olan cihazlarda (HarmonyOS MatePad'lerin büyük bölümü API 29–31 bildirir) ilk açılışta `startWorkshop()` otomatik tetiklenir ve anında boş `files/Meczup/atolye.sqlite3` oluşturur.
   - Kullanıcı sunucuyu durdurup *"Atölye yedeğini içe aktar"* dediğinde `tablet/sunucu/backup_archive.py:77-78` (`if target.exists(): raise ValueError(...)`) bu yeni oluşmuş boş veritabanını "mevcut kullanıcı kaydı" sayarak geri yüklemeyi kalıcı biçimde reddeder. Uygulama verisi silinip yeniden açılsa bile açılışta tekrar oluşturduğu için kilitlenme sürer.
   - Ayrıca `tablet/app/src/main/java/sanat/meczup/tablet/WorkshopService.java:257` tüm Python istisnalarını yutup yalnızca genel `"import_error"` döndürür (yanlış parola, yetersiz boş alan ve dolu hedef ayrımı görünmez).
2. **SQLite Yazma Kilidi Tutulurken Canlı Ağ Çağrısı (`database is locked` Riski):**
   - `tablet/sunucu/gece_ogrenme.py:65-83` ve `165-167`, tek bir `with database() as db:` yazma işlemi içinde 10 adede kadar ardışık Gemini HTTP ağ çağrısı yapar. İlk `UPDATE` SQLite WAL yazma kilidini aldıktan sonra ağ yanıtı `tablet/sunucu/atolye.py:456` `timeout=10` saniyesini aşarsa eşzamanlı telefon/sunucu/yedek yazmaları `sqlite3.OperationalError: database is locked` hatasına düşer.
3. **Ekran Kapalıyken Çok-Odalı İş Kesintisi (`WakeLock` Eksikliği) ve Yedeklemede `3x` Depolama Çarpanı:**
   - `WorkshopService.java` Foreground Service olmasına rağmen aktif çok-odalı zincir yürütülürken veya gece öğrenmesi/yedeği sırasında süre sınırlı bir `PARTIAL_WAKE_LOCK` / `WifiLock` tutmaz; ekran kapandığında güç yönetimi ağ soketlerini dondurup ücretli çağrıları `uncertain` durumunda bırakabilir.
   - `WorkshopService.java:241, 275` ve `backup_archive.py:52-98` yedekleme/geri yükleme sırasında hem `cacheDir` içinde tam ZIP kopyası hem `TemporaryDirectory` içinde tam açılmış `snapshot` kopyası tuttuğu için arşiv büyüdüğünde ~`3x` geçici boş dahili depolama gerektirir.
4. **Kırık PDF Okuma Köprüsü ve 500 Karakter Sentez Kesmesi:**
   - `tablet/app/build.gradle:30` içinde `pypdf==6.21.4` ve `tablet/sunucu/project_center.py:197-204` içinde `pdf_text_layer()` kurulu olduğu hâlde, Meczup havuzundan ajanlara kaynak metni veren `tablet/sunucu/atelier_hierarchy.py:719-726` (`extract_pool_source_excerpts`) yalnızca `('.txt', '.md', '.srt', '.vtt', '.csv')` ve `'.docx'` okur; havuza bırakılan `.pdf` belgelerinden ajanlara **`0 bayt`** gider.
   - `tablet/sunucu/source_research.py:63-68` (`read_source`) URL okumalarında `512 KB` üstünü reddeder ve PDF baytlarına `pypdf` yerine ham `raw.decode('utf-8')` uygular; `satır 191` (`synthesize_trends`) ise her kaynağın yalnızca ilk **`500` karakterini (~70 kelime)** modele gönderir.

### 2.2. Hafıza Sarayı'nı "Balmumu Müzesi / Dar Kutular"da Tutan 6 Yapısal Sınır
1. **Sabit Sanat Anayasası ve Proje Dekoru Sızıntısı:**
   - `atelier_hierarchy.py:281-315` (`infer_dna_id`) kitap veya üç konuşmacılı inceleme olmayan **her yeni çalışmaya** zorunlu olarak sabit müzik/siluet anayasasını atar (`save_work_dna` bu üç şablon dışındaki değerleri `ValueError` ile reddeder); `audit_text_against_dna` (`336-383`) teknik veya ticari metinlerde bile sahne yasaklı kelimelerini denetler.
   - `workspace_tools.py:38-62` küresel `METHODS` sözlüğü görsel ve tanıtım ajanlarını her işte *"kömür siyahı yağlı boya siluet"* ve *"müzik listesi / edebiyat mecraları"* ile sınırlar.
   - `atelier_hierarchy.py:420-463` (`inspect_uploaded_files`) havuza yüklenen herhangi bir ürün/deney fotoğrafını `"Boyalı kare"`, herhangi bir `.pdf` makaleyi `"Şiir Redaksiyonu / Güfteden Esere"` kartıyla karşılar.
2. **"Satılabilir Ürün = A5 E-Kitap PDF" Kelime Tuzağı:**
   - `tablet/sunucu/dijital_urun.py:25-67` talimatta `'satılabilir'`, `'mağazada sat'` veya `'shopier'` geçtiği anda işi fiziksel ürün, hizmet veya yazılım bile olsa otomatik olarak **A5 e-kitap PDF rehberi** sayar ve Yazı Atölyesi'ne *"tablo, görsel, bağlantı listesi yok; PDF tam metnini yaz"* kuralı basar.
3. **Dinamik Uzman Doğurma Halkasının Sabit Liste Tarafından Silinmesi:**
   - `tablet/sunucu/character_engine.py:365-374` içinde sahip yeni bir alan uzmanını onaylasa bile (`state='accepted'`), hemen `373-374.` satırlardaki `if resolved_agent not in studio.ROOMS.get(s_room, ()):` kontrolü onaylanan uzmanı silip sabit Python tuple'ındaki varsayılan ilk ajana geri yazar. Önyüzde de `tablet/sunucu/web/atolye.js:60-63` ajanları sabit açıklama cümlesini `' Roller: '` dizgesinden bölerek çizer.
4. **Ajanların İcra Aleti Eksikliği, `3x` Dosya Kopyası ve Tek Eserlik Meslek Hafızası:**
   - `tablet/sunucu/local_studio_tools.py:23-36` ve `personal_runtime.py:62-68` içindeki 17 yerel aracın 14'ü yalnız ses/video/kitap/altyazı paketlemeye özeldir; diğer tüm alanlarda odalar gerçek araç döngüsü çalıştıramaz, yalnızca tek seferlik düz yazı (`model_draft`) üretir.
   - `tablet/sunucu/room_files.py:83-100` dosyaları diskte `3 kez` fiziksel kopyalar fakat içeriklerini parçalı tam metin indeksine almaz; `satır 206` (`YONTEM.md`) dersleri `WHERE work=? ... LIMIT 8` ile tek esere kilitler. `tablet/sunucu/kutuphane.py:26` *"önce ara, sonra üret"* ilkesini yalnız 2 odaya (`Müzisyen`, `Kurgu`) uygular.
5. **Meczup ↔ Oda Bağlam Kopukluğu ve Eleştirel Derinlik Tavanı:**
   - `tablet/sunucu/meczup_self.py:67-75` (`CHARACTER_BASE`) bir sanat kanalına özgü sahne tasvirini Meczup'un tüm alanlardaki çekirdek tanımına sabitler.
   - `tablet/sunucu/memory_layers.py:29-41, 153-156` en üst kapsam (`channel`) kararlarını yalnızca 4 medya konusuna (`yayın, altyazı, kredi, görsel`) zorlar; çalışmalar-üstü genel `self` ve `domain` kapsamları yoktur.
   - `tablet/sunucu/meczup_planner.py:20, 205` iş planı kurarken Meczup'la yapılan sohbet geçmişini ve dosya özetlerini sıfırlar; serbest sohbet (`meczup_dialogue.py:156-189`) yalnız son 6 turu (900 karakter kesmesiyle) tutar; derin teknik/stratejik analizlerde bile odalarda `Pro` kademesi yasaklıdır ve Meczup son okuması (`meczup_final_read.py:338`) `≤120 kelime` ile sınırlıdır.
6. **Sığ Canlı Araştırma ve `%99` Arka Plan Kota Riski:**
   - `tablet/sunucu/character_engine.py:1385` tüm 10 odanın canlı açık web araştırmasını yalnızca Türkçe Google News RSS (`news.google.com/rss/search?...&hl=tr&gl=TR`) haber başlıklarına bağlar.
   - `tablet/sunucu/orchestra_ops.py:66` (`FREE_TIER_RATIO = 0.99`) arka plan işlerinin günlük ücretsiz kotanın %99'unu tüketmesine izin vererek sahibin gündüz canlı kullanımını kotasız bırakma riski taşır.

---

## 3. Yaşayan Hafıza Sarayı Mimarisi ("Balmumu Müzesi"nden "Tek Ruhlu Kurmay Heyeti"ne)

Görsel Hafıza Sarayı haritası (merkezde **Meczup**, etrafta **10 Oda** ve içlerindeki **Uzman Ajanlar**) hem insan zihninin mekânsal hâkimiyeti hem de yapay zekâda bağlam kirlenmesini (*context rot*) önleyen yalıtım açısından en doğru mimaridir ve **aynen korunur**.

```mermaid
flowchart TD
    S["Sahibin İradesi ve İlkeleri"] --> M["Meczup · Hafıza Sarayı'nın Tek Merkezi ve Kurmay Başkanı"]
    M --> A1["Alak Motoru (0 Token) · Kanıt Tutunma, Omurga-Gündem Doğrulama, Halüsinasyon Freni"]
    M --> A2["Asr Motoru (0 Token) · Yarı-Ömür Yaşlandırma, Bağlam Paketleme, %65 Sahip Kota Rezervi"]
    M --> A3["İnşirah Motoru (0 Token) · Toplu Karar, Yarım İş Kapatma, Yerel Araca Mezuniyet"]
    A1 & A2 & A3 --> O["10 Fakülte Odası + Veritabanından Canlı Doğan Uzman Öğeler"]
    O --> K1["1. Birincil Açık Veri Kapıları (0 USD) + Parçalı PDF/Belge FTS5 İndeksi"]
    O --> K2["2. İzole Python Hesaplama ve Simülasyon Kum Havuzu (0 Token)"]
    O --> K3["3. Kodsuz Dinamik Yapısal Kayıt Defteri (Deney / Maliyet / CRM / Takip)"]
    O --> K4["4. Eserler-Üstü Mesleki Hafıza (YONTEM.md + 10 Odada Önce Kasana Bak)"]
    O --> K5["5. MCP Dış Eylem Köprüsü + K4 3-Katmanlı Onay Kapısı"]
    K1 & K2 & K3 & K4 & K5 --> T["Meczup Son Sentez ve Üslup Mührü -> Tek Doğrulanmış Sonuç Paketi"]
```

Sarayı tam kapasiteye ulaştıracak **4 yapısal dönüşüm**:
1. **Yabancı Memurlar Değil, Tek Zihnin Fakülteleri:** `meczup_planner.py` içine son sohbetin bağlam özeti ve klasörün canlı `DURUM.md` kartı aktarılır. Odalar ortak çekirdek ilkeleri miras alır; odadan odaya geçişte metni sulandırarak baştan yazmak (*kulaktan kulağa etkisi*) yerine her oda kendi kanıtını ve hesabını ekler, son sentezi ve üslup mührünü merkezdeki **Meczup** vurur.
2. **Genişleyebilir Saray ve Proje Dekoru İzolasyonu:** `character_engine.py:373` ve `atolye.js:60-63` kilitleri açılarak onaylanan yeni alan uzmanlarının veritabanından canlı doğması sağlanır. Sanat serilerine özgü görsel/üslup kuralları odaların zemininden sökülüp yalnız ilgili projenin kendi rafına çekilir; varsayılan çalışma profili %100 konudan bağımsız olur.
3. **Yalnız Dili Değil, Eli ve İcra Aleti Olan Odalar (5 Evrensel İcra Kabiliyeti):** Yeni konu veya sektör için ayrı `.py` modülü ve SQLite tablosu yazma dönemi kapatılır; tüm odalar yukarıdaki diyagramda yer alan **5 evrensel icra aracıyla** donatılır.
4. **Refleks ile Divan Ayrımı ("Şeytanın Avukatı" Kipi):** Basit sorularda bütün saray bürokrasiye sokulmaz, Meczup doğrudan yanıtlar. Çok değişkenli, yüksek riskli araştırma, yatırım veya girişim kararlarında ise ilgili odalar **Divan / Çapraz Sorgu** kipinde toplanır; varsayımların nasıl yanlışlanabileceğini (*devil's advocate*) sınar ve gerektiğinde bütçe onaylı `Pro` derin analiz yetkisi (`>120 kelime` kanıtlı rapor) kullanır.

---

## 4. İkili Beceri Mimarisi ve Bilgi Yerleşim / Uzmanlaşma Sistemi

### 4.1. Neden "Düzinelerce Metin Skill'i ve Hazır Veri Paketi" Ters Teper?
`agent_skills.py` içindeki mevcut `instruction_only` beceriler modele gönderilen düz metinlerdir. Odalara düzinelerce uzun metin becerisi ve statik sektör ansiklopedisi yüklemek:
1. Her çağrıda istemi şişirerek **token maliyetini ve gecikmeyi artırır**,
2. Model bağlantısı yokken **tek satır bile çalışamaz**.

**Çözüm — İkili Beceri ve "Derleyici Model / Yerel İşletim Sistemi" Ayrımı:**
- **10–15 Adet Evrensel Düşünme Süzgeci (Model Açıkken):** Ansiklopedi bilgisi değil, karar ve kalite protokolleri (*Birim Ekonomi ve Marj Sınama*, *İddia–Kanıt–Yanlışlanabilirlik*, *Sözleşme ve Risk Tarama*, *İkna ve Teklif Kurgusu*, *Öğretim Mimarisi*).
- **Sınırsız `0 Token` Yerel Yürütülebilir Beceri (Model Kapalıyken Bile Çalışan Algoritma):** MatePad Python 3.12 + SQLite üzerinde modelsiz çalışan hesap şablonları, doğrulayıcı kontrol listeleri, belge üreteçleri ve FTS5 sorguları. Bulut modeli her soruda çalışan işlemci olmaktan çıkar; **yalnız yeni bilgiyi bir kez okuyup yerel saraya işleyen derleyici** konumuna geçer.

### 4.2. Uygulama ve Depolama Boyutu Hesabı
| Katman | Boyut Etkisi | Açıklama |
| :--- | :--- | :--- |
| **Android APK Paketi** | **`< +0.3 MB`** (`~42.4 MB` korunur) | APK içine ansiklopedi gömülmez; yalnız saf Python algoritmaları ve hafif açık-veri kapısı tanımları eklidir. |
| **Yerel Bilgi Kartları (`SQLite + FTS5`)** | `10.000` kart $\approx$ **`10 MB`** · `100.000` kart $\approx$ **`100 MB`** | Milyarlarca ham sayfa dışarıda kalır; `1 GB` yapısal SQLite alanı `~1,5–2 milyon` damıtılmış uzmanlık kartı taşır. |
| **Klasör Dosya Depolaması (`room_files.py`)** | **Mevcut tüketime göre `~%60` tasarruf** | Aynı dosyayı 3 ayrı klasöre fiziksel kopyalamak yerine tek kopya + SQLite/sembolik referans yapısına geçilir. |

### 4.3. Bilgi Saraya Nereden Girer ve Nasıl Yerleşir? (4 Kanal + 3 Katmanlı Piramit)
**4 Temiz Besleme Kanalı:**
1. **Odaya Özgü Birincil Açık Veri Kapıları (`0 USD`, anahtarsız resmî/akademik API'ler):** Türkçe Google News RSS tekilliği aşılır; *Tasarı/Araştırma* için `OpenAlex`, `Crossref`, `arXiv`, `PubMed`, `Wikipedia/Wikidata`; *Finans/Muhasebe* için `TCMB EVDS`, `FRED/Fed`, dış ticaret ve kamuyu aydınlatma serileri; *İş Birlikleri/Analiz* için resmî mevzuat ve açık çağrı/hibe bültenleri bağlanır.
2. **Sahibin Kendi Belge, Deney ve Saha Girdileri:** Yüklenen PDF kitap/makaleler, tablolar, çalışma notları ve sesli gözlemler.
3. **İhtiyaç Anı Hedefli Derin Kazı (*Just-in-Time Deep Pull*):** Önceden çöp veri yığmak yerine, konu açıldığında en yüksek kanıt puanlı 5–10 birincil kaynağın tam metin çekilmesi.
4. **Gerçek Dünya Sonuçları ve `edit_diffs` Düzeltmeleri:** Sahada doğrulanan sonuçların ve sahibin yaptığı düzeltmelerin en yüksek ağırlıklı uzmanlık verisi olarak geri yazılması.

**3 Katmanlı Sıkıştırma Piramidi (`Meczup Havuzu → Odalar → Ajan` klasör düzeni korunarak):**
1. **Alt Katman — Tek Kopyalı Parçalı İndeks (`0 Token`):** Belge diskte tek kopya durur; Python ayrıştırıcısıyla sayfa/bölüm parçalarına (`chunks`) ayrılıp kalıcı SQLite FTS5 indeksine yazılır (binlerce sayfada milisaniyelik `0 token` arama).
2. **Orta Katman — Atomik Bilgi Kartları (*Zettelkasten*):** Okunan kaynaktan ham yığın değil; *İddia/Formül + Kanıt ve Sayfa Konumu + Geçerlilik/Yanlışlanma Koşulu (`fresh_until`) + İlişkili Diğer Odalar* alanlarını taşıyan yapısal kart çıkarılır.
3. **Üst Katman — Canlı Ustalık El Kitabı (`Yöntemler/YONTEM.md`) ve Yerel Aletler:** Gece öğrenmesi biriken kartları ve düzeltmeleri ajanın sürümlü karar ağacına, kontrol listesine ve yerel hesap şablonuna dönüştürür.

### 4.4. Çıraklıktan Ustalığa 4 Uzmanlaşma Basamağı
1. **Ömür Boyu Mesleki Hafıza:** `room_files.py:206` içindeki `WHERE work=?` kilidi açılır; özel eser metni sızdırılmadan ajanın öğrendiği genel yöntem, formül ve kurallar tüm yeni çalışmalara taşınır.
2. **10 Odada "Önce Kendi Kasana Bak" Merdiveni:** `kutuphane.py:26` yalnız 2 oda yerine 10 odanın tamamında çalışır: Ajan önce `YONTEM.md` ve FTS5 kasasına bakar → yerel şablon/hesap varsa `0 token` bitirir → yalnız eksik parça için modele gider.
3. **Bilgiden Alete Mezuniyet:** `model_learning.py` üzerinden tekrarlayan işler `0 token` yerel şablon/kontrol/hesap aracına mezun edilir; Atölye kullanıldıkça günlük model bağımlılığı azalır.
4. **Karne Kapısı (`skill_gates`):** Sonraki 5 işte düzeltme oranını düşürmeyen kural kendiliğinden geri çekilir.

---

## 5. `Alak`, `Asr` ve `İnşirah` Matematiksel Yönetim Motorları (`0 Token` Yerel Python)

### 5.1. `Alak` Motoru (`alak_engine` — Epistemik Tutunma, Çapraz Doğrulama ve Uydurma Freni)
Yeni bir bilginin veya gündem sinyalinin $x$, Hafıza Sarayı'ndaki kanıtlı omurgaya ($\mathcal{B}$) tutunma (*anchoring*) katsayısını hesaplar:

$$A_{\text{alak}}(x) = E(x) \cdot C(x, \mathcal{B}) \cdot \left(1 - U(x)\right)$$

- **$E(x) \in [0, 1]$ (Birincil Kaynak Kanıt Gücü):** Hakemli akademik yayın / resmî veri / sahibin doğrulanmış kaydı $\ge 0.85$; ikincil derleme $\approx 0.50$; tekil doğrulanmamış gündem iddiası $\le 0.25$.
- **$C(x, \mathcal{B}) \in [0, 1]$ (Raf A Kanıtlı Omurga ↔ Raf B Canlı Gündem Çapraz Doğrulaması):** Yerel filtre önce gündem gürültüsünün ~%90'ını `0 token` ile eler; kalan önemli sinyalleri Raf A (akademik/kanıtlı omurga) ile çarpıştırır. Çelişkide abartıyı/hatayı işaretler; $k \ge 3$ bağımsız güvenilir kaynak aynı yeni kırılmayı doğruluyorsa birincil kaynak kontrolüyle omurgayı tarih şerhli yeni sürüme taşır.
- **$1 - U(x)$ (Müstağnilik / Halüsinasyon Freni):** Belirsizlik ve kanıt eksikliği $U(x)$ yüksek olduğunda $A_{\text{alak}}(x) < \tau_{\text{tutunma}}$ kalır; sistem kesin hüküm uydurmaz, kaydı *"doğrulanmalı / açık soru"* rafında tutar.

### 5.2. `Asr` Motoru (`asr_engine` — Zaman Yaşlandırması, Bağlam Bütçeleme ve İki Kovalı Kota Valisi)
Sahibin zamanını ve model kotasını ziyan (`husr`) etmeden, her sorgu $q$ için hafıza kartlarını $m$ token başına hakikat ve tazelik yoğunluğuna göre paketler:

$$V_{\text{asr}}(m, q, \Delta t) = \frac{R(m, q) \cdot W_{\text{hak}}(m) \cdot 2^{-\Delta t / T_{1/2}(m)}}{1 + \alpha \cdot K_{\text{token}}(m)}$$

- **$R(m, q)$:** Kalıcı SQLite FTS5 (`BM25`) + kavram grafı alaka puanı (`work_context.py` içindeki her çağrıda geçici `temp_memory_fts` kurma yükü kaldırılır).
- **$W_{\text{hak}}(m)$:** Doğrulanmış kanıt ve onaylı sahip ilkesi ağırlığı.
- **$2^{-\Delta t / T_{1/2}(m)}$ (Yarı-Ömür $T_{1/2}$ Yaşlandırma Eğrisi):** Temel bilimsel yasalar ve çekirdek ilkelerde $T_{1/2} \to \infty$ (erimez); mevzuat/vergi/tarife kartlarında $T_{1/2} = 90\text{–}180$ gün (yeniden doğrulama bayrağı); kanıtlı ilkeye dönüşmeyen günlük gündemde $T_{1/2} = 7\text{–}14$ gün (aktif bağlamı kirletmemek için soğuk arşive çekilir).
- **İki Kovalı Ücretsiz Kota Kısıtı:** `orchestra_ops.py:66` içindeki `%99` arka plan tüketim riski kapatılır; günlük ücretsiz kotanın `~%65`'i dokunulmaz **Sahip Rezervi** ($\rho_{\text{sahip}} = 0.65$) olarak ayrılır:
  $$Q_{\text{arka\_plan}}(t) \le (1 - \rho_{\text{sahip}}) \cdot Q_{\text{günlük}}$$
  Gündüz arka plan harçlığı en çok `%15` ile sınırlanır; asıl öğrenme gece kota sıfırlanmadan önce, `0 token` ile ön-elenmiş 6–8 bulgunun **tek toplu (`batch`) çağrıda** ve sahibin aktif odak konularına öncelik verilerek damıtılmasıyla yapılır.

### 5.3. `İnşirah` Motoru (`insirah_engine` — Zihinsel Yük İndirme, Mezuniyet ve Tamamlama Akışı)
Sahibin sırtındaki etkileşim ağırlığını (*vizr*) azaltıp tamamlama ritmini (`ferağte → fensab`) maksimize eder:

$$\Phi_{\text{inşirah}} = \frac{\sum_{i \in \text{Tamamlanan}} D_i}{1 + \beta \cdot N_{\text{dokunuş}} + \gamma \cdot N_{\text{yarım\_iş}} + \delta \cdot M_{\text{model\_bağımlılığı}}}$$

- Acil olmayan ara sorular tek karar paketinde birleştirilerek $N_{\text{dokunuş}}$ düşürülür.
- Açık/yarım iş sayısı ($N_{\text{yarım\_iş}}$) eşiği aştığında yeni yan dal açmak yerine mevcut işi bitirip masayı boşaltmaya öncelik verilir.
- Aynı yapıda $n \ge 5$ kez doğrulanan tekrarlı/hesaplı işler `0 token` yerel Python şablonuna/hesaplayıcısına mezun edilerek $M_{\text{model\_bağımlılığı}} \to 0$ indirilir.

---

## 6. 4 Evreli Evrensel Yaşam Döngüsü, Arayüz Akışı ve İsteğe Bağlı İstasyon Kaldıracı

### 6.1. "Her Düşünce Doğduğu Gün Bir Yayın Bölümü Değildir"
Mevcut `works` tablosu hiç bozulmadan üstüne **4 Evreli Evrensel Yaşam Döngüsü** oturtulur:

```mermaid
flowchart LR
    E1["1. Tohum ve Merak Akışı (Evrensel Gelen Kutusu: Ses, Not, Belge, Bağlantı)"] --> E2["2. Araştırma ve Deney Defteri (Literatür Sentezi, Hipotez, Parametreli Deney Turları)"]
    E2 --> E3A["3a. Düşünce ve Eser Üretimi (Kitap, Makale, Müzik, Görsel, Paylaşım)"]
    E2 --> E3B["3b. Ürün ve Ticari Girişim Hattı (Birim Maliyet/BOM, Mevzuat, Teklif, Satış)"]
    E2 --> E3C["3c. Demlenme ve Arşiv (Yayın Baskısı Yok; Öğrenilen İlke Hafızada Kalır)"]
    E3A & E3B --> E4["4. Gerçek Dünya Geri Bildirimi (Ölçüm, Yorum, Gece Öğrenmesi)"]
    E4 --> E1
```

### 6.2. Günlük Kullanımda Zihinsel Yükü Sıfırlayan 3 Ergonomi İyileştirmesi
1. **"Önce Eser Seç" Zorunluluğu Olmayan Evrensel Yakalama:** Telefondan veya tabletten sesli not, belge ya da fikir bırakırken önceden klasör/eser seçme zorunluluğu kaldırılır (`Dİ-9 Paylaş → Atölye` ile uyumlu). Meczup girdiyi önce Merak Havuzu'na alır, ilgili çalışmayla eşleştirir veya 3–4 not biriktiğinde yeni çalışma defteri önerir.
2. **Çalışmanın Doğasına Göre 3 Odak Görünümü:** Aynı harita korunurken aktif çalışmanın evresine göre yalnız ilgili araçlar öne çıkar: **Düşün & Araştır**, **Dene & Geliştir** (parametreli deney turları ve birim maliyet/reçete karşılaştırması), **Üret & Paylaş**.
3. **Önyüz Odak Koruması ve İsteğe Bağlı PC İstasyonu:** `index.html` içindeki 31 global `<script defer>` ve tam panel `replaceChildren()` çizimlerinin ürettiği DOM kopma yarışları hedefli güncellemeye çekilir; `TabletActivity.java:180,184` yerel önbellek temizliği optimize edilir. Bilgisayar şart olmamakla birlikte, mevcut `mp4_station.py` bağlantısı açık olduğunda PC istasyonu medya render'ının yanında ağır PDF/OCR ayrıştırma ve geniş veri simülasyonları için de `0 USD` yardımcı hesaplama düğümü olarak kullanılabilir.

---

## 7. "Çıkararak Güçlendirme" (328 Tablo Konsolidasyonu) ve Fazlı Uygulama Planı

### 7.1. Birikmiş Mimari Katmanların Eklemeli Konsolidasyon Matrisi
| Birikmiş Katman | `0.86-test.2` Mevcut Durum | Sıfır-Regresyonlu Sadeleştirme Hedefi |
| :--- | :--- | :--- |
| **Tek Dosyada Dev Sunucu** | `atolye.py` **6.720 satır**, açılışta 125+ modül importu, 200+ `/api/...` yolu | Modüler rota kayıt defteri; mevcut tüm API uçlarının birebir korunması. |
| **4 Kuşak İş Motoru (42 Tablo)** | `tasks` · `company_jobs` · `autonomous_goals` / `studio_jobs` · `personal_runs` / `hierarchy_chains` | Tek yürütme omurgası (`hierarchy_chains + personal_runs`); eski tablolar geçiş/okuma uyumluluğunda korunur. |
| **5 Hafıza/Kural Katmanı (43 Tablo)** | `memory` · `memory_decisions` · `agent_specialization` · `agent_skills` + `edit_rules` · `work_creative_dna` | `Alak` ve `Asr` motorlarıyla çalışan birleşik kapsamlı (`self → domain → work → room`) Hafıza Grafı. |
| **3 RSS/Radar + 4 Bütçe Defteri** | `feed_watch` + `source_feeds` + `character_agenda_feeds` (25 tablo); 4 ayrı bütçe/maliyet mekanizması (12 tablo) | Tek Birincil Bilgi/Radar Hattı ve tek Birleşik Maliyet/Kota Kapısı. |
| **Şema Determinizmi** | `PRAGMA foreign_keys` kapalı; 16 modülün tablosu `initialize()` dışında ilk çağrıda yaratılıyor | Tüm şema başlangıçlarının tek deterministik kayıt defterine bağlanması. |

### 7.2. Fazlı Uygulama Sırası ve Kabul Koşulları

| Faz | Zamanlama ve Disiplin | Kapsam ve Kabul Ölçütü |
| :--- | :--- | :--- |
| **Faz 0 · Acil Çalışma Zamanı Kusur Kalkanı** | `0.86-test.2` kurulumu ve ilk hazır kitap/şarkı/güfte üretimleri sırasında (*yeni özellik eklemeden, yalnız sağlamlaştırma*) | 1) Android `SDK < 33` boş DB yedek geri yükleme kilidini ve hata mesajı gizlenmesini düzelt (`TabletActivity.java`, `WorkshopService.java`, `backup_archive.py`).<br>2) `gece_ogrenme.py` içindeki dış model ağ çağrılarını SQLite yazma kilidinin dışına çıkar.<br>3) `WorkshopService.java` aktif zincir/gece işlerine süre sınırlı `PARTIAL_WAKE_LOCK` ekle.<br>4) `extract_pool_source_excerpts` ve `source_research.read_source` içine kurulu `pypdf` okuma köprüsünü bağla. |
| **Faz 1 · Yaşayan Hafıza Sarayı ve Proje Dekoru İzolasyonu** | İlk gerçek üretim kabulü tamamlanıp `PR #49` `main`'e birleştikten hemen sonraki tur (`Dİ-1` sürüm başına tek PR) | 1) Tek merkez Meczup korunarak sanat serisine özgü sahne/görsel ve A5 e-kitap varsayımlarını çekirdekten proje rafına çek (`atelier_hierarchy.py`, `workspace_tools.py`, `dijital_urun.py`, `meczup_self.py`).<br>2) `character_engine.py:373` ve `atolye.js:60-63` engelini kaldırıp onaylanan yeni uzmanların haritada/veritabanında canlı çalışmasını sağla.<br>3) `meczup_planner.py` sohbet/dosya özeti aktarımını, `self`/`domain` hafıza kapsamlarını, tek kopyalı `room_files.py` referansını, eserler-üstü mesleki hafızayı ve 10 odada *"önce kasana bak"* kuralını devreye al. |
| **Faz 2 · `Alak — Asr — İnşirah` Motorları ve 5 Evrensel İcra Aracı** | Takip eden sürümlü PR turları (1436 Python + 50 tarayıcı testi her adımda yeşil kalarak) | 1) `alak_engine.py`, `asr_engine.py` (`%65` dokunulmaz sahip kota rezervi + kalıcı FTS5 + yarı-ömür yaşlandırması) ve `insirah_engine.py` modüllerini kodla.<br>2) `0 USD` birincil açık veri kapılarını, kısıtlı Python hesaplama kum havuzunu, kodsuz dinamik kayıt defterini ve 4 evreli evrensel yakalama akışını bağla.<br>3) Birikmiş tekrarlı rota ve tabloları veri kaybı olmadan kademeli sadeleştir. |

### 7.3. Güvenlik, Çevrimdışı Çalışma ve Kayıpsız Göç Garantileri
1. **İzole Hesaplama Kum Havuzu ve *Prompt-Injection* Kalkanı:** Yerel Python hesaplama aracı kabuk (`shell`), ağ ve dosya sistemi dışına çıkamayan kısıtlı kum havuzu olarak çalışır; dış web/belge metinleri hiçbir zaman sistem talimatı olarak yorumlanmaz, daima **güvenilmeyen veri** olarak işlenir.
2. **Model Kapalıyken (`0 Token` / Çevrimdışı) Çalışma Kabulü:** Bulut model bağlantısı kapalı veya kotasız olduğunda bile Hafıza Sarayı (kayıtlı ilkeler, geçmiş kararlar, kalıcı FTS5 belge arama, `YONTEM.md` kontrol listeleri ve yerel Python hesaplayıcıları) kesintisiz çalışmaya devam eder.
3. **Kayıpsız Şema ve Veri Koruması:** Şema konsolidasyonunda mevcut kullanıcı tabloları ve kayıtları silinmez (`CREATE TABLE IF NOT EXISTS`, geriye dönük okuma uyumluluğu ve kayıpsız göç garantisi korunur).

---

## 8. Kayıt, PR ve Doğrulama Durumu

- **Durum:** Kapsamlı mimari analiz, matematiksel algoritma tasarımı, karar ([ADR-026](../KARAR_GUNLUGU.md)) ve kuruluş felsefesi ([§9](../KURULUS_FELSEFESI.md)) belgelendi. **Üretim kodunda hiçbir değişiklik yapılmadı.**
- **Dal ve PR:** `docs/GEL-027-hafiza-sarayi-evrensel-mimari` (taban: `docs/son-hal-plani-20261203 @ 1f2f6e9`) → [Taslak PR #51](https://github.com/meczupsanat/meczup-atolye/pull/51).
- **Otomatik Kontroller:** `python3 scripts/check_project_memory.py` → **PASS**; `python3 scripts/check_personal_coverage.py` → **PASS**.
