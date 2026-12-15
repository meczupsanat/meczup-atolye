> **ÖNEMLİ — 18 Kasım 2026 kullanıcı düzeltmesi / TARİHSEL PLAN:** Bu belgedeki **kişisel ilk tanışma, soru-cevap onboarding ve ihtiyaçtan oda oluşturma** kısmı artık kişisel Atölye'nin gereksinimi **değildir**. Kullanıcı bunların **yalnız ilerideki ticari ürün** için düşünüldüğünü açıkça belirtti. Güncel kişisel geliştirme: [ADR-017](../KARAR_GUNLUGU.md) ve [GEL-005](GEL-005-rehber-esin-karar-066.md). Aşağıdaki tarihsel metin korunur ama kişisel kodlamada uygulanmaz.\n\n# GEL-002 — 0.65 adayı: kişisel Rehber, ihtiyaç çıkarımı, sürümlü oda taslağı

**Tarih:** 17 Kasım 2026  
**Durum:** **Teknik plan hazır — kodlanmadı / test edilmedi / APK üretilmedi**  
**Öncelik:** P1 (GEL-001 gerçek kabulünün sonuçları korunarak)  
**Başlangıç:** `main` 0.64-test.1, uygulama kod SHA `0ceb0d018fae18cf555b9bcf6f79beab583ce8c6`  
**Ürün kararı:** [Ticari Atölye vizyonu](../urun/TICARI_ATOLYE_VIZYONU.md) ve [esin kaynakları](../urun/ESIN_KAYNAKLARI_2026-11-17.md).

## Kritik tasarım düzeltmesi — önce mevcut Meczup ve Tasarı'yı kullan (17 Kasım 2026)

**Kullanıcı geri bildirimi:** “Bizim Meczup hâlihazırda bu yapıda değil mi? Bizim Atölye'de Tasarı Odası var; kurma amacımız yeni fikirler geliştirmek ve bunları projelendirmek.” **Haklı:** Yeni `Rehber`i ikinci bir bağımsız koordinatör, “fikir geliştirme ajanı” veya Tasarı'nın rakibi olarak kurma. Mevcut **Meczup görev koordinasyonu** ve **Tasarı Odası / Proje Yürütücüsü / Araştırmacı** esas çekirdektir. 0.65 için gerekli çalışma **mevcut işlevin korunup kullanıcıya daha doğal, yapılandırılabilir bir ilk tanışma/oda önerisi olarak sunulması**dır.

**Kod incelemesiyle kanıtlanan mevcut özellikler:**
- `tablet/sunucu/atolye.py`: `task_roles()`, `task_target()`, `new_task()`; `route='meczup'` ile uzman seçimi, görevin oluşturulması, `task_steps` ve Meczup'a dönen **onay kartı**. `task_roles()` genel talepleri varsayılan `Tasarı`ya yöneltebilir. Meczup bir “sadece oda butonu” değildir.
- `tablet/sunucu/company_ops.py`: `assignment()` görev metninden oda seçer; uygun sinyal bulunmadığında ve izin varsa `Tasarı`yı kullanır; tercihen `Proje Yürütücüsü`ne yönlendirebilir. Bu mevcut işlevi kopyalama.
- `tablet/sunucu/workspace_tools.py`: `ROOMS['Tasarı'] = ('Proje Yürütücüsü','Araştırmacı')`; eser ve oda kapsamlı `conversation`, `memory`, `chat_context()` ve `save_memory()` zaten var.
- `tablet/sunucu/web/atolye.js`: “Meczup” ortak çalışma masası; “Tasarı Odası” fikir/öncelik/haftalık iş planı; görev formu `route:'meczup'` ile mevcut Meczup görev sistemine bağlanır.

**Mevcut sistemle karıştırılmaması gereken gelişim alanları:**
- `/api/sohbet` bugün **eser+oda kapsamındaki tartışma** ve hafıza bağlamı sunar; sohbetin kendisi `/api/gorev` çağrısı yapan kalıcı, otomatik bir genel asistan değildir.
- Kullanıcının hedeflerinden çıkardığı **onay bekleyen Atölye-çapında oda profili** ve **ilk tanışma/kişiselleştirme** henüz ayrı uçtan uca davranış olarak doğrulanmış değildir.
- “Fikir tasarlama ve projelendirme” zaten Tasarı'nın rolüdür; yeni sürüm buna ayrı fikir odası/ajan eklememeli. Rehber yalnız **mevcut Meczup ve Tasarı'ya erişimi kolaylaştırmalı**.

