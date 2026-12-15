# GEL-022 · İlk kayıttan güncel kişisel koda kapsam eşlemesi

21 Kasım 2026. Kaynak tabanı `165158c4ab552d276dad83272658c1f5f2ff74ac`. İlk kararlar, tarihsel durum raporları, 11 sayfalık özgün döküm, toplu talimat ve GEL-001…021 birlikte ele alındı. **349 ifade / 74 belge** araması; eski “yok/sonraki” cümleleriyle proje yönergelerini de içerir. Bu sayı 349 yeni özellik veya tamamlanan iş sayısı değildir. Eski eksiklerin bir kısmı 0.81’den önce uygulanmıştı.

[Makine okunur kapsam ve tarihsel ifade dizini](GEL-022-kapsam.json) her ifadenin dosyasını, taban revizyondaki satırını ve metnini korur. Ticari ürün notları kişisel uygulamaya taşınmaz. Kullanıcı delilleri `development_evidence` içinde korunurken kaynak durumları yeni tohum kaydıyla güncellenir.

| Kişisel gereksinim | Güncel kod | Doğrulama dosyası |
| --- | --- | --- |
| İlgili eski karar, kişisel ilke, yöntem ve onaylı beceri | `tablet/sunucu/work_context.py`, `tablet/sunucu/autonomous_model_bridge.py`, `tablet/sunucu/meczup_dialogue.py` | `tablet/test/test_gel022.py`, `tablet/test/test_agent_skills.py` |
| Süreli Meczup → oda → ajan → dosya → tek insan teslimi | `tablet/sunucu/personal_runtime.py`, `tablet/sunucu/atolye.py`, `tablet/sunucu/autonomous_steps.py` | `tablet/test/test_gel022.py`, `tablet/test/integrated_production_browser.cjs` |
| Metin, zaman, kaynak, codec, hata dersi ve kullanıcı denetimli beceri | `tablet/sunucu/production_quality.py`, `tablet/sunucu/learning_loop.py`, `tablet/sunucu/delivery_review.py` | `tablet/test/test_gel022.py`, `tablet/test/test_autonomous_draft_reviews.py` |
| Sohbet talimat değildir; seçili kesit, doğrudan oda/ajan ve eski onay ret | `tablet/sunucu/instruction_snippets.py`, `tablet/sunucu/meczup_plans.py`, `tablet/sunucu/phone_deliveries.py` | `tablet/test/test_instruction_snippets.py`, `tablet/test/test_phone_deliveries.py`, `tablet/test/integrated_production_browser.cjs` |
| Sade ana giriş, hedef/işler, gerektiğinde araçlar, Bugün ve karar kutusu | `tablet/sunucu/web/personal-studio.js`, `tablet/sunucu/web/masa.js`, `tablet/sunucu/studio_automation.py` | `tablet/test/personal_studio_browser.cjs`, `tablet/test/project_center_browser.cjs` |
| Görülen içerik, SHA/konum, gözlem/benzerlik; videoyu izlemiş saymama | `tablet/sunucu/source_research.py`, `tablet/sunucu/inspiration_atlas.py`, `tablet/sunucu/studio_automation.py` | `tablet/test/test_gel022.py`, `tablet/test/test_gel009.py` |
| Seçili dış bülteni tekrarsız alma, kaynak rutini ve ölçümden hipotez | `tablet/sunucu/source_research.py`, `tablet/sunucu/work_reporting.py`, `tablet/sunucu/opportunities.py` | `tablet/test/test_gel022.py`, `tablet/test/test_gel022.py` |
| Gerçek PCM analiz/dönüşüm, isteğe bağlı ASR, mevcut insan dökümü hizalama | `tablet/sunucu/local_studio_tools.py`, `tablet/sunucu/media_adapters.py`, `tablet/sunucu/kurgu_subtitles.py` | `tablet/test/test_gel022.py`, `tablet/test/test_media_adapters.py`, `tablet/test/kurgu_media_browser.cjs` |
| Mevcut WebM + sahne görselleri/ses/insan SRT’siyle uzun MP4 ve reçete | `tablet/sunucu/local_studio_tools.py`, `tablet/sunucu/scene_registry.py`, `tablet/sunucu/kurgu_webm_archive.py` | `tablet/test/test_gel022.py`, `tablet/test/kurgu_webm_browser.cjs` |
| Mühürlü asıl değişmeden metin sürümü, italik/dize, A5 prova ve OCR | `tablet/sunucu/local_studio_tools.py`, `tablet/sunucu/document_word.py`, `tablet/sunucu/project_center.py` | `tablet/test/test_gel022.py`, `tablet/test/test_project_center.py` |
| Gemini, kayıtlı OpenAI/Claude, bütçeli ses, seçili MCP okuma | `tablet/sunucu/model_gateway.py`, `tablet/sunucu/mcp_tools.py`, `tablet/sunucu/model_usage.py`, `tablet/sunucu/paid_requests.py` | `tablet/test/test_gel022.py`, `tablet/test/test_model_usage.py` |
| Suno/Flow dış üretim/maliyet, Lyria, platform taslak/API/hesap ve paket | `tablet/sunucu/production.py`, `tablet/sunucu/production_results.py`, `tablet/sunucu/music_generation.py`, `tablet/sunucu/social_posts.py` | `tablet/test/test_gel022.py`, `tablet/test/test_gel022.py`, `tablet/test/test_workflow_operations.py` |
| A/B/C dosya devri, süreli dar uzak araç, HTTPS, iptal ve insan teslimi | `tablet/sunucu/remote_tools.py`, `tablet/uzak_arac.py`, `tablet/sunucu/project_center.py` | `tablet/test/test_gel022.py`, `tablet/test/test_project_center.py` |
| Kaynaklı analiz, tarihsel test, sanal emir ve ekstre; gerçek emir ayrı karar | `tablet/sunucu/finance_audit.py`, `tablet/sunucu/paper_broker.py`, `tablet/sunucu/paper_portfolio.py` | `tablet/test/test_gel022.py`, `tablet/test/test_finance_audit.py` |
| Eski veri, doğrulanmış şifreli akış, boş hedef restore ve sır/izin temizliği | `tablet/sunucu/archive_stream.py`, `tablet/sunucu/backup_archive.py`, `tablet/sunucu/yedekle.py` | `tablet/test/test_gel022.py`, `tablet/test/test_backup_archive.py`, `tablet/test/migrate_064.py` |
| Windows/macOS/Linux Python ortamı ve taşınabilir başlatıcı | `tablet/kurulum.py`, `tablet/kurulum.cmd`, `tablet/kurulum.sh`, `tablet/baslat.cmd`, `tablet/baslat.sh` | `tablet/test/test_gel022.py` |

