# GEL-027 — Yaşayan Hafıza Sarayı, Çok Yönlü İrade Çarpanı ve `0 Token` Yerel Öğrenme/Bağlam Mimarisi

**Tarih:** 2026-12-13  
**Durum:** **Öneri / Mimari Analiz ve Evrim Planı (Kodlanmadı — `SON_HAL 8f Dİ-2` kurulum ve ilk yayın kabulü sırası korunur)**  
**Başlangıç kaynak:** `docs/son-hal-plani-20261203 @ 1f2f6e9` (`0.86-test.2`, `versionCode: 90`)  
**Öncelik:** Faz 0 kusur kalkanı **P0** (kurulum/ilk üretim güvenliği); Faz 1–2 evrensel çekirdek evrimi **P1** (`PR #49` → `main` birleşmesi sonrası)  
**Bağlı karar ve felsefe:** [ADR-026](../KARAR_GUNLUGU.md), [Kuruluş Felsefesi §9](../KURULUS_FELSEFESI.md)

---

## 1. Kullanıcı problemi / hedef

Meczup Atölye'nin varlık nedeni belirli bir sanat serisini ya da tek tip medya formatını üretmek değildir. Başlangıçtaki hazır kitaplar, şarkılar ve güfteler yalnızca sistemi gerçek üretim yükü altında sınayıp olgunlaştırmak için seçilmiş ilk üretim yakıtıdır.

Sahip; bilimsel araştırmadan ticarete ve ihracata, üretim/Ar-Ge denemelerinden finansa, edebiyattan eğitime, donanımdan akıllı kontratlara kadar 20'den fazla disiplinde düşünen ve üreten çok yönlü (*hezarfen*) bir zihindir. Hedef:
1. **Atölye = Yaşayan Hafıza Sarayı ("İkinci Ben"):** Merkezdeki Meczup ve 10 uzman oda haritasının, sahibin birleşik iradesini hiçbir ekibe ya da kuruma mecbur kalmadan hayatın her alanında icraya dökebilen konudan bağımsız (*domain-agnostic*) bir kurmay heyetine dönüşmesi.
2. **Yerel LLM Bilgisayarı Olmadan Bağımsızlık ve Maliyet Koruması:** Açık kaynak LLM çalıştıracak ayrı bir GPU bilgisayarı olmadan, MatePad üzerindeki Python 3.12 + SQLite FTS5 ile **"Ben" çekirdeğinin (hafıza, kural/kalite denetimi, hesaplama, belge arama) `0 token` / sıfır maliyetle** yaşaması; bulut yapay zekâsının yalnız yeni bilgiyi damıtırken, tekrarlı işi yerel beceriye mezun ederken ve yüksek yaratıcı/eleştirel sentez yaparken çağrılması.
3. **`Alak — Asr — İnşirah` Yasası:** Sistemin günlük sığ gürültüye veya uydurma kesinliğe (`istağnâ`) değil birincil hakikate ve kanıta tutunarak karakter kazanması (*ahlaklanması*), sahibin eriyen ömür sermayesine merhamet ederek zamanı ve kotayı koruması, beli büken operasyonel yükü indirip yarım iş yığını yerine tamamlama ritmiyle (`fe izâ ferağte fensab`) çalışması.

---

## 2. Şu an kaynakta gerçekten ne var? (`0.86-test.2 @ 1f2f6e9` kod denetimi)

`tablet/sunucu/` altındaki **178 Python modülü (64.907 satır)**, **328 kalıcı SQLite tablo tanımı**, `tablet/sunucu/web/` altındaki **31 özel JS dosyası (16.207 satır)** ve Android Java katmanı doğrudan incelendiğinde tespit edilen somut bulgular:

