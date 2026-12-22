# GEL-027 — Yaşayan Hafıza Sarayı, Kendiliğinden Belirginleşen İş Sınıfları ve `0 Token` Yerel Bilgi / Kural Mimarisi (`Alak — Asr — İnşirah`)

**Tarih:** 2026-12-13 (Revizyon: 2026-12-14 — çoklu model denetimi ve sahip ile mimari netleştirme sonrası v2)  
**Durum:** **Öneri / Mimari Tasarım ve Uygulama Planı.** 14 Aralık: `A-Ek` (Dilim 1, 5 düzeltme) `PR #50` dalında kodlandı (yol haritası 34–38); 15 Aralık: `C-Ek` 1. parçası (yaşayan iş sınıfı: `'genel'` anayasa + konu kopuşu koruması) sahibin "Yap" onayıyla kodlandı (yol haritası 39); aynı gün §3.1 kural 1'e göre düzeltildi: seri aitliği türden/başlık kelimesinden değil seri bağı ve seri kararında adla bulunur, yalnız kavram benzerliğinde sorulur (yol haritası 40); 22 Aralık: `C-Ek`'in kalanı (kalıcı bilgi kasası, "doğrulanmalı" ve son geçerlilik tarihi, açık veri kapıları, belirginleşen iş sınıfları) sahibin 16 Aralık kararıyla L23 olarak `PR #56` dalında kodlandı (`bilgi_kasasi.py`, `acik_veri.py`, `is_siniflari.py`); iş sınıfı `series` alanına değil kendi kaydına yazılır. `D` kodlanmadı, kurulumdan sonra.  
**İncelenen kaynaklar:** `docs/son-hal-plani-20261203 @ 1f2f6e9` (`PR #49`, `0.86-test.2`) ve `fix/ilk-bes-duzeltme-20261213 @ 335583e` (`PR #50`, 13–14 Aralık yol haritası düzeltmeleri, `1547` Python testi / `57` tarayıcı senaryosu)  
**Yol haritası uyumu:** [2026-12-13 tek yol haritası (`A / B / C / D`)](../KARAR_GUNLUGU.md) ile uyumlu üç dilime ayrılmıştır (`A-Ek` acil hatalar → `C-Ek` orta boy yerel hafıza/veri genişletmesi → `D` ileri aşama teknik borç). *"Her şey bitmeden kurulum yapmayalım"* kuralı geçerlidir; 13 Aralık `ADR-027` kararıyla kaldırılan eski `Dİ-2` (Eşik Bölüm 2 yayınına kadar özellik dondurma) bağı bu planda yer almaz.  
**Bağlı karar ve felsefe:** [ADR-028](../KARAR_GUNLUGU.md), [Kuruluş Felsefesi §9](../KURULUS_FELSEFESI.md)

---

## 1. Kurucu Amaç, Felsefi Pusula ve Bağlayıcı Kırmızı Çizgiler

### 1.1. Atölye'nin Gerçek Kimliği
Modern sanayi ve bürokrasi düzeni, icra yükünü gerekçe göstererek bilgiyi dar alt-dallara bölmüş; edebiyattan teknik araştırmaya, finansal analizden ürün geliştirmeye, eğitimden ticari operasyona kadar birden çok sahada düşünen ve üreten çok yönlü insanları iş çıkarmak için ekiplere, kurumlara ve başkalarının takvimine mecbur bırakmıştır. Yapay zekâ araçları dar icra işçiliği darboğazını kırdığı için ibre yeniden **anlam, çapraz-disiplin sezgisi ve irade** sahibi insana dönmüştür.

Meczup Atölye belirli bir sanat serisini ya da tek tip medya formatını üretmekle sınırlı bir araç değildir. Başlangıçtaki hazır kitaplar, şarkılar ve güfteler Atölye'nin nihai sınırı değil; **sistemi gerçek üretim yükü altında çalıştırarak hataları yakalamak ve Atölye'yi sahada olgunlaştırmak için seçilmiş ilk üretim yakıtıdır**.

### 1.2. `Alak — Asr — İnşirah` Yasası ve `Mîzân` Mührü
1. **`Alak` — Doğru Okuma, Kalemle Hafıza ve Tutunulan Şeyle Ahlaklanma:**
   > *"İnsan her zaman boşlukta tutunma ihtiyacı duyan bir varlıktır ve tutunduğun şeyler ölçüsünde ahlaklanırsın."*
   - Hem insan hem de onu temsil eden yaşayan sistem neye tutunursa onun karakterini (*ahlakını*) alır. Atölye günlük sığ gürültüye, tıklama tuzağına, pohpohlamaya veya *"her şeyi biliyorum"* kibrine (`istağnâ` — yapay zekâda uydurma kesinlik ve halüsinasyon) tutunmaz. Birincil kaynakları **okur (`İkra'`)**, uçucu düşünceyi **kalemle (kanıtlı, sürümlü yerel hafıza kartlarıyla)** zapt eder ve kanıtın yetmediği yerde sınırını açıkça söyler.
2. **`Asr` — Eriyen Ömür Sermayesine Merhamet, Hakikat Eleştirisi ve Sebat:**
   > *"Sermayesi eriyen bu zavallıya merhamet edin."*
   - İnsanın geri gelmeyen tek sermayesi saniye saniye eriyen zamanıdır. Yazılımdaki her gereksiz adım, her bürokratik ekran, her tekrarlı angarya ve doğrulanmamış her gürültü bu sermayeden çalar. Atölye sağlam ilke çekirdeğini korur, gerçek fayda üreten **somut icraya (`salih amel`)** odaklanır, sahibini onaylamak yerine **gerçeği ve hatayı (`hakkı tavsiye`)** hatırlatır ve fikirlerin olgunlaşması için **sebat (`sabrı tavsiye`)** disipliniyle çalışır.
