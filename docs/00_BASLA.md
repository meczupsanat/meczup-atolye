# Meczup Atölye — her araç için tek başlangıç noktası

## 30 Aralık 2026 · 0.87-test.6 — güncel

Güncel sürüm **0.87-test.6** (kod 96, imzalanmadı) — [sürüm kaydı](surumler/0.87-test.6.md). Dal `fix/tablet-denemesi-20261229`. Dışarıdan geleni önce Python ayıklar, işe yarayan kasada kalır (ADR-061); 0.87-test.5 kurulmadan geçildi, içindekiler bunda. 31 Aralık: Atölye sahip gibi kullanılıp incelendi; [listedeki](incelemeler/2026-12-31-sahip-gibi-kullanim.md) dokuz kritik kapandı (ADR-062). Sıradaki: GitHub'da tam takım, kalan orta bulgular ve sahibin kaldırma kararı. `main` ve kurulum bekler.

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

## 15 Aralık 2026 (birleştirme öncesi) · `main` 0.64'teydi, çalışma PR #50 dalındaydı

`main` henüz birleştirilmedi; orada eski **0.64-test.1** duruyor. Güncel çalışma dalı `fix/ilk-bes-duzeltme-20261213` ([taslak PR #50](https://github.com/meczupsanat/meczup-atolye/pull/50)). Bu dal 0.86-test.2'yi, depo düzeni hazırlığını, 13–15 Aralık yol haritası düzeltmelerini ve PR #51'in GEL-027 belgelerini taşır ([yol haritası](incelemeler/2026-12-13-yol-haritasi.md), [GEL-027](gelistirmeler/GEL-027-hafiza-sarayi-ve-evrensel-irade-mimarisi.md)). Tablette 11 Aralık temiz kurulumuyla 0.86-test.2 var. `main`e birleştirme ve depo düzeni sahibin "uygula" kararını bekler; sahibin kuralı: her şey bitmeden yeni kurulum yok. Aşağıdaki 12 Aralık bölümü birleştirme **sonrası** planlanan durumu anlatır, bugünkü `main` değildir.

## 12 Aralık 2026 · 0.86-test.2 `main`de (birleştirme sonrası planlanan durum)

O dönemin dalı `main`, sürümü **0.86-test.2** (kod 90, imzalanmadı) — [sürüm kaydı](surumler/0.86-test.2.md). PR #49 merge commit ile, ardından depo düzeni PR'ı `main`e alındı ([ADR-026](KARAR_GUNLUGU.md)). `main` dışında yalnız `main`e girmemiş commit taşıyan 4 dal korunur (GEL-008, GEL-009, GEL-010, esin taraması); eski geri dönüş noktaları (`30f0257`, `2725c96`, `9bfc67e`) `main` geçmişinde, `arsiv/` etiketi açılamadı (ADR-026). Uygulama tablete temiz kuruldu (11 Aralık); S29 kabul sihirbazı sürüyor. Yeni iş `main`den açılan ayrı `fix/` veya `feature/` dalında, sürüm başına bir PR ile. Sıradaki: depo yeniden Private (sahip) → S29 kabulüne devam → bulunan sorunlar ayrı PR'larla.

## 9 Aralık 2026 · 0.86-test.2 Kapanış adayı

O dönemin dalı `docs/son-hal-plani-20261203`, PR #49 → `main`. Güncel sürüm **0.86-test.2** (kod 90, imzalanmadı) — [sürüm kaydı](surumler/0.86-test.2.md). Tek kaynak [SON_HAL](SON_HAL.md) **8f** (sadeleştirme turu M1–M29) ve [GEL-026](gelistirmeler/GEL-026-mimari-evrim-ve-esin-plani.md) A..D — hepsi tamam (D4 `a0365e7`). Sıradaki: PR #49 CI yeşil → imzasız APK → MatePad'de Termux imza + kurulum (sahip) → S29 kabul sihirbazı → S17 Eşik Bölüm 2 gerçek iş → `main`; depo sonra yeniden Private. Aşağıdaki 0.86-test.1 ve daha eski bölümler tarihseldir.

## 5 Aralık 2026 · 0.86-test.1 son hal kurulum adayı

O dönemin dalı `docs/son-hal-plani-20261203`, PR #49 → `main`. Güncel sürüm **0.86-test.1** (kod 89, imzalanmadı) — [sürüm kaydı](surumler/0.86-test.1.md). Tek kaynak [SON_HAL](SON_HAL.md): kararlar 3 ve 8b, uygulama durumu ve devir notu **8e**; dış servisler [S30](S30_DIS_SERVISLER.md); kararların özeti [ADR-025](KARAR_GUNLUGU.md). S1–S31 ve D2–D16 kodlandı; sıradaki: D13 (açık PR'lar) → D1 (son commit'ten imzasız APK) → Termux'ta imza → kurulum → uygulama içi kabul sihirbazı (S29) + S17 gerçek iş. Aşağıdaki GEL-025 ve daha eski bölümler tarihseldir.

## 1 Aralık 2026 · GEL-025 / 0.85-test.1 Yaşayan Otomasyon geliştirmesi (tarihsel)

O dönemin dalı `feature/GEL-025-yasayan-otomasyon-085`, [GEL-025](gelistirmeler/GEL-025-yasayan-otomasyon-085.md), [ADR-024](KARAR_GUNLUGU.md) ve [0.85-test.1 sürüm kaydı](surumler/0.85-test.1.md) güncel kaynaktır. Kullanıcının onayladığı `K1–K17` kararlarının tamamı kodlandı: bir kez bağla kalıcı kalsın (`remember=True`, 1-tık OAuth2 PKCE, otomatik yenileme + Meta 60 günlük uzatma, Android otomatik başlangıç + `BootReceiver`, telefon HTTP kalıcılığı), K1 hibrit oda/Meczup denetimi, K4 3-katmanlı otonomi/bütçe/doğrudan Gemini Pro sohbet + tek yayın-takvim onayı + K13 Mühürlü Kitap Kalkanı, K5 FFmpeg’siz sade MatePad, K6 yerel Ollama, K9 yaşayan Meczup + 10 özel gün + 3+ uzman önerisi + canlı yorumlar, K10 çoklu sosyal hesap/oda eşlemesi, K11 global dil/Gemini TTS WAV dublaj, K12 `1..8` konuşmacılı (solo dahil) kurgu ve K14 ev dışından telefon yönetimi. Ticari Atölye kapsam dışı (`K15`); yalnız etki günlüğüne işlenir. İmzalı APK kurulumu, gerçek MatePad + telefon ve canlı hesap kabulü tek toplu oturuma bırakılır (`K16`).

## 25 Kasım 2026 · GEL-024 / 0.84-test.1 Yaşayan Atölye geliştirmesi

Önceki taban dal `feature/GEL-024-yasayan-atolye-084`, [GEL-024](gelistirmeler/GEL-024-yasayan-atolye-084.md) ve [0.84-test.1 sürüm kaydı](surumler/0.84-test.1.md) (taslak PR #47). Kullanıcının `Ben ↔ Meczup ↔ Oda ↔ Ajan` canlı hiyerarşisi (oda içi devirde oda yönetimi, odalar arası devirde Meczup denetimi, tek birleşik onay paketi ve 1 cümlelik düzeltme döngüsü), kalıcı şifreli kasa (`AndroidKeyStore` / AES-256-GCM), gerçek Gemini `2.5`/`3.x` + `%99` ücretsiz kota yürütmesi, 3-katmanlı fiziksel klasör düzeni (`Meczup Havuzu → Odalar → Ajanlar`), 10 odada 36 uzman becerisi ve MatePad üzerinde FFmpeg gerektirmeyen Canlı 2.5D Sesli Video (`.webm`) Stüdyosu kodlandı. Ticari Atölye kapsam dışı. İmzalı APK kurulumu, gerçek cihaz/hesap ve sanatsal kabul ayrı tutulur.

## 23 Kasım 2026 · GEL-023 / 0.83 geliştirmesi

O dönemin dalı `feature/GEL-023-global-atolye-083`, taslak PR #46. Önce [güncel kısa devam kaydını](gelistirmeler/GEL-023-DURUM.md), sonra [0.83 kanıtını](surumler/0.83-test.1.md) oku. Sohbet/sade masa, çok dilli üretim-paket-yayın-ölçüm ve uzun çeviri/seçili düzeltme kodlandı. Bölüm olayları mevcut kampanya ve oda işlerine kaynak girdisi olarak bağlandı. Son doğrulanan kod `571e2e4`: **578 Python / 20 Chromium başarılı**. Sıradaki iş bu girdileri önizlenmiş kapsam/maliyetle özgün tanıtım üretimine, tek toplu incelemeye ve mevcut yayın kararına bağlamaktır. Diğer kişisel açıklar kısa kayıtta; Ticari Atölye kapsam dışı. Yeni APK/Android/imza veya gerçek hesap/cihaz/yaratıcı kabul yok. Önceki imzalı 0.82 kaydı korunur.

## 22 Kasım 2026 · Açık kişisel yayın döngüsü

[Eşik bölümünün çok odalı denetim, yayın, tanıtım ve öğrenme döngüsü](gelistirmeler/GEL-023-bolum-yayin-tanitim-denetim-dongusu.md) kullanıcı örneğiyle incelendi. 0.82 imzalı adayın testleri başarılı. Tam yayın döngüsünün eksik bağlantıları GEL-023’te kayıtlı ve geliştirme bekliyor.

## 21 Kasım 2026 · Aktif çalışma: kişisel 0.82 toplu tamamlama

Kullanıcı **ilk sürümden beri kaydedilen kişisel açık işlerin ticari Atölye hariç kodlanmasını ve en sonda toplu test edilmesini** onayladı. Güncel dal `feature/GEL-022-kisisel-atolye-082`, [GEL-022](gelistirmeler/GEL-022-kisisel-atolye-toplu-tamamlama.md) ve [kapsam eşlemesi](gelistirmeler/GEL-022-kapsam-esleme.md) başlangıç noktasıdır. 0.82 imzalandı. [Sürüm kaydında](surumler/0.82-test.1.md) doğrulanmış paket, test sonuçları ve sıradaki MatePad/telefon kabulü var. Aşağıdaki 0.81 ve daha eski notlar tarihseldir; aktif talimatın yerine geçmez. Yeni sohbette kullanıcıya geçmişi yeniden anlattırma.

## 21 Kasım 2026 · Güncel kapsamlı inceleme

[GEL-021 raporu](incelemeler/2026-11-21-kapsamli-proje-incelemesi.md) amaçları, 0.81 kaynağını, ayrı dal fikirlerini, yeniden çalıştırılan testleri ve önerilen Meczup akışını birlikte değerlendirir. Yeni uygulama kodu veya yeni kabul edilmiş kapsam değildir. `main` 0.64 referansıdır, güncel 0.81 uygulama adayı [PR #42](https://github.com/meczupsanat/meczup-atolye/pull/42) üzerindedir. Yeni araca devrederken çalışılan dalı da belirt. Aşağıdaki tarihli eski sürüm notlarını güncel kabul sonucu sanma.

**Bu dosya bir sürüme bağlı değildir.** Codex, Claude Code, ChatGPT, Gemini, bir geliştirici veya başka bir araç yalnızca bu GitHub deposuna erişerek işe başlayabilsin diye hazırlanmıştır.

## 60 saniyelik devir
1. Depodaki `main` dalını ve `project-state.json` dosyasını aç. **Geçerli sürüm, kabul düzeyi, kaynak ve tek sıradaki iş** burada tutulur.
2. Önce [kuruluş felsefesini](KURULUS_FELSEFESI.md), sonra [projenin kimliği ve hedeflerini](PROJE_PUSULASI.md) ve [mimari haritayı](MIMARI_HARITASI.md) oku. Böylece bu uygulamanın neden var olduğunu, ne yaptığını ve neyi henüz yapmadığını ayırt et.
3. `project-state.json` içindeki `current.release_record` dosyasını ve [sürüm kayıtlarını](surumler/README.md) aç. Bu sürümün kodu, testleri, imzası, kurulumu ve eksikleri ayrı kanıtlardır.
4. [Geliştirme yol haritasını](YOL_HARITASI.md) ve [bağımsız geliştirme kayıtlarını](gelistirmeler/README.md) oku. İlgili **GEL** dosyasından devam et.
5. [Sürüm / devir protokolüne](SURUM_VE_DEVIR_PROTOKOLU.md), [güvenlik ve dosya sınırlarına](GUVENLIK_VE_DOSYA_HARITASI.md) ve [karar günlüğüne](KARAR_GUNLUGU.md) uy.
6. Yeni bir işe başlamadan, **gerçek kaynak kodunu** ve testlerini oku. Geçmiş rapordaki “planlandı” veya “testte geçti” ibaresini “kullanıcı cihazında tamamlandı” diye yorumlama.
7. Çalışma sonunda kaynak commit'ini, PR'ı, test sonuçlarını, açık engelleri ve **bir sonraki somut adımı** GitHub'a yaz. Sadece sohbet içinde bırakma.

## Kanonik doğruluk sırası
- **Gerçekte çalışan kod:** seçilen commit'in `tablet/` kaynakları.
- **Geçerli sürüm işaretçisi:** kökteki `project-state.json`.
- **Sürümün tarihsel kabul delilleri:** `docs/surumler/<sürüm>.md`.
- **Bugünün sıradaki işi:** `docs/YOL_HARITASI.md` ve ilgili `GEL-XXX`.
- **Sistemin nedenleri ve sınırları:** bu klasördeki sürekli belgeler ve `KARAR_GUNLUGU.md`.
- **Eski raporlar/PR'lar:** tarihsel kanıt; son durumu geçersiz kılamaz.
- **Özel eserlerin aslı, imza ve parolalar:** depoda bulunmaz; eksik girdiler olarak dürüstçe belirtilir.

## Zorunlu yeni çalışma kuralı — ana dal ve iki ürün fikri
**Kod yalnız kişisel Meczup Atölye için yazılır.** Ticari Atölye `docs/urun/` altında düşünce/hipotez olarak güncel tutulur; ticari geliştirme **şimdilik yasak**, ayrı analiz ve kullanıcı kararı gerek. Her kişisel kod/GEL değişikliğinde [ticari etki günlüğü](urun/TICARI_URUN_ETKI_GUNLUGU.md) güncellenir. `main` için [koruma ve PR şartları](GIT_DAL_KORUMA_VE_PR_KURALI.md) okunur. GitHub Free'de özel deponun `main` dalı teknik olarak korunmuyor ve kullanıcı ücretli plana geçmiyor. **Ayrı dal + PR + yeşil kontroller + gerekiyorsa gerçek cihaz/kullanıcı kabulü** disipliniyle geliştirmeye devam edilir; bu bir teknik kilit değildir.

## 18 Kasım 2026 — Meczup serbest sohbet/görev ayrımı, GEL-006
Gerçek MatePad ekranında `Meczup'la konuş` alanının her mesajı `Yeni talimat` hâline getirdiği kanıtlandı. Kullanıcıya göre Meczup doğal sohbet etmeli; yalnız açık seçilmiş cümle/konuşma veya bilinçli doğrudan talimat görev formuna gitmeli. Emir: **Ben → Meczup → oda → ajan**, geri dönüş **ajan → oda → Meczup → Ben**; doğrudan oda/ajan yolları ayrı. [ADR-018](KARAR_GUNLUGU.md), [GEL-006](gelistirmeler/GEL-006-serbest-meczup-sohbeti-hiyerarsi-067.md), [taslak PR #23](https://github.com/meczupsanat/meczup-atolye/pull/23). **0.67-test.1 ayrı kaynak/unsigned aday**; 186 test + Android imzasız build kaynak SHA `4924dd681c271b954cb0e6e4ed667f99a593a42a` ile başarılı. **Main/kurulu 0.64 değişmedi; imzalı APK veya gerçek MatePad kabulü yok.** Codex bağımsız inceleme/merge izni kullanıcıda.

## 18 Kasım 2026 — kişisel/ticari kapsam düzeltmesi (ADR-017)
**Kullanıcının açık kararı:** Kişisel Atölye'de yeni tanışma soruları, ihtiyaçtan oda tasarlama veya ilk kurulum **yok**. Bunlar yalnız gelecekteki **ticari ürünün** fikri; ticari kodlama yapılmaz. Kişisel Meczup zaten kullanıcının mevcut eser, iş, hafıza ve kararlarını temel alan çalışma yansıması olmalıdır. `feature/GEL-005-rehber-esin-karar-066` içindeki hatalı onboarding koddan çıkarıldı; kullanıcı tarafından onaylı ilkeler yalnız açık bağlam onayıyla dış modele iletilebilir. [ADR-017](KARAR_GUNLUGU.md), [GEL-005](gelistirmeler/GEL-005-rehber-esin-karar-066.md). `main` değişmedi; yeni APK imzalanmadı veya cihazda kabul edilmedi.

## 18 Kasım 2026 — kullanıcının Word eksik işler dökümü ve yeni 0.66 kişisel aday
11 sayfalık **kullanıcı eksik işler dökümü** [tam metin arşivi](gelistirmeler/GEL-005-KULLANICI-DOKUMU-2026-11-18.md) ve sekiz başlık korunarak [GEL-005 matrisi](gelistirmeler/GEL-005-ACIK_ISLER_MATRISI.md) ve [GEL-005 geliştirme kaydına](gelistirmeler/GEL-005-rehber-esin-karar-066.md) aktarıldı; belge dosyasının kendisi özel depoya eklenmedi. Sürüm adının karışmasını önlemek için: **0.64 kurulu imzalı**, **0.65-test.1 skills yalnız önceki kaynak adayı (PR #19)**, **0.66-test.1 Rehber/Esin/Gelişim + önceki skills yeni ayrı dal** `feature/GEL-005-rehber-esin-karar-066`. İmzalı ve MatePad'de kabul edilmiş yeni APK **yok**; mevcut `main` değişmedi. Codex bağımsız denetimi/cihaz kabulü olmadan merge yok.

## 18 Kasım 2026 — yeni ajan beceri sürümü adayının durumu
Kullanıcının açık kararıyla [GEL-004](gelistirmeler/GEL-004-agent-skills.md) ayrı dalda kodlandı: `feature/GEL-004-agent-skills-katalog`, [taslak PR #19](https://github.com/meczupsanat/meczup-atolye/pull/19). Paketlenmiş ve kullanıcı tarafından önerilip onaylanan **instruction-only skills**, kapsamlı izin, sürüm, sohbet/görev önizleme ve bağlam kaydı bu adayın konusudur. [0.65-test.1 kaynak/derleme adayı](surumler/0.65-test.1.md) **imzalanmış veya MatePad'de kabul edilmiş sürüm değildir**. `main` ve MatePad'in son doğrulanmış imzalı sürümü **0.64-test.1** olarak korunur; GEL-001 açık kalır. Önce tasarlanan GEL-002 rehber hâlâ ayrı/uygulanmamış iştir. Codex kotası yenilendiğinde **bağımsız inceleme, karşılaştırma ve eksiklerin aynı taslak PR'da giderilmesi** istenir; kullanıcı kabulü olmadan merge yok.

## 17 Kasım 2026 — kişisel Rehber / ticari Atölye tasarımı
Bu sohbetten çıkan **yeni ürün kararları** için [esin haritasını](urun/ESIN_KAYNAKLARI_2026-11-17.md), [rehberli ticari vizyonu](urun/TICARI_ATOLYE_VIZYONU.md) ve [0.65 kişisel rehber geliştirme dosyasını](gelistirmeler/GEL-002-065-rehber-oda-taslagi.md) oku. Rehber, **Meczup'un koordinasyonunu da üstlenen tek kullanıcı yüzüdür**. Bunlar **gelecek sürüm planlarıdır**; 0.64'te kodlandığı iddia edilmez. Yeni bir araca devredildiğinde `project-state.json`daki güncel cihaz kabulünün ve GEL-001'in önceliğinin üzerine yazma.

## Ürün ve üretim temeli
Meczup Atölye; Meczup Sanat'ın şiir, kitap, güfte, şarkı, video, araştırma, ekip teslimi, yayın hazırlığı ve kayıtlı kararlarını, **eser merkezli, sürümlü, yerel öncelikli** bir sistemde birleştirir. Ana kullanım yüzeyi **MatePad**, telefon eşleştirilmiş dar inceleme/onay panelidir. Kullanıcı sanatsal, hukuki, mali veya dış eylem doğuran kararları saklı tutar.

İlk gerçek iş sırası: **Ses ve Yankı / Eşik**, **İz ve Gölge üç gerçek konuşmacı pilotu**, **Meczup kitabı gerçek şiir pilotu**. Bu sıra teknik kabul ve malzeme uygunluğuna göre güncellenebilir; sırf bir modül var diye gerçek eser teslimi tamamlandı sayılmaz.

## Bir sonraki araca verilecek kısa talimat
> GitHub `meczupsanat/meczup-atolye` deposunun `main` dalını aç. `docs/00_BASLA.md` ve `project-state.json` ile başla; gösterdikleri güncel sürüm kaydı, yol haritası, geliştirme dosyası, mimari ve güvenlik belgelerini oku. Daha eski sohbetleri temel kaynak sayma. Önce mevcut çalışan kodu ve kanıtı doğrula. Çalıştığın işi ayrı dal/PR'da ilerlet ve tüm değişiklik, test sonucu, sınır ve sonraki adımı GitHub'a kaydet. İmza anahtarını, özel eserleri, kullanıcı veritabanlarını veya parolaları depoya yükleme. Bana gereksiz adımları tek tek yaptırma; cihaz/sanat kabulünü toplu planla.

## Tam ayrıntılı tarihsel devir arşivi
Özet proje pusulasına ek olarak [kullanıcının sağladığı **tam ayrıntılı devir belgesi**](arsiv/Meczup_Sanat_ve_Atolye_Ayrintili_Devir_2026-11-16.md) 16 Kasım 2026 tarihli eser başlıklarını, 52 haftalık İz ve Gölge fikrini, 60 şiirin dizinini, önceki kullanım örneklerini ve yaratıcı kuralları saklar. Bu **tarihsel bağlamdır**; eski sürüm numarasını veya dış dosya bağlantısını güncel sürüm diye kullanma.

## Proje dışında kalan şey
GitHub, **kodun ve proje yönetimi hafızasının** kalıcı kaynağıdır; tabletin canlı veritabanının, hakları kısıtlı eserlerin ve imzalama özel anahtarının otomatik kopyası değildir. Yalnız GitHub bağlantısı projenin **ne olduğunu ve nasıl sürdürüleceğini** anlamaya yeterli olmalı; ancak gerçek üretim / imza / cihaz testi için gerekli izin ve varlıklar ayrıca edinilir.
