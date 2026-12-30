# Meczup Atölye — GitHub Free üzerinde `main` için çalışma güvenliği

**Karar tarihi:** 17 Kasım 2026  
**Karar:** Kullanıcının açıkça seçtiği çalışma politikası  
**Geçerli karar (GitHub Free):** Kullanıcı şu anda GitHub Pro alamıyor. **Ücretli geçiş, genel erişime açma veya dal koruma ayarının etkinleştirilmesi bu sürümün ön koşulu değildir.** `main` teknik olarak korunmuyor; GitHub Free'de riskin farkında olarak **ayrı dal + PR + test + bilinçli merge + geri dönüş referansı** uygulanır.  
**Mevcut depo:** `meczupsanat/meczup-atolye`, bugün **geçici olarak herkese açık** (sahip, 9 ve 15 Aralık 2026; aşağıda). 17 Kasım'daki API kontrolünde, depo gizliyken, `main.protected=false`; Rulesets API `403` ile **“Upgrade to GitHub Pro or make this repository public to enable this feature”** cevabı verdi. GitHub bağlantı aracı repository-administration yazma iznine sahip değildir.

## Kullanıcının çalışma kararı
1. **`main` mevcut çalışan/geri döndürülebilen kaynağın sakınarak yönettiğimiz referansıdır**; GitHub tarafından kilitli değildir. Burada doğrudan kod yazma veya test amaçlı deneme yapılmaz.
2. Her yeni kod, düzeltme, dokümantasyon veya tasarım kararı **`main`den açılan bağımsız dalda** geliştirilir. Kendi commit'i, testleri, geri dönüş notu ve **PR** kaydı bulunur.
3. İnceleme ve test bitmeden, belirsizlikler ve eski cihaz/veri etkisi yazılmadan, **PR `main`e birleştirilmez**. CI yeşil olması tek başına cihaz kabulü değildir. Kullanıcı gerektiren kararlar kullanıcıya bırakılır.
4. Geliştirilen **tek gerçek ürün kişisel Meczup Atölye'dir**. Ticari Atölye yalnızca ayrı tasarım/hipotez/etki günlüğü olarak sürdürülür; **ticari kod, hesap, ödeme, reklam, SaaS, kamuya açılmış API veya gerçek müşteri verisi için çalışma yapılmaz**. Böyle bir işe geçiş, ancak ileride **ayrı analiz ve kullanıcının yeni açık kararı** ile mümkündür.
5. **Her yenilik**, kişisel GEL/sürüm planına ek olarak ticari vizyonun [etki günlüğü](urun/TICARI_URUN_ETKI_GUNLUGU.md) üzerinden değerlendirilir. İlgisizse **“ticari etkisi yok”** diye kayıt açılır; kopya ticari kod üretilmez.

## GitHub Free'de şimdi uygulanacak güvenlik düzeni
- Depo **özel kalır**; herkese açık yapılmaz, Pro satın alma şartı aranmaz. **Geçici istisna (sahip, 9 Aralık 19:27; SON_HAL 8f Dİ-3):** özel depo için GitHub Actions dakika kotası dolduğundan depo **herkese açık**; geçmiş tarandı (anahtar, parola, imza dosyası, veritabanı, eser yok). PR #49 15 Aralık'ta birleşti; sahibin aynı günkü kararıyla depo Actions kotası yenilenene dek açık kalır, sonra sahip yeniden **Private** yapar.
- **Sürüm başına bir PR** (sahip, 10 Aralık 2026): 0.87'den itibaren bir PR yalnız bir sürüm (en fazla bir GEL ya da bir SON_HAL turu) taşır; ayrıntı [protokol](SURUM_VE_DEVIR_PROTOKOLU.md) "Sürüm başına bir PR". PR #49 son istisnadır.
- **Bütün değişiklikler ayrı dal + PR**. Kuralın gerçekten uygulanmasını insan/araç disiplini sağlar; GitHub'ın doğrudan push/force push engeli **yoktur**.
- Her PR'ın güncel commit'inde en az **`Version / docs / secrets guard`** ve **`Python unit and regression suite`** kontrollerini incele. Android ve kullanıcı-verisi etkisi varsa ilgili ilave test/kabul olmadan merge yok.
- `main` için geri dönüş SHA'sı korunur. **ADR-026 (12 Aralık 2026):** `main` dışında kalıcı dal tutulmaz; geri dönüş noktaları `arsiv/` **etiketi** olarak saklanır (ör. `arsiv/main-0.65-son`). Birleşen iş dalı, PR'ı birleşince silinir. Etiketler de GitHub tarafından kilitli sayılmaz; `main`de ve etiketlerde force push ve silmeden kaçınılır.
- Birleştirme **yalnız açıkça incelenen ve kabul koşulları tamamlanmış PR** için yapılır. CI success otomatik merge anlamına gelmez; auto-merge kapalı tutulur.
- GitHub kontrolünden `main.protected=false` çıkarsa **her yeni görev/oturum** durumu bu şekilde raporlar. **Teknik dal koruması etkinmiş gibi gösterme.**
- Kullanıcı ileride ücretsiz olmayan korumayı değerlendirmek isterse alttaki ayarlar **isteğe bağlı gelecek seçeneği**dir; bugün hiçbir işlem için ön koşul değildir.

