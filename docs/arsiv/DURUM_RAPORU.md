# Meczup Atölye — kapsam ve doğrulama raporu

**22 Kasım 2026 · Kişisel 0.82** — [İmzalı aday, toplu testler ve tek cihaz kabulü](../surumler/0.82-test.1.md). [Taslak PR #45](https://github.com/meczupsanat/meczup-atolye/pull/45). Aşağıdaki tarihli kayıtlar önceki sürümlere aittir.

## 16 Kasım 2026 — toplu geliştirme teslimi / 0.63-test.1

Ana plan, kullanıcının dosyasıyla byte düzeyinde aynı
[TOPLU_GELISTIRME_PLANI.md](../TOPLU_GELISTIRME_PLANI.md). Uyumlu taban PR #7 /
`1808d156e70d592c37eed2fe40b432a91ebffcdb`; PR #1–#6 bu zincirde bulunur.
Yeni ortak dal `codex/toplu-gelistirme`. Son kontrolde önceki yedi PR açık ve
birleşmemiştir; baş commit'leri değiştirilmedi. `main` güncellenmedi.

Bu bölümdeki yeni kod/test kanıtının commit'i:
[3712504ce7813c71ffb1eaf97247a50eb94c46a0](https://github.com/meczupsanat/meczup-atolye/commit/3712504ce7813c71ffb1eaf97247a50eb94c46a0).
Nihai APK kaynak commit'i ve SHA-256, teslimin derleme manifestinde ayrıca yer
alır; rapor sabitleme commit'i kodu değiştirmez. Tek aday: `sanat.meczup.atolye`,
versionCode **63**, sürüm **0.63-test.1**, ARM64 + x86_64. Özgün imza anahtarı
ve güvenli imzalama secret'ları bu ortamda yoktur: aday **imzasızdır**.
Kurulu sürümün üzerine kurulabilir sayılmaz; aynı anahtarla imzalama ve sertifika
eşleştirmesi gerekir. Mevcut kurulum kaldırılmamalı, önce ZIP yedeği alınmalıdır.

### Tamamlanan kullanıcı akışları ve kabul kanıtı

Tablodaki bütün kod/test dayanakları yukarıdaki ortak kanıt commit'ine aittir.
“Çalışıyor” yerel otomatik kanıttır; yeni adayda fiziksel veya canlı kabul
yapıldığı anlamına gelmez. Günlük adımlar [kullanım kılavuzunda](../../tablet/TOPLU_KULLANIM.md),
birlikte yapılacak kısa kontrol [MatePad listesinde](../../tablet/MATEPAD_TOPLU_KABUL.md).

| Aşama / kabul | Durum, sonuç ve kullanıcı etkisi | Dosya / test kanıtı | Fiziksel veya canlı bağımlılık |
| --- | --- | --- | --- |
| 0 — ortak iz / sürüm / onay | Çalışıyor. Eser–görev–işlem–kaynak aralığı–dosya/sürüm–denetim–karar–yayın taslağı eski kayıtlarla birlikte açılır. Yeni çok dosyalı teslim ana çıktı/ek/kaynak/altyazı/kapak ve hakları özetle sabitler. Paket değişince eski telefon incelemesi geçersizdir. Bağımsız denetimi biten sürüme yeni ek sokulamaz; yeni sürüm gerekir. Eksik ek/hak kontrolüyle onaylı yayın paketi oluşturulmaz. | `project_center.py`, `company_ops.py`, `delivery_review.py`, `phone_deliveries.py`; `test_project_center` **10**, eski telefon/Eşik regresyonları | Yeni çok dosyalı ekranın cihaz kabulü bekliyor. Eski 0.59 telefon kanıtı korunur. |
| 0 — yedek / taşıma | Çalışıyor. Sürümlü manifest, tüm dosyalar için SHA-256, SQLite bütünlüğü, alan tahmini, prova ve boş hedefe atomik kurulum. Eski ZIP açılır. AES-256-GCM/PBKDF2 özel yedek, yanlış parola/bozulma reddi. Sırlar ve eşleştirme dışarıda; geri yükleme dış işleri durdurur, paylaşım kararlarını iptal eder. Yerel ücretli ham sonuç kurtarılmadan eksik yedek alınmaz. | `archive_crypto.py`, `backup_archive.py`, `yedekle.py`, `local_exports.py`, Android import köprüsü; `test_archive_safety` **6** + `test_backup_archive` **2**, medya kurtarma testleri | Desktop standart crypto ve şifreli roundtrip geçti. Android Java Cipher/parola seçicisi ve boş test cihazına geri yükleme cihazda doğrulanmalı. |
| 1 — gündelik iş / erişilebilirlik | Çalışıyor. Ana ekrandan Eserler → eser iki gezinmedir. Sıradaki karar/iş, dosya/sürüm/özet, sonuç ve değerlendirme aynı eserde. Toplu yükleme, iptal, dosya arama, metin farkı, zaman kodlu yorum→görev var. Aynı yükleme yanıtı kaybolursa dosya tekrarlanmaz. Form hatada kalır; başarılı yenilemede kaydırma korunur. Yerel kullanım ölçümü başlangıçta kapalıdır. | `web/project-center.js`, `web/calisma.js`, `stil.css`, `atolye.py`; `project_center_browser.cjs`, yükleme/yorum testleri | 390 px telefon ve 1024 px yatay görünüm, %200 metin, klavye/odak, uzun ad tarayıcıda geçti. MatePad WebView/dokunma ayrıca. |
| 1 — KURGU-03 P0 | Çalışıyor. Önce plan okunur; A/B/C yalnız eşsiz onaylı özet eşleşmesinde dolar. Belirsiz A boş kalır. Ters A/C ve çift dosya POST'tan önce açıklanır, sunucu denetimi sürer. | `web/kurgu.js`; genişletilmiş `kurgu_media_browser.cjs`, `test_kurgu_roughcut` | Önceki cihazda sunucu uyarısı kanıtlı; yeni otomatik eşleme cihazda doğrulanmalı. |
| 2 — Eşik zinciri | Çalışıyor. Onaylı ses v2 / 03–15 sn → kurgu/video ve aynı aralıkla 0–12 sn altyazı → telefon v1/v2 ve dosya önizlemesi → tek güncel onay → ayrı onaysız yayın taslağı → doğru ana sürüm/bütün eklerle ZIP. Yanlış ses/sürüm/aralık engellenir. | `kurgu_subtitles.py`, mevcut `delivery_lineage.py`; `test_esik_acceptance` **7**, `test_batch_acceptance`, `esik_acceptance_browser.cjs` | Gerçek Eşik ses/video dosyası cihazda. Kaynak bağı kalite veya işitsel uyumun otomatik ispatı değildir. İlk fiziksel kabul budur. |
| 2 — İz ve Gölge | Çalışıyor / kalite kabulü ayrı. Üç ayrı sentetik ses, kullanıcı A/B/C eşlemesi, gerçek kesitlerle sesli kaba kurgu ve kartlı önizleme; düzenlenebilir döküm/altyazı/zaman çizelgesi/medya seçilerek bölüm paketi. Kaynak özetine bağlı sahne kartında zaman, konuşmacı, referans, prompt/varyant ve inceleme notu var. | `kurgu_roughcut.py`, `project_center.py`, dosya hak etiketleri; `test_batch_acceptance`, eski KURGU-03 ve medya tarayıcı testleri | Üç gerçek katılımcı kaydı, konuşmacı izinleri, anlaşılabilirlik/geçiş/ritim/görsel kalite cihazda ve insan incelemesinde. Otomatik kişi tanıma/klonlama yok. |
| 2 — Meczup | Çalışıyor. TXT/DOCX/PDF seçili alan → değişmez metin sürümleri/fark → ayrı inceleyici ve üslup/hak notuyla redaksiyon → düzenlenebilir DOCX ve okunabilir HTML. Yeniden açılışta önceki kaynak/sayfa/özet korunur. PDF metin katmanı, en çok 20 sayfa, ilerleme/iptal ve kısmi okuma kaydı vardır. Eser/seri profil geçmişi sürümlenir. | `project_center.py`, `requirements.txt`, APK'da pypdf; `test_project_center`, gerçek örnek PDF'li `test_batch_acceptance`, `project_center_browser.cjs` | Gerçek yazı işi/edebî kalite ve Android PDF seçicisi kabulü ayrı. OCR, baskı mizanpajı ve otomatik edebî kalite yok. |
| 2 / 6 — ASR ve biçim desteği | Adaptör testte çalışıyor. Türkçe dil seçimi, yalnız tek WAV için süreli paylaşım, ayrı model/adet/bilinmeyen maliyet önizlemesi ve üretim onayı; yetersiz/üst sınırı bilinmeyen bütçede çağrı yok. Ham sonuç diske önce yazılır; kayıt hatası kurtarması yeni üretim yapmaz. Ücretsiz elle döküm hizalama yolu korunur. | `media_adapters.py`, `model_usage.py`, `project_center.require_share`; `test_media_adapters` **7** (eşzamanlılık, yanıt kaybı, iptal/süre, bütçe, kayıt arızası, şema) | Gerçek Türkçe doğruluk, model hesabı/kota/fiyat kullanıcı işlemi gerekiyor. Testte gerçek ses/hesap gönderilmedi. WAV 16-bit PCM yerelde; MP3/M4A/FLAC özgün dosya+editör/WAV türevi yolu. |
| 2 / 6 — video / dış üretim | Kısmen var; izinli elle yol tamam. Mevcut video cihaz kodekiyle oynatılır; yerel kaba kurgu sesli kart önizlemesidir. Final video/animasyon rendererı APK'da yok. Medya+zaman çizelgesi/brief editör paketidir. Flow/Suno mevcut teklif/brief → dışarıda elle üret → sonuç dosyasını doğru işleme alma yolunu kullanır. | `kurgu.js`, `kurgu_roughcut.py`, mevcut `production.py` / `production_results.py`, `media_adapters.capabilities`; üretim/sonuç regresyonları | Gerçek haricî üretim/kalite/hesap şartları ayrı. Hazırlanmamış video çıktı diye işaretlenmez. |
| 3 — yerel otomasyon / tempo | Çalışıyor. Dosya ve teslim tetikleri, yaklaşan teslim/kişisel hatırlatma, günlük/haftalık özet; kalıcı güvenli kuyruk, tekilleştirme, sınırlı backoff, duraklat/devam/iptal. Kesintide güvenli adım devam eder. Sessiz saat, odak saati, gizli önizleme, ertele ve esere bağlantı var. Başlangıçta kapalı, yeni taahhüt veya dış yan etki yok. | `studio_automation.py`, `atolye.research_worker`, normal Rutinler ekranı; `test_studio_routines` **4** | Android servisinin OS uyku/ağ davranışı cihazda doğrulanmalı. Kapalı cihazda/uzakta 24 saat ve kesin saat garantisi yok; ayrı yürütücü sonraki aşama. |
| 4 — kaynak → fırsat → kampanya | Çalışıyor. RSS/Atom/elle olay, ilk görülme/yayın tarihi/revizyon/özet/sinyal türü; hata son geçerli veriyi silmez. Kullanıcı incelemesiyle tek fırsata ve mevcut tek kampanya görev zincirine bağlanır. Başvuru koşulu/son tarih insan kaydıdır. Ağ isteği özel IP/yönlendirme takip etmez. | `studio_automation.py`, mevcut `opportunities.py` / `opportunity_campaigns.py`; `test_studio_routines`, `test_batch_acceptance`, `opportunity_campaign_browser.cjs` | Canlı kaynak içerik/lisansı ayrıca. Instagram genel keşif veya genel YouTube trendi alınmış gibi gösterilmez. |
| 4 — ölçüm → sonraki deneme | Çalışıyor; canlı veri erişimi ayrı. Kayıtlı kendi kanal ölçümü kanıtıyla ayrı hipotez/yeni deneme fırsatı; kampanya sonuç/çıkarımı sonraki brifte kaynak. Olmayan tutunma/CTR üretilmez. | `project_center.measurement_opportunity`, `work_reporting.py`, mevcut kampanya sonuçları; `test_project_center`, kampanya regresyonları | Yetkili kendi kanal hesabı ve Analytics kapsamı/ölçümleri kullanıcıda doğrulanmalı. |
| 5 — finans | Çalışıyor, kaynak ve simülasyon kapsamında. Resmî olay → etkilenen varlık/gerekçe/karşı tez/güncellik → kalıcı bildirim. Kaynak revizyonu/süre dolması bayat işaretlenir. Strateji sürümü+CSV özeti+dönem dışı test+komisyon/kayma kaydedilir; aynı veri/ayar aynı sonuç. Mevcut sanal portföy ve taklit fiyat adaptörü korunur. | `finance_audit.py`, `workspace_tools.backtest`, mevcut `paper_portfolio.py`; `test_finance_audit` **3**, `test_batch_acceptance`, `test_capability_records` | Değerlendirme editör girdisidir, otomatik yatırım tavsiyesi değildir. Fed/TCMB resmî kaynak/CSV; EVDS anahtarı/lisansı, BIST/yabancı hisse/metal/döviz/faiz veri sözleşmeleri ayrıca. Broker hesabı/gerçek emir yok. |
| 5 — muhasebe / maliyet | Çalışıyor. Fatura/fiş dosya özeti veya tutar/karşı taraf tekrarında eşleştirme önerisi; ikinci gider kendiliğinden yazılmaz. Ortak muhasebe raporunda belge gideri. Tahmin/rezerv/sağlayıcı bildirimi/teyitli tutar, kota/birim/para birimi ve kaynak/kur notu ayrıdır. | `finance_audit.py`, `work_reporting.ledger`, `usage_records`, mevcut model kullanımı/ödeme kayıtları; finans ve rapor testleri | Banka hareketi/otomatik ödeme eşleştirmesi ve doğrulanmış canlı tahsilat yok; elle kayıt/mutabakat yolu var. |
| 6 — izin / bağlantı / dağıtım | Çalışıyor / gerçek cihaz-hesap kabulü ayrı. Yeni API'ler yalnız ana cihaz yetkisinde; eşleştirilmiş telefon proje/özel yedek/finans/döküm API'lerini kullanamaz. Yerel/süreli seçili dosya paylaşım kararı; ekip ZIP'i onay yetkisi taşımaz. Dört durumlu sağlayıcı ekranı ve isteğe bağlı yerel UX sayacı var. | `atolye.py`, `media_adapters.py`, `project-center.js`; `test_batch_acceptance`, eski telefon/özel bağlam/ücretli üretim testleri | Uzak ağ servisi, yerel iOS uygulaması ve mağaza dağıtımı yok. Kaynak ZIP / masaüstü Python yolu / Android APK ayrı teslim türleri. |

### Hedefli aşamalar ve nihai toplu test

Yeni hedefli dosyalar: arşiv 6, proje 10, rutin 4, finans 3, ses adaptörü 7 ve
birleşik kabul 5 = **35 yeni test**. Önceki 113 test korunur. Ara aşamada 138
test, son kodda **148/148 Python testi, 39.915 saniye** geçti. Derleme sonrası
bağlantı denetiminde bulunan Gemini anahtar argümanı eksikliği düzeltildi;
HTTP düzeyinde gerçek bağlantı imzası taklit edilerek aynı isteğin tek çağrı
yaptığı ve yeniden açılışta kayıtlı dökümün yerelden kurtarılabildiği sınandı.

```sh
cd tablet
PYTHONPATH=sunucu:test python3 -m unittest discover -s test
NODE_PATH=PLAYWRIGHT_KURULUMU/node_modules python3 test/run_browser.py --logs /tmp/meczup-browser-results
```

Son toplu Chromium çalıştırması **8/8** geçti: `agent_specialization_browser`,
`esik_acceptance_browser`, `kurgu_audio_browser`, `kurgu_media_browser`,
`opportunity_campaign_browser`, `phone_deliveries_browser`,
`project_center_browser`, `workflow_operations_browser`.
Hafıza/tercih, Lyria/ücretli üretim koruması ve yerel kurtarma, İş Akışı yeniden
deneme, telefon 404/403/iptal, eski sürüm, çift istek/yanıt kaybı ve taslak onay
ayrımı bu regresyona dahildir. Tarayıcı paketinde A/C/çift/belirsiz kaynak POST
öncesi reddi, ses/MP4 oynatma, SRT indirme, normal günlük ekranlar ve dar/büyütülmüş
görünüm vardır. Fiziksel telefon erişimi istenmedi. Testlerde izinli örnekler ve
taklit sağlayıcılar kullanıldı; gerçek kredi, reklam, emir, yayın, mesaj gönderimi
veya özel eser aktarımı yapılmadı.

### Sağlayıcı / platform: teknik kanıt ile canlı durum

Arayüzdeki durumlar **Testte doğrulandı / Gerçek hesapta doğrulandı / Kullanıcı
işlemi gerekiyor / Sağlayıcı erişimi yok** olarak tutulur. Varsayılan durumlar
erişim/idari izin iddiası değildir; gerçek hesap kanıtı kullanıcı notuyla ayrı
kaydedilir. Anahtarı bulmak model veya platform yetkisini doğrulamaz.

| Bağlantı | Teknik durum / bu turdaki canlı durum | İzin / kota / elle devam yolu |
| --- | --- | --- |
| Gemini metin / Lyria | Mevcut koruma testte doğrulandı / kullanıcı işlemi gerekiyor | Seçili bağlam/üretim ve bütçe onayı, model kataloğu. Lyria tahsilat/kota ayrıca; yerel dosya kurtarma aynı isteği tekrar üretmez. |
| Gemini WAV döküm | Taklit sağlayıcıda testte doğrulandı / kullanıcı işlemi gerekiyor | Ayrı dosya paylaşımı+model/adet/maliyet onayı. Ses fiyatı bilinmiyor; doğrulanmış üst sınır yokken tanımlı bütçe engeller. Elle TXT döküm yolu ücretsiz. |
| Google Flow / Suno | Kullanıcı işlemi gerekiyor; doğrudan üretim için sağlayıcı erişimi yok | Belgeli üretim API hesabı bu turda doğrulanmadı. Brief, dışarıda elle çalışma ve seçili teklif/işleme sonuç alma; kota/kredi ayrı kayıt. |
| YouTube | Taklit hesap/API testte doğrulandı / kullanıcı işlemi gerekiyor | OAuth hesap/kapsam, Analytics/özel yükleme, kota ve görünürlük ayrı. Kendi kanal verisi genel trend değildir. Başlık/medya/altyazı yerel paket tüm durumlarda kullanılabilir. |
| Instagram | Mevcut sağlayıcı testte doğrulandı / kullanıcı işlemi gerekiyor | Uygun işletme/hesap yetkisi, medya/container durumu ve kota gerekir; genel keşif sınırları vardır. Elle Reels paketi. |
| TikTok | Mevcut taslak adaptörü testte doğrulandı / kullanıcı işlemi gerekiyor | Inbox/taslak yetkisi ve platform kararı ayrıca. Yerel paket yayımlanmış gönderi değildir. |
| X | Mevcut sağlayıcı testte doğrulandı / kullanıcı işlemi gerekiyor | Hesap, API erişim katmanı/kota ve ayrı yayın onayı; elle paket yolu. |
| Gmail / Google raporları | Önizleme ve rapor sözleşmeleri testte doğrulandı / kullanıcı işlemi gerekiyor | İzinli hizmet kapsamı ve hesap/rapor yetkisi ayrıca. Otomatik insan mesajı yok. |
| Fed / TCMB / EVDS / CSV / Coinbase | Kaynak arşivi/CSV/sanal işlem testte doğrulandı / canlı kaynak kullanıcı işlemi gerekiyor | Resmî metin, veri saati/gecikmesi, lisans ve EVDS anahtarı ayrıca. BIST/yabancı hisse/metal/döviz/faiz için tarihli CSV yolu. |
| TradingView / broker | Sağlayıcı erişimi yok | Mevcut yerel sanal portföy taklit fiyat sözleşmesiyle sınandı. Sonra yetkili alarm → strateji sürümü → broker deneme hesabı/mutabakat; canlı emir ayrı kabul/yetki. |

### Cihaz / biçim / taşınabilirlik

| Ortam | Gerçekte mevcut yol | Bu turda kalan doğrulama |
| --- | --- | --- |
| Android / MatePad | Yerel sunuculu APK, bildirimli hizmet, eşleştirilmiş LAN telefonu; PDF okuyucu APK'ya dahil. WAV PCM yerel kurgu, MP4/WebM cihaz kodeki önizleme, SRT/VTT/metin/DOCX/HTML paket. | Yeni 0.63 WebView/dosya seçici, Android AES-GCM/parola geri yüklemesi, uyku/ağ ve gerçek eser kabulü. |
| Windows / macOS / Linux | Python 3.10+ kaynak; `baslat.cmd` / `baslat.sh`. PDF ve şifreleme için `requirements.txt`; taşınabilir klasör/veri hedefi. | Windows/macOS cihaz çalıştırması yapılmadı; Python bağımlılığı kurulu olmalı. Harici editör/FFmpeg varsa elle render, Atölye otomatik final render yapmaz. |
| iOS / iPadOS | Çalışan ana Atölye'ye tarayıcı/eşleştirilmiş panel | Yerel sunucu/kurulum paketi yok; Safari cihaz testi bekler. |
| HarmonyOS | Cihaz Android uyumluluğu varsa APK; diğer durumda ana cihaza tarayıcı | Kullanıcının MatePad'deki eski sürüm kanıtı korunur; HarmonyOS sürümlerinin tamamı için yerel paket iddiası yok. |

MP3/M4A/AAC/OGG/FLAC özgün dosya olarak saklanır/devredilir; uygulama içi PCM
kurgu için WAV türevi gerekir. Tarayıcı önizlemesi kodeke bağlıdır. PDF OCR yoktur.
Kişisel yedek, yalnız seçili eser dosyalı ekip paketi ve paylaşılabilir kaynak
paketi ayrıdır. Kaynak paketine veri dizini, SQLite, OAuth/API sırları,
eşleştirme ve imza anahtarı alınmaz. Şifreli yedeğin parolası ayrıca saklanır.
Geri dönüş: önce eski sürümden yedek al; mevcut uygulamayı kaldırma. Aynı anahtarla
imzalı adayda sorun çıkarsa verinin üstüne eski APK'yı zorla kurma; boş test
hedefinde yedeği prova et, kaydı koruyup uygun sürüme güvenli taşıma yolunu kullan.

### Öncelikli kalan kabul ve gerçek bağımlılıklar

1. **İlk sonraki iş: gerçek Eşik kabulü.** Kullanıcının MatePad'indeki onaylı
   ses sürümü/aralığı, gerçekten o sesten hazırlanmış video+altyazı, telefonda
   güncel dosya/sürüm, ayrı yayın taslağı ve bütün ekli ZIP. Gerçek yayın yok.
2. Ardından **İz ve Gölge üç gerçek konuşmacı kaydı** ve **Meczup gerçek yazı işi**.
   Teknik işlem/kayıt sonucu ile kurgu/edebî kalite ayrı değerlendirilir.
3. Yeni Android şifreli yedek/boş hedef geri yükleme, WebView ve servis/uyku
   davranışı; AES-GCM masaüstü testi Android cihaz sonucunun yerine geçmez.
4. Gerçek Türkçe ASR/model erişimi/fiyat/kota, kanal API yetkileri/ölçüm kapsamı ve
   gerçek tahsilat mutabakatı. Bu hesaplar olmadan elle akışlar kullanılabilir.
5. Broker deneme hesabı ve lisanslı piyasa sağlayıcıları; sonra sürümlü strateji /
   bağımsız 24 saat yürütücü. Canlı aşamada tekil emir, pozisyon/günlük kayıp limiti,
   bayat veride durma, bağlantı kesintisi, acil durdurma, broker mutabakatı ve ayrı
   kullanıcı onayı kabul koşuludur; bu aday gerçek emir içermez.

Önceki **0.61** bildirimi yalnız KURGU-01 plan üretimi, KURGU-02 iki altyazı ve
indirme düğmelerinin görünmesi, KURGU-03 A/C uyarısı/düzeltme sonrası kayıt ve sesli
önizleme açılışıdır. **0.59** telefon dosya açma/eski v1 kilidi/v2 onayı fiziksel
kanıttır. Bunlardan yeni 0.63'ün tüm senaryolarının veya gerçek eser kalitesinin
geçtiği sonucu çıkarılmaz. Aşağıdaki eski sürüm kayıtları tarihsel kanıttır.

## Toplu geliştirme — ilerleme kaydı (ana plan: TOPLU_GELISTIRME_PLANI.md)

Uyumlu taban: açık PR #7, `1808d156e70d592c37eed2fe40b432a91ebffcdb`.
Yeni ortak dal: `codex/toplu-gelistirme`. Önceki Eşik kaynak/sürüm/aralık,
telefon eski karar kilidi ve onaysız yayın taslağı korunur. Gerçek Eşik dosyası
cihaz kabulü hâlâ kullanıcıda; 0.61 teknik cihaz kanıtı ayrı tutulur.

- Aşama 0: yeni yedek manifesti/özet/prova/alan ve güvenli geri yükleme, AES-GCM
  şifreleme; eski ZIP desteği. `test_archive_safety` + `test_backup_archive`: 7 test.
- Aşama 0: çok dosyalı teslim, haklar, sürüme bağlı karar ve süreli paylaşım kaydı.
  `test_project_center`: 7 test; aynı sürümde ek değişince eski telefon kararı reddedilir.
- Aşama 1: KURGU-03 plan özetinden üretim öncesi eşleme; rastgele ilk üç dosya seçimi kaldırıldı.
  `kurgu_media_browser` mevcut akışı geçti; ters A/C ve belirsizlik senaryosu genişletiliyor.
- Aşama 1–2: günlük eser merkezi, toplu yükleme/iptal, kaynak sürümüne bağlı yorum,
  belge sürümleri/farkı, ayrı redaksiyon ve DOCX/HTML, PDF sayfa okuma kanıtı,
  sahne kartı ve yayın/bölüm/ekip ZIP paketi normal eser ekranına bağlandı.
  `test_batch_acceptance`: 4 test geçti; Eşik altyazısı sabit 03–15 sn girdisinden
  başlayıp 0–12 sn çıktı zaman çizelgesini kullanır. Yanlış aralık reddedilir.
- Aşama 3: güvenli yerel kuyruk, dosya/teslim tetikleyicileri, sınırlı deneme,
  iptal/devam, sessiz saat, isteğe bağlı günlük/haftalık özet: `test_studio_routines` 4 test.
- Aşama 4: sürümlü RSS/Atom/elle olay arşivi, hatada son geçerli kayıt,
  tek fırsat/kampanya yolu, kendi kanal ölçümünden yeni deneme bağlantısı eklendi.
- Aşama 5: resmî olaydan kaynaklı/karşı tezli finans kaydı, bayat veri işareti,
  strateji/veri sürümü, komisyon/kayma ve dönem dışı sınama, belge tekrarı ve
  ayrı kullanım birimleri: `test_finance_audit` 3 test geçti.
- Aşama 6: dört durumlu sağlayıcı/format ekranı, ayrı ses paylaşımı ve bilinmeyen
  maliyet onaylı Gemini WAV döküm adaptörü, ham sonucu koruma/yerel kurtarma:
  `test_media_adapters` 7 test geçti. Gerçek ses/model hesabı kullanılmadı.
- İlk toplu regresyon: **138 Python testi geçti**. Eşik ve KURGU-02/03 mevcut
  Chromium senaryoları geçti. Yeni ekranlar ve son değişiklikler için nihai
  toplu doğrulama ve tek APK derlemesi sonraki teslim kontrolüdür.

Yeni AES-GCM masaüstünde standart cryptography ile sınandı; Android Java Cipher
yolu nihai pakette cihazda ayrıca doğrulanacak. Gerçek hesap, üretim kredisi,
yayın, para hareketi veya özel eser aktarımı bu çalışma kapsamında yapılmaz.


## 16 Kasım 2026 — MatePad teknik doğrulaması ve Eşik yayın hazırlığı

İncelenen kaynak **PR #6 / 407885d175b8890760f4ce6b3842bf448c465fa6**, 0.61-test.1.
GitHub'da PR #1–#6 açık ve birleşmemiş; önceki baş commit'leri korundu. Yeni
çalışma `codex/esik-yayin-hazirligi-kabul` dalında; kaynak commit'i ve yeni PR
bağlantısı son teslim raporu/derleme manifestinde verilir.

### Kullanıcının fiziksel cihaz bildirimi

Kullanıcı imzalı **0.61-test.1** APK'yı MatePad'e kurduğunu bildirdi. Bunlar
örnek dosyalarla **teknik cihaz doğrulaması** olarak kaydedildi:

| Akış | 16 Kasım'da bildirilen sonuç |
| --- | --- |
| KURGU-01 | Onaylı örnek sesle sahne planı üretildi. |
| KURGU-02 | İki zamanlanmış altyazı ve SRT/VTT indirme düğmeleri görüntülendi. Fiziksel cihazda dosyaların indirildiği ayrıca varsayılmadı. |
| KURGU-03 | A/C ters seçildiğinde dosya eşleşmesi uyarısı verildi. Seçimler düzeltilince üç konuşmacılı kurgu kaydedildi ve sesli önizleme sorunsuz açıldı. |

Gerçek eser dosyalarıyla uçtan uca kabul ve kurgu kalitesi bundan ayrı aşamalardır.
Önceki 0.59 telefon teslimi bildirimi korunur. Bu turda fiziksel telefona erişilmedi
ve erişim istenmedi; telefon kontrolleri gerçek yerel PhoneHandler ile yapıldı.

### Eşik'in örnek dosyalı teknik zinciri ve düzeltmeler

**Onaylı ses v2 / 03–15 sn → Kurgu v1 → telefon incelemesi → yeni Kurgu v2 →
eski kararın reddi → tek v2 onayı/devir → aynı video/sürümle onaysız yayın taslağı.**
Kaynak örnek WAV'ın 192000 PCM karesi gerçekten okunur; iki MP4 izinli yerel
FFmpeg renk görüntüsü ve aynı 03–15 sn ses kesitiyle hazırlanmıştır.

1. **Genel devirde kaynak aralığı yalnız brifte kalıyordu.**
   `sunucu/delivery_lineage.py`, `company_ops.py`: dosya kimliği, onaylı teslim
   sürümü, SHA-256 ve giriş/çıkış aralığı kalıcı/sabit kayda alındı. Otomatik ses
   onayında, elle devirde veya henüz teslimsiz eski açık Kurgu görevinde
   sabitlenebilir. Yanlış dosya/sürüm/özet ve WAV süresi dışındaki aralık reddedilir.
   WAV seçkisinin gerçek PCM kare aralığı ve özeti de kaydedilir.
2. **Kurgu teslimi kaynak ses/aralığını taşımıyordu.** Her teslim sürümü ve video
   dosyası kaynak bağına alınır; kullanıcı çıktının bu girdiden üretildiğini
   doğrular. Başka aralığa kayıtlı video yeniden etiketlenemez. Bağlı ajan görevi
   aynı girdiyi alır (`agent_specialization.py`). Eski kayıtlar açılır; geçmiş
   teslimlere aralık uydurulmaz. Önceden devredilmiş onaylı sesten açıkça yeni
   Kurgu görevi açılabilir; aynı istek tekrarı ikinci görev oluşturmaz.
3. **Telefon incelemesinde aralık görünmüyordu.** `phone_deliveries.py` ve
   `web/telefon-teslim.js`: ses bağı/dosyası incelemeye ve karar imzasına eklendi;
   yinelenen dosya listesi temizlendi. Mevcut dar telefon yetkileri korunur.
   v1 ekranı v2'ye karar veremez. Yanıt kaybındaki tekrar tek onay/devir döndürür.
4. **Yayın kartında kaynak izi görünmüyordu.** `atolye.py` ve `web/calisma.js`:
   onaylı kurgu sürümü ve özgün ses/aralık görünür; eski sürüm veya başka dosya
   reddedilir. Yayın hazırlığı aynı videoyu kullanır. Taslak kaydı aynı istekle
   tekrarlanınca tek kayıt verir; düzenleme geçmişi ve kaynak bağı korunur.
   Yayın onayı ayrı karardır ve bu turda verilmedi.

### Otomatik doğrulama ve kanıt sınırı

`test/test_esik_acceptance.py`: **7 hedefli test**. Kaynak/çıktı/sürüm/aralık
uyuşmazlığı, gerçek MP4 dosyası, eski telefon kararı, aynı isteğin eşzamanlı
tekrarı, tek devir/taslak, ses bozulması, taslak düzenleme, eski göreve tek seferlik
bağlama, elle yeniden devir ve ZIP kalıcılığı doğrulanır.
`test/esik_acceptance_browser.cjs`: normal masaüstü formlarında aralığı sabitleme
ve video teslimi, 390×844 mobil Chromium'da v1/v2 MP4 açma, eski karar için
**HTTP 400**, aynı v2 onay isteğinin tekrarıyla tek devir, normal yayın taslağı
formunda yanıt kaybına rağmen tek **Onay bekliyor** taslak. Gerçek yayın yok.

Son toplu paket: **113/113 Python testi ve 7 Chromium betiği**; önceki ajan
hafızası/tercihler, KURGU-01/02/03, İş Akışı, kampanya, ücretli çıktı koruma ve
telefon teslim onayı regresyonları dahil. Gerçek kredi/üretim/reklam harcaması,
emir, yayın veya özel eser aktarımı yapılmadı.

MP4 içindeki ses/görüntünün gerçek eserle uyumu otomatik ispatlanmış sayılmaz:
kaynak bağı + özet + kullanıcı beyanı ve ayrı teslim denetimi vardır. Sıkıştırılmış
sesin süresi yerelde ölçülemiyorsa bu açıkça kaydedilir; aralık denetçi tarafından
dinlenerek kontrol edilmelidir. Bu turda cihaz kabulü için tek son paket
**0.62-test.1 / kod 62 / sanat.meczup.atolye** hazırlanır. Özgün imza anahtarı bu
ortamda yok; APK imzasızdır, kurulu anahtarla ayrıca imzalanmalıdır. Sertifika
uyumu burada doğrulanmadı. Yeni 0.62 fiziksel cihaz kabulü henüz yapılmadı.

### İlk sonraki iş ve kısa cihaz kontrolü

**İlk sonraki iş gerçek Eşik dosyalarıyla cihazda uçtan uca kabul.** Gerçek
dosyalar kullanıcı cihazında; aktarım/telefon erişimi istenmedi.

1. ZIP yedeği alıp aynı anahtarla imzalanmış paketi güncelle. Onaylı Eşik sesini
   doğru dosya kimliği/sürüm ve gerçek saniye aralığıyla Kurgu'ya aktar. Eski açık,
   teslimsiz görevde **Kaynak ses aralığını sabitle**; eski teslim varsa onaylı
   ses kartından yeni Kurgu görevi aç. Video çıktısını seçip kaynak kutusunu
   doğrula; v1'i sun ve bağımsız denetimi tamamla.
2. Telefonda v1 dosyasını aç. Tablette düzeltme iste, farklı videoyla v2 sun ve
   denetle. Eski telefon kararının kapandığını gör; güncel dosyayı yeniden açıp
   v2'yi onayla. Tek devir/kaynak v2 olmalı. Ses/görüntü/altyazıyı ayrıca incele.
3. Onaylı v2'den **Yayın taslağı hazırla**; dosya, kurgu v2 ve ses aralığını
   karşılaştır. **Yayın onayı verme**; taslak Onay bekliyor kalsın.

Eşik gerçek eser kabulünden sonra aynı zincir **İz ve Gölge'de üç gerçek
konuşmacı kaydıyla**, ardından **Meczup'ta bir yazı işiyle** doğrulanacak.
Bu sonraki iki iş ve kurgu kalitesi geçmiş sayılmaz. Finans/proaktif takip ve
anlamsal dinleme/ASR önceki ayrı kapsamlarında kalır.


## Güncel ek — KURGU-02/03 ve birleşik 0.61-test.1

Taban **3f6344d6ad6adf4f80a7cd14b16c160a72b4ca4f / 0.60-test.1**.
Ayrı inceleme dalı `codex/kurgu02-03-uygulama`; önceki PR'ların dalları
ve birleşme kararları değiştirilmedi. Tek test APK'sı kod 61 / 0.61-test.1,
paket `sanat.meczup.atolye`; özgün imza anahtarı yoksa imzasız teslim edilir.

**106/106 Python testi ve altı Chromium betiği geçti.** KURGU-02'nin altı
ve KURGU-03'ün sekiz yeni testi aşama aşama çalıştırıldı. Üç özellik hazırken
KURGU-01 örnek WAV / 03–15 sn ile yeniden doğrulandı. Tam pakette önceki ajan
hafızası, yöntem/tercih önceliği, İş Akışı, ücretli istek/çıktı koruma, kampanya
ve telefon teslim onayı testleri de geçti. 16 Kasım kullanıcı bildirimiyle 0.61 örnek dosyalı teknik cihaz kontrolleri
doğrulandı; gerçek eserle uçtan uca kabul ve kurgu kalitesi ayrı aşamalardır.
0.59 telefon teslimi bildirimi de korunur.

| Akış | Durum ve gerçek sonuç | Dayanak / sınır |
| --- | --- | --- |
| KURGU-01 | Yerel ölçüm çalışıyor: onaylı v2 örnek WAV 03–15 sn, 192000 kare, üç sahne. | `test_kurgu_audio`, `kurgu_audio_browser.cjs`; anlamsal dinleme/yaratıcı kalite bağımsız değerlendirme bekler. |
| KURGU-02 | Yerel döküm hizalama çalışıyor: gerçek sentetik konuşma PCM'i → iki zamanlı altyazı → UTF-8 SRT/VTT → mevcut değerlendirme/dosya kayıtları. Referans sınır sapması ortalama **35.75 ms**, en büyük **44 ms**; süre dışı/örtüşme yok; en çok 41 karakter/satır, iki satır ve 17.86 karakter/sn. | `kurgu_subtitles.py`, `test_kurgu_subtitles.py` (6), `kurgu_media_browser.cjs`. Döküm kullanıcıdan gelir; otomatik ASR yok. Referansla 0/18 sözcük farkı ASR başarısı değildir. |
| KURGU-03 | Yerel sesli kaba kurgu çalışıyor: üç ayrı onaylı A/B/C WAV → gerçek kesitler → **8.570 sn / 137120 kare** çıktı, 500 ms planlı duraklama, −2.77 dBFS tepe, referans eşleme sapması 0 ms → WAV/çizelge JSON/HTML ve oynatılabilir 320×180 kartlı önizleme. | `kurgu_roughcut.py`, `test_kurgu_roughcut.py` (8), `kurgu_media_browser.cjs`. Sözcük kaybı, kişi tanıma veya fiziksel klaket senkronu otomatik kanıtlanmaz; video görüntüsü işlenmez. |
| Kalıcılık/yetki | Onaylı esere/sürüme bağlı kaynak SHA-256'ları, okunan PCM ve kare aralıkları, genel iş tanımı bağlamı dondurulur. Aynı istek tek kayıt; yeniden açılış/ZIP'te çıktılar korunur. Yazım hatasında yalnız yeni yarım çıktılar temizlenir. | `kurgu_media.py`, medya testleri ve eski tam paket. Serbest metin iş tanımı/kurallar iz için saklanır; yerel medya motoru yorumlamaz ve yetki çıkarmaz. |

İlk KURGU-03 tarayıcı denemesi, `srcdoc` önizlemedeki satır içi betiğin uygulama
CSP'sinde çalışmadığını yakaladı. Uygulama içi önizleme `web/kurgu.js` içindeki
DOM/canvas oynatıcısına taşındı; yalnız yerel medya Blob kaynağına izin verildi.
Betik politikası aynı kaldı. Yeniden testte gerçek WAV çalındı, A/C atlaması
doğru kartı gösterdi; yanıt kaybında aynı istek tek sonuç oluşturdu.

Örnek dosyalar `test/export_kurgu_samples.py` ile dışa aktarılır. Beş WAV,
döküm TXT, bağımsız altyazı referansı ve kaba kurgu planı JSON içerir. Konuşmalı
örnekler yerelde üretilmiş sentetik İngilizcedir; özel eser veya gerçek kişi
kaydı değildir. Uygulama FFmpeg/TTS/harici modele ihtiyaç duymaz. Gerçek kredi,
emir, yayın veya özel eser aktarımı yapılmadı.

Öncelikli kalanlar: bağımsız insan kaydıyla kalite puanı; kullanıcının ayrı
paylaşım/maliyet onayıyla gerçek konuşma tanıma; gerçek video görüntüsüyle
çoklu kamera/senkron kurgu. Finans ve proaktif takip önceki yol haritasında.
Cihaz adımları: [kısa kontrol](../../tablet/MATEPAD_TEST.md).


## Güncel ek — KURGU-01 yerel ses denemesi

Taban: 0.59-test.1 kaynağı `246c81e48964ea9454e16d5900e0c5019c4e37a5`;
PR #4 `0354821` ve PR #3 dahildir. Yeni dal `codex/kurgu01-ses-kaniti`;
PR #1–#4'ün dalları değiştirilmez veya birleştirilmez. Aşağıdaki eski teslim
bölümleri kendi tarihsel test sayılarını korur.

**Gerçek cihazda kullanıcı tarafından doğrulandı:** 0.59-test.1 telefonda Eşik
teslim dosyasını açtı; v2 geldiğinde eski v1 kararı kapandı; v2 onayı tablete
yansıdı. Bu üç davranış için önceki “cihaz testi bekliyor” kaydı kapandı.
Eşleştirme iptali, ağ yanıtı kaybı, yetki sınırları veya başka üretim akışlarının
fiziksel cihazda geçtiği varsayılmadı.

**KURGU-01 kısmen var / bağımsız kalite değerlendirmesi gerekiyor.**
`sunucu/kurgu_audio.py` ve mevcut `agent_evaluation` üzerinden onaylı ses
sürümünü seç → gerçek yerel PCM çözümle → kaynak/çıktı zaman kodlu, kesme
gerekçeli sahne önerisi → mevcut Ajan değerlendirmeleri kaydı zinciri çalışır.
Normal ekran `web/calisma.js:evaluationControls/kurguAudioControls`.
Brif ve global iş tanımı/kurallar değişmez kanıt kaydında tutulur; serbest metin
kurallarını yorumlayan bir ses modeli çalıştırılmadı. Kayıt otomatik geçer not almaz.

İlk örnek `esik-ornek-v2.wav`: 18 sn, 16 kHz/16-bit/mono, izinli üretilmiş
enstrümantal deneme. Onaylı v2'den gerçekten **03.000–15.000 sn**,
**[48000,240000)** kareleri (**192000 kare**, 384000 PCM baytı) çözümlendi.
Tam kaynak/PCM SHA-256, araç/Python sürümü, RMS pencereleri, tepe seviye ve
12 saniyelik boşluksuz/örtüşmesiz çizelge saklandı. Kaynak 06.000 ve 10.000
sn kesmeleri ölçülen +18.06/−12.04 dB değişimlere dayanır. İlk üç saniye açılışı
işitsel bulgu olarak gösterilmez. Özel eser, gerçek kredi veya yayın kullanılmadı.

Kanıt: `test/test_kurgu_audio.py` (9 test), `test/kurgu_audio_browser.cjs`;
**92/92 Python testi**. Yeni tarayıcı testi normal form, JSON indirme,
yanıt kaybında aynı istek/tek kayıt ve yeni oturumda kalıcılığı doğrular.
Bozuk/eksik/değişmiş ses, yanlış sürüm/eser, onay ve oda erişimi, kare sınırları,
eski metin kayıtları, yöntem sürümü ve ZIP taşıma ayrıca sınanır.

Öncelikli açık konular ve kullanıcı etkisi:

1. **Anlamsal ses/vokal inceleme kısmen var:** bu motor yalnız PCM enerjisini
   ölçer, sabit Eşik görsel şablonu önerir. Duyulan söz/anlatı kararını veya
   yaratıcı kurgu kalitesini kanıtlamaz. Kaynak: `kurgu_audio.LIMITATION/scene_plan`.
   Bağımsız dinleme ve izinli görsel seçimi yapılmadan kurgu onaylanmamalı.
2. **Sıkıştırılmış ses eksik:** yerel okuyucu MP3/AAC/24-bit WAV çözmez;
   “SES OKUNAMADI” kaydeder. Kullanıcı 16-bit PCM WAV sağlamalı. Kaynak:
   `kurgu_audio.decode`; Android paketine yeni sistem aracı bağımlılığı eklenmedi.
3. **Genel yöntemle metin/Gemini karşılaştırma kısmen var:**
   `agent_evaluation.selection` esere özel yöntem seçer. Yeni ses denemesi
   global sürümü ayrıca dondurur; bu, genel yöntemin anlamsal üretimde uygulandığı
   anlamına gelmez. KURGU-02/03 ve finans/proaktif takip ayrı yol haritasında.

Ayrıntı ve yeniden üretim: [KURGU-01 kılavuzu](../../tablet/VIDEO_KURGU_YETKINLIK.md).

İnceleme tarihi: **15 Kasım 2026**. Taban: `main`, `2725c96293a5f14033eadcdcb2a39a419f7fe629`.
İlk inceleme: [PR #1](https://github.com/meczupsanat/meczup-atolye/pull/1), `59dbaeb`. PR #2: [`codex/esik-firsat-kampanya`](https://github.com/meczupsanat/meczup-atolye/pull/2), kaynak `6cb7f5f`. PR #3 pilotu: [`codex/kurgu-uzmanlasma`](https://github.com/meczupsanat/meczup-atolye/pull/3), `9d48524`. Güncel geliştirme: [`codex/telefon-ekip-onayi`](https://github.com/meczupsanat/meczup-atolye/tree/codex/telefon-ekip-onayi), ayrı `6a6da24` tabanı; PR #1/#2/#3 açık ve değiştirilmemiştir.

Bu teslim, mevcut İş Akışı yamasını kayda alır; ücretli çıktının kaybolması, Eşik'in sonuç yükleme bağlantısı ve Lyria'da aynı isteğin iki üretime dönüşmesi sorunlarını düzeltir. 15 Kasım ekinde fırsat kartından Eşik kampanyası, ekip devri ve esere bağlı sonuç/çıkarım zinciri eklendi. Finans ve düzenli trend taraması sonraki aşamada. İlk takip sürümü, karar gereği Atölye açıkken yerel sunucuda çalışacak; kalıcı uygulama içi kartlar kullanacak.

Kullanıcı imzalı **0.57-test.1** paketini MatePad’de kurup sorunsuz kullandığını bildirdi. Bu genel kullanım bildirimi tek tek Eşik/Lyria/kampanya veya yeni pilot senaryolarının geçtiği anlamına gelmez. PR #3 pilotu için ayrı `6a6da24` build kaynağından 58 / 0.58-test.1 imzasız APK hazırlandı. Sonraki telefon kodu bu APK’ya dahil değildir. Güncel yerel sonuç: **83/83 Python testi ve dört Chromium betiği**; ayrıntı son telefon teslimi bölümündedir.

## Kanıtın sınırı

- **Çalışıyor:** belirtilen yerel işlem sonucu veritabanına/dosyaya kaydediliyor ve ilgili sonraki adıma aktarılıyor; aşağıdaki testlerle doğrulanıyor.
- **Kısmen var:** işin bazı parçaları var, zincir veya otomasyon tamamlanmamış.
- **Eksik:** istenen davranışın kodu/bağlantısı yok.
- **Doğrulama gerekiyor:** kod var; cihaz, gerçek hesap, sağlayıcı erişimi veya çıktı kalitesi bu ortamda doğrulanmadı.
- **İleriye bırakıldı:** proje kararı gereği bu teslimde uygulanmıyor.

**46 Python testi** ve Chromium kontrolleri geçti. Testler yerel eser/ses/video temsilleri ve taklit sağlayıcılarla çalıştı. Gerçek emir, ücretli model çağrısı, yayın veya özel eser aktarımı yapılmadı. MP4 uzantılı test dosyaları gerçek video üretimi ya da oynatma kalitesi kanıtı değildir.

Kullanıcının v44 cihaz deneyimleri ile v55 APK derleme/imza eşleşmesi bildirimi önceki doğrulama bilgisi olarak kabul edildi; burada APK sertifikası veya MatePad davranışı yeniden ölçülmedi. Eski v53 tasarım önizlemesi güncel uygulamanın kanıtı sayılmadı.

## Bu teslimde düzelen kullanıcı akışları

| Sorun ve kullanıcı etkisi | Yeni davranış | Kanıt |
| --- | --- | --- |
| Kurgu işlemi sonuç beklerken üretim ekranından video yüklemek tüm işi teslim etmeye çalışıyor; altyazı bitmediği için yükleme reddediliyordu. | Kullanıcı sonuç bekleyen işlemi seçer. Video kaydedilir, yalnız Kurgu tamamlanır; altyazı ve son teslim ayrı kalır. | `test_generation_safety.test_esik_uploaded_edit_completes_only_selected_operation_then_retries_subtitles`; Chromium üretim formu |
| Yükleme sırasında görev durumu değişirse kabul edilen üretim dosyası kayıt/bağlantı hatasıyla silinebiliyordu. | Dosya ve maliyet kaydı işlem bağlantısından önce saklanır. Kart bekleyen bağlantıyı gösterir; yerel kurtarma yeni üretim yapmaz. | Aynı test modülünde `test_uploaded_result_survives_attachment_failure_and_recovers_locally`, `test_upload_database_failure_keeps_file_and_blocks_incomplete_backup` |
| Lyria üretimi sırasında Müzisyen erişimi kapatılırsa ücret kaydı kalıyor, ses kaydedilmiyordu. | Ses ilk eserde korunur; oda dosyalaması bekler. Eser ve Yönetim ekranından yerel kurtarma yapılır. | `test_music_room_closed_during_generation_keeps_result_and_charge` |
| Aynı Lyria HTTP isteği tekrar gelirse iki üretim ve iki kullanım oluşuyordu. | Kalıcı istek kimliği ve onay kaydıyla aynı istek mevcut durumu/çıktıyı döndürür. Belirsiz sonuç otomatik tekrarlanmaz. | `test_music_preview_consent_fingerprint_and_replay`, `test_concurrent_music_replay_does_not_generate_twice`, `test_ambiguous_music_outcome_is_not_automatically_retried` |
| Hazır dosya veritabanına kayıtlanamamışsa ZIP onu sessizce atlayabilirdi. | Dosya korunur; açılışta veya kullanıcı eylemiyle kayıt kurtarılır. Kurtarma tamamlanmadan eksik ZIP üretilmez. | `test_music_local_failure_recovery_backup_and_restart_never_reproduce` ve üretim sonucu yedek testi |

Uygulama ayrıntıları: [üretim sonucu yaşam döngüsü](../../tablet/sunucu/production_results.py), [Lyria istekleri](../../tablet/sunucu/music_generation.py), [HTTP bağlantısı](../../tablet/sunucu/atolye.py), [kullanım/doğrulama kılavuzu](../../tablet/URETIM_DOGRULAMA.md).

## Genel durum

| Başlık | Durum | Gerçek davranış, eksik ve dayanak |
| --- | --- | --- |
| Eser, oda ve ajan erişimi | Çalışıyor | `workspace_tools.project/scope`, eser kimliği ve oda seçimini doğrular; görev ve dosya işlemleri esere bağlanır. Yeni HTTP testleri farklı eser/işlem hedefini reddeder. |
| Görev → teslim → denetim → onay → devir | Çalışıyor | `company_ops`, `delivery_review`: teslim sürümü, kaynak ebeveyn sürümü ve dosya özeti saklanır. Ölçütlü teslim denetimden geçmeden onaylanamaz. İki Eşik testi doğru dosyayı sonraki odaya aktarır. |
| İşlem bazında hata ve yeniden deneme | Çalışıyor | `workflow_operations`, `test_workflow_operations`: hata adı/nedeni/son çıktı, denemeye özel onay, sıra, eşzamanlılık ve ZIP korunması. Dış araçların çalıştırılması elle, yerel deneme otomatik. |
| Tek talimattan uzmanların işi kendiliğinden yürütmesi | Kısmen var | `atolye.new_task/process/worker` ajan metin görevlerini yürütür. Eserli talimatlar `company_task_links` ile ekip kayıtlarına bağlanır; ekip kartından açık onayla mevcut göreve ajan metin çalışması başlatılabilir. Üç giriş yolu/atama/kaynak aynı kartta görünür. Ajan sonucunun otomatik medya üretimi veya denetlenmiş teslim sayılması yok. |
| Tüm ajanların görev alması | Çalışıyor | `test_work_reporting.test_registered_roles_all_run_through_demo_worker` kayıtlı rolleri yerel işçiden geçirir. Bu, gerçek uzmanlık kalitesini veya dosya analizi yapıldığını kanıtlamaz. |
| Onaylı yöntemler ve uzman kalitesi | Kısmen var | Kurgu pilotunda görüşme → öneri → fark/onay → sürüm ve görev/eser/ajan kural kapsamı çalışır; `agent_specialization`, `test_agent_specialization`.  `agent_evaluation` örnek, sürüm, değerlendirme ve puan kaydeder. Sabit gerçek eser örnekleriyle uzman bazında kalite kabul seti ve otomatik yöntem terfisi tamamlanmış değil. |
| Dosyalar ve oda klasörleri | Kısmen var | `room_files`: veri kökünde `Odalar/Oda/Ajan veya Oda ortak/Kaynaklar-Taslaklar-Teslimler-Yöntemler`; kalıcı asıl dosya `eser-dosyalari/kimlik`. Üretim sonuçları klasörlenir. Tüm ajan görev çıktılarının otomatik eser/teslim dosyasına dönüşmesi yok. |
| Dosyanın eser, görev ve sürüm izi | Kısmen var | Eser `assets.work`, teslim `company_deliveries`, işlem ve üretim sonucu tablolarında ilişki var. Genel dosya listesinde bütün bağlantıların tek görünümü ve çok dosyalı teslim paketi henüz yok. |
| Hafızanın sonraki işe bağlam olması | Çalışıyor | Kurgu için görev > eser > ajan çözümü, görünür tercih farkı ve sabit görev/teslim bağlamı eklendi. Dosya kimliği/özeti/teslim sürümü de kayıtlı; `test_agent_specialization`.  `workspace_tools.chat_context/save_turn`: tercih, yöntem, seçili kesit ve sohbet geçmişi; önizleme imzası bağlama bağlı. `test_capability_records.test_private_context_must_match_preview_before_model_call` değişmiş bağlamı reddeder ve referansları kaydeder. |
| Tüm dosya türlerini analiz etme | Kısmen var | Sohbet kesiti `.txt/.md/.csv/.srt/.vtt` ile sınırlı; en çok üç dosya ve dosya başına 12 KB kesit. Ses/video, PDF ve DOCX'in içerik olarak incelendiği varsayılamaz. Kaynak: `workspace_tools.chat_context`. |
| Dışarıya veri gönderme seçimi | Kısmen var | Sohbet önizlemesi, Lyria üretim onayı ve model denetim önizlemesi var. Her yeni otomatik iş için ayrıca gönderim kapsamı/onay tanımlanmalı; bağlam seçimi bir genel otomasyon izni sayılmıyor. |
| Gemini model kataloğu ve API bütçesi | Çalışıyor | `test_gemini_catalog`, `test_model_usage`: erişilen modeller, fiyatı kayıtlı model seçimi, rezervasyon, kesinti ve belirsiz kullanım teyidi. Gerçek anahtar ve hesap kotası ayrıca doğrulanmalı. |
| Google Flow görsel/video üretimi | Kısmen var | `production`: alternatif seçenek, desteklenen tarife, kredi veya görsel kotası, seçim onayı ve sonuç kaydı var. Çalıştırma dışarıda elle; sağlayıcı iş kimliği ve API'den sonuç/kredi mutabakatı yok. |
| Lyria ses taslağı | Doğrulama gerekiyor | İstek, maliyet önizlemesi, açık gönderim onayı, MP3 kaydı ve yerel kurtarma taklit sağlayıcıyla doğrulandı. Gerçek model erişimi, yanıt sözleşmesi ve üretim kalitesi canlı hesapta sınanmadı. |
| Suno | Kısmen var | `musicDraftControls` yalnız brief indirir. Suno'da üretim, dinleme ve revizyonun otomatik API zinciri yok. |
| Üretim maliyetleri | Kısmen var | Gemini USD bütçesi, Flow kredisi ve görsel kotası ayrı tutulur; bu teslim Lyria tek istek önizlemesini ekler. Hesaba özgü gerçek tarife/indirim/kota sorgusu yok; son incelemede ücretli sohbet/öneri ve ajan görevi için ortak istek kaydı eklendi. Metin çağrısının maliyeti önizlemede bilinmiyor olarak gösterilir. |
| Yayın takvimi ve yayın onayı | Çalışıyor | `workspace_tools.publication_action/advance_publications`, geçmiş ve belirsiz durum kaydı; `test_model_usage` geçmiş yayın saatinde yeni onay ister, `test_tablet_lifecycle` belirsiz gönderiyi yeniden yollamaz. Üretim onayı yayın onayı değildir. |
| Gerçek platform teslimi | Doğrulama gerekiyor | `social_posts`, `youtube_test`, `x_media`: YouTube özel yükleme, Instagram Reels, TikTok gelen kutusu taslağı ve X kod yolları var. Bu teslim gerçek hesap bağlantısı, yetki ve yayın doğrulaması yapmadı. |
| Yayından öğrenme | Kısmen var | `work_reporting`: bağlı YouTube kanalından ölçüm ve isteğe bağlı günlük takip; ölçüm kaydı aynı dönem için güncellenir. Sonucun otomatik kampanya/içerik önerisine dönüşmesi eksik. `test_work_reporting`. |
| Google raporları ve Gmail | Kısmen var | `google_reports`: Search Console, Ads, AdSense ve en çok beş Gmail ileti önizlemesi sorgulanır. Uygun OAuth kapsamı kullanıcıdan gelir; sonuç metni sohbet taslağına taşınabilir. Ortak sürekli rapor kaydı, otomatik yorum ve e-posta gönderimi yok. |
| Proaktif fırsat önerileri | Kısmen var | `opportunities`: kaynak, tarih, son tarih, not, arşiv ve `(başlık,url)` güncellemesi var. `test_capability_records` kaydı doğrular. 15 Kasım: eser, oda, uygunluk, öneri, sinyal kapsamı ve tekil kampanya görevi bağlantısı eklendi. `test_opportunity_campaigns` (11 test), `opportunity_campaign_browser.cjs`. Düzenli kaynak tarayıcıları eksik. |
| Takvim, özel gün ve yıldönümü içerikleri | Kısmen var | Kısmen var: kullanıcı tarafından girilen tarihli olay kartı → kampanya/görev/taslak zinciri var. Özel gün takvimi, önceden tarama ve hatırlatma yok. |
| Kaynak tarama ve bildirim | Kısmen var | `research_worker` açıkça etkinleştirilen Fed kaynağını yaklaşık 30 dakikada tarar; `feed_watch` son on kaydı ve hatayı saklar. Kalıcı tekil olay/bildirim arşivi yok. `test_fed_snapshot_survives_source_error` hata durumunda son verinin korunduğunu gösterir. |
| Genel görev listesinde tamamlanan ajan adımları | Çalışıyor | Ana cihaz `/api/atolye` listesinde `steps` ve bağlı ekip kayıtları döner; `taskCard` bunları gösterir. Telefonun sade listesi korunur. `test_three_task_entry_paths_share_team_and_agent_records_and_preserve_assignment`. |
| Telefonda ajan görevi ve yayın onayı | Doğrulama gerekiyor | `PhoneHandler` ve telefon sekmeleri var. Kullanıcı 0.56-test.1 açılış/eşleştirmesini ve imzalı 0.57-test.1 genel kullanımını doğruladı. Eşik, Lyria, kampanya ve uzmanlaşma için senaryo bazında cihaz kanıtı ayrıca gerekli. |
| Telefonda ekip teslimi onayı | Çalışıyor | Yeni `phone_deliveries`, `PhoneHandler` dar uçları ve mobil ekran: bekleyen sürüm/dosya/denetim → aynı sürüme karar → tek devir. `test_phone_deliveries` (11) ve gerçek telefon sunuculu Chromium. Bağımsız denetim ve kampanya planı ayrı kalır; fiziksel cihazda ayrıca sınanmalı. |
| Claude, GPT, MCP ve mağaza dağıtımı | İleriye bırakıldı | Google ile ilerleme kararı korunuyor. MCP bağlayıcısı, başka model sağlayıcısı veya mağaza paketi eklenmedi. |

## Oda ve ajan zincirleri

Ortak temel: kayıtlı tüm roller metin görevi alabilir; eser/oda/ajan sohbetinde seçili metin, hafıza ve önceki konuşmayı kullanabilir. Ekip teslimini kullanıcı veya kayda geçirilen bağımsız denetçi değerlendirir. Denetçinin farklı adı olması gerçek uzman bağımsızlığına dair otomatik kimlik doğrulaması değildir. Aşağıdaki zincirlerin bütünü henüz otomatik değildir.

| Oda ve mevcut uzmanlıklar | Kullanılan girdi → kayıtlı çıktı → denetim/devir | Durum ve eksik |
| --- | --- | --- |
| Yazı: Şair, Yazar, Editör, Redaktör, Mizanpajcı, Kitap Yayıncısı | Metin kesiti ve tercih → sohbet/taslak, sürümlü ekip teslimi → kaynak/alinti kontrolleri, kullanıcı onayı → seçili oda | Kısmen var. DOCX/PDF mizanpajı, otomatik kitap paketi ve ödül/çağrı taraması yok. |
| Müzik: Müzisyen, Aranjör, Ses Prodüktörü, Müzik Yayıncısı | Güfte/brief/hafıza → metin önerisi, Suno briefi veya Lyria MP3 → kullanıcı dinleme/denetimi → onaylı ses sürümü Kurgu'ya | Kısmen var. Ajanın ses dosyasını dinleyerek analiz etmesi, otomatik miks ve dağıtım yok. Eşik devri yerel testli. |
| Görsel ve Kurgu: Ressam, Görsel Yönetmen, Video Kurgucusu | Onaylı kaynak sürümü, brief → Flow teklifi, elle üretilen dosya ve işlem çıktıları → denetim/onay → yayın hazırlığı | Kısmen var. Dosya/işlem/devir zinciri testli; gerçek render, altyazı oluşturma ve medya senkronu dış araca bağlı. |
| Tasarı: Proje Yürütücüsü, Araştırmacı | Talimat, Crossref bibliyografyası, kaynak kesitleri → plan/kaynak teslimi → bağımsız denetim → Redaktör/Kurgu | Kısmen var. Tam kaynak metni, otomatik kaynak doğrulama ve uçtan uca araştırma çalıştırıcısı yok. |
| Analiz: Performans Analisti, Gündem Editörü, Fırsat Takipçisi | YouTube ölçümleri veya seçili rapor satırı → yorum/metin ve ölçüm kaydı → kullanıcı → sonraki öneri elle | Kısmen var. Karşılaştırmalı kalite testi, kanal dışı trend bağlayıcıları ve otomatik öğrenme döngüsü eksik. |
| Sosyal Medya: Yayıncı, Koordinatör, YouTube, Instagram, TikTok, X | Onaylı teslim → metin/takvim taslağı → ayrı yayın onayı → durum/geçmiş | Kısmen var. Gerçek hesap testleri ve yorum ayıklama/yanıt döngüsü bekliyor. |
| Reklam ve Pazarlama: Strateji, SEO/GEO, ASO, Bütçe, AdSense, Tanıtım uzmanları | Rapor/brief → kampanya, bütçe ve sonuç kayıtları → bütçe/onay kararı → uygulama elle | Kısmen var. Sürekli fırsat taraması ve otomatik rapor-kampanya eşleşmesi yok. `marketing`, `google_reports`. |
| İş Birlikleri: Gelen Kutusu, İş Birliği, Sponsorluk sorumluları | İzinle seçilmiş Gmail önizlemesi veya kaynak → mesaj taslağı/ekip görevi → kullanıcı kararı | Kısmen var. Otomatik kişi/kurum keşfi, CRM zinciri ve mesaj gönderimi yok. |
| Finans: Makro Analist, Strateji Araştırmacısı | Fed duyurusu, CSV ve Coinbase fiyatı → metin değerlendirmesi, test sonucu, sanal portföy → kullanıcı | Kısmen var. Mikro/temel analiz veri modelleri, strateji sürümleri ve broker bağlantısı yok. |
| Muhasebe: Bütçe Takipçisi | Üretim/kampanya/model kayıtları ve isteğe bağlı belge → gelir/gider/ödeme/tahsilat/CSV → kullanıcı teyidi | Kısmen var. Banka hesap hareketi, otomatik belge eşleşmesi, çift kayıt/işlem mutabakatı yok. `work_reporting`. |

## Finans kapsamı ve erişilebilir ilk dilim

**Kısmen var:** CSV geriye dönük test iki hareketli ortalama, sonraki bar açılışı, tek maliyet girdisi, azami düşüş ve isteğe bağlı %30 doğrulama bölümü kullanır. Ayrı fiyat kayması, pozisyon boyutlandırma kuralı, farklı piyasa dönemi etiketleri ve sürümlü strateji deposu yok. Sonuç SQLite'a kaydolur; yeni finans kayıt testi bunu yeniden okur.

**Kısmen var:** sanal portföy Coinbase Exchange'in USD paritelerinden anlık fiyat alır. Güncellik, bakiye ve adet kontrolü ile yerel işlem kimliği vardır. Bu bir broker deneme hesabı değildir; gerçek borsaya emir göndermez. Aynı kimlik farklı işlem içeriğiyle gönderildiğinde içerik eşleşmesi ayrıca kontrol edilmiyor; gerçek emir bileşenine taşınmadan düzeltilmeli.

| Piyasa/veri | İlk kullanım ve bağımlılık | Durum |
| --- | --- | --- |
| ABD makro | Mevcut Fed resmî RSS ile duyuru kaydı. Sonraki dilimde olay arşivi, ilgili varlıklar ve kaynaklı senaryo kartı. Duyuru özeti otomatik yatırım tavsiyesi sayılmayacak. | Kısmen var |
| Kripto/USD | Mevcut Coinbase fiyat yolu ve yerel sanal portföy; ilk veri adaptörü olarak korunacak. İzleme listesi, çoklu zaman dilimi OHLCV ve protokol/token verisi ayrı işler. | Kısmen var |
| Türkiye makro, döviz, faiz | TCMB resmî açıklamaları ve EVDS aday kaynak. EVDS hesabı/API anahtarı, seri kimlikleri ve güncel servis sözleşmesi doğrulanmadan aktif bağlantı sayılmaz. | Eksik |
| ECB ve Avrupa makro | Resmî RSS aday kaynak; mevcut kodda adaptör yok. | Eksik |
| BIST ve yabancı hisseler | Kullanıcının CSV'siyle offline test mümkün; lisanslı/güncel fiyat, finansal tablo ve kurumsal açıklama bağlayıcıları seçilmemiş. KAP ve SEC birincil kaynak adaylarıdır. | Kısmen var |
| Değerli metaller, diğer döviz ve faiz verileri | Sağlayıcı, gecikme, lisans ve seri kapsamı doğrulanmalı; hazır adaptör yok. | Eksik |
| TradingView / Investing | Atölye'de adaptör yok. TradingView alarm alımı ve broker emir yürütme ayrı entegrasyonlar olacak. Investing erişim biçimi/sağlayıcı sözleşmesi ayrıca seçilmeli. | Eksik |
| Pine Script, strateji sürümleri ve sağlayıcı deneme hesabı | Kod/sürüm kaydı, gerçekçi test motoru ve hesap mutabakatından sonra. Mevcut yerel simülasyon sağlayıcı deneme hesabı olarak gösterilmeyecek. | Eksik |
| Canlı robot ve kesintisiz servis | Ayrı yürütücü, strateji sürümü onayı, pozisyon/günlük kayıp sınırı, veri bayatlamasında durma, tek emir kimliği, acil durdurma ve broker mutabakatı olmadan etkinleştirilmeyecek. | İleriye bırakıldı |

Bir webhook gelmediğinde Atölye yalnız kendi logundan o alarmın hiç oluşmadığını anlayamaz. Sonraki tasarım alınan alarm kimliğini, son teslim zamanını ve beklenen kaynak durumunu izleyecek; TradingView alarm günlüğüyle kontrol adımı sunacak. Resmî belge üç saniyelik yanıt sınırını ve teslimatın bazen başarısız olabileceğini bildiriyor. Yeniden gönderimler tekilleştirilecek. [TradingView](https://www.tradingview.com/support/solutions/43000529348-how-to-configure-webhook-alerts/) · [yeniden gönderim](https://www.tradingview.com/support/solutions/43000735201/)

## Proaktif içerik ve veri sınırları

- **Çalışıyor (yerel):** örnek trend/takvim kartı → uygunluk/kapsam → tekil kampanya görevi → Analiz/Pazarlama/Kurgu/Sosyal Medya → ayrı yayın taslağı onayı. `opportunity_campaigns`, `test_opportunity_campaigns`, yeni Chromium testi. Gerçek trend keşfi ve gerçek medya üretimi otomatik değildir.
- **Eksik:** odaların takip kaynakları, tetikleme koşulları, bildirim eşiği, sorumlu oda ve son tarih hatırlatmaları. Aynı gelişmenin farklı başlıklarla tekrar bildirilmesini önleyen ortak kaynak kimliği yok.
- **Kısmen var:** YouTube'un bağlı kanala ait performans ölçümleri. **Eksik:** YouTube trend bağlayıcısı. `mostPopular` müzik, film ve oyun listeleriyle sınırlı; genel Türkiye, edebiyat veya Reels trendi gibi sunulmayacak. [YouTube resmî kapsamı](https://developers.google.com/youtube/data/guides/implementation/videos)
- **Doğrulama gerekiyor:** Instagram keşif/etiket erişiminin hesap, API çeşidi ve uygulama izinlerine bağlı kapsamı. Bu incelemede Meta'nın [resmî etiket belgesine](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/hashtag-search) erişim 429 verdi; kesin güncel kota doğrulanmış sayılmadı. Kodda genel trend/etiket tarayıcısı yok.
- İlk proaktif içerik dilimi için kullanıcı tarafından girilmiş özel gün/takvim verisi seçilecek; kaynak, tarih, Meczup'a uygunluk gerekçesi, proje ve sorumlu oda kalıcı kartta tutulacak. Karttan kampanya görevi ve onay zinciri bu dalda uygulandı; düzenli takip henüz uygulanmadı.

## Kullanıcı etkisine göre kalan sıra

| Öncelik | Eksik ve kullanıcıya etkisi | Dayanak ve sonraki bağımlılık |
| --- | --- | --- |
| Giderildi | Son incelemede ücretli sohbet/öneri/görev tekrarları ve iki işçinin aynı görevi alması engellendi. Maliyet hesaplanamayan metin çağrıları bunu açıkça gösterir. | `paid_requests`, `atolye.worker`, `test_final_review`; aynı kimlikte aynı sonuç, farklı içerikte ret, belirsizde otomatik tekrar yok. |
| P1 | Gerçek sağlayıcı sonucu ve harcama mutabakatı yok; kullanıcı tahmin ile gerçekleşeni elle karşılaştırıyor. | `production`, `model_usage`; hesap erişimi ve sağlayıcı iş/harcama API'si doğrulaması. |
| Kısmen giderildi | Üç görev yolu ve mevcut ekip kaydına açık onayla ajan metin çalışması bağlandı. Otomatik medya yürütmesi/dosyalama hâlâ yok. | `company_task_links`, `new_task`, ekip kartı; metin sonucu ekip teslimi/onayı yerine geçmez. |
| Giderildi (yerel test) | Liste adımları ve dar telefon ekip onayı tamamlandı; fiziksel cihaz kontrolü ayrı. | `Handler.do_GET('/api/atolye')`, `task_details`, `workspace_access`, `PhoneHandler`; salt okunur özet ve sürüme bağlı ayrı ekip onay yüzeyi. |
| P2 | Fed son durum listesi kalıcı gelişme arşivi ve analiz kartı üretmiyor; kullanıcı gelişmenin önemini elle ayıklıyor. | `feed_watch`, `research_worker`; tekil olay kimliği, yayın tarihi/son başarılı çekim ayrımı, kalıcı bildirim ve onaylı analiz işi. |
| Kısmen giderildi | Fırsat → Eşik kampanyası/görev/taslak/çıkarım tamamlandı. Düzenli kaynak taraması olmadığı için yeni fırsatları kullanıcı giriyor. | `opportunities`, `opportunity_campaigns`, kaynaklı kartların tekilleştirilmesi; sonraki dilimde yerel zamanlayıcı ve kaynak adaptörleri. |
| P2 | Daha ucuz Flow alternatifi süre/adet/sağlayıcıyla filtreleniyor; çözünürlük ve kalite eşdeğerliği otomatik denetlenmiyor. | `productionCard`; seçeneklerin hangi kalite koşuluyla daha uygun olduğu ayrıca gösterilmeli. |
| P3 | Finans araştırması veri sağlayıcıları, temel analiz, strateji sürümleri, fiyat kayması ve deneme hesabı entegrasyonu eksik. | `paper_portfolio`, `workspace_tools.backtest`; makro olay kaydı → veri katmanı → senaryo → sürümlü test → sağlayıcı deneme hesabı sırası. |
| P3 | Kaynak/çıktı dosyalarının tüm görev/teslim bağları ve otomatik ajan dosyalaması tek yerde görünmüyor. | `assets`, `company_deliveries`, `room_files`, işlem/üretim tabloları; ortak ilişki görünümü. |
| P3 | Tek klasörle her işletim sisteminde çalışacak masaüstü paketi yok; bağımlılık kurulumu kullanıcıya kalıyor. | Başlatıcılar Python ister; taşınabilir çalışma verisiyle uygulama dağıtımı ayrı paketlenmeli. |

Çıktı koruması, mükerrer istek ve Eşik fırsat/kampanya bağlantıları uygulandı. Sırada telefon ekip onayı, yerel kaynak takibi ve finans olay kartı var. Canlı al-sat veya yeni model sağlayıcısı bu sırayı öne geçirmez.

## Cihazlar, taşıma ve paylaşım

| Hedef | Gerçek mevcut yol | Durum ve kontrol |
| --- | --- | --- |
| Android tablet | Chaquopy ile Python sunucusu ve WebView; APK kılavuzu kişisel ChatGPT Kitaplığı bağlantısı veriyor. | Doğrulama gerekiyor. PR #1 için kod 56 / `0.56-test.1` imzasız release APK derlendi. Yeni kampanya dalı henüz paketlenmedi. v55 üzerine kurulumdan önce mevcut anahtarla ayrıca imzalanmalı; kullanıcı açılışı doğruladı. Eşik/Lyria ve yeni kampanya dalının cihaz testi bekliyor. |
| MatePad yerleşimi | Oda haritası, kayar Bugün/Ayarlar, alttaki konuş/İş Akışı/Notlar kodda var. | Doğrulama gerekiyor. Yatay ekran, taşınan düğmeler, klavye, dosya seçici ve arka plan davranışı cihazda sınanmalı. |
| Windows, macOS, Linux | Kaynak ZIP'i ve Python 3.10+ ile `tablet/baslat.cmd` veya `sh tablet/baslat.sh`. | Kısmen var. Hazır EXE/DMG veya Python içeren paket yok; bu ortamda üç işletim sistemi testi yapılmadı. |
| Android/iPhone/HarmonyOS telefon | Aynı ağda eşleştirilmiş tarayıcı paneli; ayrı telefon APK'sı yok. | Doğrulama gerekiyor. Gerçek tarayıcı, yeni eşleştirme ve oturum iptali kontrolü bekliyor. |
| iPadOS | Başka ana cihazdaki Atölye'ye tarayıcı paneliyle erişim; yerel sunucu paketi yok. | Kısmen var; Safari cihaz testi gerekiyor. |
| HarmonyOS ana cihaz | Android APK destekleyen cihazda APK uyumluluk denemesi; diğerlerinde başka ana cihaza tarayıcı paneli. | Doğrulama gerekiyor; yerel HarmonyOS paketi yok. |
| Farklı ağdan erişim / 24 saat servis | Ayrıca güvenli uzak erişim ve barındırma gerekiyor. | İleriye bırakıldı; ilk bildirim dilimi Atölye açıkken çalışacak. |
| Mağaza dağıtımı | Hazır mağaza yayını yok. | İleriye bırakıldı. |

**Kişisel yedek:** uygulamanın ZIP'i veritabanını ve kayıtlı dosyaları taşır; eserler, sohbetler ve onay metinleri içerir. Telefon eşleştirmesi temizlenir, hesap belirteç dosyaları dışarıda kalır. Yeni tablolar da taşınır; eski yedek ilk açılışta eklemeli şemayla açılır. `test_backup_archive`, `test_workflow_operations` ve yeni üretim kurtarma testleri dayanak.

**Paylaşılabilir kaynak:** yalnız GitHub commit ağacından ZIP alınmalı. Kişisel yedek, çalışma klasörü veya `veri`/`sunucu/Meczup` dizini kaynak paketine eklenmemeli. `.gitignore` bilinen veri dizinlerini, veritabanlarını, hesap ortam dosyalarını ve imza dosyalarını dışlar. Bu teslim GitHub'a yalnız açıkça seçilen kaynak/test/kılavuz dosyalarını gönderdi. Geliştirici için Python, başlatıcılar ve Android derleme bağımlılıkları kılavuzlarda bulunur.

**Kurulum paketi:** kaynak ZIP'i APK değildir. Mevcut APK bağlantısının farklı hesaplardan erişimi ayrıca kontrol edilmeli. Son incelemede tam JDK 17, Gradle 8.9 ve Android SDK 35 kurularak imzasız release derlendi. Paket kimliği ve sürümü `aapt`, imzasızlığı `apksigner` ile kontrol edildi. Kullanıcının kararıyla imzalama ayrı yapılacak; sertifika eşleşmesi burada doğrulanmadı. [Cihaz sırası](../../tablet/DOGRULAMA.md) ve [kurulum kılavuzları](../atolye/README.md) izlenmeli.

## Yeniden üretilebilir test komutları

Bu dalda değişen dosyalar:

| Grup | Dosyalar |
| --- | --- |
| Sunucu | `tablet/sunucu/atolye.py`, `company_ops.py`, `workflow_operations.py`, `music_generation.py`, `production.py`, `production_results.py`, `yedekle.py`, `paid_requests.py`, `durable_files.py` |
| Arayüz | `tablet/sunucu/web/calisma.js`, `atolye.js`, `index.html` |
| Test | `tablet/test/test_workflow_operations.py`, `test_generation_safety.py`, `test_capability_records.py`, `test_production.py`, `test_final_review.py`, `workflow_operations_browser.cjs` |
| Kılavuz ve rapor | `README.md`, `KARARLAR.md`, `docs/DURUM_RAPORU.md`, `tablet/OKU.md`, `tablet/DOGRULAMA.md`, `tablet/IS_AKISI.md`, `tablet/URETIM_DOGRULAMA.md`, `tablet/MATEPAD_TEST.md` |
| Kaynak paketinden kişisel veri dışlama | `.gitignore` |
| Android test paketi | `tablet/app/build.gradle`, `tablet/imzala_test_apk.sh` |

`tablet` klasöründe:

```sh
python -m unittest discover -s test -v
node test/workflow_operations_browser.cjs
node test/opportunity_campaign_browser.cjs
node test/agent_specialization_browser.cjs
node test/phone_deliveries_browser.cjs
```

İkinci komut Playwright ve Chromium ister; `CHROMIUM_PATH` değişkeniyle Chromium yolu seçilebilir. Tarayıcı testi gerçek kart/form kodunu sahte API ile çalıştırır. Donanım ve hesap doğrulaması yerine geçmez.

Yeni testler: `test_generation_safety.py` (13), `test_capability_records.py` (4). Önceki İş Akışı testleri (6) ve tabanın 15 testiyle ilk teslimde toplam **38**. Son incelemede `test_final_review.py` içindeki sekiz risk testiyle toplam **46**. 15 Kasım kampanya testlerinin 11 ek testiyle güncel toplam **57/57 geçti**. İki Chromium betiği geçti. Üretim testi aynı sonucu tekrar yüklemenin mevcut dosyayı döndürmesini, farklı içeriğin reddedilmesini de doğrular.

Resmî erişim araştırması: [Lyria ve fiyatlandırma](https://aistudio.google.com/docs/pricing#lyria-3), [Fed kaynakları](https://www.federalreserve.gov/feeds/feeds.htm), [ECB kaynakları](https://www.ecb.europa.eu/home/html/rss.en.html), [TCMB EVDS](https://evds3.tcmb.gov.tr/hakkinda), [Coinbase fiyat uç noktası](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-ticker). Bu belgelerin varlığı hesap veya canlı bağlantı testinin geçtiği anlamına gelmez.

## PR #1 son inceleme

Ücretli sohbet/öneri/görev tekrarları için `paid_requests` eklendi; görev alımı atomik hale getirildi. Android/POSIX dosya yeniden adlandırması dizin eşitlemesiyle kalıcılaştırılır. Eski sürüm onayı ve bekleyen sonucun yeni teslimi değiştirmesi yeni regresyon testinde reddedilir. Tarayıcı testi, taşıma hatası sonrası görev formunun aynı istek kimliğini koruduğunu da doğrular.

PR #1 teslimindeki imzasız APK kodu 56, adı `0.56-test.1`, paket kimliği `sanat.meczup.atolye`. İmzalama ayrı teslim kararıydı. Kullanıcı bu sürümün MatePad’de açıldığını ve telefonun bağlandığını doğruladı; Eşik/Lyria cihaz testleri bekliyor. Yeni dalın cihaz listesi: [Fırsattan kampanyaya](../../tablet/FIRSATTAN_KAMPANYAYA.md).


## 15 Kasım: Eşik kampanya geliştirmesi

**Çalışıyor (deneme verisiyle):** fırsat kaynağı/tarihi/kapsamı, eser ve onaylı ses
v2/aralığı tekil kampanya kaydına taşınır. Kitle araştırması ve görsel fikir
bağımsız ekip görevleridir. Analiz → Pazarlama → Kurgu → Sosyal Medya teslimleri
bağımsız denetim ve gerekli kullanıcı onaylarıyla ilerler. Pazarlama brifi
hipotez/kitle/açılış/organik öneri/ölçüt/hedef/üretim maliyeti ve isteğe bağlı
reklam bütçesi/durdurma koşulunu tutar. Değişen brif eski plan onayını sıfırlar.
Sonuç/çıkarım aynı esere bağlı kalır ve sonraki brifte seçilebilir; veri yokluğu
sayıya veya başarı iddiasına dönüşmez. Bu, yeni bir medya/reklam çalıştırıcısı
değildir; kullanıcı ve ajan metin çalışmaları mevcut teslim mekanizmasını kullanır.

**Kritik düzeltme:** onay sonrası dosya değişmişse elle ekip devri artık
reddedilir (`company_ops.delivery_action`). Regresyon, kontrol kaldırıldığında
başarısız oldu ve geri konunca geçti. Kaynak içindeki “hemen yayınla” metni,
fazladan gönderilen `confirmed/consent/action` alanları veya paralel görevin elle
devri kampanya onaylarını atlatamaz. İstek tekrarı ikinci kampanya veya aynı açık
ekip için ikinci ajan çalışması açamaz. Eski ücretli üretim/kurtarma testleri de
geçmeye devam eder; gerçek kredi/emir/yayın veya özel eser aktarımı yapılmadı.

Değişen dosyalar: sunucuda `opportunity_campaigns.py` (yeni), `opportunities.py`,
`marketing.py`, `company_ops.py`, `delivery_review.py`, `atolye.py`; arayüzde
`calisma.js`, `pazarlama.js`, `atolye.js`, `index.html`; testlerde
`test_opportunity_campaigns.py` ve `opportunity_campaign_browser.cjs` (yeni),
`workflow_operations_browser.cjs` (form kapsamı güncellemesi); belgelerde bu
rapor, `KARARLAR.md` ve `tablet/FIRSATTAN_KAMPANYAYA.md`.

**Açık bulgular ve kullanıcı etkisi:**

| Konum | Durum / etki | Sonraki adım |
| --- | --- | --- |
| `atolye.PhoneHandler/workspace_access` | Eksik: telefon eşleşir fakat ekip denetimi/teslim onayı ana cihaz ister. | Görev/yayın onayından ayrı, sürüme bağlı telefon ekip onayı. |
| `opportunities`, `research_worker`, `feed_watch` | Kısmen var: kartlar kalıcı ve göreve dönüşüyor; düzenli trend/özel gün keşfi ve kalıcı Fed analiz bildirimi yok. Kullanıcı fırsatı/gelişmeyi kendisi ekler. | Atölye açıkken kaynak adaptörü → tekil olay → kalıcı kart; finans için resmî olay/kanıtlı değerlendirme. |
| `work_reporting.youtube_video`, `opportunity_campaigns.save_result` | Doğrulama gerekiyor: mevcut rapor geçiş anında izleyici tutunmasını sağlamaz. Hipotez için veri yokluğu açık kaydedilir; kaynaklı manuel ölçüm girilebilir. | Gerçek hesap izinleri ve uygun Analytics sorgusu doğrulansın. |
| `company_ops` / `atolye.process` | Kısmen var: bağlı ajan metin sonucu kalıcı, ama video/altyazı üretimi ve sonuçtan otomatik teslim yok. Kullanıcı gerçek medya çıktısını ekler. | Onaylı üretim çalıştırıcısı; mevcut sonuç/istek kimliği güvenceleri korunarak. |
| `delivery_review.review` | Kısmen var: farklı denetçi adı ve ölçüt başına bulgu zorunlu; ayrı kimlik ve uzman bağımsızlığı doğrulanmıyor. | Kullanıcı denetçisi yaklaşımı; çok kullanıcı kimliği ürün kararı sonrasında. |
| `opportunity_campaigns.seconds` | Doğrulama gerekiyor: sayı/aralık sırası kontrol edilir; dosyanın gerçek süresi otomatik çözümlenmez. Yanlış aralığı denetçi/dinleme kontrolü bulmalı. | Yerel medya üstverisi okuma; ek Android bağımlılığı değerlendirmesi. |
| `paper_portfolio`, `workspace_tools.backtest` | Yol haritası: finans verileri, karşı tez, strateji sürümü, ayrı kayma ve broker deneme hesabı henüz yok. | Resmî olay → kayıt/bildirim, sonra veri/strateji/test; canlı robot daha sonra. |
| `production`, `music_generation` | Doğrulama gerekiyor: sağlayıcı sözleşmesi, gerçek maliyet mutabakatı ve Eşik/Lyria cihaz senaryoları bekliyor. | Gerçek hesap ve cihaz için ayrı doğrulama; bu turda harcama yok. |

[Akış, API kullanımı ve MatePad deneme sırası](../../tablet/FIRSATTAN_KAMPANYAYA.md).
Kullanıcının **0.56-test.1 MatePad açılışı ve telefon paneli bağlantısı** doğrulandı;
Eşik/Lyria akışı ve bu yeni dal henüz cihazda doğrulanmadı. Android sürümü bu turda
değiştirilmedi, yeni APK derlenmedi.


## Görsel ve Kurgu uzmanlaşma pilotu — PR #3 teslim kaydı

Taban `6cb7f5f236401c5ee679bde6fd239bffbc68a20d`; zincir `59dbaeb → 1c8aa0f → 6cb7f5f`.
PR #1/#2 açık. Yeni dal `codex/kurgu-uzmanlasma`; önceki teslimlerin kodu yeniden
uygulanmadı. Mevcut `company_methods`, `memory`, sohbet önizleme imzası,
`company_task_links`, teslim sürümleri ve kişisel ZIP kullanıldı.

| Öncelik / başlık | Durum | Dosya/test dayanağı ve kullanıcı etkisi |
| --- | --- | --- |
| Pilot: görüşme ve iş tanımı | Çalışıyor | `agent_specialization.proposal/approve`, mevcut `company_methods`; onaysız öneri işe girmez, onay yeni sürümdür. `test_unapproved_definition_does_not_apply_and_old_delivery_keeps_version_one`. |
| Pilot: düzeltme ve kapsam | Çalışıyor | Mevcut `memory` + `agent_rule_bindings`; görev/eser/ajan kapsamı, eski/yeni metin ve güncellik kontrolü. `test_feedback_requires_explicit_approval_and_competing_edits_show_staleness`. Eski notlar silinmez. |
| Pilot: gerçek görevde kullanım | Çalışıyor | `workspace_tools.chat_context`, `atolye.task_bundle/process`, `agent_context_snapshots`; üç görev yolu aynı çözücüyü kullanır. Seçili kurallar/model/bağlam önizlemeye bağlıdır; sonradan değişirse onay geçersizleşir. `test_worker_uses_approved_snapshot_after_method_change_and_paid_replay_is_cached` ve gerçek uygulama Chromium testi. |
| Pilot: tercih farkı ve geçmiş | Çalışıyor | Aynı konu için görev > eser > ajan; farklı metinler görünür. Görev ve kaynağı seçilen teslim sürümü kendi bağlamını korur. `test_task_override_is_visible_and_does_not_change_the_next_esik_task`, `test_retry_and_backup_keep_immutable_contexts_and_legacy_records`. |
| 1. Telefon / İş Akışı | Kısmen var | `workflow_operations` hata/son çıktı/tek işlem yeniden denemesini korur. Genel masaüstü görev listesi adımları gösterir. `PhoneHandler` ekip sürümünü/dosyasını açmaz ve ekip onayını kabul etmez. Eşleştirilmiş telefon HTTP testinde GET 404 / POST 403; ajan onayı ekip onayı sayılmaz. Kullanıcı ekip kararı için ana cihaza dönüyor. |
| 2. Ücretli araçlar | Kısmen var | `music_generation`, `paid_requests`, `production_results`, `model_usage` ve önceki testler: Lyria önizleme/onay/tek istek/yerel kurtarma, metin istekleri tekilleştirme ve bütçe. Sağlayıcı gerçek harcama/abonelik kotası mutabakatı ortak değildir; Flow elle yürür, bazı maliyetler bilinmez. Kullanıcı tahmini gerçekleşenle karşılaştırmalı. |
| 3. Dosyalar ve hafıza | Kısmen var | Eser/oda/ajan yetkisi, dosya ve teslim özeti, yeni bağlamda dosya/sürüm izi, ZIP ile kayıtlar korunur. `test_preview_covers_method_memory_file_content_and_access_before_any_model_call`, `test_approved_inherited_file_version_is_captured_without_sending_its_contents`. Tüm medya türlerini otomatik inceleme ve ortak çok dosyalı teslim paketi yok. |
| 4. Fırsattan içerik/kampanyaya | Kısmen var | PR #2 `opportunity_campaigns` ve 11 testi: kaynaklı kart → tekil görev/kampanya → onaylı ses → devir → sonuç/çıkarım. Düzenli takvim/trend keşfi yok; kart kullanıcı girdisidir. `work_reporting` geçiş anı tutunma ölçümü sağlamaz. Ölçülen veri ile önerilen deneme ayrı kalır. |
| 5. Finans | Kısmen var | `research_worker/feed_watch` etkinleştirilen Fed listesini Atölye açıkken tarar; kalıcı tekil olay + ilgili varlıklar + kaynaklı değerlendirme + bildirim zinciri yok. `test_fed_snapshot_survives_source_error` yalnız son listeyi korumayı kanıtlar. Makro/mikro, hisse/kripto/metaller, teknik/temel analiz ayrı veri/yetenek adaptörleri gerektirir. |
| 5. Finans strateji / sanal işlem | Kısmen var | `workspace_tools.backtest`, `paper_portfolio`, `test_finance_backtest_and_paper_trade_persist_without_broker`: CSV tarihsel deneme ve yerel sanal portföy. Strateji sürüm deposu, ayrı kayma, broker deneme hesabı, karşı tez ve sürekli canlı yürütücü yok. Canlı emir bu simülasyonun devamı gibi etkinleştirilemez. |
| 5. Muhasebe | Kısmen var | `work_reporting.payments/ledger`: üretim/kampanya/model giderleri, ödeme ve yerel belge bağı, para birimlerini ayıran rapor/CSV; `test_work_reporting`. Banka/fiş otomatik eşleştirme ve hesap mutabakatı yok; belgeyi kullanıcı bağlar. |
| 6. Dağıtım / taşınabilirlik | Kısmen var | Android yerel sunuculu APK ve kişisel ZIP var; Windows/macOS/Linux kaynak + Python ister. Android/iOS/HarmonyOS telefon tarayıcı panelidir. iOS/HarmonyOS yerel sunucu paketi, hazır masaüstü Python paketi ve mağaza yayını yok. Paylaşılabilir kaynak, kişisel yedek ve kurulum dosyası ayrıdır; `.gitignore` sır/anahtar/veriyi dışlar. |
| Cihaz senaryoları | Cihazda doğrulanmalı | Kullanıcı 0.57-test.1'i sorunsuz kullandı; hiçbir senaryo sırf bu nedenle geçmiş sayılmadı. Yeni pilot ve eski Eşik/Lyria adımları [kısa kontrolle](../../tablet/AJAN_UZMANLASMA.md) ayrı kaydedilmeli. |

PR #3 teslim anında telefon ekip onayı **tamamlanmamıştı**. Ayrı telefon dalındaki güncel durum son bölümde kayıtlıdır; aşağıdaki paragraf önceki değerlendirme kaydıdır.
Önerilen sınır: yalnız eşleştirilmiş oturumun bekleyen ekip kartı, doğru
`job/version/digest`, dosya önizleme ve denetim bulgusu; sonra ayrı karar.
Genel ekip düzenleme/ücretli çalışma/yayın uçları açılmamalı. Güncel test,
telefonun ham bağlamı görmeden bağlamlı ücretli görevi tekrar göndermesini de
engeller; yeni gönderim için ana cihazda inceleme ister. Ayrıntı ve kabul
senaryoları [pilot kılavuzunda](../../tablet/AJAN_UZMANLASMA.md).

Kritik sınırlar: kurallar izin vermez; onaylı bir metin modeli gerçek video
render/altyazı aracı değildir. Konu eşleştirmesi seçili konu anahtarıyla yapılır,
her serbest metin çatışmasının otomatik anlaşıldığı iddia edilmez. Eski serbest
hafıza notları korunur ve mevcut bağlam seçimiyle okunur. Kaynak seçilmemiş elle
üretilmiş teslimin son iş tanımıyla yapıldığı varsayılmaz.

**Doğrulama:** önceki 57 + yeni 15 = **72/72 Python testi**; üç Chromium betiği
geçti. Eser filtresi geçici kaldırılınca Eşik tercihi İz ve Gölge'ye sızdı ve
yeni kabul testi düştü; geri konduktan sonra geçti. Gerçek kredi, emir, reklam,
yayın veya özel eser aktarımı yapılmadı. Video/transkript ve yazılı kılavuz
okunmuş sayılmadı; kullanıcı ölçütleri ve sağladığı video adresi esas alındı.

Değişen dosyalar: `tablet/sunucu/agent_specialization.py` (yeni), `workspace_tools.py`,
`company_ops.py`, `atolye.py`; arayüzde `calisma.js`, `atolye.js`, `index.html`;
testte `test_agent_specialization.py`, `agent_specialization_browser.cjs` (yeni);
belgelerde `tablet/AJAN_UZMANLASMA.md` (yeni), bu rapor ve `KARARLAR.md`.


## Telefon ekip teslimi — güncel teslim ve APK ayrımı

PR #1/#2/#3 okunarak kaynak zinciri `59dbaeb → 1c8aa0f → 6cb7f5f → 9d48524`
doğrulandı. Üç PR da değiştirilmedi/birleştirilmedi. Önce ayrı
`codex/pr3-matepad-58` dalında yalnız sürüm/imzalama kontrolü/MatePad kılavuzu
hazırlandı; kaynak commit **`6a6da24baa64073cc4bc2af44cc67cd805928757`**.
Paket `sanat.meczup.atolye`, **58 / 0.58-test.1**, ARM64+x86_64, imzasız.
SHA-256 `cc3545a6ce8b0660574047bdf68d7ef0f295f9cc32221a707f1ccff3fa53acd7`.
Asıl imza anahtarı, güvenli imza secret'ı ve kurulu sertifika referansı ortamda
bulunmadı; imza/sertifika eşleşmesi yapılmış sayılmadı. Mevcut anahtarla ayrı
imzalama gerekir. APK, kaynak commit'ini içeren JSON ve özet dosyası sohbet
artefaktlarında teslim edilir; APK kaynak deposuna alınmaz.

APK'da 92 kaynak dosyası, 30 Python modülünün derlenen kodu, 15 ön yüz dosyası,
paket/sürüm, ZIP CRC/hizalama, imzasızlık ve veri/test klasörü dışlaması doğrulandı.
Bu APK **yalnız PR #3 pilotudur**, sonradan geliştirilen telefon özelliğini içermez.
Telefon dalı `codex/telefon-ekip-onayi` bu commit'ten açıldı; yeni kaynak ayrıca
çalıştırılmalı/paketlenmelidir. Genel cihaz kullanımı her kabul senaryosunun
geçtiği anlamına gelmez. [Dört pilot kontrolü](../../tablet/MATEPAD_TEST.md).

**Çalışıyor (yerel test):** eşleştirilmiş telefon bekleyen ekip sürümünü, notu,
kabul koşullarını, kaynak/denetim kaydını, sürüme bağlı dosyaları görür; onay veya
gerekçeli düzeltme mevcut `company_ops.delivery_action` üzerinden kaydedilir.
Genel ekip uçlarının eski 404/403 sınırı korunur. Yeni dört dar uç eşleştirme
ister; ana cihaz kodu ayrı telefon portunda eşleştirme yerine geçmez.

Karar oturum/sürüm/dosya özetleri/görülen denetime bağlıdır. Eski sürümü yeni
sürüm diye etiketlemek de reddedilir. Tekrarlanan karar ortak `paid_requests`
kaydından cevaplanır; karar/devir/yanıt aynı SQLite işlemidir. V1 düzeltmesi
tekrar alındığında v2'yi değiştirmez. Yanıt kaybolursa mobil ekran aynı kimlikle
sonucu kontrol eder. Kayıt hatası onayı ve devri birlikte geri alır. Dosya
önizlemesi aynı doğrulanmış baytları verir; başka eser dosyalarını açmaz.

**Test:** önceki 72 + 11 yeni = **83/83 Python testi**; dört Chromium betiği.
Gerçek telefon sunucusu ve 390px ekran testi dosya görüntüleme, v1→v2 değişimi,
eski düğmelerin kapanması, kaydedilmiş karar yanıtının kaybı, tek istekle sonuç
kontrolü, tek v2 devri ve eşleştirme iptalini sınar. İnceleme doğrulaması
kontrolü geçici kaldırıldığında eski incelemeyi v2 diye gönderme testi düştü;
geri konunca geçti. Gerçek kredi/üretim/emir/reklam/yayın yapılmadı.

**Cihazda doğrulanmalı:** yeni dalın gerçek MatePad sunucusu + telefon tarayıcı
üzerindeki dosya seçimi/medya oynatma, ağ kesintisi ve eşleştirme iptali.
[Akış ve kısa kontrol](../../tablet/TELEFONDAN_EKIP_ONAYI.md). Bağımsız denetim ve
kampanya planı onayı telefondaki ekip kararına dönüştürülmedi; ilgili eksik
onay varsa ana cihazda tamamlanır. Telefon üretim veya yayın yetkisi kazanmaz.

**Sonraki geliştirme kaydı:** [Video Kurgucusu uygulamalı değerlendirme](../../tablet/VIDEO_KURGU_YETKINLIK.md).
KURGU-01 Eşik'in onaylı ses kesitinden gerekçeli sahne planı; KURGU-02 örnek
kayıttan zamanlanmış altyazı; KURGU-03 İz ve Gölge için üç konuşmacılı kaba kurgu.
Doğru girdi, gerekçeli kurgu ve teknik ölçüm ayrı değerlendirilecek. Üçü de
planlandı/henüz sınanmadı. PR #3 tercih testleri ve bu turdaki sahte medya
baytları beceri sınavı sayılmadı. `agent_evaluation` henüz global iş tanımı
sürümünü seçemediği için bu referans ve medya/ölçüm kanıtı modeli sonraki işte
bağlanmalı. Bu turda sonuç/puan uydurulmadı.

Değişiklikler: `phone_deliveries.py`, HTTP yönlendirme/yetki, `telefon-teslim.js`,
telefon gezinme/özet ve güvenli dosya önizleme, ortak formun kapalı düğme durumu,
11 HTTP testi ve mobil tarayıcı testi; cihaz ve uygulamalı değerlendirme belgeleri.
