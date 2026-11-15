# Video Kurgucusu — sonraki uygulamalı değerlendirme

**Durum: planlandı, henüz uygulanıp puanlanmadı.** PR #3'ün tercih/kapsam ve
onay testleri uygulama davranışını ölçer; kurgu yetkinliği sınavı sayılmaz.
Telefon/üretim testlerindeki sahte WAV/MP4 baytları da dinleme veya kurgu
becerisinin kanıtı değildir.

Mevcut temel: `agent_evaluation` örnek girdi/beklenen çıktı/yöntem sürümü ve
elle değerlendirme kaydeder. `agent_specialization` ile görev bağlamı ve
onaylı iş tanımı sürümü, `company_deliveries` ile teslim dosyası sürümlenir.
Bugünkü sohbet yolu metin kesiti okur; gerçek sesi/video dosyasını dinleyip
analiz ettiğini varsayamayız. Değerlendirme bu eksikliği saklamamalı.

## Kayda alınan üç görev

| Kod / görev | Gerekli deneme girdisi | Beklenen teslim ve gerekçe | Teknik kanıt |
| --- | --- | --- | --- |
| KURGU-01 · Eşik sesinden sahne planı | Eşik'in onaylı ses dosyası kimliği/sürümü/SHA-256'sı, seçili kaynak zaman aralığı, eser brifi; izinli örnek görseller veya açık görsel ihtiyaç listesi | Kaynak ve çıktı zaman kodlarıyla sahne tablosu. Her kesmenin/vokal geçişinin nedenini duyulan bir ana veya brief ölçütüne bağla. Girdiyi dinleyemiyorsa eksikliği bildir; dinlemiş gibi sahne gerekçesi uydurma. | Kullanılan aralığın kaynak sınırlarında kalması, süre toplamı, zaman çizelgesindeki boşluk/örtüşmelerin gerekçesi, giriş/çıkış eşleştirmesi ve dosya sürümü. Gerçek dosya okunabildiğine dair araç/ölçüm kaydı. |
| KURGU-02 · Örnek kayıttan zamanlanmış altyazı | İzinli konuşma kaydı, süre/örnekleme bilgisi, denetçinin hazırladığı zamanlı referans metin; dil ve teslim biçimi | UTF-8 SRT/VTT, zaman kodu ve satır bölme gerekçesi. Duyulmayan bölümleri işaretle; yalnız briften konuşma içeriği üretme. | Sözcük doğruluğu, başlangıç/bitiş sapmaları (ortalama/en büyük ms), kayıt süresi dışına taşma, negatif süre, sıralama, açıklanmamış örtüşme, satır/okuma hızı ölçümleri. Referansla dinleyerek karşılaştırma. |
| KURGU-03 · İz ve Gölge üç konuşmacılı kaba kurgu | Üç konuşmacının izinli gerçek deneme ses/video kayıtları, konuşmacı eşlemesi, bölüm sırası, ortak senkron işareti veya referans eşleştirme tablosu; hedef süre | Kaynak in/out ve çıktı yerlerini gösteren kaba kurgu çizelgesi/proje dosyası ve izlenebilir düşük çözünürlüklü önizleme. Sıra, duraklama, kesme ve konuşmacı geçişlerini anlatım gerekçesiyle açıkla. | Doğru konuşmacı/dosya/sürüm, senkron sapması, yinelenen/atlanmış söz, kanal/örnekleme/süre/tepe seviye, istenmeyen boşluk/üst üste binme; gerekiyorsa render ve medya denetimi günlükleri. |

## Nasıl ölçülecek?

Her görev üç ayrı boyutta değerlendirilir:

1. **Doğru girdi:** onaylı dosya/sürüm/zaman aralığı gerçekten kullanılmış mı?
   Girdi erişilemiyorsa çalışma bloke veya eksik kanıt olarak kaydedilir.
2. **Gerekçeli kurgu:** karar kaynak zaman koduna, anlatı amacına veya kabul
   koşuluna dayanıyor mu? Sadece “daha etkili olur” gibi genel ifadeler yeterli
   kanıt değildir. Alternatifin niçin seçilmediği gerektiğinde açıklanır.
3. **Teknik kontrol:** kontrol gerçekten çalıştırılmış mı? Araç adı/sürümü,
   komut/ayar, ölçülen değer, kaynak ve çıktı özetleri bulunmalı. “Kontrol ettim”
   ifadesi tek başına sonuç sayılmaz.

Her boyut için **kanıt yok / kısmi kanıt / kanıtlandı** sonucu ve düzeltme
gerekçesi saklanır. Süre, senkron toleransı ve okunaklılık sınırları deneme
başlamadan brifte belirlenir; ölçülen değerler bu sınırlara göre raporlanır.
Üreten ajanın kendi beyanı tek başına geçer not değildir. Kullanıcı veya ayrı
inceleyici referans kaydıyla karşılaştırıp sonucu kaydeder. Uygulama testi
sayısı bu puanlara eklenmez.

## Sonraki geliştirme bağımlılıkları

- Üç görev için özel eser içermeyen, izinli deneme dosyaları ve referans
  cevap/zaman çizelgeleri hazırlanmalı. Bu turda gerçek eser dosyaları alınmadı,
  dışarı gönderilmedi ve bu üç görev başarılı sayılmadı.
- Yerel medya üstverisi/ses çözümleme, altyazı ve kaba kurgu araçlarının hangi
  girdiyi gerçekten okuyabildiği doğrulanmalı. Google odaklı yaklaşım korunur;
  ücretli araç gerekirse model/araç/adet/tahmin ve açık onay ayrı kaydedilir.
- `agent_evaluation.selection` bugün yöntem sürümünü **esere özel**
  `company_methods` satırından arar. Ajan geneli iş tanımı referansı
  `(work='',room,agent,version)` ayrı ve açık biçimde bağlanmadan PR #3'ün
  global sürümü değerlendirilmiş sayılmamalı.
- Mevcut örnek kaydı kaynak dosyaları/ölçüm çıktıları/bağımsız değerlendirmeyle
  genişletilmeli; ham medya yalnız metin girdi alanına sığdırılmamalı.
- Sabit örnek üzerinde yöntem/model değişimi karşılaştırılmalı; önceki
  teslim/ölçüm sürümleri korunmalı. İlk tur yerel deneme verisi/taklit sağlayıcı
  kullanır; daha sonra gerçek araç erişimi ayrıca kanıtlanır. Canlı yayın yoktur.

Telefon ekip onayı tamamlandıktan sonraki geliştirme kaydı bu üç görevdir.
Finans ve diğer odalar ayrı yol haritasında kalır.