3. **`İnşirah` — Beli Büken Yükü İndirme ve Tamamlama Ritmi:**
   - Çok yönlü zihnin en büyük tehlikesi bilgisizlik değil, biriken fikir ve sorumlulukların beli bükmesidir (`vizr`). Atölye operasyonel yükü sahibin sırtından alır ve aynı anda 20 yarım işin altında ezmek yerine **bir işi tamamlayıp masayı boşaltma ve dinçlikle bir sonrakine koyulma (`fe izâ ferağte fensab`)** ritmini korur.
4. **`Mîzân` — Ölçü ve Kanıt Sorumluluğu:** Doğrulanmamış bilginin ardına düşmeme ve hesapta/tartıda ölçüyü aşmama ilkesi tüm araştırma ve hesap araçlarının denetim mührüdür.

### 1.3. Bağlayıcı Beş Kırmızı Çizgi (Sahibin Bilinçli Kararları Dahil)
1. **Tek Karakter = Meczup (Yeni Karakter Yok, Sanat Kimliği Silinmez):** Meczup'un önüne ya da yanına ikinci bir karakter eklenmez; Hafıza Sarayı'nın tek merkezi ve orkestra şefi bizzat **Meczup**'tur. Meczup'un kendi kimliği (`meczup_self.CHARACTER_BASE`, Başlangıç Hafızası 1 ve 4) ile `workspace_tools.METHODS` içindeki kanal üslubu silinmez; yalnız sanat serisi dışındaki işlere sahne/vokal kuralları zorla yapıştırılmaz.
2. **Sahibin Bilinçli Model ve Özet Kararları Korunur:** *"Pahalı model (`Pro`) yalnız Meczup'un kendi işlerinde çalışır; odalar ve ajanlar ücretsiz katman (`Hydrogen`) ve kota dolunca uygun fiyatlı `Flash` kullanır, kendiliğinden `Pro`'ya çıkmaz"* (`M2c-b`) ve Meczup'un özlü son okuması (`≤120 kelime`) sahibin bilinçli kararlarıdır; kusur sayılmaz ve bozulmaz.
3. **Hazır Veri Paketi Gömmeme, Sıfır APK Şişmesi (`< 0.3 MB`) ve Yerel LLM Bilgisayarı Zorunluluğu Olmaması:** Uygulamanın içine dışarıdan milyonluk hazır veri/ansiklopedi paketi gömülmez (`~42.4 MB` APK boyutu korunur) ve ayrı bir GPU bilgisayarı şart koşulmaz; yerel çalışma zamanı doğrudan MatePad üzerindeki Chaquopy Python 3.12 + SQLite FTS5 motorudur.
4. **Sıfır Geriye Gidiş (Eklemeli Evrim):** Kazanılmış hiçbir çalışan özellik, veri tablosu veya otomatik test (`PR #50` itibarıyla `1547` Python testi + `57` tarayıcı senaryosu + `0.64`/`0.83` göçleri + 3 masaüstü paketi) kırılarak yeniden yazılmaz.
5. **Yalnız Kişisel Atölye (`K15`, `ADR-013`, `ADR-017`):** Kod hedefi yalnızca kişisel Meczup Atölye'dir; sıfır ticari SaaS/abonelik kodu.

---

## 2. Doğrulanmış Kaynak Denetimi (`PR #49 @ 1f2f6e9` ve `PR #50 @ 335583e` Karşılaştırmalı)

14 Aralık itibarıyla `PR #50` (`fix/ilk-bes-duzeltme-20261213 @ 335583e`; `184` Python modülü, `6.884` satır `atolye.py`) üzerinde yapılan çapraz doğrulama sonucunda bulgular üç net gruba ayrılmıştır:

### 2.1. `PR #50` Tarafından Zaten Çözülmüş Olanlar (Yeniden Kodlanmayacak)
- **"Önce eser seç" zorunluluğunun kaldırılması:** `PR #50` **8. madde** (eser belirsizse sormadan çalışma açma, talimattan otomatik ad verme ve tek dokunuşla ad değiştirme — `meczup_routing.NAMED_WHY`) ve **26. madde** (`Paylaş → Meczup Atölye`, `paylasim.py`) ile büyük ölçüde karşılandı.
- **Radar ve gündem model çağrısı patlaması:** `PR #50` **25. madde** (`1b2081d`) ile radar bulgularının 8'li toplu okunması ve radar/gündem turlarına `12` model çağrısı tavanı getirildi (ilk tur `40 → 12` çağrı).

### 2.2. Yol Haritası `A` Bölümüne Eklenecek 5 Kesin Çalışma Zamanı Hatası (+ 1 Cihaz Gözlemi)
`PR #50 @ 335583e` üzerinde hâlen açık olduğu iki bağımsız incelemeyle doğrulanan somut hatalar:

