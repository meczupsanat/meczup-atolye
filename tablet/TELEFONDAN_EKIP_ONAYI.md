# Telefondan ekip teslimini inceleme ve karar

> **Güncel telefon (0.85, S9 — 4 Aralık 2026):** Telefonda artık yalnız iki sekme var: **Meczup**
> (masadaki sohbetin aynısı) ve **Onay N** (masadaki Bugün kartlarının aynısı, tek liste, en yenisi
> üstte, her kart kimden geldiğini söyler). Aşağıdaki “Ekip teslimi” ve “Bugün” sekmeleri kalktı;
> ekip teslimi artık **Onay** listesinde bir karttır, dokununca aşağıda anlatılan aynı güvenli inceleme
> ekranı açılır (dosya, denetim, sürüm, onay/düzeltme kuralları değişmedi). Ayrıntı:
> `docs/SON_HAL.md` 6w; cihazda deneme adımları uygulama içi kabul sihirbazında (S16, Yönetim →
> Kabul sihirbazı) “S9 Telefon” başlığı altında.

Geliştirme dalı `codex/telefon-ekip-onayi`, tabanı `6a6da24` (PR #3 `9d48524`
ve ayrı versionCode 58 hazırlığını içerir). PR #1, #2 ve #3 değiştirilmedi veya
birleştirilmedi.

**APK ayrımı:** sohbet dosyalarındaki `Meczup_0.58-test.1_PR3_release-unsigned.apk`
PR #3 pilot paketidir; kaynak commit'i `6a6da24baa64073cc4bc2af44cc67cd805928757`.
Bu dosya telefon ekip onayı geliştirmesini içermez. Telefon özelliği için bu
dalın sunucusu kullanılmalı veya bu daldan ayrıca yeni APK hazırlanmalıdır.

## Kullanım

1. Ana Atölye'de telefonu eşleştir, telefon panelini eşleştirme koduyla aç.
   Telefon ve ana Atölye aynı sunucuya bağlı olmalı. Ana cihaz kodu ayrı telefon
   portunda eşleştirme yerine geçmez.
2. Telefonda **Onay N** sekmesi bekleyen ekip teslimlerini öteki kartlarla birlikte
   gösterir. Ekip teslimi kartına dokununca eseri, oda/ajanı, brifi,
   teslim notunu, kabul koşullarını, kaynakları ve bağımsız denetimi aç.
3. **Dosyayı incele** yalnız o teslimin dosyasını, sabit devralınan girdi sürümünü
   ve tamamlanan işlem çıktılarını getirir. Dosya kimliği/özeti/boyutu ve sürümü
   görünür. Metin, desteklenen görsel/ses/video telefonda açılır; diğer türler
   indirilip cihazdaki uygulamayla açılır. Eski veya ilgisiz eser dosyaları için
   genel dosya tarama yetkisi verilmez.
4. Denetim gerekiyorsa tamamlanmış olmalı. Kampanya planı ayrı onay gerektiriyorsa
   ana cihazda onaylanmalı. Telefonda bu kapılar görünür; ekip onayı denetim,
   üretim harcaması veya yayın onayının yerine geçmez.
5. İncelenen sürüm için kutuyu işaretle ve **İncelediğim vN teslimini onayla**.
   Veya gerekçe yazarak **Bu sürüm için düzeltme iste**. Sunucu mevcut
   `company_ops.delivery_action` yolunu kullanır; uygun olduğunda sonraki ekibe
   aynı onaylı teslim sürümüyle bir kez devir açılır.
6. Ekran açıkken sürüm/denetim değişirse eski onay kutusu temizlenir ve karar
   düğmeleri kapanır. **Güncel teslimi yeniden aç** ile yeni içeriği incele.
   Dosya içeriği değişmişse karar/indirme reddedilir; ana cihazda düzeltilmelidir.
7. Karar gönderilip yanıt alınamazsa **Karar sonucunu kontrol et** aynı istek
   kimliği ve aynı karar gövdesini kullanır. Kaydedilmiş karar tekrar uygulanmaz.
   Örneğin v1'e düzeltme kaydedilip sonra v2 geldiyse v1 yanıtını tekrar almak,
   v2'yi düzeltmeye göndermez. Belirsiz istekten sonra farklı karar başlatılmaz.
8. Eşleştirme iptal edilince yeni erişim reddedilir ve açık inceleme kapanır.
   Kişisel yedek geri yüklenince telefon yeniden eşleştirilir.

## Yetki ve kayıt

