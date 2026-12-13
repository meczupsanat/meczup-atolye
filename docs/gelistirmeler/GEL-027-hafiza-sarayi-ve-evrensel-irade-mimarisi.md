# GEL-027 — Yaşayan Hafıza Sarayı, Evrensel İrade Çarpanı ve `Alak — Asr — İnşirah` Yerel (`0 Token`) Algoritmaları

**Tarih:** 2026-12-13  
**Durum:** **Öneri / Mimari Analiz ve Evrim Planı (Kodlanmadı — `SON_HAL 8f Dİ-2` kurulum ve ilk yayın kabulü sırası korunur)**  
**Başlangıç kaynak:** `docs/son-hal-plani-20261203 @ 1f2f6e9` (`0.86-test.2`, `versionCode: 90`)  
**Öncelik:** Faz 0 kusur kalkanı **P0** (kurulum/ilk üretim güvenliği); Faz 1–2 evrensel çekirdek evrimi **P1** (`PR #49` → `main` birleşmesi sonrası)  
**Bağlı karar ve felsefe:** [ADR-026](../KARAR_GUNLUGU.md), [Kuruluş Felsefesi §9](../KURULUS_FELSEFESI.md)

---

## 1. Kullanıcı problemi / hedef

Meczup Atölye belirli bir sanat serisini ya da tek tip medya formatını üretmekle sınırlı bir araç değildir. Başlangıçtaki hazır kitaplar, şarkılar ve güfteler yalnızca sistemi gerçek üretim yükü altında sınayıp olgunlaştırmak için seçilmiş ilk üretim yakıtıdır.

Amaç; edebiyat ve sanattan teknik/akademik araştırmaya, finansal analizden ürün geliştirmeye, eğitimden ticari operasyona kadar çok yönlü düşünen ve üreten sahibin iradesini hiçbir ekibe ya da kuruma mecbur kalmadan hayata geçiren **Yaşayan Hafıza Sarayı** kurmaktır:

1. **Tek Karakter = Meczup (Yeni Karakter Yok):** Meczup'un önüne ya da yanına ikinci bir karakter konulmaz; Hafıza Sarayı'nın tek merkezi, tek yüzü ve koordinatörü yine bizzat **Meczup**'tur. 10 oda ve uzman ajanlar Meczup'un kendi hafıza sarayındaki mekânlar ve zihinsel fakültelerdir. Yalnızca belirli bir sanat serisine özgü görsel/üslup kuralları diğer teknik veya ticari çalışmalara sızmasın diye proje rafında izole tutulur.
2. **Yerel LLM Bilgisayarı ve Uygulama Şişmesi Olmadan `0 Token` İşletim:** Ayrı bir GPU bilgisayarı veya APK içine gömülü devasa hazır veri paketleri olmadan (`APK boyut artışı < 0.3 MB`), MatePad üzerindeki Python 3.12 + SQLite FTS5 ile hafıza, kural/kalite denetimi, hesaplama ve belge aramanın **`0 token` / sıfır maliyetle** çalışması; bulut modelinin yalnız yeni bilgiyi damıtırken, tekrarlı işi yerel araca mezun ederken ve derin sentez yaparken çağrılması.
3. **Sıfır Geriye Gidiş (Eklemeli Evrim):** `0.86-test.2` ile kazanılmış hiçbir çalışan özellik, veri tablosu veya test (`1436` Python + `50` tarayıcı senaryosu) bozulmadan, geriye dönük tam uyumlu adımlarla ilerlenmesi.

---

## 2. Şu an kaynakta gerçekten ne var? (`0.86-test.2 @ 1f2f6e9` kod denetimi)

`tablet/sunucu/` altındaki **178 Python modülü (64.907 satır)**, **328 kalıcı SQLite tablo tanımı**, `tablet/sunucu/web/` altındaki **31 özel JS dosyası (16.207 satır)** ve Android Java katmanı doğrudan incelendiğinde tespit edilen somut bulgular:

### 2.1. Acil Çalışma Zamanı Kusurları (Faz 0 kapsamı)
1. **HarmonyOS / Android (`SDK < 33`) Temiz Kurulumda Yedek Geri Yükleme Kilitlenmesi:**
   - `tablet/app/src/main/java/sanat/meczup/tablet/TabletActivity.java:450-455` içinde `Build.VERSION.SDK_INT < 33` olan cihazlarda ilk açılışta `startWorkshop()` otomatik çalışır ve anında boş `files/Meczup/atolye.sqlite3` oluşturur.
   - Kullanıcı sunucuyu durdurup *"Atölye yedeğini içe aktar"* dediğinde `tablet/sunucu/backup_archive.py:77-78` (`if target.exists(): raise ValueError(...)`) bu yeni oluşmuş boş veritabanını mevcut kullanıcı kaydı sayarak geri yüklemeyi reddeder.
   - `tablet/app/src/main/java/sanat/meczup/tablet/WorkshopService.java:257` Python istisnalarını yutup yalnızca genel `"import_error"` döndürür (parola, boş alan ve dolu hedef ayrımı görünmez).
2. **SQLite Yazma Kilidi Tutulurken Canlı Ağ Çağrısı (`database is locked`):**
   - `tablet/sunucu/gece_ogrenme.py:65-83` ve `165-167`, tek bir `with database() as db:` yazma işlemi içinde 10 adede kadar ardışık Gemini HTTP çağrısı yürütür. Ağ gecikmesi `tablet/sunucu/atolye.py:456` `timeout=10` saniyesini aşarsa eşzamanlı yazmalar `sqlite3.OperationalError: database is locked` hatası alır.
3. **Ekran Kapalıyken Çok-Odalı İş Kesintisi ve Yedekleme `3x` Depolama Çarpanı:**
   - `WorkshopService.java` aktif zincir yürütülürken veya gece öğrenmesi/yedeği sırasında süre sınırlı bir `PARTIAL_WAKE_LOCK` tutmaz; ekran kapandığında güç yönetimi soketleri dondurup ücretli çağrıları `uncertain` durumunda bırakabilir.
   - `WorkshopService.java:241, 275` ve `backup_archive.py:52-98` hem `cacheDir` ZIP kopyası hem açılmış `snapshot` kopyası tuttuğu için büyük arşivlerde ~`3x` geçici boş alan ister.
4. **Kırık PDF Okuma Köprüsü ve 500 Karakter Kesmesi:**
   - `tablet/app/build.gradle:30` içinde `pypdf==6.21.4` ve `tablet/sunucu/project_center.py:197-204` içinde `pdf_text_layer()` hazır olduğu hâlde, Meczup havuzundan ajanlara kaynak metni aktaran `tablet/sunucu/atelier_hierarchy.py:719-726` (`extract_pool_source_excerpts`) yalnızca `('.txt', '.md', '.srt', '.vtt', '.csv')` ve `'.docx'` uzantılarını okur; havuza bırakılan `.pdf` belgelerinden ajanlara `0 bayt` gider.
   - `tablet/sunucu/source_research.py:63-68` (`read_source`) URL okumalarında `512 KB` üstünü reddeder ve PDF baytlarına `pypdf` yerine ham `raw.decode('utf-8')` uygular; `satır 191` (`synthesize_trends`) ise her kaynağın yalnızca ilk `500` karakterini modele gönderir.

### 2.2. Hafıza Sarayı'nı "Dar Kutulara" Hapseden Yapısal Sınırlar
1. **Sabit Sanat Anayasası ve Dekor Sızıntısı:**
   - `atelier_hierarchy.py:281-315` (`infer_dna_id`) kitap veya üç konuşmacılı inceleme olmayan her yeni çalışmaya zorunlu olarak sabit müzik/siluet anayasasını atar; `workspace_tools.py:38-62` küresel `METHODS` tablosu görsel ve tanıtım ajanlarını her işte sabit yağlı boya siluet ve müzik/edebiyat mecralarına bağlar; `atelier_hierarchy.py:420-463` yüklenen her fotoğrafı `"Boyalı kare"`, her PDF'i `"Şiir Redaksiyonu / Güfteden Esere"` kartıyla karşılar.
   - `tablet/sunucu/dijital_urun.py:25-67` talimatta `'satılabilir'` veya `'mağazada sat'` geçtiği anda işi A5 e-kitap PDF'i varsayar.