1. **Temiz Kurulumda Yedekten Geri Yükleme Kilitlenmesi ve Yutulan Hata Nedeni (`TabletActivity.java`, `WorkshopService.java`, `backup_archive.py`):**
   - `TabletActivity` ilk açılışta (yalnız `SDK < 33` cihazlarda değil, **bildirim izni verilmiş her Android sürümünde**) sunucuyu kendiliğinden başlatarak boş `files/Meczup/atolye.sqlite3` klasörünü oluşturuyor.
   - Kullanıcı sunucuyu durdurup *"Atölye yedeğini içe aktar"* dediğinde `backup_archive.py:77-78` (`if target.exists(): raise ValueError(...)`) yeni oluşmuş boş veritabanını "mevcut kullanıcı kaydı" sayıp geri yüklemeyi kalıcı olarak reddediyor.
   - `WorkshopService.java:257` ise tüm Python hatalarını yutup yalnızca genel `"import_error"` döndürüyor (yanlış parola, boş alan eksikliği veya mevcut veri nedeni ekranda görünmüyor; `PR #50` 1. madde ruhuyla uyumlu olarak gerçek Türkçe neden gösterilmeli ve hiç kullanıcı kaydı olmayan yeni oluşmuş boş başlangıç veritabanı üzerine yedek açılabilmeli).
2. **Gece Öğrenmesinde SQLite Yazma Kilidi Tutulurken Model Ağ Çağrısı (`gece_ogrenme.py`):**
   - `gece_ogrenme._distill` (`satır 65-83, 165-167`), tek bir `with database() as db:` yazma işlemi içinde ilk `UPDATE` ile WAL yazma kilidini aldıktan sonra 10 adede kadar ardışık dış model HTTP çağrısı yapıyor. Ağ yanıtı `10` saniyelik SQLite bekleme süresini aşarsa aynı saat diliminde çalışan gece yedeği veya telefon isteği `database is locked` hatasına düşebilir. Ağ çağrıları veritabanı yazma kilidinin dışına alınmalıdır.
3. **Kırık `pypdf` PDF Okuma Köprüsü ve `500` Karakter Kaynak Kesmesi (`atelier_hierarchy.py`, `source_research.py`):**
   - `pypdf==6.21.4` ve `project_center.pdf_text_layer()` kurulu olduğu hâlde, Meczup havuzundan ajanlara kaynak metni veren `atelier_hierarchy.extract_pool_source_excerpts` (`satır 719-726`) yalnız `txt/md/srt/vtt/csv/docx` okuyor; havuzdaki `.pdf` dosyalarından ajanlara **`0 bayt`** gidiyor.
   - `source_research.read_source` (`satır 63-68`) açık kaynak PDF baytlarını `pypdf` yerine ham UTF-8 metin gibi çözmeye çalışıyor; `synthesize_trends` (`satır 191`) ise her kaynağın yalnızca ilk **`500` karakterini** modele gönderiyor (`PR #50` 5. maddedeki metin kesme temizliğinden kalan son nokta).
4. **Çok Konulu Yönlendirmede Onaylı Yeni Uzmanın Sabit Listeyle Ezilmesi (`character_engine.py`, `atolye.js`):**
   - Sahip yeni bir alan uzmanını onaylasa bile (`state='accepted'`), çok konulu yönlendirme yolunda `character_engine.py:373-374` (`if resolved_agent not in studio.ROOMS.get(s_room, ()):`) onaylı uzmanı silip odanın sabit ilk ajanına geri yazıyor; önyüzde de `atolye.js:60-63` rolleri açıklama metnini `' Roller: '` dizgesinden bölerek çiziyor.
5. **`"Satılabilir"` Sözcüğünün Her İşi Otomatik A5 PDF E-Kitap Sayması (`dijital_urun.py`):**
   - `dijital_urun.py:25-67` talimatta `'satılabilir'`, `'shopier'` veya `'etsy'` geçtiği anda fiziksel ürün, hizmet veya genel ticaret işi bile olsa otomatik olarak A5 PDF rehber kurallarını (*"tablo, görsel, bağlantı listesi yok; PDF tam metnini yaz"*) Yazı, Tasarı ve Pazarlama odalarına basıyor. Yalnız açık *"dijital ürün / PDF / e-kitap"* bağlamında devreye girmelidir.
- **Cihazda Gözlenecek Not (Yol Haritası 12. Maddeye Ek — `WakeLock`):** Manifestte `WAKE_LOCK` ve kodda kilit yok, ancak `D7` pil iyileştirme muafiyeti zaten isteniyor ve kesinti kanıtı henüz yok. Kanıtsız kilit eklemek yerine **12. madde** (cihazda bakılacaklar) kapsamında tablet ekranı kapalıyken uzun çok-odalı işin kesilip kesilmediği gözlenir; yalnız kesinti görülürse süre sınırlı kilit eklenir. *(Yedeklemedeki `~2x + 8 MB` geçici boş alan gereksinimi de acil hata değildir.)*

### 2.3. Konudan Bağımsız Çalışmayı ve `0 Token` Yerel Hafızayı Sınırlayan 4 Yapısal Boşluk (`C-Ek` Kapsamı)
1. **Sanat Dışı İşlere Zorla `Ses ve Yankı` Kurallarının Yapışması ve Konu Kopuşu Hatası:**
   - `atelier_hierarchy.infer_dna_id` (`satır 281-298`) Kitap veya İz ve Gölge olmayan **her yeni çalışmaya** otomatik olarak `'ses_ve_yanki'` anayasasını (vokal kuralları, fısıltı/neon yasağı, gitar `G01`, amber lamba `K01`) atıyor.
   - `meczup_routing.choose_work` içinde Atölye'de tek bir eser kayıtlıysa (`len(works) == 1`) veya kısa süre önce bir eser konuşulduysa (`conversation_work`), tamamen farklı bir konuda gelen yeni talimat (*ör. "zeytinyağı ihracat maliyetini araştır"*) konu kopuşu denetlenmeden eski sanat eserinin içine bağlanabiliyor.
