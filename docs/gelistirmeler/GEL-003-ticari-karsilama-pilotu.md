# GEL-003 — ticari Atölye: ilk sohbet → kişisel çalışma alanı pilotu

**Tarih:** 17 Kasım 2026  
**Durum:** **YALNIZ GELECEK TİCARİ ÜRÜN TASARIMI. KODLAMA VE PİLOT DURDURULDU / HENÜZ YETKİLENDİRİLMEDİ.** Kullanıcı 17 Kasım 2026'da yalnız kişisel Atölye için kod yazılmasını kararlaştırdı. Ürün analizi ve açık yeni karar verilmeden herhangi bir ticari kod, çok kullanıcı hesabı, ödeme, reklam, SaaS veya gerçek kişi pilotu yapılamaz.  
**Bağımlılık:** [GEL-002 kişisel rehber çekirdeği](GEL-002-065-rehber-oda-taslagi.md) ve mevcut uygulama güvenliğinin korunması.

## Kullanıcının tarif ettiği deneyim

1. Yeni kullanıcı Atölye'yi **indirir veya tarayıcıda açar**.
2. Girişte kullanıcının seçtiği **görünen adla** bir sohbet/rehber düğmesi çıkar.
3. Kullanıcı rehberle bir süre konuşur; rehber ihtiyacı ve önceliği anlamaya çalışır.
4. Anlaşılan ihtiyaçlar **odalar önerisi sürümüne** dönüştürülür.
5. Kullanıcı o an ekleme/düzeltme yapar ya da **sonraya bırakır**.
6. Açık onaydan sonra kendi çalışma alanı açılır.
7. Rehber kaybolmaz: **Meczup'un bütün koordinasyon görevlerini** aynı ön yüz altında yürütür.

## Üç ticari keşif sorusu
- İlk kez kullanan kişi tanışma deneyimini zorlanmadan anlıyor mu; yardım almadan ilk işi tamamlayabiliyor mu?
- Farklı yaratıcı / girişimci ihtiyaçlarda önerilen **desteklenen** odalar anlamlı mı?
- Kaydedilen zaman/değer ve ödeme isteği sunucu, API, güvenlik, destek ve pazarlama maliyetlerini karşılayabiliyor mu?

## İki farklı kurulum çizgisi
**Kişisel/tablet:** Bugünkü kullanıcı tek sahibi olarak aynı `main` kaynak tabanını ve Android uygulama veri alanını kullanır; rehber seçimi isteğe bağlıdır.

**Ticari/web:** Çok kullanıcılı gerçek servise geçiş **yeni bir mimari güvenlik kararıdır**. Bugünkü yerel HTTP sunucusunu internete açıp herkese servis verme. Kullanıcı hesap/oturum izolasyonu, çalışma alanı sahipliği, güvenlik denetimleri, kota ve veri saklama/silme/taşıma sözleşmeleri olmadan dış kullanıcıların gerçek verisi alınmaz.

## Elde edilen tasarım ilkeleri
- Karakterin adı/görünümü/iletişim tarzı isteğe bağlı; yetki sınırlarını değiştirmez.
- İlk görünüm basit: ad + rehbere geçiş + atla; onlarca oda zorunlu değil.
- Rehber ilk öneride **çalışan modül / fikir / harici erişim gerektiren modül** ayrımı yapar.
- Taslak mevcut profil üstüne yanlışlıkla yazmaz; sürümlü ve geri alınabilir.
- Yeni kullanıcıyı uzun anketle yorup ürünü kullanamadan ayrılmasına yol açma; süreyi pilot verisiyle optimize et.
- Kullanıcının yaptığı düzeltmeler sonraki görüşmeye açıkça taşınır; otomatik çıkarım “onaylanmış gerçek” statüsü almaz.
- Kullanıcı verisi şifre/backup/erişim bağlamıyla değerlendirilir; GitHub'a aktarılmaz.

## Yapılmayacaklar
- Tam teşekküllü abonelik ve reklam sistemi doğrulama olmadan kodlanmaz.
- Çalışmayan oda “AI her şeyi yapıyor” şeklinde gösterilmez.
- Üçüncü taraf içerik ve gizli API hesapları rastgele paylaşılmaz.
- ArshivAI projesinin eski kaynakları varmış veya birleşmeye karar verilmiş gibi sunulmaz.

## İlk kabul
- En az 3 sentetik tanışma profili ile farklı ve doğrulanabilir odalar önerilir.
- Kullanıcı düzenle/onayla/sonra/atla seçeneklerini kullanır.
- Dış model bağlantısı yokken demo ve mahremiyet sınırı çalışır.
- İlk kullanıcı deneyi, gerçek kişi bilgilendirmesi ve veri saklama kararı olmadan yapılmaz.
- Ürün talebi/ödeme ilgisi gerçek kullanıcı görüşmeleriyle ölçülür, garanti sunulmaz.

## Sıradaki iş — yalnız belge
Kişisel Atölye'de geliştirilen her özelliğin ticari uyarlama hipotezini [ticari etki günlüğüne](../urun/TICARI_URUN_ETKI_GUNLUGU.md) ekle. **Bu dosyadaki ticari prototip ve pilot maddeleri beklemeye alınmıştır.** Gerçek kod/ürün kararı için gelecekte ayrı analiz (maliyet, hukuk, veri güvenliği, kullanıcı ihtiyacı, pazar) ve kullanıcının yeni açık kararı zorunlu.
