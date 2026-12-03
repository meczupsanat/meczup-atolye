# Meczup Atölye — Son hal tanımı (tek kurulum hedefi)

**Tarih:** 3 Aralık 2026 · **Durum:** Kullanıcıyla kararlaştırıldı, uygulanacak · **Temel:** `feature/GEL-025-yasayan-otomasyon-085` (`0.85-test.1`)

> Bu belge "geliştirmeler ne zaman biter?" sorusunun cevabıdır. Aşağıdaki liste kapanınca **tek imzalı kurulum + tek toplu kabul oturumu** yapılır, çıkan sorunlar düzeltilir, sonra `main`e birleştirilir. Ara APK, ara kurulum yok (K16). Listeye yeni madde ancak kullanıcı kararıyla eklenir; diğer fikirler "Sonraki tur" bölümüne yazılır.

## 0. Gerçek durum (3 Aralık 2026)
- **Cihazda kurulu:** `0.83` (tam test numarası cihazda doğrulanacak; kayıtlar "imzalanmadı" diyordu, kullanıcı kurulu olduğunu bildirdi).
- **`main`:** `0.64` — kullanıcının bilinçli tercihi: geliştirmeler bitince birleştirilecek.
- **En güncel kod:** `0.85-test.1` + S13/S3/S4/S5/S6/S23/S24 (PR #49), 684 Python testinden 683'ü geçiyor (önceki ölçüm: 674/673) (kalan 1 test yalnız `tzdata` paketi olmayan ortamda düşüyor; uygulama paketi `tzdata` taşıyor); 25/25 tarayıcı senaryosu.
- **0.83 → 0.85 veri yapısı:** `0.83-test.4` ile oluşturulan veritabanı `0.85` ile yükseltildi; 210 tablonun tamamı ve tüm sütunlar yeni kurulumla aynı. Gerçek veriyle deneme kurulum öncesi yedekle yapılacak.
- **Atölye'de henüz gerçek üretim yapılmadı;** denemeler yapıldı.

## 1. İlke: Her şey otomatik, gerekçeli olan manuel
Bir iş ancak şu durumlarda kullanıcıya kalır: para harcar, geri alınamaz, kamuya açık risk taşır, sanatsal/hukuki karar gerektirir ya da teknik olarak otomatik yapılamaz. Diğer her şey Atölye tarafından yürütülür. Manuel kalan her adımın gerekçesi arayüzde tek satırla görünür.

## 2. Zaten kodda olan, kabulde doğrulanacak
K1–K17 kararlarının tamamı (`docs/gelistirmeler/GEL-025-yasayan-otomasyon-085.md`): Ben ↔ Meczup ↔ Oda ↔ Ajan hiyerarşisi, K4 üç katman, K13 mühürlü kitap kalkanı, K14 ev dışından telefon, K17 kalıcı bağlantılar, Tasarı/Kurgu radarı (20 dk) ve diğer odalarda 1/3/5 saat periyodik tarama, özel günler ve gündem, çoklu sosyal hesap, 2.5D video stüdyosu (tablette WebM), Rues orkestrası (3 kademe model, bağımsız JSON denetçi, ≤120 kelimelik sınırlı Danışman, %99 fren).

## 3. Eklenecek / düzeltilecek (son hal maddeleri)

| # | Madde | Karar |
| --- | --- | --- |
| S1 | **Güven sistemi** | Birim: içerik türü × platform (ör. "X · gündem yorumu", "tüm platformlar · özel gün"). Belli sayıda düzeltmesiz onaydan sonra Atölye "güvenmek ister misin?" diye önerir; kullanıcı açar, istediği an geri çeker. Olumsuz tepki alan türde onay **kendiliğinden geri gelir**. |
| S2 | **Her zaman onay listesi** | Güven verilse bile: para harcayan her iş (reklam, ücretli üretim, bütçe aşımı), ana eser yayını, mühürlü kitap, gerçek kişiyi adıyla anan/eleştiren paylaşım, başka eser/telifli malzeme, acı gündem (afet, ölüm, anma), doğrudan siyasi/dinî tavır, mesaj/e-posta/sponsor yazışması, hesap ayarı/silme, takipçiye söz veya fiyat. |
| S3 | **Model düzeni** | Ana araç Gemini. Meczup = Pro; odalar/ajanlar = Flash/Flash-Lite. Pro yalnız kullanıcı seçimi ya da Meczup izniyle. Claude, OpenAI, yerel Ollama seçilebilir alternatif. |
| S4 | **Bütçe** | Google AI Pro'nun aylık 10 $ Cloud kredisi esas. Aylık tavan 10 $, %80'de uyarı; aşım yalnız tek seferlik kullanıcı onayıyla. `gemini-3.1-pro-preview` ücretsiz katmanda yok; faturalı (krediyle) proje ayarı kabul listesinde. |
| S5 | **Hafıza (4 katman)** | Kararlar (yalnız onayla; eskisi silinmez, "geçersiz" işaretlenir) · Dersler (düzeltmeler → ders → beceri önerisi) · Eser hafızası · Gündem (süreli). Her iş başlamadan ilgili karar/ders **yerel FTS aramasıyla, 0 token** çağrılır; çelişkide iş başlamadan uyarı. Haftalık hafıza özeti Flash-Lite ile. 21 Kasım incelemesindeki F-02 (çoklu bağlam yolu) ve F-03 (eski kararı bulamama) bu maddede kapatılır. |
| S6 | **Başlangıç hafızası** | Başka sohbetlerde verilen Eşik/kanal kararları (kredi bloğu, TR+EN altyazı, yapay zekâ beyanı, 14 bölüm bitmeden yayın yok, karakter görünüşü, ses hedefi, kapanış kartı biçimi) kullanıcı onayıyla ilk açılışta onaylı karar olarak yüklenir. **Her karar kapsamıyla yüklenir** (kanal geneli / Ses ve Yankı / tek eser / kitap / İz ve Gölge); bir eserin kararı başka esere, odaya veya projeye taşınmaz. Kanal geneli kararlar yalnız yayın, altyazı ve kredi işlerinde çağrılır. Her karar tek dokunuşla geri alınabilir. Kitap taslakları ve notlar **yalnız cihazdaki Atölye'ye** alınır, GitHub'a girmez. |
| S7 | **Yedek** | Hedef seçilebilir: Google Drive / bilgisayar / tablet içi. Varsayılan: her gece şifreli, son 14 gün + her ayın ilk yedeği; değişmeyen medya bir kez yüklenir; yalnız Wi-Fi ve şarjdayken. Tablet içi seçenek cihaz kaybına karşı korumadığı için uyarıyla gösterilir. Parola ayrıca saklanmalı. |
| S8 | **MP4** | Önce tablette MP4 kaydı cihazda sınanır (kod zaten MP4 deniyor, olmazsa WebM). Olmazsa bilgisayar **MP4 istasyonu** olur: tablet işi uzak bağlantıyla (Tailscale) gönderir, bilgisayar açıkken işler, kapalıyken iş kuyrukta bekler. Mac ve Windows. Flow klipleri Atölye'ye verilebilir. |
| S9 | **Telefon** | Onay, talimat ve yalnız Meczup ile sohbet. |
| S10 | **Finans** | Günlük özet rapor; sohbetle strateji, gündem bazlı yorum, sebep-sonuç anlatımı, temel ve teknik analiz, öngörü ve öneri. **Al-sat yok.** Her öngörü ve öneri tarihli kaydedilir, gerçekleşenle karşılaştırılır; isabet karnesi zaman içinde "otomatik al-sat için yeterli mi?" kararının kanıtı olur. Ücretsiz veri kaynakları. |
| S11 | **Dublaj** | Proje başına seçilebilir ayar. Varsayılan: İz ve Gölge açık; Eşik ve Ses ve Yankı kapalı. |
| S12 | **Tasarım** | Mevcut tasarım kullanıcıya göre ~%85 iyi; korunacak çekirdek: ortada Meczup, çevresinde 10 oda haritası ve marka renkleri. 3 Aralık ekran incelemesi (1280×800, boş veriyle): (a) sohbet alanı boşken ekranın ~üçte birini kaplıyor, boşken daralsın; (b) sohbet altındaki "Talimatı başlat / Meczup yönetsin / Çok odalı plan / Talimata çevir" düğmeleri kaldırılsın, niyeti Meczup kendisi anlasın, yalnız "Dosya ekle" ve "Gönder" kalsın; (c) üst durum çubuğu **aktif çalışanları** gösterir (kullanıcı tasarımı); etiket bunu açıkça söylesin: "2 oda · 3 ajan · 1 iş çalışıyor", hiçbir şey yürümüyorsa "Sakin · 10 oda hazır"; "Yerel Kip" yerine anlaşılır model durumu; (d) oda düğümlerinde canlı durum rozeti (yürüyen iş, bekleyen onay); (e) Bugün paneli boşken dört "0" yerine Meczup'un günlük özeti; (f) Eserler listesi kart olarak (tür, durum, sıradaki adım, küçük görsel); (g) sol ▤ simgesi "Bugün" olduğu anlaşılacak biçimde; (h) telefon eşleştirmesi kod yazmak yerine öncelikle QR; (i) en az 48 dp dokunma alanı ve küçük gri metinlerde kontrast. Dolu veriyle ekranlar kabul sihirbazında ayrıca incelenir. |
| S13 | **Güvenli kurulum** | 0.83'ten son hale veri geçişi CI'da gerçek veri benzeri örnekle test edilir; kurulum öncesi şifreli yedek zorunlu. |
| S15 | **Three.js 3B mekân** | Ortak web katmanında (WebGL) kodlanır; tablette gerçek zamanlı oynatma + mevcut WebM kayıt yolu, bilgisayarda MP4. Kütüphane uygulamaya gömülü (çevrimdışı). Tablet performansı kabul oturumunda ölçülür; yetersizse 3B yalnız bilgisayarda açılır, tablette 2.5D kalır. Yumurta stili görsel kullanılmaz; yalnız Meczup'un özgün varlıkları. |
| S16 | **Uygulama içi kabul sihirbazı** | Kurulumdan sonra Atölye kullanıcıyı K1–K17 + S1–S24 kabul listesinde adım adım yürütür ("şuna bas → bunu gördün mü? Evet/Hayır/Not"), cihaz/sürüm/zaman bilgisini kendisi ekler, sonucu rapora ve onaylı GitHub hata taslaklarına çevirir. Yarım kalan oturum kaldığı yerden sürer. |
| S17 | **Gerçek iş = gerçek test** | Kabul oturumunda Eşik Bölüm 2 (O Tek Virane) Atölye'de baştan sona hazırlanır; sentetik testlerin bulamadığı sürtünmeler kayda geçer. |
| S18 | **Oda karnesi** | Her oda/ajan için onay oranı, düzeltme sayısı, süre ve maliyet; S1 güven önerisi ve S10 finans isabet karnesi aynı ölçüm altyapısını kullanır. |
| S19 | **Sesle talimat** | Telefonda ve tablette Android'in yerel ses tanımasıyla Meczup'a konuşarak talimat; ücretsiz, metin olarak onaya düşer. |
| S20 | **Çökme ve hata kaydı** | Hata, ekran, sürüm ve son adımlar otomatik kaydedilir (özel içerik hariç); kabul sihirbazı ve hata taslaklarına bağlanır. |
| S21 | **Kapsam freni** | Meczup ve odaların yeni özellik önerileri doğrudan "Sonraki tur" kutusuna düşer; son hal listesi yalnız kullanıcı kararıyla değişir. |
| S22 | **GitHub düzeni** | Zincirleme 30 açık PR tek zincirde toplanır; `main`de zaten olan eski PR'lar (#2–#9) ve üst sürüme dahil olan ara PR'lar kullanıcı onayıyla kapatılır, dallar `archive/` altına alınır; eski devir belgeleri (`DURUM_RAPORU`, `KARARLAR`, `CODEX_DEVIR`, `GUNCEL_DURUM_064`) arşive taşınır. Kod kaybı olmaz: her şey en uç dalda ve arşivde kalır. |
| S23 | **Tek karar kavramı** | Eser hafızasındaki eski "Karar" notları **otomatik** olarak aynı erişimle (o eser) kapsamlı karara taşınır; başlık ve kaçınılacak ifadeler yerelde (0 token) çıkarılır; eski not silinmez, "taşındı" işaretlenir. Yalnız kapsamı çıkarılamayan not (eser/oda yok) sahibe sorulur. Oda sohbetindeki "Karar olarak kaydet" tek dokunuşla kapsamlı karar kaydeder (dokunuş onaydır); sonra "Düzelt" ya da "Geri al". Atölye'de tek karar kavramı kalır. *(3 Aralık kullanıcı kararı: öneri yerine otomatik.)* |
| S24 | **Seri bağı (otomatik)** | Kapsamlı kararın doğru esere ulaşması eser profilindeki üst eser/seri bağına dayanır. Bağı boş olan ve adı onaylı bir seri kararında geçen eser (ör. #6'daki Eşik, Tecrit…) **kendiliğinden** o seriye bağlanır; tek dokunuşla kaldırılır ve bir daha kendiliğinden bağlanmaz. Yalnız belirsiz eşleşme (birden çok seri ya da "Final" gibi genel ad) sahibe sorulur. Bağsız eser Hafıza panelinde "seri kararları bu esere ulaşmıyor" uyarısıyla görünür. *(3 Aralık kullanıcı kararı: Ses ve Yankı playlistin adı; Eşik ve benzerleri orada yayınlanır.)* |
| S14 | **Rues orkestra döngüsü ana akışta** | Bugün otomatik olanlar: 0-token model seçimi, bağımsız JSON denetçi, ≤120 kelimelik Danışman. Yalnız "Orkestra" panelinden elle açılanlar: E×R doğrulama matrisi (`verification_cell`), model önerisi (`recommend_for_prompt`), 5 satırlık rapor (`brief_report`), DEVIR özeti (`handoff_brief`). Bunlar her işin yaşam döngüsüne otomatik bağlanır; panel yalnız inceleme için kalır. |

## 3a. Esin kaynakları kontrolü (3 Aralık 2026, kod üzerinde)

| Esin | Durum | Not |
| --- | --- | --- |
| ES-01 Başarısız denemeyi hatırlama (PROJECTMEM) | Var | S5: aynı ajanın son başarısız denemeleri ve düzeltme dersleri her işte `recall()` ile otomatik çağrılır. |
| ES-02 Kaynak → esin atomu → karar (Fabric) | Var | `inspiration_atlas.py` (kaynak/atom/karar); radar bulgularının atlasa otomatik bağlanması S14 ile birlikte. |
| ES-03 Kesintiden aynı yerden devam (LangGraph) | Var | İş kiraları, istek defterleri, tekrar ücretli çağrı engeli. |
| ES-04 Sahneler arası karakter sürekliliği | Kısmen | Talimat becerisi ve bağlam var; "önceki onaylı kare" referans zinciri yok. |
| ES-05 Söz/altyazı hizalama | Kısmen | `beat_grid` ölçü düzeyinde söz hizalıyor; kelime düzeyi yok, SRT düzeltmesi elle. |
| ES-06 Hangi model, kaça, hangi izin | Var | Model kullanım defteri ve önizleme; aylık görünüm S4'te. |
| ES-07 Uydurma/aşırı özgüven regresyonu | Var | `test_anti_hallucination_and_handoff.py`. |
| OWASP dış içerik = veri, talimat değil | Var | Birden çok modülde koruma. |
| n8n gerçek parametreli onay | Kısmen | Bazı onaylarda dosya SHA/hedef var; S1 ile tüm onay kartlarına yayılır. |
| Graphiti kararın geçerlilik tarihi | Var | S5: `memory_decisions` onay/geri alma tarihi, `superseded_by` bağı ve olay günlüğü. |
| Otopilot atomik MP4 (`.part`) | Var | `cinecode_studio.py` (FFmpeg'li bilgisayarda). |
| Ön kontrol kolajı | Var | 6 karelik kolaj + 2 kare ön onay + 6 soruluk jüri. |
| Three.js 3B mekân + özgün katmanlar | Yok | Son hale S15 olarak alındı. |
| Suno resmî MCP | Kısmen | Şablon var; canlı bağlantı kabulde. |

## 4. Sonraki tur (son halin dışında)
Otomatik al-sat (TradingView/borsa bağlantısı — S10 karnesi yeterli görülünce), kritik işlerde (yayın, ana eser) Flash-Lite ile anlam düzeyinde karar çelişkisi kontrolü (S5 gözlemi), ajanlara ayrı sosyal hesaplar ve gelir, telif takip ajanı, ticari Atölye.

## 5. Bitiş
S1–S24 kapanınca: imzasız APK (CI) → kullanıcı yerel `.p12` ile imzalar → yedek → kurulum → tek toplu kabul (K1–K17 + S1–S24) → düzeltmeler → `main` birleştirmesi.

## 5a. Kabul listesine eklenecek bulgular
- **Yorum yanıtları — kullanıcı kararı (3 Aralık):** Kalıp, önceden belirlenmiş ve rutinleşmiş yorumlara yanıt **onay istemez**; Meczup ve/veya ilgili koordinatör (Sosyal Medya) denetiminden geçmesi yeterli. Girift, karmaşık, bilgi/iddia içeren, soru soran, hassas veya iş teklifi taşıyan yorumlarda **sahip onayı** gerekir.
  - **Bulgu:** `community_sync.classify_comment` şu an hassas olmayan ve soru ipucu taşımayan her kısa yorumu (rutin ipucu olmasa bile) ve 180 karakteri aşmayan bilinmeyen yorumları "routine" sayıyor → kararla uyumsuz, fazla serbest.
  - **S1'de yapılacak:** "Rutin" yalnız (a) rutin ipucu listesine (teşekkür, beğeni, emoji, kutlama vb.) uyan kısa yorumlar, (b) kullanıcının kalıp listesine eklediği yorum türleri ve (c) güven sisteminde "rutinleşti" diye açılan türler (aynı türde belli sayıda düzeltmesiz onay → öneri → kullanıcı açar) olur. Bilinmeyen/sınıflanamayan yorum varsayılan olarak **sahip onayına** düşer. Rutin yanıtlar Meczup + Sosyal Medya koordinatörü denetim kaydıyla gider; olumsuz tepki gelirse tür otomatik onaya geri döner (S1 geri çekme).
- **S5 hafıza — kabulde bakılacak:** (1) İlk açılışta üst çubukta "Başlangıç hafızası onay bekliyor · 17 karar" görünür; yükleme/ret tek seferliktir. (2) Çelişki kontrolü sözcük düzeyindedir (karara yazılan "kaçınılacak ifadeler"); "fısıltı yok" gibi olumsuz anışlar çelişki sayılmaz, ama anlam düzeyinde çelişkiyi yakalamaz. Gerçek işte kaçırılan/yanlış alarm kayda geçsin. (3) Otomatik açılan işlerde çelişki işi durdurmaz, yalnız iş olaylarına "Hafıza uyarısı" düşer; S1 güven sistemiyle bu işlerin onay kartına bağlanması değerlendirilecek. (4) Eser–seri bağı için eser profillerinde üst eser/seri alanı dolu olmalı (Eşik → Ses ve Yankı); S24 adı geçen eseri kendiliğinden bağlar ve bildirir, bağsızı uyarıyla gösterir; kabulde bildirim metni ve bağlar kontrol edilmeli. (5) S23: cihazdaki 0.83 verisinde oda sohbetinden kaydedilmiş "Karar" notları ilk açılışta kendiliğinden kapsamlı karara taşınır; bildirimdeki sayı ve kaçınılacak ifadelerin isabeti kontrol edilmeli.
- `living_automation_085_browser.cjs` ilk soğuk çalıştırmada bir kez zaman aşımına düştü, sonraki iki çalıştırmada geçti; zamanlamaya duyarlı, S16 sırasında sağlamlaştırılacak.
- Yerel tarayıcı senaryoları `/usr/bin/chromium` bekliyor; konteynerde `ln -sf /usr/bin/google-chrome /usr/bin/chromium` gerekir.

## 6. Devir notu — 3 Aralık 2026 görüşmesi (yeni oturum buradan başlar)
Bu görüşmede kullanıcıyla netleşen ve maddelerde kısaltılmış ayrıntılar:
- **Çalışma biçimi:** Kullanıcı ara kurulum istemiyor; S1–S24 bitince tek kurulum. Her madde bitince commit + bu belgedeki durum tablosu güncellenir; ilerleme yalnız sohbette kalmaz.
- **Model:** Kodlama Opus 5.5, yüksek derece. Fable ek kredi istediği için kullanılmıyor.
- **Atölye'nin modeli:** Ana araç Gemini; Meczup için Claude yalnız seçilebilir alternatif.
- **Güven (S1):** Kullanıcı özellikle özel gün paylaşımları için istiyor; birim tür × platform olarak kabul edildi. Otomatik geri çekme kabul edildi. S2 listesi onaylı.
- **Gündem:** Meczup yaşayan bir birey gibi her alanda fikir üretir; siyasi/dinî konularda insani ve sanatsal açı, yorum serbest ama onaylı (S2).
- **Telefon:** Onay + talimat + yalnız Meczup sohbeti (odalar telefonda yok).
- **Bilgisayar:** Mac ve Windows var, aynı ağda değil, gün içinde açık ama 24 saat değil → S8 kuyruklu MP4 istasyonu.
- **Finans:** Genel ekonomi ve tüm finansal araçlar; amaç kullanıcının kendini geliştirmesi; sohbetle strateji, tahmin, öneri; isabet karnesi.
- **S22:** Kullanıcı onayladı; PR kapatmadan önce kapatılacak liste bir kez kullanıcıya gösterilecek.
- **Başlangıç hafızası:** [BASLANGIC_HAFIZASI.md](BASLANGIC_HAFIZASI.md) (kapsamlı, onaylı).
- **Ekran incelemesi yöntemi:** Uygulama konteynerde `test_workflow_operations` fikstürüyle açılıp Playwright + `/usr/bin/google-chrome` ile 1280×800 ve 390×844 ekran görüntüsü alındı; tasarım değişiklikleri aynı yöntemle önce/sonra karşılaştırılır.

### 6a. S5 oturumundan gözlemler (3 Aralık 2026)
- **Düzeltildi:** Aynı ajana 3. ve sonraki düzeltmeler her seferinde ayrı beceri önerisi açıyordu (4 düzeltme → 3 bekleyen öneri). Artık bekleyen tek öneride birleşiyor.
- **Öneriler — kullanıcı kararı (3 Aralık, "sen karar ver"):** 1 → S23, 2 → S24 olarak son hale eklendi; 3 "Sonraki tur"a alındı. Önerilerin metni:
  1. *İki ayrı "karar" kavramı:* Eski eser hafızasındaki "Karar" türü notlar (oda sohbetinden kaydedilen) ile yeni kapsamlı karar katmanı yan yana duruyor. Öneri: eski "Karar" notları ilk açılışta öneri olarak gösterilsin, sahip onaylarsa kapsamlı karara taşınsın; oda sohbetindeki "Karar olarak kaydet" doğrudan karar önerisi açsın. Tek kavram kalır.
  2. *Seri bağını otomatik önerme:* Kararın doğru esere ulaşması eser profilindeki üst eser/seri bağına dayanıyor; boşsa kapsamlı karar sessizce çağrılmaz. Başlangıç kararı #6 Ses ve Yankı eserlerini sayıyor; adı eşleşen esere (Eşik, Tecrit…) bağ önerisi sahibe sunulabilir.
  3. *Anlam düzeyinde çelişki denetimi:* Bugünkü kontrol kelime düzeyinde ve 0 token. Yalnız kritik işlerde (yayın, ana eser) bütçeli Flash-Lite ile ikinci bir anlam kontrolü eklenebilir.
- **S1'e devredilen:** Otomatik açılan işlerde hafıza çelişkisi işi durdurmuyor; S1 güven sistemiyle bu işlerin onay kartına bağlanması.

### 6b. S23 + S24 oturumundan gözlemler (3 Aralık 2026)
- **Bulgu:** Profilinde seri bağı olmayan "Eşik" adlı eser, #6 ve #10 seri kararlarında adı geçtiği için seri bağına aday çıktı. Yani cihazda Eşik'in profili boşsa bugüne kadar seri kararları ona hiç ulaşmıyordu. Kullanıcı (3 Aralık): "Ses ve Yankı playlistin adı zaten, Eşik ve benzeri işler orada yayınlanacak" → bu bağ artık sorulmadan kurulur.
- **Kullanıcı kararı (3 Aralık):** "Mecburiyet ve manuel olmanın çok daha mantıklı olduğu durumlar dışında her şey otomatik." S23/S24 öneri akışından otomatik akışa çevrildi; sahibe yalnız belirsiz durumlar (kapsamı çıkarılamayan not, belirsiz seri eşleşmesi) kalır, her otomatik adım tek dokunuşla geri alınır. **Sonraki maddelerde (S1 ve sonrası) varsayılan bu.**
- **Düzeltildi (yan etki):** Eski "Karar" notları önceden Meczup'un ortak bağlamına iş fark etmeksizin giriyordu; taşınınca tek eser kararına dönüştükleri için Meczup eser seçilmeden "hangi kararlarımız var?" sorusunda onları göremez olacaktı. Artık karar sorusunda Meczup tüm geçerli kararları görür.
- **Tasarım tercihi:** Taşınan ve oda sohbetinden yeni kaydedilen "tek eser" kararları eser adıyla değil eser kimliğiyle saklanıyor (ekranda ad görünür). Başlangıç hafızasının #12–#15 Eşik kararları ise adla ("Eşik") kayıtlı: aynı adla ikinci bir eser açılırsa ona da ulaşır. Şimdilik bırakıldı; S16 kabul sihirbazı aynı adlı eser varsa uyarabilir.
- **Açık küçük iyileştirme:** Seriyle aynı adlı bir kök eser varsa (ör. "Ses ve Yankı" eseri) üst eser alanı da otomatik doldurulabilir; Eserler ekranındaki ağaç düzgün görünür. Şu an yalnız seri alanı yazılıyor, kararların ulaşması için yeterli.

## 7. Önerilen kodlama sırası ve durum
Sıra, riskli temelden görünür katmana doğrudur. Her madde ayrı commit; testler + `scripts/check_project_memory.py` geçmeden sonraki maddeye geçilmez.

| Sıra | Madde | Durum |
| --- | --- | --- |
| 1 | S13 veri geçişi testi (0.83 → son hal, CI) | **Tamam** — `tablet/test/migrate_083.py` + CI adımı; 0.83-test.4 kaynağıyla tohumlanan 18 tablonun her satırı korunuyor, şema temiz kurulumla aynı (209 tablo), dosyalar değişmiyor, 0.83'te bekleyen teslim yükseltme sonrası onaylanabiliyor. Not: cihazdaki tam 0.83 test numarası doğrulanınca gerekirse taban commit değiştirilir. |
| 2 | S3 + S4 model düzeni ve bütçe | **Tamam** — S3: odalar/ajanlar Pro'ya yalnız sahibin açık seçimi ya da Meczup izniyle (Meczup üzerinden gelen ağır/kritik iş) ulaşır; doğrudan oda işi Flash; bütçe %80'i geçince Meczup otomatik Pro izni vermez; Meczup'un kendisi hep Pro. S4: varsayılan aylık tavan 10 $ (mevcut daha düşük tavan sessizce yükseltilmez), %80 uyarı, %100 durma, yalnız o ay geçerli tek seferlik aşım onayı (denetim kaydıyla), Yönetim panelinde bütçe göstergesi. Testler: 658/659 Python (1 tzdata ortam testi), 23/23 tarayıcı. |
| 3 | S5 + S6 hafıza ve başlangıç hafızası | **Tamam** — `memory_layers.py` + `memory_seed.py` + `web/hafiza.js`. Kararlar ayrı tabloda, kapsamlı (kanal geneli/seri/tek eser/kitap/oda); yalnız sahip onayıyla geçerli, Meczup/odalar yalnız önerir; yerine yenisi gelince eskisi silinmez "geçersiz" işaretlenir ve yenisini gösterir; tek dokunuşla geri alma + yeniden açma. Kapsam ağacı `project_profiles` (üst eser/seri) üzerinden: Eşik kararı Tecrit'e, Ses ve Yankı kararı İz ve Gölge'ye geçmez; kanal geneli kararlar yalnız konusunda (yayın/altyazı/kredi/görsel) çağrılır, Finans/Muhasebe hiç görmez. Tek `recall()` (yerel FTS5, 0 token) oda sohbeti, Meczup sohbeti, otonom taslak ve iş öncesi kontrolde ortak (F-02); en yeni N değil tüm geçerli kayıtlar aranır, karar sorulup bulunamazsa eksiklik açıkça söylenir (F-03). İş öncesi çelişki: sahibin açtığı iş durur, "bilerek devam" onayıyla açılır; otomatik akışlarda iş açılır, uyarı kaydı + olay düşülür. Düzeltme → ders → 2. düzeltmede beceri önerisi artık ekip işlerinde de. Süreli gündem kendiliğinden düşer. Haftalık özet: yerel sayım + bütçeli Flash-Lite ≤120 kelime (model hatasında yalnız yerel). S6: 17 karar ilk açılışta üst çubukta şerit olarak bekler; sahip inceleyip seçerek yükler ya da reddeder. Testler: 673/674 Python (1 tzdata ortam testi), 24/24 tarayıcı (yeni `memory_layers_browser.cjs`). |
| 3b | S23 tek karar kavramı + S24 seri bağı | **Tamam (otomatik)** — `memory_unify.py` + `web/hafiza.js` + `web/calisma.js`. Otomatik geçiş açılışta, Hafıza paneli/şerit yüklenirken ve her hafıza yazımından sonra çalışır; yapılanlar bir kez bildirilir ("Hafıza kendiliğinden güncellendi: …"). S23: kapsamı çıkarılabilen her eski "Karar" notu aynı erişimle tek eser kararına taşınır (**eser kimliğiyle**, aynı adlı başka esere geçmez); başlık ilk cümleden, kaçınılacak ifadeler "… yok / olmasın / kullanılmaz" kalıplarından yerelde çıkarılır. Taşınan not oda hafızasında "Kapsamlı karara taşındı" diye görünür, modele gitmez. Oda sohbetinde "Karar olarak kaydet" tek dokunuşla kaydeder, "Düzelt" (eskisi geçersiz işaretlenir) ve "Geri al" hemen orada. S24: kesin eşleşmede otomatik seri bağı (profilin üst eser/tür/tercihleri korunur, profil sürümü artar), "Bağı kaldır" ile geri alınır ve tekrar bağlanmaz; belirsiz eşleşme şeritte sorulur. Ek: eser/oda seçilmeden Meczup'a karar sorulduğunda tüm geçerli kararlar soruya göre sıralanıp verilir (önceden yalnız adı geçen kapsam); soruyla eşleşen yoksa eksiklik yine söylenir. Testler: 683/684 Python (1 tzdata ortam testi), 25/25 tarayıcı (`memory_unify_browser.cjs`), 0.83 → güncel geçiş PASS (217 tablo). |
| 4 | S1 + S2 + S18 güven, her zaman onay, oda karnesi | Bekliyor |
| 5 | S14 orkestra döngüsü ana akışta | Bekliyor |
| 6 | S21 kapsam freni, S20 hata kaydı | Bekliyor |
| 7 | S12 tasarım | Bekliyor |
| 8 | S7 yedek, S8 MP4 istasyonu, S9 telefon, S19 ses | Bekliyor |
| 9 | S10 finans, S11 dublaj ayarı, S15 Three.js | Bekliyor |
| 10 | S16 kabul sihirbazı | Bekliyor |
| 11 | S22 GitHub düzeni | Bekliyor |
| 12 | S17 gerçek iş (kabul oturumunda) | Kabulde |