2. **Geçici FTS5 Tablosu ve Belgelerin İndekslenmemesi (`work_context.py`):**
   - `work_context._fts_scores` (`satır 53-70`) her çağrıda `temp.temp_memory_fts` adında geçici bir tablo kurup yalnız o tek eserin kısa notlarını içine atıp siliyor; `CONCEPTS` sözlüğü sabit 10 medya kelimesinden ibaret. Yüklenen PDF/DOCX belgeleri ve açık kaynak bulguları kalıcı bir `SQLite FTS5` dizinine parçalanarak yazılmıyor.
3. **Tek Eserlik Meslek Hafızası ve Yalnız 2 Odada "Önce Kayıtlarına Bak":**
   - `room_files.py:206` (`YONTEM.md`) öğrenilen dersleri `WHERE work=?` ile tek çalışmaya kilitliyor; `kutuphane.py:26` *"önce kendi kütüphanene bak, varsa yeniden üretme"* ilkesini yalnız `Müzisyen` ve `Kurgu` odalarında çalıştırıyor, diğer 8 odada çalıştırmıyor.
4. **Canlı Araştırmanın Yalnız Türkçe Google News Başlıklarına Bağlı Olması (`character_engine.py:1385`):**
   - Finans masasındaki `FRED/ECB/TCMB EVDS` serileri dışında, odaların açık web araştırması yalnız `news.google.com/rss` Türkçe haber başlıklarını çekiyor; birincil ansiklopedik ve akademik açık veri kapıları (`Wikipedia/Wikidata`, `OpenAlex`, `Crossref`, `arXiv`) bağlı değil.

---

## 3. Yaşayan İş Sınıfları Mimarisi ("Yeni Şablonlar Kurmak" Değil, "Belirginleştikçe Yerleşen Hafıza")

**Temel Tasarım Kararı (14 Aralık Sahip Netleştirmesi):** Finans şablonu, ticaret şablonu, araştırma şablonu diye **yeni sabit şablonlar kurulmaz**; yeni şablonlar icat etmek Atölye'yi yine dar kutulara hapseder. Bunun yerine Atölye **yaşayan iş sınıfları** ile çalışır:

```mermaid
flowchart TD
    G["Yeni Talimat / Fikir / Belge / Veri"] --> K{"Meczup Aidiyet ve Konu Kopuşu Kontrolü (Önce 0-Token FTS5, Belirsizse Model)"}
    K -->|"Ses ve Yankı / İz ve Gölge / Meczup Kitabı veya mevcut bir sınıfa ait"| S1["O Sınıfın Yerleşik Hafızası, Kuralları ve Öğrenilmiş Planı Uygulanır"]
    K -->|"Mevcut sınıflardan bağımsız yeni konu"| S2["Zorlama Sanat/Sahne Kalıbı Olmadan ('Serbest') Bağımsız Çalışma Açılır"]
    S2 --> S3["İşin Kendi Amacı, Yüklenen Hazır Verileri ve Konuşulan Kuralları Kendi Kimliğini Oluşturur; Uygun Adla Diğer İşlerin Yanına Konur"]
    S3 --> S4{"Aynı Eksende İşler / Ortak Kurallar Belirginleşti mi? (2-3 İlişkili İş veya Sahip Kararı)"}
    S4 -->|"Henüz tekil çalışma"| S5["Zorlama Kategori Uydurulmaz; Kendi Rafında Olgunlaşır"]
    S4 -->|"Sınıf belirginleşti"| S6["Kendi İş Sınıfı / Serisi Altına Yerleşir (Tek Dokunuşla Geri Al / Değiştir); Kavramları FTS5'e Yazılır"]
    S6 --> S1
```

### 3.1. İşleyişin 4 Somut Kuralı
1. **Mevcut 3 Yerleşik Alanın Tanınması:** Gelen iş `Ses ve Yankı`, `İz ve Gölge` veya `Meczup Kitabı` alanlarından birine aitse Meczup bunu (eser adı, seri bağı, kavram eşleşmesi veya kendi planlamasıyla) anlar ve doğrudan o alanın hafızasını/kurallarını uygular.
2. **Konu Kopuşunu Algılama ve Sanat Kalıbı Sızdırmama:** Gelen iş bu üç alana (veya az önce konuşulan esere) ait değilse:
   - `choose_work` yalnız *"tek eser var"* veya *"5 dakika önce Eşik konuşuldu"* diye alakasız konuyu eski esere yamamaz; konu kopuşunu fark edip yeni bağımsız çalışma açar.
   - `infer_dna_id` bu yeni çalışmaya `'ses_ve_yanki'` atamaz; çalışma **`'genel'` (sahne/vokal dayatmasız, şablonsuz)** başlar. `workspace_tools.METHODS` içindeki `Ressam` / `Görsel Yönetmen` kanal üslubu Meczup Sanat işlerinde korunur, sanat dışı işlerde engelleyici kural olarak dayatılmaz.
