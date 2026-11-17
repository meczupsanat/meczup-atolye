# Meczup Atölye — kişisel rehberli, ihtiyaca göre şekillenen ürün

**Aşama:** **YALNIZ TİCARİ PROJE/TASARIM BELGESİ — TİCARİ KODLAMA İZNİ YOK.** Kullanıcı 17 Kasım 2026'da bütün kodlamanın yalnız kendi Atölyesi için yapılmasını, ticari düşüncenin ise her yenilikte yalnızca [etki günlüğüyle](TICARI_URUN_ETKI_GUNLUGU.md) güncellenmesini kararlaştırdı. Ticari kod/ürün/pazar testi, ileride ayrı analiz ve açık karar verilene kadar başlamaz.  
**Kişisel çalışan taban:** 0.64-test.1 — kaynak, cihaz ve kabul için kök `project-state.json`.  
**Ürün vaadi adayı:** **“Sen anlat, Atölyen sana göre şekillensin.”**

## 1. Kullanıcı yolculuğu

```text
İndirme / tarayıcı → hoş geldin + kullanıcı adı/görüntülenen ad
  → “<Ad>, rehberinle konuş” butonu
  → kısa, atlanabilir tanışma sohbeti
  → kullanıcının gerçek amacına göre ihtiyaç çıkarımı
  → [çalışan odalar] + [gelecek öneriler] ayrımlı Atölye taslağı
  → kullanıcı incelemesi: düzenle / onayla / sonraya bırak
  → onaylanmış odalarla açılan kişisel Atölye
  → aynı rehber her zaman erişilebilir; odalar ve tercihler sürümlü değişebilir
```

İlk görüşmede kimlik, gelir veya özel hayat bilgisi gerekmemelidir. Kullanıcı isterse doğrudan hazır ve sade Atölye'yi kullanmaya başlayabilmelidir. Tanışma tahmini **soru sayısı ile değil**, kullanıcı işi tanımlanacak kadar veri ve açık onayla biter.

## Önceden var olan temeli yeniden kurma
Bu ürün vizyonu Atölye'ye ilk kez fikir geliştirme veya koordinasyon getirmiyor. **Meczup'un mevcut görev yönlendirmesi, uzmanların katkısını toplaması ve onay sunması; Tasarı Odası'nın Proje Yürütücüsü ve Araştırmacı rolleriyle yeni fikirleri incelemesi ve planlaması 0.64 kaynak tabanında zaten vardır.** Ticari fikirle doğan yeni ihtiyaç, bunları **kişisel bir tanışma, oda önizlemesi ve sürümlü kurulum deneyimi** üzerinden ulaşılabilir kılmaktır. GEL-002'de önce var olanı doğrula, sonra yalnız kanıtlı boşlukları kapat.

## 2. Tek rehber, iki işlev

**İlişki ve tanıma yüzü:** Kullanıcıya hitap, çalışma hedeflerini öğrenme, doğrulanabilir tercih/hafıza kartı, yanlış anladığında düzeltme. Bir insan arkadaşla eşdeğer duygusal ilişki veya insan kimliği iddiası yok.

**Meczup koordinasyon çekirdeği:** İsteği analiz et, desteklenen odaya/uzmana yönlendir, işi öner ve takip et, farklı oda çıktılarını birleştir, çelişkiyi göster, sonuçları kullanıcıya açık ve kaynaklı sun. Mevcut sunucu görev ve onay altyapısına dayanır.

Rehber ismi, görünümü, hitabı ve seçili iş odaları kullanıcıya özeldir; sunucu güvenlik kuralları, izinler, dosya erişimi, imza ve dış eylem denetimi herkeste aynı güvenilir sınırlarla çalışır. **Görsel kişilik = daha yüksek sistem yetkisi değildir.**

## 3. Başlangıç odası ile gerçek kapasite ayrımı

İlk oda taslağındaki her kart `durum` taşımalı:
- `kullanılabilir`: Kodda mevcut, bu kullanıcı için açılabilir; ör. kitap/yazı, müzik, görsel, tasarı/araştırma, sosyal, finans/analiz, muhasebe, iş birlikleri.
- `öneri`: İhtiyaçtan çıkarılmış fakat henüz kaynakta ayrı modül değil. Kullanıcı isterse fikir/görev olarak kaydedilir, **çalışan oda gibi açılmaz**.
- `izin_gerekli`: Var olan modülün dış model, ödeme, yayın, paylaşım veya hesap bağlantısı için ayrıca onay gerekir.

Sistem yeni işte ek oda önerebilir ama **mevcut oda/çalışmaları kullanıcı onayı olmadan kaldırmaz**.

## 4. Kişisel uygulamamızla iki yönlü gelişme