**Uygulamaya başlamadan önce zorunlu ilk iş:** Codex mevcut Meczup'un görev atama, onay kartı, Tasarı'ya yönlendirme, sohbet/hafıza ve oda düzenleme akışlarını **birim + API + gerçek UI ile envanterleyip kısa ölçüm** çıkarsın. Eksikliği kanıtlanmayan davranışı tekrar yazmasın; değişikliği mümkün olduğunca UI ve küçük bir kayıt/öneri katmanıyla sınırlasın.

## Kullanıcı ihtiyacı
Kendi Atölyesinde **zaten koordinasyon görevleri bulunan Meczup**, yeniden yazılmadan sürekli erişilebilir bir **kişisel rehber yüzüyle** kullanılabilmeli. Kullanıcının söylediklerinden *öneri* çıkarmalı, bunları kullanıcıya sormalı, uygun odalar ve çalışma düzenini tek bir ekranda göstermeli. Kullanıcı onay verirse kaydetmeli; daha sonra isterse güncelleyebilmeli. Var olan 0.64 eserlerini ve dosyalarını kaybetmemeli.

**Ürün sınırı:** Kişisel Atölye kurulu olduğu için yeniden kurulum/ilk tanışma zorunlu değil. Kullanıcı mevcut eserlere her zamanki gibi ulaşır. Önceki 0.64 kabulü korunur. **Bir taslak = çalışan ticari SaaS değil.**

## Mevcut kaynakta gerçekten ne var?

| Kaynak | Bugün mevcut davranış / dikkat |
| --- | --- |
| `tablet/sunucu/workspace_tools.py` | `ROOMS` statik oda/ajan kataloğu; `works.rooms` **eser bazlı erişim**; `conversation` ve `memory` tabloları; `project(db,data)`, `scope()`, `chat_context()`, `save_memory()` |
| `tablet/sunucu/atolye.py` | `/api/eserler` oda kataloğunu döndürür, `/api/eser` eser günceller; `/api/sohbet-onizle` ve `/api/sohbet` oda/eser kapsamlı sohbet yürütür; `/api/hafiza` mevcut belleğe yazar. Gemini'de bağlam/maliyet için önizleme ve onay var. |
| `tablet/sunucu/web/atolye.js` | Ana Meczup çalışma masası ve mevcut odaların sabit açıklamaları (ör. `rooms`), eser ve oda seçim UI'leri |
| `tablet/sunucu/project_center.py` | Eser profil sürümleri, teslim ve belge sürümleri; uygulama düzeyindeki kişisel rehber profili ile aynı şey değil |
| `tablet/sunucu/agent_specialization.py` | Ajan yöntem/kural önerileri, bağlı bağlam ve ayrı onay; rehber izni olarak kullanılmamalı |
| `tablet/test/` | `test_project_center.py` ve diğer regresyonlar; önceki kaynakta 152 test |
| `tablet/app/build.gradle` | Güncel `versionCode 64`, `versionName 0.64-test.1`; artış yalnız doğrulanan yeni APK adayında |

**Mevcut olan:** Meczup görev/oda yönlendirmesi, Tasarı fikir/planlama rolleri, eser-oda sohbet ve hafızası, ayrı onaylar. **Eksik/ayrıca doğrulanacak:** İlk tanışmadan Atölye-çapında sürümlü oda düzeni taslağı çıkarma, rehberin kullanıcının tüm çalışmalarına erişimini izinli ve anlaşılır yapma, eski kullanıcıya isteğe bağlı kişiselleştirme ekranı. Mevcut işlevleri tekrar kodlama.

## Tasarım ilkeleri — somut sıralama

### A. Ekran / sohbet
- Mevcut uygulamayı açan kullanıcı kendi eser/odalarını **önceki gibi** görür.
- Meczup ana ekranında yeni **“Atölyemi Rehber ile gözden geçir”** eylemi; ileride ad seçimi ile kişisel hitap/görüntü.
- Kullanıcının belirttiği çalışma hedefi, önceliği, yürüyen projeleri, beklediği destek ve “şimdi uğraşamam” seçeneği; gereksiz özel kimlik/mali bilgi isteme.
- İlk aşamada yeni ücretli sağlayıcıya bağımlı olmadan **yerel seçenekli/kurallı sohbet akışı**; doğal dilin daha geniş analizi istenirse **yalnız açık bağlam + API maliyet onayı** ile opsiyonel sağlayıcı.
- Kullanıcı sohbetten çıkabilir, hazırlanan **taslak** sonra açılabilir. Tek giriş/sıfırlama zorlaması yok.

