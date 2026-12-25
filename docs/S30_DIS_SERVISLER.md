# S30 — Dış servis bağlantıları envanteri (5 Aralık 2026)

Kaynak: kod taraması (`tablet/sunucu`), SON_HAL 8b S30 ve 8c D14/D15. Tablo sahibe bir kez gösterildi.
Kural (K17): her bağlantı bir kez kurulur, kalıcıdır, gizli kasada durur; gönderim/yayın/para S2 gereği onaylıdır.

## A. Bugün bağlı ya da kodlu

| Oda | İş | Servis | Durum | İzin kapsamı |
| --- | --- | --- | --- | --- |
| Sosyal Medya | Bölüm/Shorts yükleme, yorum, dil | YouTube Data API | Bağlı | `youtube.upload`, `youtube.force-ssl` |
| Analiz Masası | Ölçüm, karne | YouTube Analytics | Bağlı | `yt-analytics.readonly` |
| Sosyal Medya | Gönderi, Reels, yorum | X, Instagram (Reels + yorum), TikTok (gelen kutusuna taslak) | Bağlı | platform başına OAuth |
| Pazarlama | Reklam/gelir raporu | Google Ads, AdSense | Bağlı (rapor) | yalnız okuma |
| İş Birlikleri | Gelen kutusu okuma | Gmail | Bağlı | `gmail.readonly` |
| Tümü | Gece yedeği | Google Drive | Bağlı | `drive.file` (yalnız Atölye'nin dosyaları) |
| Tümü | Ajanlar, Meczup | Gemini (ücretsiz + ücretli anahtar); Claude/OpenAI/Ollama seçenek | Bağlı | API anahtarı |
| Müzisyen | Müzik üretimi | Suno (resmî MCP) | Kodlu (erken erişim) | OAuth, Müzisyen odasına bağlı |
| Görsel ve Kurgu | Dublaj/ses efekti | ElevenLabs | Kodlu (Atölye isterse) | API anahtarı |
| Finans | Piyasa serileri | Coinbase, FRED, ECB | Bağlı | anahtarsız |
| Tasarı | Kaynak araştırma | Crossref | Bağlı | anahtarsız |
| Tümü | Telefon, bilgisayar istasyonu | Tailscale | Kodlu | cihaz eşleştirme |
| Tümü | Hata/kabul taslakları | GitHub Issues (D14f) | **Yeni kodlandı** | ince ayarlı belirteç, tek depoda Issues yazma |
| Görsel ve Kurgu | Dış video üretimi (Higgsfield vb.) | Herhangi bir MCP aracı (D14e) | **Yeni kodlandı** | MCP sunucusunun kendi izni |

## B. Eksikler — iş → servis → gerekçe / maliyet / izin

| # | Oda · iş | Servis | Gerekçe | Maliyet | İzin kapsamı (en dar) | Öneri |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | İş Birlikleri · sponsor ve iş yazışması | Gmail taslak + gönderim | Bugün yalnız okuyor; yanıt taslağını Atölye yazar, **gönderim her zaman onaylı** (S2) | 0 | `gmail.compose` (taslak ve onaylı gönderim) | Ekle |
| 2 | Yazı Atölyesi · öbür kitabın taslakları ve notları | Drive/Docs okuma | `drive.file` yalnız Atölye'nin dosyalarını görür; Drive'daki taslaklar içe alınamıyor (Docs → metin, PDF → D14b) | 0 | `drive.readonly` (yalnız okuma) | Ekle |
| 3 | Analiz Masası · özel günler ve gündem | Google Takvim | Meczup'un özel gün/gündem paylaşımı ve teslim tarihleri; okuma + Atölye'nin kendi takvimine etkinlik | 0 | `calendar.events` (ayrı "Meczup" takvimi) | Ekle |
| 4 | Sosyal Medya · Facebook Sayfası | Meta Graph (Sayfa) | Instagram ile aynı Meta bağlantısı; Reels/gönderi aynı kararla iki yere | 0 | `pages_manage_posts`, `pages_read_engagement` | Ekle |
| 5 | Sosyal Medya · Threads | Threads API | Aynı Meta uygulaması; metin/şiir paylaşımı için doğal yer | 0 | `threads_basic`, `threads_content_publish` | Ekle |
| 6 | Finans · BIST 100 ve TCMB serileri | TCMB EVDS (ya da resmî EVDS-MCP) | D15: anahtarsız resmî kaynak yok; EVDS ücretsiz hesap + kişisel API anahtarı | 0 | API anahtarı (yalnız okuma) | Ekle |
| 7 | Müzisyen · dağıtım (Spotify, Apple Music…) | Spotify for Artists / dağıtımcı | Herkese açık yükleme API'si yok | — | — | **Gerekçeli elle**: Atölye paketi (WAV, kapak, künye, söz) hazırlar, yükleme sende |
| 8 | Görsel ve Kurgu · Google Flow | Flow | API yok (S26) | — | — | Elle kalır (Atölye istemi ve yerleşimi kendisi yapar) |
| 9 | Tümü · güncelleme akışı (Sonraki tur) | GitHub (D14f belirtecine ek) | İlk kurulumdan sonra; dal/PR izni gerektirir | 0 | `contents` + `pull_requests` (tek depo) | **Sonraya** (kurulum sonrası karar) |

## C. Kabulde bakılacaklar
- Google OAuth uygulaması "Test" yayın durumundaysa yenileme belirteçleri 7 günde düşer; mevcut YouTube/Gmail/Drive bağlantısının haftalar sonra hâlâ çalıştığı S17 sırasında görülmeli (çalışmıyorsa uygulamanın "Üretimde" durumuna alınması gerekir; kişisel kullanımda doğrulama istemeyen kapsamlar tercih edildi).
- 1–3 aynı Google bağlantısına ek kapsam olarak gelir (yeniden onay ekranı bir kez); 4–5 mevcut Meta bağlantısına ek izin.

## D. Sahibin kararı (5 Aralık 2026, 10:11)
"Önerdiklerin ile devam edelim": **1–6 eklenecek** (Gmail taslak + onaylı gönderim, Drive/Docs okuma, Google Takvim, Facebook Sayfası, Threads, TCMB EVDS); **7–8 gerekçeli elle** (dağıtım paketi Atölye'de hazırlanır, yükleme sahipte; Flow elle); **9 kurulumdan sonraya**. Uygulama sırası SON_HAL 8d'de: D11 → D12 → **S30 bağlantıları** → D9 + D16 → D13 → D1. Her bağlantı K17 (bir kez kur, kalıcı, gizli kasada), gönderim/yayın S2 (onaylı); 1–3 mevcut Google bağlantısına ek kapsam (yeniden onay bir kez), 4–5 mevcut Meta bağlantısına ek izin, 6 için EVDS ücretsiz hesap + API anahtarı (BIST 100 serisi bağlanınca `finance_desk`'e eklenir). 7 için dağıtım paketi (WAV, kapak, künye, söz) Müzisyen odasının çıktısı olarak eklenir.

## E. Uygulama (5 Aralık 2026, PR #49 · SON_HAL 8e S30-1…7)
| # | Durum | Nerede |
| --- | --- | --- |
| 1 Gmail | **Kodlandı** — taslak Gmail'de, gönderim yalnız sahibin "Gönder"iyle (K4 kaydı) | `dis_servisler.py` · Bağlantılar → Dış servisler |
| 2 Drive/Docs | **Kodlandı** — ara + esere al; metni olmayan eserde ilk metin sürümü | aynı panel |
| 3 Takvim | **Kodlandı** — daha dar izin: `calendar.app.created` + `calendar.events.readonly`; "Meczup" takvimi + günlük özet satırı | yayın işçisi, saatte bir |
| 4 Facebook Sayfası | **Kodlandı** — ayrı platform, kendi metni ve kendi yayın kaydı (24 Aralık, ADR-039; önceden Instagram'ın kopyasıydı) | `pages_manage_posts` |
| 5 Threads | **Kodlandı** — ayrı OAuth; ayrı platform, kendi metni (24 Aralık, ADR-039; önceden X'in kopyasıydı); 500 karakter üstü gitmez | `social_accounts` + `dis_servisler` |
| 6 TCMB EVDS | **Kodlandı** — BIST 100; anahtar `key` başlığında, kaydetmeden önce bir kez denenir | `finance_desk` |
| 7 Dağıtım | **Gerekçeli elle** — Atölye paketi hazırlar (ses, kapak, künye, söz), yükleme sahipte | Müzisyen odası çıktısı |
| 8 Flow | **Elle kalır** (API yok) | S26 |
| 9 GitHub dal/PR | **Kurulumdan sonra** | sahibin kararı |

Kabulde: S29 adımı `s30-baglantilar` (izinleri bir kez genişlet, Threads'i bağla, EVDS "Kaydet ve dene"; bir hafta sonra Google bağlantısı hâlâ çalışıyor mu — C).
