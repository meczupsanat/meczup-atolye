# Meczup Atölye — güncel sürüm ve kabul kaydı

**Kayıt tarihi:** 17 Kasım 2026  
**Geçerli ana dal:** `main`  
**En son MatePad'de açılışı doğrulanan sürüm:** **0.64-test.1** / **versionCode 64**  
**Uygulama kimliği:** `sanat.meczup.atolye`

> Bu kayıt 0.64 sürümünün gerçek durumunu gösterir. Önceki `docs/DURUM_RAPORU.md` 0.63 geliştirme kanıtıdır ve tarihsel referans olarak korunur.

## Kaynak geçmişi ve dağıtım

| Öğe | Gerçek durum |
| --- | --- |
| 0.64 uygulama kaynak commit'i | `0ceb0d018fae18cf555b9bcf6f79beab583ce8c6` |
| 0.64 değişiklikleri | [PR #9](https://github.com/meczupsanat/meczup-atolye/pull/9), 0.63'ün üzerine 11 dosyalık değişiklik |
| Önceki toplu geliştirme | [PR #8](https://github.com/meczupsanat/meczup-atolye/pull/8), `46154c06112c41e62114d77e324c65b3bd9a41af` |
| Ana dalın eski hâli | `2725c96293a5f14033eadcdcb2a39a419f7fe629` (v55); `archive/main-v055-before-v064-20261117` dalında korundu |
| Derleme CI dalı | `build/064-test1-secure`; sadece imzasız APK üretimi ve derleme araçları |
| Başarılı derleme | [GitHub Actions #43952979401](https://github.com/meczupsanat/meczup-atolye/actions/runs/43952979401) |
| İmzalı dağıtım | `Meczup_Atolye_0.64-test.1_imzali.apk`, **42.172.339 bayt** |
| İmzalı APK SHA-256 | `4469f16ebf81d348f777624acec4d82ada3aace6b8a11bd2a9db134e1845b376` |
| Beklenen imzalama sertifikası SHA-256 | `d21fa92de8bf719fa9337bdcd92f1fc4acc66e03d01640918256b51973dfa29d` |
| İmza durumu | APK imzası v2/v3 doğrulandı; 0.63 ile sertifika eşleşti |
| Depo dağıtım sınırı | **İmzalı APK GitHub'a yüklenmedi**; repo gizli anahtar/parola içermez. CI artefaktı yalnızca imzasız APK içindir. |

## Kanıt düzeyleri — birbirine karıştırma

### 1. Önceki otomatik test kanıtları
0.64 kaynak çalışmasının [PR #9](https://github.com/meczupsanat/meczup-atolye/pull/9) açıklamasında **152/152 Python testi başarılı** olarak kayıtlı. İki değişen JavaScript dosyası ile Bash imza betiği sözdizimi kontrolü geçmiştir. Bu testler, 17 Kasım'da `main` dalı güncellenirken **tekrar çalıştırılmadı**. Aynı kaynak için Chromium senaryoları önceki ortamda soket kısıtı yüzünden çalıştırılamamıştı; bunlar geçmiş 0.63 testlerinden bağımsızdır.

### 2. Derleme ve imza
GitHub Actions üzerinde JDK 17, Python 3.12, Gradle 8.9, Android SDK Platform 35, Build Tools 35.0.0 ile **release imzasız APK** başarıyla derlendi. Paket yerel güvenli çalışma ortamında kullanıcının mevcut yetkili sertifikasıyla imzalandı. V2/v3 imzası, paket adı ve sürüm doğrulandı. **Özel anahtar veya parola Actions'a, kaynak dosyalarına, raporlara aktarılmadı.**

### 3. MatePad ilk cihaz kabulü — 17 Kasım 2026
Kullanıcının doğrudan bildirdikleri:
1. **“açtım en ufak bir sorun yok”** — 0.64 uygulaması tablete kurulup sorunsuz açılıyor.
2. **“Her şey yerinde en ufak bir eksik yok”** — önceki eserlerin, dosyaların, görevlerin ve kayıtların yerinde olduğu bildirildi.

**Kabul edilen:** İlk kurulum/açılış ve kullanıcının kontrol ettiği eski verilerin korunması.  
**Henüz kabul edilmeyen:** Bütün modüller, şifreli yedek geri yükleme, telefon sürüm onayı, gerçek Eşik ses+görsel zinciri, gerçek kitap/ekip teslimleri, canlı platform erişimi veya yayın kalitesi.

## 0.64'teki belirgin değişiklikler
- **KURGU-02:** Onaylı uzun PCM WAV içindeki seçili en çok 120 saniyelik aralıktan doğrulanabilir altyazı; kaynak, sürüm, ses özeti ve sıfırlanan çıktı zamanı korunur.
- **DOCX şiir biçimi:** Paragraf, paragraf içi satır sonu, sekme ve italik; düzenlenebilir metin ve DOCX/HTML çıktıları.
- **Türkçe TXT:** UTF-8 karakter sınırı ve bozuk kodlama için anlaşılır hata.
- **Ekip ZIP'i:** Rol/hak/not bilgisinin paket kökeniyle dosya kartında görünmesi; aynı ZIP'in iki kez içe alınmasında çoğaltma yapılmaması.

## Uygulama yapısı
- Android uygulama, WebView ve ön plan hizmeti: `tablet/app/`.
- Python sunucu, veri, eser/görev ve üretim akışı: `tablet/sunucu/`.
- Web arayüzü: `tablet/sunucu/web/`.
- Python birim/regresyon ve tarayıcı testleri: `tablet/test/`.
- Test komutu (yerel uygun ortam): `cd tablet && PYTHONPATH=sunucu:test python3 -m unittest discover -s test`.
- CI derleme: `.github/workflows/build-064.yml` (yalnız `build/064-test1-secure` dalına push veya elle tetiklenir; daha sonraki sürüme uyarlamadan doğrudan kullanma).

## Sıradaki gerçek iş — 0.64 toplu kabul
1. Kullanıcı **0.64 içinden güncel, özel/parolalı yedek** alır. Var olan uygulama veya canlı veritabanı silinmez.
2. **Eşik / Eşikte Kalıyorum (Remastered)** gerçek kaynak dosyasıyla seçili kesit, onaylı WAV/PCM, sahne planı, döküm ve SRT/VTT doğrulanır. Önceki 03–15 saniye aralığı **teknik prova** içindi, yaratıcı karar değildir.
3. MatePad/telefon v1→v2 değişiminde eski inceleme ve onayın reddi, tek güncel karar ve doğru sürüme devir sınanır.
4. Meczup kitabından bir gerçek şiirin çalışma kopyasıyla DOCX biçimi/dize/italik ve redaksiyon sürümü kontrol edilir. Mühürlü asıl değişmez.
5. İz ve Gölge ekip dosyalarında A/B/C kaynak eşlemesi, ZIP rol/hak/not ve tekrar içe aktarma denetlenir.
6. Parolalı yedek yalnız **boş test hedefinde** geri yüklenir; asıl verinin üzerine deneysel restore yapılmaz.

## Devam ve güvenlik
- **Başlangıç kaynağı artık `main` dalıdır.** `0ceb0d0` 0.64 uygulama kodunun tarihsel sabit SHA'sıdır.
- `docs/TOPLU_GELISTIRME_PLANI.md` geniş ürün planıdır; `docs/DURUM_RAPORU.md` 0.63 geçmiş kanıtıdır; `tablet/MATEPAD_TOPLU_KABUL.md` ayrıntılı test kontrolüdür.
- Yeni geliştirme için ayrı dal + test + doğrulama/karar + gerektiğinde ayrı APK; başarısız denemeler `main` üzerinden dağıtım olarak işaretlenmez.
- Kullanıcının açık kararı olmadan özel eser, ses, dosya veya kimlik bilgisi harici sağlayıcıya aktarılmaz. Ücretli işlem, mesaj gönderimi, yayın ve gerçek emir için ayrıca yetki alınır.
- İmza anahtarı, parolalar ve canlı veritabanları GitHub'a **asla konmaz**.

**Codex ilk okumada:** kök `AGENTS.md`, `docs/CODEX_DEVIR.md`, bu belge ve `docs/TOPLU_GELISTIRME_PLANI.md`.
