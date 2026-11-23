# GEL-023 · Güncel durum ve devam noktası

23 Kasım 2026. Yalnız kişisel Meczup Atölye; Ticari Atölye kapsam dışı. Ayrıntılı gereksinim ve tarihsel hata kanıtları [ana GEL kaydındadır](GEL-023-bolum-yayin-tanitim-denetim-dongusu.md).

## Son doğrulanan kaynak

- Dal `feature/GEL-023-global-atolye-083`, [taslak PR #46](https://github.com/meczupsanat/meczup-atolye/pull/46); taban 0.82 dalı. `main` birleştirilmedi.
- Geliştirme `0.83-test.1`, kod 83, `sanat.meczup.atolye`. **İmzasız APK derlendi (not signed); imza ve fiziksel MatePad/telefon kabulü henüz yok.**
- Doğrulanan kod kaynağı `61db57c6a212da8acdde2ecd7c2c627fe4681ef7`, Git ağacı `16136dd48eef7e47313e86bb64a48d6eebbf71f5`.
- [Tam CI (0.83 GEL-023 validation #45218519387)](https://github.com/meczupsanat/meczup-atolye/actions/runs/45218519387) ve [PR Python/bellek kontrolü #45218537319](https://github.com/meczupsanat/meczup-atolye/actions/runs/45218537319): **610/610 Python ve 22/22 gerçek Chromium tarayıcı senaryosu başarılı**. Gerçek 0.64 kaynaklı sentetik geçiş, JavaScript, proje belleği/kişisel kapsam ve Node bekleme kontrolleri geçti.
- [0.83 imzasız Android APK derlemesi #45217160875](https://github.com/meczupsanat/meczup-atolye/actions/runs/45217160875) (`7afdb66`, `tablet/sunucu` ve `tablet/app` ağacı `61db57c` ile birebir aynı): Gradle 8.9 + Chaquopy 3.12 + yeni `network_security_config.xml` + `zipalign` başarılı; `meczup-unsigned-build` çıktısı hazır (imzalanmadı).

## 23 Kasım’da tamamlanan tüm kod adımları

1. **Çeviri kilit yarışı çözümü (`personal_runtime.py`):** Önceki koşudaki `awaiting_review` boş kilit çakışması çözüldü ve eşzamanlı regresyon testi eklendi.
2. **Rues Orkestrası + Canlı %99 Fren Kancası (`orchestra_ops.py`, `model_usage.py`):** 3 kademeli model seçimi, sınırlı Danışman, `E1–E3 × R1–R3` doğrulama matrisi, bağımsız JSON denetçi, 5 satırlık özet rapor ve `model_usage.reserve()` içinde canlı Gemini çağrılarından hemen önce atomik çalışan %99 ücretsiz fren kancası eklendi.
3. **Dürüst Araştırmacı, Trend Radarı, Uzmanlaşma ve FTS5 Hafıza (`source_research.py`, `learning_loop.py`, `work_context.py`):** *"Kaynak ne diyor / Benim yorumum"* ayrımı, çoklu kaynaktan onaylı trend/proje önerileri, iş sonrası onaylı beceri gelişim adayları ve SQLite FTS5 karma hafıza araması eklendi.
4. **Boyalı Kare + Cinecode 2.5D + Flow Hibrit Motoru ve Dahili Oynatıcı (`cinecode_studio.py`, `web/episode-studio.js`):** 16-bit PCM WAV ritim ızgarası (`beat_grid`), mevcut yağlı boya kareleriyle 2.5D hareket, `update_scenes` ile sahne düzenleme ve **Flow MP4/WebM klip yuvası** (aynı atomik `.part` −14/−16 LUFS FFmpeg kurgusunda birleşir), zorunlu 2 kare tarz onayı, MatePad WebView içinde anında çalışan yalıtılmış `<iframe sandbox="allow-scripts">` 2.5D oynatıcı ve 6 soruluk bağımsız görsel jüri eklendi.
5. **Genel OAuth + Üretim MCP Kapısı (`mcp_tools.py`, `backup_archive.py`):** OAuth PKCE (yalnız bellekte belirteç), resmî Suno MCP (`https://api.suno.com/mcp`) ve genel medya MCP şablonları (Higgsfield vb. için hazır), oda/ajan kapsamı, açık `allow_production` izni, dönen medyanın esere otomatik aktarımı ve yedek dönüşünde dış üretim izninin otomatik duraklatılması eklendi.
6. **YouTube Yaşam Döngüsü Tamamlaması (`youtube_test.py`, `youtube_extras.py`):** Ön yüklemeli zamanlı yayın (`publishAt`), küçük resim (`<= 2 MB` JPEG/PNG), yineleme korumalı oynatma listesi/seri ekleme (`playlistItems`), başarısız/durmuş tek dil altyazısının yeni incelenmiş SRT ile onarımı ve kesinti/yedek sonrası ölçümün kalan dönemlerden sürdürülmesi eklendi.
7. **Çapraz Eser Seri Öğrenmesi, Çoklu Platform Büyüme, Topluluk ve Reklam Koruması (`growth_studio.py`, `episode_promotion.py`, `promotion_production.py`):** Seri bağlantısı ve SHA-doğrulanmış çapraz bölüm öğrenmesi (`Performans Analisti` bağlamına bağlı), X ve Instagram canlı olay adaptörleri, YouTube Shorts özel yükleme yolu, eksik veriyi sıfır saymayan ve ülkeyi dil yerine koymayan çoklu platform ölçümleri, onaylı topluluk yanıt taslakları (otomatik göndermez) ve harcamasız bütçe tavanlı reklam planı (yedek dönüşünde duraklatılır) eklendi.
8. **Android Ağ Güvenliği Sertleştirmesi (`network_security_config.xml`, `AndroidManifest.xml`):** Uygulama genelindeki açık HTTP kaldırılıp yalnız `127.0.0.1` ve `localhost` ile sınırlandırıldı; imzasız Android derlemesinde doğrulandı.

## Fiziksel cihaz, canlı hesap ve yaratıcı kabul (en son toplu aşama)

Otomatik testler (610 Python, 22 Chromium ve imzasız APK derlemesi) aşağıdaki gerçek dünya kabullerinin yerine geçmez:
- 0.83 APK’sının yerel özel anahtarla imzalanıp MatePad/telefona kurulması, özel yedekten geri yükleme ve cihaz uykusu/ağ kesintisi testi.
- Canlı Suno Pro MCP OAuth bağlantısı (ve istenirse Higgsfield vb. üretim MCP’si), YouTube/Instagram/X/TikTok canlı hesap izinleri.
- Gerçek Eşik yağlı boya kareleri + WAV ile 2.5D/Flow hibrit kurgunun yaratıcı değerlendirmesi; gerçek Türkçe sesle Whisper ve şiir/kitap/çeviri kalitesi.
- İleride (0.83 kabulü sonrası) bağımsız Android FFmpeg/Whisper paketleme değerlendirmesi ve büyük dosyaların (`calisma.js`, `atolye.py`) modüler bölünmesi.

## Sıradaki tek adım

Kullanıcı fiziksel testleri en sona bıraktığı için: hazır olduğunda `45217160875` koşusundaki `Meczup_Atolye_0.83-test.1_aligned-unsigned.apk` çıktısını yerel imza anahtarıyla imzalayıp tek toplu MatePad/telefon ve gerçek eser kabul oturumunu yürüt. Kabul tamamlanmadan `main`e birleştirme yapılmaz; ticari kod eklenmez.
