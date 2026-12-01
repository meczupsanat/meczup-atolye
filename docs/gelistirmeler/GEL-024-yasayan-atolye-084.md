# GEL-024 — 0.84: Yaşayan Hiyerarşik Atölye, Şifreli Kasa, Sesli 2.5D Video ve Tasarım Sistemi 2.0

**Tarih:** 24 Kasım – 1 Aralık 2026  
**Durum:** **Kodlandı, 624/624 Python + 22/22 Chrome + İmzasız APK doğrulandı; MatePad toplu fiziksel kabulünü bekliyor (`feature/GEL-024-yasayan-atolye-084`, Taslak PR #47, `e4e9b4e40934d4937d571a6ae7c96fcf64e0b29b`)**  
**Başlangıç kaynak:** `feature/GEL-023-global-atolye-083` @ `310dfd697580e808bc46609f5b435d417ea4ba74` (`0.83-test.4`, `versionCode 86`)  
**Hedef sürüm:** `0.84-test.1` (`versionCode 87`, `sanat.meczup.atolye`)  
**Öncelik:** P0 (Kişisel Atölye’nin parça parça duran tüm yeteneklerini tek yaşayan organizmada birleştirme)

---

## 1. Kullanıcının Kesin Mimari ve İşleyiş Tasarımı (Kalıcı Hafıza Kaydı)

Bu bölüm, kullanıcının aylardır kurduğu ve bir daha hiçbir yapay zekâ oturumunda sıfırdan anlatmak zorunda kalmaması gereken **değişmez çalışma mimarisini** kayda bağlar:

### 1.1. Hiyerarşik Emir, İade ve Revizyon Zinciri (`Ben ↔ Meczup ↔ Oda ↔ Ajan`)
1. **Meczup üzerinden verilen işler (`route='meczup'`):**
   - Kullanıcı Meczup’a doğrudan bir iş, iş dosyası veya sohbet içinden bir talimat verdiğinde:
     **`Ben → Meczup → İlgili Oda(lar) → İlgili Ajan(lar)`** sırasıyla iner.
   - İşi tamamlayan uzman çıktı ve kanıtını **tam tersi yoldan** (**`Ajan → Oda → Meczup → Ben`**) son onay için kullanıcıya getirir.
2. **Doğrudan Odaya veya Ajana verilen işler (`route='room'` / `route='agent'`):**
   - Kullanıcı isterse doğrudan bir odayla veya ajanla konuşabilir ve onlara doğrudan görev verebilir.
   - Bu durumda da **Meczup süreci denetler (`supervisor='Meczup'`)**; başka odaların katılımı gerekiyorsa Meczup devreye girer ve onay gereken her karar noktası yine **`Ajan → Oda → Meczup → Ben`** üzerinden döner.
3. **İki seviyeli iş devri yönetimi:**
   - **Ajanlar arası iş devrini (`Ajan 1 → Ajan 2`) ODA yönetir** (örn. `Müzik Atölyesi` içinde `Müzisyen → Aranjör → Ses Prodüktörü → Müzik Yayıncısı`; `Yazı Atölyesi` içinde `Şair → Editör → Redaktör → Mizanpajcı`; `Görsel ve Kurgu` içinde `Ressam → Görsel Yönetmen → Video Kurgucusu`).
   - **Odalar arası her iletişim ve iş devrini (`Oda A → Oda B`) MECZUP denetler ve yönetir**; ara odalar kendi aralarında devrederken kullanıcıya gereksiz bürokratik form doldurtulmaz, Meczup ve iç kalite denetçisi kontrolü yürütür.
4. **Düzeltme (Revizyon) döngüsü:**
   - Kullanıcı son onay paketinde düzeltme istediğinde tek bir geri bildirim notuyla süreç **`Ben → Meczup → İlgili Oda → İlgili Ajan`** yolundan yeniden başlar; etkilenmeyen odaların onaylı çıktıları korunur, düzeltilen sürüm **`Ajan → Oda → Meczup → Ben`** hattıyla `v(N+1)` olarak geri döner.

### 1.2. Ortak Bilgi Havuzu ve Üç Katmanlı Fiziksel Klasör Mimarisi
1. **Meczup Ortak Havuzu (`Meczup Havuzu/<Eser>/` ve içerik adresli `varliklar/`):** Sisteme giren her türlü ana dosya, kaynak, senaryo, ses, görsel ve karar Meczup’ta tutulur.
2. **Oda Klasörü (`Odalar/<Oda Adı>/Oda ortak/`):** İlgili oda, görev ve eser kapsamındaki bilgiyi Meczup ortak havuzundan alır.
3. **Ajanın Kendi Klasörü (`Odalar/<Oda Adı>/<Ajan Adı>/{Kaynaklar, Taslaklar, Teslimler, Yöntemler}`):** Her ajan veriyi bağlı olduğu odadan çeker; kendi taslaklarını, teslimlerini ve uzmanlık yöntemlerini kendi klasöründe **otomatik olarak düzenler ve yönetir**.

### 1.3. Uzmanlaşma, Öz-Gelişim, Trend/Esin Takibi ve Uçtan Uca Eser Yaşam Döngüsü
- **Oda sohbetinde çoklu uzman katılımı:** Bir odayla sohbet edilirken konunun uzmanlık alanına göre odadaki ilgili ajanlar birlikte sohbete katılır.
- **Sürekli gelişen uzmanlar ve Tasarı koordinasyonu:** 10 odadaki her ajan kendi alanında gerçek uzmandır; iş sonuçlarından ve revizyonlardan ders çıkarır, esin kaynaklarını ve trendleri takip eder; uygun fırsat/fikirler **Tasarı Odası** üzerinden yapılandırılmış tasarıya dönüştürülüp **Meczup koordinasyonuyla** kullanıcının onayına sunulur.
- **Uçtan uca üretim → PR/pazarlama/reklam/dağıtım → planlı sosyal yayın → analiz:**
  - Örneğin bir **güfte** verildiğinde (ister Meczup’a ister doğrudan Müzik Atölyesi’ne): esere dönüşümü (`Müzik Atölyesi`) → görsel/2.5D klip ve çok dilli altyazısı (`Görsel ve Kurgu` + `Yazı Atölyesi`) → PR/iletişim (`İş Birlikleri`), tanıtım ve bütçe tavanlı reklam/pazarlama (`Reklam ve Pazarlama`), dağıtım ve planlı sosyal medya paylaşımı (`Sosyal Medya`: YouTube, Instagram Reels, TikTok, X) → yayın sonrası performans ve maliyet analizi (`Analiz Masası` + `Muhasebe`) uçtan uca yönetilir; gerçek harcama, canlı yayın ve dış mesaj noktalarında Meczup tek net onay kartıyla kullanıcıya döner.

---

## 2. `0.83-test.4` Denetiminde Tespit Edilen ve `0.84`te Çözülen Kök Engeller

1. **Anahtarların uçuculuğu ve şifresizliği:** Gemini `API_KEY`, OpenAI/Anthropic ve Suno/MCP belirteçleri yalnız RAM’de tutuluyordu; uygulama kapanınca siliniyordu. `secret_store.py` ile Android Keystore (`AES/GCM/NoPadding`) ve yerel şifreli kasa eklendi; MCP `refresh_token` saklama + `GET /oauth/callback` ucu tamamlandı.
2. **Gerçek Gemini ve Anthropic modellerinin kilitlenmesi:** `model_usage.RATES` tablosuna tüm güncel `gemini-2.0-*`, `gemini-2.5-*` ve `gemini-3-*` modelleri + aile bazlı varsayılanlar eklendi; `%99` ücretsiz kota freni açıkken zorunlu manuel USD bütçesi engeli kaldırıldı; Anthropic `'2023-06-01'` başlığı düzeltildi.
3. **Parçalı 7 motor, her mesajda önizleme duvarı ve kapalı hafıza:**
   - Sohbette geçmiş, uzman yöntemi ve ortak eser bağlamı varsayılan **açık (`true`)** yapıldı; tek tıkla doğal sohbet (`Güvenilir Hızlı Sohbet`) etkinleştirildi; esersiz sohbetteki JS `TypeError` giderildi; Meczup’a dosya bırakıldığında otomatik tanıyan akıllı aksiyon kartları eklendi.
   - `atelier_hierarchy.py` ile `Ben ↔ Meczup ↔ Oda ↔ Ajan` emir/devir/revizyon zinciri, otomatik `Odalar/<Oda>/<Ajan>` klasör yönetimi, 10 odanın tamamında paketli uzman becerileri (`SKILL.md`), **Yaratıcı DNA Kalkanı** (*Ses ve Yankı*, *İz ve Gölge*, *Mühürlü Kitap Yarışma Koruması*) ve **“İlk Harften Son Notaya Eser Hikâyesi”** derleyicisi bağlandı.
4. **Cinecode 2.5D + Manuel Flow Klip + Tablette Sesli `.webm` Video + `ffprobe`-süz Süre Okuma:**
   - Kırık `srcdoc` CSP engeli yerine doğrudan çalışan yerel 2.5D sahne motoru (`cinecode-player.js`): gerçek **WAV sesi**, **ses enerji zarfıyla (`zarf`) nefes alan amber lamba**, sahne içinde gerçekten oynayan **Flow MP4/WebM klipleri**, **6 karelik Ön Kontrol Kolajı**, düzeltilmiş + AI destekli **6 soruluk görsel jüri** ve MatePad’de FFmpeg olmadan kaydedilen **sesli `.webm` video dosyası** eklendi.
   - Saf Python MP4/WebM/MP3 süre okuyucusu (`media_container_probe.py`) ile MatePad’de `ffprobe` olmadan Çok Dilli Bölüm Planı kilidi kaldırıldı; `KURGU-03`e JSON dosyası gerektirmeyen tek tık kaba kurgu + sessizlik kırpma (`auto_plan=True`, `trim_silences=True`) eklendi.
5. **İskelet modüllerin gerçek AI’ya bağlanması ve soğuk açılış optimizasyonu:** `source_research.py`, `cinecode_studio.py` ve `growth_studio.py` canlı modele bağlandı; SQLite WAL `PRAGMA synchronous=NORMAL` ve tembel klasör özetleme (`ensure_full_tree`) ile soğuk açılış **~20×** hızlandırıldı (`4,5 sn → 0,226 sn`).
6. **Tasarım Sistemi 2.0 ve CI Temizliği:**
   - Üst durum şeridi (`Odak` seçici + canlı `Ne Çalışıyor?`), kayıpsız `← Geri` panel yığını, 5 sekmeli `Eser Merkezi` + canlı `3-Katmanlı Klasörler` ağacı, ayrıştırılmış sohbet balonları ve sekme görünürlük duyarlı yoklama tamamlandı.
   - `.github/workflows/` altındaki 22 eski sürüme özel workflow dosyası emekli edilerek tek `verify-atolye.yml` iş akışına toplandı.

---

## 3. Tamamlanan Teknik Doğrulama ve Açık Fiziksel Kabul Listesi

### 3.1. Tamamlanan Otomatik Doğrulama Kanıtları (`0.84-test.1`, `versionCode 87`)
- **Python Birim ve Entegrasyon Paketi:** `624/624 PASS` (`77/77` modül; `test_gel024_living_atelier.py` dahil).
- **Gerçek Chrome Tarayıcı Paketi:** `22/22 PASS` (`Google Chrome 158.0.8127.36` + `Playwright 1.56.1`, H.264/AAC etkin).
- **Gerçek `0.64` Veri Geçişi:** `PASS` (`0ceb0d018fae18cf555b9bcf6f79beab583ce8c6` kaynağından sentetik veriyle `migrate_064.py`).
- **Hafıza ve Kapsam Kontrolleri:** `PASS` (`scripts/check_project_memory.py`, `scripts/check_personal_coverage.py`, `node --check`).
- **Yerel İmzasız Android APK:** `PASS` (`Meczup_Atolye_0.84-test.1_aligned-unsigned.apk`, `42 MB`, `zipalign -c -p 4`, `sanat.meczup.atolye` `versionCode='87'` `versionName='0.84-test.1'`, imzasız SHA-256: `e16efcb6b7e3d58c06ad669340fd3504480f4f0d8c0dccbd62bb7fcc6d07487a`).

### 3.2. MatePad ve Telefonda Tek Toplu Fiziksel Kabul Adımları (`open_acceptance`)
1. Kurulum öncesi mevcut MatePad verisinden şifreli özel yedek alınması (`yedekle.py` / Yedekleme ekranı).
2. `0.84-test.1` imzasız APK’sının yerel `.p12` sertifikasıyla imzalanıp MatePad’e güncelleme olarak kurulması ve önceki eserlerin korunduğunun görülmesi.
3. Gemini anahtarının `Bu cihazda şifreli hatırla` + `Ücretsiz kota (%99 fren)` açıkken girilip uygulama kapatılıp açıldığında anahtarın korunduğunun doğrulanması.
4. Gerçek bir güfte ve ses/görsel dosyasıyla `Meczup yönetsin` üzerinden uçtan uca zincirin (`Müzik → Görsel/2.5D → Yazı → Pazarlama → Sosyal Medya → Analiz`) çalıştırılması, 1 cümlelik düzeltme (`v2`) ve tek paket onayın denenmesi.
5. `2.5D Sahne`de canlı WAV + zarf ışığı + 6 kare ön kontrol kolajı + `.webm` dışa aktarımın ve telefon eşleştirme panelinin doğrulanması.