### B. Durum makinesi ve kayıt
- `new` → `gathering` → `draft` → `edited` → `approved` / `deferred` / `rejected`. `approved` sonrası öneri değişikliği **yeni sürümdür**, eski onayı bozmaz.
- Taslak, kullanıcının söylediği ile modelin **çıkarsadığı** ihtiyacı açıkça ayırır: `source='user_confirmed'|'inferred'|'existing'`; `confidence` sayısı yerine gerekçe/kanıt bağlantısı da olabilir.
- Kayıtta `profile_version`, `proposal_version`, `base_version`, `created_at`, `approved_at`, `request_id`; tekrar istek aynı sonucu vermeli.
- Kullanıcı gör/yeniden adlandır/düzelt/sil (kayıt silme için saklama ve ilişkili işlem sonucu şeffaf) yapabilmeli. Onay verilmeyen özel not kalıcı profile terfi etmez.
- **Veri tabanı ayrımı:** Uygulama geneli rehber profilini `works.rooms` veya `agent_context_snapshots` içine gelişigüzel gömme. Öneri: yeni `guide_profiles`, `guide_profile_versions`, `guide_proposals`, `guide_turns` tabloları ya da eşdeğer; sürümleri ve görev kayıtlarını var olan tablolarla doğru ilişkide tut. Veri geçişi `CREATE TABLE IF NOT EXISTS` / eklemeli, canlı `works` kayıtlarını silme.
- “Onayla” **yalnızca kişisel çalışma alanı oda tercihlerini** etkinleştirir. Mevcut eserlerin `works.rooms` erişimini toplu değiştirme, yeni eser açma, dosya aktarma, ödeme/yayın yapma yetkisi vermez.

### C. Oda önerisi
- Sunucu `workspace_tools.ROOMS` listesindeki geçerli oda anahtarlarını kullanır; ön yüzdeki sabit `rooms` açıklamalarıyla eşleşen gerçek destekli modüller listelenir.
- İş grubu eşleme ilk örnekler: yazı/kitap → `Redaktör`; müzik → `Müzisyen`; görsel/video → `Kurgu`; fikir/araştırma → `Tasarı`; tanıtım → `marketing`/`social`; bütçe → `ledger`, finansal analiz → `finance`. **Her örnek kullanıcının niyetine göre düzeltilir**, “oda seçildi” kullanıcıya “canlı servis açıldı” olarak sunulmaz.
- Örneğin “sipariş yönetimi” bugün ayrı `ROOMS` anahtarı değil; **yapılabilir yeni modül önerisi** olarak işaretle, sessizce `Müşteri İlişkileri` modülü uydurma.
- İsterse kullanıcı `mevcut_odalar` ve `önerilen_odalar` farkını tek ekranda görür. Kaldırma önerisi ilk pilotta yok; özel geçmiş silinmez.
- Rehber, taslak onayı sonrası **koordinatör rolüne geri döner**: mevcut görevleri okuyabilir/yönlendirebilir ancak `/api/*` yetki ve onay sınırlarını aşamaz.

### D. Sürümlü kabul ve geri dönüş
- `GET /api/rehber-durum` (yalnız yerel yetkili ana sunucu): mevcut onaylı sürüm, taslak, izinler, oda kataloğu, ne zaman değişmiş.
- `POST /api/rehber-taslak` (yerel, zararsız): kullanıcı metni/onaylanmış tercihleri üzerinden çalışma önerisi üret; varsayılan **ücretli/dış çağrı yok**.
- `POST /api/rehber-karar` (yerel): `request_id`, `base_version`, onay/red/sonra/düzenle, listede gerçek oda anahtarları; yalnız sunucu tarafında doğrulanmış alanları yazar.
- Bunlar **önerilen uç nokta adlarıdır; bugün mevcut değildir**. Yenisini `STUDIO_GET/POST` ve fiziksel/telefon erişimi sınırlarıyla bilerek bağla; eşleştirilmiş telefonun erişimine varsayılan olarak açma.
- Hesap dışı eylemler, çalışma alanında kalıcı silme ve ticari yetkiyi **ayrı onay** gerektiren işlemler olarak tut; `/api/sohbet` yanıtını genel erişim token'ı yapma.
- Hata veya yeniden başlatma sonrası en son **onaylanmış** profil geçerli; onaysız taslak değişikliği o sürümü silmez. Yeniden oynatılan karar mükerrer iş oluşturmaz.

