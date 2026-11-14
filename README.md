# Meczup Atölye v54

Meczup Sanat’ın eser, görev, ekip teslimi, üretim bütçesi ve yayın onayı çalışma alanı. Tablet ve bilgisayar ana çalışma alanıdır. Telefon, eşleştirilmiş talimat, durum ve onay panelidir.

## Açma

- Windows’ta Python 3.10 veya üstü kuruluysa `tablet/baslat.cmd` çalıştır. Linux ve macOS’ta `sh tablet/baslat.sh` kullan. Tarayıcıda terminalin gösterdiği adresi aç. Başlatıcının yanındaki `veri` dizini uygulama verisini tutar.
- Android tablette v54 APK’yı kurulu Atölye üzerine güncelle. Kurulumdan önce uygulama içinden ZIP yedeği al. Atölye’yi açıp sunucuyu başlat.
- Telefon aynı Wi-Fi ağındayken tablette **Telefonu eşleştir → Yeni telefon kodu oluştur** seç. QR’ı telefonla aç. Tarayıcı destekliyorsa sayfayı ana ekrana ekle. Yeni kod önceki eşleştirmeyi iptal eder. Farklı ağlardan erişim için güvenli bağlantı ayrıca yapılandırılır.

## Geliştirme

Web arayüzü `tablet/sunucu/web` altında. Python sunucu, depolama ve iş akışları `tablet/sunucu` altında. Android hizmeti ve WebView kabuğu `tablet/app` altında. Derleme ve veri aktarımı için [tablet kılavuzu](tablet/OKU.md) ile başla.

Kaynak paketi ve çalışma verisi ayrı taşınır. Başka bir bilgisayarda aynı çalışma için `veri` dizinini sunucu kapalıyken taşı veya ZIP yedeğini içe aktar. Platform bağlantılarını hedef cihazda yeniden kur. Geliştirme için bu klasörü Git deposuna aktarabilirsin. Kişisel çalışma verisini, imza anahtarını ve hesap kimlik bilgilerini yerel sakla.

[Kararlar ve açık işler](KARARLAR.md) · [Cihaz doğrulama sırası](tablet/DOGRULAMA.md)
