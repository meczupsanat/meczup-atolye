# GitHub'ın sınırı: özel dosyalar, imza, yedek, dış erişim

## Temel ilke
**GitHub = kaynak kodu + ürün ve teknik hafıza + kanıtların imzaları/özetleri + iş planı.** Kullanıcının çalışır cihazındaki **özel eserler, ham dosyalar, canlı veritabanı, özel anahtarlar ve hesap sırları** ayrı tutulur. Özel repo olması bu sırları commit etmek için izin değildir.

| İçerik | GitHub'da? | Referans biçimi |
| --- | --- | --- |
| Python/Java/JS/CSS kodu, testler, örnek/anonym fixture | **Evet** | Git commit ve dosya yolu |
| Görev planı, ürün vizyonu, mimari, karar ve kabul kayıtları | **Evet** | Markdown + durum işaretçisi |
| İmzalı/ayrı imzasız APK'nin kimliği, SHA-256, sürüm, test sonucu | **Evet (meta veriler)** | Sürüm manifesti |
| İmzalı APK dosyasının kendisi | **Varsayılan olarak hayır** | Yetkili güvenli dağıtım, ayrıca onaylanmış erişim noktası; her zaman hash |
| İmzalama .p12/.jks, özel anahtar, parolalar | **Kesinlikle hayır** | Yalnız yetkili ve güvenli yerel saklama |
| OAuth/API token, üretim hesabı, servis oturumu | **Kesinlikle hayır** | Hedef cihazda yeniden yetkilendirme; sahte örneklerle test |
| Mühürlü kitabın tamamı, yayımlanmamış şiir metni, WAV/MP3 master, kullanıcının ham senaryoları | **Varsayılan olarak hayır** | Yetkili yerel dosya, kimlik/hash, hak ve sürüm notu; paylaşım ayrı karar |
| Gerçek tablet SQLite veritabanı, ekip kişisel verileri, özel yedekler | **Kesinlikle hayır** | Kullanıcı kontrolündeki parolalı yedek ve geri yükleme kılavuzu |
| Küçük sentetik medya ve test fikstürleri | **Evet, izinli ise** | İçerik türü ve üretildiği sürüm açıkça belirtilir |

