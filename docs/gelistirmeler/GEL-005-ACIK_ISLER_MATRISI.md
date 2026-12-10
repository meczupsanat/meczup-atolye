# GEL-005 — Kullanıcının 11 sayfalık eksik işler dökümü: kaynaklı durum matrisi

**Tarih:** 18 Kasım 2026. Bu kayıt **orijinal Word dökümünün geliştirmeye dönüştürülmüş özet/izleme envanteridir; tüm işlerin kodlandığı iddiası değildir.** Orijinal 8 başlık, 8 tablo içerir. Kişisel ve hassas veri veya Word dosyası yüklenmedi. Kayıt içeriği `development_register.ITEMS` ile ilişkilidir.

| Döküm bölümü | Karar/eksik grup | Bugünkü doğru kabul seviyesi | İlgili kayıt |
|---|---|---|---|
| 1 | GEL-001 gerçek 0.64 Eşik / telefon / DOCX / ZIP / şifreli restore | Kurulu sürüm, gerçek kabul **açık** | GEL-001 |
| 1 | GEL-002 Meczup kişisel bağlamı (ticari tanışma/oda kurma hariç) | 0.66'da **mevcut yerel iş/hafıza görünümü + onaylı kişisel ilkeler** kaynak adayı; cihaz kabulü yok | ADR-017, Issue #16 |
| 1 | PR #17 Esin Atlası belgesi; uygulama içi kaynak/atom | 0.66'da **yerel kayıt çekirdeği**, otomatik arama yok | GEL-005-ATLAS |
| 1 | GEL-004 beceri seçme/gerçek tool/method evaluation | 0.65'te **talimat becerisi**, gerçek tool yok | GEL-004, GEL-004-C/D |
| 1/5 | 0.65 Rehber vs skills çakışması | **0.65 skills; 0.66 birleşik aday** (Codex/sürüm kapısı) | VERSIYON-065 |
| 2A | Ajanlar arası tam görev devri ve Meczup karar hatası hafızası | **Kısmi**; yeni ajan/oda yok, canlı devam kontrolü ayrı | DEVIR, HATA-HAFIZA |
| 2B | Eşik Ses ve Yankı gerçek final | **Cihaz/eser kabulü açık** | ESIK, GEL-001 |
| 2B | İz ve Gölge uzak üç kişi, animasyon | **Kısmi**; final video render yok | IZ-GOLGE, UZAK-EKIP |
| 2B | Kitap / OCR / mizanpaj | **Kısmi / sonraki iş** | MEZCUP-KITAP, OCR |
| 2B | Video final render ve sesin anlamlı analizi | **Kodlanmadı / kısmi PCM** | RENDER, SES-ASR |
| 2C | Fırsat/yarışma takibi, ChatGPT bülteni, YouTube ölçüm döngüsü | **Kısmi/bağlantısız** | FIRSAT, BULTEN, YOUTUBE-OLCUM |
| 3 | Skill otomatik seçim, tool izinleri, kalite, yedek ve WebView | **Değerlendirme borcu** | PR-19, GEL-004-C/D |
| 4 | Esin kaynak türü, konum, ayrı fikir, benzerlik, eski deney | **Atlas kaynak adayı**; gerçek dış içerik okuma yok | GEL-005-ATLAS, PR-17 |
| 5 | Eski PR #2–#9 ve GitHub kaynak/CI/cihaz doğruluk farkı | **Codex fark incelemesi açık** | PR-2-9, GEL-005-MATRIX |
| 6 | Başka modeller/MCP/medya/uzak ekip/masaüstü/finans | **Uzun vade / uygun yasal ve teknik izinle** | ilgili kayıtlar |
| 6 | Çok kullanıcılı ticari ürün ve canlı broker | **Bilinçli erteleme**; kişisel koddan ayrı | TICARI, KASA |
| 7 | Karar → kayıt → PR → test → gerçek kabul izleme | **Yerel kanıt/engel defteri kod adayı**; GitHub API senkronu yok | GEL-005-MATRIX |
| 8 | Sürüm çatışması / Codex incelemesi / Rehber / gerçek kabul / Atlas / learning / Eşik | **Geliştirme ve kabul sıralaması saklandı** | GEL-001/002/004/005, Issue #20 |

**Tam kaynak metni:** [Kullanıcının 11 sayfalık Word değerlendirmesi — düz metin arşivi](GEL-005-KULLANICI-DOKUMU-2026-11-18.md). Bu tablo kaynak metnin uygulanabilir alt işlere ayrılmış durum envanteridir; ikisi birlikte okunur.\n\n**İlk güvenilir etiketler:** `source_candidate_066` (yeni kaynak), `source_candidate_065` (önceki kaynak), `device_pending`, `needs_review`, `partial`, `not_implemented`, `live_unverified`, `deferred`. Bunlar birbirinin yerine geçmez. Testlerin başarı kaydı belli commit/CI run'a bağlı; *sürüm test edildi* ifadesi fiziksel cihaz kabulü değildir.

**Kararları koruma:** `main` kontrol, GEL-001 gerçek test, 0.65/0.66 adayları, #17 araştırma ve #2–#9 tarihsel PR'lar kendi statülerinde kalır. Bir durumun kaydı, yeni ana dal veya yayın izni vermez.