## Gelecekte isteğe bağlı GitHub koruması (şimdi yapılmayacak)
GitHub: **Repository → Settings → Rules → Rulesets → New ruleset → New branch ruleset**. Bazı hesaplarda **Settings → Branches → Add branch protection rule** eşdeğerdir.

| Alan | Karar |
| --- | --- |
| Ruleset name | `Protect main — PR + CI` |
| Enforcement | **Active** |
| Target branches | **Default branch** veya `main` |
| Require a pull request before merging | **On** |
| Minimum required approving reviews | Tek geliştirici ve kullanıcının kendi PR'larını birleştirmesi için **0 / zorunlu onay kutusu kapalı**. İleride gerçek bağımsız inceleyici varsa yeniden değerlendir. |
| Require status checks to pass before merging | **On** |
| Required checks | **`Kaynak denetimi ve veri geçişleri`**, **`Python denemeleri (1/3)`**, **`(2/3)`**, **`(3/3)`**, **`Tarayıcı senaryoları`** ve **`İmzasız Android APK / Build current Android source without signing secrets`** (`.github/workflows/verify-atolye.yml` tek CI akışı; SON_HAL 8c D3, 5 Aralık 2026; tarayıcı 25 Aralık'ta ayrı işe alındı, Python 29 Aralık'ta üç parçaya bölündü) |
| Require branches to be up to date before merging | **On**; `main` değişirse PR testi güncel tabanda yinelenir |
| Block force pushes | **On** |
| Restrict deletions | **On** |
| Require conversation resolution | **On**, varsa açık tartışma çözülmeden PR kapanmaz |
| Bypass list | **Boş**; kullanıcı bilerek istisna koymadıkça admin/uygulama istisnası tanımlama |
| Do not allow bypassing (branch protection yolu seçilirse) | **On**, erişilebiliyorsa |

**Dikkat:** `Lock branch` (**tümüyle salt-okunur dal**) seçmeyin; uygun ve onaylı PR birleştirmesi de bloke olabilir. Başka sağlayıcıların gizli anahtarları veya Android imza sertifikası bu ayarlara yüklenmez.

## PR kabul kapıları
- **Kapı 1 — Kapsam:** GEL dosyası ve kullanıcı hedefi açık. Eski işlevin kodu incelenmiş; “zaten var” özellik ikinci defa yazılmıyor.
- **Kapı 2 — Bağımsız dal:** Doğrudan `main`e push değil; PR açıklaması ve değişiklik karşılaştırması var.
- **Kapı 3 — Otomatik doğrulama:** İki zorunlu kontrol **o PR'ın güncel SHA'sında** yeşil. UI/Java/Android değişirse ilgili ekstra derleme, tarayıcı ve veri geçişi testi ayrı kaydedilir.
- **Kapı 4 — Veri ve geri dönüş:** Kullanıcının eser/görev/SQLite dosyaları, uygulama kimliği, imzası ve önceki sürümle güncelleme güvenliği; özel yedek/geri dönüş koşulları belgelendi.
- **Kapı 5 — Cihaz/kabul:** Riskli değişiklik veya sürümde MatePad/telefon **gerçek kabulü** gerekiyorsa kullanıcının cihazı üzerinde toplu kabul yapılır. Ön kabul gerektiren işler onaysız `main`e alınmaz. Sırf dokümantasyon değişikliği için APK talep edilmez.
- **Kapı 6 — Kalıcı devir:** `project-state.json`, GEL/sürüm, karar, yol haritası ve [ticari etki günlüğü](urun/TICARI_URUN_ETKI_GUNLUGU.md) gerektiği ölçüde güncel. **Ticari tarafta yalnız doküman güncelle**.
- **Kapı 7 — Birleştirme:** Yukarıdakiler doğrulandıktan sonra kullanıcının kabul ettiği PR squash merge ile `main`e alınır. Tek istisna PR #49'dur: geçmişi ve geçiş testlerinin eski commit'leri korunsun diye merge commit ile alınır (ADR-026). “Auto-merge” açılmaz; hız için korumadan vazgeçilmez.

## Koruma doğrulama kaydı (bir kez etkinleştirildiğinde doldur)
- Tarih:
- Kurala erişim sağlayan plan:
- Aktif kural adı / URL:
- `main.protected` veya etkin ruleset kanıtı:
- Zorunlu test adları ve son başarılı PR:
- **Doğrudan push engelleme testi:** Zararsız bir deneme dalında veya güvenli GitHub ayarı gözleminde doğrula; gerçek `main`e yıkıcı veya force push denemesi yapma.
- Sonraki açık riskler:

**Kalıcı ücretsiz çalışma kararı:** Pro satın alana kadar bekleme yok. Dal koruması olmadan çalışmanın riski bilinerek **ayrı dal/PR/check/kabul** yöntemi uygulanır; güncel gerçek durum yine `main.protected=false`dir.
