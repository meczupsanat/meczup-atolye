# Her sürümde GitHub'a tam devir — standart protokol (v1)

**Hedef:** 0.64, 0.65 ... 0.84 ve sonrasında herhangi bir araç sadece özel GitHub deposunu okuyarak **amaç, kaynak, karar, uygulanan özellik, açık iş, test ve riskleri** bulabilsin. Sohbet geçmişi kritik kaynak olmaktan çıkar.

## Korumalı ana dal ve ürün hedefinin bağlayıcı kapsamı
- Kullanıcının 17 Kasım 2026 kararı: `main` GitHub ayarlarında **fiilen korunacak**; bütün yeni çalışmalar ayrı `feature/`, `fix/`, `docs/` veya `release/` dalından PR ile gelecek. **Test ve uygun cihaz/kullanıcı kabulü sonrası** merge. Koruma aktif olana dek yazılı kural geçerli, **teknik kilit etkin diye raporlama**. [Koruma ve PR prosedürü](GIT_DAL_KORUMA_VE_PR_KURALI.md).
- **Kodu yalnız kişisel Atölye için geliştir.** Ticari Atölye yalnız proje/analiz planı; ilgili her geliştirmede [ticari etki günlüğünü](urun/TICARI_URUN_ETKI_GUNLUGU.md) güncelle. Ayrı pazar incelemesi ve açık kullanıcı kararı olmadan ticari kod yazma.
- Varsayılan tek geliştirici olduğundan PR açma + iki zorunlu CI kontrolü, başka kişiden zorunlu review istemekten farklıdır. Başkasının onayı zorunlu tutulursa tek kişilik akış kilitlenebilir.

## Dal ve kayıt politikası
- **`main`:** Kullanıcının son kez cihazda açtığı/geri dönüşü planlanmış, **dağıtım için referans kabul edilen** kaynak. Yeni geliştirme burada doğrudan deney olarak yapılmaz. Bazı işlevleri henüz kabul edilmemiş olabilir; bu durum açık belirtilir.
- **`feature/<GEL-no>-konu` / `fix/<GEL-no>-konu`:** Geliştirme ve hedefli testler.
- **`release/<version>`:** Son kaynak adayı, toplu regresyon, imzasız derleme ve imzalı paketin harici güvenli tesliminin hazırlığı.
- **Etiket `v<version>`:** Sonunda `main` üzerinde karşılığı belirlenmiş kaynak revizyonunun değiştirilmeyen işareti. Etiket **sadece kod ve belgelerin revizyonunu** gösterir; imzalı APK'nın nerede olduğu manifestte yazılır.
- **`arsiv/` etiketleri (ADR-026, 12 Aralık 2026):** Eski taban noktaları dal yerine etiketle saklanır; eski `archive/` dalları kaldırıldı. Daha önceki tarihsel PR'lar tekrar uygulanmaz.