### 2.1. Acil Çalışma Zamanı Kusurları (Faz 0 kapsamı)
1. **HarmonyOS / Android (`SDK < 33`) Temiz Kurulumda Yedek Geri Yükleme Kilitlenmesi:**
   - `tablet/app/src/main/java/sanat/meczup/tablet/TabletActivity.java:450-455` içinde `Build.VERSION.SDK_INT < 33` olan cihazlarda (HarmonyOS MatePad'lerin çoğu API 29–31 bildirir) ilk açılışta `startWorkshop()` otomatik çalışır ve anında boş `files/Meczup/atolye.sqlite3` oluşturur.
   - Kullanıcı sunucuyu durdurup *"Atölye yedeğini içe aktar"* dediğinde `tablet/sunucu/backup_archive.py:77-78` (`if target.exists(): raise ValueError(...)`) bu yeni oluşmuş boş veritabanını mevcut kullanıcı kaydı sayarak geri yüklemeyi kalıcı biçimde reddeder.
   - Ayrıca `tablet/app/src/main/java/sanat/meczup/tablet/WorkshopService.java:257` Python istisnalarını yutup yalnızca genel `"import_error"` döndürür (yanlış parola, yetersiz depolama ve dolu hedef ayrımı görünmez).
2. **SQLite Yazma Kilidi Tutulurken Canlı Ağ Çağrısı (`database is locked`):**
   - `tablet/sunucu/gece_ogrenme.py:65-83` ve `165-167`, tek bir `with database() as db:` yazma işlemi içinde 10 adede kadar ardışık Gemini HTTP çağrısı yürütür. İlk `UPDATE` yazma kilidini aldıktan sonra ağ gecikmesi `tablet/sunucu/atolye.py:456` `timeout=10` saniyesini aşarsa eşzamanlı yazmalar `sqlite3.OperationalError: database is locked` hatası alır.
3. **Ekran Kapalıyken Çok-Odalı İş Kesintisi ve Yedekleme `3x` Depolama Çarpanı:**
   - `WorkshopService.java` aktif zincir yürütülürken veya gece öğrenmesi/yedeği sırasında süre sınırlı bir `PARTIAL_WAKE_LOCK` tutmaz; ekran kapandığında güç yönetimi soketleri dondurup ücretli çağrıları `uncertain` durumunda bırakabilir.
   - `WorkshopService.java:241, 275` ve `backup_archive.py:52-98` hem `cacheDir` ZIP kopyası hem açılmış `snapshot` kopyası tuttuğu için büyük arşivlerde ~`3x` geçici boş alan ister.
4. **Kırık PDF Okuma Köprüsü ve 500 Karakter Kesmesi:**
   - `tablet/app/build.gradle:30` içinde `pypdf==6.21.4` ve `tablet/sunucu/project_center.py:197-204` içinde `pdf_text_layer()` hazır olduğu hâlde, Meczup havuzundan ajanlara kaynak metni aktaran `tablet/sunucu/atelier_hierarchy.py:719-726` (`extract_pool_source_excerpts`) yalnızca `('.txt', '.md', '.srt', '.vtt', '.csv')` ve `'.docx'` uzantılarını okur; havuza bırakılan `.pdf` belgelerinden ajanlara `0 bayt` gider.
   - `tablet/sunucu/source_research.py:63-68` (`read_source`) URL okumalarında `512 KB` üstünü reddeder ve PDF baytlarına `pypdf` yerine ham `raw.decode('utf-8')` uygular; `satır 191` (`synthesize_trends`) ise her kaynağın yalnızca ilk `500` karakterini modele gönderir.

### 2.2. Hafıza Sarayı'nı "Dar Uzmanlık Kutularına" Hapseden Yapısal Sınırlar
1. **Sabit Sanat Anayasası ve Dekor Sızıntısı:**
   - `atelier_hierarchy.py:281-315` (`infer_dna_id`) kitap veya üç konuşmacılı inceleme olmayan her yeni çalışmaya zorunlu olarak sabit müzik/siluet anayasasını atar; `workspace_tools.py:38-62` küresel `METHODS` tablosu görsel ve tanıtım ajanlarını her işte sabit yağlı boya siluet ve müzik/edebiyat mecralarına bağlar; `atelier_hierarchy.py:420-463` (`inspect_uploaded_files`) yüklenen her fotoğrafı `"Boyalı kare"`, her PDF'i `"Şiir Redaksiyonu / Güfteden Esere"` kartıyla karşılar.
   - `tablet/sunucu/dijital_urun.py:25-67` talimatta `'satılabilir'` veya `'mağazada sat'` geçtiği anda işi A5 e-kitap PDF'i varsayar.
2. **Dinamik Uzman Doğurma Halkasının Ezilmesi:**
   - `tablet/sunucu/character_engine.py:365-374` içinde sahip yeni bir alan uzmanını onaylasa bile (`state='accepted'`), `373-374.` satırlardaki `if resolved_agent not in studio.ROOMS.get(s_room, ()):` kontrolü onaylanan uzmanı silip sabit Python tuple'ındaki varsayılan ajana geri yazar. Önyüzde de `tablet/sunucu/web/atolye.js:60-63` ajanları sabit açıklama metnini `' Roller: '` dizgesinden bölerek çizer.
3. **Ajanların İcra Aleti Eksikliği ve Eser Silosu:**
   - `tablet/sunucu/local_studio_tools.py:23-36` içindeki 17 yerel aracın 14'ü yalnız medya/kitap/altyazı paketlemeye özeldir; diğer tüm alanlarda odalar yalnızca düz yazı (`model_draft`) üretebilir.
   - `tablet/sunucu/room_files.py:83-100` dosyaları diskte `3 kez` fiziksel kopyalar ama içeriklerini parçalı tam metin indeksine almaz; `satır 206` (`YONTEM.md`) dersleri `WHERE work=? ... LIMIT 8` ile tek esere kilitler. `tablet/sunucu/kutuphane.py:26` *"önce ara, sonra üret"* ilkesini yalnız 2 odaya (`Müzisyen`, `Kurgu`) uygular.
4. **Hafıza, Sohbet→Plan, Araştırma ve Kota Darboğazları:**
   - `tablet/sunucu/meczup_self.py:67-75` (`CHARACTER_BASE`) kamusal sanat mahlası ile sahibin evrensel `Ben` kimliğini karıştırır.
   - `tablet/sunucu/memory_layers.py:29-41, 153-156` üst kapsam kararlarını yalnızca 4 medya konusuna (`yayın, altyazı, kredi, görsel`) zorlar; `self` (Ben) ve `domain` (Alan) kapsamları yoktur.
   - `tablet/sunucu/meczup_planner.py:20, 205` plan kurarken Meczup sohbet geçmişini ve dosya özetlerini sıfırlar; odalarda derin bilimsel/stratejik analiz için bile `Pro` kademesini yasaklar; `meczup_final_read.py:338` son okumayı `≤120 kelime` ile sınırlar.
   - `tablet/sunucu/character_engine.py:1385` tüm odaların canlı açık web araştırmasını yalnızca Türkçe Google News RSS (`hl=tr&gl=TR`) başlıklarına bağlar.
   - `tablet/sunucu/orchestra_ops.py:66` (`FREE_TIER_RATIO = 0.99`) arka plan işlerinin günlük ücretsiz kotanın %99'unu tüketmesine izin vererek sahibin gündüz canlı kullanımını kotasız bırakma riski taşır.
5. **Birikmiş Mimari Katmanlar:**
   - `atolye.py` (6.721 satır, 125+ açılış importu, 200+ `/api/...` yolu), 4 kuşak görev/yürütme tablosu (42 tablo), 5 hafıza/kural katmanı (43 tablo), 3 ayrı RSS/radar mekanizması (25 tablo), 4 ayrı bütçe defteri (12 tablo) ve bağlantılarda `PRAGMA foreign_keys=ON` eksikliği.

---

## 3. Önerilen davranış ve hedef mimari

### 3.1. Yaşayan Hafıza Sarayı (`Tek Ruh, Genişleyebilir Fakülteler, Gerçek İcra Aletleri`)
- Görsel 10 oda haritası ve Meczup merkezli orkestrasyon korunur.
- Kamusal sanat mahlası yalnız ilgili kanalın/serinin yerel proje profiline çekilir; merkezde sahibin tüm disiplinlerdeki zihinsel modellerini, ilkelerini ve karar tarzını taşıyan **Evrensel `Ben` Çekirdeği** durur. Varsayılan çalışma profili %100 konudan bağımsızdır.
- Yeni bir alanda ihtiyaç doğup sahip onayladığında, yeni uzman öğesi SQLite üzerinden birinci sınıf ajan olarak odaya eklenir ve haritada canlı görünür.
- Her oda/ajan tek atımlık metin yazıcılıktan çıkarılıp **5 evrensel icra kabiliyetiyle** donatılır:
  1. **Birincil Açık Veri Kapıları (`0 USD`) ve Tam Belge Sindirimi:** Türkçe Google News RSS'in yanına `OpenAlex`, `Crossref`, `arXiv`, `PubMed`, `Wikipedia/Wikidata`, `TCMB/FRED` ve mevzuat/resmî kaynak kapıları + tek fiziksel kopyalı PDF/DOCX/CSV sayfa/bölüm (`chunk`) FTS5 indeksleme.
  2. **İzole Python Hesaplama Kum Havuzu (`0 Token`):** Tahmin yürütmek yerine birim maliyet, marj, finansal oynaklık, istatistik ve teknik doğrulamaları deterministik yerel Python hesaplayıcılarıyla kanıtlama.
  3. **Kodsuz Dinamik Yapısal Kayıt Defteri (`0 Token`):** Yeni bir faaliyet (Ar-Ge deney serisi, ihracat müşteri/evrak takibi, eğitim programı, envanter) için yeni SQLite tablosu kodlamadan esnek koleksiyon/kayıt oluşturma.
  4. **Eserler-Üstü Mesleki Hafıza ve "Bilgiden Alete Mezuniyet":** Özel eser metnini sızdırmadan ajanın öğrendiği yöntem, formül ve kontrol listelerini tüm yeni işlere taşıması (`YONTEM.md`); tekrarlayan işlerin `model_learning.py` üzerinden `0 token` yerel şablon/hesap/kontrol aracına mezun edilmesi; 10 odanın tamamında *"önce kendi kasana bak, çözülüyorsa modele gitme"* kuralı.
  5. **MCP + `K4` Dış Eylem Köprüsü:** Mevcut `mcp_tools.py` ve 3-katmanlı onay kapısı üzerinden haricî servislerin tek standartla bağlanması.

### 3.2. MatePad Üzerinde `0 Token` Çalışacak 4 Yerel Python Algoritması
1. **Kanıtlı Omurga ↔ Canlı Gündem Çapraz Doğrulama Algoritması:**
   - Her odanın bilgi kasası **Raf A (Kanıtlı Omurga: akademik/resmî/saha kanıtlı, yüksek güven)** ve **Raf B (Canlı Gündem: hızlı akan sinyaller, düşük başlangıç güveni)** olarak iki katmanda işler.
   - Yerel benzerlik filtresi gündem gürültüsünün ~%90'ını `0 token` ile eler; kalan önemli sinyalleri Raf A ile çarpıştırır. Çelişkide abartıyı/hatayı yakalar; 3+ bağımsız güvenilir kaynaktan doğrulanan gerçek kırılmalarda birincil kaynak doğrulamasıyla omurgayı yeni sürüme taşır.
2. **Önem Puanlı Bağlam Paketleme Algoritması:**
   - Her çağrıda geçici `temp_memory_fts` kurmak yerine kalıcı FTS5 + kavram bağları üzerinde `Alaka + Kanıt Derecesi + Tazelik + Sahip İlkesi Ağırlığı` puanlaması yapar; tekrarları atarak dar token bütçesine en yüksek yoğunluklu bağlamı yerleştirir. Ayrıca `meczup_planner.py` içine son sohbet özeti ve klasör `DURUM.md` kartını aktarır.
3. **Epistemik Hijyen ve Yaşlandırma (Unutma) Algoritması:**
   - Her bilgi kartına doğuşta yarı-ömür (`half_life / fresh_until`) atar: temel bilimsel yasa ve sahip ilkeleri kalıcı; mevzuat/vergi/tarife kartları 90–180 günde yeniden doğrulama bayraklı; kanıtlı ilkeye dönüşmeyen ham gündem notları 14 gün sonra soğuk arşive çekilir.
4. **İki Kovalı Ücretsiz Kota Valisi:**
   - Günlük ve dakikalık ücretsiz model kotasını ikiye ayırır: **Dokunulmaz Sahip Rezervi (`~%65`)** yalnız sahibin canlı sohbeti ve doğrudan emirleri içindir; **Arka Plan Öğrenme Harçlığı** gündüz en çok `%15`, gece (kota sıfırlanmadan önce) kalan boş kapasiteyle sınırlıdır ve `0 token` ile ön-elenmiş 6–8 bulguyu **tek toplu (`batch`) çağrıda** damıtır.

---

## 4. Etkilenen dosyalar ve fazlı uygulama sırası

> **Disiplin Notu (`SON_HAL 8f Dİ-2`):** Mevcut `0.86-test.2` kurulum ve ilk gerçek yayın kabulü tamamlanıp `PR #49` `main`'e birleşene kadar yeni özellik eklenmez; yalnız Faz 0 dar çalışma zamanı kusurları güvenli düzeltme olarak ele alınabilir.

- **Faz 0 (Acil Çalışma Zamanı Kusur Kalkanı):** `TabletActivity.java`, `WorkshopService.java`, `backup_archive.py`, `gece_ogrenme.py`, `atelier_hierarchy.py` (`extract_pool_source_excerpts` PDF köprüsü), `source_research.py` (PDF okuma).
- **Faz 1 (Yaşayan Hafıza Sarayı ve Alan-Bağımsız Çekirdek):** `atelier_hierarchy.py`, `workspace_tools.py`, `character_engine.py`, `web/atolye.js`, `meczup_self.py`, `memory_layers.py`, `meczup_planner.py`, `dijital_urun.py`, `room_files.py`, `kutuphane.py`.
- **Faz 2 (4 Yerel Algoritma, 5 Evrensel İcra Aracı ve Şema Konsolidasyonu):** `work_context.py`, `orchestra_ops.py`, `model_learning.py`, `local_studio_tools.py`, yeni yerel epistemik/bağlam/dinamik-kayıt modülleri ve `atolye.py` rota/tablo sadeleştirmesi.

---

## 5. Bağımlılıklar / güvenlik / geri dönüş

- Yeni bulut aboneliği veya yerel GPU bilgisayarı zorunluluğu yoktur; tüm yerel algoritmalar MatePad Chaquopy Python 3.12 + SQLite FTS5 üzerinde çalışır.
- Dinamik Python hesaplama aracı kabuk (`shell`), ağ ve dosya sistemi dışına çıkamayan kısıtlı hesaplama kum havuzu olarak tasarlanmalıdır; dış kaynak metinleri her zaman **talimat değil, güvenilmeyen veri** olarak işlenir.
- Şema sadeleştirmesinde mevcut kullanıcı verileri silinmez (`CREATE TABLE IF NOT EXISTS` ve kayıpsız göç kuralı korunur).

---

## 6. Kod uygulaması / PR

- **Durum:** Yalnız mimari analiz, karar (`ADR-026`) ve kuruluş felsefesi (`§9`) belgelendi. **Üretim kodunda değişiklik yapılmadı.**
- **Dal:** `docs/GEL-027-hafiza-sarayi-evrensel-mimari` (taban: `docs/son-hal-plani-20261203 @ 1f2f6e9`, ilk kayıt commit'i `4786b0f`).
- **PR:** [Taslak PR #51](https://github.com/meczupsanat/meczup-atolye/pull/51) (`docs/GEL-027-hafiza-sarayi-evrensel-mimari` → `docs/son-hal-plani-20261203`).
- **Değişen dosyalar:** `docs/KURULUS_FELSEFESI.md`, `docs/KARAR_GUNLUGU.md`, `docs/gelistirmeler/GEL-027-hafiza-sarayi-ve-evrensel-irade-mimarisi.md`, `docs/gelistirmeler/README.md`, `docs/urun/TICARI_URUN_ETKI_GUNLUGU.md`.

---

## 7. Test ve kanıt

- **Proje hafızası ve kapsam tutarlılığı (`check_project_memory.py`, `check_personal_coverage.py`):** Bu belge dalında çalıştırılıp doğrulandı.
- **Üretim kodu / tarayıcı / Android APK / fiziksel MatePad ve telefon:** Bu dalda üretim kodu değişmediği için yeni derleme üretilmedi; `0.86-test.2` cihaz kabulü `PR #49` üzerinde açıktır.

---

## 8. Kullanıcı kabul koşulları (Faz 0–2 kodlandığında aranacak kanıtlar)

1. `SDK < 33` Android/HarmonyOS temiz kurulumunda ilk açılış boş veritabanı oluştursa bile şifreli yedeğin tek adımda ve açık hata/durum mesajıyla geri yüklenebilmesi.
2. Gece öğrenmesi dış model beklerken eşzamanlı SQLite yazmalarının kilitlenmemesi ve havuzdaki `.pdf` belgelerinin ajanlara sayfa/bölüm kanıtıyla ulaşması.
3. Sanat dışı herhangi bir çalışma açıldığında hiçbir sanat/siluet/e-kitap kuralının istemlere sızmaması ve onaylanan yeni uzman ajanın haritada/veritabanında gerçekten çalışması.
4. Model bağlantısı kapalıyken bile Hafıza Sarayı'nın (`Ben` ilkeleri, geçmiş kararlar, FTS5 belge arama, yerel hesap/kontrol araçları) `0 token` ile yanıt üretmesi; model açıkken arka plan öğrenmesinin dokunulmaz sahip kotasına (`~%65`) hiç dokunmaması.

---

## 9. Açık işler ve sıradaki tek adım

1. `PR #49` (`0.86-test.2`) kurulumunu ve ilk gerçek üretim kabulünü tamamla (gerekirse Faz 0'daki 4 çalışma zamanı kusurunu dar düzeltme olarak uygula).
2. `PR #49` `main`'e birleştikten sonra Faz 1 (Alan-bağımsız Yaşayan Hafıza Sarayı) ve Faz 2 (4 yerel `0 token` algoritma + evrensel icra aletleri) adımlarını sürüm başına tek PR (`Dİ-1`) disipliniyle hayata geçir.