3. **Kendi Yapısıyla Doğma:** Bağımsız açılan iş; kendi amacını, sahibin verdiği hazır verileri/PDF'leri, konuşmada konan kuralları ve Meczup'un verdiği temiz adı (`PR #50` madde 8, tek dokunuşla değiştirilebilir) taşıyarak diğer çalışmaların yanına konur.
4. **"Belirginleşince Sınıflandırma" (Erken Etiketleme Yasağı + Tek Dokunuşla Geri Alma):**
   - İlk cümlede neye evrileceği henüz belli olmayan her fikre zorla yeni üst kategori uydurulmaz.
   - Aynı alanda 2–3 ilişkili çalışma veya tekrarlayan ortak kurallar biriktiğinde (ya da sahip sınıf adını söylediğinde) Meczup bunları ortak bir **iş sınıfı / seri (`series`)** altında toplar, sohbette/Bugün'de tek satırla bildirir ve **tek dokunuşla Geri al / Değiştir** imkânı sunar.
   - Bir sınıf belirginleştiğinde o sınıfın anahtar kavramları ve kuralları yerel `SQLite FTS5` dizinine yazılır; böylece sonraki benzer işlerin hangi sınıfa girdiği **model çağırmadan (`0 token`)** yerelde görülür.

---

## 4. `0 Token` Yerel Veri Kaynağı: Kalıcı `SQLite FTS5` + Açık Veri Kapıları + Yapay Zekâ İhtiyacını Azaltma

### 4.1. "1,5–2 Milyon Kart" İfadesinin Gerçek Anlamı (Kapasite vs. Veri Kaynağı Netleştirmesi)
- **Dışarıdan gömülen hazır milyonluk paket yoktur:** Uygulamanın içine baştan milyonlarca sayfalık hazır veri seti yüklenmez; APK boyutu `~42.4 MB` (`< +0.3 MB` saf Python kodu) olarak kalır.
- **Kapasite hesabı:** `10.000` damıtılmış bilgi kartı `SQLite + FTS5` içinde yaklaşık `~10 MB` yer tutar (`1 GB` alanda teknik olarak `1,5–2 milyon` kart saklanabilir). Yani bu rakam hazır yüklenecek veri adedi değil, tabletin şişmeden yıllarca büyüyebilecek yerel hafıza kapasitesidir.

