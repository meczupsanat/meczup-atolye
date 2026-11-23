# Esin ve PC Sürümü Teknik Notu — 3B Sahne, Ölçülü Işık ve Ses-Ritim Teknikleri (23 Kasım 2026)

**Durum:** Plan / teknik esin kaydı (0.83 tablet sürümünde **kodlanmadı**).  
**Kesin sınır (kullanıcı düzeltmesi, 23 Kasım 2026):** **Yumurta kafa / “yumurta stili” görsel tarzı istenmiyor ve kopyalanmayacak.** Meczup Sanat kendi özgün görsel kimliğini (yüzsüz gölge siluet, yağlı boya doku, gece mavisi ve amber lamba) korur. İncelenen repodan **yalnız işimize yarayan teknik yöntemler** (3B sahne kurulumu, ışık/kontrast ölçümü, ses ritmi araçları ve ön kontrol kolajı) ilerideki PC / masaüstü sürümüne esin olarak alınacak; tablet sürümü mevcut hafif hâliyle çalışır.

## İncelenen kaynak ve lisans sınırı
- **İncelenen teknik kaynak:** https://github.com/kodlaciz/yumurta-stili (MIT lisanslı kod/belgeler).
- **Telif ve üslup sınırı:** Repodaki görsel stil, yumurta karakter çizimi ve `referans/` klasöründeki üçüncü taraf kareler **kullanılmayacak**. Yalnız aşağıdaki mühendislik teknikleri Meczup Sanat’ın kendi özgün varlıklarına uyarlanacak.

## Meczup Atölye (PC / 0.84+) için çıkarılan teknik yöntemler

1. **Three.js 3B Mekân + Meczup’un Kendi 2B Özgün Görsel Katmanları (`post.js`, `vista.js`, `props.js`, `paint.js` mantığı):**
   - Sıfır Remotion, sıfır Blender, sıfır video AI kredisiyle; Three.js 3B oda/pencere/amber lamba sahnesine Meczup’un kendi yağlı boya dokularını ve yüzsüz gölge siluetini yerleştirip görünmez gölge kartıyla (`castFrom`) yere ve duvara **gerçek gölge** düşürme.
   - Özellikle **İz ve Gölge** (üç konuşmacının uzaktan sesleriyle özgün figür/gölge anlatıları) ve **Ses ve Yankı** (gece mavisi oda + sıcak amber lamba + ışık huzmesi/toz) hatları için teknik altyapı sağlar.
2. **Sayısal Stil Ölçümü ve Ön Kontrol Kolajı (`--stills` yaklaşımı):**
   - Tam MP4 üretimi öncesi seçili saniyelerden yarım çözünürlüklü tek sayfalık ön kontrol kolajı alma.
   - Kontrast, sıcak amber ↔ soğuk lacivert dengesi, ışık halesi (`bloom`), altyazı okunabilirliği ve kamera hareket hızını sayısal aralıklarla denetleme (mevcut `cinecode_studio.py` 2 kare onayı + 6 soruluk görsel jürinin üst sürümü).
3. **Ses Akış ve Ritim Teknikleri (`bosluk_kes.py` & `zarf.py` mantığı):**
   - Uzun sessizlikleri kısaltma yaklaşımı: *İz ve Gölge* ve kısa tanıtım anlatılarında akışı sıkılaştırma (şarkı/şiir kliplerinde sakin tempo korunur).
   - Anlık ses enerji zarfı çıkarma: Meczup’ta amber lamba parlaklığını, kamera nefesini veya atmosfer hareketini ses/vokal enerjisine kilitleme.

## Neden 0.83 Tablet Sürümüne Konulmadı?
- Tam kare yakalama için **Node 18+ + Puppeteer + Chrome + FFmpeg** (kelime zamanlaması için ayrıca `torch/transformers/librosa`) gerektirir; Android/MatePad APK boyutunu ve bellek yükünü gereksiz şişirir.
- Tablet sürümünde mevcut hafif `cinecode_studio.py` (2.5D boyalı kare + Flow klip hibriti + WebView önizleyici) yeterlidir; 3B Three.js render motoru PC / masaüstü sürümünün doğal genişlemesidir.
- **Kapsam:** Yalnız kişisel Meczup Atölye içindir; ticari kod/hesap eklenmez.