Kişisel 0.64 uygulaması ticari fikrin güvenli doğrulama ortamıdır. **Ticari ilk kayıt ekranını mevcut kullanıcıya dayatmayız.** Bunun yerine Meczup'un merkezinde “Atölyemi Rehber ile gözden geçir” seçeneği sunulur:
- Var olan eser, oda ve görevler **değişmez**.
- Rehber kullanıcıyla konuşur, ihtiyaçları teyit eder.
- Yalnız **oda/çalışma düzeni önerisi** oluşturur ve farkları gösterir.
- Kullanıcı kabul ederse sürümlü rehber profili ve ilgili oda tercihleri kaydedilir. Eser bazlı `works.rooms` erişimleri **ayrı onay ve ayrı değişiklik** gerektirir.
- Kullanıcı daha sonra sohbet edip öneriyi güncelleyebilir; eski karar kayıtları korunur.

Böylece **kişisel Atölye, gelecekteki ticari sürüme ilham verir; ticari deney de kişisel Atölye'ye geri döner**. Ama kurulu uygulamanın verisi, ticari deneme kullanıcılarına taşınmaz.

## 5. Ticarileştirme koşulları

İlk hedef herkes için bütün yapay zekâ işlerini otomatik yapan dev bir platform değildir. Önce tek bir anlamlı kullanım döngüsünü doğrula: kişi bir hedef anlatır, uygun çalışma alanı oluşur, gerçek bir işi daha az sürtünmeyle tamamlar.

**İlk pilot grupları:** yazı/kitap; müzik/içerik; fikir/araştırma; küçük işletmede temel planlama. Bunlar doğrulanmış hedef müşteri veya ödeme isteği değil, deneme segmentleridir.

**İlk kritik ölçümler:** tanışmayı tamamlama/atlama, öneriyi değiştirme oranı, ilk gerçek işin tamamlanması, kaydedilen adımlar/zaman, 7–30 gün sonra geri dönüş, güvenlik/hatırlama hataları, maliyet, ödeme isteği. Gerçek kullanıcı deneyleri açık rızayla yapılır.

**Gelir yolları hipotezi:** abonelik, yıllık/lisans, ücretsiz + ücretli paket; reklam yalnız kullanıcı güveni, kullanım maliyeti ve deneyim verileriyle tekrar değerlendirilir. Gelir veya “pasif” getiri garantisi verilmez. Geliştirme, müşteri desteği ve sağlayıcı maliyetleri hesaba katılır.

## 6. Gelecek için mimari senaryolar — henüz uygulama planı değil
Aşağıdaki aşamalar bir iş programı değildir. Kullanıcının yeni onayı ve önce piyasa/teknik/gizlilik analizi olmadan ticari sürüm için kod yazılmayacaktır.


1. **GEL-002 / kişisel tek çalışma alanı:** Mevcut yerel SQLite, oda kataloğu, görev/memory yapısı üzerinde sürümlü, geri alınabilir rehber önerisi. Kullanıcı onayı; isteğe bağlı ve kesintisiz.
2. **GEL-003 / gelecekte değerlendirmeye açık ticari senaryo:** Yeni/anonim kullanıcı için adla başlayabilen sohbet, veri sınırları, çalışan oda kataloğu, onaylanmış oluşturma. Gerekirse web prototipi; kişisel sunucu kullanıcıya açık SaaS diye sunulmaz.
3. **İleride analiz ve ayrı karar sonrasında:** hesap/kimlik doğrulama, çok kiracılı veri ayrımı, yedek/silme/taşıma, sunucu maliyeti ve ölçek, ticari hukuk/telif, ödeme ve destek; ancak gereksinim ve tehdit modeli sonrası.

## Korunan ilkeler

- Model açıklamalarını kod izinleri sanma; **sunucu karar verir**.
- Hatırlanabilir özel kullanıcı verisi `GitHub`da değil; kullanıcı görebilir, düzeltebilir, silebilir.
- Dış modele gönderilecek konuşma, kaynak dosya, profil ve maliyet önce gösterilir; kullanıcı onaylamadan API çağrısı yok.
- Onaylanmamış taslak oda oluşturmaz, eseri değiştirmez, para harcamaz, yayın yapmaz.
- Yeni hesapta kullanıcılar arasındaki veri ayrımı kanıtlanmadan ticari lansman yok.
- Android 0.64'ün eski eserleri ve uygulama imzası korunur.

**Gelişim günlüğü:** [Her kişisel GEL sonrası yalnızca ticari fikir/etki kaydı](TICARI_URUN_ETKI_GUNLUGU.md).

**İlgili:** [Görüşmeden çıkarılan esin haritası](ESIN_KAYNAKLARI_2026-11-17.md) · [GEL-002](../gelistirmeler/GEL-002-065-rehber-oda-taslagi.md) · [GEL-003](../gelistirmeler/GEL-003-ticari-karsilama-pilotu.md)
