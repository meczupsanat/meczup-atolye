# GEL-026 — Mimari Evrim, Sıfır Gereksiz Manuel Adım, Kendi Kendini Geliştiren Hafıza ve Esin Planı

**Tarih:** 6 Aralık 2026  
**Durum:** **Planlandı — `GEL-026-A4` (`66d087e`), `M10` (`6aad311`) ve `M11 + M25` kodlanıp doğrulandı; kalan `docs/SON_HAL.md` 8f (`M12`–`M21`) tamamlandıktan hemen sonra `GEL-026-A1..A3` ve `GEL-026-B..D` APK imzalama/kurulumdan önce kodlanacak**  
**Dal / PR:** `docs/son-hal-plani-20261203` (PR #49)  
**Hedef:** Yalnız kişisel Meczup Atölye (`ADR-013`, `K15` uyarınca çok-kullanıcılı ticari SaaS/abonelik kodu yok; kişisel ekonomik özgürlük ve üretim hatları kişisel Atölye yeteneği olarak kodlanır).

---

## 1. Bağlayıcı Çalışma ve Otomasyon Yasaları (6 Aralık 2026 Kullanıcı Kararları)

1. **Tek Kurulum Kuralı (`K16`):** `docs/SON_HAL.md` 8f'deki kalan maddeler (`M10`–`M21`) ve bu belgedeki `GEL-026-A..D` paketlerinin tamamı kodlanıp otomatik testlerden geçmeden tablete ara APK kurulmayacaktır (*"her şey bitmeden kurulum yapmayız"*).
2. **Sıfır Gereksiz Manuel Adım Yasası:** Para harcamayan, `S2` her zaman onay listesine girmeyen, sanatsal/hukuki son yargı gerektirmeyen veya teknik olarak dış API imkânsızlığı taşımayan **hiçbir işlem manuel kalmayacaktır**. Kodlama sırasında fark edilen her hata, eksik, otomasyon fırsatı veya iyileştirme proaktif olarak sahibe sunulup işleme alınacaktır.
3. **Var Olanı Bozmadan Tamamlama Yasası:** Mevcut çalışan sistemler (`dokunus.js` + `owner_touch.py` `S28` tıklama/tercih izleme, `owner_actions.py` `M4` tek dokunuş otomasyon önerileri, `scope_brake.py` `S21` Sonraki tur kutusu, `memory_layers.py` 4 katmanlı hafıza, `room_files.py` 3 katmanlı klasörler, `nightly_backup.py` şifreli gece yedeği vb.) kesinlikle bozulmayacak; kısmen var olan yetenekler sıfırdan yazılmayıp mevcut modüllerdeki eksik halkalar tamamlanacaktır.
4. **Arayüzde Dış Esin Adı Yasağı:** İncelenen dış kaynakların özel adları (`cinecode`, `beyinexe`, `avenoxbeyin`, `ErtanLabs`, `ScrapeCreators`, `yumurta-stili`, `otopilot`, `LangMem`, `Letta`, `Rues` vb.) yalnız `docs/` belgelerinde kaynak izi olarak tutulur; `tablet/sunucu/` ve `tablet/sunucu/web/` içindeki kullanıcıya görünen metinlere asla yazılmaz (`test_gel025_living_agenda_and_automation_gaps.py` sıfır-regresyon kuralı).

---

## 2. İncelenen 11 Kaynak ve Çıkarım İzi (6 Aralık 2026)

Bu plan, mevcut Atölye kaynak kodunun doğrudan satır satır incelenmesi ile aşağıdaki 11 dış kaynak ve 2026 araştırmasının sentezinden çıkarılmıştır:

1. **`sarpstar/cinecode` (`SKILL.md`, `context-protocol.md`, `steering.md`):** `Pace: through` (*"artık sorma, taslağa kadar bitir"*), `Keep + Split` (beğenilene dokunmadan yalnız hatalı sahneyi yeniden üretme) ve *Diagnose Before Rebuild* (körlemesine yeniden deneme yerine önce 1 satır kök neden teşhisi).
2. **`ScrapeCreators/social-media-research-skills` (13 beceri):** Kanal ortalamasına göre 5x–10x sıçrama yakalayan *Aykırı Başarı Avcısı (`outlier-post-finder`)*, izleyici sorularını/itirazlarını kümeleyen *Yorum Madenciliği (`comment-mining`)* ve tek eserden çoklu format türetme (*content repurposing*).
3. **`kodlaciz/yumurta-stili` (görsel stil alınmadan yalnız mühendislik):** 0-token sayısal kontrast / ışık / hareketsiz kare ölçümü ve konuşma arası ölü boşluk kırpma / Türkçe akıcılık ritmi (~2,4–2,9 kelime/sn).
4. **`wj-sidiss/otopilot`:** Uzun yatay videodan otomatik 9:16 dikey Shorts kesimi, ses yedek zinciri, CC/atıf süzgeci ve atomik `.part` çıktı disiplini.
5. **`ruesandora/RuesCommunity` `#1` (`01-yapay-zeka-orkestrasi`) ve `#2` (`02-red-agents`):** İş ağırlığına göre kademeli model dağıtımı, en güçlü modelin yalnız danışman/koordinatör olarak kalması, dolaylı içerik zehirlenmesine karşı `CANARY` kırmızı-takım öz-testi.
6. **`@eynvibe` (`2129214450989199740`) → `eynalliomer/beyinexe` & `avenoxai/avenoxbeyin`:** Klasör/proje başı kısa *"burada ne var"* indeks kartı, *Etiketli Varlık ve Prompt Kütüphanesi* (*"önce kütüphanede ara, sonra üret"* + reddedilen üretim/istem kara listesi), beğendiğin videodan/görselden kare kare mekanizma öğrenme (`REFERANS`) ve tek seferlik düzeltme ↔ kalıcı marka kuralı ayrımı (`gorsel-tasarim`).
7. **`@Ruesandora0` (`2123447232183570827`):** Standart ortalama "yapay zekâ klişesi" sınırında takılmayan, sahibin görmediği eksiği söyleyen ve cesur alternatif/uç varyant sunabilen *Usta İnisiyatifi*.
8. **`@theozguratillay` (`2124442774447734982`):** Bilgisayarda yerel çalıştırılabilen ücretsiz açık ağırlıklı modeller (`ComfyUI`, `FLUX.1`, `LTX-2`, `Wan 2.2`, `HunyuanVideo-1.5`) — `S8` PC İstasyonu üzerinden sıfır bulut kredisiyle görsel/video kuyruğu seçeneği.
9. **`@LaptopluGezgin` (`youtu.be/fAg36nSHMac`):** X'te yapay zekâ botu kokmama (özgünlük kalkanı), çoklu konsept/yüzsüz niş sayfalar, uyurken Asya/ABD → BIST sebep-sonuç & volatilite bülteni + zamanlı görevde *"Şimdi Deneme Koşusu"*, düşük rekabetli uzun kuyruk niş/anahtar kelime matrisi, dijital ürün (PDF planlayıcı/rehber) paketi ve sektör/şikayet analiziyle B2B teklif taslağı.
10. **`ErtanLabs/ertanlabs-motion` & `youtu.be/6Nu2Ahm6nDA` (22 bölüm başlığı + motor):** *Default-First Inversion* (önce ortalama AI klişesini tek satır yazıp en az 3 kararını gerçek kaynak dünyasından yıkma), *Kaynak Dünya (`Source World`)* ve *Boş Süs Yasağı (`Carries`)*, insan ses kaydı dokunulmazlığı, bölümler arası tekrar önleyici *Seri Defteri (`Series Ledger`)*, yayın öncesi saf Python teknik kusur denetimi (*Reels/Shorts Safe-Zone* buton çakışması, bozuk Türkçe karakter `ğşılİöüç` kontrolü, vurgu kelimesi karesi doğrulaması), kapakta (thumbnail) son seçimin insanda kalması ve dublajda onaylı ses kimliği.
11. **2026 Öz-Gelişim & Görünürlük Araştırması (`borghei/Claude-Skills self-improving-agent`, `LangMem`, `Letta`, `AEO/GEO`):** Düzenleme farkından (`before → after diff`) kural çıkarma, eklenen kuralın sonraki 5 işte ilk-deneme onayını ölçen karne kapısı ve otomatik geri çekme (*pruning*), gündüz tableti yormayan *Gece Uykusu Öğrenmesi (Sleep-Time Consolidation)* ve yapay zekâ aramaları (ChatGPT/Gemini/Perplexity) için yapısal **AEO/GEO** kaynak künyesi.

---

## 3. Kod Doğrulama Matrisi (Mevcut Modül → Ne Var → Nereye Ne Eklenecek?)

| # | Konuştuğumuz Karar / Fikir | Mevcut Kodda Durumu (Doğrulandı) | Sıfırdan Yazmadan Yapılacak Tamamlama |
| :--- | :--- | :--- | :--- |
| 1 | **Harita en geniş alan kalsın; Ajana direkt iş + Model seçimi korunsun, görev formu kalksın** | **Kısmen Var:** `atolye.js` + `chat-workspace.js` model seçimi ve ajan seçimini tutuyor; ancak `Görev başlat` (`#task-form`) hâlâ 6 kutulu ayrı form açıyor. | Haritaya dokunulmaz. Ajandaki çok kutulu görev formu kalkar; Meczup gibi **tek kutu + köşede Model seçici** (`Talimat + Model`) ile hem sohbet hem direkt görev çalışır (başlık, eser, beceri otomatik bağlanır). |
| 2 | **Pencerelerdeki buton/form yığını erisin (`M17`)** | **Kısmen Var:** Envanter 773 → 714'e indi; 173 "istek" formu hâlâ ekranlarda açık duruyor. | İş başlatma hem **Meczup** hem **Oda/Ajan** sohbetine bağlanır; yedek formlar ekran ortasında açık bırakılmaz, kapalı *"Elle seçenekler"* altına gizlenir; sayfa içi paneller haritayı daraltmaz. |
| 3 | **Meczup model seçsin, `Pro` yalnız Meczup'ta kalsın, mekanik işler şablona insin** | **Kısmen Var (Kırık Halka):** `meczup_planner.py` ve `model_learning.py` var; ancak `model_learning.py` satır 118'deki `tier == 'strong'` şartı `M2c-b` sonrasında odalarda artık hiç tetiklenmediği için ölü kaldı. | `meczup_planner.py` adımlara Pro-altı 3 kademeyi (`Hydrogen/Flash` · `Flash-Lite` · `0-token yerel araç`) atar; `model_learning.py` ölü koşulu tamir edilir (Meczup ve yaratıcı işler asla inmez; yalnız oda denetimi ve mekanik işler `Flash-Lite → 0-token yerel şablon`a iner). |
| 4 | **"Taslağa Kadar Sorma (`Pace: through`)" + Toplu Karar Paketi + Bölüm Reçetesi** | **Kısmen Var:** `owner_waiting.py` kararları topluyor ama zincir ara sorularda bölünebiliyor. | `atelier_hierarchy.py` ve `owner_waiting.py` üzerine *"Taslağa kadar sorma"* kipi, acil olmayan seçimler için *Toplu Karar Paketi* ve onaylanan akışı sonraki bölümlere kilitleyen *Bölüm Reçetesi* eklenir. |
| 5 | **Düzenleme farkından (`Diff`) öğrenme + Kapsam mirası + Otomatik geri çekme** | **Kısmen Var:** `memory_layers.py` 3 kapsamlı (`kanal/seri/eser`), `learning_loop.py` ders/aday tutuyor; ama `agent_skills.py` **yalnız tek esere** (`PRIMARY KEY(work, ...)`) kilitli, `diff` yakalama ve 5-iş karne kapısı yok. | `agent_skills.py`'ye `Oda Geneli / Seri / Tek Eser` kapsam mirası ve *"tek seferlik vs kalıcı kural"* ayrımı eklenir; `learning_loop.py` düzenleme `diff`lerini yakalar, 3 tekrarda kural + altın örnek önerir ve sonraki 5 işte düzeltmeyi azaltmazsa otomatik geri çeker. |
| 6 | **Gece Uykusu Öğrenmesi (*Sleep-Time*) — gündüz `S28` dokunuşuna dokunmadan** | **Altyapısı Var:** `dokunus.js` + `owner_touch.py` (`S28`) ve `owner_actions.py` (`M4`) gündüz aktif; `nightly_backup.py` gece şarj+Wi-Fi'da çalışıyor. | Gündüz `S28` ve `M4` akışına dokunulmaz. Yalnız ağır `diff` damıtma, beceri evrimi ve eski/çelişen hafıza budaması `nightly_backup.py` gece döngüsüne bağlanıp sabah `Bugün` / `Sonraki tur` kutularına bırakılır. |
| 7 | **Klasör başı `"Burada Ne Var"` özeti** | **Kısmen Var:** `room_files.py` `Meczup Havuzu/<Eser>` ve `Odalar/<Oda>/<Ajan>` klasörlerini kuruyor. | Yeni klasör yapısı kurulmaz; `room_files.py` her eser ve oda klasörüne ≤40 satırlık canlı `DURUM.md` özet kartı yazar, Meczup/ajanlar ilk olarak onu okur. |
| 8 | **Etiketli Kütüphane + "Önce Ara Sonra Üret" + Başarısız İstem Kara Listesi** | **Kısmen Var:** `project_center.py` ve `paid_requests.py` varlıkları ve istemleri SHA ile saklıyor; etiket araması ve başarısız istem kara listesi yok. | Mevcut varlık tablosuna 4 eksenli etiket (*işlev, duygu, içerik, biçim*), *"üretmeden önce ara"* kuralı, 2 kez başarılı istem kalıbı ve reddedilen üretimler için 1 satırlık *başarısız istem* kara listesi eklenir. |
| 9 | **Sahne Kilidi (`Keep + Split`) & Teşhis Önceliği** | **Kısmen Var:** `cinecode_studio.replace_scenes(..., touched=())` dokunulan sahneyi biliyor; fakat revizyon istemi tüm aşamayı yeniden yazdırıyor. | `atelier_hierarchy.py` ve `cinecode_studio.py` revizyon hattında beğenilen sahne/kıtalar dondurulur (`Keep`), yalnız dokunulan sahne için 1 satırlık kök neden teşhisiyle yeniden üretim yapılır. |
| 10 | **"Önce Klişeyi Yaz Sonra Yık" + Usta İnisiyatifi + Seri Defteri + Kaynak Dünya + Kapak/Ses Kimliği** | **Kısmen Var:** `growth_studio.series_context_for_work()` seri bağlamını taşıyor; `dubbing_studio.py` ses kimliği ve `cinecode_studio.py` sahne listesi mevcut. | Yaratıcı ajan istemlerine *3 klişeyi yıkma* ve *Kaynak Dünya / Boş Süs Yasağı* kuralı, Meczup'a cesur alternatif/kör nokta inisiyatifi, seri defterine önceki bölüm kamera/geçiş/açılış kaydı, kapakta 2–3 adaylı son insan seçimi ve dublajda onaylı ses kimliği kilidi eklenir. |
| 11 | **0-Token Yayın Öncesi Teknik Kontrol + Çapraz Dilli Anayasa Kontrolü** | **Kısmen Var:** `production_quality.py` SRT/metin denetliyor; `meczup_final_read.py` son okuma yapıyor; referans öğrenme yok. | `production_quality.py`'ye 9:16 Reels/Shorts `Safe-Zone` çakışma kontrolü, kırık Türkçe harf kontrolü, vurgu karesi ve kontrast/hareketsiz kare eşiği; `meczup_final_read.py`'ye İngilizce Suno/Flow istemleri dahil çapraz dilli anayasa listesi; `source_research.py` / `cinecode_studio.py`'ye referans videodan/görselden öğrenme eklenir. |
| 12 | **Aykırı Başarı (`Outlier`), Yorum Madenciliği, Çoklu İçerik Türetme, AEO/GEO ve X Özgünlük Kalkanı** | **Kısmen Var:** `source_research.py`, `community_sync.py`, `episode_package.py`, `social_posts.py` mevcut ama ham izlenme/ayrı yorum akışındalar. | `source_research.py`'ye kanal ortancası çarpanı; `community_sync.py`'ye soru/itiraz kümeleme → Tasarı'ya yeni bölüm önerisi; `episode_package.py`'ye tek bölümden X dizisi + alıntı kartı + kesit türetme ve **AEO/GEO** kaynak künyesi; `social_posts.py`'ye AI-slop X özgünlük kalkanı eklenir. |
| 13 | **4 Kişisel Gelir/Üretim Hattı + Finans Sebep-Sonuç Bülteni + Rutin Deneme + `CANARY` Öz-Testi** | **Büyük Ölçüde Var:** `finance_desk.py`, `studio_automation.py`, `social_accounts.py`, `test_anti_hallucination_and_handoff.py` mevcut. | `Dijital Ürün/PDF`, `K10` konsept niş hesap yönetimi, `Gmail` bülten hattı ve şikayet/sektör analizi → `İş Birlikleri` teklif taslağı eklenir; `finance_desk` sabah bülteni Asya/ABD → BIST sebep-sonuç/volatiliteye odaklanır; rutinlere *"Şimdi Dene"*, testlere `CANARY` hafıza zehirlenmesi testi eklenir. |
| 14 | **PC İstasyonu: Otomatik Dikey Shorts, Konuşma Sıkılaştırma, Yerel ComfyUI** | **Altyapısı Var:** `mp4_station.py` Tailscale üzerinden bilgisayara iş gönderiyor. | Tableti şişirmeden `mp4_station.py` görev türlerine: uzun videodan otomatik 9:16 Shorts kesimi, *İz ve Gölge* sessizlik sıkılaştırma ve isteğe bağlı yerel ücretsiz `ComfyUI (FLUX.1 / LTX-2 / Wan 2.2)` kuyruğu eklenir. |

---

## 4. Dört Uygulama Paketi (`GEL-026-A` .. `GEL-026-D`)

### `GEL-026-A` · Tasarım, Doğrudan Oda/Ajan Çalışması ve Model Merdiveni Tamiri
- **A1 (Odalar Haritası Başrolde):** Ortadaki Meczup + 10 oda haritası uygulamanın en geniş ana alanı olarak korunur; haritayı daraltan kalıcı yan sütun eklenmez.
- **A2 (Doğrudan Ajan Görevinde Sıfır-Form + Model Seçimi):** Haritada `Odaya tıkla → Ajanları gör → Ajanı seç` akışı ve doğrudan iş verirken **istediğin modeli seçme** (elle `Pro` seçimi dahil) aynen korunur. Ajandaki 6 kutulu görev formu (*başlık uydurma, çalışma biçimi, beceri kutucukları*) kaldırılıp **`Talimat + Model Seçimi`** sadeliğine indirilir (başlık, eser ve izinli beceriler içeride otomatik bağlanır).
- **A3 (`M17` Güvenceleri):** 173 form işi yalnız Meczup'a değil, ilgili **Oda/Ajan** sohbetine de söylendiğinde çalışır. Yedekte kalan formlar ekran ortasında açık bırakılmaz, kapalı *"Elle seçenekler"* satırının altına gizlenir. Sayfa içi açılan görünümler haritanın genişliğini sıkıştırmaz.
- **A4 (Meczup Model Ataması ve Öğrenme Merdiveni Tamiri — Tamam `66d087e`):**
  - Otomatik zincirlerde `Pro` yalnız Meczup'tadır (`meczup_planner.py`, `meczup_final_read.py`); ajanlar `Pro` yakmaz.
  - `meczup_planner.py` aşamaları dağıtırken Pro-altı 3 kademeyi (`Hydrogen/Flash` · `Flash-Lite` · `0-token yerel araç`) iş ağırlığına göre kendisi seçer ve öğrenme karnesini okur (`test_gel026_a4_model_merdiveni.py`).
  - `model_learning.py` ölü `tier == 'strong'` koşulu düzeltildi: Meczup ve yaratıcı ajan işleri (`muzik`, `bolum`, `kapak`, `paylasim`, `ceviri`, `arastirma`) **asla** şablona/alt modele inmez; yalnız oda denetimi ve mekanik ajan işleri (`altyazi`, `baslik`, `ozet`, `butce`) 5 düzeltmesiz onayda `Flash-Lite ile`, 8+ onayda `modelsiz yerel şablonla (0 token)`a iner; son 4 işin 2'si düzeltilirse kendiliğinden bir üst modele geri çıkar.

### `GEL-026-B` · Kendi Kendini Geliştiren Beyin ve Hafıza Evrimi
*(Mevcut `S28` dokunuş takibini ve `M4` / `S21` öneri akışını bozmadan tamamlar)*
- **B1 (`Diff` Farkından Öğrenme) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B1"):** Sahibin metin, Suno istemi, sahne planı veya paylaşım üzerinde onaylamadan önce yaptığı düzenlemelerin `önce → sonra farkı (diff)` `learning_loop.py`'de kaydedilir. Benzer 3 düzenleme biriktiğinde soyut tavsiye değil, somut kural + beğenilen **Altın Örnek (`few-shot`)** çıkarılıp Bugün'de tek dokunuş onayına sunulur.
- **B2 (Beceri Kapsam Mirası) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B2"):** `agent_skills.py`'deki `work` kilidi genişletilerek beceriler **`Oda Geneli` / `Seri` / `Tek Eser`** kapsamında tanımlanır; böylece *Eşik*'te kazanılan bir ustalık *Tecrit*'e veya *İz ve Gölge*'ye taşınır. *"Bu esere/kapağa özel düzeltme"* ile *"Kalıcı oda kuralı"* açıkça ayrılır.
- **B3 (5-İş Karne Kapısı ve Otomatik Geri Çekme) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B3"):** Etkinleşen her yeni kural veya beceri sürümü, sonraki 5 işte `outcome_ledger` üzerinden ilk-denemede onay oranını ölçer; düzeltmeyi azaltmıyor ya da artırıyorsa sistem kuralı kendiliğinden geri çekip bildirir (*context rot / prompt şişmesi* önlenir).
- **B4 (Gece Uykusu Öğrenmesi) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B4"):** Anlık `S28` (`dokunus.js` / `owner_touch.py`) ve `M4` (`owner_actions.py`) gündüz normal çalışır. Model/okuma gerektiren ağır `diff` damıtma, beceri evrimi ve çelişen/eskimiş hafıza budaması gündüz tableti yavaşlatmamak için `nightly_backup.py` gece döngüsüne bağlanır; sonuçlar sabah `Bugün` ve `Sonraki tur` kutularına tek satır özetle bırakılır.
- **B5 (Klasör Başı `DURUM.md` İndeks Kartı) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B5"):** `room_files.py` her eser ve oda klasörünün başına otomatik güncellenen ≤40 satırlık `DURUM.md` (*burada ne var, son karar, duran/sıradaki iş*) yazar; ajanlar uzun geçmiş yerine önce bu özeti okuyarak düşük token'la ve eksiksiz başlar.
- **B6 (Etiketli Kütüphane ve Başarısız İstem Kara Listesi) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B6"):** Mevcut `assets` + `paid_requests` üzerine 4 eksenli etiket (*işlev, duygu, içerik, biçim*) eklenir; üretim öncesi *"Önce kütüphanede ara, sonra üret"* çalışır. 2 kez başarı veren istem kalıpları saklanır; sahibinin beğenmeyip reddettiği üretimin ağır dosyası tutulmaz ama **istemi ve ret nedeni** tek satır kara listeye yazılır (aynı başarısız denemeye ikinci kez kredi harcanmaz).
- **B7 (Referans Videodan/Görselden Mekanizma Öğrenme) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B7"; ayrı `referans.py`, giriş sohbet eki/bağlantısı):** Sahip dışarıdan beğendiği bir video veya görsel verdiğinde ajan içeriği/stili kopyalamaz; onu etkili kılan tekniği (kesme hızı, ışık, yazı yerleşimi) çıkarır, onayladığını kural yapar, reddedileni *"alınmadı"* diye not düşer ki bir daha sormasın.
- **B8 (Çapraz Dilli Anayasa Kontrolü) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-B8"):** `meczup_final_read.py` son okumasında, İngilizce Suno/Flow istemleri dahil olmak üzere eserin/serinin geçerli Türkçe kararlarıyla anlamsal çelişki olup olmadığını denetleyen yapılandırılmış Anayasa Kontrol Listesi eklenir.

### `GEL-026-C` · Üst Seviye Otomasyon, Özgünlük Kalkanı ve Yayın Öncesi Kalite
- **C1 ("Taslağa Kadar Sorma" + Toplu Karar Paketi + Bölüm Reçetesi) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-C1"; ayrı `toplu_karar.py`; "taslağa kadar sorma" M26/M27/M18 ile zaten varsayılan, ★ ara kararlar sonucun altında tek liste, kabulde eserin kararı, seri reçetesi plana ve ajan istemine örnek olarak):** Zincir başında veya içinde *"Taslağa kadar sorma"* (`Pace: through`) seçildiğinde para/hukuk/`S2` engeli çıkmadıkça ara duraklarda bölmez; Meczup kendi `★` kararını işaretleyerek taslağı bitirir ve seçtiği ara kararların özetini teslim kartında gösterir. Acil olmayan tüm seçimler **Toplu Karar Paketi**nde birikir. Onaylanan bir bölüm akışı sonraki bölümler için **Bölüm Reçetesi** olarak dondurulabilir.
- **C2 (`Keep + Split` Sahne Kilidi & Teşhis Önceliği) — Tamam (9 Aralık; SON_HAL 8f "GEL-026-C2"; ayrı `keep_split.py`; sahip düzeltmesinde önceki teslim istemde + anılmayan bölüm birebir, düzeltilmiş FLOW/SUNO satırında yalnız değişen sahne/şarkı yeni istek açar, önce `TEŞHİS:` satırı):** Revizyonda sahibin beğendiği veya not vermediği sahneler/kıtalar dondurulur (`cinecode_studio.replace_scenes` `touched` kilidi + `atelier_hierarchy`), yalnız düzeltilen sahne yeniden üretilir. Bir çıktı bozuk döndüğünde körlemesine yeniden denemek yasaktır; ajan önce 1 satır kök neden teşhisi koyup ilgili parametreyi düzeltir.
- **C3 ("Önce Klişeyi Yaz Sonra Yık" + Usta İnisiyatifi + Seri Defteri):**
  - Yaratıcı ajanlar üretime geçmeden önce ortalama AI klişesini tek satır yazıp en az 3 kararını (tipografi, palet, açılış, ses, geçiş) konunun gerçek dünyasından değiştirir.
  - Meczup yalnız onay bekleyen pasif memur değildir; gerektiğinde sahibin gözünden kaçan eksiği söyler ve ek kredi yakmadan cesur ikinci bir varyant önerir.
  - `growth_studio.series_context_for_work()` içine önceki bölümlerin kamera/geçiş/açılış defteri eklenir; seri bölümleri birbirini tekrar etmez.
- **C4 (*İz ve Gölge* Kaynak Dünya & Kapak Son Seçimi & Ses Kimliği):** İnceleme videolarında konunun gerçek nesne dünyasından (*eski plak, nota kâğıdı, kupür*) sahne dili kurulur; sahibin verdiği gerçek vokal/konuşma kaydına izinsiz dokunulmaz (görüntü sese uyar); anlam taşımayan boş süs efekti eklenmez. Kapak (thumbnail) için 2–3 aday hazırlanıp son seçimi insan gözüne bırakılır; dublajda onaylı ses kimliği korunur.
- **C5 (0-Token Yayın Öncesi Teknik Kontrol):** `production_quality.py` içinde dikey 9:16 Reels/Shorts **Güvenli Alan (`Safe-Zone`)** metin çakışma kontrolü, kırık Türkçe harf (`ğ, ş, ı, İ, ö, ü, ç`) font kontrolü, vurgu kelimesi karesi doğrulaması ve sayısal kontrast / hareketsiz kare eşiği.

### `GEL-026-D` · Kişisel Gelir/Üretim Hatları, Akıllı Keşif, Finans ve PC İstasyonu
- **D1 (4 Kişisel Gelir ve Üretim Yeteneği — `%100 Kişisel Atölye`, sıfır ticari SaaS kodu):**
  1. **`Dijital Ürün / Rehber` Eser Hattı (`Tasarı` + `Yazı` + `Kurgu` + `Pazarlama`):** Yüksek talep / düşük rekabet uzun kuyruk niş analizi → içerik ve temiz PDF/kapak çıktısı → mağazaya hazır başlık, etiket, açıklama ve ZIP paketi.
  2. **`K10` Çoklu Konsept / Niş Hesap Yönetimi + X Özgünlük Kalkanı (`Sosyal Medya`):** Ayrı konsept hesapların (kültür, gündem, spor, finans vb.) kendi bağımsız ses/üslup kurallarıyla yönetimi ve yapay/otomatik bot kalıbından koruma.
  3. **Zamanlanmış Profesyonel Bülten Hattı (`Finans/Analiz` + `Gmail S30-1`):** Haftalık/günlük sebep-sonuç bülteninin e-posta formatında onaylı/zamanlı gönderimi.
  4. **Sektör / Şikayet Analizi → İş Birliği Teklif Taslağı (`Analiz` + `İş Birlikleri`):** Pazar boşluklarını ve şikayetleri tarayıp kanıtlı, kişiselleştirilmiş teklif taslağı hazırlama.
- **D2 (Aykırı Başarı, Yorum Madenciliği, Çoklu İçerik Türetme, AEO/GEO):**
  - `source_research.py`: Ham izlenme yerine kanal ortancasına göre 5x–10x sıçrama yakalayan *Aykırı Başarı (`Outlier`)* tespiti.
  - `community_sync.py`: Yorumlardaki soru, itiraz ve talepleri kümeleyip `Tasarı`ya kanıtlı yeni bölüm/ürün önerisi açma.
  - `episode_package.py`: Tek bölümden X dizisi (flood), alıntı kartı ve kısa kesit paketi türetme + ChatGPT/Gemini/Perplexity aramalarında Meczup Sanat'ın doğru kaynak gösterilmesi için yapısal **AEO/GEO** künye alanı.
- **D3 (Finans Sebep-Sonuç Bülteni + Rutin "Şimdi Dene" + `CANARY` Güvenlik Öz-Testi):**
  - `finance_desk.py`: Sabah özetinde kuru fiyat listesi yerine gece Asya/ABD kapanışının sabah BIST/altın açılışına **sebep-sonuç yansıması ve oynaklık (volatilite) uyarısı**.
  - `studio_automation.py`: Zamanlanmış her rutinde pazartesiyi/saati beklemeden tek tıkla **"Şimdi Deneme Koşusu Yap"** düğmesi.
  - `test_anti_hallucination_and_handoff.py`: Dışarıdan gelen yorum, RSS, e-posta veya belge metinlerinin Meczup hafızasını ve araç çağrılarını zehirleyemediğini doğrulayan `CANARY` öz-testi.
- **D4 (`S8` PC İstasyonu Genişlemesi):** `mp4_station.py` üzerinde tableti hiç yormadan bilgisayarda çalışan 3 yeni görev türü: (1) uzun yatay videodan otomatik 9:16 dikey Shorts kesimi, (2) *İz ve Gölge* konuşma arası ölü boşluk sıkılaştırma ve (3) isteğe bağlı yerel ücretsiz `ComfyUI (FLUX.1 / LTX-2 / Wan 2.2)` görsel/video üretim kuyruğu.

---

## 5. Uygulama Sırası (Yeni Sohbette İzlenecek Kesin Sıra)

1. **1. Aşama — `docs/SON_HAL.md` 8f Kapanışı:**
   `GEL-026-A4` (`66d087e`), `M10` (`6aad311`) ve `M11 + M25` tamamlandı; kalan maddeler `M12` → `M13` → `M14` → `M17` (`GEL-026-A1..A3` güvenceleriyle) → `M18` → `M22` → `M19` → `M21` (+ `Açık` listesindeki küçük temizlikler) sırayla, ayrı commit'ler ve yeşil testlerle tamamlanır.
2. **2. Aşama — `GEL-026` Kodlaması (Ara APK Kurulmadan):**
   `SON_HAL.md` 8f tamamlandığında araya kurulum sokmadan doğrudan `GEL-026-A` (kalan parça varsa) → `GEL-026-B` → `GEL-026-C` → `GEL-026-D` her biri atomik commit'ler, Python birim/entegrasyon testleri ve gerçek Chrome Playwright senaryolarıyla uygulanır.
3. **3. Aşama — Tek Kurulum ve Gerçek Kabul (`Kapanış`):**
   Hem `SON_HAL.md` hem `GEL-026` eksiksiz tamamlanıp tam CI yeşil geçtiğinde tek sürüm yükseltme (`surum_yukselt.py`) → CI'dan imzasız APK → Termux `.p12` imza + kurulum → `S29` uygulama içi kabul sihirbazı → `S17` Eşik Bölüm 2 (*O Tek Virane*) gerçek üretim kabulü → `main` birleştirmesi.

---

## 6. Sahip kararları (8 Aralık 2026)

1. **Kurulum her şey bitince:** SON_HAL 8f kalanı + GEL-026-A..D tamamlanmadan ara kurulum yok (`K16` aynen).
2. **Öğrenen yetenekler soğuk başlar:** B1–B4, D2 (aykırı başarı, yorum madenciliği) ilk kurulumdan sonra gerçek veri görür. Temkinli başlarlar (önce kayıt + öneri, ölçüt birikince devreye girer); eşikler ilk gerçek kullanımdan sonra bir kez ayarlanır.
3. **Cihazda doğrulanacaklar Kapanış kabulünün ilk adımıdır** (SON_HAL 8f "Açık" satırı): bulunan sorun kendi yerinde düzeltilir.
4. **İyileştirme önerileri önce sahibe söylenir**, listeye sahip onaylarsa numarayla girer (§1.2 bu şekilde okunur). Yön: manuel olan her şey azami düzeyde otomatiğe.
5. **D1-2 çoklu konsept/niş hesap** çok sonraki iş; şimdilik yalnız temel. Not: X'in yapay etkileşim/hesap manipülasyonu kuralları — her hesabın kendi kimliği ve kuralı olur, paylaşım sahip ya da Meczup onayında kalır.
6. **Aynı dalda aynı anda tek oturum** çalışır; her oturum başında `git fetch`.
7. **M17 inceleme listesi A3'ü kapsar:** 173 öğenin her biri için "Meczup'a mı, ilgili oda/ajan sohbetine mi söylenir" sütunu da tutulur.
