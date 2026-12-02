# GEL-025 — Yaşayan Otomasyon, Kalıcı Bağlantılar, K4 3-Katmanlı Onay ve Ev Dışından Telefon (`0.85-test.1`)

- **Tarih:** 2026-12-01
- **Durum:** Otomatik test geçti · Tek toplu fiziksel MatePad + telefon kabulü açık
- **Hedef sürüm:** `0.85-test.1` · `versionCode 88` · `applicationId: sanat.meczup.atolye`
- **Dal:** `feature/GEL-025-yasayan-otomasyon-085` (taban: `feature/GEL-024-yasayan-atolye-084` @ `191a06548cd910f7fda57e09e3f374c3b260efd9`)
- **Öncelik:** P0

## 1. Kullanıcı problemi ve 17 kesinleşmiş karar (`K1–K17`)
Aşama 1 vizyon görüşmesi ve Aşama 2 kod/otomasyon denetimi sonucunda kullanıcı şu 17 ilkeyi kesinleştirdi ve tüm 6 fazın tek temiz adayda tamamlanmasını istedi (`K16`: ara APK üretmeden, tüm testler geçtikten sonra tek toplu MatePad + telefon kabulü):

- **K1 (Hibrit yönetim):** Tek odaya verilen iş doğrudan `Oda → Sen` döner, Meczup bilgi kopyası (`meczup_cc=True`) alır; başka odaya devir gerektiğinde veya `"⬆️ Meczup’a Devret"` ile denetim otomatik olarak Meczup’a geçer (`escalate_to_meczup`).
- **K4 (3-Katmanlı Otonomi & Bütçe Kuralları):**
  - *Katman 1 (Otomatik):* İç sohbet (`k4_direct=True`, her mesajda HMAC önizleme engeli yok; kısa selamlamalarda yalın bağlamla ~%65–75 daha az token), taslak/çeviri taslağı, tablette 2.5D video ve gün/ay/saat geçişinde otomatik sıfırlanan `%99` frenli ücretsiz çağrılar.
  - *Katman 2 (Limit içi otomatik):* Aylık (`layer2_monthly_cap_micros`) ve eser başı (`layer2_work_cap_micros`) bütçe sınırları `model_usage.reserve()` içinde çağrı öncesi gerçekten zorlanır; aşım olursa harcama başlamadan kullanıcıya durdurulur.
  - *Katman 3 (Her zaman kullanıcı onayı):* Ana eser yayını, dış e-posta/sponsorluk, ücretli Suno/Flow, bütçe aşımı, hassas/siyasi içerik (yasaklanmaz, yalnız kullanıcı onayına gelir) ve mühürlü kitap.
  - *Ek A:* Tek Yayın + Takvim Onayı (`publish_at` + `schedule_publications` ile tek onayda yayın takvimine alma; video zorunlu platformlarda yalnız gerçek `.mp4` varsa otomatik kip, yoksa güvenli `manual` düşüşü).
  - *Eser başı 1 kez izin:* Yayımlanmamış şiir tam metninin yapay zekâya gönderilip gönderilmeyeceği eser başına tek kez kaydedilir (`allow_full_text_ai`); `False` iken hem `atelier_hierarchy._specialist_prompt()` ham şiir/DOCX alıntılarını çıkarır hem de `workspace_tools.chat_context()` Gemini sohbetinde metin dosyası eklemeyi engeller.