2. **Dinamik Uzman Doğurma Halkasının Ezilmesi:**
   - `tablet/sunucu/character_engine.py:365-374` içinde sahip yeni bir alan uzmanını onaylasa bile (`state='accepted'`), `373-374.` satırlardaki `if resolved_agent not in studio.ROOMS.get(s_room, ()):` kontrolü onaylanan uzmanı silip sabit Python tuple'ındaki varsayılan ajana geri yazar. Önyüzde de `tablet/sunucu/web/atolye.js:60-63` ajanları sabit açıklama metnini `' Roller: '` dizgesinden bölerek çizer.
3. **Ajanların İcra Aleti Eksikliği, `3x` Dosya Kopyası ve Eser Silosu:**
   - `tablet/sunucu/local_studio_tools.py:23-36` içindeki 17 yerel aracın 14'ü yalnız medya/kitap/altyazı paketlemeye özeldir; diğer alanlarda odalar yalnızca düz yazı (`model_draft`) üretebilir.
   - `tablet/sunucu/room_files.py:83-100` dosyaları diskte `3 kez` fiziksel kopyalar ama içeriklerini parçalı tam metin indeksine almaz; `satır 206` (`YONTEM.md`) dersleri `WHERE work=? ... LIMIT 8` ile tek esere kilitler. `tablet/sunucu/kutuphane.py:26` *"önce ara, sonra üret"* ilkesini yalnız 2 odaya (`Müzisyen`, `Kurgu`) uygular.
4. **Hafıza, Sohbet→Plan, Araştırma ve Kota Darboğazları:**
   - `tablet/sunucu/meczup_self.py:67-75` (`CHARACTER_BASE`) bir sanat kanalına özgü sahne tasvirini Meczup'un tüm alanlardaki çekirdek tanımına sabitler.
   - `tablet/sunucu/memory_layers.py:29-41, 153-156` üst kapsam kararlarını yalnızca 4 medya konusuna (`yayın, altyazı, kredi, görsel`) zorlar; çalışmalar-üstü `self` ve `domain` kapsamları yoktur.
   - `tablet/sunucu/meczup_planner.py:20, 205` plan kurarken Meczup sohbet geçmişini ve dosya özetlerini sıfırlar; karmaşık teknik/stratejik analizlerde dahi odalarda `Pro` kademesini yasaklar; `meczup_final_read.py:338` son okumayı `≤120 kelime` ile sınırlar.
   - `tablet/sunucu/character_engine.py:1385` tüm odaların canlı açık web araştırmasını yalnızca Türkçe Google News RSS (`hl=tr&gl=TR`) başlıklarına bağlar.
   - `tablet/sunucu/orchestra_ops.py:66` (`FREE_TIER_RATIO = 0.99`) arka plan işlerinin günlük ücretsiz kotanın %99'unu tüketmesine izin verir.

---

## 3. Önerilen davranış: Yaşayan Hafıza Sarayı ve `Alak — Asr — İnşirah` Algoritmaları

### 3.1. Uygulama ve Depolama Boyutu Etkisi (Sıfır Şişme)
- **APK Boyutu:** Uygulamanın içine büyük statik ansiklopedi veya veri paketi gömülmez. Yeni algoritmalar, açık veri kapısı tanımları ve çekirdek doğrulama kuralları saf Python/JSON olduğu için **APK boyutuna etkisi `< 0.3 MB`** düzeyindedir (`~42.4 MB` APK boyutu korunur).
- **Cihaz Depolaması:** Milyarlarca ham veri dış dünyadaki açık kütüphanelerde kalır; saraya yalnız işlenen kaynakların damıtılmış atomik bilgi kartları girer (`10.000` bilgi kartı + FTS5 indeksi yalnızca `~10 MB`, `100.000` kart `~100 MB` yer tutar). Üstelik `room_files.py` içindeki `3x` fiziksel dosya kopyalama yerine tekil dosya + referans yapısına geçildiğinde mevcut disk tüketimi **~%60 azalır**.

