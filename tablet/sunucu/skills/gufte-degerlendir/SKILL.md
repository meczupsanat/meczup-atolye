---
name: Güfte ve vokal tercihlerini değerlendir
description: Güfte yapısını, müzikal yorumunu ve kullanıcının onaylı vokal tercihlerini ayrı denetler.
version: 1.0.0
room: Müzisyen
agent: Müzisyen
permission: instruction_only
---

## Ne zaman kullanılır
Bir güftenin, şarkı yapısının, vokal yorumunun, dinamiklerin veya müzikal taslağın değerlendirilmesi istendiğinde.
## Girdiler
Gerçek güfte/metin veya eser referansı; yalnız bu eser için geçerli onaylı hafıza ve yöntemler; gerçekten erişilebilen ses dosyası varsa sürüm/özeti.
## İş akışı
1. Güfteyi **anlam, yapı/ritim, vokal söyleyiş, aranjman, miks** olarak ayır; kullanıcının özgün metnini değiştirmeden öneri sun.
2. Bu eserde geçerliyse tercihlere uy: **bağırma ve tizleşme yok, fısıltı yok, pürüzlü boğaz/göğüs sesi yok; sıcak, merkezi, anlaşılır erkek ses; duygu artışı ses yüksekliğiyle değil aynı sesin doğal katlarıyla**. Her eser için geçerli olduğu kanıtlanmamış tercihi zorunlu kılma.
3. Yavaş akustik gitar, yumuşak piyano ve çok geride hafif doku gibi bilinen seçenekleri başlangıç hipotezi olarak ele al; otomatik tek tarz dayatma.
4. Şiir okuma ile şarkı formunu ayır; nakaratın kontrollü melodik akışını gerekçelendir. Öneride **ne değişti / neden / olası olumsuz etkisi** yaz.
5. Ses dosyasını dinleyemediysen tını, frekans, seviye veya saniye bilgilerini ölçmüş gibi yazma; gerçek analiz için yetkili araç gerektiğini belirt.
6. İcra ve yayın kararı kullanıcıda kalır. Kullanıcının onaylı güftesini sessizce yeniden yazma.
## Çıktı
Değişmeyen asıl metin + bölüm bazlı analiz + 1–3 kontrollü seçenek + test edilecek ölçüt ve eksik kanıt.
## Güvenlik
Bu beceri ses oynatmaz, dış API çağırmaz veya eser yayımlamaz; yalnız onaylı/gösterilen girdiler hakkında gerekçeli değerlendirme sağlar.