- **K5 (Tablet/PC sadeleşmesi):** MatePad’de FFmpeg gerektiren düğmeler ve uyarılar gizlenir (`Videoyu hazırla (Tablette 2.5D Sesli)`); PC kodu ilerideki bilgisayar kullanımı için sağlam korunur.
- **K6 (Rues 0-Token Model Seçimi, Bağımsız JSON Denetçi, Sınırlı Danışman & Üretim Araçları):** Meczup üst koordinatörü ve doğrudan Meczup sohbeti her zaman en güçlü canlı **Gemini Pro** (`gemini-3.1-pro-preview` → `gemini-3-pro-preview` → `gemini-2.5-pro`) kullanır. Oda ve ajan aşamalarının model seçimi **0 ekstra LLM tokeni** ile yerel Python Rues kurallarıyla (`choose_zero_token_stage_model`) otomatik yapılır: ağır yaratıcı/kritik/hassas işler (`Müzisyen`, `Kurgu`, `Redaktör`, `finance`, `6 Şubat`, `telif/bütçe`, 6 Soruluk Görsel Jüri) → **Pro**; günlük/standart üretim, Trend Radarı ve sosyal içerik → **Flash**; kısa özet, sınıflama ve rutin hayran yorum yanıtları → **Flash-Lite** (en düşük token maliyeti). `auto_supervise_stage()` gerçek şemayla bağımsız JSON denetçi kaydı (`ONAY`/`DUZELT`) yazar; 2 düzeltme turunda çözülemeyen işte Rues sınırlı Danışman (`consult_advisor_if_needed`: iş başı en çok 2, oturum başı 6, ≤8 satır soru, ≤120 kelime yanıt) devreye girer. Doğrudan oda veya ajana verilen işlerde varsayılan `Otomatik (Rues · 0 token)` olup kullanıcı isterse `Pro`/`Flash`/`Flash-Lite` veya bağlı Claude/OpenAI/sıfır maliyetli yerel **Ollama (`local_openai`)** seçebilir; `/api/orkestra-islem` ve arayüz ipucu (`window.liveModelTiers`) canlı katalogdan beslenir, hayalî `3.5`/`3.8` adları gösterilmez.
- **K7 (Sakin MatePad açılışı · sıfır fazla düğme):** İnce üst durum şeridi + 10 oda haritası + altta Meczup sohbeti. Ana araç çubuğuna veya Ayarlar’a hiçbir fazladan manuel düğme eklenmez: K4 otonomi/bütçe + K14 uzak telefon kuralları mevcut **Ayarlar → Yönetim ve bütçe** içinde, özel gün takvimi ve yorum ayarları mevcut **Yayın takvimi** altında katlanır bölümde yer alır.
- **K9 (Arka Planda Yaşayan Otomasyon, Kurgu 9:16 Reels/Kart & Bugün Onay Kutusu):** `reporting_worker` arka planda `6 Şubat` ve özel günleri 2 gün önceden etkinlik başına yalnız 1 kez ve **tek toplu model çağrısında** (~3× daha az token; bağlı hesap varsa öncelikli olarak bağlı platformlar için; hassas günlerde Pro, normal günlerde Flash) ve bağlı hesap varsa günde 1 rutin paylaşımı (Flash) + canlı YouTube/X/Instagram yorumlarını (Flash-Lite) otomatik hazırlar. Instagram, TikTok ve YouTube için Kurgu ajanı 0 tokenle otomatik 9:16 Meczup dikey görseli üretir (`render_meczup_vertical_card`: FFmpeg varsa gerçek 5 sn H.264/AAC `.mp4` Reels/Shorts videosu, MatePad gibi FFmpeg olmayan ortamda hazır 1080×1920 `.svg` kart + güvenli `manual` yayın kipi). Bekleyen her taslak/yorum/uzman önerisi/Meczup paketi doğrudan hem MatePad **Bugün → Onay bekliyor** kutusuna hem Telefon **Onay** sekmesine düşer. Uzmanlık alanı yoksa çekirdek üçlü (`Gündem Editörü + Araştırmacı + Yazar`) devreye girer; 3+ tekrarda yeni uzman ajan önerilir.
- **K10 (Çoklu Sosyal Medya Hesapları):** Her platformda birden fazla hesap (`social_accounts` + şifreli kasa), oda bazlı hesap eşlemesi ve ana Meczup hesabı geri dönüşü.
- **K11 (Global Dil Stratejisi):** Şiir ve şarkı eserlerinde (*Eşik*) saf Türkçe özgün ses & tipografi + çok dilli altyazı (`subtitle_only`); sohbet/inceleme serilerinde (*İz ve Gölge*) çok dilli Gemini TTS WAV sesli dublaj + altyazı (`dub_and_subtitle`).
- **K12 (Esnek Konuşmacı Sayısı):** `KURGU-03` ve `kurgu_webm_archive` 1’den 8’e kadar konuşmacıyı (yalnız Meczup tek kişilik kayıt dahil) destekler.
- **K13 (Mühürlü Kitap Kalkanı):** Tam şiir yalnız kitapta kalır; `check_sealed_book_leak()` kamuya açık paylaşım ve videolara tam metin sızmasını engeller.
- **K14 (Ev Dışından Telefon Yönetimi):** Kalıcı uzak adres (`phone_remote_url` — Tailscale / HTTPS), birleşik telefon gelen kutusu (`/api/telefon-ozet`), tek tıkla uzaktan onay (`/api/telefon-karar`) ve dışarıdan talimat başlatma (`/api/telefon-talimat`).
- **K15 (Ticari Atölye sınırı):** Kod hedefi yalnız kişisel Atölye; ticari uyarlama notları yalnız [ticari etki günlüğüne](../urun/TICARI_URUN_ETKI_GUNLUGU.md) işlenir.
- **K17 (Bir Kez Bağla, Kalıcı Kalsın):** Tüm model, sosyal medya ve MCP bağlantılarında varsayılan `remember=True`, tek tıkla OAuth2 PKCE + `/oauth/callback`, arka planda otomatik token yenileme + Meta 60 günlük `fb_exchange_token` uzatma, Gemini model kataloğu disk önbelleği (`gemini-katalog.json`), Android açılışta otomatik servis başlatma + `BootReceiver`, ve telefonda HTTP yerel ağda bile `localStorage` kalıcılığı.

