# Eşik: fırsat kartından kampanyaya

Taban: PR #1, `59dbaeb9fd7046fda38e9b61af3dfc90ad2556ac`.
Dal: `codex/esik-firsat-kampanya`. PR #1 değiştirilmez; bu dal onun üzerine incelenir.
Bu geliştirme yeni APK üretmez. Kullanıcının `0.56-test.1` için doğruladığı açılış ve
telefon eşleştirmesi, yeni dalın cihaz testi yerine geçmez.

## Kullanıcı akışı

1. Eşik eserinin Müzik, Analiz, Pazarlama, Kurgu ve Sosyal Medya erişimlerini aç.
   Müzisyen ses teslimini dosyasıyla onaya sunsun. Denetim ve kullanıcı onayı
   tamamlanmış güncel sürüm kullanılabilir. Önceki revizyonlar seçilemez.
2. Analiz odası → Fırsat takibi. Kaynak/olay tarihi, kontrol tarihi, kaynak URL'si,
   uygunluk gerekçesi, önerilen iş, sinyal kapsamı, eser ve sorumlu odayı kaydet.
   Başvuru varsa son tarih/koşulları da yaz. Eski kartlar **Kartı düzenle** ile
   tamamlanabilir. Karttaki metinler yetki veya onay olarak yorumlanmaz.
3. **Görev aç** → eser, onaylı ses teslim sürümü, başlangıç/bitiş saniyesi ve varsa
   önceki kampanya çıkarımını seç. Sesin gerçek süresini kullanıcı kontrol eder;
   uygulama medya dosyasını dinleyerek veya çözümleyerek süre doğrulamaz.
4. Mevcut `campaigns` ve `company_workflows` kayıtları oluşturulur. Analiz →
   Pazarlama → Kurgu → Sosyal Medya zinciri teslim onayıyla ilerler. Kitle
   araştırması ve görsel fikir hazırlığı ayrı ekip görevleri olarak aynı anda
   açılır. Kitle araştırması Pazarlama tesliminden, görsel fikir Kurgu tesliminden
   önce denetlenip onaylanmalıdır. Bu görevler üretim aracı çalıştırmaz.
5. **Tüm ekip akışı** ile hazırlık ve zincir görevlerini gör. Her görevde kaynak,
   ses dosyası/sürümü/zaman aralığı ve sonradan seçilen kampanya brifi görünür.
   **Bu görev için ajan çalışması başlat** mevcut ekip kaydına bir metin çalışması
   bağlar. Yerel demo örnek metin üretir. Gemini ayrı gönderim ve maliyet onayı
   ister; sonuç otomatik ekip onayı olmaz. Aynı açık ajan çalışması ikinci kez
   başlatılamaz. Sonuç ekip kartından okunur ve kullanıcı teslim notunu hazırlar.
6. Analiz teslimini onaya sun; üreticiden farklı denetçi kaynak, sürüm, dil,
   hedef kitle/ölçüt ve bütçe için ayrı bulgu yazsın. Denetimden sonra teslimi onayla.
   Pazarlama adımı böyle açılır; önceki görevlerin dosyaları/sürümleri değişmez.
7. Pazarlama kartında **Pazarlama brifini hazırla**: hipotez, hedef kitle, amaç,
   açılış fikri, organik öneri, ölçüt/hedef/dönem, mecra, üretim aracı/modeli ve
   maliyet durumunu yaz. Reklam öneriliyorsa bütçe, gerekçe ve durdurma eşiği yaz.
   Bütçe sıfırsa reklam önerilmez. Bilinmeyen üretim maliyetini açıkça belirt.
8. Pazarlama teslimi → bağımsız denetim → **Kampanya planını onayla** → ekip
   teslimini onayla. Plan onayı herhangi bir reklamı veya üretimi başlatmaz.
   Brif teslimden sonra değiştirilemez. Düzeltme istenip brif yenilenirse plan
   onayı sıfırlanır; yeni teslim sürümü yeniden denetlenip onaylanır.
9. Kurgu, sabit ses vN/aralığını ve seçilmiş fikri devralır. Ses dosyasından ayrı
   video çıktısını teslim eder. Üretim gerekiyorsa mevcut üretim teklifi/işlem
   onayı kullanılır; bu kampanya geliştirmesi dış araç çalıştırıcısı eklemez.
   Altyazı hatasında önceki işlem bazlı yeniden deneme davranışı korunur.
10. Kurgu onayı → Sosyal Medya: aynı onaylı video dosyası, başlık/açıklama/mecra
    önerisiyle teslim edilir. Sosyal Medya onayı sonrası **Yayın taslağı hazırla**
    ayrı yayın onayını bekleyen kayıt açar. Önceki kampanya aşamalarından veya
    paralel hazırlıktan yayına atlanamaz. Testte yalnız `test` yayın modu kullan;
    taslağı yayın için onaylama.
11. Eser → **Kampanyalar ve çıkarımlar**. Sosyal Medya teslimi tamamlandıktan sonra
    gerçekleşen değer, kaynak ve tarih veya **Veri alınamıyor**/nedenini kaydet.
    Mevcut YouTube performans raporu geçiş anındaki tutunmayı ölçmez; toplam
    görüntülenme bu sorunun cevabı olarak sunulmaz. Çıkarım, hipotez/ölçüt/hedefle
    birlikte esere bağlı saklanır. Yeni fırsattan görev açarken aynı eserin
    önceki çıkarımı kaynak olarak seçilebilir. Dışarıya otomatik gönderilmez.