## Uygulama dosyaları / Codex görevi

**Önce kaynak ve koruyucu test oku.** Üretim kodu değişiklikleri önerilen yeni `tablet/sunucu/guide_workspace.py` gibi bir modülde ayrı tutulabilir; `atolye.py` yalnız sınırlı route ve initialize ekler; `web/atolye.js` ve gerekirse ayrı `web/rehber.js` + `index.html`/stil bağlantısı; `workspace_tools.ROOMS` kataloğu yeniden icat edilmez.

Ayrı `tablet/test/test_guide_workspace.py` regresyon dosyası yaz. Var olan `test_esik_acceptance.py`, `test_phone_deliveries.py`, `test_project_center.py` ve tüm testler tekrar çalışsın. Gerekirse JavaScript DOM/tarayıcı senaryosu testini ekle. Güvenli özel yedek, rehber profili dahil etme/çıkarma, yanlış sürümden import ve boş hedef restore ile kontrol edilmeli.

## Kabul matrisi — 0.65 kod PR'ı için

| No | Deney / kanıt |
| --- | --- |
| 1 | 0.64 verisi ve `works` kayıtları kaybolmadan rehber tablo/migrasyon açılır |
| 2 | Eski kullanıcının önüne zorunlu tanışma çıkmaz; eski oda/iş akışı sürer |
| 3 | Kullanıcı amaç yazar, geçerli katalogdan **taslak** oda önerisi görür |
| 4 | Taslak onaylanmadıkça ne oda ne görev ne mali işlem değişir |
| 5 | Kullanıcı oda önerisini değiştirir; yeni sürüm/önceki taslak görünür |
| 6 | Onaylanmış profil eski veri ile uyumlu şekilde yeniden açılışta korunur |
| 7 | `request_id` tekrarı ikinci profil/iş üretmez |
| 8 | Eski `base_version` ile karar reddedilir; güncel durum gösterilir |
| 9 | Katalog dışı “oda” gerçek çalışan modül diye açılamaz |
| 10 | Rehber adı/üslubu değişikliği yetki, ödeme veya erişim artışı değildir |
| 11 | Dış model kapalıyken temel akış çalışır; açılırsa bağlam+maliyet için açık önizleme/onay |
| 12 | Telefon dar API erişimi genel rehber hafızasını açmaz; özel veri yabancı dosyaya geçmez |
| 13 | Rehber durumu özel yedekte ve **boş hedefte** geri yükleme denemesinde doğru korunur |
| 14 | İmzalı Android APK aynı sertifikayla güncellenir, veri kaybı yok; kullanıcı MatePad onayı ayrı |
| 15 | Kaynak commit için otomatik regresyon + belge/sürüm tutarlılık testi geçti; UI/gerçek akış açık |

## Veri güvenliği / ürün koruması
- Başkasının eserini, kitabını, sesini veya API sırrını yeni rehber profiline otomatik taşıma. Rehber işlerin anlamını özetlese bile dış sağlayıcıya kaynak iletimi ayrı kapsam/onay ister.
- İki uygulama sürümünde canlı veri migrasyonu doğrulanmadan APK **dağıtılmaz**; mevcut uygulama kaldırılmaz.
- Kodlanırken 0.64'ün `main` kaynak sürümünü ve imzalı APK'sını koru. Yeni sürüm kodu yalnız gerçekten imzalı aday üretilebilecek güncelleme akışında yükseltilir.
- Kullanıcı profilini GitHub'a koyma; sentetik örnekler test fixture olarak kabul edilebilir.

## Devir / sıradaki tek kodlama adımı
Codex **önce mevcut Meczup/Tasarı yeteneklerinin uçtan uca envanterini çıkarıp eksikliği testle doğrulayacak; mevcut görev ve fikir-işleme akışını yeniden yazmayacak**. Ardından bu dosyayı, `docs/urun/ESIN_KAYNAKLARI_2026-11-17.md`, `docs/urun/TICARI_ATOLYE_VIZYONU.md`, `project-state.json`, `AGENTS.md` ve gerçek yukarıdaki kaynakları okuyacak. **GEL-001'in canlı cihaz kabulünü tamamlanmış varsaymadan**, ayrı `feature/GEL-002-rehber` dalında önce test + kalıcı teklif/sürüm verisi + zararsız onaylı oda taslağı çekirdeğini kodlayacak. İlk aşamada sıfırdan ticari hesap/abonelik sistemi kurmayacak. Çalışma tamamlanınca PR/test/cihaz gereksinimini buraya kaydedecek.