### 3.2. `Alak — Asr — İnşirah` Matematiksel Yönetim Motorları (`0 Token` Yerel Python)

MatePad üzerinde GPU veya yerel LLM gerektirmeden çalışacak üç isimlendirilmiş çekirdek algoritma:

#### 1. `Alak` Algoritması (`alak_engine` — Epistemik Tutunma, Çapraz Doğrulama ve Uydurma Freni)
Yeni bir bilginin veya gündem sinyalinin $x$, Hafıza Sarayı'ndaki kanıtlı omurgaya ($\mathcal{B}$) tutunma (*anchoring*) derecesini hesaplar:

$$A_{\text{alak}}(x) = E(x) \cdot C(x, \mathcal{B}) \cdot \left(1 - U(x)\right)$$

- $E(x) \in [0, 1]$: **Birincil Kaynak Kanıt Gücü** (hakemli akademik yayın / resmî istatistik / sahibin doğrulanmış kaydı $\ge 0.85$; ikincil derleme $\approx 0.50$; tekil doğrulanmamış gündem iddiası $\le 0.25$).
- $C(x, \mathcal{B}) \in [0, 1]$: **Omurga ↔ Gündem Çapraz Doğrulama Çarpanı.** Gündem sinyali mevcut akademik/kanıtlı omurgayla çarpıştırılır; çelişkide ya abartı/hata yakalanır ya da $k \ge 3$ bağımsız güvenilir kaynak yakınsıyorsa birincil kaynak doğrulamasıyla omurga yeni sürüme güncellenir.
- $1 - U(x)$: **Müstağnilik (Halüsinasyon) Freni.** Belirsizlik $U(x)$ yüksek olduğunda $A_{\text{alak}}(x) < \tau_{\text{tutunma}}$ kalır; sistem kesinlik uydurmaz, bilgiyi *"doğrulanmalı / açık soru"* olarak işaretler.

#### 2. `Asr` Algoritması (`asr_engine` — Zaman Yaşlandırması, Bağlam Bütçeleme ve Kota Valisi)
Sahibin zamanını ve model kotasını ziyan (`husr`) etmeden, her sorgu $q$ için hafıza kartlarını $m$ token başına hakikat ve tazelik yoğunluğuna göre seçer:

$$V_{\text{asr}}(m, q, \Delta t) = \frac{R(m, q) \cdot W_{\text{hak}}(m) \cdot 2^{-\Delta t / T_{1/2}(m)}}{1 + \alpha \cdot K_{\text{token}}(m)}$$

- $R(m, q)$: Kalıcı SQLite FTS5 (`BM25`) + kavram grafı alaka puanı (her çağrıda geçici `temp_memory_fts` kurma yükü kaldırılır).
- $W_{\text{hak}}(m)$: Doğrulanmış kanıt ve sahip ilkesi ağırlığı.
- $2^{-\Delta t / T_{1/2}(m)}$: **Yarı-Ömür ($T_{1/2}$) Yaşlandırma Eğrisi.** Temel bilimsel yasalar ve çekirdek ilkelerde $T_{1/2} \to \infty$ (erimez); mevzuat/vergi/tarife kartlarında $T_{1/2} = 90\text{–}180$ gün (yeniden doğrulama uyarısı); kanıtlı ilkeye dönüşmeyen günlük gündemde $T_{1/2} = 7\text{–}14$ gün (soğuk arşive çekilir).
- **İki Kovalı Kota Kısıtı:** Arka plan öğrenmesi hiçbir zaman dokunulmaz **Sahip Rezervi**ne ($\rho_{\text{sahip}} = 0.65$) giremez:
  $$Q_{\text{arka\_plan}}(t) \le (1 - \rho_{\text{sahip}}) \cdot Q_{\text{günlük}}$$
  Ön-elenmiş 6–8 bulgu gece/boş vakitte tek toplu (`batch`) çağrıda damıtılır.