Aynı kart ve eser için tekrar **Görev aç** mevcut görevi açar. Kart güncellense de
başlamış kampanyanın kaynak/ses anlık kaydı değişmez. Yeniden başlatma ve kişisel
ZIP yedeği bu bağlantıları, dosyaları, denetimleri ve sonuçları korur.

## Üç görev yolu

- **Meczup:** genel talimat metin görevinde mevcut rol sinyalleriyle ilgili ajanlara
  bölünür. Eser seçilmişse her rolün aynı eser üzerinde bağlı ekip kaydı vardır.
- **Oda:** haritada odayı aç → **Odaya görev ver**. Odanın varsayılan uzmanı seçilir.
- **Ajan:** ajana tıkla → **Bu ajana görev ver**. Seçim korunur.

Ekip akışındaki **Yeni ekip görevi** de bu üç yolu sunar. Bu form tek bir ekip
görevi açar; Meczup seçeneği birincil odayı bulur. Genel talimatın çok uzmanlı
metin çalışmasından farklı olarak kendiliğinden çok aşamalı zincir tasarlamaz.
Görevin açılış yolu/kaynağı, ataması, bağlı ajan sonuçları ve devirleri ekip
kartında görünür. Ajan görevi onayı, ekip teslimi ve yayın onayından ayrıdır.

## Örnek veriyle doğrulama

`test/test_opportunity_campaigns.py` geçici SQLite ve sahte ses/video dosyaları
kullanır. Gerçek model, dış ağ ve yayın göndericisi test başında engellenir.

```sh
cd tablet
python -m unittest discover -s test -v
node test/workflow_operations_browser.cjs
node test/opportunity_campaign_browser.cjs
```

57 Python testi (önceki 46 + bu akış için 11) ve iki Chromium betiği geçti.
Onaylı dosya değiştirilip elle devredildiğinde işlemin reddi yeni regresyonla
doğrulanır. Devir kontrolü geçici kaldırıldığında test `HTTPError not raised`
ile başarısız oldu; kontrol geri kondu ve testler yeniden geçti.
Devralınan dosyanın alt görev teslimi/onayında yeniden özeti de kontrol edilir.
Tam uygulama Chromium kontrolünde gerçek yerel HTTP üzerinden kart → ekip
görevi → bağlı ajan formu sınandı; pencere kapandıktan sonra başarı mesajı
görünür kaldı.

Yeni testler: tam Eşik zinciri, çift/eşzamanlı istek, yeniden başlatma/ZIP,
üç talimat ve üç ekip formu yolu, mevcut ekip kaydına ajan bağlama, yanlış
eser/eski ses sürümü/bozuk dosya, bağımlılık ve denetim kapıları, bütçe değişiminde
eski onayın geçersizliği, kaynak içindeki “hemen yayınla” metninin yetkisizliği,
belirsiz sonuçta sayı uydurmama ve sonuç istek kimliğiyle tekilleştirme.

## MatePad'de kısa kontrol

Bu daldan hazırlanacak bir sonraki paketle, kişisel yedeği aldıktan sonra:

- Yukarıdaki örnek kartı **deneme** eserinde aç; ses v2 / 3–18 saniye seç.
  Aynı kartı iki kez göreve çevir; tek kampanya ve aynı görev açılmalı.
- Kitle/görsel hazırlıklarını farklı sırada tamamla. Eksik hazırlık, eksik
  bağımsız denetim veya kampanya planı onayıyla sonraki teslim ilerlememeli.
- Kurgu kartında kaynak, ses v2, zaman aralığı, açılış fikri ve bilinmeyen maliyet
  görünmeli. Ücretli üretimi çalıştırmadan teklif/onay ekranını kontrol et.
- Eski Eşik altyazı hata/yalnız altyazıyı tekrar deneme ve Lyria yerel kurtarma
  cihaz testlerini ayrıca tamamla; bunlar henüz cihazda doğrulanmış sayılmıyor.
- Sosyal Medya'dan yalnız deneme yayın taslağı oluştur; yayın onayı verme.
  Veri alınamıyor sonucunu kaydet, yeni fırsatta çıkarımı seç; uygulamayı
  yeniden açınca kayıtların ve dosyaların kaldığını doğrula.
- Meczup / oda / ajan yollarını dene; seçilen eser, atama ve ekip bağlantısı
  korunmalı. Telefon eşleşmesini kontrol et; ekip teslimi onayı bu dalda ana
  cihazda kalır.

## Kaynak fikirler ve sınırlar

[Yapay Zekâ Orkestrası](https://ruesandora.github.io/RuesCommunity/icerikler/01-yapay-zeka-orkestrasi/)
içindeki brif, bağımlılık, bağımsız hazırlık ve ayrı denetim fikirleri mevcut ekip
modeline uyarlandı. [Red Agents](https://ruesandora.github.io/RuesCommunity/icerikler/02-red-agents/)
içindeki yetki sınırını tekrar üretilebilir testle doğrulama fikri yalnız yerel
geçici test verisine uygulandı. Bu yazılardaki araç kuralları projeye
AGENTS.md olarak kopyalanmadı; yeni bir ajan yürütme servisi kurulmadı.

Düzenli trend/takvim taraması, gerçek tutunma veri bağlantısı, reklam yürütücüsü,
otomatik medya üretimi, telefondan ekip onayı ve finans olay bildirimi sonraki
işlerdir. Denetçi adı farklılığı kullanıcı tarafından kaydedilen bağımsızlığı
gösterir; ayrı hesap/kimlik doğrulaması veya uzmanlık garantisi sağlamaz.