Önceden `PhoneHandler` genel ekip GET uçlarına 404, yazma uçlarına 403 dönüyordu.
Bu genel yetkiler korunur. Eşleştirilmiş oturum için dört dar uç eklendi:

| Uç | Davranış |
| --- | --- |
| `GET /api/telefon-teslimler` | Yalnız erişime açık odaların onay bekleyen ekip kartları ve son sürümü |
| `GET /api/telefon-teslim?job=...` | Sabit teslim/girdi dosyaları, denetim ve inceleme doğrulaması |
| `GET /api/telefon-teslim-dosya` | Aynı oturumun aynı sürüm/inceleme doğrulamasındaki dosyası |
| `POST /api/telefon-teslim-karar` | Yalnız `approve` veya gerekçeli `revise`; açık kullanıcı kararı |

İnceleme doğrulaması eşleştirilmiş oturum, eser/görev/sürüm, dosya özetleri ve
görülen denetim/kampanya durumuna bağlanır. Sadece istemcideki sürüm sayısını
değiştirmek eski onayı geçerli yapmaz. Karar, yetki yeniden kontrolü ve kalıcı
istek kaydıyla tek SQLite işlemi içinde kaydedilir. Karar, devir ve istek kaydı
birlikte başarılı olur veya birlikte geri alınır. Tekrarda aynı sonuç döner.

Dosyalar aktarılmadan önce doğrulanmış bir geçici kopyaya alınır; büyük dosya
RAM yerine geçici diske taşınabilir. Aktarımın ortasında kaynak yol değişse bile
farklı dosya baytları aynı sürüm adı altında verilmez. Dosya yanıtları önbelleğe
alınmaz; metin kaynakları HTML olarak çalıştırılmaz. İnceleme doğrulaması tek
başına yetki değildir: her okumada eşleştirilmiş oturum gerekir.

## Testler

`test_phone_deliveries.py` içindeki 11 test gerçek yerel HTTP ve geçici deneme
dosyalarıyla çalışır: yetkisiz/revoke edilmiş erişim, oturumlar arası inceleme
aktarımı, ses v2/kurgu/altyazı dosyalarının doğru sürümü, v1 açıkken v2 gelmesi,
eski doğrulamayı v2 diye yeniden etiketleme, değişmiş dosya, oda erişimi,
eşzamanlı/yeniden başlatma sonrası tekrar, v1 düzeltmesinin v2'ye uygulanmaması,
karar kaydı hata verdiğinde devirle birlikte geri alma, bağımsız denetim ve
kampanya planı onayını atlayamama sınanır.

`phone_deliveries_browser.cjs` gerçek eşleştirilmiş telefon sunucusunu ve 390px
mobil ekranı kullanır. Dosyayı açar; v2 geldiğinde eski düğmelerin kapanmasını,
sunucu kararı kaydettikten sonra yanıtın kaybolmasını, aynı istekle sonuç
kontrolünü, tek v2 devrini ve oturum iptalinde incelemenin kapanmasını doğrular.

```sh
cd tablet
python -m unittest discover -s test -v
node test/workflow_operations_browser.cjs
node test/opportunity_campaign_browser.cjs
node test/agent_specialization_browser.cjs
node test/phone_deliveries_browser.cjs
```

Güncel sonuç **83/83 Python testi ve dört Chromium betiği geçti**. Gerçek kredi,
reklam, emir veya yayın yapılmadı. İnceleme doğrulaması kontrolü geçici
kaldırıldığında eski v1 incelemesini v2 diye gönderme kabul testi başarısız oldu;
kontrol geri konduktan sonra geçti. Fiziksel telefon/MatePad denemesi ayrıdır.

## Yeni dal cihaz kontrolü

- Deneme teslimi v1'i telefonda aç, dosyayı incele. Ana cihazdan düzeltme isteyip
  v2 teslim et. Eski telefondaki kutu/düğmeler kapanmalı; v2 ayrıca incelenmeli.
- V2'yi onayla, sonraki ekibin yalnız bir kez ve v2 ile açıldığını ana cihazdan
  doğrula. Yayın hazırlığına gelmesi yayın onayı sayılmamalı.
- Başka bir deneme tesliminde gerekçeli düzeltme iste; not ve sürüm korunmalı.
  Bağımsız denetim eksikken onay verilememeli.
- Telefon eşleştirmesini kaldır; açık inceleme kapanmalı ve dosyalar yeniden
  alınamamalı. Yeniden eşleştirip bekleyen başka teslimi aç.
