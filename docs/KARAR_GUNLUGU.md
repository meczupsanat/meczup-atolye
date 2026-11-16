# Kalıcı mimari ve proje karar günlüğü

**Kural:** Kararı değiştirmek gerektiğinde eski kaydı silme; yeni bir tarihli ADR kaydı ekle, önceki kararı `superseded` olarak işaretle. Kullanıcının kararını teknik uygulamanın varsayımıyla karıştırma.

## ADR-001 — 2026-11-17 — GitHub kalıcı proje merkezi
**Durum:** Kabul edilmiş proje çalışma tercihi.  
**Karar:** Kaynak kodu, sürüm durumu, ürün kimliği, mimari, görevler, teknik kararlar ve kabul sonuçları özel GitHub deposunda sürümlenir. Her araç `docs/00_BASLA.md` ve `project-state.json` ile başlar.  
**Gerekçe:** Çok uzun sohbetlerin bağlamı taşınamıyor; herhangi bir araçtan devam etmek mümkün olmalı.  
**Sonuç:** Sohbette kalmış karar GitHub'a aktarılmadıkça kalıcı proje kararı sayılmaz.

## ADR-002 — 2026-11-17 — `main` son bilinen çalışan kaynak, geliştirme ayrı PR
**Durum:** Kabul edilmiş.  
**Karar:** `main` 0.64-test.1 ile eşleştirildi; eski v55 `archive/main-v055-before-v064-20261117` dalında korundu. Riskli geliştirme, sürüm yükseltme ve geçişler ayrı dal/PR'da hazırlanır.  
**Gerekçe:** Araç değiştirince eski sürümden yanlışlıkla yeniden başlamayı önlemek; cihazda çalışan uygulamanın güvenli temelini korumak.  
**Sonuç:** Yeni kaynak `main`e geçmeden önce kanıt, yedek, test ve kullanıcı kabul düzeyi açık yazılır.

## ADR-003 — 2026-11-17 — APK özel anahtarı hiçbir zaman GitHub'da değil
**Durum:** Kabul edilmiş.  
**Karar:** CI imzasız APK derler. Özgün yetkili anahtar ayrı ortamda kalır; imza sertifikası ve APK hash'i sürüm manifestine yazılır, özel anahtar/parola yazılmaz.  
**Gerekçe:** Kurulu uygulamanın güncellenebilirliği ve imzalama güvenliği.  
**Sonuç:** Sadece GitHub bağlantısı imzalı APK üretimine yetmez; yetkili imza erişimi gerekir.

## ADR-004 — 2026-11-17 — Deney/otomatik test/cihaz/gerçek eser/gerçek hesap ayrı
**Durum:** Kabul edilmiş.  
**Karar:** Her sürüm raporunda otomatik Python, tarayıcı, Android derleme, imza, fiziksel MatePad/telefon, gerçek eser ve canlı API/platform sonuçları ayrı yazılır.  
**Gerekçe:** Demo testler eserin kalitesini, imzalı APK da canlı hesabın çalıştığını ispatlamaz.  
**Sonuç:** “Hazır” yalnız somut kabul seviyesine göre kullanılır.

## ADR-005 — 2026-11-17 — Tek aday / toplu cihaz kabulü
**Durum:** Kullanıcı iş akışı tercihi.  
**Karar:** Küçük teknik adımlarda kullanıcıya sürekli yeni APK kurdurma. Test ve kanıtı geliştirme ortamında topla; gerçek ses/görüntü/canlı karar gerektiren adımları kısa ve tek kabul oturumunda dene.  
**Gerekçe:** Zaman ve bütçe sınırlı; cihaz üzerinde gereksiz sürtünme istenmiyor.

## ADR-006 — 2026-11-17 — Yerel eser ve sırları depodan ayır
**Durum:** Kabul edilmiş.  
**Karar:** Özel master, mühürlü kitap, canlı SQLite, token ve şifreli yedek kullanıcı kontrolünde kalır; GitHub'da sadece metaveri, kimlik ve erişim gereksinimi tutulur.  
**Gerekçe:** Gizlilik, telif ve kullanıcının yaratıcı karar hakkı.

## ADR-007 — 2026-11-17 — Onay tipleri tek bir “izin” değil
**Durum:** Teknik ürün ilkesi.  
**Karar:** İş/ücretli çağrı izni, belirli sürümlü teslim kararı ve gerçek yayın kararı ayrı saklanır. Eski teslimin onayı yeni dosyaya taşınmaz.  
**Gerekçe:** Kayıp, mükerrer dış gönderim ve yanlış içerik yayını riskini önlemek.

## ADR-008 — 2026-11-17 — Eşik → İz ve Gölge → Meczup gerçek kabul sırası
**Durum:** Geçerli öncelik, ileride değişebilir.  
**Karar:** Gerçek kısa klip zinciri Eşik'le, üç gerçek sesli bölüm İz ve Gölge'yle, şiir biçimi mühürlü kitabın çalışma kopyasıyla doğrulanır.  
**Gerekçe:** Çok sayıda taslak modül yerine gerçek uçtan uca değer ve kalite kanıtı üretmek.

## ADR-009 — 2026-11-17 — Kuruluş felsefesini sürümden bağımsız koru
**Durum:** Kullanıcının kabul ettiği çalışma ilkesi.  
**Karar:** Meczup Atölye'nin amaçları [kuruluş felsefesinde](KURULUS_FELSEFESI.md) ifade edilir: zaman, üretim özgürlüğü, makul ekonomik sürdürülebilirlik, eleştirel fikir sınama ve insanlığa fayda.  
**Gerekçe:** Yeni araçların yalnızca kodu değil, kodun neden geliştirildiğini anlaması gerekir.  
**Sınır:** Kişisel geçim tutarı veya özel yaşam ayrıntıları kullanıcının ayrı izni olmadan depoya yazılmaz. Felsefe, gelir veya etki garantisi sayılmaz.

## Yeni karar şablonu
```md
## ADR-0XX — YYYY-AA-GG — Başlık
Durum: öneri / kabul / geçersiz kılındı
Kararı veren:
Bağlam / sorun:
Karar:
Alternatifler ve nedenleri:
Risk ve bedeli:
Etkilenen GEL, PR, sürüm ve test:
İlgili sonraki iş:
```
