# Meczup Atölye — mimari ve modül haritası

**Kaynak dayanağı:** `main` üzerindeki `tablet/` kaynak dosyaları, Android yapılandırması ve testler. Bu belge yeni geliştiriciye rehberdir; işlev gerçekten çalışıyor mu sorusu için kod ve sürüm kabul delili ayrıca okunur.

## Katmanlar ve akış
```text
MatePad / Android (TabletActivity, WorkshopService)
       └── Chaquopy Python 3.12 ile yerel HTTP sunucu
           ├── Python: veri ve iş zinciri (SQLite, dosyalar, kurallar, onay)
           ├── WebView: HTML/CSS/JS ana arayüz
           └── Eşleştirilmiş telefon: sınırlı LAN HTTP yüzeyi / onaylar

PC (Windows/macOS/Linux)
       └── Aynı Python sunucu ve web arayüzü (uygun ortamda Python kurulu)

Haricî platformlar / modeller
       └── Yalnız kayıtlı bağlantı, yetki ve iş onayı varsa; demo API gerçek başarı değil
```

## Depo içindeki esas yerler

| Yol / dosya | Sorumluluk | Kontrol |
| --- | --- | --- |
| `tablet/app/build.gradle` | Uygulama kimliği, Android sürüm adı/kodu, SDK, Java, Chaquopy, ABI | `project-state.json` ile eşleşmeli |
| `tablet/app/src/main/AndroidManifest.xml` | İzinler, Activity, özel foreground hizmeti, uygulama kimliği özellikleri | Android sürüm davranışı |
| `tablet/app/src/main/java/sanat/meczup/tablet/TabletActivity.java` | WebView ve Android arayüz köprüleri, dosya/backup seçicisi | Fiziksel MatePad |
| `tablet/app/src/main/java/sanat/meczup/tablet/WorkshopService.java` | Uygulama içi sunucunun servis ömrü ve bildirim | Arka plan ve durdurma |
| `tablet/sunucu/android_atolye.py` | Android tarafında ana / telefon HTTP sunucularını başlatma-durdurma | Kesinti ve telefon erişimi |
| `tablet/sunucu/atolye.py` | HTTP uçları, SQLite, çalışma akışının genel omurgası | Unit + API |
| `tablet/sunucu/project_center.py` | Eser merkezi, metin ve dosya sürümü, paket/iş işlem zinciri | Eşik / kitap kabulü |
| `tablet/sunucu/company_ops.py`, `delivery_review.py`, `delivery_lineage.py`, `phone_deliveries.py` | Ekip devirleri, sürümlü teslim incelemesi, telefonun kısıtlı onay yolu | Eski v1 / güncel v2 |
| `tablet/sunucu/durable_files.py`, `backup_archive.py`, `archive_crypto.py`, `yedekle.py` | Yerel depolama, ZIP, manifest, kriptografik özel yedek | Boş hedefte restore |
| `tablet/sunucu/kurgu_audio.py`, `kurgu_media.py`, `kurgu_subtitles.py`, `kurgu_roughcut.py` | PCM ses ölçümü, sahne/altyazı, A/B/C sesli kaba kurgu | Gerçek WAV + örnek |
| `tablet/sunucu/flow_requests.py`, `flow_sound.py`, `cinecode_studio.py`, `kendi_kurgu.py`, `mp4_station.py`, `web/kendi-kurgu.js` | Flow sahneleri, klip sesi, sahne planı, kendiliğinden kurgu ve jüri, bilgisayar istasyonu | FFmpeg'li ve FFmpeg'siz (tablet) yol |
| `tablet/sunucu/hazir_video.py`, `mp4_station.py`, `web/ekran-istasyonu.js` | Hazır videoya altyazı ve dikey kesit; bilgisayar isteyen ses/video işini açık tablet ekranının yapması | Gerçek tarayıcı ve gerçek dosya; tablette deneme |
| `tablet/sunucu/hesap_ayari.py`, `owner_actions.py` | Bağlı hesabın profil ayarı: okuma, nedenli öneri, onayla yazma, geri alma | Taklit platform; gerçek hesap |
| `tablet/sunucu/episode_translation.py`, `dubbing_studio.py`, `bolum_dublaj.py` | Bölüm çevirisi, dublaj ayarı ve sesi, onaylı çeviriden kendiliğinden dublaj | Bütçe, kota, ses kimliği |
| `tablet/sunucu/bilgi_kasasi.py`, `acik_veri.py`, `is_siniflari.py` | Klasör içeriğinin kalıcı aranabilir dizini (oda işe başlarken bakar), açık veri kapıları ve istek sınırları, benzer işlerden belirginleşen iş sınıfı | Kapsam ve kitap koruması, gerçek ağa çıkmayan test |
| `tablet/sunucu/esin_kaynaklari.py`, `oda_karti.py`, `rutin_listesi.py` | İzlenen açık projelerin sürümleri (Araştırmacı'nın turunda, Esin Atlası'na kendiliğinden), oda ve ajan kartının bilgisi, kendiliğinden çalışan işlerin listesi | L20 (Ö25, Ö27, Ö30) |
| `tablet/sunucu/document_word.py` | DOCX içe aktarma / biçim koruma ve metin dışa aktarımı | Şiir dizesi, italik |
| `tablet/sunucu/agent_specialization.py`, `agent_evaluation.py`, `workspace_tools.py` | Ajan yöntemleri ve değerlendirme, oda/iş bağlamı | Örnekler ve kullanıcı onayı |
| `tablet/sunucu/production.py`, `production_results.py`, `paid_requests.py`, `model_usage.py`, `media_adapters.py` | Model/üretim önizlemesi, izin/kota/maliyet, sonuç kurtarma | Dış çağrı tekilleştirmesi |
| `tablet/sunucu/opportunities.py`, `opportunity_campaigns.py`, `studio_automation.py`, `marketing.py` | Fırsat, kampanya, rutin/olay, görev çevrimi | Yerel örnek kaynak |
| `tablet/sunucu/finance_desk.py`, `sanal_portfoy.py`, `finance_audit.py`, `work_reporting.py` | Kaynaklı finans, sanal portföy, muhasebe ve ölçüm | Taklit sonuç / kanıt |
| `tablet/sunucu/web/index.html`, `stil.css` | Ana ekran ve stil | Tablet yatay/dar ekran |
| `tablet/sunucu/web/atolye.js`, `calisma.js`, `project-center.js`, `kurgu.js`, `telefon-teslim.js`, `masa.js` | Arayüz, üretim/kurgu, eser, teslim, masa | Tarayıcı ve WebView |
| `tablet/test/` | Python regresyon, medya fixtürleri, tarayıcı senaryoları | Gerçek cihaz kanıtı yerine geçmez |
| `tablet/baslat.cmd`, `tablet/baslat.sh` | Masaüstü başlatıcılar | Python 3.10+ |

