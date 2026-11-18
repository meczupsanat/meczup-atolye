# GEL-016 — KURGU-03 WAV + konuşmacı kartlarından gerçek yerel WebM video

**Tarih:** 19 Kasım 2026. **Kişisel Atölye dalı:** `feature/GEL-016-kurgu03-yerel-webm-video-077`, 0.76 / PR #34 üzerine. `main` ve kurulu 0.64 değişmez. **Öncelik P1, kaynak adayı.**

## Mevcut gerçek boşluk ve kapsam
KURGU-03 zaten üç onaylı WAV sürümünden gerçek PCM ses kesitleri, konuşmacı eşleme kontrolü, JSON zaman çizelgesi ve 320×180 **HTML+ses önizlemesi** üretiyordu. **Video dosyası üretmiyordu.** Ekip işi için ajan başlatma bağlantısı ise mevcut `companyJobCard` içindeydi; yinelenmedi.

Yeni özellik, KURGU-03 *Hazır* sonucundaki onaylı yerel WAV'ı yalnız Atölye'nin erişim kontrollü `/api/eser-indir` yolundan alarak **bu cihazın WebView/Chromium kodlayıcısıyla** WebM/VP8 veya VP9 video + Opus ses olarak dönüştürür. 320×180 renkli A/B/C konuşmacı kartları gerçek zamanlı ses çizelgesine göre canvas üzerinde işlenir; `MediaRecorder` ile ayrı görüntü ve ses akışlarının varlığı doğrulanır. Kodlanan video, hazırsa ayrıca düğmeyle **yalnız kullanıcının cihazına** indirilir. Yanında seçili ses kimliği, A/B/C kaynak SHA-256 özetleri, ses PCM SHA ve plan süresi, boyut/codec/id kaynak sınırlarıyla bir manifest JSON indirilebilir.

## Etkilenen dosyalar
- `tablet/sunucu/web/kurgu-webm.js` — MediaRecorder WebM codec kontrolü, `canvas.captureStream(24)`, kaynak WAV için `AudioContext.createMediaElementSource` → `MediaStreamDestination`, **tek video + tek ses akışı**, 128 MB/125 s sınırları. Ekran gizlenince, pencereden çıkınca, hata veya iptalde dosya verilmez; kaynak mikrofonu açılmaz. Kayıt sırasında orijinal WAV yalnız oynatılır, silinmez. Kodlayıcı eksikse **sahte video üretilmez**.
- `web/kurgu.js` — KURGU-03 önizlemesinde `KURGU-04 · Yerel WebM video denemesi`. Kullanıcı bizzat başlatır, iptal edebilir, WebM ve manifesti **ayrı ayrı indirir**. Gerçek dosya oynatıldıktan sonra estetik ve senkron kontrolü kullanıcıdadır; mevcut kayıt/teslim/onay/yayın tablolarına otomatik yazma yok.
- `atolye.py` statik JS kaynak izin listesi ve `index.html` yükleme sırası.
- `tablet/test/test_gel016.py` kayıt ve gizlilik regresyonu.
- `tablet/test/kurgu_webm_browser.cjs` ayrı Chrome gerçek video+ses kodlama, `FFmpeg` codec/süre, `ffmpeg volumedetect` boş/sessiz olmama, kaynak kanıtı ve sıfır yayın/harici ağ testi. **Chromium tarayıcı testi Android WebView fiziksel cihaz kabulü değildir.**

## Gerçek kabul sınırlamaları
Bu gerçek bir **WebM video pilotudur**, MP4 değildir, çizgi film/anime/kişisel videoların tamamı değildir, otomatik konuşmacı/kelime tanıma veya otomatik altyazı değildir. Aynı şekilde gerçek Eşik masterını ya da İz ve Gölge üç insan kaydını almadan, sentetik üç konuşmacı örneği **gerçek eser kabulü sayılamaz**. Ses-video kayması ve codec/indirmenin MatePad'de ayrıca izlenmesi ve dinlenmesi gerekir. Başarılı indirme **otomatik esere bağlama, oda onayı veya platform yayını değildir**. Yüklenmiş özel dosya, şifre, imza, ağ/ücret sağlayıcısı kullanılmaz.

## Test kanıtı ve Codex devri
Kaynak SHA, Python/JS/Android unsigned CI ve Chromium/FFmpeg tarayıcı testleri yalnız gerçekten geçerse eklenir. Fiziksel MatePad, gerçek eser, yeni imzalı APK, canlı sağlayıcı, Codex bağımsız inceleme ve `main` birleştirmesi yok. Sıra PR #19→#21→#23→#24→#27→#28→#29→#30→#31→#32→#33→#34→GEL-016.

## Kanıt — aynı kaynak SHA üzerinde 19 Kasım 2026
`4f6de3d4d5eb37c1a23be4627c883afe08453656`: [246/246 Python ve JS/proje güvenlik kontrolü](https://github.com/meczupsanat/meczup-atolye/actions/runs/44417053535), [0.77 imzasız Android build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44417053573) (Chaquopy deposu ilk geçici hatadan sonra **aynı kaynak SHA'da** 2. denemede başarılı), [gerçek Chromium + taşınabilir FFmpeg VP8/Opus ve işitilebilir WAV testinden](https://github.com/meczupsanat/meczup-atolye/actions/runs/44417053607) **başarıyla geçti**. Tarayıcı testine ait `kurgu04-077-chromium-synthetic-real-webm-proof` artefaktı **gerçek bir WebM ve manifest** taşır; **sentetik izinli konuşma testidir, gerçek Eşik veya gerçek üç ses kabulü değildir**. Fiziksel MatePad / Android WebView encoder kabulü, imzalı APK, Codex bağımsız incelemesi ve main merge açık.
