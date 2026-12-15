# GEL-020 · Birleşik üretim ve 0.64 veri geçişi

Entegrasyon dalı `feature/GEL-020-birlesik-uretim-081`. Taban PR #38'in
`4a8fad0be57b1c236d86edb184b0c3dd14d57f1d` başı. `main` devralma
anında `30f0257bb40333daff909ec6696b25e02eb0938c`. Kurulu cihaz referansı
[0.64](../surumler/0.64-test.1.md).

| Hat | Doğrulanan baş ve yerel sonuç | Entegrasyon kararı |
| --- | --- | --- |
| #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → #32 → #33 → #34 → #35 → #36 → #37 → #38 | 0.80 başında 272 Python testi geçti. 0.80 geçmiş kanıtı `6c57bef` uygulama SHA'sına aittir. | Mevcut Meczup sohbeti, onaylı çok odalı plan, ücretli istek defteri, ekip işi ve gerçek WebM/SRT arşivi korunur. |
| #39 · derleyici | `ab3c6bd1cfe9a65c315ff176824a6a1491262f7f`, 155 Python testi geçti. PR metnindeki kod yok iddiası eskimiş. Parça kaydı yanlış HTTP işleyicisindeydi. | GET ve POST ayrıldı. Serbest Meczup sohbetindeki seçili kesitler kayıtlı dönüşe karşı doğrulanır ve onaylı planla dondurulur. |
| #40 · görev zinciri | `2f448f6b2fcec0cf093c486199312f7b74becf67`, 154 Python testi geçti. Atama ve geri dönüş kaydı kodda vardı. | Ekip kaydında gerçek rota oluşturma anında yazılır. Sonuç dönüşü güncel onaylı teslim sürümünü taşır. 0.64'teki atamaya yalnız kayıtlı eski atama işareti eklenir. |
| #41 · otonom motor | `c91854b708bbfc0e63485ea04728aea6a16e299a`, 262 Python testi geçti. Hedef, lease, taslak ve teslim köprüsü var. Arka plan üretimi uygulamaya bağlı değildi. | Onaylı plan, aynı ekip işlerini kullanan süreli hedefe bağlanır. Mevcut teslimler eşitlenir. Metin denetimi, insan ekip denetimi ve kullanıcı onayı ayrı kalır. |
| #25 / #26 ve 0.71 akıllı yönlendirme alternatifi | #25'in ayrı Gemini oda denetimi #29 hattında bulunuyor. #26'nın açık sohbet komutu yalnız taslak açıyor. Alternatif akıllı yönlendirme ek bir ücretli öneri yolu açıyor. | Oda denetimi #29 üzerinden kullanılır. #26'nın dar açık komut davranışı ve testi taşındı. Yönlendirmede yerel oda seçimi ve #31'in onaylı Gemini plan önerisi ortak yol olarak kullanılır. |

- Sohbet mesajı kendi başına iş açmaz. Seçim derlenir ve plan kullanıcının
  açık kararıyla başlar. Onaylı ilk görevin sonraki işi yalnız onaylı devir açar.
- Yerel çalışma metni, kontrol edilen taslak sürümünden UTF-8 TXT dosyasına
  dönüşür ve ekip denetimine gider. Tekrar istek aynı teslimi döndürür. Sabit
  ses aralığı olan Kurgu işinin somut video koşulu yürürlükte kalır.
- Gemini seçeneği eser USD bütçesi, tam metin önizlemesi ve tek çağrı için ayrı
  açık onay gerektirir. Değişen metin, önceki taslak sürümü ve bütçe denetlenir.
  Sonucu belirsiz istek aynı kimlikle yeni çağrı başlatmaz.
- İşlerin ilerlemesi onaylı teslim kayıtlarından okunur. Hedefin sonraki adımı
  için plan eşitlenebilir. Bu sürümde sürekli arka plan üreticisi ya da otomatik
  yaratıcı kalite denetçisi çalışmaz. Kaynak sesle gerçek Video/SRT uyumu insan
  denetimi gerektirir. Sağlayıcı testi taklit Gemini ile yürütülür.

## Veri geçişi ve geri dönüş

`python3 tablet/test/migrate_064.py ESKI_CHECKOUT` kullanılabilir. Eski
kopya tam `0ceb0d018fae18cf555b9bcf6f79beab583ce8c6` revizyonudur. Test, o
kodun yazdığı örnek SQLite ve dosyaları iki kez yükseltir, dosya özetlerini
ve DOCX/HTML sürüm bağını karşılaştırır, v1 bekleyen teslimi yeni kodla onaylar.
Önce cihazdan yedek al. Mevcut uygulamayı kaldırma. Geri dönüş veya prova için
yedeği ayrı boş hedefte aç.

## Otomatik kanıt

391 Python testi, 10 Chromium senaryosu, 0.64 geçişi ve Android release geçti.
Kapsam, APK'nın kaynak commit'i ve dosya özeti [0.81 sürüm kaydında](../surumler/0.81-test.1.md).
Eski tarayıcı testinde doğrudan ajan bildirimi güncel metne uyarlandı, iş
formunun fixture'ına beceri alanı eklendi ve WebM testinin Chromium seçimi
yerel ve CI kurulumlarıyla uyumlu hale getirildi. Zamanlama testleri panel
değişimini ve ses aramasının tamamlanmasını bekler.

İnceleme [taslak PR #42](https://github.com/meczupsanat/meczup-atolye/pull/42)
üzerinde yürütülür. İmzalı adayın v2/v3 imzası ve beklenen sertifika eşleşmesi
[sürüm kaydında](../surumler/0.81-test.1.md) doğrulandı. Cihaz, telefon ve
yaratıcı kabul bekliyor.

## Bir sonraki tek iş

[0.81 kabul oturumunu](../surumler/0.81-test.1.md) yap ve sonucunu kaydet.
GitHub Free'de depo koruması teknik kilit olarak uygulanmıyor. Entegrasyon PR'ı
taslak kalır. Aday kaynak üzerinde CI yeşil olmadan ve ilgili cihaz/yaratıcı
kabuller alınmadan `main`e birleştirilmez.