## Çalışma verisi ve cihaz sınırı
- SQLite ve eser dosyaları yerel saklanır; Android uygulamasının özel `Meczup` veri alanı ve masaüstündeki `veri` dizini kaynak koddan ayrıdır.
- Yedek her gece kendiliğinden, sahibin parolasıyla şifreli alınır; yeni cihazda aynı parolayla bulunur ve boş kuruluma yerinde açılır. Şifresiz yedek yoktur. Sırlar/eşleştirme belirteçleri taşınmaz.
- Telefon ana sunucuyla aynı ağa bağlanır ve daha sınırlı bir yönetim yüzeyi kullanır. Telefonun canlı mali/özel veri alanlarına erişimi olmadığını gerçek cihazda da sınamak gerekir.
- Bir dosyanın adı kimlik değildir: sürüm, kaynak özetleri, görev/teslim ID'si ve hak kaydı korunur.

## Teknik yetenek / garanti ayrımı
- **Teknik olarak kodlanmış:** yerel PCM, SRT/VTT, A/B/C önizleme, DOCX dönüşümü, eser ve dosya kayıtları, onay çizgisi, rutinler ve paketler.
- **Testte geçmiş:** önceki sürüm raporları ve seçili regresyonlar — test edilen SHA ve veri türüyle sınırlıdır.
- **Fiziksel kabul:** kurulu sürüm ve kabul durumu [project-state.json](../project-state.json) `current.installed_on_device` ve `current.user_device_acceptance` alanlarındadır. (İlk cihaz açılışı 0.64'tü.)
- **Açık:** gerçek Eşik yaratıcı kesiti ve güfte senkronu, telefonun yeni sürüm akışı, gerçek kitap/ekip kabulü, Android şifreli restore, final video renderı, gerçek hesap/sağlayıcı doğrulaması.

## Değişiklik disiplinleri
- Eski sürümün dosya şemasını değiştirirken **geri dönülebilir veri geçişi**, test ve yedek zorunludur.
- Arayüzde bir özelliğin görünmesi uçtan uca backend/telefon akışının tamamlandığına delil değildir.
- Onay durumunu yanlış kaynak sürümüne taşıma. Dış yan etkiyi (maliyet/yayın) otomatik tekrar etme.
- Zaman, model, platform, imza, hesap, telif ve erişim koşulları kodun yanında ayrıca tarihli kanıt ister.
