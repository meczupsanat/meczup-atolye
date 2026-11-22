# GEL-023 · Güncel durum ve kaldığımız yer

22 Kasım 2026. Yalnız kişisel Meczup Atölye; ticari kod kapsam dışı.

## Sabit çalışma

- Dal `feature/GEL-023-global-atolye-083`, [taslak PR #46](https://github.com/meczupsanat/meczup-atolye/pull/46); taban 0.82 dalı. `main` birleştirilmedi.
- Geliştirme sürümü `0.83-test.1`, kod 83, `sanat.meczup.atolye`. Yeni APK/Android derlemesi/imza/fiziksel kabul yok.
- Son tam tarayıcı kanıtı `9b32a41a7694ee100dc2335d90b3c007429f06c1`: [494 Python + 15 Chromium + gerçek 0.64 kaynaklı sentetik geçiş](https://github.com/meczupsanat/meczup-atolye/actions/runs/45027520328).
- Yeni YouTube dil kaynağı `034bde33f72f9523fd008b8271243cfbee60697a`: genel CI [45028666506](https://github.com/meczupsanat/meczup-atolye/actions/runs/45028666506) **501 Python geçti**. [Tam CI](https://github.com/meczupsanat/meczup-atolye/actions/runs/45028662392) üzerinde **501 Python / 15 Chromium / 0.64 örnek geçişi ve kaynak kontrolleri geçti**. Ardından iki küçük dayanıklılık düzeltmesinin kaynak koşusu doğrulanmalı.

## Kodlanan akış

| Parça | Asıl kaynak |
| --- | --- |
| Alt Meczup sohbeti, bağımsız çoklu sohbet ve metin seçimi | `web/chat-workspace.js`, mevcut sohbet dosyaları |
| Yerel yetenek provası, tercih sürümü ve eser hafızası | `studio_preflight.py`, `project_center.py`, `work_context.py` |
| Çok dil, gerçek SRT/dublaj dosyası, terim sözlüğü, bağımlılık, insan incelemesi ve ZIP | `episode_package.py` |
| Gerçek JPEG/PCM örneklerini maliyet sınırıyla modele verme; zaman kodlu öneri ve telefon kanıtı | `media_review.py`, `phone_deliveries.py` |
| Tek iç hazırlık kararı, mevcut oda işleri/çalıştırıcı ve tek toplu insan incelemesi | `episode_workflow.py`, `personal_runtime.py` |
| Tek tam dosya/hesap/metin/saat kararıyla mevcut platform takvimi | `episode_release.py` |
| Yeni açık kapsamda YouTube dil başlıkları ve ayrı SRT izleri, belirsiz POST'u okumayla çözme | `youtube_languages.py`, `youtube_test.py` |
| Gerçek kayıtlı durum/maliyet, ağır medya sırası, tanı/temizlik/yedek dönüşü | `episode_status.py`, `studio_diagnostics.py`, `backup_archive.py` |

Model görüşü insan kabulü değildir. YouTube gizli yükleme ve TikTok gelen kutusu kamuya yayın değildir. Kullanıcı kararı olmadan özgün eser aktarımı, ücretli üretim, yayın veya mesaj test edilmedi.

## Kodlama bekleyenler

1. YouTube kamuya açma/zamanlama, küçük resim/seri bağlantısı ve engellenmiş dil aktarımının yeni kapsamla sürdürülmesi.
2. Instagram yerel dosyasının gerçek yetkili aktarımı; TikTok doğrudan kamuya yayın.
3. Gerçek gönderi kimliklerine bağlı 1/3/7 gün ölçümü, ülke/dil boyutları, deney ve sonraki bölüme kanıtlı öğrenme.
4. Bölüm olaylarından organik kampanya/takvim ve yorum/topluluk akışı; ayrıca açık yetki/bütçeyle ücretli reklam adaptörleri.
5. Uzun metnin zamanlamayı/sözlüğü koruyan parçalı çevirisi ve sınırları önceden maliyetlendirilmiş düzeltme akışı.

Bunlar yalnız canlı test bekleyen tamamlanmış özellikler değildir; geliştirme de gerekir.

## Hesap, çalışma ortamı ve yaratıcı kabul isteyenler

- Suno'nun resmî MCP OAuth'u, gerçek hesap araç şeması/kredi kapsamı ve sonuç dosyası bağı.
- Flow/API ayrımı, güncel model ve gerçek hesap/üretim yetkisi.
- Özgün animasyon/karakter sürekliliği için üretici bağlantısı ve gerçek görsel kabul.
- Yerel Whisper yürütücüsü/model kurulumu, gerçek Türkçe doğruluk; bağımsız Android medya/OCR araçları.
- Kesinti/uyku/ağ ve uzun iş kapasitesi; gerçek yedek; MatePad/telefon/kitap/Eşik/canlı kanal kabulü.

## Ortam kesintisi ve devam kuralı

Yerel çalışma ortamı `unavailable` oldu. Son tam yerel test sonucu okunamadı; başarı uydurulmadı. Son YouTube değişiklikleri GitHub bağlantısından korundu ve CI'ya gönderildi. **GitHub'daki güncel dal kaynak otoritesidir.** Yerel checkout önceki sentetik ebeveyn SHA'larını ve kesinti öncesi kaydedilmemiş dosyaları içerebilir. Temiz checkout/worktree veya gerçek ağaç karşılaştırması kullan; eski index'i güncel uzak dalın üstüne körlemesine yükleme/force push yapma.

Önce güncel dal/CI'yı ve [ayrıntılı GEL-023](GEL-023-bolum-yayin-tanitim-denetim-dongusu.md) son kayıtlarını oku. Sonra yukarıdaki kodlama listesini sürdür. Kullanıcıya bütün proje tarihini yeniden anlattırma. Tek kapsamlı aday ve en son toplu cihaz/yaratıcı kabul kararı korunur.

Son kod düzeltmesi: süresi dolmuş üretimin değişmeyen teslimleri sonradan topluca incelenebilir. Tamamlanan model adımının eski tarifesi yeni fiyata göre geçersizleştirilmez; bekleyen çağrıların sınırları korunur. Yeni negatif model çağrısı testi eklendi; son CI'da doğrulanmalı.

Güncelleme: Tek bölüm kararındaki açık son görünürlük seçimine bağlı, bütün uzak dil izleri hazır olduktan sonra aynı YouTube videosunu kamuya açma ve gelecekteki dış işlemleri durdurma kodu eklendi; yeni CI sonucu bekler. PublishAt ile ön yüklemeli kesin saat planı halen açıktır. 0eb36f1 kaynağında 502 Python geçti, çok odalı tarayıcı senaryosu hata verdi (14/15). CI koşucusu artık başarısız senaryonun ayrıntısını ana günlüğe basar; önce bu hata ve yeni kamuya açma testleri doğrulanmalı.
