# Esin ve PC Sürümü Plan Notu — `kodlaciz/yumurta-stili` (23 Kasım 2026)

**Durum:** Plan / gelecek esin kaydı (0.83 tablet sürümünde **kodlanmadı**).  
**Kullanıcı kararı (23 Kasım 2026):** Tablet sürümü şu anki hafif hâliyle (2.5D boyalı sahne + dahili WebView oynatıcı) çalışmaya devam edecek; ileride PC / masaüstü yürütücü (`tablet/uzak_arac.py` veya masaüstü Meczup Atölye) kullanıldığında bu repodan esinlenen 3B sahne ve ölçülü stil araçları uygulanacak.

## Kaynak ve lisans sınırları
- **Kaynak:** https://github.com/kodlaciz/yumurta-stili
- **Lisans:** Kod ve belgeler **MIT lisanslı**.
- **Telif sınırı:** Repodaki `referans/` klasöründe bulunan üçüncü taraf inceleme kareleri MIT kapsamında değildir; hiçbir zaman kopyalanmayacak veya yeniden yayımlanmayacak. Yalnız ölçüm yöntemi, açık kaynak mimari fikirler ve Meczup Sanat’ın kendi özgün varlıkları kullanılacak.

## Meczup Atölye (PC / 0.84+) için alınacak somut yönler

1. **Three.js 3B Oda + 2B Yüzsüz Meczup Gölge Kartı (`engine/src/toon.js`, `post.js`, `vista.js`, `props.js`, `paint.js`):**
   - Sıfır Remotion, sıfır Blender, sıfır video AI kredisiyle; Three.js 3B mekân (pencere manzarası, boyalı taş/ahşap doku, 3B amber kandil/lamba) içine Meczup’un kendi yüzsüz gölge siluetini 2B karakter kartı olarak yerleştirip görünmez gölge kartıyla (`castFrom`) yere ve duvara **gerçek gölge** düşürme.
   - Özellikle **İz ve Gölge** (üç konuşmacının uzaktan sesleriyle figür/gölge anlatıları) ve **Ses ve Yankı** (gece mavisi oda + sıcak amber lamba + ışık huzmesi/toz parçacıkları) hatlarıyla birebir örtüşür.
2. **Ölçülmüş Stil ve Ön Kontrol Kolajı (`STIL_KITABI.md`, `--stills`):**
   - Tam MP4 üretimi öncesi seçili saniyelerden yarım çözünürlüklü tek sayfalık ön kontrol kolajı (`--stills`) alma.
   - Kontrast, sıcak amber ışık ↔ soğuk lacivert gölge dengesi, ışık kaynağı halesi (`bloom`), altyazı/kafa çakışması ve kamera hareket hızı gibi ölçütleri sayısal hedef aralıklarıyla denetleme (mevcut `cinecode_studio.py` içindeki 2 kare onayı + 6 soruluk görsel jürinin üst sürümü).
3. **Ses Akış ve Ritim Araçları (`tools/bosluk_kes.py`, `tools/zarf.py`):**
   - `bosluk_kes.py` yaklaşımı: *İz ve Gölge* ve kısa tanıtım anlatılarında uzun sessizlikleri kısaltıp Türkçe ideal anlatım temposuna (2,4–2,9 kelime/sn) yaklaştırma (şarkı/şiir kliplerinde sakin tempo korunur).
   - `zarf.py` yaklaşımı: Sesten anlık enerji zarfı çıkarıp Meczup’ta amber lamba parlaklığını, kamera nefesini veya atmosfer hareketini ses enerjisine kilitleme.

## Neden 0.83 Tablet Sürümüne Konulmadı?
- Tam kare yakalama için **Node 18+ + Puppeteer + Chrome + FFmpeg** (kelime zamanlaması için ayrıca `torch/transformers/librosa`) gerektirir; Android/MatePad APK boyutunu ve bellek yükünü gereksiz şişirir.
- Tablet sürümünde mevcut hafif `cinecode_studio.py` (2.5D boyalı kare + Flow klip hibriti + WebView önizleyici) yeterlidir; 3B Three.js render motoru PC / masaüstü sürümünün doğal genişlemesidir.
- **Kapsam:** Yalnız kişisel Meczup Atölye içindir; ticari kod/hesap eklenmez.
