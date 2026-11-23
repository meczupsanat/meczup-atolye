# GEL-023 · Güncel durum ve devam noktası

23 Kasım 2026. Yalnız kişisel Meczup Atölye; Ticari Atölye kapsam dışı. Ayrıntılı gereksinim ve tarihsel hata kanıtları [ana GEL kaydındadır](GEL-023-bolum-yayin-tanitim-denetim-dongusu.md).

## Son doğrulanan kaynak

- Dal `feature/GEL-023-global-atolye-083`, [taslak PR #46](https://github.com/meczupsanat/meczup-atolye/pull/46); taban 0.82 dalı. `main` birleştirilmedi.
- Geliştirme `0.83-test.1`, kod 83, `sanat.meczup.atolye`. Yeni Android derlemesi, APK, imza veya fiziksel cihaz kabulü henüz yok.
- Kod kaynağı `8b436ed99117ffc6db4d269d628638c2c0aa2538`, Git ağacı `ac451aab03cca2026afdd1abf748120d55e9cc5a`.
- [Tam CI (0.83 GEL-023 validation)](https://github.com/meczupsanat/meczup-atolye/actions/runs/45210383136) ve [PR Python/bellek kontrolü](https://github.com/meczupsanat/meczup-atolye/actions/runs/45210391253): **605/605 Python ve 22/22 gerçek Chromium tarayıcı senaryosu başarılı**. Gerçek 0.64 kaynaklı sentetik geçiş, JavaScript, proje belleği/kişisel kapsam ve Node bekleme kontrolleri geçti.
- Sonraki yalnız belge commit’i yeni uygulama kodu sayılmaz; teknik doğrulama yukarıdaki kod SHA’sına bağlıdır.

## 23 Kasım’da tamamlanan yeni adımlar

1. **Çeviri kilit çakışmasının çözümü (`personal_runtime.py`):** Önceki koşuda (`45088506940`) `episode_translation_browser.cjs` içinde `400` hatasına yol açan yarış durumu giderildi; inceleme bekleyen boş işler artık arka plan kilit sahibi yazmadığı için eşzamanlı düzeltme önizlemesini engellemiyor. Regresyon testi eklendi.
2. **Rues Orkestra disiplini (`orchestra_ops.py`):** 3 kademeli model seçimi (`ucuz/orta/güçlü`) + sınırlı Danışman (en çok 8 satır soru, 120 kelime yanıt, iş başına 2 / oturum başına 6), `E1–E3 × R1–R3` doğrulama matrisi, ücretsiz kaynaklarda %99 sert freni, üretici ≠ denetçi kuralıyla bağımsız JSON denetçi (`ONAY`/`DUZELT`, dört komşu kontrolü) ve 5 satırlık özet rapor eklendi.
3. **Dürüst araştırmacı, trend radarı, uzmanlaşma ve FTS5 hafıza (`source_research.py`, `learning_loop.py`, `work_context.py`):** *"Kaynak ne diyor / Benim yorumum"* ayrımı, kaynaklı bulgular, çoklu kaynaktan trend ve proje önerisi sentezi (onay olmadan görev açmaz, para harcamaz), iş sonrası onaylı beceri gelişim adayları ve SQLite FTS5 karma hafıza araması eklendi.
4. **Boyalı Kare + Cinecode 2.5D Sahne Motoru (`cinecode_studio.py`):** Gerçek 16-bit PCM WAV ritim ölçümü (`beat_grid`) ve söz hizalama, mevcut yağlı boya kareleri üzerinde sıfır video kredisiyle 2.5D kamera/ışık/atmosfer hareketi, tam üretim öncesi **2 kare tarz onayı**, MatePad WebView içinde çalışan deterministik `film.html`, Otopilot tarzı `.part` atomik FFmpeg MP4 (−14/−16 LUFS) ve 6 soruluk bağımsız görsel jüri eklendi.
5. **Genel OAuth + Üretim MCP kapısı (`mcp_tools.py`, `backup_archive.py`):** OAuth PKCE (belirteçler yalnız bellekte, SQLite’a/yedeğe yazılmaz), resmî Suno MCP (`https://api.suno.com/mcp`) ve genel medya MCP şablonları (ileride Higgsfield vb. için hazır), oda/ajan kapsamı, açık `allow_production` izni, dönen medyanın esere otomatik sürümlü dosya olarak aktarımı ve yedek dönüşünde dış üretim izninin otomatik duraklatılması eklendi.
6. **Sade arayüz ve gerçek tarayıcı doğrulaması (`episode-studio.js`, `personal-studio.js`, `orchestra_cinecode_browser.cjs`):** Mevcut bölüm düzenleyicisinde Orkestra, Trend Radarı ve 2.5D Sahne Motoru panelleri ile beceri gelişim / MCP şablon kontrolleri eklendi ve 22. gerçek tarayıcı senaryosuyla doğrulandı.

## Kodlanan ve sınanan kişisel akış

| Parça | Asıl kaynak |
| --- | --- |
| Alt Meczup sohbeti, bağımsız çoklu pencere, seçili metin ve sade günlük masa | `web/chat-workspace.js`, mevcut sohbet dosyaları |
| Yerel araç provası, sürümlü yaratıcı tercihler ve FTS5 destekli eser hafızası | `studio_preflight.py`, `project_center.py`, `work_context.py` |
| Rues orkestra kademeleri, %99 ücretsiz limit freni, bağımsız JSON denetçi ve sınırlı danışman | `orchestra_ops.py`, `web/episode-studio.js` |
| Dürüst araştırmacı, çoklu kaynak trend/proje önerileri ve onaylı beceri gelişimi | `source_research.py`, `learning_loop.py`, `web/personal-studio.js` |
| Boyalı kare + Cinecode 2.5D sahne motoru, WAV ritim ızgarası, 2 kare onayı, HTML/MP4 ve 6 soruluk jüri | `cinecode_studio.py`, `web/episode-studio.js` |
| Genel OAuth + üretim MCP kapısı (Suno / medya şablonları, oda kapsamı, otomatik medya aktarımı) | `mcp_tools.py`, `web/personal-studio.js` |
| 2–12 dil, gerçek dosyalar, sözlük, türev bağımlılıkları ve incelenmiş ZIP | `episode_package.py` |
| Gerçek JPEG/PCM örnekli sınırlı uzman model görüşü ve telefon kanıtı | `media_review.py`, `phone_deliveries.py` |
| Mevcut oda işleriyle toplu hazırlık, uzun SRT/metin çevirisi ve tek atomik insan incelemesi | `episode_workflow.py`, `episode_translation.py`, `personal_runtime.py` |
| Tam dosya/paket/hesap/metin/saat kararı; mevcut yayın yürütücüleri | `episode_release.py`, `social_posts.py` |
| YouTube ayrı dil izleri, açık son görünürlük, aynı-video kurtarma ve 1/3/7 gün ölçümü | `youtube_languages.py`, `youtube_visibility.py`, `youtube_recovery.py`, `episode_feedback.py` |
| Olay girdileri → özgün tanıtım metni + 720p altyazılı kesit → tek inceleme → yayın takvimi | `episode_promotion.py`, `promotion_production.py` |
| Maliyet/durum, ağır medya sırası, tanı, temizlik ve gerçek boş hedefe yedek dönüşü | `episode_status.py`, `studio_diagnostics.py`, `backup_archive.py` |

Otomatik testler ve tarayıcı senaryoları; gerçek model kalitesi, canlı hesap yetkisi (Suno/YouTube/Instagram/X/TikTok), Android imza/kurulum veya fiziksel MatePad/telefon kabulü yerine geçmez.

## Kodlama bekleyenler

1. `orchestra_ops` %99 ücretsiz frenini ve 3 kademeli model yönlendirmesini `model_usage.reserve()` / canlı Gemini çağrı yoluna isteğe bağlı otomatik kanca olarak bağlamak; `cinecodePane` içine indirmeden anında oynatılan yerel `iframe` önizleyici ve sahne bazlı Flow klip yuvası düzenleyicisi eklemek.
2. YouTube tanıtım Shorts için otomatik çok dil/görünürlük yolu; YouTube dışı kamuya olay adaptörleri, yorum/topluluk akışı ve açık hesap/bütçe yetkili reklam adaptörleri.
3. Diğer platform ölçümleri, eserler arası seri bağlantısı/öğrenmesi ve desteklenen gerçek izleyici dili verileri.
4. YouTube ön yükleme/`publishAt`, küçük resim/seri/oynatma listesi; eksik/başarısız altyazının yeni dosyayla onarımı ve iptal/yedek sonrası ölçüm için yeni kapsamla sürdürme.
5. Android tarafında `network_security_config.xml` ile yalnız yerel ağ/loopback HTTP kısıtı, bağımsız Android medya/OCR (FFmpeg/Whisper), uzun iş/cihaz uykusu toparlanması ve büyük dosyaların (`calisma.js`, `atolye.py`) modüler bölünmesi.

## Dış erişim ve fiziksel kabul (en son toplu aşama)

- Canlı Suno Pro MCP OAuth bağlantısı ve gerçek kredi/telif çıktısı; ileride istenirse Higgsfield veya benzeri üretim MCP’si.
- TikTok doğrudan kamuya yayın için uygun denetlenmiş istemci/hesap erişimi; YouTube/Instagram/X canlı hesap doğrulamaları.
- Gerçek Eşik yağlı boya kareleri + WAV ile 2.5D sahne motorunun yaratıcı kalite kabulü; gerçek Türkçe sesle Whisper ve özgün çeviri/kitap kalitesi.
- 0.83 imzalı APK derlemesi, MatePad/telefon kurulumu, özel yedek geri yükleme ve cihaz uykusu/ağ kesintisi kabulü.

## Sıradaki tek adım

Kullanıcı fiziksel testleri en sona bıraktığı için: ya kalan kod maddelerinden (1. sıradaki canlı model kancası + dahili 2.5D oynatıcı ve/veya 4. sıradaki YouTube `publishAt`/kapak/onarım) devam et, ya da kullanıcı hazır olduğunda 0.83 imzasız→imzalı tek APK adayını çıkarıp toplu MatePad/telefon kabul oturumuna geç. Tek kapsamlı aday ve en son toplu fiziksel kabul kararı korunur; ticari kod eklenmez.
