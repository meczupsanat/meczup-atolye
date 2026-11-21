# GEL-022 · Kişisel Atölye toplu tamamlama

**21 Kasım 2026 · Aktif geliştirme, toplu test henüz çalıştırılmadı.**

Kullanıcı ticari Atölye'yi tamamen ayrı tutarak, ilk sürümden beri GitHub'a kaydedilen kişisel geliştirmelerin tamamını kontrol edip kalanları kodlamamızı ve sonunda toplu test yapmamızı istedi. Bu kapsam GEL-021'in yalnız kısa pilot önerisinden daha geniştir. Dış hesapta gerçek yayın, mesaj, harcama veya canlı finansal işlem gerçekleştirme yetkisi değildir. Kod ve taklit/yerel sağlayıcı testleri geliştirme kapsamındadır.

## Kaynak ve iz

- Güncel uygulama tabanı `165158c4ab552d276dad83272658c1f5f2ff74ac`, üst inceleme kaydı `c7370ee72aff5d081a0a28d8a5c36136b1f876be`.
- Geliştirme dalı `feature/GEL-022-kisisel-atolye-082`. Ana dal ve eski PR başları korunur.
- İlk sürümlerden kalan karar, kabul ve açık iş kayıtları 74 belge/349 ifade olarak çıkarıldı. Bunlar eski ve güncel durumların birlikte bulunduğu tarihsel kaynaklardır. Her eski cümle yeni bir eksik sayılmaz.
- Ticari geliştirme, ticari tanışma/oda kurma, müşteri hesabı/ödeme/reklam/SaaS yok.

## Kapsam grupları

| Grup | Kaynak | Aktif uygulama / kalan kontrol |
| --- | --- | --- |
| Ortak hafıza ve karar sürekliliği | ADR-001/017/018, ES-01, GEL-021 F-02/F-03 | Görevle ilgili eski kayıtları getirme, onaylı yöntem/beceri/ilkeleri ortak bağlama alma, devir paketi |
| Hedef ve araç yürütme | GEL-006 otonom motor, GEL-020, KARARLAR açık işler | Mevcut hedef/ekip işine bağlı worker, tek onaylı kapsam, araç zinciri, kalıcı sonuç, süre/iptal/kurtarma, tek insan teslimi |
| Modelle plan ve taslak | GEL-004, GEL-006, GEL-012, ES-06 | Gönderilecek bağlamı donduran model adımı, bütçe, sabit istek, yetkili araç planı, kendiliğinden ek ücretli çağrı yok |
| Kalite ve öğrenme | GEL-004-C/D, ES-07, HATA-HAFIZA | İşe özgü kontroller, geçmiş hata kanıtı, yöntem kıyası ve onay bekleyen skill önerisi |
| Onaydan devam | GEL-021 F-06 | Yerel onay beklemesinin idempotent karar ve gerekçeyle çözülmesi, dış yetki açmaması |
| Günlük kullanım | TOPLU_GELISTIRME_PLANI 1/3, Issue #43 | Üç ana giriş, araçların gerektiğinde açılması, tek hedef/sonuç ekranı, anlamlı günlük/haftalık özet |
| Kaynak araştırma ve esin | PR #17, ES-02, GEL-009 | Seçili kamu kaynağının güvenli okunması, içerik özeti/konum/SHA ve gözlem adayları, tekrar/benzerlik |
| Bülten ve performans | BULTEN, FIRSAT, YOUTUBE-OLCUM | Kullanıcı seçili dışa aktarımın tekrarsız alınması, kaynağı belli ölçümden deney önerileri |
| Ses ve biçimler | KURGU-01/02/03, SES-ASR | PCM analizi ve dönüştürme, gerçek Türkçe döküm/hizalama için sağlayıcı veya yerel araç yolu, kaynak ve kalite |
| Video ve görsel süreklilik | KURGU-04..07, ES-04/05, RENDER | Mevcut WebM korunur. Sahne görselleri + ses + insan SRT'sinden uzun MP4, karakter/mekân referans sürümleri, üretim reçetesi |
| Kitap ve belge | MEZCUP-KITAP, OCR, toplu plan 2 | Mühürlü asıl değişmeden mizanpaj, DOCX/HTML prova, taranmış görüntü/PDF OCR, dize ve italik koruma |
| Sağlayıcılar ve araçlar | Çoklu model/MCP, FLOW-SUNO, YAYIN-API | Gemini korunur. OpenAI/Claude için kayıtlı model/tarife ve seçili bağlam. Gerçek erişim/hesap kabulü ayrı |
| Uzak ekip ve masaüstü | UZAK-EKIP, MASAUSTU, KARARLAR | Seçili dosya/iş devri, süreli dar erişim ve taşınabilir yürütme/kurulum yolları |
| Finans ve muhasebe | FINANS, KASA, toplu plan 5 | Mevcut analiz/CSV/simülasyon korunur. Kaynak/adaptör/mutabakat geliştirilebilir; gerçek para/emir çalıştırılmaz |
| Yedek, veri ve sürüm | GEL-001/020, toplu plan 0/7 | Eski veri, sürüm/onay, 0.64 geçişi, büyük özel yedeğin parça doğrulamalı şifreli akışı, kaynak paketi |
| Fiziksel/yaratıcı/canlı kabul | Tüm sürüm kayıtları | Kod veya taklit testle kapatılmaz. En son bir toplu gerçek kabul oturumunda ayrı kaydedilir |

## Henüz test edilmemiş çalışma kaydı