### 4.2. Yerel Veri Kaynağı Nereden Beslenir? (`0 Token / 0 $` Dört Kanal)
`SQLite FTS5` tek başına yoktan bilgi uydurmaz; çalıştıkça **4 gerçek kaynaktan** beslenerek sahibin kişisel yerel veri kaynağına dönüşür:
1. **Sahibin Yüklediği Belgeler ve Notlar (`0 Token`):** PDF kitaplar/makaleler/raporlar (`pypdf` ile sayfa/bölüm parçalarına ayrılarak), Word (`DOCX`) belgeleri, tablolar ve çalışma notları.
2. **Anahtarsız ve Ücretsiz Birincil Açık Veri Kapıları (`0 Token / 0 $` Doğrudan Python HTTPS Çekimi):**
   - **`Wikipedia` ve `Wikidata` (TR + EN resmî REST API):** Konunun ansiklopedik tanımını, özetini ve **üst kategori ağacını** model çağırmadan çeker *(konunun hangi genel kategoriye girdiğini `0 token` ile sınıflandırmaya doğrudan yardımcı olur)*.
   - **`OpenAlex` + `Crossref` + `arXiv` (Google Scholar'ın açık ve resmî karşılığı):** Google Scholar'ın ücretsiz resmî API'si olmadığı ve otomatik çekimleri CAPTCHA ile engellediği için, **250+ milyon** hakemli akademik yayını, yazar/yıl/atıf sayısını, makale özetini ve açık erişimli PDF bağlantısını anahtarsız/ücretsiz JSON/XML olarak veren bu üç resmî açık kapı kullanılır.
   - **Ekonomi / Finans (`FRED`, `ECB`, `TCMB EVDS`) ve Gündem RSS:** Kodda zaten kurulu olan finans serileri ve puanlı gündem taramaları aynı yerel bilgi kasasına bağlanır.
3. **Sahibin Kararları ve Düzeltmeleri (`edit_diffs` + `memory_decisions`):** Sahibin koyduğu her kural ve teslim üzerinde yaptığı her düzeltme en yüksek öncelikli yerel kayıt olarak işlenir.
4. **"Derleyici" Olarak Yapay Zekâ Çıktıları:** Bir konu için Gemini çağrıldığında dönen doğrulanmış sentez ve çıkarılan yöntem kuralları yerel `FTS5` kasasına kaydedilir; aynı bilgi için ikinci kez token harcanmaz.

### 4.3. 10 Odada "Önce Kendi Kasana Bak" ve Yapay Zekâ İhtiyacını Azaltma (`M2c` Genişletmesi)
1. **Kalıcı `SQLite FTS5` Dizini:** `work_context.py` içindeki her çağrıda silinen `temp.temp_memory_fts` yerine; belge parçalarını (`document_chunks`), açık veri kartlarını (`knowledge_cards`), iş sınıfı kavramlarını ve onaylı kararları kapsayan **kalıcı `FTS5` (`BM25`) dizini** kurulur.
2. **Eserler-Arası Mesleki Hafıza ve 10 Odada Yerel Öncelik:** `room_files.py:206` içindeki tek eser kilidi (`WHERE work=?`) özel eser metnini sızdırmadan genel yöntem dersleri için kaldırılır; `kutuphane.py` *"önce kendi kayıtlarına bak"* adımı 2 odadan **10 odanın tamamına** yayılır.
3. **Modele Gönderilen Token'ın Küçültülmesi:** Modele gitmek gerektiğinde tüm dosya yığını yerine `FTS5`'in bulduğu **en alakalı birkaç küçük kanıt parçası** gönderilir.

### 4.4. Dürüst Fiziksel Sınır Tablosu: Yapay Zekâ Olmadan (`0 Token`) Ne Yapabilir, Ne Yapamaz?
`Python 3.12 + SQLite FTS5` çok güçlü bir **hafıza, arama, hesap ve kural motorudur**, ancak doğaçlama cümle dokuyan bir **nöral dil modeli (LLM) değildir**. Yanlış beklenti oluşmaması için dört temel işlevdeki gerçek sınır şöyledir:

| İşlev | Yapay Zekâ Olmadan (`0 Token` Yerel Kip) Yapabildiği | Dil Modeline (Ücretsiz Gemini / Pro / PC'de Yerel Ollama) İhtiyaç Duyduğu Kısım |
| :--- | :--- | :--- |
| **1. Cevap Verme** | **Tam çalışır:** İçeri çekilmiş `Wikipedia / OpenAlex / TCMB` kartlarından, yüklenen PDF/Word belgelerinden ve geçmiş kararlardan ilgili kanıtları milisaniyede bulup düzenli Türkçe özet kartı olarak yanıtlar. | Daha önce yerel kasaya hiç girmemiş bir konuda internet de kapalıysa cevap üretemez. |
| **2. İş Yapma** | **Tam çalışır:** Öğrenilmiş iş planını kurma (`M2c`), açık kapılardan yeni veri çekme, birim maliyet/bütçe/finans hesabı, PDF/DOCX işleme, ses/altyazı/2.5D video paketleme, hak kapısı ve öğrenilmiş kontrol listesi (`YONTEM.md`) denetimlerini modelsiz yürütür. | Sıfırdan yaratıcı metin, şiir, senaryo veya yeni kod/strateji yazımı gerektiren adımlar. |
| **3. Yorum / Değerlendirme** | **Kurala ve sayıya dayalı hüküm verir:** *"Marj %16 çıktı; senin '%25 altı girilmez' kuralına göre riskli"*, *"Çekilen 5 akademik kaynağın 4'ü doğruluyor, 1'i çelişiyor"*, *"Metin 8 dize sınırını aşıyor"* gibi ölçülü değerlendirmeleri yapar. | Daha önce kurala bağlanmamış bir konuda sıfırdan özgün edebi, felsefi veya çok değişkenli soyut stratejik yorum üretmek. |
| **4. Sohbet Etme** | **Görev ve arşiv diyaloğu yürütür:** *"Şu işi şu sınıfta başlattım, kasada 3 kaynak buldum, şu kurala takıldı, onaylıyor musun?"* düzeyinde net iş diyaloğu kurar. | Karşında insan varmış gibi her cümlenin ince imasını anlayan, doğaçlama yeni cümleler kuran akıcı serbest muhabbet. |

> **Gerçekçi Hedef:** Bilgi kartları, iş sınıfları ve öğrenilmiş kurallar biriktikçe Atölye; veri çekme, hatırlama, sınıflandırma, hesaplama, rutin planlama ve denetim yükünün **~%70–80'ini `0 token` (yapay zekâsız)** üstlenir; kalan **~%20–30'luk** özgün yazım, soyut yorum ve serbest sohbette ise dil modelini hazır kanıt paketiyle çok düşük token harcayarak (çoğunlukla ücretsiz kota içinde) kullanır.

---

## 5. `Alak — Asr — İnşirah` İlkelerinin Doğrudan Ölçülebilir Kod Kuralları (`0 Token`)

Soyut ve ağırlığı belirsiz matematiksel katsayılar yerine, her üç ilke doğrudan veritabanı alanlarıyla çalışan **ölçülebilir, deterministik yerel kurallara** dönüştürülmüştür:

1. **`Alak` Kuralı (Kaynak Dayanağı ve `"Doğrulanmalı"` Etiketi):**
   - Her bilgi kartı `source_kind` (`resmi_veri` / `akademik` / `sahip_belgesi` / `ansiklopedik` / `haber_gundem`) ve `source_ref` (URL veya yerel dosya/sayfa) taşır.
   - Kaynak bağlantısı veya yerel belge dayanağı olmayan hiçbir iddia kesin bilgi olarak kaydedilmez; otomatik olarak **`"doğrulanmalı"`** etiketi alır ve ajan istemine kesin hüküm gibi verilmez.
   - Çelişkide birincil kaynaklar (`sahip_karari`, `resmi_veri`, `akademik`) ikincil haber başlıklarının üstünde tutulur.
2. **`Asr` Kuralı (Kalıcı `FTS5`, Son Geçerlilik Tarihi ve Sahip Kota Payı):**
   - Geçici FTS tablosu kaldırılıp kalıcı `SQLite FTS5` (`BM25`) dizinine geçilir.
   - Zamana duyarlı bilgi kartlarına (mevzuat, tarife, fiyat, gündem) **`fresh_until` (son geçerlilik tarihi)** yazılır: temel ilkeler ve eser kararları süresizdir; mevzuat/tarife kartları süre dolunca `"yeniden doğrulanmalı"` uyarısı alır; kanıtlı ilkeye dönüşmeyen günlük gündem kartları `14` gün sonra aktif bağlamdan soğuk arşive çekilir.
   - **Sahip Kota Koruması:** `PR #50` madde 25'teki tur başı `12` çağrı tavanıyla birlikte, arka plan tarama/öğrenme işleri günlük ücretsiz model kotasının en çok belirlenen arka plan payını kullanabilir; sahibin gündüz canlı sohbet ve işleri için ücretsiz kota payı dokunulmaz rezerv olarak korunur.
3. **`İnşirah` Kuralı (Yarım İş Eşiği ve Yerel Adıma Mezuniyet):**
   - Açık/duran/onay bekleyen yarım iş sayısı belirlenen eşiği (ör. `5` açık iş) geçtiğinde arka plan radarı yeni yan iş önermek yerine mevcut yarım işlerin tamamlanmasını öne alır.
   - `M2c` (`model_learning.py`) öğrenme inişi genişletilerek doğrulanan tekrarlı kontroller ve yapısal özetler `0 token` yerel kural/şablon adımına mezun edilir.

---

## 6. Yol Haritasıyla Tam Uyumlu Uygulama Sırası (`A-Ek` → `C-Ek` → `D`)

Belgedeki işler, [2026-12-13 tek yol haritasını](../KARAR_GUNLUGU.md) bozmadan ve risk düzeyine göre **üç net dilime** ayrılmıştır:

| Dilim | Yol Haritası Yeri | Kapsam ve Kabul Ölçütü |
| :--- | :--- | :--- |
| **Dilim 1 · `A-Ek`**<br>*(Kurulum öncesi acil düzeltmeler)* | **A Bölümü ekleri** (`PR #50` dalı üzerinde, her biri ayrı küçük commit + birim testi) | 1) Temiz kurulumda (bildirim izni verilmiş tüm Android sürümleri dahil) boş başlangıç veritabanı yüzünden yedek geri yüklemenin kilitlenmesini çöz ve `WorkshopService` gerçek hata nedenini Türkçe göster.<br>2) `gece_ogrenme._distill` model ağ çağrılarını SQLite yazma kilidinin dışına al.<br>3) `extract_pool_source_excerpts` ve `source_research.read_source` içine `pypdf` PDF okumasını bağla; `synthesize_trends` `500` karakter kesmesini kaldır.<br>4) `character_engine.py:373` çok konulu yolda onaylı yeni uzmanın ezilmesini düzelt.<br>5) `dijital_urun.py` `"satılabilir"` tetikleyicisini yalnız açık dijital/PDF ürün bağlamına daralt.<br>*Not:* Ekran kapalıyken uzun iş kesintisi (`WakeLock`) **12. madde** cihaz kontrol listesine eklenir. |
| **Dilim 2 · `C-Ek`**<br>*(Orta boy yerel hafıza ve açık veri genişletmesi)* | **C Bölümü sonrası / orta boy paket** (sıfır şema yıkımı, mevcut tüm testler yeşil kalarak) | 1) **Yaşayan iş sınıfları ve konu kopuşu koruması:** Sanat dışı yeni işlere `'ses_ve_yanki'` yapışmasını kaldır (`'genel'` serbest başlangıç), `choose_work` tek-eser/son-konuşma yapışmasını konu kopuşu kontrolüyle düzelt, belirginleşen iş sınıflarını geri alınabilir `series` hafızasına bağla.<br>2) **Kalıcı `SQLite FTS5` yerel bilgi kasası:** PDF/DOCX parçalarını, bilgi kartlarını ve sınıf kavramlarını kalıcı `FTS5` dizinine al (`temp_memory_fts` yerine).<br>3) **10 odada "önce kendi kasana bak" ve eserler-arası `YONTEM.md`:** `kutuphane.py` yerel arama önceliğini 10 odaya yay, genel yöntem derslerini eserler arası taşınabilir yap.<br>4) **`0 Token` açık veri kapıları ve ölçülebilir `Alak/Asr/İnşirah`:** İlk aşamada `Wikipedia/Wikidata (TR/EN)`, `OpenAlex`, `Crossref` ve `arXiv` kapılarını bağla; `"doğrulanmalı"` etiketi, `fresh_until` geçerlilik tarihi, sahip kota rezervi ve yarım iş eşiğini devreye al. |
| **Dilim 3 · `D` Bölümü**<br>*(İleri aşama / yüksek riskli teknik borç — şimdi dokunulmaz)* | **D Bölümü (İleriye)** — canlı cihaz verisi ve ana sürüm oturduktan sonra ayrı analizle | 1) `328` tablo ve `4` kuşak iş motorunun kademeli konsolidasyonu ve `atolye.py` (`6.884` satır) rota bölünmesi *(canlı veri göçü riski nedeniyle kurulum öncesi dokunulmaz)*.<br>2) **Güvenli Hesaplama Aracı:** Chaquopy içinde rastgele Python kodu çalıştıran genel `exec()` kum havuzu güvenlik riski yüksek olduğu için **reddedilmiştir**; ileride yalnızca `exec`/`import`/dosya erişimi olmayan saf `ast` tabanlı deterministik aritmetik/finans/birim-maliyet ifade hesaplayıcısı olarak ele alınır.<br>3) Kodsuz dinamik kayıt defteri ve yeni MCP dış eylem şemaları (hangi araç ve hangi onay akışı olduğu ayrı GEL ile netleştirildikten sonra). |

