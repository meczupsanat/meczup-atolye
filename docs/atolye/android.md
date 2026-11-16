# Atölye — Android tablet kurulum ve sürüm doğrulama

**Güncel sürümü bu belgeden tahmin etme.** Depo kökündeki [project-state.json](../../project-state.json) dosyasının `current.version`, `current.release_record` ve `current.signed_package` alanlarını aç. Kurulumun hangi sürüm olduğu, imzalı APK'nin hash'i, gerçek cihaz kabulü ve eksikler sürüm kaydında tutulur.

## Güncel imzalı APK'nin edinilmesi
- Tarihsel 0.64-test.1 imzalı APK kullanıcıya ChatGPT sohbetindeki özel dosya tesliminde ulaştırıldı. Bu özel dosya **GitHub deposuna veya Actions artefaktına yüklenmedi**.
- GitHub Actions genel [imzasız derleme](../../.github/workflows/android-unsigned.yml) oluşturur. **İmzasız APK, mevcut uygulamanın üzerine kurulabilecek kurulum dosyası değildir.**
- Yeni sürüm için kullanıcının yetkili ayrı ortamında imzalanmış APK ve `project-state.json` içindeki imzalayan sertifikasıyla uyumlu doğrulama gerekir.
- İmzalı APK daha sonra yetkiyle bir özel GitHub Release'e konulursa ilgili **sürüm kayıt dosyası** bağlantı ve SHA-256 ile güncellenmelidir. Bu yoksa varmış gibi bir bağlantı üretme.

## Kurulum
1. Mevcut Atölye içinden şifreli/özel **yedek al**, yedeğin gerçekten kaydedildiğini kontrol et.
2. İmza sertifikası, `applicationId` ve `versionCode` değerlerini hedef sürüm kaydından doğrula. İmzalı APK'nin SHA-256'sını kayıtla eşleştir.
3. Kurulu uygulamayı **kaldırmadan**, doğrulanmış daha yüksek sürüm kodlu imzalı APK ile **güncelle**.
4. Açılış, eski eser/görev/dosya kayıtları ve yeni sürümün ilgili özelliklerini [kabul listesine](../../tablet/MATEPAD_TOPLU_KABUL.md) göre kontrol et.
5. Geri yüklemeyi mevcut canlı veriye deneme olarak yazma; önce **boş test hedefinde** doğrula.

[Genel başlangıç](../00_BASLA.md) · [Geçmiş sürümler](../surumler/README.md) · [Tablet teknik kılavuzu](../../tablet/OKU.md) · [Telefon eşleştirme](../telefon/README.md)

**Tarihsel bilgi:** Eski v55 indirme/kullanım yönergeleri 0.64 ve sonrası için güncel teslim değildir.