İlk kod paketi `work_context.py`, `personal_runtime.py`, `local_studio_tools.py`, `production_quality.py`, `source_research.py`, `scene_registry.py`, `learning_loop.py`, `model_gateway.py`, `archive_stream.py` ve mevcut sunucu/arayüz bağlarını içerir. Bu liste bitiş iddiası değildir. Geliştirme sürmektedir. Yeni kodun test sonucu henüz yoktur, önceki 391 testi yeni davranışın kanıtı sayma.

Yeni tarayıcı/HTTP/worker/native araç testleri ve tüm eski regresyonlar sonunda birlikte çalıştırılacak. Gerçek sağlayıcı çağrısı, özgün eser aktarımı ve fiziksel cihaz kullanımı yapılmadı. Model API sözleşmeleri resmi OpenAI Responses ve Claude Messages belgelerine göre incelendi, canlı hesap/fiyat doğrulanmadı. Kullanıcı kayıtlı tarife kanıtı ve bütçe olmadan yeni sağlayıcı çağrılmaz.

## Kapanmadan yapılacaklar

1. Yeni kaynak yollarını bütün tarihsel kişisel açık iş gruplarıyla eşleştir ve henüz karşılanmayanları açık tut.
2. Tamamlanmamış yürütme, düzeltme, uzak araç, yerel/harici medya ve arayüz bağlarını bitir.
3. Anlamlı pozitif/negatif, izin, kesinti, yinelenen istek, gerçek dosya/codec ve eski veri kontrollerini ekle.
4. Sürüm işaretçileri, yeni sürüm kaydı ve gelişim verisinin korunarak güncellenmesini tamamla.
5. Toplu Python, JS, tarayıcı, 0.64 geçiş ve Android derlemesini çalıştır. Gerçek cihaz/eser/canlı hesap durumlarını ayrı raporla.

**Tek sonraki iş** uygulamayı ve kapsam eşlemesini sürdürmek, sonra toplu test. Kullanıcıya her küçük parça için yeni kurulum veya onay turu açma.

## 21 Kasım · Toplu doğrulama başladı

İkinci kaynak paketi; düzeltme sürümü/kurtarma, kalıcı bağlam önizlemesi, önceki onaylı aşamanın sınırlı metin devri, bütçeli ses tarifesi, dar uzak araç ve PC istemcisi, modern MCP okuma, sanal emir/ekstre ve masaüstü kurulumunu içerir. **Yerel toplu Python: 428/428 geçti**; yeni 37 test yerel gerçek ses/MP4/altyazı pikseli/OCR ve taklit sağlayıcıları kapsar. Varsayılan 40 karakter kontrolüne uygun üç eski test örneği güncellendi; bu kontrol sanat kabulü değildir.

**15 JS dosyasının sözdizimi, açık sohbet talimatı ve kapsam/sürüm kontrolleri geçti.** Yerel 11 Chromium senaryosu uygulama çalışmadan tarayıcı başlangıcında `socket() failed: Operation not permitted` engeline takıldı; geçmiş 0.81 sonuçları yeni kodun tarayıcı kanıtı sayılmadı. Tek birleşik GitHub iş akışı bu kaynakta tüm regresyonları, 0.64 geçişini, gerçek Chromium'u ve ardından Android unsigned derlemeyi çalıştıracak. Henüz CI/derleme başarısı veya imza iddiası yok.

### İlk CI sonucu ve düzeltme

`9f9d54e` / [44927074250](https://github.com/meczupsanat/meczup-atolye/actions/runs/44927074250): 428 Python, 0.64 gerçek kaynak geçişi ve 10/11 tarayıcı senaryosu geçti. Tek başarısızlık Eşik telefonundaki H.264/AAC MP4 önizlemesi oldu; Playwright Chromium dağıtımının codec kapsamını kontrol etmeden kullanmak yeterli değildi. CI artık H.264/AAC oynatabilen Chrome kullanır ve codec desteğini testten önce açıkça sınar; senaryo atlanmadı. Telefonun desteklemediği dosyada indirme/oynatıcı yolu da görünür.

Son kontrolde alternatif model seçicisinin yanlışlıkla devre dışı kalabildiği arayüz kusuru düzeltildi, Meczup gerçek HTTP sohbetinin taklit sağlayıcıyla tek ücretli istek/tekrar koruması eklendi. MP4 sahnelerinde yalnız fotoğrafla sınırlı kalmamak için hazır video kesiti ve ayrı sahne süresi/kaynak giriş alanları tamamlandı; gerçek FFmpeg klip kesme testi geçti. Yeni hedefli paket 39/39 geçti. Yeni kaynak için toplam beklenen test sayısı 430; tam CI koşusu bitmeden 430 geçti denmez.

### İkinci CI sonucu ve son negatif kontroller

`a3ce877` / [44927653638](https://github.com/meczupsanat/meczup-atolye/actions/runs/44927653638): **430 Python ve gerçek eski 0.64 veri geçişi geçti**. Chrome’da H.264/AAC `probably` olarak doğrulandı; Eşik’in iki gerçek MP4 sürümü ve telefon kabul zinciri geçti. Yeni günlük akışın dosya/tek teslim ve dar ekran kontrolleri de geçti; eklenen model sohbeti testinin seçicisi arka plandaki hızlı girişle aynı etiketi bulduğu için durdu. Seçici açık sohbet penceresine sınırlandı; senaryo atlanmadı.

Son yetki taramasında mevcut hedefin yerel üretim izni, açık ekip işi ve güncel oda erişimi model/native çağrıdan önce ve çalışma sırasında tekrar denetlenir. Oda yetkisi kaldırıldığında hata dersi yazmak da yetkiyi aşamaz. İki negatif senaryo eklendi; hedefli **41/41** geçti. Son toplu testte beklenen sayı 432’dir. Nihai CI, derleme ve imza kanıtı hâlâ bekleniyor.
