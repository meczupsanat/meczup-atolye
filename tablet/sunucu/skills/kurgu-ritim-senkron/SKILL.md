---
name: 2.5D sahne, ses zarfı ve Flow klip kurgusu
description: WAV vuruş/enerji zarfı, yağlı boya 2.5D kareler, Flow klipleri ve SRT altyazıyı tek çizelgede birleştirir.
version: 1.0.0
room: Kurgu
agent: Video Kurgucusu
permission: instruction_only
---

## Ne zaman kullanılır
Eşik, Ses ve Yankı veya İz ve Gölge için sesli video/klip çizelgesi ve altyazı senkronu kurulurken.
## Girdiler
Kaynak WAV süresi/BPM/enerji zarfı, boyalı kareler, teslim edilen Flow klipleri ve doğrulanmış SRT.
## İş akışı
1. Sahne geçişlerini müziğin ölçü/vuruş ızgarasına ve vokal nefes noktalarına hizala.
2. Boyalı karelerde 2.5D kamera hareketini sakin tut; amber lamba ve gölge derinliğini ses enerjisiyle uyumlu kullan.
3. Görsel üreticiye rastgele yazı yazdırma; gerçek şiir/altyazı dizelerini okunaklı kontrastla kurgu katmanında işle.
4. Tablette sesli WebM, masaüstünde FFmpeg MP4 (-14/-16 LUFS) hedefini cihaz yeteneğine göre açık belirt.
## Çıktı
Zaman kodlu hibrit kurgu çizelgesi + altyazı okunabilirlik kontrolü + çıktı formatı planı.
## Güvenlik
Doğrulanmamış ses/altyazı sürümlerini birbirine karıştırma; son sanat onayını kullanıcıya bırak.
