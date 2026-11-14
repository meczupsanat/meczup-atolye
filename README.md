# Meczup Atölye v54

Meczup Sanat’ın eser, görev, ekip teslimi, üretim bütçesi ve yayın onayı çalışma alanı. Tablet ve bilgisayar ana çalışma alanıdır. Telefon, eşleştirilmiş talimat, durum ve onay panelidir.

## Cihazına göre indir veya aç

### Bilgisayar (Windows, macOS, Linux)

[Bilgisayar için Atölye ZIP’ini indir](https://github.com/meczupsanat/meczup-atolye/archive/refs/heads/main.zip). İndirmek için GitHub’da bu özel depoya erişimi olan hesapla oturum aç.

1. ZIP’i çıkar. Bilgisayarda Python 3.10 veya üstü kurulu olmalı.
2. Windows’ta `tablet/baslat.cmd` dosyasını aç. macOS veya Linux’ta ZIP’ten çıkan proje klasöründe `sh tablet/baslat.sh` çalıştır.
3. Terminalde gösterilen adresi tarayıcıda aç. Başlatıcının yanındaki `veri` klasörü uygulama verisini tutar.

### Android tablet

[v54 Android APK’sını indir](https://chatgpt.com/library?file_id=libfile_6fe34ae3789c8191b6353a84ddedebb6&account_id=personal). Kurulum dosyası ChatGPT Kitaplığı’nda. Atölye cihazda zaten kuruluysa önce uygulama içinden ZIP yedeği al. APK’yı açıp kur veya güncelle, ardından Atölye’yi başlat.

### Telefon

**Telefonda indirilecek dosya yok.** Tablette Atölye çalışırken telefonu aynı Wi-Fi ağına bağla. Tablette **Telefonu eşleştir → Yeni telefon kodu oluştur** seç ve çıkan QR’ı telefonla okut. Telefon paneli tarayıcıda açılır. İstersen tarayıcı menüsünden ana ekrana ekle. Yeni kod önceki eşleştirmeyi iptal eder. Farklı ağlardan erişim için güvenli bağlantı ayrıca yapılandırılır.

## Geliştirme

Web arayüzü `tablet/sunucu/web` altında. Python sunucu, depolama ve iş akışları `tablet/sunucu` altında. Android hizmeti ve WebView kabuğu `tablet/app` altında. Derleme ve veri aktarımı için [tablet kılavuzu](tablet/OKU.md) ile başla.

Kaynak paketi ve çalışma verisi ayrı taşınır. Başka bir bilgisayarda aynı çalışma için `veri` dizinini sunucu kapalıyken taşı veya ZIP yedeğini içe aktar. Platform bağlantılarını hedef cihazda yeniden kur. Geliştirme için bu klasörü Git deposuna aktarabilirsin. Kişisel çalışma verisini, imza anahtarını ve hesap kimlik bilgilerini yerel sakla.

[Kararlar ve açık işler](KARARLAR.md) · [Cihaz doğrulama sırası](tablet/DOGRULAMA.md)