---

## 7. Çakışma Çözümü, Kayıt ve Doğrulama Durumu

- **Üretim Kodu Durumu:** Bu belgeyle **`tablet/`, `scripts/` veya CI dosyalarında hiçbir değişiklik yapılmamıştır** (`Öneri / Plan`).
- **ADR Numarası Hizalaması:** Hazırlık dalında (`chore/depo-duzeni-20261212`) ve `PR #50`'de `ADR-026` (*Depo düzeni*) ile `ADR-027` (*13 Aralık tek yol haritası*) kullanıldığı için, bu mimari yön kaydı çakışmasız biçimde **`ADR-028`** olarak numaralandırılmıştır.
- **Dal ve PR:** `docs/GEL-027-hafiza-sarayi-evrensel-mimari` → [Taslak PR #51](https://github.com/meczupsanat/meczup-atolye/pull/51). `PR #50` ana geliştirme hattıyla birleştirilirken yalnız belge dosyaları (`KURULUS_FELSEFESI.md` §9, `KARAR_GUNLUGU.md` `ADR-028`, `GEL-027`, `gelistirmeler/README.md`, `TICARI_URUN_ETKI_GUNLUGU.md`) taşınır.
- **Otomatik Kontroller:** `python3 scripts/check_project_memory.py` → **PASS**; `python3 scripts/check_personal_coverage.py` → **PASS**.

---

## 8. Adım Adım Karar Evrimi — Buraya Nasıl Geldik? (`v1` → Çapraz Denetim → Sahip Netleştirmesi → `v2`)

Git geçmişini (`git log -p`) ayrıca açmadan yalnızca bu belgeyi okuyan bir geliştirici veya dil modelinin tartışma sürecini adım adım izleyebilmesi için evrim izi aşağıda korunmuştur *(ilk tam metin ayrıca aynı daldaki `9bea8d5` commit'inde kayıtlıdır)*:

| Aşama | Kaynak / Commit | Ne Önerildi / Ne Tespit Edildi? | Nasıl Evrildi? (`v2` Kararı) |
| :--- | :--- | :--- | :--- |
| **1. İlk Kaynak Denetimi ve Mimari Taslak (`v1`)** | 13 Aralık 2026 · `PR #51 @ 9bea8d5` (`PR #49 @ 1f2f6e9` tabanı üzerinde) | `178` modül / `328` tablo tarandı: Faz 0 altında 4 çalışma zamanı kusuru, 6 yapısal sınır, 5 evrensel icra aracı, `1,5–2 milyon` kartlık SQLite kapasite hesabı ve katsayılı `Alak / Asr / İnşirah` matematiksel formülleri (`ADR-026` adıyla ve `Dİ-2` Eşik Bölüm 2 kabul sırasına bağlı olarak) yazıldı. | İlk teknik bulgular ve `Kuruluş Felsefesi §9` korundu; ancak `PR #50` ile çakışan takvim/numara ve ölçülemeyen soyut kısımlar 2. ve 3. aşamada ayıklandı. |
| **2. Bağımsız Çoklu Model Denetimi (`PR #50` Karşılaştırması)** | 14 Aralık 2026 · Claude değerlendirmesi (`PR #50 @ 335583e` ile çapraz kontrol) | (a) 5 somut çalışma zamanı hatası doğrulandı (yedek kilidinin bildirim izni verilmiş tüm Android sürümlerini etkilediği eklendi; `WakeLock` için kanıtsız kod yerine 12. madde cihaz gözlemi önerildi).<br>(b) `ADR-026` numara çakışması, `ADR-027` ile kalkmış `Dİ-2` / Eşik bağı ve `PR #50` madde 8/25/26 ile zaten çözülen maddeler yakalandı.<br>(c) Sahibin bilinçli kararlarının (*"Pro yalnız Meczup'ta"*, sanat kimliği) kusur sayılmaması, soyut katsayıların ölçülebilir kurallara indirilmesi, `328` tablo göçü ve Chaquopy `exec` kum havuzu riskinin ayrılması istendi. | `ADR-028` numarasına geçildi, `Dİ-2` bağı kaldırıldı, `PR #50`'de çözülenler düşüldü, bilinçli sahip kararları kırmızı çizgi olarak korundu, `exec` kum havuzu reddedildi (`ast` hesaplayıcısı ve şema konsolidasyonu `D` dilimine alındı), formüller deterministik veritabanı kurallarına çevrildi (`§5–§6`). |
| **3. Sahip ile Mimari Netleştirme (`v2`)** | 14 Aralık 2026 · Sahip + Gemini oturumu | (a) *"Yeni alanlar için yeni şablonlar mı kuracağız?"* sorusuyla sabit şablon yaklaşımı sorgulandı.<br>(b) *"1–2 milyon veri vereceğiz"* ifadesinin yanlış anlaşılma riski ve `SQLite FTS5` + `Wikipedia / akademik kaynaklardan 0 token veri çekme` mekanizmasının gerçekte nasıl çalışacağı netleştirildi.<br>(c) *"Biriken bilgiyle Atölye yapay zekâ olmadan da cevap, iş, yorum ve sohbet yapabilir mi?"* sorusuyla fiziksel sınır çizildi. | (a) Sabit şablonlar reddedildi; mevcut 3 alana ait olmayan işlerin konu kopuşu algılanarak şablonsuz açılması ve **yalnız belirginleştiğinde** kendi sınıf/seri hafızasına yerleşmesi yazıldı (`§3`).<br>(b) Hazır milyonluk veri paketi olmadığı netleştirildi; kalıcı `FTS5` + `Wikipedia/Wikidata`, `OpenAlex`, `Crossref`, `arXiv` (`0 token / 0 $`) besleme akışı tanımlandı (`§4.1–4.3`).<br>(c) Modelsiz (`0 token`) çalışan Hafıza/Kural motoru (`~%70–80` operasyonel yük) ile dil modeli gerektiren özgün sentez/doğaçlama sohbet sınırı dürüst tablo olarak eklendi (`§4.4`). |