## Sürüm başına bir PR (sahip kararı 10 Aralık 2026; dış inceleme Dİ-1, SON_HAL 8f)
- **Neden:** 0.64 → 0.86-test.2 arası ~22 sürüm tek PR'da (#49, `main`den 980 commit önde) birikti; bu kadar büyük bir PR incelenemez ve sorunda geri dönüş noktası haftalarca geride kalır. PR #49 bu birikimin **son istisnasıdır**. Sahip kararıyla (ADR-026, 12 Aralık 2026) kurulumdan sonra, S29 + S17 kabulü bitmeden merge commit ile `main`e alınır; kabul `main` üzerinden sürer.
- **Kural (0.87'den itibaren):** Bir PR = bir sürüm. Bir sürüm en fazla **bir GEL** ya da **bir SON_HAL turu** taşır. Dal o sürüm için `main`den açılır, sürüm yükseltmesi (`scripts/surum_yukselt.py`) aynı PR'da yapılır.
- PR, o sürümün CI'ı yeşil ve **cihaz kabulü** tamamlanınca `main`e birleştirilir (Kapı 5); sonraki sürümün dalı birleşmiş `main`den açılır. Bir PR'da iki sürüm birikmez; kabul beklerken başlayan iş, yeni sürüm adıyla ayrı dalda bekler.
- Sahibin "tek seferde kur" ilkesi değişmez: kurulum sürüm başına bir kezdir; küçük PR ara kurulum anlamına gelmez.

Önerilen sürüm: Android `versionName=0.65-test.1`, `versionCode=65` gibi. **Her yeni dağıtım sürüm kodu kurulu sürümden büyük olmalı.** Aynı test sürümünü yeniden derleme ihtiyacında dosya SHA'sını ve yapı kaynağını ayır; test alanından canlı sürüm sözü vermeden önce sürüm politikasını kontrol et.

## Kabul sihirbazı kuralı (S16, kullanıcı kararı 4 Aralık 2026)
Uygulama içi kabul sihirbazı (`tablet/sunucu/kabul_adimlari.py`) **her yeni kurulumda** çalışır: o sürüm için tamamlanmış bir kabul oturumu yoksa Bugün'de "Kabul sihirbazı · Başla" kartı çıkar. Bu yüzden:
- Kullanıcının cihazda göreceği her yeni özellik ya da davranış değişikliği, aynı PR'da listeye en az bir adım ekler ("Yap:" + "Gördün mü?", hangi cihazda); kaldırılan özelliğin adımı listeden çıkarılır.
- Adım kimlikleri kalıcıdır: eski kimlik yeniden kullanılmaz (yarım oturumlar kimliğe bağlı).
- Adımlar sade Türkçe ve teknik terimsiz yazılır; liste aynı zamanda Atölye'yi ilk kez kullanan birine adım adım tanıtım işlevi görür.

## Yeni sürümün 10 adımı
1. **Kapsam ve karar:** Bağımsız `docs/gelistirmeler/GEL-XXX-*.md` dosyaları aç. Ne değiştiği, neyin kasten değişmediği ve test koşulları yazılsın.
2. **Kaynağı doğrula:** `main` kaynak sürümü, son sürüm belgesi, mevcut kod ve testleri oku. Ajan/araç değişikliği eski işlerin yeniden yazılmasını gerektirmesin.
3. **Ayrı dal + PR:** Çalışan sürüm bozulmadan geliştir. Kod, veri geçişi, arayüz ve test değişikliklerini incelemeye açık tut.
4. **Otomatik test:** Python birim/regresyon ve mümkünse tarayıcı. Her test için kod commit'i, tarih, ortam, kullanılan örnek ve **geçti/kaldı/çalışmadı** sonucu ayrılır. `152/152` gibi eski sayılar yeni commit'e taşınmaz.
5. **Sürüm ve durum işaretçisi:** `tablet/app/build.gradle` içindeki `versionName`, `versionCode`, `applicationId` ile kökteki `project-state.json` birbiriyle uyumlu tutulur. Yeni sürüm için `docs/surumler/<version>.md` açılır.
6. **CI ile imzasız derleme:** GitHub Actions yalnız güvenilen depodan **imzasız** Android paketi üretir; açık sürüm ve çıktı özeti teslim manifestine yazılır. CI koşulları gelecekte sürüme özel dosyalar yerine genelleştirilir.
7. **Yetkili, ayrı imzalama:** `.p12`, parola ve anahtar **GitHub'a, CI'a ve artefaktlara yüklenmez**. İmzalı APK'nın v2/v3 doğrulaması, eski sertifikayla eşleşmesi, paket kimliği, sürüm kodu ve SHA-256 kayda geçer. İmza için gereken dosyalar erişilemiyorsa “imza bekleniyor” yaz; hazırmış gibi sunma.
8. **Tek toplu cihaz kabulü:** Kullanıcı önce yedek alır. Uygulamayı kaldırmadan kurulum, veri koruma, ilgili yeni özelliklerin gerçek MatePad/telefon testi, sanat kalitesi ve gerçek platform yetkisi **ayrı satırlarla** değerlendirilir. Kullanıcı kabulüne kadar kurulu son sürümü koru.
9. **Sürüm başına tek ölçü (Dİ-11, 0.87'den):** Her sürüm kaydının Değişenler bölümünde "Elle adım" satırı olur: S28 sahip dokunuşu karnesinden, önceki sürüme göre günde ortalama kaç otomatiğe dönebilecek dokunuş kalktı ve hangi elle adımlar bitti. Korunan (S2 her zaman onay) dokunuşlar sayılmaz. Satır `scripts/surum_yukselt.py` şablonunda hazır gelir; sayı kabulde ya da sahibin karnesinde okunur, uydurulmaz.
10. **Kalıcı devir:** Her anlamlı kişisel geliştirmede ticari etki günlüğüne tasarım notu ekle (ticari koda dönüşmez). Kabul sonrası `project-state.json`, `docs/YOL_HARITASI.md`, `docs/surumler/<version>.md`, ilgili GEL dosyaları ve gerektiğinde mimari/karar günlüğü güncellenir. Değişiklikler tek PR'dan `main`e alınır. Önceki sürüm kaydı silinmez. Etiket ve sürüm sayfası **kendiliğinden** açılır (SON_HAL 8f Dİ-4): `main` push'unda tam doğrulama ve imzasız APK yeşilse `verify-atolye.yml` → `surum-etiketi` işi `scripts/surum_etiketi.py` ile `v<sürüm>` etiketini ve GitHub sürüm sayfasını (test sürümünde ön sürüm) açar; sayfada sürüm kaydı, kaynak commit ve imzasız APK SHA-256'sı olur, **APK yüklenmez**. Etiket zaten varsa dokunulmaz. İmzalı APK SHA'sı sürüm kaydında kalır.
11. **Dış araca geçiş kontrolü:** Yeni bir oturumda sadece `docs/00_BASLA.md` ve kök `project-state.json` ile başlayıp gerçek kaynak dosyasını, sıradaki GEL işini, sürüm manifestini ve açık riskleri bulabildiğini doğrula.

## Sürüm kayıtları için minimum alanlar
- Sürüm adı/kodu, uygulama kimliği, Android/Chaquopy/Python sürümü.
- Kaynak commit'i ve ilişkili PR(lar); üstüne temel alınan sürüm.
- İşlevsel değişiklikler, veri şema/migrasyon etkisi, çıkış dosyası ve SHA-256.
- APK **imzalı mı/imzasız mı**, imza sertifika SHA-256 ve nereden edinilebilir (salt güvenli erişim bilgisi; parola değil).
- Otomatik testler, tarayıcı, cihaz, telefon, gerçek eser ve canlı hesap sonuçları (durumlar karışmaz).
- Bilinen kusurlar, bağımlılıklar, geriye dönüş/yedek prosedürü.
- Bir sonraki GEL dosyası / kullanıcı bekleyen karar.
- Yayınlandığı ve kurulup kabul edildiği tarih ayrı tutulur.

## Her yeni aracın çalışma kapanışı
- **Kaynağı değiştirirse:** dosya, commit/PR, test ve etkilenen belgeleri günceller.
- **Yalnızca araştırırsa:** varsayımı doğrulanmış bilgiye çevirmeden GEL dosyasına bulgu + kaynak + tarih ekler.
- **Derleme başarısızsa:** hangi aşama ve hata, yeniden üretim, sonraki adım yazılır.
- **Gerçek cihaz yoksa:** fiziksel kabul yok; kullanıcıdan gerekmedikçe yeni açıklama istemez.
- **Kota/sohbet biterse:** çalışma sonunda gereksiz anlatım değil, yeterli ayrıntıda Github üzerindeki aktif iş dosyasını günceller.

## Kritik nüans
**“GitHub tek bağlantı” şu anlama gelir:** Projenin kodu, amacı, teknik mimarisi, kabul kanıtı, ilerleme, karar ve gelecekteki çalışma adımları GitHub'dan anlaşılır. GitHub'a erişim tek başına kullanıcının özel master dosyalarını, cihazındaki veri tabanını, imza anahtarını veya gerçek hesap yetkisini **sağlamaz**. Bu sınır korunmalıdır.
