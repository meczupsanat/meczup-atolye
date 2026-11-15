# Görsel ve Kurgu: iş tanımı, düzeltme ve görev bağlamı

Taban: `6cb7f5f236401c5ee679bde6fd239bffbc68a20d` (PR #1 ve #2'yi içerir).
İnceleme dalı: `codex/kurgu-uzmanlasma`. Açık PR'lar birleştirilmez.

Kullanıcı imzalı 0.57-test.1'i MatePad'de kurup sorunsuz kullandığını bildirdi.
Bu bildirim önceki listedeki her senaryonun ayrı ayrı geçtiği anlamına gelmez.
Bu pilot için yeni APK hazırlanmadı; aşağıdaki kontroller yeni dal paketlendikten
sonra cihazda yapılmalıdır. Android sürümü bu dalda artırılmadı.

## Normal kullanım

1. Eseri seç, Görsel ve Kurgu'da **Video Kurgucusu** ile sohbeti aç. Sohbet
   ayarları **⋯ → Ajan iş tanımı ve kurallar**. Aynı düğme ekip görevi kartında da
   bulunur; buradan açınca “bu görev” kapsamı da seçilebilir. Diğer Kurgu
   uzmanları da aynı kayıt mekanizmasını kullanır.
2. **İş tanımını hazırla veya düzenle** görüşmesinde beş kısa alanı doldur:
   yapacağı işler, kullanacağı girdiler, teslimi, ne zaman karar bekleyeceği ve
   kabul koşulları. Pilot örnekleri kısa klip, altyazı ve anlatı hazırlığıdır.
   **İş tanımını onaya sun** yalnız öneri oluşturur.
3. Mevcut ve önerilen metni gör, kutuyu işaretle, **Değişikliği onayla**.
   Onay `company_methods` içinde ajan geneli yeni sürüm açar. Esere özel önceki
   yöntemler silinmez; seçildiklerinde onların sürümü de bağlamda görünür.
   İki öneri aynı eski sürümden hazırlanmışsa ilki onaylandıktan sonra ikincisi
   tekrar gözden geçirilmelidir; eski öneri güncel metnin üzerine yazamaz.
4. **Düzeltmeden kural öner** formunda geri bildirimi, yeniden kullanılacak
   kuralı, konuyu ve kapsamını seç. Bir taslakta **Düzeltmeyi kurala dönüştür**,
   ekip tesliminin düzeltme alanında **Bu düzeltme için kural öner** de bu forma
   getirir. Kullanıcı metni düzenler; bu işlem model çağırmaz.
5. Kapsamlar: **Bu görev** yalnız seçili ekip görevinde; **Bu eser** aynı eser ve
   ajanda; **Ajanın sonraki işleri** o ajanın diğer eserlerinde de geçerlidir.
   Eski/yeni metin ve kapsam ayrıca onaylanmadan hafıza değişmez. Aynı konu için
   görev kuralı eser kuralını, eser kuralı ajan varsayılanını geçer. Tercih farkı
   önizlemede, görevde ve bağlamı belirtilen teslimde görünür.
6. Yeni talimatta eseri seç. **Görsel ve Kurgu için onaylı iş tanımı ve ilgili
   kuralları önizleyerek ekle** seçeneğiyle önce bağlamı gör, sonra **Bu bağlamla
   görevi aç**. Yerel demo kredi kullanmaz. Gemini seçildiyse model adları,
   maliyetin bilinmediği ve gönderilecek içerik gösterilir; gönderim onayı da
   gerekir. Seçeneği kapatmak iş tanımı/kuralları dışarı göndermez.
7. Açık ekip kartında **Bu görev için ajan çalışması başlat** mevcut görevi
   kullanır. O görevin onay bekleyen ajan taslağı varsa yeni önizleme ile ayrı
   düzeltme çalışması açılır. Eski sonuç/bağlam korunur. Genel hata yeniden
   denemesi ise eski onaylı bağlamı ve tamamlanmış adımları korur; yeni bir
   yöntem sürümü sessizce devreye girmez.
8. Oda/ajan sohbetinde mevcut **Gemini'ye eklenecek bağlam** seçimi kullanılmaya
   devam eder. Hafıza/yöntemleri veya tekil kayıtları çıkarabilirsin. Seçili metin
   kesitinin dosya kimliği, SHA-256'sı ve varsa teslim sürümleri kaydedilir.
   Hafıza kapalı olup yalnız dosya seçilmişse dosya izi saklanır; yöntem kullanıldığı
   iddia edilmez. Ses/video dosyasının gerçek içeriği bu metin sohbetinde okunmaz.
9. Teslimde **Teslimin üretildiği ajan çalışması** seçilirse iş tanımı sürümü,
   kural kayıtları ve dosya izleri o teslim sürümüne kopyalanır. Sohbetteki yanıtı
   teslim etme yolu doğru sohbet bağlamını taşır. Kaynak seçilmeyen elle/dış araç
   teslimine uygulama son yöntemi kullandığını varsayarak kayıt eklemez.

Görev talimatı her zaman önceliklidir. Otomatik fark gösterimi seçilmiş aynı
konu (altyazı/açılış/teslim/çalışma biçimi) kayıtları üzerinden çalışır. Serbest
metindeki bütün anlam çatışmalarını otomatik çözdüğü iddia edilmez; yeni veya
eski serbest notlar da önizlemede incelenmelidir. Kayıtlar erişim, harcama,
üretim veya yayın onayı oluşturamaz.

## MatePad'de kısa kabul kontrolü

Deneme eseri ve yerel demo kullan; gerçek üretim veya yayın başlatma.

1. Video Kurgucusu'nun iş tanımını öner, onaylamadan yeni görev önizlemesi aç:
   öneri kullanılmamalı. Onaydan sonra **v1** görünmeli.
2. Ajan geneline **Altyazı konuşmanın zamanlamasına uysun ve okunaklı olsun**;
   Eşik eserine **İlk üç saniye karanlık bir eşik görüntüsüyle açılsın** kuralını
   kaydet/onayla. Yeni oturumda Eşik önizlemesi ikisini; İz ve Gölge yalnız
   altyazı kuralını içermeli.
3. Eşik ekip görevi için açılışı “aydınlık eşik” olarak **Bu görev** kapsamında
   değiştir. Önizleme farkı göstermeli ve görev kapsamını seçmeli. Aynı ajana
   yeni Eşik görevi açınca karanlık eşik tercihi tekrar gelmeli.
4. Doğrudan ajandan ve Meczup'tan aynı eser/ajanla açılan görevlerin kural
   kimliklerini karşılaştır. Birini yerel demoyla çalıştır; eski çıktıyı sakla.
5. O çıktıyı kaynak seçip teslim et. İş tanımı v2'yi önce öner, sonra onayla:
   eski görev ve teslim v1'i göstermeye devam etmeli. Yeni görev v2'yi almalı.
6. Önizleme açıkken başka ekranda kuralı değiştir/onayla. Eski onayla görev
   başlamamalı; yeniden önizleme istemeli. Hafızayı kapatarak seçili dosyayı
   paylaşmadan/yalnız yerel modda da dene. Uygulamayı yeniden aç ve kişisel ZIP
   geri yüklemesinde eski kayıtları, sürümleri ve kaynak izlerini kontrol et.

## Otomatik doğrulama

```sh
cd tablet
python -m unittest discover -s test -v
node test/workflow_operations_browser.cjs
node test/opportunity_campaign_browser.cjs
node test/agent_specialization_browser.cjs
```

Sonuç: **72/72 Python testi**, üç Chromium betiği geçti. Yeni Python modülünde
15 kabul/yetki/kalıcılık testi var. Yeni Chromium testi tam uygulama ve gerçek
yerel HTTP üzerinden görüşme, eski/yeni metin, onay, kayıt değişince yeniden
önizleme ve Meczup/doğrudan ajan yollarını sınar. Sağlayıcı ve yayın çağrıları
engellenir; yalnız örnek dosyalar, geçici SQLite ve taklit model yanıtları vardır.

Eser kapsam filtresi geçici kaldırıldığında Eşik tercihi İz ve Gölge'ye sızdı
ve kabul testi başarısız oldu. Filtre geri konduktan sonra testler geçti.
Önceki üretim çıktı koruması, mükerrer ücretli istek ve yalnız hatalı işlemi
yeniden deneme testleri de pakete dahildir.

## Telefonda sıradaki iş — PR #3 tabanının kaydı

Bu bölüm PR #3 pilotunun durumudur. Ayrı telefon geliştirme dalında bu eksik
[Telefondan ekip onayı](TELEFONDAN_EKIP_ONAYI.md) ile tamamlandı. PR #3 APK’sı
telefon geliştirmesini içermez.

Tamamlanmış değil. `PhoneHandler` yalnız görev/durum ve yayın karar uçlarını
açar; ekip detayı GET 404, ekip teslim kararı POST 403 döner. Yeni yerel test,
eşleştirilmiş telefonun ajan görevini onaylayabildiğini, bunun ekip teslimini
onaylamadığını ve ekip sürümü/karar yüzeyine erişemediğini doğrular. Ham bağlam
telefona eklenmediği için bağlamlı ücretli görevin yeniden gönderimi ana cihazdan
istenir; bu sınır kullanıcıya açık hata ile belirtilir.

Önerilen sonraki teslim: eşleştirilmiş oturum için bekleyen ekip kartı → tam
teslim sürümü/dosya özeti/denetim sonucu → ayrı onay veya gerekçeli düzeltme.
Genel ekip yazma uçları telefona açılmamalı. Karar `(job,version,digest)` ile
bağlanmalı; sürüm veya dosya değişmişse yeniden inceleme istemeli. Testler:
yanlış/eski sürüm, değişmiş dosya, iptal edilmiş eşleştirme, çift istek, onaysız
harcama/yayın ve mevcut Eşik devir zincirinin korunması. Bu incelemede o akış
geliştirilmiş sayılmadı; finans veya başka bir işle atlanmadı.

## Tasarım referansı

Kullanıcının paylaştığı [Fatih Demirel videosu](https://www.youtube.com/watch?v=4LWglS1Wkqk)
referans olarak kaydedildi. Video açıklaması/transkriptine web aracında erişim
kısıtlandı; yazılı kılavuz URL'si sağlanmadı. İçerik izlenmiş veya kılavuz okunmuş
sayılmadı. Kullanıcının bu referanstan seçtiği görüşme, düzeltmeden öğrenme,
kapsamlı kayıt, doğrulanabilir devir ve ayrı yetki ölçütleri uygulandı.
