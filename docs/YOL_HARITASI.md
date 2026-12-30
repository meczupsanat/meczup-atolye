# Güncel iş yönü ve sıradaki tek adım

## 30 Aralık 2026 · 0.87-test.5 — güncel

Dal `fix/tablet-denemesi-20261229`. S29 cihaz kabulü sürüyor; sürüm kaydı: [0.87-test.5](surumler/0.87-test.5.md). Sıradaki: sahibin onayıyla `main` → tablette “Güncelle” ve imza.

## 30 Aralık 2026 · 0.87-test.4 — `main`de

Güncel sürüm **0.87-test.4** (kod 94, imzalanmadı) — [sürüm kaydı](surumler/0.87-test.4.md). Dal `fix/tablet-denemesi-20261229`. Tablette **0.87-test.3** kurulu (kod 93). Bu sürüm, kurulumdan sonraki ilk kullanımda görülenleri kapatır: oda geçişinde harita zıplaması, kart kararının iş teklifine dönmesi, yedek denenirken üst çubuk yazısı, platform gündeminde gizlenen neden, kesilen “yarım kalan istek” başlığı. Sıradaki: sahibin onayıyla `main` → tablette “Güncelle”; cihaz kabulü (S29) sürüyor.

## 29 Aralık 2026 · 0.87-test.3 (tablette kurulu)

