# Meczup Atölye — `main` koruması ve bağımsız geliştirme protokolü

**Karar tarihi:** 17 Kasım 2026  
**Karar:** Kullanıcının açıkça seçtiği çalışma politikası  
**Koruma durumu:** **HENÜZ GITHUB'DA ETKİN DEĞİL.** Aşağıdaki yapılandırma GitHub ayarlarında yetkili kullanıcı tarafından etkinleştirilip sonra yeniden doğrulanmalıdır.  
**Mevcut depo:** `meczupsanat/meczup-atolye`, **private**. Son API kontrolünde `main.protected=false`; Rulesets API `403` ile **“Upgrade to GitHub Pro or make this repository public to enable this feature”** cevabı verdi. GitHub bağlantı aracı repository-administration yazma iznine sahip değildir.

## Kullanıcının çalışma kararı
1. **`main` mevcut çalışan/geri döndürülebilen kaynağın korunan referansıdır**; burada doğrudan kod yazma veya test amaçlı deneme yapılmaz.
2. Her yeni kod, düzeltme, dokümantasyon veya tasarım kararı **`main`den açılan bağımsız dalda** geliştirilir. Kendi commit'i, testleri, geri dönüş notu ve **PR** kaydı bulunur.
3. İnceleme ve test bitmeden, belirsizlikler ve eski cihaz/veri etkisi yazılmadan, **PR `main`e birleştirilmez**. CI yeşil olması tek başına cihaz kabulü değildir. Kullanıcı gerektiren kararlar kullanıcıya bırakılır.
4. Geliştirilen **tek gerçek ürün kişisel Meczup Atölye'dir**. Ticari Atölye yalnızca ayrı tasarım/hipotez/etki günlüğü olarak sürdürülür; **ticari kod, hesap, ödeme, reklam, SaaS, kamuya açılmış API veya gerçek müşteri verisi için çalışma yapılmaz**. Böyle bir işe geçiş, ancak ileride **ayrı analiz ve kullanıcının yeni açık kararı** ile mümkündür.
5. **Her yenilik**, kişisel GEL/sürüm planına ek olarak ticari vizyonun [etki günlüğü](urun/TICARI_URUN_ETKI_GUNLUGU.md) üzerinden değerlendirilir. İlgisizse **“ticari etkisi yok”** diye kayıt açılır; kopya ticari kod üretilmez.

## GitHub'da koruma etkinleştirmek için ön koşul
- Depo **özel kalır**; herkese açık yapma.
- Mevcut bağlantıyla koruma kuralı yazılamıyor. Özel depoda GitHub'ın **Pro/Team veya uygun üst plan** koşulu var. Kullanıcı yetkili GitHub oturumundan planı/özelliği erişilebilir hâle getirmeden teknik olarak kilitli kabul etmeyin.
- Ana dalın korumasını **`main.protected=true` ve ilgili ruleset/protection kuralı** görünmeden “tamamlandı” yazma. Politika belgesi otomatik teknik engel değildir.

## Önerilen GitHub ayarları (özel depo için erişim açılınca)
GitHub: **Repository → Settings → Rules → Rulesets → New ruleset → New branch ruleset**. Bazı hesaplarda **Settings → Branches → Add branch protection rule** eşdeğerdir.

| Alan | Karar |
| --- | --- |
| Ruleset name | `Protect main — PR + CI` |
| Enforcement | **Active** |
| Target branches | **Default branch** veya `main` |
| Require a pull request before merging | **On** |
| Minimum required approving reviews | Tek geliştirici ve kullanıcının kendi PR'larını birleştirmesi için **0 / zorunlu onay kutusu kapalı**. İleride gerçek bağımsız inceleyici varsa yeniden değerlendir. |
| Require status checks to pass before merging | **On** |
| Required checks | **`Version / docs / secrets guard`** ve **`Python unit and regression suite`** (`.github/workflows/project-memory-check.yml` içindeki gerçek job isimleri) |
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
- **Kapı 7 — Birleştirme:** Yukarıdakiler doğrulandıktan sonra kullanıcının kabul ettiği PR squash merge ile `main`e alınır. “Auto-merge” açılmaz; hız için korumadan vazgeçilmez.

## Koruma doğrulama kaydı (bir kez etkinleştirildiğinde doldur)
- Tarih:
- Kurala erişim sağlayan plan:
- Aktif kural adı / URL:
- `main.protected` veya etkin ruleset kanıtı:
- Zorunlu test adları ve son başarılı PR:
- **Doğrudan push engelleme testi:** Zararsız bir deneme dalında veya güvenli GitHub ayarı gözleminde doğrula; gerçek `main`e yıkıcı veya force push denemesi yapma.
- Sonraki açık riskler:

**Geçiş süresinde:** Koruma etkin değilken **yazılı disiplin** geçerlidir; bütün çalışmalar dallarda/PR'larda kalır. Bu durum, GitHub'ın zorunlu kural uyguladığı anlamına gelmez.