## 2. Etkilenen dosyalar ve yeni modüller
- **Yeni Python modülleri (`tablet/sunucu/`):**
  - `social_accounts.py` — Çoklu sosyal hesap kaydı, şifreli kasa saklama, 1-tık OAuth2 PKCE, otomatik yenileme, oda eşlemesi.
  - `autonomy_policy.py` — K4 3-katmanlı politika, aylık/eser harcama hesabı, eser başı tam metin izni, K13 mühürlü kitap sızıntı kalkanı.
  - `character_engine.py` — K9 yaşayan Meczup akışı, 10 yerleşik özel gün, tek çağrıda çoklu platform sentezi, Kurgu 9:16 Meczup Reels MP4 / SVG kart üretici, video-zorunlu yayın koruması, çekirdek üçlü geri dönüşü, 3+ uzman önerisi.
  - `community_sync.py` — Canlı YouTube/X/Instagram yorum tarama, rutin K4 otomatik yanıt ve sahip onay kuyruğu.
  - `dubbing_studio.py` — K11 içerik türüne göre dil stratejisi ve Gemini TTS 16-bit PCM WAV dublaj üretimi.
- **Güncellenen Python modülleri (`tablet/sunucu/`):** `atolye.py`, `atelier_hierarchy.py`, `orchestra_ops.py`, `model_usage.py`, `workspace_tools.py`, `meczup_dialogue.py`, `model_gateway.py`, `kurgu_roughcut.py`, `kurgu_webm_archive.py`, `google_reports.py`, `mcp_tools.py`, `build_info.py`, `development_register.py`.
- **Android (`tablet/app/`):** `TabletActivity.java` (otomatik servis başlangıcı, WebView medya oynatma/loopback izni), `BootReceiver.java` (yeni — yeniden başlatma sonrası servis devamı), `AndroidManifest.xml` (`RECEIVE_BOOT_COMPLETED`), `build.gradle` (`0.85-test.1`, `versionCode 88`).
- **Web arayüzü (`tablet/sunucu/web/`):** `automation-studio.js` (yeni), `index.html`, `atolye.js`, `calisma.js`, `meczup-dialogue.js`, `cinecode-player.js`, `episode-studio.js`, `personal-studio.js`, `kurgu.js`, `project-center.js`, `stil.css`.
- **Yeni testler (`tablet/test/`):**
  - `test_gel025_persistent_and_multiaccount.py`
  - `test_gel025_autonomy_and_k1.py`
  - `test_gel025_character_comments_dubbing_phone.py`
  - `test_gel025_rues_hardening_and_kurgu_reels.py` (Rues %99 dönem sıfırlama, JSON denetçi `ONAY`/`DUZELT`, canlı katalog, sınırlı Danışman, K4 bütçe/tam-metin kalkanı, Kurgu 9:16 Reels MP4 + SVG + güvenli yayın kipi, 1 çağrıda 6 Şubat + yalın sohbet bağlamı)
  - `living_automation_085_browser.cjs` (gerçek Chrome MatePad + Telefon kabul senaryosu)

## 3. Gelecek GEL adayı (kapsam dışı not — K3)
- **Telif Takip Ajanı (ilerideki ayrı GEL):** Eserler yayımlandıktan sonra izinsiz kopya/kullanım tespiti ve hak sahipliği izleme; bu sürümde kodlanmadı, yol haritasına ve ticari etki günlüğüne işlendi.

## 4. Kullanıcı kabul koşulları (Tek toplu MatePad + Telefon oturumu)
1. Yerel `.p12` sertifikasıyla imzalanmış `0.85-test.1` APK’nın mevcut MatePad verilerini koruyarak kurulması ve açılışta sunucunun otomatik başlaması.
2. Gemini anahtarının bir kez kaydedilip uygulama kapatılıp açıldığında kalıcı kalması ve Meczup sohbetinin her mesajda önizleme sormadan doğrudan akması.
3. En az bir sosyal hesabın kalıcı bağlanması, *Yaşayan Meczup* panelinde günlük taslak + özel gün takviminin görülmesi ve *Eşik* / *İz ve Gölge* kartlarında K4/K11/K13 + FFmpeg’siz 2.5D video akışının denenmesi.
4. Telefonun bir kez eşleştirilip sayfayı yenileyince oturumu koruması, Tailscale/uzak adresin kaydedilip dışarıdan onay ve talimat verilmesi.