#### 3. `İnşirah` Algoritması (`insirah_engine` — Zihinsel Yük İndirme, Mezuniyet ve Tamamlama Akışı)
Sahibin sırtındaki operasyonel ağırlığı (*vizr*) indirip tamamlama akışını (`ferağte → fensab`) maksimize eder:

$$\Phi_{\text{inşirah}} = \frac{\sum_{i \in \text{Tamamlanan}} D_i}{1 + \beta \cdot N_{\text{dokunuş}} + \gamma \cdot N_{\text{yarım\_iş}} + \delta \cdot M_{\text{model\_bağımlılığı}}}$$

- Acil olmayan sorular tek karar paketinde toplanarak $N_{\text{dokunuş}}$ düşürülür.
- Açık/yarım iş sayısı ($N_{\text{yarım\_iş}}$) eşiği aştığında yeni yan dal açmak yerine mevcut işi tamamlayıp masayı boşaltmaya öncelik verilir.
- Aynı yapıda $n \ge 5$ kez onaylanan tekrarlı/hesaplı işler `model_learning.py` üzerinden `0 token` yerel Python şablonuna/hesaplayıcısına mezun edilerek $M_{\text{model\_bağımlılığı}} \to 0$ indirilir.

### 3.3. Odalar İçin 5 Evrensel İcra Kabiliyeti
1. **Birincil Açık Veri Kapıları (`0 USD`) + Tam Belge Sindirimi:** `OpenAlex`, `Crossref`, `arXiv`, `Wikipedia/Wikidata`, `TCMB/FRED` ve resmî mevzuat kapıları + PDF/DOCX/CSV sayfa/bölüm (`chunk`) FTS5 indeksleme.
2. **İzole Python Hesaplama Kum Havuzu (`0 Token`):** Birim maliyet, marj, finansal oynaklık, istatistik ve teknik doğrulamaları deterministik Python hesaplayıcılarıyla kanıtlama.
3. **Kodsuz Dinamik Yapısal Kayıt Defteri (`0 Token`):** Yeni bir faaliyet (Ar-Ge deney takibi, müşteri/operasyon listesi, müfredat, envanter) için yeni SQLite tablosu kodlamadan esnek kayıt koleksiyonu kurma.
4. **Eserler-Üstü Mesleki Hafıza:** Ajanın öğrendiği genel yöntem, formül ve kontrol listelerini özel eser metnini sızdırmadan tüm yeni çalışmalara taşıması; 10 odanın tamamında *"önce kendi kasana bak, çözülüyorsa modele gitme"* kuralı.
5. **MCP + `K4` Dış Eylem Köprüsü:** Haricî servislerin mevcut `mcp_tools.py` ve 3-katmanlı onay kapısıyla güvenli bağlanması.

---

## 4. Etkilenen dosyalar ve sıfır-regresyonlu faz sırası

> **Geriye Gitmeme ve `Dİ-2` Güvencesi:** Mevcut `0.86-test.2` kurulum ve ilk yayın kabulü tamamlanıp `PR #49` `main`'e birleşene kadar yeni özellik eklenmez. Tüm fazlar eklemeli (*additive*) uygulanır; mevcut 1436 Python ve 50 tarayıcı testi her adımda yeşil kalır.

- **Faz 0 (Acil Çalışma Zamanı Kusur Kalkanı):** `TabletActivity.java`, `WorkshopService.java`, `backup_archive.py`, `gece_ogrenme.py`, `atelier_hierarchy.py` (`extract_pool_source_excerpts` PDF köprüsü), `source_research.py` (PDF okuma).
- **Faz 1 (Tek Meczup Merkezli Yaşayan Hafıza Sarayı ve Proje Bazlı Dekor İzolasyonu):** `atelier_hierarchy.py`, `workspace_tools.py`, `character_engine.py`, `web/atolye.js`, `meczup_self.py`, `memory_layers.py`, `meczup_planner.py`, `dijital_urun.py`, `room_files.py`, `kutuphane.py`.
- **Faz 2 (`Alak`, `Asr`, `İnşirah` Motorları ve 5 Evrensel İcra Aracı):** Yeni `alak_engine.py`, `asr_engine.py`, `insirah_engine.py` modülleri; `work_context.py`, `orchestra_ops.py`, `model_learning.py`, `local_studio_tools.py` entegrasyonu ve kademeli tablo/rota sadeleştirmesi.