## Kapanışın doğru anlamı

Kaynakta bir yolun bulunması canlı erişim, sanatsal kalite veya kurulum kabulü değildir. Test sonuçları [0.82 kaydında](../surumler/0.82-test.1.md) ayrı tutulur. 435 Python testi, 11 tarayıcı senaryosu ve örnek 0.64 geçişi aynı kaynakta geçti.

- **Programlanabilir kişisel yollar:** Yukarıdaki gruplar ve kayıtlı geliştirme kimlikleri kaynak/test karşılığına bağlandı. Mevcut tamamlanan iş yeniden yazılmadı.
- **Yerel bağımlılıklar:** Android’de FFmpeg/Tesseract/whisper-cli/model dosyası varsayılmaz. Araç yoksa gerçek engel, bilgisayarda dar yürütücü ve elle süren yol var. Bilgisayarın çevrimiçi kalması 24 saat hizmet garantisi değildir.
- **Dış sağlayıcılar:** Hesap/OAuth/API kotası, güncel tarife ve platform erişimi kurulumdan sonra doğrulanır. Suno/Flow için resmî programatik hesap yetkisi olmadan sahte API yazılmadı; mevcut brief/dışarıda üretim/dosya ve kredi mutabakatı yolu korunur.
- **Üretim kalitesi:** MP4, gerçek görsellerden üretilen videodur. Bu kod yapay zekâ animasyon veya bütün eserin sanatsal kabulü iddiası değildir. Türkçe OCR/ASR ve karakter sürekliliği gerçek varlıkla insan incelemesi bekler.
- **İzinli MCP alt kümesi:** modern HTTP/JSON ve SSE tam sonuç, izinli okuma araçları, şema/başlık/süre/boyut; eski protokol/stdio/sampling/MRTR/yazma desteklenmez.
- **Finans:** Tarihsel ve sanal işlem kodu var. Canlı para/emir ve barındırılan 24 saat broker, eski talimatta da ayrı yetki/kabul sınırıdır. Bu görev gerçek emir yetkisi vermez.
- **Ticari Atölye:** Hesap/ödeme/reklam/SaaS/tanışma/oda kurma kodu yok, kapsam dışında.

“Eksik kalmadı / %99 hazır” ancak teknik testler, cihaz davranışı ve gerçek yaratıcı eser kabulü ayrı ayrı kanıtlandığında söylenebilir. Bu geliştirme listesi bu ayrımı silmez.