## Bilinçli uygulama sınırları
- **Depo görünürlüğü (geçici, SON_HAL 8f Dİ-3):** 9 Aralık 2026'dan beri depo herkese açık (Actions kotası; sahip 15 Aralık'ta kota yenilenene dek böyle kalmasına karar verdi). Bu süre boyunca depoya yalnız kod ve plan belgesi girer: şiir/şarkı metni, eser dosyası, kişisel iletişim bilgisi, anahtar ya da veritabanı **girmez** (zaten kural). Kota yenilenince sahip depoyu **Private** yapar; `project-state.json` `governance.repository_visibility` o gün `private` olur.
- `tablet/app` Android uygulaması ve `tablet/sunucu` Python iş akışlarının kaynağıdır. `tablet/sunucu/Meczup`, masaüstü `veri/` ve `*.sqlite3` çalışma verisi **depo dışındadır**.
- `.gitignore` en az `*.p12`, `*.jks`, `*.keystore`, `*.apk`, `*.aab`, `*.sqlite3`, `.env*`, `veri/` ve yerel anahtar/çıktı dizinlerini dışarıda tutmalıdır. **.gitignore güvenlik duvarı değildir**; geçmiş commit/PR ve artefakt kontrolleri ayrıca gerekir.
- İş akışları sadece `permissions: contents: read` gibi asgari yetki almalı (tek istisna: `verify-atolye.yml` → `surum-etiketi` işi yalnız `main` push'unda ve yeşil doğrulamadan sonra `contents: write` ile etiket + sürüm sayfası açar; APK yüklemez — SON_HAL 8f Dİ-4); imza sırrı/depolama parolası CI'a aktarılmaz. Güvenilmeyen PR kaynaklarına ayrıcalıklı token verilmez.
- Yedekleme ve geri yükleme canlı uygulamaya karıştırılmaz. Mevcut veriye yazmadan önce ZIP/manifest/SHA/SQLite tutarlılığı ve **boş test hedefi** kullanılır.
- Ses, şiir, görsel veya dış sağlayıcıya aktarılan metin için **eser kimliği, hak, paylaşım kapsamı, maliyet ve açık kullanıcı kararı** gerekir.
- Ücretli üretim, mesaj gönderme, canlı yayın, reklam başlatma ve finansal işlem ayrı izinlerdir. Test yöntemi demo/mocked olmalı; başarılı mock canlı bağlantı kanıtı değildir.

## Yeni ortamda ne eksik olabilir?
GitHub bağlayan bir model çoğu iş için kaynak kodunu inceleyebilir, özellik tasarlayabilir, test yazabilir, PR hazırlayabilir. Ancak APK **yeniden imzalanamaz** (yetkili özel anahtar olmadan); gerçek Eşik master'ına, mühürlü şiir DOCX'ine, tabletin uygulama içi dosyalarına veya API hesaplarına **otomatik erişemez**. Görev bunlara ihtiyaç duyarsa hangi varlık ve izin gerektiği GEL dosyasına yazılır. Kullanıcıya sır paylaşması değil, güvenli onay/yol gerekir.

## Güvenlik olayında
Özel anahtar/parola yanlışlıkla depoya commit edildiyse dosyayı silmek **yeterli değildir**: Git geçmişi ve önbelleklerde durabilir. Erişimi sınırla, kimlik bilgilerini döndür/değiştir, gerekirse git geçmişi ve artefakt temizliği için ayrı kontrollü işlem uygula. Olayı sırları tekrarlamadan raporla.

## Uygulama sürekliliği
- Önce kullanıcıya **yedek**; kurulu Atölye'yi kaldırma.
- İmzalı APK eski sertifikayla eşleşmeden güncelleme adayı sayma.
- Yeni sürüm veritabanı şema geçişi, düşürme (downgrade) ve geri dönüş riski ayrı test edilmelidir.
- Buradaki kayıt, GitHub'ın kendi yedeği değildir; depo özel olarak sahiplik ve erişim yönünden korunmalı, gerekiyorsa yetkili bir özel yedek çözümü kullanılmalıdır.


## 0.82 kişisel yürütücü ve dış araç sınırı

`personal_runtime.py` mevcut hedef/ekip işini kullanır. Önizlenen bağlam kalıcı ve imzalıdır; seçili kaynak özeti, hedef süresi ve izinler değişirse çalışmaz. Ücretli model isteği kimliği tekrar çağrıyı önler; belirsiz sonuç otomatik yinelenmez. Önceki aşama metni yalnız aynı hedefin onaylı tesliminden, görünür devir izni ve 64 KB sınırla alınır. İş/oda/yerel üretim yetkisi iptali yürütmeyi durdurur.

`remote_tools.py` yalnız seçili yerel medya aracına ve dosya sürümlerine bir saatlik varsayılan, en çok 24 saatlik dar belirteç verir. Uzak istemci HTTPS (aynı PC'de localhost hariç) ister. Belirteç komut satırı argümanı veya günlükte bulunmaz, yalnız özeti sunucudadır. Eser/hesap listesi, yönetici veya yayın yetkisi açılmaz. Alınan dosyalar güvenilir sayılmaz; normal bağımsız inceleme ve insan onayı bekler. Çıktı aktarımı 64 KB parçalarla, tekil kira, boyut ve SHA ile yapılır. Kayıtlı uzak belirteçler yedeğe girmez; restore hedefleri duraklatır.

`model_gateway.py` ve `mcp_tools.py` bağlantı sırlarını yalnız işlem belleğinde tutar. Anahtarlar GitHub'a veya yedek veritabanına yazılmaz. Model tarifesi ve kayıt sürümü onaya bağlıdır. MCP yalnız kullanıcı seçili açık HTTPS okuma araçlarının modern tam-sonuç alt kümesidir; özel IP/DNS, redirect, shell, yazma, sampling veya kendiliğinden yeni çağrı yolu yok. Sunucunun okuma beyanı güvenilirlik kanıtı sayılmaz.

`archive_stream.py` büyük özel yedeği sıralı AES-GCM parçaları ve zorunlu son byte/SHA kaydıyla doğrular. Eski AES-GCM zarfı ve eski ZIP okunur. Şifreli açma hedefi mevcut dosyanın üstüne yazmaz. 8 GB toplam sınır, cihaz alanı ve yerel araç kapasitesi ayrı kontrol edilir. APK içinde FFmpeg/Tesseract/Whisper dağıtıldığı varsayılmaz.