---

## 5. Bağımlılıklar / güvenlik / geri dönüş

- Yeni bulut aboneliği, büyük veri paketi veya yerel GPU bilgisayarı gerekmez.
- Yerel Python hesaplama aracı kabuk (`shell`), ağ ve yetkisiz dosya erişimine kapalı kısıtlı kum havuzu olarak çalışır; dış kaynak metinleri her zaman **talimat değil, güvenilmeyen veri** olarak işlenir.
- Şema geçişleri yalnız `CREATE TABLE IF NOT EXISTS` / kayıpsız göç ile yapılır; mevcut kullanıcı verileri korunur.

---

## 6. Kod uygulaması / PR

- **Durum:** Yalnız mimari analiz, karar (`ADR-026`) ve kuruluş felsefesi (`§9`) belgelendi. **Üretim kodunda değişiklik yapılmadı.**
- **Dal:** `docs/GEL-027-hafiza-sarayi-evrensel-mimari` (taban: `docs/son-hal-plani-20261203 @ 1f2f6e9`).
- **PR:** [Taslak PR #51](https://github.com/meczupsanat/meczup-atolye/pull/51) (`docs/GEL-027-hafiza-sarayi-evrensel-mimari` → `docs/son-hal-plani-20261203`).
- **Değişen dosyalar:** `docs/KURULUS_FELSEFESI.md`, `docs/KARAR_GUNLUGU.md`, `docs/gelistirmeler/GEL-027-hafiza-sarayi-ve-evrensel-irade-mimarisi.md`, `docs/gelistirmeler/README.md`, `docs/urun/TICARI_URUN_ETKI_GUNLUGU.md`.

---

## 7. Test ve kanıt

- **Proje hafızası ve kapsam tutarlılığı (`check_project_memory.py`, `check_personal_coverage.py`):** Bu belge dalında çalıştırılıp doğrulandı (**PASS**).
- **Üretim kodu / tarayıcı / Android APK / fiziksel MatePad ve telefon:** Bu dalda üretim kodu değişmediği için mevcut `0.86-test.2` yapıtı korunmuştur; cihaz kabulü `PR #49` üzerinde açıktır.

---

## 8. Kullanıcı kabul koşulları (Faz 0–2 kodlandığında aranacak kanıtlar)

1. `SDK < 33` Android/HarmonyOS temiz kurulumunda ilk açılış boş veritabanı oluştursa bile şifreli yedeğin tek adımda ve açık hata/durum mesajıyla geri yüklenebilmesi.
2. Gece öğrenmesi dış model beklerken eşzamanlı SQLite yazmalarının kilitlenmemesi ve havuzdaki `.pdf` belgelerinin ajanlara sayfa/bölüm kanıtıyla ulaşması.
3. Meczup'un tek merkez karakter olarak kalması; sanat dışı çalışmalarda sanat serilerine özgü görsel/e-kitap kurallarının istemlere sızmaması ve onaylanan yeni uzman ajanın haritada/veritabanında gerçekten çalışması.
4. `Alak`, `Asr` ve `İnşirah` motorlarının model bağlantısı kapalıyken bile `0 token` ile hafıza, denetim ve yerel hesaplama sunması; arka plan öğrenmesinin dokunulmaz sahip kotasına (`~%65`) hiç dokunmaması; mevcut 1436 Python + 50 tarayıcı testinin sıfır regresyonla geçmesi.

---

## 9. Açık işler ve sıradaki tek adım

1. `PR #49` (`0.86-test.2`) kurulumunu ve ilk gerçek üretim kabulünü tamamla (gerekirse Faz 0'daki 4 çalışma zamanı kusurunu dar düzeltme olarak uygula).
2. `PR #49` `main`'e birleştikten sonra Faz 1 ve Faz 2 (`Alak`, `Asr`, `İnşirah` motorları + evrensel icra aletleri) adımlarını sürüm başına tek PR (`Dİ-1`) ve sıfır geriye gidiş disipliniyle uygula.