Güncel sürüm **0.87-test.3** (kod 93, imzalanmadı) — [sürüm kaydı](surumler/0.87-test.3.md). Dal `fix/tablet-denemesi-20261229`, `fix/kurulum-oncesi-20261216` dalının (0.87-test.2, [PR #56](https://github.com/meczupsanat/meczup-atolye/pull/56)) üstünden açıldı; 30 Aralık'ta sahibin onayıyla [PR #65](https://github.com/meczupsanat/meczup-atolye/pull/65) ile `main`e alındı. 30 Aralık'ta tablete kuruldu (kod 93). Tablet denemesinde çıkanlar yedi turda kapanıyor: 1 çalışmayanlar · 2 Meczup'un sesi ve gündem · 3 ekran · 4 Android · 5 küçükler · 6 görünüş ve düzen · 7 kodu bölmek. Tur 1 ([ADR-051](KARAR_GUNLUGU.md)), Tur 2 ([ADR-052](KARAR_GUNLUGU.md)), Tur 3 ([ADR-053](KARAR_GUNLUGU.md)), Tur 4 ([ADR-054, ADR-055](KARAR_GUNLUGU.md)) Tur 5 ([ADR-056](KARAR_GUNLUGU.md)), Tur 5b (tabletin hata kaydından çıkanlar, [ADR-057](KARAR_GUNLUGU.md)) Tur 6 (görünüş ve düzen, [ADR-058](KARAR_GUNLUGU.md)) ve Tur 7 (tıkanan modelin yedeği ve 0.87-test.2'den geçiş testi, [ADR-059](KARAR_GUNLUGU.md)) kodda; kod bölünmedi. Yedi tur bitti; sonrasında görülenler 0.87-test.4’te. Sayılar [project-state.json](../project-state.json) `current.tests` içinde.

## 25 Aralık 2026 · 0.87-test.2 (tablette kurulu, PR #56)

Güncel sürüm **0.87-test.2** (kod 92, imzalanmadı) — [sürüm kaydı](surumler/0.87-test.2.md). Dal `fix/kurulum-oncesi-20261216`, [PR #56](https://github.com/meczupsanat/meczup-atolye/pull/56); `main`e alınmadı. 0.87-test.1'in düzeltme listesini (L1–L21, L23) ve [22 Aralık incelemesinin](incelemeler/2026-12-22-butun-ve-eksikler.md) bütün eksiklerini (A, B, C, D) taşır. `main` ve tablet 0.86-test.2'de (kod 90); o sürümün verisiyle geçiş CI'da sınanır. Sayılar [project-state.json](../project-state.json) `current.tests` içinde. Sıradaki: CI yeşil → sahibin onayıyla Termux'ta imza ve tek sefer kurulum ([KURULUM](KURULUM.md#android-tablet)) → kabul (S29). L22 (kod sağlığı) kurulumdan sonra.

## 22 Aralık 2026 · 0.87-test.1 (kurulmadan geçildi)

Güncel sürüm **0.87-test.1** (kod 91, imzalanmadı) — [sürüm kaydı](surumler/0.87-test.1.md). Dal `fix/kurulum-oncesi-20261216`, [PR #56](https://github.com/meczupsanat/meczup-atolye/pull/56); `main`e alınmadı. Kurulum öncesi son incelemenin düzeltme listesini (L1–L21 ve L23) taşır. `main` ve tablet 0.86-test.2'de (kod 90). Test, ekran ve tablo sayıları [project-state.json](../project-state.json) `current.tests` içinde. Eksikler kapanınca: MatePad'de Termux ile imza ve tek sefer kurulum (sahip) → kabul sihirbazı (S29). L22 (kod sağlığı) kurulumdan sonra. Sahibin elle yapacakları: [KURULUM](KURULUM.md#android-tablet). **23 Aralık:** Kurulum bekletiliyor: 22–23 Aralık denemelerinde çıkan eksikler aynı dalda sırayla kapanıyor ([ADR-030](KARAR_GUNLUGU.md), [liste ve sıra](incelemeler/2026-12-22-butun-ve-eksikler.md)); sonraki aday 0.87-test.2.

## 15 Aralık 2026 · 0.86-test.2 `main`de (kod 90)

Sahibin "Uygula" kararıyla (15 Aralık) #49, depo düzeni dalı (#52) ve #50 merge commit ile `main`e alındı; `main` ucu `40f2d2a`, 1580 Python testi geçti. Eski dallar silindi: depoda `main` ve korunan 4 dal kaldı; boş taslak sürüm sayfası silindi, `v0.86-test.2` etiketi ve sürüm sayfası CI'dan açıldı ([ADR-026](KARAR_GUNLUGU.md)). Sırada: depoyu Private yapmak ve GitHub anahtarı (sahip) → her şey bitince tek sefer kurulum ve S29 kabulü → yol haritasının kalanı ([2026-12-13 yol haritası](incelemeler/2026-12-13-yol-haritasi.md)).

## 13 Aralık 2026 · 0.86-test.2 tek yol haritası

Temiz kurulum sonrası inceleme ve önceden kayıtlı işler tek listede: [2026-12-13 yol haritası](incelemeler/2026-12-13-yol-haritasi.md), karar [ADR-027](KARAR_GUNLUGU.md). Sahip (13 Aralık): "hepsini yapacağız"; Eşik Bölüm 2'ye bağlanmaz. Sırada: A düzeltmeler 1–13 (ayrı dal, sahibin "evet"iyle; tasarım düzeltmesi şart, elle seçenekler küçük bir bağlantıya saklanır) → yeni APK ve S29 kabulü → `main` güncellemesi ([ADR-026](KARAR_GUNLUGU.md) planı) ve depo yeniden Private → Dİ-8, Dİ-5, Dİ-11, GitHub bağlantısı → yeni özellikler 19–29 → ileriye 30–33.

## 12 Aralık 2026 · 0.86-test.2 `main`de (kod 90)

PR #49 merge commit ile `main`e alındı; eski dallar silindi, `main` dışında korunan 4 dal kaldı; eski noktalar `main` geçmişinde ([ADR-026](KARAR_GUNLUGU.md)). Kabul sürüyor (tablette temiz kurulum 11 Aralık, S29 sihirbazı). Sırada: depo yeniden Private (sahip) → S29 kabulüne devam → bulunan sorunlar `main`den ayrı `fix/` PR'larıyla (sürüm başına bir PR) → S17 ölçütü sahiple yeniden netleşecek → Dİ-7, Dİ-8, Dİ-5.

## 9 Aralık 2026 · 0.86-test.2 Kapanış adayı (kod 90)

[SON_HAL](SON_HAL.md) 8f ve GEL-026 A..D tamam; [0.86-test.2 kaydı](surumler/0.86-test.2.md). Dal `docs/son-hal-plani-20261203` (PR #49). Sırada: CI → imzasız APK → imza + kurulum (sahip) → S29 → S17 (ölçüt: Eşik Bölüm 2 **yayında**) → `main`.
- **Özellik dondurma (sahip, 10 Aralık; SON_HAL 8f Dİ-2; 13 Aralık'ta bu iş için kalktı, ADR-027):** kurulumdan sonra Eşik Bölüm 2 yayınlanana dek yeni özellik yok, yalnız düzeltme. M16, S30-9, K3 ve Dİ-5 (ruff + black, `main` birleştirmesinden sonra ayrı PR) bu yayından sonra.

## 5 Aralık 2026 · 0.86-test.1 son hal (kod 89)

[SON_HAL](SON_HAL.md) 8e ve [0.86-test.1 kaydı](surumler/0.86-test.1.md). Dal `docs/son-hal-plani-20261203` (PR #49).
- **Sıradaki tek adım:** D13 (açık PR'lar #17, #25, #26 kararı) → D1 imzasız APK (son commit) → imza (Termux, D5) → kurulum → S29 kabul + S17 (Eşik Bölüm 2 gerçek iş).
- **Kurulumdan sonra (sahibin kararı):** S30-9 GitHub dal/PR izni ve onaylanan geliştirme önerilerinin periyodik güncellemesi; Telif Takip Ajanı (`K3`) ayrı GEL adayı.

## 2 Aralık 2026 · GEL-025 / 0.85-test.1 Yaşayan Otomasyon (kod 88)

[GEL-025](gelistirmeler/GEL-025-yasayan-otomasyon-085.md), [ADR-024](KARAR_GUNLUGU.md) ve [0.85-test.1 kaydı](surumler/0.85-test.1.md) güncel kaynak/test ayrımını tutar. Aşama 1 (`K1–K17`), Aşama 2 planındaki tüm 6 faz, kapatılan 7 otomasyon boşluğu, **Tasarı Aktif Radarı → Meczup Çoklu Oda Dağıtımı → Anlık Derin Tarama**, **1/3/5 saatlik oda periyotları + konuşarak yönetim (Meczup/Oda/Ajan)**, **tek tık beceri aktivasyonu + yeni eserlere taşınan uzmanlık**, **görev anı canlı web araması** ve **Radar İz Defteri** **`0.85-test.1` (`versionCode 88`)** adayında tamamlandı: bir kez bağla kalıcı kalsın (`remember=True`, 1-tık OAuth2 PKCE, otomatik yenileme + Meta 60 günlük uzatma, Android oto-başlangıç + `BootReceiver`, telefon HTTP kalıcılığı), üst başlıkta `Atölye` karşısında canlı durum şeridi (`oda · ajan · iş · onay`), K1 hibrit oda/Meczup yönetimi, K4 3-katmanlı otonomi/bütçe/doğrudan Gemini Pro sohbet + tek yayın-takvim onayı + eser başı şiir izni & K13 Mühürlü Kitap Kalkanı, K5 FFmpeg’siz sade MatePad, K6 0-token yerel model yönlendirme + yerel Ollama (`local_openai`), K9 Tasarı Aktif Radarı + 10 odada `1/3/5 saat` açık web araştırması + ücretsiz model önceliği + 4 adımlı `Uzman Oda → Meczup → Tasarı & Kurgu → Sosyal Medya` tek onay hattı + 2026–2027 Diyanet dinî/resmî/kültürel/toplumsal takvim + canlı yorum otomasyonu + YouTube çoklu hesap/`.webm`, K10 çoklu sosyal hesap/oda eşlemesi, K11 global dil/Gemini TTS WAV dublaj, K12 `1..8` konuşmacılı (solo Meczup dahil) kurgu ve K14 ev dışından Tailscale/HTTPS telefon yönetimi. Sistem belirli eser adlarına kilitlenmeden mevcut ve gelecek tüm eserlerle çalışır. **Ticari kod yok (`K15`); kullanıcıya açık dış esin adı sıfır.**
- **Sıradaki tek adım (`K16`):** İmzalanmamış `0.85-test.1` APK çıktısını yerel `.p12` sertifikasıyla imzalayıp MatePad ve telefonda tek toplu canlı kabul oturumunu yürütmek. Kabul öncesi `main` merge yok.
- **İlerideki ayrı GEL adayı (`K3`):** Eserler yayımlandıktan sonra izinsiz kopya/hak takibi için **Telif Takip Ajanı** (bu sürümde kodlanmadı).

## 25 Kasım 2026 · GEL-024 / 0.84-test.1 Yaşayan Atölye (kod 87)

[GEL-024](gelistirmeler/GEL-024-yasayan-atolye-084.md), [ADR-023](KARAR_GUNLUGU.md) ve [0.84-test.1 kaydı](surumler/0.84-test.1.md) önceki tabanı tutar (`0.85-test.1` bu taban üzerine inşa edildi). Kalıcı şifreli kasa (`AndroidKeyStore` / AES-256-GCM), gerçek Gemini `2.5`/`3.x` ve `%99` ücretsiz kota yürütmesi, birleşik `Ben ↔ Meczup ↔ Oda ↔ Ajan` canlı hiyerarşisi + tek onay paketi + 1 cümlelik düzeltme döngüsü, 3-katmanlı fiziksel klasör düzeni (`Meczup Havuzu → Odalar → Ajan Klasörleri`), 10 odada 36 uzman rol ve FFmpeg gerektirmeyen MatePad Canlı 2.5D Sesli Video (`.webm`) + 6 Kare Ön Kontrol Kolajı `0.84-test.1` (`versionCode 87`) tabanında yer alır.

## 24 Kasım 2026 · GEL-023 / 0.83-test.4 geliştirmesi (kod 86)

[Güncel kısa kayıt](gelistirmeler/GEL-023-DURUM.md), [GEL-023](gelistirmeler/GEL-023-bolum-yayin-tanitim-denetim-dongusu.md) ve [0.83-test.4 kaydı](surumler/0.83-test.4.md) kaynak/test ayrımını tutar. İlk MatePad kurulumu (`0.83-test.1`, `bee4ebb`, yerel `.p12` V2+V3 imzalı) ve `0.83-test.2` / `0.83-test.3` üçlü yeşil CI aşamalarının ardından tüm arayüz, esersiz oda/ajan sohbeti, Meczup dosya koordinasyonu, tek akışta Meczup eylem şeridi, otomatik canlı Gemini kipi, plan onayından tek tık otonom yürütme köprüsü ve 10 odada akıllı uzman yönlendirmesi eksikleri **`0.83-test.4` (`versionCode 86`)** adayında tamamlandı. Ticari kod yok. Sıradaki adım: `Meczup_Atolye_0.83-test.4_aligned-unsigned.apk` çıktısının MatePad’de yerel `.p12` ile imzalanıp güncellenmesi, canlı Gemini anahtarıyla tek toplu cihaz/hesap/eser kabulü.

- **0.84+ PC/masaüstü sürümü için kayıtlı teknik esin notu (plan):** Tablet sürümü mevcut hafif hâliyle korunur; PC sürümünde Meczup’un kendi özgün görsel kimliği korunarak yalnız teknik yöntemlerden (3B Three.js sahne/gölge, sayısal ışık-kontrast ölçümü, ön kontrol kolajı, ses zarfı/boşluk kısaltma) yararlanma planı [teknik esin notunda](urun/ESIN_PC_VIDEO_YUMURTA_STILI_2026-11-23.md) kayıtlıdır.

## 21 Kasım 2026 · Kullanıcının toplu geliştirme kararı

Dar pilot önerisi [GEL-022](gelistirmeler/GEL-022-kisisel-atolye-toplu-tamamlama.md) ile genişletildi: ticari kapsam dışında kalan kişisel geliştirmeler PR #45 üzerinde toplandı. [İmzalı aday ve tek cihaz kabulü](surumler/0.82-test.1.md) güncel durumu gösterir. [Tarihsel gereksinim → kod/test/erişim eşlemesi](gelistirmeler/GEL-022-kapsam-esleme.md) geçerlidir. Kod sonrasında tek toplu regresyon, tek APK adayı ve tek fiziksel kabul oturumu. Main ve kurulu uygulama otomatik değiştirilmez. Geçmiş kabul eksikleri, yeni otomatik test sonucu ile kapatılmaz.

## 21 Kasım 2026 · Kapsamlı inceleme sonrası yön

Kullanıcı artan elle işlem yükü üzerine amaç, güncel uygulama ve ayrı dallardaki fikirlerin birlikte incelenmesini istedi. [GEL-021 raporu](incelemeler/2026-11-21-kapsamli-proje-incelemesi.md) bu denetimin güncel sonucudur. Önerilen geliştirme yönü Eşik'in kısa bir hedefinde ortak hafıza/beceri bağlamı, sınırlı yürütücü, kalite ve günlük akışı bütünleştirmektir. Bu öneri henüz uygulanmadı. Mevcut 0.81 cihaz/telefon/yaratıcı kabulü açık kalır.

## 0.81 entegrasyon adayının açık kabul işi

İmzası ve sertifika eşleşmesi doğrulanan adayla [MatePad ve telefon kabul oturumunu](surumler/0.81-test.1.md)
tamamla. Cihaz ve gerçek eser kanıtını [GEL-020 kaydına](gelistirmeler/GEL-020-birlesik-uretim-ve-064-gecisi.md) işle.
Önceki sürüm maddeleri tarihsel kabul bağlamıdır.

**Bu bir yaşayan belgedir; yeni sürümde güncellenir.** Geçerli sürümün kesin adı ve testi için `../project-state.json` (depo kökü) ve [sürüm kaydına](surumler/README.md) bak.

## Ana dal güvenliği ve kapsam (17 Kasım 2026)
- GitHub `main` son kontrolde **protected=false**. Kullanıcı şu anda GitHub Pro satın almayacak; **bu durum geliştirmeye engel değil**. Depo özel kalır; [ücretsiz GitHub PR ve test prosedürü](GIT_DAL_KORUMA_VE_PR_KURALI.md) uygulanır. Doğrudan `main`e push yasak; onaylanmış ve test edilmiş PR'lar kontrollü biçimde birleştirilir. Bu, GitHub'ın teknik dal kilidi değildir.
- **Tek kod hedefi kişisel Meczup Atölye.** Ticari sürümün arayüzü, hizmeti, hesapları, reklâmı veya ödeme altyapısı şu aşamada **kodlanmayacak**.
- Her kişisel geliştirmeden sonra ticari uyarlama olasılığı [etki günlüğüne](urun/TICARI_URUN_ETKI_GUNLUGU.md) işlenir. Ticari ürün için ancak daha sonra ayrı pazar/maliyet/hukuk/UX analizi ve kullanıcının açık kararıyla kodlama konuşulur.

## 17 Kasım 2026 tarihsel kurulum referansı
- **Kurulu ve kullanıcı tarafından açılmış:** `0.64-test.1`. MatePad'de eski eser/görev/dosyalar kullanıcıya göre korunuyor.
- **Henüz tamamlanmadı:** gerçek uçtan uca özellik, telefon, yedek geri yükleme ve sanatsal/gerçek hesap kabulü.
- **Sıradaki tek iş:** [GEL-001 — 0.64 gerçek cihaz ve eser kabulü](gelistirmeler/GEL-001-064-gercek-kabul.md). Kullanıcı yeni özel yedek alır, sonra gerçek Eşik ve telefon zinciri dener. Diğer modüller bir toplu oturumda.
- **Değişiklik yapmadan önce:** `main` kaynak ağacındaki mevcut implementasyonu oku, PR #8 ve #9'da zaten tamamlanan işleri tekrar etme.

## GEL-006 — serbest Meczup sohbeti ve hiyerarşik görev yolu (18 Kasım 2026)
[Kullanıcının MatePad kanıtı ve ADR-018](gelistirmeler/GEL-006-serbest-meczup-sohbeti-hiyerarsi-067.md): Sohbet metni **otomatik talimata dönüşmeyecek**; seçilen cümle/konuşma veya doğrudan emir ayrı talimat önizlemesinden geçer. Mevcut Meczup→Oda→Ajan ve geri bildirim oda üzerinden Meczup'a/Ben'e izlenir. Direkt oda/ajan sohbet ve görevleri Meczup'u zorunlu ara aşama yapmaz. [Taslak PR #23](https://github.com/meczupsanat/meczup-atolye/pull/23), 0.67-test.1 ayrı kod; 186 test/unsigned Android başarılı, gerçek MatePad kabulü yok. PR #19 → #21 → #23 Codex inceleme sırası, main merge kullanıcı onayına bağlı. Eski 0.64 kabulü P0 açık.

## GEL-005 — yeni ayrı dalda 0.66-test.1 (18 Kasım 2026)
Kullanıcının Word dökümüne dayanarak [eksik işler matrisi](gelistirmeler/GEL-005-ACIK_ISLER_MATRISI.md) oluşturuldu ve [GEL-005](gelistirmeler/GEL-005-rehber-esin-karar-066.md) kişisel yeni kaynak adayı `feature/GEL-005-rehber-esin-karar-066` üzerinde geliştirildi. **Mevcut Meczup'a eser/hafıza temelli kişisel çalışma yansıması**, **Tasarı'ya kanıtlı Esin Atlası**, **karar/gelişim izleme** eklendi; 0.65 beceri kataloğunun üst dalı. `main` 0.64 korunur. Beceri araç yürütme, gerçek render/ASR, geniş sürekli tarama, ticari hesap ve canlı finans işlevleri **bu adayda tamamlanmadı**. 0.65 eski Rehber belge adının 0.66 kaynak adayına taşınması geçmiş planı silmez; Codex denetimi ve kullanıcı kabulü gerekir.

## Ayrı dalda yeni sürüm adayı: 0.65-test.1 ajan becerileri (18 Kasım 2026)
- **Kullanıcı kararıyla doğrudan kodlandı:** [GEL-004](gelistirmeler/GEL-004-agent-skills.md); hazır ve kullanıcı tanımlı sürümlü beceriler, ajan/eser izinleri, sohbet/görev önizleme ve eski bağlamı koruma.
- **Kaynak:** `feature/GEL-004-agent-skills-katalog`, [taslak PR #19](https://github.com/meczupsanat/meczup-atolye/pull/19). **Main'e birleştirilmedi.**
- **Sürüm kaydı:** [0.65-test.1](surumler/0.65-test.1.md). İmzasız aday/CI cihaz kabulü değildir; Android unsigned ve Node/Python test kanıtları ayrı tutulur.
- **Codex zamanı:** Kullanım hakkı açılana kadar kullanıcıya görev taşıtma; açılınca PR'ı bağımsız denetle, eksikleri aynı dalda düzelt, gerekli testlerden ve kullanıcı kararından önce merge yapma.
- **Ayrım:** Önceden 0.65 için planlanan `GEL-002` kişisel Rehber burada **henüz uygulanmadı**; sürüm planı ve birleştirme sırası incelemede netleştirilmeli. `GEL-001` 0.64 gerçek cihaz/eser kabulü **P0 olmaya devam ediyor**.

## Yeni keşif: Kişiselleştirilebilir rehber
17 Kasım 2026 görüşmesinde Meczup koordinatörünü kullanan **tek kişisel Rehber** fikri ve ticari Atölye potansiyeli ortaya çıktı. [Esin haritası](urun/ESIN_KAYNAKLARI_2026-11-17.md), [ürün vizyonu](urun/TICARI_ATOLYE_VIZYONU.md), [GEL-002](gelistirmeler/GEL-002-065-rehber-oda-taslagi.md), [GEL-003](gelistirmeler/GEL-003-ticari-karsilama-pilotu.md).

**Aşama ayrımı:** 0.64 çalışan kaynak için GEL-001 cihaz/gerçek eser kabulü **P0 kalır**. Kişisel rehberin 0.65 adayı, ayrı kod dalında planlanabilir; doğrulanana kadar `main`e çalışan özelliğiymiş gibi geçirilmez. Ticari çok kullanıcılı lansman, ücretlendirme ve ödeme sistemleri ilk kodlama kapsamı değil.

## Sıralı büyüme
| Öncelik | Amaç | Dayanak / kabul |
| --- | --- | --- |
| **P0** | 0.64 cihaz, yedek, gerçek Eşik, telefon sürümlü onay, paket, gerçek DOCX ve ekip kökeni | GEL-001; yalnız geçmiş otomatik test yetmez |
| **P1** | Eşik'in gerçek sahne/güfte/sesle hizalı kısa tesliminden nelerin eksik olduğu; final video render/kurgu kararı | Yeni GEL aç; gerçek master/izin ve cihaz koşullarını ayır |
| **P1** | İz ve Gölge'de üç gerçek kayıt, seçili dosya/sıra/izin ve okunur ses-görüntü pilotu | Gerçek A/B/C dosyası ve kişi izinleri |
| **P1** | Meczup kitabından gerçek bir şiirin biçim korunarak redaksiyon/çıkış kabulü | Mühürlü asıl ile çalışma nüshası ayrımı |
| **P1** | Kişisel Atölye'de **mevcut Meczup'un çalışma yansıması**: kayıtlı eser/görev/hafıza/karar izleri + onaylı kişisel ilkelerin sürümü; gerçek konuşma/görev bağlamında isteğe bağlı kullanım | ADR-017; ticari tanışma ve oda kurma kesinlikle kişisel kapsamda değil |
| **Gelecek / KODLAMA YOK** | Ticari Atölye: yeni kullanıcının ilk sohbeti ve kişisel oda tasarımı yalnız belgelenir; analiz ve kodlama için ileride yeni açık karar gerekir | GEL-003; ticari etki günlüğü, henüz pazar deneyi yok |
| **P2** | Tekrarlanan ses/görsel/belge işlerini azaltan güvenli otomasyon, günlük kullanım sadeleşmesi | İlk gerçek üretimden ölçülen sürtünmeler |
| **P2** | Uygun zamanda güvenli uzaktan erişim, yetkili sağlayıcılar, daha taşınabilir masaüstü ve yayın ölçümü | Ayrı gereksinim, yetki ve ücret doğrulaması |

## Bu dosyanın kapanış kuralı
Her çalışmanın sonunda şu satırları güncelle:
- **En son doğrulanan sürüm/commit**, geçerli GEL ve PR.
- **Neyi teknik olarak tamamladık?** Hangi test tam olarak geçti?
- **Kullanıcı hangi gerçek cihaz/yaratıcı kararı verdi?**
- **Engel, risk ve tek sıradaki iş** nedir?

İşin izini yalnız sohbet mesajında tutma. Açık görünen, henüz onaylanmamış bir fikri bitmiş özellik diye taşıma.
