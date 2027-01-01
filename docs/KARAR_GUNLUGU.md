# Kalıcı mimari ve proje karar günlüğü

**Kural:** Kararı değiştirmek gerektiğinde eski kaydı silme; yeni bir tarihli ADR kaydı ekle, önceki kararı `superseded` olarak işaretle. Kullanıcının kararını teknik uygulamanın varsayımıyla karıştırma.

## ADR-001 — 2026-11-17 — GitHub kalıcı proje merkezi
**Durum:** Kabul edilmiş proje çalışma tercihi.  
**Karar:** Kaynak kodu, sürüm durumu, ürün kimliği, mimari, görevler, teknik kararlar ve kabul sonuçları özel GitHub deposunda sürümlenir. Her araç `docs/00_BASLA.md` ve `project-state.json` ile başlar.  
**Gerekçe:** Çok uzun sohbetlerin bağlamı taşınamıyor; herhangi bir araçtan devam etmek mümkün olmalı.  
**Sonuç:** Sohbette kalmış karar GitHub'a aktarılmadıkça kalıcı proje kararı sayılmaz.

## ADR-002 — 2026-11-17 — `main` son bilinen çalışan kaynak, geliştirme ayrı PR
**Durum:** Kabul edilmiş.  
**Karar:** `main` 0.64-test.1 ile eşleştirildi; eski v55 `archive/main-v055-before-v064-20261117` dalında korundu (ADR-026 ile `arsiv/main-v055` etiketine taşınır). Riskli geliştirme, sürüm yükseltme ve geçişler ayrı dal/PR'da hazırlanır.  
**Gerekçe:** Araç değiştirince eski sürümden yanlışlıkla yeniden başlamayı önlemek; cihazda çalışan uygulamanın güvenli temelini korumak.  
**Sonuç:** Yeni kaynak `main`e geçmeden önce kanıt, yedek, test ve kullanıcı kabul düzeyi açık yazılır.

## ADR-003 — 2026-11-17 — APK özel anahtarı hiçbir zaman GitHub'da değil
**Durum:** Kabul edilmiş.  
**Karar:** CI imzasız APK derler. Özgün yetkili anahtar ayrı ortamda kalır; imza sertifikası ve APK hash'i sürüm manifestine yazılır, özel anahtar/parola yazılmaz.  
**Gerekçe:** Kurulu uygulamanın güncellenebilirliği ve imzalama güvenliği.  
**Sonuç:** Sadece GitHub bağlantısı imzalı APK üretimine yetmez; yetkili imza erişimi gerekir.

## ADR-004 — 2026-11-17 — Deney/otomatik test/cihaz/gerçek eser/gerçek hesap ayrı
**Durum:** Kabul edilmiş.  
**Karar:** Her sürüm raporunda otomatik Python, tarayıcı, Android derleme, imza, fiziksel MatePad/telefon, gerçek eser ve canlı API/platform sonuçları ayrı yazılır.  
**Gerekçe:** Demo testler eserin kalitesini, imzalı APK da canlı hesabın çalıştığını ispatlamaz.  
**Sonuç:** “Hazır” yalnız somut kabul seviyesine göre kullanılır.

## ADR-005 — 2026-11-17 — Tek aday / toplu cihaz kabulü
**Durum:** Kullanıcı iş akışı tercihi.  
**Karar:** Küçük teknik adımlarda kullanıcıya sürekli yeni APK kurdurma. Test ve kanıtı geliştirme ortamında topla; gerçek ses/görüntü/canlı karar gerektiren adımları kısa ve tek kabul oturumunda dene.  
**Gerekçe:** Zaman ve bütçe sınırlı; cihaz üzerinde gereksiz sürtünme istenmiyor.

## ADR-006 — 2026-11-17 — Yerel eser ve sırları depodan ayır
**Durum:** Kabul edilmiş.  
**Karar:** Özel master, mühürlü kitap, canlı SQLite, token ve şifreli yedek kullanıcı kontrolünde kalır; GitHub'da sadece metaveri, kimlik ve erişim gereksinimi tutulur.  
**Gerekçe:** Gizlilik, telif ve kullanıcının yaratıcı karar hakkı.

## ADR-007 — 2026-11-17 — Onay tipleri tek bir “izin” değil
**Durum:** Teknik ürün ilkesi.  
**Karar:** İş/ücretli çağrı izni, belirli sürümlü teslim kararı ve gerçek yayın kararı ayrı saklanır. Eski teslimin onayı yeni dosyaya taşınmaz.  
**Gerekçe:** Kayıp, mükerrer dış gönderim ve yanlış içerik yayını riskini önlemek.

## ADR-008 — 2026-11-17 — Eşik → İz ve Gölge → Meczup gerçek kabul sırası
**Durum:** Geçerli öncelik, ileride değişebilir.  
**Karar:** Gerçek kısa klip zinciri Eşik'le, üç gerçek sesli bölüm İz ve Gölge'yle, şiir biçimi mühürlü kitabın çalışma kopyasıyla doğrulanır.  
**Gerekçe:** Çok sayıda taslak modül yerine gerçek uçtan uca değer ve kalite kanıtı üretmek.

## ADR-009 — 2026-11-17 — Kuruluş felsefesini sürümden bağımsız koru
**Durum:** Kullanıcının kabul ettiği çalışma ilkesi.  
**Karar:** Meczup Atölye'nin amaçları [kuruluş felsefesinde](KURULUS_FELSEFESI.md) ifade edilir: zaman, üretim özgürlüğü, makul ekonomik sürdürülebilirlik, eleştirel fikir sınama ve insanlığa fayda.  
**Gerekçe:** Yeni araçların yalnızca kodu değil, kodun neden geliştirildiğini anlaması gerekir.  
**Sınır:** Kişisel geçim tutarı veya özel yaşam ayrıntıları kullanıcının ayrı izni olmadan depoya yazılmaz. Felsefe, gelir veya etki garantisi sayılmaz.

## ADR-010 — 2026-11-17 — Kişisel rehber aynı zamanda Meczup koordinatörüdür
**Durum:** Kullanıcının açıkça belirttiği ürün ilkesi; yazılım uygulaması bekliyor.  
**Karar:** Ticari Atölye'de ayrı bir sohbet maskotu yerine, kullanıcının adı/üslubuyla kişiselleştirilebilen **tek rehber** bulunur. Rehber kullanıcıyı tanıma, ihtiyaç ve oda önerme, taslağı onaya sunma işinin yanında mevcut **Meczup koordinasyon çekirdeğinin** görev yönlendirme, takip ve değerlendirme işlerini de yapar. Görünür kişilik yetki vermez.  
**Kişisel sürüm etkisi:** Aynı fikir önce mevcut Atölye'ye eklenebilen, zorunlu olmayan sürümlü oda/rehber önerisi olarak **GEL-002** ile sınanır; 0.64 koduna veya kullanıcı kayıtlarına kontrolsüz müdahale edilmez.  
**Ticari statü:** Kullanıcının konuşmadan çıkan ürün fikri; pazar başarısı veya abonelik geliri henüz doğrulanmış değildir. **GEL-003** ayrı ticari pilot.  
**Gerekçe:** Tek tanıma/koordinasyon yüzeyi, sohbeti gerçek görev ve odalarla ilişkilendirir; kullanıcı her yeni araçta işini baştan anlatmak zorunda kalmaz.  
**Güvenlik:** Çıkarım onay sayılmaz; eski eserlerin erişimi değiştirilmez; özel veriler/hesaplar GitHub'a veya dış modellere otomatik gönderilmez.  
**Kaynak:** [Esin kaynakları](urun/ESIN_KAYNAKLARI_2026-11-17.md), [ürün vizyonu](urun/TICARI_ATOLYE_VIZYONU.md).

## ADR-011 — 2026-11-17 — Rehber, var olan Meczup ve Tasarı'nın üzerine kurulmalıdır
**Durum:** Kullanıcının mevcut uygulama tasarımını hatırlatmasıyla düzeltilmiş proje kararı.  
**Karar:** Fikir geliştirme ve projelendirme için zaten **Tasarı Odası (Proje Yürütücüsü + Araştırmacı)**, görev/uzman yönlendirmesi ve onay için **Meczup** bulunur. GEL-002 bu işlevleri ikinci defa inşa etmeyecek; yalnız kanıtlanmış kullanıcı-deneyimi boşluklarına odaklanacak: kişiselleştirilmiş ilk tanışma, ihtiyaç çıkarımının mevcut odalara bağlanması, sürümlü/onaylı oda düzeni önerisi ve kolay erişim.  
**Kanıt:** `tablet/sunucu/atolye.py` (`task_roles`, `new_task`), `tablet/sunucu/company_ops.py` (`assignment`), `tablet/sunucu/workspace_tools.py` (`ROOMS`, `conversation`, `memory`), `tablet/sunucu/web/atolye.js`.  
**Sınır:** Mevcut sohbetin eser+oda kapsamlı oluşu ile “tüm Atölye'yi tanıyan otomatik rehber” aynı başarı kanıtı değildir; eksik olanı testle ayır. ADR-010'daki rehber = Meczup koordinasyonu ilkesi korunur, uygulama kapsamı netleşir.

## ADR-012 — 2026-11-17 — `main` koruması, test sonrası PR birleştirme
**Durum:** Kullanıcının kesin çalışma tercihi; teknik kural henüz GitHub'da etkinleştirilmedi.  
**Karar:** `main` özel ve korunmuş kalacak; bütün yeni işler ayrı dalda geliştirilecek, inceleme/test ve gerekli gerçek cihaz/kullanıcı kabulü geçmeden `main`e alınmayacak. GitHub durumunda `protected=false`; özel depo için GitHub Pro/uygun plan gerekiyor, bağlantıda koruma yazma erişimi yok. **Bu engel çözülmeden etkin koruma var deneme.**  
**Kanıt / prosedür:** [Koruma ve PR kaydı](GIT_DAL_KORUMA_VE_PR_KURALI.md). **Doğrudan `main` güncellemeleri yasak.**

## ADR-013 — 2026-11-17 — Kod yalnız kişisel Atölye'ye; ticari ürün sadece belgede
**Durum:** Kullanıcının açık ürün kapsamı kararı.  
**Karar:** Şimdiki ve sonraki kodlamalar **yalnız kişisel Meczup Atölye** için. Ticari sürümün tasarımı ve ürün vizyonu korunur; **her yenilikte** ticari etki günlüğü güncellenir. Ticari kod, çok kullanıcılı altyapı, reklam, ödeme, lisans veya ayrı pilot **şimdilik geliştirilmez**. İleride ayrı pazar/teknik/hukuk/maliyet analizi ve kullanıcının yeni açık kararıyla yeniden değerlendirilir.  
**Gerekçe:** Önce gerçek kişisel faydayı kanıtla, gereksiz ikinci ürün maliyetini ve kapsam kaymasını önle.  
**Bağlantı:** [Ticari etki günlüğü](urun/TICARI_URUN_ETKI_GUNLUGU.md), [vizyon](urun/TICARI_ATOLYE_VIZYONU.md), [GEL-003](gelistirmeler/GEL-003-ticari-karsilama-pilotu.md).

## ADR-014 — 2026-11-17 — GitHub Free'de ayrı dal + PR + test; ücretli koruma şart değil
**Durum:** Kullanıcının açık bütçe kararı; ADR-012'nin teknik korumaya geçiş için ücretli gereksinimini **şimdilik erteledi**.  
**Karar:** GitHub Pro satın alınmayacak, private repo public yapılmayacak. `main.protected=false` durumunu saklamadan, her işi bağımsız dalda geliştirip CI ve gerektiğinde gerçek cihaz/kullanıcı kabulü geçtikten sonra **yalnız kontrollü PR merge** yapılacak. Ana dal için geri dönüş SHA/snapshot tutulacak.  
**Sınır:** İş akışı kuralı GitHub'ın teknik write/force push korumasının yerini tam olarak tutmaz; çalışan kaynak ve yedek güvenliğine özen gösterilir.  
**Kanıt / prosedür:** [GitHub Free'de çalışma standardı](GIT_DAL_KORUMA_VE_PR_KURALI.md).

## ADR-015 — 2026-11-18 — Ajan yeteneklerini çoğalt, ajanları kopyalama; kullanıcı onaylı beceri sürümleri
**Durum:** Kullanıcı tarafından geliştirmeye alınması açıkça istendi, ayrı dalda uygulandı; Codex incelemesi, unsigned build ve gerçek cihaz kabulü bekliyor.  
**Karar:** Mevcut Meczup/Tasarı, oda/ajan kimliği, prompt/yöntem, hafıza ve uzmanlaşma altyapısı korunur. `SKILL.md` tarzı **beceriler**, ihtiyaçta seçilen, iş akışı talimatlarıdır; varsayılan olarak açılmaz. Paketli beceriler ve esere/ajana özel kullanıcı önerisi→fark→onay→sürüm zinciri vardır. Eski görev/konuşma snapshot'u değişmez.  
**Sınır:** Beceri talimatı **çalıştırılabilir kod, ağ/araç yetkisi, para harcama, yayın veya kimlik bilgisi erişimi değildir**. Harici kaynaklar güvenilir sistem talimatı sayılamaz. Dış skill kurma/otomatik çalıştırma ayrı güvenlik denetimi ve izin gerektirir.  
**Kişisel öncelik:** `GEL-004` [taslak PR #19](https://github.com/meczupsanat/meczup-atolye/pull/19) ve 0.65-test.1 kaynak adayı; `GEL-001` P0 ve `GEL-002` kişisel rehber ayrı.  
**Birleştirme:** Kod ana dalda değil; Codex erişimi açıldığında bağımsız inceleme ve düzeltme, sonra kullanıcı kararı; teknik GitHub branch protection hâlen yok.

## ADR-018 — 2026-11-18 — Meczup serbest sohbeti emir değildir; oda/ajan hiyerarşisi
**Kullanıcı kanıtı ve kararı:** MatePad'de Meczup'la konuş alanına yazılan “merhaba” otomatik `Yeni talimat` formuna girip Gemini Tasarı ajanına görev olarak yönlendiriliyordu. Bu bir UX/mimari hatadır. **Sohbet ile talimat ayrı eylemdir**; kullanıcı dilerse seçilen cümleyi, kararlaştırılan konuyu veya doğrudan yeni talimatı düzenleyerek onaylayabilir, aksi hâlde görev açılmaz.
**Emir:** Ben → Meczup → Oda → Ajan; **geri bildirim:** Ajan → Oda → Meczup → Ben. **Doğrudan yol:** Ben → Oda/Ajan → ilgili oda/ajan teslimi → Ben; Meczup yalnız ortak iz defterinde bilgi sahibi olur, ara yürütme/ek model çağrısı yapmaz. Meczup ortak kararları, odalar eser/oda kayıtlarını, ajanlar oda kapsamında kendi yöntem ve çıktısını tutar. Mevcut odalar ve ajanlar yeniden yaratılmaz.
**Kod:** GEL-006 `feature/GEL-006-serbest-sohbet-gorev-hiyerarsi-067`, PR #23. Serbest sohbet ayrı yerel kayıt/izinli Gemini önizlemesi; açık seçili metinden düzenlenebilir talimat; olaylarda oda katmanı. Ticari tanışma/oda oluşturma (ADR-017) kişisel sürüme geri dönmez.
**Kanıt:** [186 Python testi ve JS/proje kayıt kontrolleri](https://github.com/meczupsanat/meczup-atolye/actions/runs/44309998581), [aynı kaynak SHA'sından imzasız Android APK](https://github.com/meczupsanat/meczup-atolye/actions/runs/44309989218) başarılı; kaynak `4924dd681c271b954cb0e6e4ed667f99a593a42a`. **İmzalı APK, MatePad kullanıcı kabulü ve main merge yok.**
**Birleştirme:** Codex önce PR #19 → #21 → #23 bağımsız incelemeye alır; kullanıcı açıkça onaylayana kadar `main` değiştirilmez. Mevcut kurulu 0.64 bu hatayı göstermeye devam eder; yeni kod cihazda henüz yoktur.

## ADR-017 — 2026-11-18 — Ticari tanışma/oda kurma kişisel Atölye'den kesin ayrıldı
**Kullanıcının açık düzeltmesi:** “tanışma ve buna göre odaları vs oluşturma meselesi ticari sürüm için düşündüğümüz şeyler. Burada yaptığımız kendi ürünümüz ikisini karıştırma.”

**Bağlayıcı karar:** Kişisel Meczup Atölye zaten kurulmuştur; kullanıcıyı üç soruyla yeniden tanıma, ihtiyaçtan oda taslağı oluşturma, ilk kurulum ve yeni kullanıcı onboarding'i bu sürümde **OLMAYACAK**. Bunlar yalnız `docs/urun/TICARI_ATOLYE_VIZYONU.md` ve `GEL-003` içinde geleceğe yönelik **ticari tasarımdır; ticari kodlama izni yok**.

**Kişisel Meczup'un anlamı:** Kullanıcının onaylı amaçlarını/tercihlerini ve Atölye'nin **zaten yerel olarak bildiği** eser, görev, hafıza ve kararları bir araya getiren, görev koordinasyonunu yapan çalışma yansımasıdır; ikinci ajan veya insanın kendisi gibi davranan kişilik değildir. Yanlış veya eksik kayıtlar açıkça belirtilir. Sohbetler/özel dosyalar ChatGPT'den ya da GitHub'dan kendiliğinden gelmez; yetkili ve kullanıcı onaylı aktarım gerekir.

**Düzeltme kodu:** `guide_workspace.py` ticari anket, oda önerisi ve taslak API'lerini kaldırdı. Kişisel görünüm `GET /api/rehber-durum` ile yerel `works`, `memory`, `company_jobs`, `tasks` kayıtlarını gösterir; `POST /api/meczup-kisisel-profil` yalnız kullanıcıca doğrulanan amaç, ilkeler, öncelikler ve sınırları sürümlü saklar. Harici modelde kullanımı yalnız seçili sohbet/görev **önizlemesi + açık onay** ile mümkündür. Oda/eser/izin/publishing değişmez.

**Önceki ADR-010, ADR-011, GEL-002 ve 0.66 ilk taslaklardaki kişisel tanışma/oda önerisi ifadeleri tarihsel öneridir; bu kullanıcı kararı kişisel sürüm bakımından onları geçersiz kılar.** [GEL-005](gelistirmeler/GEL-005-rehber-esin-karar-066.md). `main`e merge yok, Codex bağımsız denetimi sürüyor.

## ADR-016 — 2026-11-18 — Word eksik işler dökümü, birleşik 0.66 adayı ve kanıtlı gelişim kaydı
**Tarihsel kapsam notu, 21 Kasım incelemesi:** Aşağıdaki ilk taslaktaki kişisel oda sürümü/önerisi ifadesi ADR-017 tarafından kişisel ürün bakımından geçersiz kılınmıştır. Güncel kişisel davranış onaylı ilkeler ve mevcut eser/iş/hafıza görünümüdür. Yeni kapsam için [GEL-021 kaynak incelemesine](incelemeler/2026-11-21-kapsamli-proje-incelemesi.md) bak.
**Kullanıcı kararı:** Kendi 11 sayfalık Word analizindeki eksikleri kalıcı GitHub kaydına geçir ve uygulanabilirlerini yeni ayrı dalda geliştir. Orijinal Word dosyası depoya taşınmadı; [GEL-005 matrisi](gelistirmeler/GEL-005-ACIK_ISLER_MATRISI.md) içerikteki 8 bölümü takip eder.  
**Sürüm:** 0.64 `main` kurulu imzalı kalır. Önceki 0.65-test.1 beceri PR #19 birleşmez. `feature/GEL-005-rehber-esin-karar-066` bu dalın üzerine kurulu 0.66-test.1 **kaynak/imzasız adaydır**. Daha önce GEL-002'ye 0.65 denmiş olması tarihsel kayıt olarak görünür; birleşme kararı sonraki Codex+insan kabulünde.  
**Kodlanan sınır:** Meczup'un isteğe bağlı kişisel Rehber profili ve oda sürümü; Tasarı/Araştırmacı atomik kaynak/esin kayıtları; gelişim/karar kanıt defteri. **Hiçbir beceri yeni araç kullanma hakkı veya canlı üretim yetkisi kazanmadı.**  
**Açık işler:** 0.64 GEL-001 gerçek eser/yedek/telefon kabulü, 0.66 fiziksel cihaz, eski PR #2–#9 fark incelemesi, harici sağlayıcı/medya/OCR/ekip/finans/ticari ayrı kapsam.  
**Birleştirme:** main'e doğrudan push ve otomatik merge yok. İmzalı APK/parola/özel eser GitHub'a girmez. Codex bağımsız test/güvenlik ve sürüm kapsamı incelemesi kullanıcı onayı olmadan birleşmeye yol açmaz.

## ADR-019 — 2026-11-18 — Codex erişimi açılana kadar izole hazırlık, ardından bağımsız inceleme
**Kullanıcının kararı:** Codex 21 Kasım 2026 Cumartesi gününe kadar kullanılamıyor. O zamana kadar mümkün olan eksikler ve geliştirmeler **ayrı geliştirme dalında** kod, test ve devir kaydıyla hazırlanacak. Codex açıldığında tüm adaylar bağımsız biçimde analiz ve denetimden geçirilecek; hatalar düzeltilerek main'e birleştirme hedeflenecek.
**Güvenlik/teslim sınırı:** Bu karar sınırsız API çağrısı, para harcama, gerçek yayın, canlı işlem, uygulama imzası veya kurulu cihaz verilerinin değiştirilmesi izni değildir. Main'e doğrudan push yok; PR zinciri #19 → #21 → #23 → GEL-007. Codex sonucunu ve CI/kullanıcı kabulünü görmeden otomatik merge yok. Kullanıcı gerçek cihazla ilgili gereken kabulü yapar.
**GEL-007:** Oda kapsamına aykırı merkezî görev atamalarını ve tekrar denemede bozulan doğrudan rota kaydını onarır. Kişisel/ticari ürün sınırı ADR-017 korunur. Diğer 29 kayıt, kaynak ve dış bağımlılık durumuna göre ayrı iş kalır.

## ADR-020 — 2026-11-21 — Kişisel açık işleri tek kaynak dalında tamamla, sonra toplu doğrula

Kullanıcı dar pilotla sınırlı ilerlemek yerine ilk sürümden beri GitHub'a alınan kişisel eksik ve fikirleri ticari Atölye hariç kodlama kararını verdi. Aktif kaynak [GEL-022](gelistirmeler/GEL-022-kisisel-atolye-toplu-tamamlama.md) ve kapsam eşlemesidir. Ayrı dal/tek aday, mevcut ekip işi, sınırlı araç/yetki, kalıcı önizleme, gerçek dosya kanıtı ve tek insan teslimi kullanılır. Hesap, eser kalitesi ve cihaz kabulü taklit testle kapatılmaz. Canlı broker/ticari tanışma/hesap/ödeme kodu bu kararla açılmaz. Toplu test/cihaz kabulü öncesi main merge yok.

## ADR-021 — 2026-11-23 — Rues Orkestrası, Boyalı Kare + 2.5D Sahne Motoru ve Genel Üretim MCP’si
- **Durum:** Kabul edilmiş mimari karar; `feature/GEL-023-global-atolye-083` dalında kodlandı ve otomatik testlerle doğrulandı. Fiziksel cihaz, canlı hesap ve yaratıcı kalite kabulü ayrıca beklenir.
- **Kararı veren:** Kullanıcı + ajan ortak mimari kararı (23 Kasım 2026 esin kaynakları incelemesi: RuesCommunity Orkestrası, Cinecode, Otopilot, Hermes Agent, Agents-Radar, Suno Resmî MCP).
- **Bağlam / sorun:**
  1. Kişisel bilgisayar olmadan MatePad merkezli çalışmada pahalı video API’leri (Veo/Omni) ve ağır yerel GPU modelleri (ComfyUI/FLUX/LTX-2/Wan2.2) bütçe veya donanım açısından uygun değil.
  2. Mevcut yağlı boya karakter/mekân karelerini (Meczup silueti, oda, masa, sokak) bozmadan ve sıfır video kredisiyle hareketlendirme ihtiyacı.
  3. Ajanların uydurmadan araştırması, ucuz/orta/güçlü model katmanıyla krediyi koruması, bağımsız JSON denetçiyle kendi işini onaylamaması, trendlerden proje teklifi üretmesi ve her işten sonra onaylı uzmanlaşma biriktirmesi.
  4. Tek bir sağlayıcıya kilitlenmeden Suno Pro (resmî MCP) ve ileride Higgsfield vb. üretim platformlarını aynı standart MCP kapısından ilgili odaya/ajana bağlayabilme.
- **Karar:**
  1. `orchestra_ops.py`: 3 kademeli model yönlendirme + sınırlı Danışman (en çok 8 satır soru, 120 kelime yanıt, iş başına 2 / oturum başına 6), `E1–E3 × R1–R3` doğrulama matrisi, ücretsiz kaynaklarda %99 sert freni, bağımsız JSON denetçi (`ONAY`/`DUZELT`, dört komşu kontrolü) ve 5 satırlık özet rapor.
  2. `source_research.py` + `learning_loop.py` + `work_context.py`: *"Kaynak ne diyor / Benim yorumum"* ayrımlı dürüst araştırmacı, çoklu kaynaktan trend/proje önerisi sentezi (onay olmadan görev açmaz), iş sonrası beceri gelişim adayları (onay olmadan etkinleşmez) ve SQLite FTS5 destekli kapsamlı hafıza araması.
  3. `cinecode_studio.py`: Gerçek 16-bit PCM WAV ritim ızgarası (`beat_grid`), mevcut yağlı boya kareleri için 2.5D kamera/ışık/şiir motoru, tam üretim öncesi **2 kare ön onayı**, MatePad WebView’de oynayan deterministik `film.html`, Otopilot tarzı `.part` atomik FFmpeg MP4 (−14/−16 LUFS) ve 6 soruluk bağımsız görsel jüri.
  4. `mcp_tools.py`: OAuth PKCE (yalnız bellekte belirteç), oda/ajan kapsamı, resmî Suno MCP ve genel görsel/video MCP şablonları, açık onaylı üretim araçları ve dönen medyanın esere otomatik sürümlü dosya olarak aktarımı.
- **Sınır:** Kişisel Atölye kapsamındadır; ticari kodlama yok. Canlı Suno/Higgsfield/YouTube/MatePad kabulü ayrı tutulur.

## ADR-022 — 2026-11-23 — Canlı %99 Model Freni, Hibrit 2.5D + Flow Oynatıcı, YouTube Yaşam Döngüsü, Seri Öğrenmesi ve Android Ağ Sertleştirmesi
- **Durum:** Kabul edilmiş mimari karar; `feature/GEL-023-global-atolye-083` dalında kodlandı. Fiziksel cihaz, canlı hesaplar ve yaratıcı kalite kabulü toplu oturumda yapılır.
- **Kararı veren:** Kullanıcı (*"kalan ne varsa yap, kendi önerilerini de kodlayabilirsin"*) + ajan mimari uygulaması.
- **Karar:**
  1. `model_usage.reserve()` canlı Gemini çağrılarından hemen önce `orchestra_free_limits` %99 sert frenini aynı `BEGIN IMMEDIATE` işleminde uygular.
  2. `cinecode_studio.py` + `episode-studio.js`: Mevcut 2.5D boyalı karelerin yanına elle üretilmiş Flow MP4/WebM kliplerinin hibrit sahne olarak eklenmesi (`update_scenes` sürüm artırıp 2 kare onayını sıfırlar), MatePad içinde yalıtılmış `<iframe sandbox="allow-scripts">` anında 2.5D oynatıcı ve 6 soruluk görsel jüri formu.
  3. `youtube_extras.py` + `youtube_test.py`: Ön yüklemeli zamanlı yayın (`publishAt`), küçük resim (`<= 2 MB` JPEG/PNG) + yineleme korumalı oynatma listesi (`playlistItems`), başarısız/durmuş tek dilin yeni incelenmiş SRT ile onarımı ve kesinti/yedek sonrası ölçümün kalan dönemlerden sürdürülmesi.
  4. `growth_studio.py` + `episode_promotion.py` + `promotion_production.py`: Çapraz eser seri bağlantısı ve SHA-doğrulanmış seri öğrenmesi (`Performans Analisti` bağlamına bağlanır), çoklu platform ölçüm ve canlı olay adaptörleri (X/Instagram/YouTube Shorts), onaylı topluluk yanıt taslakları (otomatik göndermez) ve harcamasız bütçe tavanlı reklam planı (yedek dönüşünde duraklatılır).
  5. `tablet/app/src/main/res/xml/network_security_config.xml` + `AndroidManifest.xml`: Uygulama genelinde açık HTTP kaldırılıp yalnız `127.0.0.1` ve `localhost` ile sınırlandırıldı.
- **Sınır:** Yalnız kişisel Meczup Atölye; ticari kodlama yok.

## ADR-023 — 2026-11-24 — Yaşayan Hiyerarşik Atölye (`Ben ↔ Meczup ↔ Oda ↔ Ajan`), Üç Katmanlı Klasör Havuzu, Keystore Kasa ve Sesli 2.5D WebM
- **Durum:** Kabul edilmiş mimari karar; `feature/GEL-024-yasayan-atolye-084` (`0.84-test.1`) dalında uygulanıyor.
- **Kararı veren:** Kullanıcı (24 Kasım 2026 bütünsel işleyiş tanımı) + uçtan uca denetim bulguları.
- **Bağlam / sorun:**
  1. 0.65–0.83 arasında eklenen modüller (`room_files`, `job_chain`, `meczup_plans`, `personal_runtime`, `cinecode_studio`, `orchestra_ops`, `source_research`) birbirinden kopuk formlar hâlinde kaldığı için kullanıcı her adımı elle tetiklemek zorunda kalıyordu.
  2. Gemini/OpenAI/Anthropic/MCP anahtarları yalnız RAM’de tutulduğundan uygulama kapanınca sıfırlanıyor; Cinecode 2.5D tablette sessiz çalışıyor, Flow kliplerini oynatmıyor ve sesli video dosyası üretmiyordu.
- **Karar:**
  1. **Tek Hiyerarşi (`atelier_hierarchy.py`):** İş Meczup’a da verilse doğrudan Odaya/Ajana da verilse Meczup süreci denetler. Ajanlar arası devri Oda, odalar arası devri Meczup yönetir; ara odalarda bürokratik insan formu beklenmez, çıktılar `Ajan → Oda → Meczup → Ben` hattından tek onay paketine gelir; revizyon talebi aynı hattı tersten izler.
  2. **Üç Katmanlı Klasör Otomasyonu (`room_files.py`):** Tüm kaynaklar Meczup ortak havuzunda tutulur; odalar ortak havuzdan alır (`Odalar/<Oda>/Oda ortak/Kaynaklar`), ajanlar kendi klasörlerini (`Kaynaklar`, `Taslaklar`, `Teslimler`, `Yöntemler`) otomatik düzenler.
  3. **Şifreli Kalıcı Kasa (`secret_store.py`):** Android Keystore (`AES/GCM/NoPadding`) ve yerel `0o600` şifreli kasa ile model ve platform oturumları yeniden başlatmalarda korunur, yedek arşivlerine girmez.
  4. **Tablette Tam Sesli 2.5D + Flow Video (`cinecode_studio.py`, `cinecode-player.js`):** WAV sesi + ses zarfıyla (`zarf`) nefes alan amber lamba + sahne içi gerçek Flow MP4/WebM oynatma + `MediaRecorder` ile FFmpeg’siz sesli `.webm` üretimi ve saf Python MP4/WebM/MP3 süre okuma.
  5. **Sınır:** Yalnız kişisel Meczup Atölye kodlanır; gerçek para harcama, canlı yayın ve dış mesaj gönderimi her zaman açık son kullanıcı onayına tabidir.

## ADR-024 — 2026-12-01 — Yaşayan Otomasyon, Kalıcı Bağlantılar, K4 3-Katmanlı Onay ve Ev Dışından Telefon (`K1–K17`)
- **Durum:** Kabul edilmiş mimari karar; `feature/GEL-025-yasayan-otomasyon-085` (`0.85-test.1`, sürüm kodu 88) dalında uygulandı ve otomatik doğrulamadan geçiriliyor. Fiziksel MatePad + telefon ve canlı hesap kabulü tek toplu oturuma bırakılır.
- **Kararı veren:** Kullanıcı (Aşama 1 `K1–K17` kesinleşmiş kararları + Aşama 2 kod/otomasyon incelemesi onayı).
- **Bağlam / sorun:**
  1. Kullanıcı her açılışta araç, model ve platform bağlantılarını yeniden yapmak istemiyor; bir kez bağlanan her platform/model kullanıcı koparana kadar kalıcı kalmalı (`K17`).
  2. Her iç sohbette veya rutin adımda tekrarlı onay/HMAC ekranı üretkenliği kırıyor; buna karşılık bütçe aşımı, ana eser yayını, hassas/siyasi konular ve mühürlü kitap mutlaka kullanıcının onayına bağlı kalmalı (`K4`, `K13`).
  3. Meczup yalnızca eser yayınlamakla kalmayıp günlük yaşayan bir sanat/kültür karakteri olarak yorumlara ve gündeme eşlik etmeli (`K9`), şiir/şarkı eserlerinde Türkçe özgünlük korunurken sohbet serilerinde global dublaj yapılabilmeli (`K11`), tek kişi dahil `1..N` konuşmacı desteklenmeli (`K12`) ve ev dışındayken telefondan Atölye yönetilebilmeli (`K14`).
- **Karar:**
  1. **Kalıcı bağlantılar (`social_accounts.py`, `atolye.py`, `TabletActivity.java`, `BootReceiver.java`, `atolye.js`):** Varsayılan `remember=True`, 1-tık OAuth2 PKCE + `/oauth/callback`, otomatik token yenileme + Meta 60 günlük `fb_exchange_token` uzatma, çoklu sosyal hesap + oda eşlemesi (`K10`), Gemini disk katalog önbelleği, Android otomatik servis başlatma + `BootReceiver` ve telefonda HTTP yerel ağ `localStorage` kalıcılığı.
  2. **Hibrit yönetim ve 3-katmanlı K4 otonomi (`autonomy_policy.py`, `model_usage.py`, `atelier_hierarchy.py`, `workspace_tools.py`, `meczup_dialogue.py`):** Tek odalık işler doğrudan `Oda → Sen` (`meczup_cc=True`), başka odaya devirde `escalate_to_meczup` (`K1`). Katman 1 otomatik iç işler ve yalın bağlamlı doğrudan Gemini sohbeti; Katman 2 aylık/eser bütçe sınırları `model_usage.reserve()` içinde çağrı öncesi zorlanır; Katman 3 her zaman sahip onayı + Ek A tek yayın/takvim onayı + `allow_full_text_ai` gizlilik kalkanı (prompt + oda sohbeti) + Mühürlü Kitap Kalkanı (`K4`, `K13`).
  3. **0-Token Kademeli Model Seçimi, %99 Dönem Sıfırlama, Bağımsız JSON Denetçi, Sınırlı Danışman + Yerel Ollama (`K6`), Canlı Üst Durum Çubuğu ve Tablet Sadeleşmesi (`K5`, `K7`):** Meczup her zaman en güçlü canlı Gemini Pro (`gemini-3.1-pro-preview` → `gemini-3-pro-preview` → `gemini-2.5-pro`) ile çalışır; oda/ajan aşamalarının modeli `0 token` yerel kurallarla Pro/Flash/Flash-Lite olarak atanır; `%99` ücretsiz kota yeni gün/ay/saatte otomatik sıfırlanır; `auto_supervise_stage()` bağımsız JSON denetçi kaydı (`ONAY`/`DUZELT`) tutar ve 2 düzeltme turunda çözülemeyen işte sınırlı Danışman (`max 2/iş`, `≤120 kelime`) devreye girer. Canlı katalog adları hem `/api/orkestra-islem` hem arayüz ipuçlarında (`window.liveModelTiers`) kullanılır; üst başlıkta `Atölye` karşısında anlık çalışan oda, ajan, iş ve bekleyen onay sayısı görünür; kullanıcıya açık hiçbir ekranda dış esin kaynağı adları geçmez.
  4. **Tasarı Aktif Radarı, 10 Odada 1/3/5 Saatlik Alan Araştırması, Konuşarak Yönetim, Tek Tık Beceri Aktivasyonu, Yeni Eserlere Taşınan Uzmanlık ve Görev Anı Canlı Web Araştırması** *(10 odada 1/3/5 saatlik tarama geçti, bkz. ADR-029 madde 2: tek tarama)* **(`character_engine.py`, `learning_loop.py`, `agent_skills.py`, `atelier_hierarchy.py`, `community_sync.py`, `dubbing_studio.py`, `kurgu_roughcut.py`, `atolye.py`, `automation-studio.js`):** `SPECIAL_DAYS` 2026–2027 Diyanet dinî bayram/kandillerini, resmî bayramları, kültürel ve toplumsal günleri tek bir güne sabitlenmeden bütünlüklü kapsar. `research_worker` içinde **Tasarı Aktif Radarı** (`tasari_radar_cycle`, varsayılan 20 dk) sürekli geniş tarama yapıp bulduklarını **Meczup**’a iletir; Meczup gürültüyü eleyip ilgilendiren 1..3 odayı anında o konu üzerine detaylı araştırmaya (`deep_research_for_room`) çıkarır ve tüm hareketler **Radar İz Defteri**’ne (`character_radar_log`) işlenir. Tüm 10 oda ayrıca seçilebilir `1/3/5 saat` periyotlarıyla kendi alanında bağımsız tarama yapar; menü açmadan Meczup’a, Odaya veya Ajana tek cümle yazarak (`handle_research_chat_command`) yönetilebilir. Özetlemede ücretsiz/yerel model (`local_openai`/Ollama) → `%99` frenli Gemini `Flash-Lite` → 0-token yerel sentez önceliği izlenir. Onaylanan beceri gelişimleri (`decide_skill_growth`) tek tıkta aktif olur ve alan araştırma dersleriyle birlikte yeni eserlere (`active_room_skills`, `list_room_lessons`) otomatik taşınır; görev anında güncel bilgi gerektiren aşamalarda `$0` canlı web araması (`live_task_research_brief`) yapılır. Yayın adayları 4 adımlı `Uzman Oda → Meczup Süzgeci → Tasarı & Kurgu → Sosyal Medya` iziyle (`pipeline_trace`) tek onay kartına (`Bugün` + `Telefon`) bırakılır (`K9`). K11 `subtitle_only` vs `dub_and_subtitle`; K12 `1..8` konuşmacı; K14 kalıcı `phone_remote_url` + `/api/telefon-ozet`, `/api/telefon-karar`, `/api/telefon-talimat`.
- **Sınır:** Kod hedefi yalnız kişisel Meczup Atölye (`K15`); ticari kod/hesap/ödeme/SaaS eklenmedi. *Telif Takip Ajanı* (`K3`) ilerideki ayrı GEL adayı olarak yol haritasına bırakıldı.

## ADR-025 — 2026-12-03/05 — Son hal (S1–S31): her şey otomatik, gerekçeli olan elle; 0.83 deneme; kurulum öncesi düzeltmeler
**Durum:** Kabul edilmiş (kullanıcı kararları 3–5 Aralık 2026). Ayrıntı ve uygulama durumu: [SON_HAL](SON_HAL.md) 3, 6 ve 8. bölümler.
**Kararı veren:** Sahip (sohbetlerde; her madde SON_HAL'de tarihli).
**Karar (özet, yalnız S23–S31; S1–S22 SON_HAL 3. tabloda):**
- **S23 Tek karar kavramı:** eski "Karar" notları aynı erişimle kapsamlı karara taşınır (sahibin "sen karar ver" yetki devriyle eklendi, 5 Aralık'ta açıklanıp S31 ile sınırlandı). **S24 Seri bağı:** kesin eşleşmede otomatik, geri alınabilir.
- **S25 Gerçek hiyerarşi:** Meczup ilgili odaları seçer, oda ajanları seçer ve denetler, bağımsız odalar eş zamanlı, odalar arası sınırlı soru. **S26** Flow sahne isteği ve ses katmanı; müzik Suno MCP ile Atölye'de (Lyria yok). **S27** Model güncelliği kendiliğinden (canlı liste; Meczup sohbeti ücretsiz Hydrogen, iş anları 3.1 Pro).
- **S28** Sahip dokunuşu ölçümü (içerik değil sayı; S2 onayları korunan) ve haftalık otomasyon önerileri → Sonraki tur. **S29** Kabul sihirbazı: Atölye kendini sınar, sahip yalnız bağlantı ve yargı. **S30** Dış servisler: Gmail taslak + onaylı gönderim, Drive/Docs okuma, Google Takvim, Facebook Sayfası, Threads, TCMB EVDS eklendi; dağıtım ve Flow gerekçeli elle; GitHub dal/PR izni kurulumdan sonra. **S31** 0.83 verisi deneme: eserler/dosyalar/bağlantılar korunur, eski "Karar" notları taşınmaz, karne sıfırdan.
- **Kurulum öncesi düzeltmeler D1–D16** (SON_HAL 8c): yeni sürüm adı 0.86-test.1 / 89, her PR'da tam CI, yükseltme öncesi otomatik kopya, Termux imza betiği, pil muafiyeti, kaçan iş bildirimi, ses yedek yolu, göç testinin ilk açılış işleri, zamanlamaya duyarlı testlerin olay beklemesi, belge eskime denetimi, açık PR'ların sahibe listesi.
**Alternatifler ve nedenleri:** Takvimde tablodaki `calendar.events` yerine daha dar `calendar.app.created` + `calendar.events.readonly` seçildi (Atölye yalnız kendi takvimine yazar). Threads 500 karakteri aşan metni kesmez (şiir bölünmesin).
**Risk ve bedeli:** Canlı servisler (Google izin genişletme, Meta/Threads OAuth dönüş adresi, EVDS seri kodu ve adresi) ancak cihazda doğrulanır (S29 `s30-baglantilar`, S30 C).
**Etkilenen:** PR #49 (`docs/son-hal-plani-20261203`), sürüm [0.86-test.1](surumler/0.86-test.1.md).
**İlgili sonraki iş:** D13 → D1 → imza → kurulum → S29 + S17.

## ADR-026 — 2026-12-12 — Depo düzeni: tek `main`, arşiv dalları yerine etiket
**Durum:** Kabul — uygulandı (15 Aralık 2026; `arsiv/` etiketleri hariç). 15 Aralık 2026'da sahibin "Uygula" kararıyla: #49 (`9f381d0`), depo düzeni dalı (PR #52, `e85b087`) ve #50 (`40f2d2a`) merge commit ile `main`e alındı; #51 içeriği #50 üzerinden girdiği için kapatıldı. `main` = 0.86-test.2 (kod 90), 1580 Python testi geçti. Bulut oturumlarının (Duet ve Claude) GitHub izni dal silmeye, etiket açmaya ve sürüm sayfası silmeye yetmedi; sahip 15 Aralık 14:55–15:05'te GitHub arayüzünden 55 dalı (Duet'in saydığı 54 + PR #53'ün birleşmiş dalı) ve boş taslak sürüm sayfası `v0.63-test.1-pr8`'i sildi. Silmeden önce her dal doğrulandı: 46'sı `main` geçmişinde, kalanı birleşmiş/kapalı PR sayfalarında (`refs/pull/*/head`). `v0.86-test.2` etiketi ve sürüm sayfası CI'nın `surum-etiketi` işiyle açıldı. `arsiv/` etiketleri açılamadı (oturum izni); üç geri dönüş noktası `30f0257`, `2725c96`, `9bfc67e` `main` geçmişinde olduğu için kayıp yok, etiket isteğe bağlı olarak sahip tarafından açılabilir. `main`e girmemiş commit taşıyan 4 dal korunur (GEL-010'un dalı tek kopya; 12 Aralık'taki "dalla birlikte silinir" yerine güvenli tarafta kalındı, sahip ayrıca karar verebilir): `feature/GEL-008-gercek-oda-denetimi-069`, `feature/GEL-009-sohbetten-sozlu-talimata-070`, `feature/GEL-010-meczup-akilli-yonlendirme-071`, `research/atolye-esin-taramasi-20261118`.
**Kararı veren:** Sahip (12 Aralık 2026: "GitHub'ı toparla, her şeyi main'de birleştir, fazlalıklardan kurtulalım").
**Bağlam / sorun:** `main` 0.65 düzeyinde (`30f0257`) kaldı; 0.66 → 0.86-test.2 işi tek PR'da (#49, 989 commit) birikti. Depoda 57 dal (44'ü `archive/`), bir taslak sürüm sayfası ve açık PR #49 vardı. 0.86-test.2 tablete temiz kuruldu (11 Aralık) ve kabul sihirbazı sürüyor. ADR-002 ve sürüm protokolü #49'u S29 + S17 kabulünden sonra birleştirmeyi öngörüyordu.
**Karar:**
- PR #49 kabul bitmeden **merge commit** ile `main`e alınır (squash değil): 989 commit'in geçmişi `main`de kalır, CI'daki 0.64 / 0.83 geçiş testlerinin kullandığı eski commit'ler (`0ceb0d0`, `310dfd6`, `bee4ebb`) `main`den erişilebilir olur. Sonraki PR'lar için sürüm başına bir PR ve squash kuralı (Kapı 7) aynen sürer.
- `main` dışında kalıcı dal tutulmaz. Geri dönüş noktaları dal yerine **`arsiv/` etiketi** olur: `arsiv/main-0.65-son` (`30f0257`), `arsiv/main-v055` (`2725c96`), `arsiv/stable-064` (`9bfc67e`). Reddedilen GEL-008, GEL-009 ve GEL-010 işleri için etiket açılmaz (sahip, 12 Aralık: "ihtiyaç değil"); GEL-008 ve GEL-009 kapalı PR #25 ve #26 sayfalarında kalır, PR'ı olmayan GEL-010'un 4 commit'i dalla birlikte silinir.
- Commit'leri `main` geçmişinde olan `archive/…` dalları, `main`e squash ile birleşmiş eski `docs/…` ve `policy/…` dalları, `archive/` kopyası olan eski adlar ve birleşen `docs/son-hal-plani-20261203` silinir. Kapalı PR sayfaları kendi commit'lerini GitHub'da tutmaya devam eder.
- Etiketi olmayan, içi boş taslak sürüm sayfası `v0.63-test.1-pr8` silinir.
**Alternatifler ve nedenleri:** #49'u squash ile almak geçmişi tek commit'e indirir ve geçiş testlerinin eski commit'lerini `main`den koparır. Arşiv dallarını korumak dal listesini 57'de bırakır; etiket aynı noktayı daha sade korur.
**Risk ve bedeli:** `main`, cihaz kabulü bitmemiş 0.86-test.2'yi tutar (kabul düzeyi sürüm kaydında açık). Dal ve etiket silme GitHub'da geri alınamaz; silmeden önce her dalın ya `main` geçmişinde ya bir `arsiv/` etiketinde ya da birleşmiş PR'da olduğu doğrulanır.
**Etkilenen:** PR #49, `chore/depo-duzeni-20261212`, [GIT_DAL_KORUMA_VE_PR_KURALI](GIT_DAL_KORUMA_VE_PR_KURALI.md), [SURUM_VE_DEVIR_PROTOKOLU](SURUM_VE_DEVIR_PROTOKOLU.md).
**İlgili sonraki iş:** Depo yeniden Private (sahip) → S29 kabul sihirbazına devam; bulunan sorunlar `main`den açılan ayrı `fix/` PR'larıyla.

## ADR-027 — 2026-12-13 — Tek yol haritası; Eşik Bölüm 2 bağı kalktı; elle seçenekler saklanır
**Durum:** Kabul (sahip, 13 Aralık 2026, konuşarak).
**Kararı veren:** Sahip ("hepsini yapacağız"; "eşik bölüm 2 yı sen onu karıştırma"; elle seçenekler için "Bu daha mantıklı bence"; "kolay kurulum paketleri ihtiyaç ama onları dışarıda bırakmamak lazım").
**Bağlam / sorun:** 0.86-test.2 tablete temiz kurulduktan sonra (11 Aralık) hata yutan genel uyarılar, boş pencereler, yarım cümleler, alakasız kartlar ve yorucu ekran düzeni görüldü. Eski kayıtlar (Dİ-2) yeni özellikleri Eşik Bölüm 2 yayınına bağlıyordu.
**Karar:**
- Temiz kurulum incelemesi ve depoda önceden kayıtlı işler 33 maddelik tek yol haritasında birleşir: A düzeltmeler (1–13), B kapanış ve `main` (14–18), C yeni özellikler (19–29), D ileriye (30–33). Ayrıntı [2026-12-13 yol haritası](incelemeler/2026-12-13-yol-haritasi.md).
- Yol haritası Eşik Bölüm 2 yayınına bağlanmaz; Dİ-2'deki "Eşik yayınına kadar yeni özellik yok" dondurması bu iş için kalkar. Sahip Eşik sürecini bu iş bitince kendisi yürütüp sonucunu paylaşacak.
- "Elle seçenekler" silinmez; tasarım düzeltmesinde her ekranda tek küçük "elle yap" bağlantısının arkasına saklanır. Haftalık otomasyon önerisi elle yapılanları saymayı sürdürür; formların tamamen kalkması bu önerilere göre zamanla olur.
- Telefon uygulaması (M16), Telif Takip Ajanı (K3) ve tanıtım kipi sona kalır; masaüstü kolay kurulum paketleri yeni özellikler arasına girer.
- ADR-026 depo düzeni yol haritasının 16. maddesinde, düzeltmeler ve kabulden sonra uygulanır.
**Alternatifler ve nedenleri:** Elle formları tamamen kaldırmak, otomasyon önerisinin öğreneceği elle adımları ve elle yapılması gereken işleri ortadan kaldırırdı. Formları olduğu gibi bırakmak ekran kalabalığını sürdürürdü.
**Risk ve bedeli:** Tek sıra uzun; her adımda yeni APK kurulumu sahibin. "Tamam" ölçütü: o ekranda hata, boş pencere ya da yarım cümle kalmaması.
**Etkilenen:** [YOL_HARITASI](YOL_HARITASI.md), [SON_HAL](SON_HAL.md) Dİ-2, `project-state.json` `next_action`.
**İlgili sonraki iş:** İlk düzeltmeler (1–5) ayrı dalda, sahibin "evet"iyle.

## ADR-028 — 2026-12-13/14 — Yaşayan Hafıza Sarayı, Kendiliğinden Belirginleşen İş Sınıfları ve `0 Token` Yerel Bilgi / Kural Mimarisi (`Alak — Asr — İnşirah`)
*(Not: `ADR-026` [Depo düzeni] ve `ADR-027` [13 Aralık tek yol haritası] numaraları `chore/depo-duzeni-20261212` ve `PR #50` dallarında tanımlı olduğundan birleşme çakışmasını önlemek üzere bu kayıt `ADR-028` olarak numaralandırılmıştır.)*  
**Durum:** Öneri / Mimari Yön ve Uygulama Planı (`GEL-027` v2). **14 Aralık:** sahibin "yapalım"ıyla `A-Ek` (5 düzeltme) `PR #50` dalında kodlandı (yol haritası 34–38, [SON_HAL 8h](SON_HAL.md)); belgeler aynı dala birleştirildi. *(Geçti: `C-Ek` kodlandı, bkz. ADR-033–036, ADR-045, ADR-047.)* `D` kurulumdan sonraya kaldı.  
**Kararı veren:** Sahip + çoklu model mimari denetimi (13–14 Aralık 2026 oturumları).  
**Bağlam / sorun:** `PR #49` (`0.86-test.2`) ve `PR #50` (`335583e`, `1547` Python testi, `57` tarayıcı senaryosu) güçlü bir otomasyon temeline ulaşmıştır. Bununla birlikte çapraz kod denetiminde: (a) 5 somut çalışma zamanı hatasının (`TabletActivity`/`backup_archive` temiz kurulum yedek geri yükleme kilidi ve `WorkshopService` hata gizlemesi, `gece_ogrenme` SQLite yazma kilidi içinde model ağ çağrısı, `extract_pool_source_excerpts` + `source_research` kırık `pypdf` okuma köprüsü ve `500` karakter kesmesi, `character_engine.py:373` onaylı uzmanın sabit listeyle ezilmesi, `dijital_urun` `"satılabilir"` kelime tuzağı) hâlen açık olduğu; (b) `infer_dna_id` (`else: 'ses_ve_yanki'`) ve `choose_work` (tek eser / son konuşma yapışması) nedeniyle sanat serileri dışındaki yeni çalışmaların zorla `Ses ve Yankı` klip kurallarına veya önceki esere bulaşabildiği; (c) MatePad üzerinde ayrı bir GPU/yerel LLM olmadan dış model bağımlılığını azaltmak için geçici `temp_memory_fts` ve yalnız Türkçe Google News RSS yerine kalıcı bir `SQLite FTS5` yerel bilgi kasasına ve anahtarsız birincil açık veri kapılarına ihtiyaç bulunduğu tespit edilmiştir.  
**Karar (Mimari İlkeler ve Kapsam Ayrımı):**
1. **Tek Karakter Meczup ve Bilinçli Sahip Kararlarının Korunması:** Meczup'un önüne veya yanına **ikinci bir karakter eklenmez**; tek muhatap ve koordinatör bizzat **Meczup**'tur. Meczup'un sanat kimliği (`CHARACTER_BASE`, Başlangıç Hafızası 1 ve 4), kanal görsel üslubu (`METHODS`), *"pahalı model (`Pro`) yalnız Meczup'ta; odalar/ajanlar ücretsiz katman → `Flash`"* (`M2c-b`) ve kısa son okuma kararları bozulmaz.
2. **Yeni Sabit Şablonlar Yerine Yaşayan İş Sınıfları:** Farklı sektör/konular için yeni sabit şablonlar yazılmaz. Gelen iş mevcut üç yerleşik alandan (`Ses ve Yankı`, `İz ve Gölge`, `Meczup Kitabı`) birine aitse Meczup bunu tanır ve o alanın hafızasını uygular. Ait değilse konu kopuşunu algılar; `'ses_ve_yanki'` kalıbı yapıştırmadan (`'genel'` / şablonsuz) işin kendi amacı, hazır verileri ve kurallarıyla bağımsız çalışma açıp adlandırır. Zorlama erken kategori uydurulmaz; iş sınıfı ancak ortak kurallar veya ilişkili işler **belirginleştiğinde** kendi sınıf/seri (`series`) rafına yerleşir (tek dokunuşla **Geri al / Değiştir**) ve kavramları yerel `FTS5` dizinine yazılır.
3. **Kalıcı `SQLite FTS5` Yerel Veri Kaynağı, `0 Token` Açık Veri Kapıları ve Dürüst Fiziksel Sınır:** APK içine hazır milyonluk veri paketi gömülmez (`APK artışı < 0.3 MB`). Bunun yerine yüklenen PDF/DOCX parçaları, onaylı kararlar, öğrenilen yöntemler ve doğrudan Python ile **`0 token / 0 $`** çekilen birincil açık veri kapıları (`Wikipedia/Wikidata` tanım ve kategori ağacı, Google Scholar'ın açık API karşılığı olan `OpenAlex`, `Crossref`, `arXiv` ile mevcut `FRED/ECB/TCMB EVDS`) **kalıcı `SQLite FTS5`** dizininde birikir; 10 odanın tamamı işe başlarken *"önce kendi kasana bak"* kuralıyla çalışır ve genel yöntem dersleri (`YONTEM.md`) eserler arası taşınır. Fiziksel sınır dürüstçe korunur: yerel `Python + SQLite FTS5` kayıtlı veriden cevap verme, veri çekme, sınıflandırma, hesaplama, planlama ve kural denetimini (`~%70–80` operasyonel yük) `0 token` yürütür; sıfırdan özgün metin/yorum sentezi ve doğal serbest sohbet ise daraltılmış kanıt paketiyle dil modelini kullanır.
4. **Ölçülebilir `Alak — Asr — İnşirah` Yerel Kuralları (`0 Token`):** Belirsiz katsayılı formüller yerine doğrudan veritabanı alanlarına bağlı üç deterministik kural uygulanır: **`Alak`** (kaynak bağlantısı/yerel belge dayanağı olmayan iddiaya `"doğrulanmalı"` etiketi ve birincil kaynak önceliği), **`Asr`** (kalıcı `FTS5`, zamana duyarlı kartlarda `fresh_until` son geçerlilik tarihi ve `PR #50` madde 25 çağrı tavanıyla uyumlu sahip ücretsiz kota rezervi), **`İnşirah`** (açık yarım iş eşiğinde bitirme önceliği ve `M2c` ile tekrarlı kontrollerin `0 token` yerel adıma mezuniyeti).
5. **Yol Haritasına Göre Üç Dilimli Uygulama (`A-Ek` → `C-Ek` → `D`):** 5 kesin çalışma zamanı hatası `A-Ek` olarak hemen kurulum öncesi (`WakeLock` ise 12. madde cihaz gözlemine); yaşayan iş sınıfları, kalıcı `FTS5`, 10 odada yerel öncelik, açık veri kapıları ve ölçülebilir `Alak/Asr/İnşirah` kuralları `C-Ek` orta boy paketi olarak; yüksek riskli `328` tablo / `4` iş motoru birleştirmesi, `atolye.py` bölünmesi ve (`exec` kum havuzu güvenlik riski nedeniyle reddedilerek) yalnız `ast` tabanlı güvenli aritmetik/maliyet hesaplayıcısı ise **`D` (İleriye)** bölümüne ayrılmıştır.
**Alternatifler ve nedenleri:** (a) Yeni konular için ayrı sabit şablonlar kurmak — Atölye'yi dar kalıplara hapsedeceği için reddedildi. (b) APK'ya hazır milyonluk veri paketi gömmek veya yerel LLM şart koşmak — boyut ve tablet donanım sınırı nedeniyle reddedildi. (c) Chaquopy içinde genel Python `exec()` kum havuzu — yalıtım ve güvenlik riski nedeniyle reddedildi (`ast` ifade hesaplayıcısı tercih edildi). (d) Kurulum öncesi `328` tabloyu birleştirmek — canlı veri göçü riski nedeniyle `D` bölümüne ertelendi.  
**Risk ve bedeli:** `PR #50` ile tek kurulum kuralı korunur; `Dİ-2` Eşik Bölüm 2 dondurma bağı (`ADR-027` ile kaldırıldığı için) taşınmaz.  
**Etkilenen GEL, PR, sürüm ve test:** [GEL-027](gelistirmeler/GEL-027-hafiza-sarayi-ve-evrensel-irade-mimarisi.md), [Kuruluş Felsefesi §9](KURULUS_FELSEFESI.md), [Ticari Etki Günlüğü](urun/TICARI_URUN_ETKI_GUNLUGU.md), [Taslak PR #51](https://github.com/meczupsanat/meczup-atolye/pull/51). Belgenin kendisi üretim kodunu değiştirmez; `A-Ek` kodu yol haritası 34–38 commit'lerindedir.  
**İlgili sonraki iş:** Çoklu dil modeli incelemesi tamamlandıktan sonra sahibin onayıyla `PR #50` dalı üzerinde önce `A-Ek` (5 çalışma zamanı düzeltmesi), ardından `C-Ek` paketinin sıfır regresyonla kodlanması.

## ADR-029 — 2026-12-16 — Kurulum öncesi inceleme kararları: tek tarama, şablonsuz teslim, model ve bütçe, tek sanal portföy, her platform kendi diliyle
**Durum:** Kabul (sahip, 15–16 Aralık 2026, konuşarak). 22 Aralık'ta 0.87-test.1 olarak kodlandı; denemede kalan yerleri ADR-030 ve [22 Aralık incelemesi](incelemeler/2026-12-22-butun-ve-eksikler.md) sayar.
**Kararı veren:** Sahip. Dayanak: [15 Aralık incelemesi](incelemeler/2026-12-15-kurulum-oncesi-inceleme.md) ve sonundaki yedi sorunun cevabı.
**Bağlam / sorun:** 0.86-test.2 temiz kurulduktan sonraki incelemede iş akışı, tarama, bütçe ve yayın yollarında birbiriyle çelişen davranışlar görüldü. Kararlar yalnız sohbetlerde ve commit mesajlarında kalmıştı.
**Karar:**
1. **Her şey bitmeden kurulum yok.** Düzeltme listesi L1–L21 ve L23 kurulumdan önce; kod bakımı (L22) ve önerilerin kendiliğinden kodlatılması (S30-9) sonra.
2. **Tek tarama.** Odalar sürekli taramaz. Taramayı Tasarı Odası · Araştırmacı üstlenir; hem açık işlere hem genel gündeme bakar. Meczup bulguyu bir kez süzer; ilgili oda bir kez derinleştirir. Bulgu işe, paylaşıma, Atölye'nin gelişimine ya da ajan becerisine gider. *(ADR-024 madde 4'teki "10 odada 1/3/5 saatlik tarama" geçti.)*
3. **Model yokken şablon teslim yok.** İş bekler, modele ulaşınca kendisi sürer. Modelsiz kalan denetim, arama ve hesaptır; teslim yazmak değildir. *(GEL-026-A4 ve GEL-027'deki "tekrarlı iş modelsiz şablona insin" okuması geçti.)*
4. **Şablon değil refleks.** Her yeni davranış üç parçayla kurulur: başlangıç davranışı, sonucu ölçme, ölçülen sonuçla kendini ayarlama.
5. **Model ve bütçe.** Meczup'un iş anları Pro. Serbest sohbet ücretsiz modelde; ücretsiz kota bitince Meczup'un payından ücretliye geçer. Odalar ücretsiz; kota bitince aylık bütçenin %80'ine kadar uygun fiyatlı model. Bütçe bitince Meczup sorar. Eser başı sınır kalktı, yalnız aylık sınır var. *(ADR-024 madde 2'deki eser başı bütçe sınırı ve "Pro'ya kendiliğinden çıkma" geçti.)*
6. **Her platform kendi diliyle.** Varsayılan bütün platformlar, her birinin kendi yapısında; uymayan ya da konunun konuşulmadığı platform atlanır. Aynı metin kopyalanmaz. *(24 Aralık, ADR-041: Meczup'un kendi paylaşımında yeri Meczup seçer; bu madde sahibin "paylaş" dediği iş içindir.)* *(5 Aralık'taki "X'in metni Threads'e, Instagram'ınki Facebook'a aynen gider" geçti; S30.)*
7. **Tek sanal portföy.** Esere bağlı değil. Meczup'un önerisi kendiliğinden sanal işleme döner; getirisi "al ve tut" ile ve hiç işlem yapmamakla kıyaslanır. Gerçek para ve emir yok.
8. **Güncelleme.** İmza parolası cihaz kasasında, "Güncelle" tek dokunuş.
9. **Kalan ücretsiz kota** araştırmaya verilir; saatini ve sahibe ayrılan payı Atölye ölçerek ayarlar.
**Alternatifler ve nedenleri:** Platform gündemi ayarını ve motor birleştirmesini de kurulumdan önce bitirmek, gerçek kullanım olmadan tahmine dayanacağı için reddedildi.
**Risk ve bedeli:** Tek büyük PR (#56). Gerçek hesap, gerçek ağ ve cihaz gerektiren yollar taklitle sınandı.
**Etkilenen GEL, PR, sürüm ve test:** GEL-025, GEL-026, GEL-027; PR #56; [0.87-test.1](surumler/0.87-test.1.md).
**İlgili sonraki iş:** ADR-030.

## ADR-030 — 2026-12-22 — Atölye'nin bütünü: önce kotasız yol, modelsiz de cevap veren Meczup, kendi defteri olan ajanlar, tek ortak havuz; "Tamam"ın şartı
**Durum:** Kabul (sahip, 22 Aralık 2026, konuşarak). **Büyük kısmı henüz kodda yok**; eksikler ve sıra [22 Aralık incelemesinde](incelemeler/2026-12-22-butun-ve-eksikler.md). Sahip sırayı 23 Aralık'ta onayladı.
**Kararı veren:** Sahip.
**Bağlam / sorun:** 0.87-test.1 bitince bütün belgeler ve kod birlikte okundu, sohbetten iş verilerek denendi. Testler geçtiği hâlde sahibin tarif ettiği birçok davranışın çalışmadığı görüldü: parça kodda var, işe bağlı değil.
**Karar:**
1. **Önce kotasız dene.** Sanat dışı işte (gündem paylaşımı, kart, kapak) önce kendi kaydı, açık kaynak ve kendi aracı; model gerçekten gerekince. Sanat işleri kendi süreciyle yürür; açık arşiv görseli girmez.
2. **Model yokken de Meczup cevap verir.** Sırasıyla kendi kayıtları, rakamlar, bilgi kasası, açık kaynak; bulamazsa "bilmiyorum" der ve kota açılınca döner.
3. **Odayı oda yapan model değildir.** Oda ve ajan kendi verisi, aracı ve öğrendikleriyle vardır. Ölçü: modeli çekince o odadan geriye ne kalıyor?
4. **Her ajan kendi defterini tutar.** İhtiyaçta sıra: kendi aracı ve verisi → defteri → ücretsiz yollar → ücretli yollar. "Ajanda" takvim değil, ajanın not defteridir.
5. **Tek ortak havuz.** Havuzun içinde her odanın, odanın içinde her ajanın klasörü ve defteri. Asıl dosya tek nüsha. *(ADR-023'ün aslı; 23 Aralık'ta kodlandı, ADR-032.)*
6. **Ajan birleştirme.** İşi başkasıyla örtüşen ve kendine ait aracı olmayan altı ajan başka ajanlara katılır (36 → 30); kayıt silinmez, taşınır. *(24 Aralık'ta kodlandı, ADR-037.)*
7. **Harita ana ekran.** Oda haritası ekranda her zaman en büyük yeri kaplar; Meczup sohbeti açılıp taşınan penceredir. *(GEL-023-08'deki altta sabit sohbet alanı geçti.)*
8. *(24 Aralık'ta kodlandı: kabul ADR-040, Threads ve Facebook ADR-039.)* **Çelişkilerde geçerli okuma:** kabul Eşik Bölüm 2'ye bağlanmaz, küçük ve gerçek başka bir işle yapılır (S17 geçti). Yarım iş birikince yeni **öneri** durur, gündem izleme ve paylaşım sürer. İlkelerin ahlakı Meczup'a geçer, dinî söz kamuya kendiliğinden taşınmaz. Threads ve Facebook kendi metnini alır.
9. **"Tamam"ın şartı.** Deneme sahibin yaptığı gibi, sohbetten iş vererek kurulur; önce **kaldığı**, sonra **geçtiği** görülür ve çıktısı sahibe gösterilir. Parçanın var olması ya da yalnız kendi testinin geçmesi "Tamam" sayılmaz. Açık not saklanmaz.
**Alternatifler ve nedenleri:** Hemen kurup eksikleri sonra kapatmak reddedildi: istenmeyen yazının dışarı çıkabildiği yollar var.
**Risk ve bedeli:** Kurulum ertelendi. SON_HAL'deki eski "Tamam" satırlarının bir kısmı geri alındı (D5).
**Etkilenen GEL, PR, sürüm ve test:** GEL-006, GEL-023, GEL-024, GEL-026, GEL-027; PR #56; bir sonraki aday 0.87-test.2.
**İlgili sonraki iş:** A16 ve A15 → A14, A1–A13, C6 → B13 ve havuz → kalanlar → 0.87-test.2, kurulum, S29 kabulü.

## ADR-031 — 2026-12-23 — Meczup'un anlaması: önce hangi iş, sonra ne isteniyor; emin değilse sorar ve öğrenir
**Durum:** Kabul (sahip, 23 Aralık 2026). 1a (hangi iş, hangi eser), 1b (ne isteniyor) ve 1c (kapılar) kodda; durum [incelemenin](incelemeler/2026-12-22-butun-ve-eksikler.md) satırlarında.
**Kararı veren:** Sahip.
**Bağlam / sorun:** Aynı karar dört yerde, cümlede geçen kelimeye bakılarak veriliyordu; birden çok iş beklerken adı söylenene değil en son gelene işlem yapılıyordu.
**Karar:**
1. **Hangi iş, hangi eser?** Tek yer cevaplar (`anlama.py`, 0 token): söz, kayıtlı adlarla karşılaştırılır; adın parçası yeter, süre sınırı yok. "Yazısını" var olanı, "bir yazı" yeni işi anlatır. Ad yoksa ve birden çok iş bekliyorsa Meczup sorar.
2. **Ne isteniyor?** Yanlış anlamanın bedeli büyüdükçe daha kesin söz gerekir: göstermek hemen; düzeltme, teşekkür ve silme söz o işe söylenmişse; dışarı çıkan yazı yalnız açık emir ve belli bir işle. Kural emin olamazsa zaten yapılan sohbet çağrısında modele sorulur; model tek başına paylaşamaz, silemez, onaylayamaz.
3. **Şablon değil başlangıç refleksi (ADR-029, madde 4).** Sorunun cevabı ve "onu demedim" deftere yazılır, aynı söz bir daha sorulmaz; kaç kez sorduğu ve yanıldığı sayılır.
4. **Cevapta işin adı hep geçer.**
5. **Öğrenmenin gevşetemeyeceği yer:** dışarı çıkan yazı, dinî hüküm, kitap. Yalnız sahibin "güveniyorum"u, S2 kuralının izin verdiği kadar.
**1b nasıl kuruldu (23 Aralık 2026):**
- Kural cümlenin kuruluşuna bakar: yüklemin kipi (emir, dilek, haber) ve sözün neye söylendiği (elindeki işe mi, başka bir şeye mi). Üç cevabı vardır: evet, hayır, emin değilim.
- Emin değilse sohbet istemine tek kural eklenir, model gizli satırla ne istendiğini söyler. Sonucu eylem değil sorudur; Meczup sahibe sorar.
- Atölye'nin kayıt işleri ("bu sonucu işe bağla", "son kararı değiştir") yeni iş açmaz; M17'nin yolunda kalır.
- Öğrenilen: "evet" denen yeni fiil bir daha sorulmaz; "hayır" ya da "onu demedim" denen söz iş sayılmaz. Paylaşma ve silme öğrenilmez. Açık emir öğrenmeyle yutulmaz, sorulur.
- Araya başka sohbet girdiyse yalın "teşekkürler" bekleyen işi kapatmaz.
**1c nasıl kuruldu (23 Aralık 2026):**
- **Kitap (`kitap_metni.py`):** tek soru, "bu yazıda kitabın metni var mı?". Kitabın kayıtlı metni ve sahibin yüklediği dosyalar dört kelimelik parçalarla aranır; eserin adı koruma sayılmaz. Aynı soru modele giden her istemde, kamuya çıkan her yazıda ve sohbete yapıştırılan şiirde sorulur. Eserin işi ücretli ya da yerel modeli bekler ve nedenini doğru söyler; sohbet sürer, yalnız dizeler istemden çıkar.
- Metnin kitaptan olup olmadığı bilinmiyorsa Meczup sorar, cevaba kadar metin korunur. "Hayır" yalnız sorulan metni açar; kitapta bulunan metni hiçbir cevap açmaz.
- **Dinî hüküm (`trust_system`):** iki kilit. Kural cümlenin kuruluşuna bakar (dinî konu ile hüküm kipi). Güvenle kendiliğinden gidecek yazıya ayrıca bir model bakar; açıkça "yok" demedikçe yazı sahibe gelir. Model yalnız durdurabilir.
- **Karar ve kayıt:** eser tanıma `anlama.adiyla`'da; `sohbet_eylem` ve `paylasim` oraya sorar. Sahibin söylediği ad, modelin yazdığından önce gelir. Ad iki esere uyuyorsa, öyle bir eser yoksa ya da ödeme kaydının konuşulan eserle ilgisi belli değilse sorulur.
**Alternatifler ve nedenleri:** Kelime listelerini uzatmak reddedildi: her yeni cümle yeni istisna istiyordu.
**Risk ve bedeli:** Ad iki işe uyunca bir soru artar; defter doldukça azalmalı. Gerçek modelle ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** M26, L6, L9, L10, L21, S12; PR #56; `test_a14_hangi_is.py`, `test_a12_ertesi_gun.py`, `test_a7_sonucun_metni.py`, `test_a1_ne_isteniyor.py`, `test_a13_emir.py`, `test_a5_yeni_konu.py`, `test_a4_arastirma.py`, `test_a6_parola.py`, `test_a9_kitap_korumasi.py`, `test_a8_dini_hukum.py`, `test_a10_dogru_eser.py`.
**İlgili sonraki iş:** 2. adım (B13 ile başlar).

## ADR-032 — 2026-12-23 — Defterler: kim yazar, kim okur, ders ne zaman yükselir; dosya tek nüsha
**Durum:** Kabul (sahip, 23 Aralık 2026); kodda (C12, C4).
**Kararı veren:** Sahip. 2. kuralı kendisi düzeltti: işi dağıtan Meczup'tur, ajan onun defterini açmaz.
**Bağlam / sorun:** ADR-030 her ajana defter ve tek ortak havuz istiyordu. Kodda defteri program yazıyor, kimse okumuyordu; tek düzeltmenin dersi o eserde kalıyordu; bir dosyanın yedi kopyası oluyordu.
**Karar:**
1. **Yazma.** Düzeltmenin dersi, o işte çalışan ajanların defterine düşer. Odanın defterini oda, ortak defteri Meczup yazar. Sahip hepsini söyleyerek görür, değiştirir, sildirir ("Yazar'ın defterinde ne var?").
2. **Okuma.** Ajan kendi defterini, odasınınkini ve eserin dosyalarını okur. Meczup'un defterini açamaz: Meczup işle ilgili ortak kuralı işin yanına kendisi koyar. Başka odanın bilgisi de Meczup üzerinden gelir. Kitabın metni hiçbir deftere yazılmaz.
3. **Ders.** Tek düzeltme başka eserlerdeki benzer işte de uygulanır, ayrıca sorulmaz. O eserin içeriği (ad, tutar, tarih, konu) ve "yalnız bunda" denen eserde kalır. Aynı ders aynı odada iki ayrı ajana verilirse odanın, iki ayrı odada verilirse ya da "hep böyle" denirse Meczup'un defterine geçer. Tersi söylenirse son söz geçerlidir. "Onu demedim" dersi de siler.
4. **Dosya tek nüsha.** Asıl dosya `eser-dosyalari` içindedir; `Meczup Havuzu/Eserler` ve `Meczup Havuzu/Odalar` ona bağlantıdır. Açılışta yalnız eksik bağlantı kurulur. Eski kopyalar, asılları yerindeyse kalkar.
**Nasıl kuruldu:** `defterler.py` (0 token); kayıt veritabanında, bu yüzden gece yedeğinde. `DEFTER.md` onun okunur hâli. "Üç benzer düzeltmeden kalıcı kural, sahibin onayıyla" yolu aynen sürer.
**Ek (adı eksik söylenen eser):** "Bir … için" sözü, sahibin ad verdiği bir eserin adının bütün bir parçasıysa o eserdir; yalnız birkaç sözüyse Meczup sorar. "Kitabım" tek kitabı gösterir.
**Alternatifler ve nedenleri:** Ajanın Meczup'un defterini okuması reddedildi: sahibin özel sözleri ücretsiz modele gider, ilgisiz notlar dikkati dağıtır.
**Risk ve bedeli:** Dersin taşınıp taşınmayacağına cümlenin kuruluşuyla karar verilir; yanlış taşınan dersi ajan "bu işe uymuyor" diye bırakabilir, sahip tek sözle siler. Gerçek modelle ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** ADR-023, ADR-030, GEL-026-B5; PR #56; `test_c12_defterler.py`.
**İlgili sonraki iş:** ADR-033.

## ADR-033 — 2026-12-23 — Oda işe kendi kaydıyla başlar; aynı iş, aynı soru ve bilinen plan için model harcanmaz
**Durum:** Kodda (B10, B11, B12, B8'in kuralı). Yeni karar değil: ADR-030'un 1., 3. ve 4. maddelerinin kuruluşu.
**Kararı veren:** İlke sahibin (ADR-030). Aşağıda "Atölye'nin başlangıç davranışı" denenler Claude'un seçimidir; sahip tek sözle değiştirebilir.
**Bağlam / sorun:** Altı odada veriye işaret konup iş verildi, altısı da görmedi. Model kapalıyken on işten sonuç çıkmadı. Aynı iş iki kez verilince baştan yapılıyordu. Öğrenilen plan hiç çalışmıyordu: kod düzeltilmemiş işi tur 0 diye arıyor, işler tur 1 ile açılıyordu.
**Karar:**
1. **Odanın verisi (`oda_verisi.py`, 0 token).** Ajanın isteminde odasının kaydı durur; kayıt yoksa "veri yok" yazar, rakam uydurulmaz. Meczup sohbeti gider, tahsilat, izlenme gibi bir şey sorulunca o odanın kaydını, hangi odadan geldiğiyle görür; sorulmadıkça mali kayıt gitmez.
2. **Model yokken.** İşin odaları elindekini (kendi kaydı, kütüphane, bilgi kasası ve açık kaynak, defterdeki ders) iş verilen sohbete bir kez getirir. Bu sonuç sayılmaz; iş bekler, anahtar bağlanınca kendisi biter. Ücretsiz kota doluysa ilk 10 dakika sessiz kalınır, ikinci denemede de kapalıysa getirilir.
3. **Önce kendi aracın.** Kaydı istemekten ibaret söz ("bekleyen tahsilatları listele") modele gitmez, cevap o an kayıttan gelir. Yorum, yazı, plan isteyen ya da kaydın tanımadığı bir söz taşıyan iş modelindir.
4. **Aynı iş.** Meczup eldeki sonucu gösterir, yenisini isteyip istemediğini sorar. Verisi değişen işte (bu ayın gideri, fiyat, gündem) eldeki yalnız aynı gün geçerlidir.
5. **Aynı soru.** Bilgi ya da görüş sorusuna verilen cevap 30 gün saklanır ve modelsiz tekrarlanır; "yeniden düşün" denince model çağrılır. Zamana, kayda, bir esere ya da kişiye bağlı soru her seferinde yeniden cevaplanır. "Bekleyen işim var mı?" kayıttan söylenir.
6. **Öğrenilen plan.** Konusu ayrı, türü aynı üç iş aynı planla düzeltmesiz onaylandıysa plan sorulmaz. Konu başka bir odayı ilgilendiriyorsa ya da talimat çok daha ayrıntılıysa yine Meczup planlar. Düzeltilen, silinen ya da geri alınan iş seriyi bozar. Serinin ve sanat eserinin planı yalnız kendi serisinden öğrenilir.
**Gizlilik:** Odanın kaydı ücretsiz modele de gider. E-posta adresi yerine kurumun alan adı gider; gelen postanın içeriği gitmez (gönderenin adı, konu, tarih). Kitabın dizesi hiçbir satırda çıkmaz. Paylaşma, dinî hüküm ve kitap kapıları değişmedi.
**Ek:** "göster" denen işe hemen ardından söylenen "düzelt" ve "paylaş" ona gider, bekleyen başka işe değil. Meczup'un açık sorusu (gönderinin bağlantısı) yeni iş emrini yutmaz.
**Alternatifler ve nedenleri:** Bütün odaların özetini her sohbete koymak reddedildi: mali kayıt gereksiz yere modele taşınırdı.
**Risk ve bedeli:** Kayıt sorusu kelimeden ve kayıtta geçen adlardan tanınır; tanınmazsa Meczup veriyi görmeden cevaplar. İstem birkaç kilobayt uzar. Gerçek model, gerçek hesap ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** M2c, GEL-027, S10; PR #56; `test_b10_oda_verisi.py`, `test_b11_tekrar.py`, `test_b12_ogrenilen_plan.py`, `test_b8_once_kendi_araci.py`.
**İlgili sonraki iş:** ADR-034.

## ADR-034 — 2026-12-24 — Meczup'un hafızası sohbette; model yokken ve kota doluyken cevap, "bakıp döneceğim" ve dönüş
**Durum:** Kodda (B5, B9). Yeni karar değil: ADR-030'un 2. maddesinin ve GEL-027 4.4'ün kuruluşu.
**Kararı veren:** İlke sahibin (ADR-030). Süreler, sınırlar ve cümleler Atölye'nin başlangıç davranışıdır; sahip tek sözle değiştirebilir.
**Bağlam / sorun:** Sohbete yalnız son altı tur gidiyordu; sekiz mesaj önce söylenen ad istemde yoktu. Bilgi kasasına yalnız iş başlarken bakılıyordu. Model yokken her mesaja aynı kalıp cümle geliyor, kota dolunca cevap yerine hata çıkıyordu.
**Karar:**
1. **Eski konuşmalar (`hatirlama.py`, 0 token).** Sohbet istemine son altı turun yanında, ondan önceki turların kısa hâli ve bu sözle ilgili eski turlar tarihiyle girer. Selama girmez.
2. **Kasa sohbette.** Söze uyan en çok dört parça kaynağıyla girer. Sahip eserlerini sohbete dahil etmediyse yalnız herkese açık kaynaklar.
3. **Model yokken cevap (`modelsiz.py`, 0 token).** Sıra: gün ve saat, işler, eserler, kararlar, odaların kaydı → rakam, tarihiyle → sahibin eski sözü (tırnak içinde, günüyle) ve aynı soruya önceki cevap → kasadaki cümle, kaynağıyla → Vikipedi (bulunan kasaya yazılır).
4. **Uydurmaz.** Sorunun konu kelimelerinin hepsi aynı cümlede geçmeli; "kaç" rakam, "ne zaman" tarih, "neden" sebep bildiren cümle ister. Yarım tutan bilgi söylenmez. Atölye'nin kendi yazdığı metin kaynak sayılmaz.
5. **"Bakıp döneceğim."** Bulunamayan soru ve istenen yorum saklanır; modele ulaşılınca Meczup aynı sohbette bir kez cevabıyla döner. 1, 5, 10, 20, 30 dakika, sonra saatte bir bakar; sahibin mesajına model cevap verince ya da anahtar bağlanınca hemen. "Boş ver" denirse bırakır. En çok on soru, yedi gün.
6. **Kota dolunca** aynı yol. Yalnız işlenmediği kesin nedenlerde (429, 5xx, bütçe, ağ yok); zaman aşımı ve anahtar hatası eskisi gibi hatadır.
7. **Emin olunamayan iş** ("slogan bul", "yazar mısın") model yokken de sorulur.
**Gizlilik ve kapılar:** Korunan eserin metni ve kitabın dizeleri aranmaz, gösterilmez, dışarı sorulmaz. Dinî hüküm kuran cümle kasadan aktarılmaz. Vikipedi'ye yalnız genel bilgi sorusunun en çok dört kelimesi gider; kişiye, kayda, esere bağlı soru gitmez. Dönüşte gelen gizli iş ve kayıt satırı uygulanmaz. Her gönderimi önizleyen sahibin sorusu kendiliğinden modele gitmez. Paylaşma değişmedi.
**Alternatifler ve nedenleri:** Cevabı bilinmeyen soruda "en yakın" bilgiyi söylemek reddedildi: denemede yanlış kişinin adını söyledi.
**Risk ve bedeli:** Arama kelimeyledir; eş anlamlı söz ("yaşıyor" / "oturuyor") ve akıl yürütme isteyen soru modele kalır. Sahibin yüklediği dosyadan söze uyan parça sohbette de ücretsiz modele gidebilir. İstem en çok 12 kilobayt uzar. Model yokken söylenen doğal karar ("dublaj olmasın") kayda geçmez; konuşmada durur *(24 Aralık: model açılınca sorulur, ADR-035; eş anlam ve iki kaydı birleştirme, ADR-036)*. Gerçek model, gerçek Vikipedi ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** GEL-027, ADR-030, ADR-033; PR #56; `test_b5_hafiza_sohbette.py`, `test_b9_modelsiz_cevap.py`.
**İlgili sonraki iş:** ADR-035.

## ADR-035 — 2026-12-24 — Dört ilke kodda: yarım iş, sahibin kota payı, kaynak sırası, hatayı söylemek; modelsiz söylenen karar sorulur
**Durum:** Kodda (B1, B2, B3, B4 ve ADR-034'ün eki). İlkeler ADR-030 ve GEL-027 §5'te; bu kayıt kuruluşlarını anlatır.
**Kararı veren:** İlkeler ve "modelsizken söylenen kararı sorsun" sahibin. Eşikler, oranlar ve cümleler Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** Araştırmacı on beş iş beklerken de yeni iş öneriyordu. Ücretsiz kotada tek sayaç vardı; arka plan sahibin son çağrısını da harcayabiliyordu. Kasa kaynağın türüne değil kelime sayısına bakıyordu. Sohbette itiraz kuralı yoktu; birbirinin tersi iki karar sessizce yan yana duruyordu. Model yokken söylenen "dublaj olmasın" kaybolup gidiyordu.
**Karar:**
1. **Yarım iş (İnşirah, `owner_waiting`).** Süren, duran, plan bekleyen, sahibin cevabını bekleyen iş ile cevaplanmamış öneri yarım sayılır. Beş ve üstünde Atölye kendiliğinden iş önermez (gündem, kanal ve yorum taraması); tutulan öneri kaybolmaz, masa boşalınca gelir. Meczup bekleyenleri adıyla hatırlatır: günde en çok bir kez, sahip önceki hatırlatmadan sonra yazmadıysa hiç. Gündem izleme, paylaşım, son tarihi olan çağrıların kaydı ve sahibin verdiği iş sürer.
2. **Sahibin payı (Asr, `kota_saati`, `model_usage`).** Üç arka plan işçisinin (tarama, raporlama ve yorum, gece) ücretsiz çağrısı sahibin payına giremez; hata sayılmaz, sırasını bekler. Sohbet, sahibin verdiği iş, "bakıp döneceğim" dönüşü ve günde tek çağrılık finans raporu sahibindir. Başlangıçta kotanın yarısı; üç gün ölçülünce son dört haftada günün kalanında en çok harcadığının biraz fazlası, en az dörtte biri. Kullanılmayan pay yenilenmeden önceki son saatlerde araştırmaya kalır. Sınırdan (429) dönen modelden arka plan bir saat çekilir; modelin gerçek günlük sınırı bundan öğrenilir.
3. **Kaynak sırası (Alak, `bilgi_kasasi.derece`).** Konuya yakın kaynaklar arasında önce resmî, akademik ve sahibin kendi dosyası, sonra ansiklopedi, sonra haber ve web sayfası. Derece kaynağın türünden ve adresinden okunur. Konuya uzak kaynak derecesiyle, süresi geçmiş kaynak resmîliğiyle öne geçmez. Aynı sıra odaların işinde, sohbette ve modelsiz cevapta geçerlidir; istemde sahibin kararı hepsinin önündedir ve çelişki söylenir.
4. **Hatayı söylemek (Asr, `meczup_self.DURUSTLUK`).** Meczup ve oda sohbetinin isteminde ortak kural: yanlışı, riski ve kayıtla çelişkiyi önce söyle, nedenini yaz, kararı sahibe bırak; övgüyle başlama; küçük düşürme. Adı geçen eserin kararları artık isteme girer. Karar kaydedilirken tersi varsa Meczup modelsiz de söyler: konusu tıpatıp aynıysa son söz geçerlidir ve eskisi "geri al" ile döner; bir kısmı çelişiyorsa ikisi de durur.
5. **Modelsiz söylenen karar.** Karar gibi duran söz saklanır; model açılınca karar olup olmadığına model bakar, kararsa Meczup "karar olarak ekleyeyim mi?" diye sorar. Onaysız kaydedilmez, aynı anda bir tane sorulur. Günlük söz modele gitmez.
**Gizlilik ve kapılar:** Kitap, dinî hüküm ve paylaşma kapıları değişmedi. Sahibin çağrılarının yalnız sayısı tutulur, içeriği tutulmaz.
**Alternatifler ve nedenleri:** Sabit bir pay reddedildi: gece konuşan sahibin payını gündüz taraması yiyordu (ölçüldü). Benzer her kararı eskisinin yerine koymak reddedildi: denemede "vokal bağırmasın", "kadın vokal olsun"u kaldırıyordu.
**Risk ve bedeli:** Yarım iş birikirken öneri gecikir. Çelişki yalnız tersi, ölçüsü ya da yönü değişen kararda modelsiz görülür ("beyaz olsun" / "sarı olsun" modele kalır). Ölçüm yokken ilk üç günde arka plan daha az çalışır. Gerçek modelin itiraz kuralına ne kadar uyduğu, gerçek kota sınırları ve cihaz denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** GEL-027 §5, ADR-030, ADR-034; PR #56; `test_b1_yarim_is.py`, `test_b2_sahibin_payi.py`, `test_b3_kaynak_sirasi.py`, `test_b4_hatayi_soyler.py`, `test_b9_soylenen_karar.py`.
**İlgili sonraki iş:** ADR-036.

## ADR-036 — 2026-12-24 — Modelsiz hüküm ve çıkarım; kararın yeri: eser, seri, her yer; sonradan sorulan karar Onay'da; söyleyerek geri alma tamam
**Durum:** Kodda (B9'un kalanı, C14, C15; ADR-032'nin 3. kuralı sohbette). Yeni karar değil: GEL-027 §4.2 ve §4.4'ün, ADR-032'nin ve 5 Aralık'ın "cevap bekleyen her şey Onay'a da gelsin" kararının kuruluşu.
**Kararı veren:** İlkeler sahibin. Eşikler, kelime listeleri ve cümleler Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** Model yokken "bu ay geçen aydan çok mu harcadık?" sorusuna yalnız bu ayın rakamı geliyordu; "yaşıyor" ile "oturuyor" ayrı sayılıyor, iki kayıtlı bilgi birleşmiyordu; modelin verdiği cevap yalnız aynı soruda işe yarıyordu. "Kıyı serisinde…" denen karar seriye, "her yazıda…" denen karar ortak deftere yazılamıyordu. Sonradan sorulan karar yalnız sohbetteydi. Esin kaynağı, hata kaydı ve referans söyleyerek geri alınamıyordu.
**Karar:**
1. **Karşılaştırma (`kiyas.py`, 0 token).** İki dönem (gider, gelir, paylaşım, biten iş, fiyat, izlenme): iki sayı, fark, yüzde ve "evet / hayır". Dönem bitmediyse öncekinin aynı gününe kadarki hâli de yazılır; o bakışta sonuç tersine dönüyorsa "şimdilik" denir. Bir yanın kaydı yoksa hüküm verilmez: kayıt yokluğu sıfır demek değildir. Para birimleri toplanmaz.
2. **Sahibin sınırı.** Karardaki sınır ("%25'in altına inmesin", "ayda 1.500 liradan fazla harcamayalım") sorudaki ya da kayıttan hesaplanan sayıyla karşılaştırılır; hangi günkü söz olduğu yazılır, karar sahibe bırakılır.
3. **Kaynakların uyuşması.** Sayı ve tarih sorusunda kasadaki öteki kaynaklar aynısını mı söylüyor, yazılır. Aynı derecede çelişen kaynağın sözü de gösterilir; dayanağı daha zayıf olanın (haber) yalnız başka söylediği yazılır, sayısı öne çıkmaz (ADR-035, 3).
4. **Çıkarım (`cikarim.py`, 0 token).** Yaş, sınıf, geçen süre, kalan gün, yaş farkı; ad ile yakınlık ("Yeğenimin adı Deniz" + "yeğenim İzmir'de"). Dayandığı söz her zaman tırnak içinde, günüyle durur. Aynı yakınlıkta iki ad varsa birleştirilmez.
5. **Eş anlamlı söz.** Dar bir liste; yalnız başka anlamı olmayan biçimler. Eşleşme sıkılığı (bütün konu kelimeleri aynı cümlede) değişmedi.
6. **Modelin cevabından kalan.** Genel bilgi sorusuna verilen cevaptan en çok üç kısa cümle kasaya girer; bağlantı yazdıysa kaynağıyla, yazmadıysa "doğrulanmalı" diye. Kişisel söz, görüş, dinî hüküm saklanmaz. Kaynaklı bilgi varken gösterilmez; odaların işine gitmez.
7. **Akademik kapılar sohbette.** Ansiklopedide çıkmayan genel soruda ya da "makale var mı?" denince Crossref, arXiv ve OpenAlex'ten yayının adı, yılı, bağlantısı gelir. Meczup yayının ne dediğini söylemez; soru sırada kalır.
8. **Kararın yeri (`karar_yeri.py`).** "… serisinde": serinin kararı; seri yoksa bununla açılır, ad birden çok seriye uyuyorsa sorulur. "Her yerde", "her yazıda", "hiçbir videoda": Meczup'un ortak defteri; konuşulan esere yakıştırılmaz. Eser adıyla söylendiyse söz eserindir. Yalnız "hep" denip eser söylenmediyse "hangi esere, yoksa her yerde mi?" diye sorulur. Meczup sohbette kendi defterindeki kuralları bilir; "her yerde" denen kararlar (en çok 20) ajana öğrenilen dersten önce verilir, yenisi gelince düşmez.
9. **Sonradan sorulan karar (`karar_sorusu.py`).** Bugün'de ve telefonda Onay'da da durur; nereden cevaplanırsa ötekinden kalkar. Sahip sohbette başka şey konuşsa da yedi gün bekler. Oradan eklenen karar sohbete tek satır yazılır, "geri al" ona da işler.
10. **Geri alma.** Esin kaynağı (onun için açılan odayla), hata kaydı (öteki bildirimler durur), referans (incelemesi sürse de; onaylanmamış önerileri kalkar, onaylanan kural durur ve söylenir).
11. **Defterde benzerlik sıkılaştı.** Dersin nerede dendiği ("her yazıda") konu sayılmaz; konusunun yarısı tutan ders eskisini kaldırmaz. Denemede "hiçbir yazıda emoji olmasın", "her yazıda kaynak belirtilsin"i siliyordu.
**Gizlilik ve kapılar:** Kitap, dinî hüküm ve paylaşma kapıları gevşemedi. Kitabın dizesi hiçbir yeni cevapta çıkmaz; dinî hüküm sorusuna yayın adıyla da cevap verilmez. Akademik kapılara Vikipedi'deki kural uygulanır: kişiye, kayda, esere bağlı soru gitmez, en çok dört kelime gider.
**Alternatifler ve nedenleri:** Geniş eş anlam sözlüğü reddedildi: yanlış cümleyi alıntılatır. Modelin cevabını kaynaklı bilgi gibi saklamak reddedildi: Atölye'nin kendi sözü kaynak değildir (ADR-034).
**Risk ve bedeli:** Listede olmayan eş anlam ve kalıp dışı karşılaştırma modele kalır. Defterde birbirine çok benzeyen iki ders yan yana durabilir. Cevabı bulunamayan genel soru birkaç saniye daha uzun sürebilir. Gerçek model, gerçek Crossref ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** GEL-027, ADR-032, ADR-034, ADR-035; PR #56; `test_b9_kalan.py`, `test_b9_soylenen_karar.py`, `test_c14_karar_yeri.py`, `test_c15_geri_al.py`.
**İlgili sonraki iş:** 5. adımın kalanı: ajan birleştirme, B6, B7, C1–C3, C5, C7, C13, C16–C18, A17.

## ADR-037 — 2026-12-24 — Otuz ajan; başlangıç kararları kendiliğinden; sanat yöntemi yalnız kendi serisinde; kütüphane on odada; düzeltmede bir nüsha
**Durum:** Kodda (ADR-030'un 6. maddesi, 5 Aralık'ın "17 karar kendiliğinden yüklensin" kararı, C1–C3, C7, C13). Yeni karar değil, kuruluşları.
**Kararı veren:** Birleştirme tablosu ve 17 kararın kendiliğinden yüklenmesi sahibin. Öbür ayrıntılar Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** Altı ajanın işi başkasıyla örtüşüyordu. On yedi karar onay şeridinde bekliyordu; yüklense de ajanın isteminde yalnız son dördünün başı vardı. Zeytinyağı kapağına siluet ve amber lamba, günlük nota "sanat/kültür atmosferi" gidiyordu. Üçüncü düzeltmede önceki teslim isteme dokuz kez giriyordu. "Gelen posta" ile "kandil geleneği" aynı iş sınıfı sayılıyordu.
**Karar:**
1. **Birleştirme (`workspace_tools.BIRLESEN`).** Sponsorluk ve Tanıtım İş Birlikleri → İş Birliği Sorumlusu; ASO ve Mobil Reklam → Reklam ve Bütçe; Sosyal Medya Yayıncısı → Sosyal Medya Koordinatörü; Gündem Editörü → Araştırmacı (Tasarı Odası); Kitap Yayıncısı → Mizanpajcı. İşin işaretleri ve yöntemi de yeni sahibine geçti; gündem ve trend sözü artık Tasarı Odası'nı açar.
2. **Kayıtların taşınması (`ajan_birlesimi.py`, 0 token).** İlk açılışta bir kez: işler, süren planlar, sohbetler, defter, dersler, beceriler, dosyalar ve klasör. Silinen satır yok; aynı anahtarın iki ajanda da durduğu tek satırlık kayıt `ajan_tasinan` tablosunda saklanır. Geçmişte yazılmış cümleler değişmez. İşaret veritabanında durduğu için yedekten dönülen eski kayıt da taşınır. Eski adıyla söylenen ajan yeni sahibini bulur. Katılan ajanların dersi kadar yer defterde açılır: hiçbiri istemden sessizce düşmez.
3. **Başlangıç kararları (`memory_seed.load`).** İlk açılışta kendiliğinden, onaylandıkları günün tarihiyle yüklenir; şerit ve form kalktı. Daha önce reddeden sahibe yüklenmez. Sahibin sonradan tersini söylediği karar geri alınmış olarak yazılır.
4. **Geçerli kararlar ajana bütün metniyle gider** (`gecerli_kararlar`, en çok 16, işle ilgili olan önce). Kitabın dizesi yalnız kitabı görebilen modele.
5. **Sanat yalnız kendi serisinde (`sanat.py`).** Siluet, amber lamba, asıl nüsha gibi kurallar ajanın mesleği değil, serinin kuralıdır; ölçü eserin yaratıcı anayasası. "Genel" işte ajanın genel yöntemi gider, seriye yazılmış hazır beceri gitmez. Kanalın başlangıç kararları (Meczup'un silueti, kredi bloğu) kanalın işine aittir; altyazı kararı her videoda geçerlidir. Konusu sanat olmayan paylaşımın kartı sade renkle çıkar.
6. **Günlük not.** Konusu o gün elde olandan: üzerinde çalışılan iş, Meczup'un seçtiği haber; yoksa Meczup seçer. Bir hafta aynı konuya dönmez, sahibin üst üste geri çevirdiği tür sona kalır. Haberden çıkan not gündem sayılır, onayı gündemin kuralına bağlıdır.
7. **Kütüphane on odada (`kutuphane.card`).** Ajan işe başlarken eserinin, serisinin ve iş sınıfının işe uyan dosyalarını görür; Atölye'nin iç kayıtları dosya sayılmaz.
8. **Düzeltmede bir nüsha.** Önceki teslim yalnız "önceki teslim" yerinde durur. Eski tur, ara taslak ve oda denetimi malzeme değildir; sahibin dosyaları onların altında kalıp listeden düşmez.
9. **İş sınıfı** kelimenin kendisine bakar (`anlama.ayni`): "geleneği" ile "gelenek" bir, "gelen" ile "geleneği" ayrıdır.
**Ek:** İş durduktan hemen sonra bağlanan anahtar o işi de o an sürdürür (yarım saat beklemez).
**Kararlar yüklenince ortaya çıkan ve düzeltilen iki kusur:** (a) Hafızada arama yapmak veritabanında işlem açık bırakıyordu; o anda başka bir iş kayıt yaparsa yorum yanıtı "veritabanı meşgul" diye düşüyordu. Arama dizini artık ayrı bellek bağlantısında (`test_a16_kilit.py`). (b) Tek bölüme verilmiş karar ("Bölüm 1 vokalsiz") serinin her şarkısında çelişki sayılıyordu; artık yalnız o bölümün işinde ölçü (`test_gel026_b8_anayasa.py`). Devir özetinde sahibin son sözü önde.
**Gizlilik ve kapılar:** Kitap, dinî hüküm ve paylaşma kapıları gevşemedi. Başlangıç kararları yüklü olduğu için "Eşik" gibi eserler artık kendiliğinden Ses ve Yankı'ya bağlanır ve kitap korumasına girer: işleri ücretli anahtar ya da yerel model ister.
**Alternatifler ve nedenleri:** Eski ajan adlarını gizli bırakmak reddedildi: defter ve öğrenme ikiye bölünürdü. Hazır becerileri yeniden yazmak reddedildi: serinin kuralı zaten seride doğru.
**Risk ve bedeli:** Serisiz bir şarkıya ya da klibe hazır sanat becerisi gitmez; sahip eseri serisine bağlayınca gider. İstem, kararlar kadar uzar; düzeltmede kısalan yer bundan büyüktür. Gerçek model ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** ADR-023, ADR-030, ADR-032, GEL-026-B6, GEL-027, S6; PR #56; `test_ajan_birlesimi.py`, `test_b6_baslangic.py`, `test_c1_sanat_sizmasin.py`, `test_c3_kutuphane.py`, `test_c7_duzeltme_istemi.py`, `test_c13_is_siniflari.py`.
**İlgili sonraki iş:** 5. adımın kalanı: B7, C5, C16, C17, C18, A17.

## ADR-038 — 2026-12-24 — Paylaşma sorusuna yalnız açık evet; başlayamayacağı işe "başlıyorum" demez; ajana söylenen emir
**Durum:** Kodda. ADR-037'nin eksik kalan üç kontrolü (seriye bağlı Eşik, cevap verilen uzun sohbet, C1/C3/C7 söz karşılaştırması) ile çıkan kusurlar ve sahibin öne aldığı iki eski kusur.
**Kararı veren:** Kontrolleri ve iki kusurun sırasını sahip istedi. Ayrıntılar ADR-031, ADR-032 ve ADR-037'nin uygulanışıdır; yeni özellik değildir.
**Karar:**
1. **"… işini mi paylaşayım?" sorusunun cevabı (`anlama._evet_mi`).** Evetin yanında yalnız istenen fiil, işin adı ve dolgu sözü durabilir. "Tamam kalsın", "evet değil", "olur mu öyle", "hepsine teşekkürler" artık onay sayılmaz; ilk ikisi soruyu kapatır. Eskiden bunlar yayına veriyordu.
2. **Kitap metni taşıyan işte (`kitap_metni.kanal_yok`)** ücretli anahtar ya da yerel model yoksa Meczup bunu işi alırken söyler; "başlıyorum, getireceğim" demez. Kapı aynıdır, yalnız cevap doğrulandı. Anahtar gelince iş kendiliğinden sürer.
3. **Altyazı kararı** türü video olmayan eserde de geçerlidir: istenen iş video, klip, altyazı ya da dublajsa ajana gider (`sanat.kanal_karari`). Kanalın öbür kararları yine gitmez.
4. **Ajana söylenen emir (`anlama.ajana`).** "Aşure tarifini Yazar yazsın" Meczup'a verilmiş iştir (S12'nin "-sın sorulur" kuralının yalnız bu parçası değişti). Atölye'den olmayan kişi ("kardeşim yazsın", "bir ressam boyasın") iş başlatmaz.
5. **Konusu örtüşen yeni yazı (`anlama.ayni_is`).** "… anlatan / inceleyen bir yazı" kendi konusunu söyler; uzun adlı eserle tek ortak sözü varsa Meczup "yeni bir iş mi?" diye sorar.
**Alternatifler ve nedenleri:** Paylaşmada her cevabı modele sormak reddedildi: kapı modelsiz de sağlam durmalı.
**Risk ve bedeli:** Birkaç yeni işte bir soru fazla. "Zeytinyağı yarışmalarını araştır" gibi tek yeni sözlü emir hâlâ süren esere gider.
**Etkilenen GEL, PR, sürüm ve test:** ADR-031, ADR-032, ADR-037; PR #56; `test_a14_hangi_is.py`, `test_a9_kitap_korumasi.py`, `test_c1_sanat_sizmasin.py`, `test_a13_emir.py`, `test_a5_yeni_konu.py`. Seriye bağlı Eşik'le elle yoklama: `MECZUP_ESIK_BAGLI=1`. Gerçek model ve cihazda denenmedi.
**İlgili sonraki iş:** B7, C5, C16, C17, C18, A17.

## ADR-039 — 2026-12-24 — Her platform kendi metnini alır; yeni yazılan metin sahibe gösterilmeden çıkmaz
**Durum:** Kodda (ADR-029'un 6. maddesi, ADR-030'un 8. maddesi; B7). Yeni karar değil, kuruluşu.
**Kararı veren:** "Aynı metin kopyalanmaz, uymayan atlanır, Threads ve Facebook kendi metnini alır" sahibin. Metnin önce gösterilmesi, var olan "dışarı çıkan yazı onaylıdır" kuralının (S2) uygulanışıdır.
**Bağlam / sorun:** "Paylaş" denince işin metni her platforma sınırına göre kesilip gidiyordu. X yayımlanınca aynısı Threads'e, Instagram yayımlanınca aynısı Facebook'a kopyalanıyordu. Gündem paylaşımında tek metin dört yere dağıtılıyordu. "Threads'te paylaş" X'e, kıvrık kesme işaretiyle yazılan "X’te paylaş" ise bütün platformlara gidiyordu.
**Karar:**
1. **Kendi metni (`platform_metni.py`).** Bütün platformların metni tek çağrıda yazılır; her birinin bir cümlelik biçimi vardır. İşin metni bir yere olduğu gibi sığıyorsa (tek platform ya da X) aynen gider, model harcanmaz. Hiçbir yere kesilmiş metin gitmez.
2. **Kopya sayılmaz (`yayin_plani.kopya_mi`).** Aynısı, kısaltılmışı ya da ucuna bir şey eklenmişi olan metin bir kez daha yazdırılır; yine kopyaysa o platform atlanır. Uymayan platformu model nedeniyle geri çevirir.
3. **Threads ve Facebook ayrı platformdur.** Kendi yayın kaydı, hesabı, güveni ve geri alması vardır; kopya kuyruğu kalktı. Hesabı bağlı ve ayarı açıksa varsayılanlara girer. Eski sürümden kalan bekleyen kopya gönderilmez.
4. **Önce gösterilir.** Yeni yazılan metin sohbette görünür, Meczup "Böyle paylaşayım mı?" diye sorar; yalnız açık evet yayına verir (ADR-038). "Yalnız X", "Threads'e gitmesin", "Threads'teki daha kısa olsun" anlaşılır; düzeltme işi baştan yaptırmaz, dersi Sosyal Medya'nın defterine düşer. O türe güven verildiyse sorulmaz, ne gittiği gösterilir.
5. **Model yoksa** metni sığan ilk yere gider, ötekiler nedeniyle atlanır; hiçbirine sığmıyorsa iş bekler.
6. **Meczup'un kendi paylaşımları** (özel gün, günlük not, gündem) aynı kurala bağlıdır. X'e yazılan Threads'e, Instagram'a yazılan Facebook'a da kendi metniyle ayrı kart olarak hazırlanır.
**Gizlilik ve kapılar:** Kitap metni taşıyan iş ücretsiz modele gitmez; kitap dizesi sınırı, dinî hüküm denetimi, S2 listesi ve hak kapısı aynen durur. Teslimi belirsiz gönderi yeniden denenmez.
**Alternatifler ve nedenleri:** Yazılan metni sormadan yayımlamak reddedildi: sahip görmediği yazıyı onaylamış olurdu. Metni iş bitince peşinen yazmak reddedildi: paylaşılmayan işte kota yakar.
**Risk ve bedeli:** "Paylaş"tan sonra bir soru daha; aynı türden beş temiz onaydan sonra Meczup güvenmek isteyip istemediğini sorar. "Hepsini paylaş"ta önce işler, sonra metinler sorulur. Takvimden elle yazılan X ya da Instagram gönderisi artık Threads'e ya da Facebook'a kendiliğinden gitmez. Gerçek model, gerçek hesap ve cihazda denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** ADR-029, ADR-030, ADR-038, S30-4/5, L10, L21; PR #56; `test_b7_kendi_metni.py`, `test_s30_dis_servisler.py`, `test_l10_paylas.py`, `test_l21_platform_gundem.py`.
**İlgili sonraki iş:** C16, C17, C18, A17.

## ADR-040 — 2026-12-24 — Kabulde sahibe üç adım; son iş küçük ve gerçek herhangi bir iş; panel haritayı örtmez
**Durum:** Kodda (ADR-030'un 7. ve 8. maddeleri; C5).
**Kararı veren:** Eşik'e bağlanmaması ve haritanın en büyük kalması sahibin (22 Aralık). Üç adımın hangileri olduğu Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** Kabul 110 adımdı: 25'i doğrudan sahipten, 37'si "gerçek işte oldu, iyi miydi?" diye tek tek soruluyordu. Son adım Eşik Bölüm 2'ydi. Açık panel haritanın üçte birini kaplıyordu.
**Karar:**
1. **Sahibe üç adım (`kabul_kendisi.OWNER`):** kullanacağı hesapları bağlamak; küçük ve gerçek bir iş vermek; ekranlara tek bakış. Bağladıkları listede kendiliğinden işaretlenir. İş bitince Meczup'un kabulü işi adıyla tanır ve yalnız "işine yaradı mı?" diye sorar.
2. **Kalanı Atölye'nindir.** Doğrulayabildiğini kendisi doğrular; gerçek işte yaşananı kanıtıyla kendisi işaretler. Yalnız sorun görürse sorar. Sahibin üç adımı bitince kabul biter; Atölye iki hafta daha arkada bakar, sorun çıkarsa yalnız onu sorar.
3. **İsteğe bağlı denemeler** (ses, ev dışından telefon, süre karşılaştırması…) sorulmaz; listeden açılabilir. Denenmeyen raporda "denenmedi" yazar, "evet" sayılmaz.
4. **Panel.** Kapalıyken üst çubukta "Kabul 0/3" düğmesi; açılınca harita onun şeridi kadar daralır, altında kalmaz.
**Alternatifler ve nedenleri:** Adımları silmek reddedildi: denetimin kendisi değil, sahibe sorulması fazlaydı. Kimlikler korundu; yalnız `s17-esik` yerini `s17-is`e bıraktı.
**Risk ve bedeli:** Gerçek işte yaşanan ama kötü olan bir şeyi Atölye "oldu" diye işaretler; sahip bunu işin notunda ya da listede "Hayır" diyerek söyler.
**Etkilenen GEL, PR, sürüm ve test:** S16, S17, S29, M7, L14; PR #56; `test_c5_kabul.py`, `test_s16_kabul_sihirbazi.py`, `s16_kabul_browser.cjs`.
**İlgili sonraki iş:** C16, C17, C18, A17.

## ADR-041 — 2026-12-24 — Meczup nerede konuşacağını kendisi seçer; haber başına tek onay kartı
**Durum:** Kodda.
**Kararı veren:** Sahip (24 Aralık 2026): "Meczup'u yaşayan bir birey gibi düşünüyoruz"; "bazen aynı içerik birden fazla platforma da gidebilir… ama paylaşım dili aynı olmaz".
**Bağlam / sorun:** Bir gündem haberi her platform için ayrı onay kartı açıyordu (üç haber, dokuz kart). Uymayan elenene kadar her konu her yere yazılıyor, özel gün ve günlük not eş platforma kendiliğinden gidiyordu. YouTube'un uzun listesi X'in gündemini taramanın dışında bırakıyordu; kelime eşleşmesi tutmayan konu X ve YouTube'dan kesin eleniyordu.
**Karar:**
1. **Seçim Meczup'undur (`yer_secimi.py`).** Gündem, özel gün ve günlük notta platformlar yalnız adaydır. Meczup her biri için "burada ne söyleyeceğim?"e ayrı cevap verir; cevabı yoksa ya da aynı sözü öteki yerde söylediyse orada susar. Bir yer, birkaçı ya da hepsi çıkabilir; hiçbiri varsayılan değildir. Yer ve metin tek model çağrısıdır. Hiçbir yerde sözü yoksa kart açılmaz, konu yeniden sorulmaz.
2. **Neyi görerek seçer.** Konunun geldiği platformu, okunabilen gündemleri, son paylaşımlarını nereye yazdığını ve sahibin karttan çıkardığı yerleri. *(ADR-029 madde 6'daki "konunun konuşulmadığı platform atlanır" ve ADR-039 madde 6'daki "X'e yazılan Threads'e, Instagram'a yazılan Facebook'a da hazırlanır" geçti.)*
3. **Platformun kendi gündemi korunur.** Oradan gelen konu önce orada konuşulur; seçim bunun üstüne gelir. Taramaya her platformdan sırayla başlık girer. Modelin okuyamadığı başlık bir sonraki turda yeniden sorulur.
4. **Tek kart, tek onay.** Kartta seçimin nedeni tek satırdır; her platformun metni kendi kutusundadır. Sahip bir platformu çıkarır ya da metnini düzeltir. Görülmemiş metin taşıyan kart onaylanmaz.
5. **Sahipten öğrenir.** Çıkarılan yer konunun türüyle not edilir. Meczup bunu ilk seferden itibaren görür; aynı tür aynı yerden üç kez arka arkaya çıkarılırsa orada önerilmez. Sahip o türü orada bir kez onaylarsa ya da altmış gün geçerse sayım sıfırlanır. Ölçülen tepki (L10) sürer.
6. **Sahibin "paylaş" dediği iş** değişmedi: uyan her yere gider (ADR-039).
**Gizlilik ve kapılar:** S2 listesi, dinî hüküm, kitap dizesi ve güven her metnin kendisine ayrı bakar; kart birleşti, denetim birleşmedi. Güvenle giden metin gider, takılan kartta kalır.
**Alternatifler ve nedenleri:** Platform başına konu kuralı yazmak şablon olurdu; reddedildi. Yeri ayrı, metni ayrı sormak iki kat kota yakardı.
**Risk ve bedeli:** Üç kez, altmış gün ve son on iki paylaşım Atölye'nin başlangıç ölçüleridir. Kart sohbetten yönetilemez; ekrandan ve telefondan açılır. Gerçek modelin seçimi, gerçek hesap ve cihaz denenmedi.
**Etkilenen GEL, PR, sürüm ve test:** ADR-029, ADR-039, L10, L21; PR #56; `test_yer_secimi.py`, `paylasim_karti_browser.cjs`, `test_l21_platform_gundem.py`.
**İlgili sonraki iş:** C16, C17, C18, A17.

## ADR-042 — 2026-12-24 — Kapanan uygulamanın işi hemen sürer; telefon kapısı gerekince açılır; bakarken bildirim gelmez; parola yalnız doğrulanan pakete
**Durum:** Kodda (C16, C17, C18, A17).
**Kararı veren:** Dört davranış sahibin (24 Aralık 2026). Kuruluşu ve süreler Atölye'nin başlangıç davranışıdır.
**Karar:**
1. **Kapanan uygulama (C16).** Açılışta, bu veri klasöründe başka Atölye süreci çalışmıyorsa (`atolye.surec_kilidi`) ölü yürütücünün iş, aşama, plan ve son okuma kiraları bırakılır; iş kaldığı yerden hemen sürer. Yarıda kalan ücretsiz istek yeniden sorulur; ücretli gittiyse belirsiz kalır, karar sahibindir (M26). Kapanma işin deneme hakkından düşmez. Uzak aracın işine dokunulmaz.
2. **Telefon kapısı (C17, `telefon_kapisi.py`).** Ağa açık tek kapı yalnız eşli telefon, eşli bilgisayar istasyonu, süren eşleştirme ya da sahibin verdiği uzak araç izni varken açıktır; gerekince beklemeden açılır. Ev Wi-Fi'si yolu, port ve anahtarlar değişmedi; eşli telefon yeniden QR okutmaz. Okutulmayan QR yarım saat sonra eşleşme sayılmaz.
3. **Bildirim (C18, `PanelWatch.java`).** Ekran önde olduğunu arka plan hizmetine iletiyle söyler; ikisi ayrı süreçtir, ortak alan paylaşamazlar. Sahip bakarken bildirim gelmez, o an görülen sonradan da bildirilmez.
4. **Güncelleme (A17).** İmza parolası ancak paketin özeti, bu deponun `main`'ine yapılan push'un başarılı doğrulama koşusu için GitHub'ın bildirdiği özetle aynıysa kullanılır. Özeti hem Atölye (`guncelleme.paket`) hem Termux betiği denetler. Atölye özeti okuyamadıysa parola kasadan çıkmaz, Meczup sorar; betik terminalde doğrulayamazsa yalnız yazılan "evet" sürdürür. Doğrulanmayan paketten betik yenilenmez.
**Alternatifler ve nedenleri:** Kira süresini kısaltmak yavaş işi iki kez yaptırabilirdi. Kapıyı yalnız Tailscale'e açmak ev Wi-Fi'sindeki telefonu koparırdı. İndirilenler'den kurulumu kaldırmak GitHub'a ulaşılamadığında güncellemeyi durdururdu; onun yerine paket özetiyle tanınır.
**Risk ve bedeli:** C18 ve A17 cihazda denenmedi; tablete ancak bu sürüm kurulunca gelir. `main` dışındaki dalın paketi elle imzalanırken terminalde "evet" ister.
**Etkilenen GEL, PR, sürüm ve test:** S8, S12, S25-b, M15, M26, L13, yol haritası 11 ve 24; PR #56; `test_c16_kapaninca.py`, `test_c17_telefon_kapisi.py`, `test_c18_bakarken_bildirim.py`, `test_a17_paketin_kaynagi.py`, `test_d5_termux_guncelle.py`.
**İlgili sonraki iş:** ADR-043.

## ADR-043 — 2026-12-25 — Paylaşım kartı sohbetten de yönetilir
**Durum:** Kodda.
**Kararı veren:** Sahip (25 Aralık 2026): "sohbetten de yönetilsin."
**Bağlam / sorun:** "Kütüphane paylaşımından Threads'i çıkar" denince Meczup yeni iş açıyordu; kart yalnız Bugün'den ve telefondan yönetiliyordu.
**Karar:**
1. **Tek kayıt.** Sohbet, Bugün'deki kartın kararını kullanır (`yer_secimi.karar`); platform sözlerini B7'nin okuduğu yer okur (`platform_metni.cevap`). `kart_sohbet.py` yalnız sözün hangi karta söylendiğini bulur (0 token).
2. **Sohbetten yapılanlar:** gösterme, yer çıkarma, metin düzeltme (Meczup'a yazdırarak ya da "X'inki şöyle olsun: …" diye kendi sözüyle), reddetme, onaylama, geri alma. Çıkarılan yer karttan hemen düşer ve öğrenmeye sayılır; "geri al" ikisini de geri getirir.
3. **Paylaşma kapısı.** Onay yalnız az önce sohbette gösterilen son metinlere verilen açık evettir. Araya söz girdiyse ya da metin başka yerden değiştiyse yeniden gösterilir. Yalın "Instagram" hiçbir yeri çıkarmaz, sorulur.
4. **Hangi kart.** Haberin adıyla, "paylaşım" sözüyle ya da az önce gösterilen kart. Birden çoğu uyuyorsa Meczup sorar; adı söylenen kart yoksa eldekine dokunmaz. Aynı adla bir iş varsa ve "paylaşım" denmediyse söz işedir.
5. **Sözleri okumada üç düzeltme (işler için de geçerli).** "Tamam kalsın", işin adında "kalsın" geçse de evet sayılmaz. Metinler gösterilmişken söylenen "bugün hava çok güzel" onlara söylenmiş sayılmaz. "Threads'i çıkar" artık metni yeniden yazdırmaz, yeri çıkarır.
**Risk ve bedeli:** Yayın saati sohbetten değişmez, Bugün'deki karttan seçilir. Karta yeni platform eklenmez; yeri Meczup seçer.
**Etkilenen GEL, PR, sürüm ve test:** ADR-039, ADR-041; PR #56; `test_karti_sohbetten.py`.
**İlgili sonraki iş:** ADR-044.

## ADR-044 — 2026-12-25 — Model yokken Meczup adına kalıp metin yazılmaz
**Durum:** Kodda (C11).
**Kararı veren:** Sahip (22 Aralık 2026, önce kotasız yol: "kalıp cümle yorumun yerine geçmez"). Ayrıntılar Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** Hiç model bağlı değilken günlük not, özel gün ve elle istenen paylaşım hazır cümleyle açılıyor, içinde oda ve uzman adı dışarı çıkabiliyordu. Rutin yoruma hazır teşekkür cümlesi sorulmadan gidebiliyordu.
**Karar:**
1. **Söz modelindir.** Model yoksa günlük not ve gündem bekler; elle istenen paylaşım nedenini söyler, sahibin kendi yazdığı metinle açılır.
2. **Özel gün.** Günü geldiğinde hâlâ modele ulaşılamıyorsa (bağlı değil ya da kota dolu) tek yere, yorumsuz bilgi notu hazırlanır: günün Vikipedi'deki tanımı ve kaynağı. Maddenin adı günün adının bütününü taşımalıdır. Güven verilmiş olsa da sahibin onayına düşer. Madde yoksa kart açılmaz.
3. **Yorumlar.** Rutin yorum ve soru modeli bekler; model on dört günden sonra bağlanırsa eski yoruma kendiliğinden dönülmez. İş teklifi, hassas ve olumsuz yorum beklemez: taslaksız olarak sahibe gelir.
4. **Eser içindeki yanıt taslağı** model cevap vermezse yazılmaz, neden söylenir.
**Risk ve bedeli:** Model bağlı değilken Meczup kamuya neredeyse hiç konuşmaz; bu bilerek seçildi.
**Etkilenen GEL, PR, sürüm ve test:** A16, B9, ADR-030 madde 1; PR #56; `test_c11_kalip_metin.py`.
**İlgili sonraki iş:** B8'in görsel kısmı, C8.

## ADR-045 — 2026-12-25 — Modelsiz cevap: benzer ada kanmaz, gündemi ve kendi yazımızı bilir
**Durum:** Kodda.
**Kararı veren:** Sahip (25 Aralık 2026: "düzeltelim evet"). Ölçüler Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** Model yokken "Dünya su günü nedir?" sorusuna "Dünya Günü" maddesi geliyordu; kasada haber varken gündem, bitmiş yazı varken "nasıl yapılır?", bulunmuş yayın varken "makale var mı?" soruları "bilmiyorum" alıyordu.
**Karar:**
1. **Ad bütündür.** Ansiklopedi maddesi ancak adının bütünü sorulan adla aynıysa tanım verir (kişide tek ad yeter). "Su" ile "şu", "C vitamini" ile "D vitamini", "I." ile "II. Dünya Savaşı" ayrı sözdür. Emin değilse "bilmiyorum" der, aramasını doğru adla yapar.
2. **Gündem.** "Gündemde ne var?" Araştırmacı'nın ayırdığı son beş haberle, kaynağı ve günüyle cevaplanır; konu söylenmişse yalnız onu anan haber gelir.
3. **"Ne yaptı?"** Olan biteni en yeni haber söyler; iki söz tutmadan haber gösterilmez.
4. **Kendi yazımız.** Başka kaynak yoksa onaylanmış yazımızın ilgili yeri "Kendi yazımızda şöyle geçiyor" diye gelir, doğrulanmış bilgi olmadığı yazılır. Şiir ve öykü bilgi vermez; kitap ve korunan metin çıkmaz.
5. **Yayınlar.** Bulunmuş yayın kasadan gelir, yeniden aranmaz.
6. **Sayılan habere söylenen söz** ("ikincisini anlat") yeni iş açmaz. Haber, yayın ya da eski yazı gösterildikten sonra adsız "bunu paylaş" sorulur (paylaşma kapısı sıkılaştı).
**Risk ve bedeli:** Maddenin adı daha uzunsa ("nevruz" ~ "Nevruz Bayramı") cevap gelmeyebilir; yanlış söylemesindense susması seçildi.
**Etkilenen GEL, PR, sürüm ve test:** ADR-034, ADR-036, ADR-038; PR #56; `test_b9_bes_eksik.py`.
**İlgili sonraki iş:** B8'in görsel kısmı, C8.

## ADR-046 — 2026-12-25 — Ressam çizer: kapak, afiş ve paylaşım kartı JPEG olur, önce kotasız
**Durum:** Kodda (B8'in görsel kısmı, C8). Gerçek arşivle ve tablette denenmedi.
**Kararı veren:** Sahip (22 Aralık 2026: "evet, Atölye çizsin", önce kotasız; sanat işine arşiv görseli girmez). Sahneler, renkler ve ölçüler Atölye'nin başlangıç davranışıdır.
**Bağlam / sorun:** "Kapak tasarla" beş model çağrısı harcayıp yalnız yazı getiriyordu, iş Video Kurgucusu'na gidiyordu. Paylaşım kartı tablette (FFmpeg yok) SVG kalıyordu.
**Karar:**
1. **Sıra.** Eserin kendi görseli → açık arşiv → üç boyutlu çizim → en son model. Arşiv görseli bulunduysa ve konunun sahnesi de biliniyorsa iki hâl gelir; kapakta son seçim sahibindir (GEL-026-C4).
2. **Açık arşiv.** Wikimedia Commons ve The Met; yalnız CC0 ya da kamu malı, kişilik hakkı ve marka gibi başka sınır yazmayan. Kaynağı ve lisansı `asset_rights`'a yazılır. Dışarıya yalnız konu sözleri gider. Şarkı, şiir, kitap, sergi gibi sanat işinde arşive hiç çıkılmaz.
3. **Çizim.** Sahne, basit üç boyutlu parçaların listesidir. On yedi başlangıç sahnesi vardır; bilinmeyen konuyu model bir kez tarif eder, tarif saklanır, aynı konuda yeniden sorulmaz. Modele ulaşılamazsa sade bir kompozisyon çizilir ve bu söylenir.
4. **Açık ekran.** Three.js sunucuda çalışmaz: sunucu isteği kuyruğa koyar, açık ekran çizip JPEG'i geri yollar. Ekran kapalıysa iş "Ekran açılınca çizerim" diye bekler, açılınca kendiliğinden sürer.
5. **Düzeltme.** Renk, başlık, boy, başka bir nesne ve "başka olsun" kuralla uygulanır; anlaşılmayan not modele bir kez sorulur. "Bundan sonra kırmızı kullanma" gibi ders çizimde de geçerlidir.
6. **Seri ve kitap** (Ses ve Yankı, İz ve Gölge, metni korunan eser) kendi süreciyle yürür. Yağlı boya, fotoğraf gibi kare, portre ve logo bu yola girmez.
**Risk ve bedeli:** Arşiv araması kelimeyledir, soyut konuda yanlış görsel seçebilir; bu yüzden çizilen hâli de gösterilir. "Kamu malı" bilgisi kaynağın kendi kaydıdır. Yanında yazı da istenen işte ("afiş ve tanıtım yazısı") eski yol sürer.
**Etkilenen GEL, PR, sürüm ve test:** ADR-030 (madde 1), ADR-033, ADR-037; PR #56; `cizim.py`, `web/cizim.js`; `test_c8_cizim.py`, `s17_cizim_browser.cjs`.
**İlgili sonraki iş:** C9 (Meczup'un karakteri), C10.

## ADR-047 — 2026-12-25 — Meczup önce kendisi bakar, Gemini en son
**Durum:** Kodda. Gerçek ağla, gerçek Gemini'yle ve tablette denenmedi.
**Kararı veren:** Sahip (25 Aralık 2026: "konu ne olursa olsun" önce hafıza ve depolar, sonra Atölye'nin kendi taraması, gerekirse Gemini; cihaz taraması yapılmayacak).
**Bağlam / sorun:** Bu sıra yalnız model yokken çalışıyordu (ADR-034). Model açıkken "Yağmur nedir?" ve "Uyku üzerine makale var mı?" doğrudan modele gidiyordu.
**Karar:**
1. **Aynı arama, model açıkken de.** `modelsiz._bul` yeniden yazılmadı; `cevap_sirasi.once` onu modelden önce çağırır.
2. **Kendi cevabı.** Bulduğu soruya tam uyuyorsa Meczup cevaplar, model çağrılmaz. İki soru birden, evet/hayır, eksik konu, "nasıl / neden / anlat", görüş ve kişiye soru "tam" sayılmaz.
3. **Kaynağıyla modele.** Anlatmak gerekiyorsa bulunanlar numarayla isteme girer; model dayandığının numarasını gizli satırla söyler, kaynağı ve bağlantıyı Atölye yazar. Model söylemezse "baktığım kaynaklar" denir.
4. **Bulunamazsa** model cevaplar ve altına "kaynak bulamadım" yazılır. Yayın sorulduysa ve yoksa modele hiç sorulmaz.
5. **Beş saniye.** Dış aramalar birlikte en çok bu kadar bekletir; süre dolunca arkada biter, bulduğu kasaya yazılır.
6. **Eskiyen bilgi.** Üç saatten eski fiyat ve bir günden eski haber sorulunca yeniden bakılır; haberin günü ve kaç gün önce olduğu yazılır. Sahip bir sözünü sonradan değiştirdiyse eskisi cevap diye verilmez.
7. **Bakılmayan.** Dertleşme, görüş, kişisel söz ve dinî hüküm sorusunda dışarı çıkılmaz. Cana kıyma konusunda ne alıntı ne tarama yapılır, söz olduğu gibi modelindir.
8. **Sayım.** "Kaç soruyu Gemini'siz cevapladın?" son yedi günü söyler.
**Risk ve bedeli:** Arama kelimeyledir; kaynaksız genel soru en çok beş saniye geç cevaplanır. "Neden" sorusu her zaman modele gider. Süreler ve eskime sınırları başlangıç değeridir.
**Etkilenen GEL, PR, sürüm ve test:** GEL-027 §4.4; ADR-033, ADR-034, ADR-045; PR #56; `cevap_sirasi.py`; `test_once_kendisi.py`.
**İlgili sonraki iş:** Bir hafta kullanımdan sonra sayıma bakmak.

## ADR-048 — 2026-12-25 — Meczup'un karakteri: ses her zaman, bakış yalnız emin olunca
**Durum:** Kodda (C9). Gerçek Gemini'nin bu sesi tutturup tutturmadığı denenmedi.
**Kararı veren:** Sahip (23 Aralık 2026: karakterin özeti ve yöntem; kart, özgün metin ve kişisel bilgi modele gitmez).
**Bağlam / sorun:** İstemde "karakter özeti henüz yok" yazıyordu; Meczup'un sesi ve bakışı yoktu.
**Karar:**
1. **Ses.** Nasıl konuştuğu her sohbet isteminde, kendi paylaşımında ve yorum yanıtında gider.
2. **Bakış.** Yirmi sekiz konudan en çok ikisi, yalnız söz gerçekten o konudaysa. Konunun adı yetmez; sözün fikir sorusu, dertleşme ya da hayata dair söz olması gerekir. Emin değilse eklenmez, "kayıtlı bakışın yok" denir ki uydurulmasın.
3. **Adı geçmeyen konu.** Model aynı cevapta gizli satırla söyler (ek çağrı yok); söz sürerse bakış bir sonraki sözde gelir.
4. **Alışkanlık.** Son üç cevabı soruyla bittiyse ya da bir kalıbı yinelediyse istemde uyarılır.
5. **Depo.** Yalnız onaylanmış, kişisel olmayan bakışlar koddadır; şiirden ve notlardan alınma imge ve cümle yoktur.
**Risk ve bedeli:** Her istem yaklaşık 1.100 harf uzar. Seçim kaçırabilir (bakış gelmez), yanlış seçmesindense bu yeğlendi. Seçim kötü çıkarsa bütün özete dönülebilir.
**Etkilenen GEL, PR, sürüm ve test:** ADR-035, ADR-041; PR #56; `karakter.py`; `test_c9_karakter.py`.
**İlgili sonraki iş:** C10; kurulumdan sonra gerçek cevaplara bakmak.

## ADR-049 — 2026-12-25 — Sahneler arasında aynı kişi: tek tarif, önceki klibin karesi
**Durum:** Kodda (C10a, ES-04). Gerçek Flow'la ve tablette denenmedi.
**Kararı veren:** Sahip (25 Aralık 2026: aynı kişi birden çok sahnedeyse her sahnenin istemine aynı tarif girsin, yerleşen klibin karesi sonraki sahneye örnek olsun).
**Bağlam / sorun:** Flow her klibi ayrı üretir. Her sahnenin istemi kişiyi kendi sözüyle anlatıyordu, `scene_registry`'nin "önceki kare" alanını kimse doldurmuyor, kimse okumuyordu.
**Karar:**
1. **Tarif.** Kurgu kişiyi bir kez anlatır (`KARAKTER → ad · görünüş: …`), göründüğü sahneyi `kişi: ad` ile işaretler. Tarif esere kaydolur ve o sahnelerin istemine kod tarafından aynen eklenir (0 token).
2. **Öncelik.** Sahibin kaydettiği karakter görseli ve kişiyi adıyla anan görünüş kararı tarifin önüne geçer. Aynı serinin öteki eserinde de kişi aynıdır.
3. **Örnek kare.** Klip yerleşince ortasından bir JPEG alınır: FFmpeg varsa onunla, tablette açık ekranla. Bekleyen sahne kendinden önceki en yakın kareyi alır; kart onu gösterir, istem kopyalanınca kare bir kez cihaza iner. Yeni düğme yok.
4. **Değişiklik.** Model tarifi başka sözlerle yeniden yazsa da eldeki kalır. Sahip kişiyi ya da görünüşünü söylerse tarif değişir, kişinin yerleşmiş klipleri de yeniden istenir; eski görünüşü taşıyan kare örnek verilmez.
5. **Klip beklerken düzeltme.** "Klibi düzelt", "üçüncü sahne gece olsun", "Nuri daha genç olsun" artık yeni iş açmaz, bekleyen planı düzeltir.
**Risk ve bedeli:** Kişi `kişi:` ile işaretlenmez ve adı da geçmezse tarif eklenmez. Flow örnek kareye ne kadar uyar, görülmedi. Kare klibin ortasındandır; kişi o an görünmüyor olabilir.
**Etkilenen GEL, PR, sürüm ve test:** GEL-026 (C2), ADR-046; PR #56; `sahne_kisi.py`, `flow_requests.py`, `anlama.karar`; `test_c10_ayni_kisi.py`, `s18_ayni_kisi_browser.cjs`.
**İlgili sonraki iş:** Kurulumdan sonra gerçek Flow klipleriyle bakmak.

## ADR-050 — 2026-12-25 — Kelime düzeyinde altyazı: satır baştan görünür, söylenen kelime parlar
**Durum:** Kodda (C10b, ES-05). Gerçek şarkıyla ve tablette denenmedi.
**Kararı veren:** Sahip (25 Aralık 2026: "baştan görünsün, söylenen kelime parlasın"; zaman tahminiyse öyle yazsın, sohbetten düzeltilsin).
**Bağlam / sorun:** Altyazı sahne boyunca duran tek satırdı. Kelime zamanı yoktu. FFmpeg'le üretilen MP4'te altyazı hiç yoktu.
**Karar:**
1. **Zaman.** Satırın aralığı sahibin SRT'sinden, yoksa hece sayısından gelir; kelimeler aralığın içine heceyle dağılır, sesteki vuruşların başına oturur. Model yok. Sonuçta, oynatıcıda ve önizlemede "tahmini" yazar.
2. **Sohbet.** "Klibe sözleri ekle", "altyazılı bir klip hazırla", "üçüncü sahnede söz yarım saniye geç gelsin", "sözler geç kalıyor", "“deniz” kelimesi 2. saniyede parlasın", "altyazıyı kaldır", "geri al" (0 token). Hangi klip ya da hangi yön belli değilse sorar. Klip yeniden kurgulanır, tarz onayı düşmez.
3. **Çizim.** Oynatıcı ve önizleme `web/altyazi.js`'i, MP4 aynı satırlardan üretilen ASS'i kullanır. Kelime söylenmezken görünüş eskisinin aynısıdır. Bilgisayar istasyonuna zamanlar hesaplanmış gider.
4. **Kapılar.** Korunan eserin sözü jüri istemine girmez. Videoya basılan sözler paylaşımda kitap kapısının dize sayımına girer. Yapıştırılan şiir yine sorulur.
**Risk ve bedeli:** Şarkıyı tanıyan bir şey yok; uzun ara ya da nakarat olan şarkıda tahmin kayar, SRT verilirse satırlar tutar. FFmpeg'inde libass olmayan bilgisayarda MP4 altyazısız çıkar ve bu söylenir.
**Etkilenen GEL, PR, sürüm ve test:** GEL-026 (C5), ADR-049; PR #56; `kelime_altyazi.py`, `web/altyazi.js`, `cinecode_studio.py`; `test_c10_kelime_altyazi.py`, `s19_kelime_altyazi_browser.cjs`.
**İlgili sonraki iş:** Kapanış (D3, D4, D6, D7; 0.87-test.2).

## ADR-051 — 2026-12-29 — Gemini'nin hâli bilinir; ücretsiz sohbet beklemez
**Durum:** Kodda (Tur 1). Gerçek Gemini'yle ve tablette denenmedi.
**Kararı veren:** Sahip (29 Aralık 2026: 0.87-test.2 denemesinde sohbet 90 saniye bekleyip hata verdi, üst çubuk yeşil kaldı).
**Bağlam / sorun:** Hiçbir istekte düşünme seviyesi yoktu; ücretsiz modelin varsayılanı yüksektir. Yedeğe yalnız kota dolunca geçiliyordu. "Bağlı" yalnız anahtarın kayıtlı olması demekti. 18 Aralık'ta çıkan Helium'un rolü belirsiz sayılıyordu.
**Karar:**
1. **Rol, ad değil.** Ücretsiz modelin sırası `model_catalog.FREE_ORDER`'dadır (Helium, Hydrogen); çağıran kod model adı yazmaz. Liste yüklenmemişse eldeki sabit yedek Hydrogen'dir.
2. **Düşünme seviyesi** yalnız serbest sohbette (Meczup ve oda) ve yalnız o seviyeyi destekleyen modele `LOW` gider (`model_catalog.DUSUNME`). Model ayarı reddederse ayarsız bir kez daha sorulur. Sahibin elle seçtiği Pro ya da Danışman düşürülmez.
3. **İlk söz.** 20 saniyede gelmezse yedeğe (önce Flash) geçilir; ikinci model de 25 saniye susarsa Meczup kendi bildiğiyle cevaplar ve soruyu sonra modele sorar. Az önce geç kalan model beş dakika sona kalır. Geç kalan ücretsiz model için ücretliye geçilmez. Google 5xx verirse de yedek denenir.
4. **Hâl kaydı** `model_hali.py`: bellekte, içeriksiz, son on dakika. Üst çubuk, Meczup'un istemi ve "model hâlâ cevap vermiyor mu?" sorusu aynı kaydı okur.
5. **Kendi hâlimiz dışarıda aranmaz** (`modelsiz.kendimiz`): model, kota, yedek, onay gibi bir şeyin o anki hâli ya da az önceki sohbet soruluyorsa. "Dil modeli nedir?" yine aranır.
**Risk ve bedeli:** Süreler Claude'un seçimi; gerçek kullanımda ayarlanabilir. Geç kalan istek Google'da sayılmış olabilir (ücretsiz kotadan bir çağrı).
**Etkilenen GEL, PR, sürüm ve test:** ADR-034, ADR-047; 0.87-test.3; `test_t1_sohbet_takilmasin.py`, `test_t1_disari_sormaz.py`, `test_t1_drive_belirteci.py`, `test_t1_threads_belirteci.py`, `test_t1_evds.py`, `t1_dusunuyor_browser.cjs`.
**İlgili sonraki iş:** Tur 2 (Meczup'un sesi ve gündem).

## ADR-052 — 2026-12-29 — Paylaşımdaki söz Meczup'undur: haberi okur, metni denetler, reddi yanlış yormaz
**Durum:** Kodda (Tur 2). Gerçek Gemini'yle ve tablette denenmedi.
**Kararı veren:** Sahip (29 Aralık 2026: kartların neredeyse tamamı "haber kanalı paylaşımı gibiydi"; "maksadımız modeli Meczup'a araç yapmak"; "cümlede açıklık olmalı").
**Bağlam / sorun:** Modele haber değil başlık, etikette yalnız "X'te gündemde" ve odanın yorumu gidiyordu; istem "içerik hazırlayan uzman" diyordu. Yazılanı kimse okumuyordu. Kart düzeltmesi haberi hazırlayan uzmanın defterinde kalıyor, gündeme ulaşmıyordu. Ret hiçbir şey öğretmiyor, günlük notun türünü ise sebepsiz yere sona atıyordu.
**Karar:**
1. **Okuma** (`meczup_sesi.oku`). Haber bir kez, derinleştirmeden önce okunur: kendi sayfası, açılmıyorsa aynı konudaki yayın, yanında başka yayınların başlık ve özetleri. Dışarıya yalnız haberin başlığı gider. Etiket süzülmeden önce ne olduğuna bakılır; bulunamazsa söz söylenmez. Araştırma ancak OpenAlex ya da Crossref'te gerçekten bulunduysa anılır.
2. **Söz** (`karakter.PAYLASIM`). Açıklık kısalıktan önce gelir: "kısa yaz, cümleyi kır" diye talimat yoktur; sığmayan metinde bir düşünce çıkarılır, cümle kesilmez. Duygu törpülenmez; sertlik yapılana ve yetkiliyedir, okura hakaret ve oy çağrısı yoktur. Biçimi konuya göre Meczup seçer; şablon yoktur. Özgün eser metni modele gitmez, yalnız yazış biçimi gider.
3. **Denetim** (`meczup_sesi.son_hali`). Önce 0 token (`kusur`), sonra tek okuma. Kalan metin nedeniyle bir kez yeniden yazdırılır, yine kalırsa o yere yazılmaz. Denetim cevap vermezse metin geçmiş sayılmaz, on dakika sonra yeniden denenir. Sahibin kendisinin istediği konuda kart yine açılır, kusuru kartta yazar. Hassas konu, dinî hüküm ve kitap kapıları aynen durur.
4. **Ret** (`ret_dersi`). Not varsa öğrenilir; not yoksa konu ve tür elenmez. Üst üste üç sebepsiz rette sohbette bir kez sorulur, altmış gün yinelenmez. Kayıt bu sürümle başlar. Sohbetten verilen "reddet" komutu neden sayılmaz.
5. **Bekleyen kart.** Üç kart karar beklerken yeni gündem ve günlük not açılmaz.
6. **Uzman.** Haberin alanını en çok ve en güçlü söz seçer; her haberde geçebilen söz (dolar, ajans, yorum) tek başına seçmez. Modelin seçtiği oda haberle uyuşmuyorsa Tasarı hazırlar. Kartta yazan ad, haberi gerçekten hazırlayandır.
7. **Çıktı sınırı** 1600 → 8192 token (`model_usage.OUTPUT_LIMIT`). Düşünme sınıra dahildir. Sınırda kesilen oda işi ve paylaşım bitmiş sayılmaz.
**Alternatifler ve nedenleri:** Yalnız istemi değiştirmek yetmezdi: model kendi alışkanlığına döner, bunu kimse görmezdi. Her cümleyi kodla ölçmek de olmaz; anlaşılırlığı okuyan biri anlar.
**Risk ve bedeli:** Paylaşım başına bir, kalırsa en çok üç ücretsiz çağrı daha. Haber sayfası açılmazsa Meczup yalnız özeti bilir. Ücretli çağrıda bütçeden ayrılan pay büyür, harcanan değişmez; çok küçük eski eser sınırı olan işler ücretli modele sığmayabilir. Üç kart, üç ret ve altmış gün Claude'un seçimi.
**Etkilenen GEL, PR, sürüm ve test:** ADR-032, ADR-041, ADR-048; 0.87-test.3; `test_t2_*`, `test_ci_parcalari.py`, `paylasim_karti_browser.cjs`.
**İlgili sonraki iş:** Tur 3 (ekran).

## ADR-053 — 2026-12-29 — Ekran: hiçbir şey üst üste binmez, ekranda iç kod görünmez; Meczup kendini tekrarlamaz
**Durum:** Kodda (Tur 3). Tablette denenmedi.
**Kararı veren:** Sahip (29 Aralık 2026: tablet denemesinin düzeltme listesi 11–18b; "son paylaşımlarında kullandığı giriş, kapanış ve göze çarpan sözleri görsün, yenisinde tekrarlamasın", "sabit yasak listesi yazma").
**Bağlam / sorun:** Pencereler üst çubuğu, uyarı Gönder'i, simge başlığı örtüyordu. İşler penceresi eski görev listesini, üst çubuk bütün işleri sayıyordu. Meczup'un istemindeki örnek sözler ("Bak şimdi") her metinde yinelenebiliyordu; kendi son metinlerini görmüyordu.
**Karar:**
1. **Tekrar** (`karakter.son_yazdiklari`, `meczup_sesi.tekrar`). Son sekiz kartın metinleri yazarken ve denetlerken önündedir. Giriş (iki söz), kapanış (üç söz) ve dört sözlük kalıp 0 tokenla yakalanır; tek sözün göze çarpıp çarpmadığına Meczup okurken bakar, ortak sözler yanına yazılır. Haberin kendi sözü tekrar sayılmaz. Kitabın dizesini taşıyan metin isteme girmez.
2. **Yer.** Üst çubuğun boyu `--ust` değişkenindedir; pencereler onun altında açılır ve kalır. Uyarı en üstteki pencerenin başlığının altına, akışın içine girer (`noticePlace`). Panel başlığı kayarken yerinde kalır.
3. **Geri düğmesi** yalnız o an bakılan pencere içindir.
4. **Ekran metni** tek süzgeçten geçer (`ekranMetni`): uyarı, alttaki kutu ve sohbet cevabı da. Kayıttaki iç kod değişmez, ekranda ne olduğu yazar.
5. **İstek** tek yerden gider (`sunucuyaSor`, `cevapOku`); oturum düşmesi her istekte aynı işlenir.
6. **İşler penceresi** ajan kartının okuduğu listeyi ve sunucunun tek onay sayısını kullanır.
7. **Harita.** Kendi ajanı olmayan yer, ona bakan ajanın adının altında yazar (`agentPlaces`): Threads → X, Facebook → Instagram. Ajan sayısı 30 kalır.
**Alternatifler ve nedenleri:** Uyarıyı ekranın başka köşesine almak yetmezdi, pencereler taşınabiliyor. Threads ve Facebook için ajan açmak 30 ajan kararını bozardı.
**Risk ve bedeli:** İstem son metinler kadar uzar. Sekiz kart ve söz sayıları Claude'un seçimi. 720 pikselden dar ekranda Bugün ve Ayarlar ekranı kaplar.
**Etkilenen GEL, PR, sürüm ve test:** ADR-037, ADR-052; 0.87-test.3; `test_t3_tekrar.py`, `t3_*_browser.cjs`, `ekran_metni.cjs`.
**İlgili sonraki iş:** Tur 4 (Android ve sağlamlık).

## ADR-054 — 2026-12-29 — Saati gelen iş uyuyan tableti uyandırır; cihaz yalnız iş sürerken uyanık tutulur
**Durum:** Kodda (Tur 4). Tablette denenmedi.
**Kararı veren:** Sahip (29 Aralık 2026, düzeltme listesi 20b: "önce hangisi olduğunu ayır … saati gelen iş için cihazı uyandıran zamanlayıcıyı değerlendir; sürekli uyanık tutma yok, pili yer").
**Bağlam / sorun:** 08:00 özeti yazılmadı; kayıt "tablet uykudaydı ya da Atölye kapalıydı" diyordu. Ön plan hizmeti ve pil muafiyeti süreci korur, işlemciyi uyanık tutmaz: işçilerin beklemesi (`Event.wait`) cihaz uyuyunca durur, saati gelen işi başlatacak bir şey kalmaz. Aynı kusur gece yedeğinde, gece öğrenmesinde ve saati seçilmiş paylaşımda da vardı (paylaşım beş dakika gecikince "Yayın saati geçti" olur).
**Karar:**
1. **Neden ayrılır** (`schedule_watch`). Nabız, sürecin kimliğini ve cihazın iki saatini (uykuyu sayan ve saymayan) saklar. Süreç değiştiyse "Atölye kapalıydı"; aynı süreçte uykusuz saat ilerlemediyse "tablet uykudaydı"; ikisi de değilse "Atölye açıktı ama durmuştu". O saatte uyanıp veri alamadıysa neden kaynaktır.
2. **Sıradaki saat** (`schedule_watch.next_wake`): 08:00 özeti (yazılamadıysa saatlik, 10:00'a kadar) · gece yedeği (parola varsa 01, 03, 05; alınana kadar) · gece öğrenmesinin penceresi · onaylanmış paylaşımın saati. Listede olmayan iş için uyanılmaz.
3. **Uyandırma** (`WakeReceiver`): Android'in saati kesin kurulur, izin yoksa yaklaşık. Süreç kapatılmışsa hizmet yeniden açılır. İş bitince (`atolye.timed_jobs`) cihaz hemen bırakılır; takılan iş en çok 15 dakika tutar. Sahip "Durdur" dediyse saat kaldırılır.
**Alternatifler ve nedenleri:** Sürekli uyanık tutmak pili yer. Android'in iş zamanlayıcısı (JobScheduler) derin uykuda saatlerce geciktirebilir; 08:00 ve paylaşım saati bunu kaldırmaz.
**Risk ve bedeli:** Günde birkaç kısa uyanış. Huawei'nin "Uygulama başlatma" yöneticisi uygulamayı zorla durdurursa kurulu saat de silinir; bu yalnız cihazda görülür. Saat sayıları Claude'un seçimi.
**Etkilenen GEL, PR, sürüm ve test:** D7, D8; 0.87-test.3; `test_t4_saatli_is.py`, `test_d7_d8_power_schedule.py`.
**İlgili sonraki iş:** Tur 5'te boşta yoklama (pil).

## ADR-055 — 2026-12-29 — Tablet uygulaması: geri hareketi pencereyi kapatır, istek sayfa hazır olana kadar bekler, ret sessiz kalmaz
**Durum:** Kodda (Tur 4). Tablette denenmedi.
**Kararı veren:** Sahip (29 Aralık 2026, düzeltme listesi 19, 20, 22, 23).
**Bağlam / sorun:** Geri hareketi uygulamayı kapatıyordu. Ekran dönünce ya da klavye takılınca ekran yeniden kurulup sayfa baştan yükleniyordu. Bildirimin isteği sayfa yüklenmeden silinebiliyordu; satır bulunsa da liste yeniden çizilince işareti kayboluyordu. Tablette metin indirmelerinin çoğu (iş devri, kanıt dosyaları) köprüye hiç gitmiyor, hiçbir şey olmuyordu. Meta'nın izin ekranı `127.0.0.1` adresine dönmüyor.
**Karar:**
1. **Geri** (`window.atolyeBack`): en üstte açık olanı kendi yoluyla kapatır; onay sorusu "hayır" sayılır, yazılan söz kalır. Kapatacak bir şey yoksa uygulama arkaya gider, kapanmaz.
2. **Dönme, klavye, bölünmüş ekran, gece kipi** sayfayı yeniden yüklemez; açık pencereler yeni ölçüye sığar. Açılış zemini sayfanın zeminidir.
3. **Bildirim:** sayfa Atölye'ye bağlanınca Android'e "hazir" der; istek ancak "açtım" cevabıyla silinir. Satır, sahip listeye dokunana kadar işaretli kalır.
4. **Kaydetme:** metin sınırı 3.500 harften bir milyona çıktı; kaydedilemeyen isteğin nedeni söylenir (`SaveGate`). Sayfadaki bütün metin indirmeleri `downloadBlob`dan geçer.
5. **Çizim:** açılan fotoğrafın belleği çizim bitince (düşse de) bırakılır; görünmeyen arayüz turu çizim kuyruğuna bakmaz.
6. **Kitap dizini** aynı anda sorulsa da bir kez kurulur.
7. **Meta "Bağla":** Instagram dönüşü `localhost`; işletme portföyündeki Sayfa için `business_management` istenir, Instagram'ı olan Sayfa seçilir. Threads şifresiz adrese dönmediği için "Bağla" tek alan ister, hesabı belirteçten Atölye okur.
**Alternatifler ve nedenleri:** Threads için dışarıda bir https aracı adres kullanmak yetki kodunu başkasının sunucusundan geçirirdi.
**Risk ve bedeli:** Yazı boyutu ya da dil Android ayarından değişirse sayfa yine yeniden yüklenir (bilerek). Tablette video dosyası doğrudan indirilmez, önce esere eklenir; bu artık söylenir.
**Etkilenen GEL, PR, sürüm ve test:** 0.87-test.3; `test_t4_android.py`, `test_t4_kitap_dizini.py`, `test_t4_meta_bagla.py`, `t4_geri`, `t4_kopru`, `t4_cizim` tarayıcı senaryoları.
**İlgili sonraki iş:** Tur 5.

## ADR-056 — 2026-12-30 — Boşta yoklama yok: işçi değişiklikle uyanır; onay bekleyen iş yazmaz
**Durum:** Kodda (Tur 5). Tablette denenmedi.
**Kararı veren:** Sahip (29 Aralık 2026, düzeltme listesi 24–32).
**Bağlam / sorun:** Beklenen kusur saniyelik yoklamaydı; ölçünce asıl kusur başka çıktı. Onay bekleyen tek bir iş varken üç yürütücü hiç durmadan dönüyor, her dönüşte sıra saatini yazıyordu: dakikada 4336 veritabanı bağlantısı, 3093 yazma, 36 saniye işlemci. Her yazma açık ekranları da yeniliyordu.
**Karar:**
1. **Bekleyen iş yazılmaz** (`personal_runtime._baskasini_bekliyor`): sahibin onayını, cevabını ya da istasyonu bekleyen çalışma atlanır, yürütülecek ilk çalışma alınır. Önceki sıra saatiyle dönme yalnız gerçekten yürütülende kalır.
2. **Uyanma** (`atolye.bosta_bekle`): işçi veritabanı değişince (M13'ün sayacı) ya da `WAKE` ile uyanır; tur sürerken olan değişiklik kaçmaz. Hiçbir şey değişmezse en geç 10 saniyede bir bakar (saate bağlı yeniden denemeler). Turlar arasında yine en az bir saniye vardır.
3. **Yayın işçisi** takvimdeki en yakın saate kadar bekler (`workspace_tools.publication_wait`), en çok 10 saniye. Android'in saatli uyandırması (ADR-054) işçileri de uyandırır; C16'nın açılışta sürdürmesi değişmedi.
4. **Ağ beklerken kilit yok:** platform "Bağla" dönüşü önce ağ işini bitirir (`social_accounts.oauth_exchange`), sonra yazar (`oauth_save`).
5. **Kapanan pencere** dinleyici ve istek bırakmaz; yenilenirken kapatılan pencere geri açılmaz. Akan cevabın yarım cümlesi çeviriye gitmez.
6. **Dar ekranda açık oda** haritanın gerçek boyuna göre dizilir: öteki odalar üstte iki sıra, oda ve ajanları kalan yerde.
**Alternatifler ve nedenleri:** Süreyi uzatmak (saniye yerine on saniye) işi ve onayı geciktirirdi; asıl yükü de (onay beklerken sürekli yazma) çözmezdi.
**Risk ve bedeli:** Veritabanına yazmadan ve `WAKE` çağırmadan değişen bir hâl en çok 10 saniye geç görülür. Eskiden bu bir saniyeydi.
**Dokunulmayanlar:** Android'in iki süreçten okunan ayar dosyası, açılıştaki önbellek temizliği ve masaüstünde anahtar dosyasının yeri; nedenleri sürüm kaydında.
**Etkilenen GEL, PR, sürüm ve test:** 0.87-test.3; `test_t5_bosta.py`, `test_t5_bagla_kilit.py`, `test_t5_yarim_dokum.py`, `test_t5_oda_ajanlari.py`, `test_t5_betik_yolu.py`, `test_t5_acilan_kapi.py`, `t5_pencere` ve `t5_ekran` tarayıcı senaryoları, `test/araclar.py`.
**İlgili sonraki iş:** Tur 6 (görünüş ve düzen), sahiple görüntü üzerinden.

## ADR-057 — 2026-12-30 — Meczup'un masası: Bugün'de bekleyen ve aksayan her şey sohbetin önünde
**Durum:** Kodda (Tur 5b). Tablette ve gerçek Gemini ile denenmedi.
**Kararı veren:** Sahip (30 Aralık 2026: "Meczup Atölye'nin yöneticisi, oradaki her şeyi eksiksiz bilmek zorunda, ondan habersiz kuş uçmamalı").
**Bağlam / sorun:** Kartı Meczup yazıp süzüyor, ama sohbette konuşan Meczup'un önüne bu liste konmuyordu: istemde yalnız devrettiği işler vardı. "Bugün'de bekleyen neler var?" denince iki paylaşım kartından haberi yoktu. Bildirimin ve sayacın kaynağı da (`owner_waiting.decisions`) Bugün'ün üç satır türünü saymıyordu. Aynı tabletin hata kaydından üç şey daha çıktı: gündem turu yarıda kalıyordu, hatalar yalnız kayıtta duruyordu, Sonraki tur kutusuna yazılım sürüm haberi doluyordu.
**Karar:**
1. **Tek kaynak:** `owner_waiting.decisions` Bugün'ün bütün onay satırlarını taşır (ajan görevi, üretim onayı, oda işi eklendi). Meczup'un istemi bu listeyi her sohbette taşır (`atolye_bilgisi.py`): ne olduğu, kartta ne yazdığı, neden getirdiği. Liste sorusu kayıttan cevaplanır, görüş ve neden modele kalır; hiçbiri dışarıda aranmaz.
2. **Kapılar satır satır:** korunan eserin hiçbir sözü, kitabın hiçbir dizesi bu yoldan modele gitmez; ortak bağlam kapalıysa ve selamda yalnız başlıklar gider; yorumu yazanın adı gitmez.
3. **Aksayanlar:** bu sürümde görülen hatalar, duran işler, yayın hataları, gece yedeği ve modelin hâli sade Türkçe. "Bir sorun var mı?" kayıttan cevaplanır. Üç kez görülen hatayı Meczup sohbette kendisi söyler; her hata bir sürümde bir kez.
4. **Aynı anda tek gündem turu:** arka plan turu ile elle başlatılan tur aynı haberi iki kez işlemez.
5. **Sonraki tur kutusu** haber değil öneri alır: Araştırmacı'nın bulgusu ancak Atölye'de ne değişeceği tek cümleyle söylenebiliyorsa girer; ek model çağrısı yoktur. Bulgunun kendisi Esin Atlası'nda kalır.
6. **Hata kaydı:** yoksayılan hata aynı bölümden geri açılır; GitHub'a giden hata ikinci kez iş açmaz.
**Alternatifler ve nedenleri:** Yalnız soru kalıplarını çoğaltmak yetmezdi: başka söyleyişte yine bilmeden konuşurdu. Ayrı bir "Meczup'a sor" ekranı yeni yük olurdu.
**Risk ve bedeli:** Sohbet istemi kart sayısıyla uzar (en çok 24 satır, 10'unun içi). Her gönderimi önizleyen kipte, önizlemeden sonra yeni kart düşerse gönderim yeniden onay ister.
**Etkilenen GEL, PR, sürüm ve test:** 0.87-test.3; `test_t5b_meczup_bilir.py`, `test_t5b_gundem.py`, `kayitlar` tarayıcı senaryosu.
**İlgili sonraki iş:** Tur 6 (görünüş ve düzen), sahiple görüntü üzerinden.

## ADR-058 — 2026-12-30 — Görünüş ve düzen: çizgi simge, toplanmış Ayarlar, aynı kalan ekran düzeni
**Durum:** Kodda (Tur 6). Tablette denenmedi.
**Kararı veren:** Sahip (30 Aralık 2026), her birinde bugünkü ekran ile önerinin görüntüsünü yan yana görerek.
**Bağlam / sorun:** Oda ve ajan işaretleri yazı tipi karakteriydi (◇ ⌁ ✷ ⌘): görünüşleri cihaza bağlıydı, odanın ne yaptığını anlatmıyordu. Dal üstündeki harfler çizimin içindeydi, tablet dikeyken ve ekran bölününce uzuyordu. Ayarlar'da on bir satır vardı, üçü ayar değildi.
**Karar:**
1. **Simgeler (Ö3, kabul):** odalar, ajanlar, eser türleri, Bugün ve Ayarlar sohbetteki simgelerle aynı kalemde çizilir; tek kaynak `web/simgeler.js`. Dal işaretleri çizimin üstünde ayrı durur: uzamaz, ada ve simgeye binmez, yer daralınca eşit aralıkla seyrelir. Düğme yazılarındaki renkli işaretler (✅ ✕ 🎬) kalktı.
2. **Mat yüzeyler (Ö3, istenmedi):** parlaklık, kabartma ve gölgeler olduğu gibi kalır.
3. **Ayarlar (Ö4, kabul):** üç başlık (Bağlantı · Meczup nasıl çalışsın · Atölye), yedi satır. Haftalık plan, Gündem ve Fırsatlar, Google raporları "Çalışma araçları"nda; Dosya biçimleri Yönetim'in içinde. Hiçbir pencere silinmedi, yeni düğme yok (603 öğe).
4. **Ekran düzeni (Ö2, olduğu gibi kaldı):** odaların açıldıkça yer değiştirmesi ve Meczup sohbetinin yatayda haritanın üstünde açılması sahibe gösterildi; "kalsın böyle" dedi. Yeniden önerilmez.
**Alternatifler ve nedenleri:** Komut paleti, Karar Masası ve gündüz kipi yeni özellik sayıldı, önerilmedi. Ekranları ana sahneye almak, haritanın en büyük parça olması kararıyla (22 Aralık) çelişirdi.
**Risk ve bedeli:** Yeni bir ajan ya da oda eklenince simgesi `simgeler.js`e yazılmalı; yazılmazsa kutu simgesi görünür, deneme düşer.
**Etkilenen GEL, PR, sürüm ve test:** 0.87-test.3; `t6_simge`, `t6_ayarlar`, `kayitlar` tarayıcı senaryoları.
**İlgili sonraki iş:** Tur 7 (kodu bölmek), davranış değişmeden.

## ADR-059 — 2026-12-30 — Tek model tıkanınca Atölye durmaz; kod bölünmedi
**Durum:** Kodda (Tur 7). Gerçek Gemini ile ve tablette denenmedi.
**Kararı veren:** Sahip (30 Aralık 2026: "Tamam yapalım ama buna kalıcı bir çözüm bulmak lazım").
**Bağlam / sorun:** Kurulu 0.87-test.2 ücretsiz işlerde yalnız Gemini 4 Hydrogen'i kullanır, yedeğe yalnız kota dolunca (429) ya da model yokken (404) geçer. Kasım ve aralıkta Google'ın geliştirici forumunda ücretsiz katmanda Hydrogen ve Flash için sürekli 503 ve zaman aşımı bildirildi; bir kullanıcının aynı anahtarla aynı dakikada yaptığı denemede yalnız Flash-Lite cevap verdi. Tur 1 sohbeti düzeltmişti; oda işleri ve arka plan geç kalan modelden yedeğe geçmiyordu.
**Karar:**
1. **Sohbetin son yedeği Flash-Lite:** Helium, Hydrogen ve Flash cevap veremezse o konuşur. Ücretli yol açıkken (kota dolması) eski karar geçerlidir: önce ücretli pay.
2. **İşler de geçer:** oda işi, gündem ve planlama çağrısı ücretsiz model geç kalınca Flash'a geçer; en çok iki model beklenir, ücretliye geçilmez. Dosya (ses, görüntü) taşıyan istek eskisi gibi tek modelde bekler.
3. **Tıkanan model beş dakika sona alınır:** kural artık yalnız sohbette değil, bütün ücretsiz çağrılarda.
4. Sohbette bekleme sırası 20, 15 ve 15 saniyedir (önce 20 ve 25).
5. **Kod bölünmedi (Ö1):** sahibe görünür faydası yok, kurulumdan hemen önce çalışan kodu yerinden oynatır. Büyük dosyada zaten iş yapılacağı zaman yalnız ilgili parça ayrılır.
**Alternatifler ve nedenleri:** Google'ın dışında bir yedek (başka sağlayıcı ya da ücretli anahtar) bütün Google modelleri tıkandığında tek çözümdür; hesap ve gizlilik kararı istediği için sahibe ayrıca sorulur.
**Risk ve bedeli:** Hiçbir model cevap vermezse sohbet en çok 50 saniye, iş en çok 180 saniye bekler. Flash-Lite'ın cevabı daha basit olabilir.
**Etkilenen GEL, PR, sürüm ve test:** 0.87-test.3; `test_t7_son_yedek.py`, `test_t1_sohbet_takilmasin.py`, `migrate_087.py`.
**İlgili sonraki iş:** Kurulum ve cihaz kabulü.

## ADR-060 — 2026-12-30 — Söylenecek somut bir şey yoksa model çağrılmaz
Durum: kabul
Kararı veren: sahip (“işe yaramayacak şey için kota dahi harcanmamalı”).
Bağlam / sorun: İlgisiz haberler “Atölye’nin gelişimi” diye ayrılıyor, oda her birine uzun ve zorlama bir yorum yazıyordu.
Karar: Gelişim hedefi, toplu okumada somut değişiklik cümlesi yoksa düşer. Yalnız gelişimle ilgili bulgu için oda çağrılmaz; o cümle kayıttır.
Alternatifler ve nedenleri: Yalnız istemi sıkılaştırmak çağrıları ve uzun yazıları sürdürürdü.
Risk ve bedeli: Model cümle yazmayı unutursa yararlı bir bulgu elenebilir; gelişim bulgusunda ikinci bir bakış ve ek kaynak yok.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.5; `test_t5b_gundem.py`, `test_l21_tek_tarama.py`.
İlgili sonraki iş: Tablette elenen ve kalan bulgulara bakmak.

## ADR-061 — 2026-12-30 — Dışarıdan geleni önce Python ayıklar
Durum: kabul
Kararı veren: sahip (30 Aralık 2026, 22:21).
Bağlam / sorun: Seçilen her bulguya, kartta ya da öneride yeri olmasa da oda yorumu yazılıyordu. Bekletilen öneri araya 30 haber girince kayboluyor, işe yarayan haber 14 gün sonra bulunmuyor, sahibin kararlarından yalnız modelin istemi yararlanıyordu.
Karar:
1. Kartta, öneride ya da bir işte yeri olmayan bulguya model çağrılmaz. Öneri sırasını korur; gündem haberi sonradan paylaşılmaz. Finans aynen sürer.
2. Seçilen bulgu ve Esin Atlası kasada kalıcıdır; eskiyen "yeniden doğrulanmalı" diye gelir.
3. Kesin olanı (aynı olay, bayat haber, ara sürüm notu, ne olduğu bulunamayan etiket) Python eler; emin olmadığını elemez.
4. Python sahibin kararlarını yerelde sayar ve örneğe benzerliğe bakar. Emin olduğuna model sorulmaz, kalanı toplu sorulur. Elenenlerin beşte biri yine modele gider: hiçbir alan toptan kapanmaz.
5. İş dışarıda adıyla değil konusuyla aranır, açık arşivler de sıradadır. Metni korunan eserden dışarı söz çıkmaz.
Alternatifler ve nedenleri: Konu listesiyle elemek Meczup'u bir alana kapatırdı. Hazır bir sınıflandırıcı modeli tablette ağırdır ve sahibin kararını bilmez.
Risk ve bedeli: Gündem haberi en çok bir saat geç sorulur. Benzerlik kelimeye bakar: aynı konuyu bambaşka sözlerle anlatan haber yine modele gider. Sahip karar verdikçe çağrının ne kadar azalacağı ancak tablette görülür.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_ayiklama_*.py`, `bir_gun.py`. L20'nin sürüm izlemesi daraldı: yalnız büyük sürümler modele gider.
İlgili sonraki iş: Tablette bir günlük çağrıya ve elenenlere bakmak.

## ADR-062 — 2026-12-31 — Onaylanan paylaşım geri alınır; kart yalnız yayımlanabilecek yere hazırlanır
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 02:29; dokuz kritiğin listesi önünde).
Bağlam / sorun: Sahip onayladığı paylaşımı takvimde ne düzeltebildi ne geri alabildi, tek yol iptaldi. Tek kart, bağlı olmayan üç platform için üç elle yayın kaydı açıyordu.
Karar:
1. Takvimdeki "İptal et" onaylanmış paylaşımda "Onayı geri al"dır: gönderi takvimden düşer, metniyle onaya döner. Sohbetteki "geri al / iptal et" aynı kapıdan geçer (`takvim_sohbet.geri_cek`). Metni değişen paylaşım yeniden onay ister; yalnız saati değişen istemez.
2. Meczup'un kartı, Atölye'nin kendisinin yayımlayabileceği yerlere hazırlanır; öyle bir yer yoksa bağlı olanlara, hiç hesap yoksa hepsine. "Paylaş" denen işte bağlı olmayan yer nedeniyle atlanır; sahip adını söylerse elle paylaşmak üzere hazırlanır. ADR-041'in aday listesini daraltır.
3. Modelin göremediği hiçbir şey görülmüş gibi yapılmaz: eklenen görsel modele gider, metni korunan eserinki gitmez.
Risk ve bedeli: Tablette kartın videosu yapılamadığından Instagram'a kart çıkmaz; sahip isterse adıyla söyler. Görselli söz Gemini'nin ücretsiz katmanında bir çağrıdır; o katmanın içeriği eğitimde kullanılabilir.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_takvim_sohbet`, `test_kart_yeri`, `test_paylasim_sozu`, `test_sohbet_gorseli`, `test_yayin_haberi`.
İlgili sonraki iş: Tablette gerçek hesapla bir paylaşımı geri almak ve yayımlamak.

## ADR-063 — 2026-12-31 — Yönetim ekranı kalktı
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 14:26: "Kaldır"). Kaldırılması önerilen ekranlar tek tek sorulur; bu birincisi.
Bağlam / sorun: Yönetim, Eserler'in, Yayın takvimi'nin, Bugün'ün ve Gelişim'in tekrarıydı.
Karar: Ekran ve düğmesi kalktı. Yalnız orada duranlar taşındı: kanalın son 28 günü ve Kabul sihirbazı bölümü (rapor, hata taslakları, baştan başla) Gelişim'e; sonucu gelmeyen müzik isteğinin uyarısı Meczup'un sohbetine (`music_generation.bildir`). Dosya biçimleri sayfası ve içindeki isteğe bağlı kullanım ölçümü tamamen kalktı. Kayıt silinmedi. `/api/yonetim` ve `/api/yetenekler` uçları kalktı; model bütçesi `/api/model-kullanimi`nden okunur.
Risk ve bedeli: Eser başına gider toplamı tek listede görünmez, eserin Muhasebe bölümünde durur.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `t6_ayarlar_browser.cjs`, `test_generation_safety`.
İlgili sonraki iş: ADR-064.

## ADR-064 — 2026-12-31 — Haftalık plan ekranı kalktı
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 15:19: "Kaldır").
Bağlam / sorun: Pencere, Bugün'deki tarihli işlerin adını ve gününü yeniden diziyordu; saat, platform ve metin yoktu, satırına dokunulamıyordu.
Karar: Pencere ve düğmesi kalktı, bir şey taşınmadı. Paylaşımlar Yayın takvimi'nin haftalık tablosunda, tarihli öteki işler Bugün'dedir. Rutinler'deki "Haftalık iş yükü" ayrı bir rutindir, ona dokunulmadı.
Risk ve bedeli: Yok; bilgi iki yerde de duruyor.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `t6_ayarlar_browser.cjs`, `test_l12_sabit_metin`.
İlgili sonraki iş: ADR-065.

## ADR-065 — 2026-12-31 — Gündem ve Fırsatlar penceresi kalktı, son günü Meczup söylüyor
Durum: kabul
Kararı veren: sahip (31 Aralık 2026: "YAP").
Bağlam / sorun: Pencere yalnız Fırsat takibi'ne götüren bir ara duraktı. Son gün hatırlatması Rutinler'e bağlıydı; Rutinler kapalıyken hiç çalışmıyordu. Haberden yakalanan fırsat tarihsiz kaydediliyordu, yani Rutinler açıkken de hatırlatılamazdı.
Karar:
1. Pencere kalktı. Düğmenin adı "Fırsatlar"; doğrudan Fırsat takibi'ni açar. Fırsat kayıtlarına dokunulmadı.
2. `opportunities.hatirlat` 7, 3, 1 gün kala ve son gün, 08–22 arasında, Meczup sohbetinde tek bildirim yazar. Her eşik bir kez söylenir (`firsat_haberi`). Rutinler'e bağlı değildir. `studio_automation` içindeki eski hatırlatma kalktı.
3. Haberde son başvuru günü açıkça yazıyorsa `opportunities.son_gun` onu kaydeder; tarih yoksa, geçmişse ya da iki ayrı tarih varsa boş bırakır. Haberden okunan tarihte Meczup "Başvurmadan önce tarihi kaynağından doğrula." der.
4. Süresi geçen kayıt silinmez; listenin altına iner ve "Süresi geçti" yazar.
Risk ve bedeli: Tarihi haberde yazmayan fırsat hatırlatılamaz.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_firsat_hatirlatma`, `test_anti_hallucination_and_handoff`, `test_l12_sabit_metin`, `t6_ayarlar_browser.cjs`. Yerelde bütün Python ve 78 ekran denemesi koştu. `test_gel025` sabit tarihi bugün 30 günü doldurduğu için düştü (bu işle ilgisiz), tarih bugüne bağlandı. Gerçek haber, tablet ve GitHub takımı denenmedi.
İlgili sonraki iş: ADR-066.

## ADR-066 — 2026-12-31 — Bugün'ün özeti sayaç göstermez
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 16:10: "yap").
Bağlam / sorun: Özet en çok altı satırdır. Dokunuş, teslim, harcama ve model çağrısı sayaçları iş çıkarmadan yer kaplıyordu; denemede "ücretsiz anahtarın projesinde faturalama açık" uyarısını ekrandan dışarı ittiler.
Karar:
1. Dokunuş, teslim ve model çağrısı satırları kalktı. Dokunuş kaydı haftalık otomasyon önerileri için sürer; model çağrısı sayısı Gelişim'dedir.
2. Harcama satırı yalnız aylık bütçenin %80'i geçilince yazar. Tutar her zaman Ayarlar → Kurallar ve kurulum'dadır.
3. "Bugün sakin" cümlesini `desk_overview.sakin` belirler: bekleyen, yürüyen iş ya da oda kartı varken yazılmaz (masa ve telefon). Eskiden sayaçlar gizliyordu; kaldırınca onay beklerken "sakin" diyecekti.
4. Özetin söyleyeceği yoksa kutusu çizilmez; Onay bekliyor bölümü üste çıkar.
Risk ve bedeli: Günlük dokunuş sayısı artık hiçbir ekranda yok.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_bugun_ozeti` (yeni), `test_m4_dokunus_dongusu`, `test_m2c_ogrenme_inisi`, `m4`, `m2c`, `haber_listesi` ve `yazi_ve_takvim` ekran denemeleri. Yerelde ilgili 42 Python dosyası ve 78 ekran denemesi geçti; bütün Python takımı ve GitHub takımı bu uçta koşturulmadı.
İlgili sonraki iş: ADR-067.

## ADR-067 — 2026-12-31 — Eser adı kutusu kalktı, ad sözle değişir
Durum: kabul (yol haritası 8'in "ad satırdan tek dokunuşla değişir" bölümünün yerine geçer)
Kararı veren: sahip (31 Aralık 2026, 17:03: "yap").
Bağlam / sorun: Atölye'nin ad verdiği her işin altında yazı kutusu ve "Adını değiştir" düğmesi duruyordu. "Bu eserin adını … yap" sözü ise adı değiştirmiyor, yeni iş açıyor ya da yazıyı düzeltmeye kalkıyordu.
Karar:
1. Kutu, düğme ve `chat_rename` ucu kalktı. Eserler'deki düzenleme duruyor.
2. `eser_adi` sözü modelsiz okur: adıyla anılan ya da konuşulan eserin adı değişir; hangisi belli değilse Meczup sorar. Kalıba uymayan sözü model anlayabilsin diye gizli kayıt satırına "eser adı" türü eklendi.
3. "geri al" eski ada döner. Ad sonradan bir daha değiştiyse dokunmaz, söyler.
4. Metnin içindeki ad ("kahramanın adı Ali olsun", "şarkının adını … yap") ve tarif ("daha kısa yap") eserin adı sayılmaz.
5. Eser planla birlikte açıldığı için, plan sürerken söylenen ad saklanır ve eser o adla açılır.
Risk ve bedeli: "şarkının adını … yap" modele kalır; gerçek Gemini'yle denenmedi.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_eser_adi` (yeni), `test_s12_tasarim`, `test_l6_eser_yapismasi`, `s25a_oda_secimi` ve `duran_is` ekran denemeleri. Yerelde bütün Python ve 78 ekran denemesi geçti; tablet ve GitHub takımı denenmedi.
İlgili sonraki iş: ADR-068.

## ADR-068 — 2026-12-31 — Takılan iş kendisi sürer; ücretli model yokken beklenmez
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 18:04 ve 18:06: "Ücretli model bağlı değilse orayı zorlamasın, beklemesin. Ücretsiz ile çalışsın"; "düzeni bozmayalım").
Bağlam / sorun: Tablette araştırma işi durdu, sahibe elle teslim formu ve "Engeli giderdim" düğmesi kaldı.
Karar:
1. Onaylanan öneri tek iş açar (`oneri_baslat`); masa, telefon ve bölüm panelinde aynı. İş başlayamazsa öneri yeniden karar bekler. Eskiden kalan el değmemiş kopyalar açılışta "Geri alındı" olur, silinmez (`source_research.kopyalari_kapat`).
2. Çıktı sınırına takılan iş cevabı 32.768 token sınırıyla bir kez kendiliğinden yeniden istenir; ücretsiz modelde 0 $, ücretlide bütçe içinde. Bütçe yetmezse ilk neden söylenir. Sohbet ve plan kendi sınırlarını korur.
3. "Yeniden dene" ve kendiliğinden deneme, "pending" kalmış adımın belirsiz istek kaydını da temizler; ilk deneme boşa gitmez.
4. Ücretli anahtar yokken Pro ve Danışman hiçbir yoldan istenmez, ücretsiz karşılığı kullanılır (`ucretsiz_karsilik`). Ücretli düzen duruyor; anahtar bağlanınca kendiliğinden geri gelir. Kitap metni kuralı değişmedi: ücretsiz modele gitmez, o iş bekler.
5. Oda ekranında haber başlıkları ("Son bulgular") yok; duran iş oda ve ajan kartında "Durdu" yazar.
6. "Çalışmanın durumu": iş, durduğu yer, biten adım sayısı, neden, "Yeniden dene", "İptal et". Bilgisayar istasyonu, onay ve düzeltme yolları duruyor; "Duraklat" kalktı.
7. Alttaki Meczup kutusu taşan yazıyı kendisi keser. Tabletteki taşma burada üretilemedi; tablette görülecek.
Risk ve bedeli: Kesilen her cevap bir ek ücretsiz istek harcar.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_oneri_tek_is` (yeni), `test_t2_yarim_metin`, `test_m1_hydrogen_hata`, `test_l20_oda`, `t8_tablet_ekrani` ekran denemesi. Yerelde bütün Python ve 78 ekran denemesi koştu; eski davranışı bekleyen iki Python, üç ekran denemesi uyarlanıp yeniden geçti. Gerçek Gemini, tablet ve GitHub takımı denenmedi.
İlgili sonraki iş: ADR-069.

## ADR-069 — 2026-12-31 — Kota beklemesi, açık oda sohbeti ve değişmeyen düzeltme
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 19:03: "Yap").
Bağlam / sorun: İncelemenin orta bulguları 3, 4, 5.
Karar:
1. Kota ya da model kapalıyken verilen işte Meczup bunu söyler (`model_hali.bekleme`); iş satırı saklanan "birazdan başlar" yerine o anki durumu gösterir.
2. Kotada bekleyen plan ve iş 1, 3, sonra 10 dakikada bir denenir; bir model cevap verince sırasını beklemeden sürer (`uyandir`, `model_geldi`). Günlük kota yenilenene kadar, 26 saat, vazgeçilmez. Öteki nedenlerde M26 aralıkları (10–160 dakika, 5 kez) değişmedi.
3. Açık oda sohbeti değişiklikte kendisi yenilenir. Sahip yazarken, seçerken ya da önizlerken beklenir, taslağı durur.
4. Düzeltme turunun yazısı öncekiyle aynıysa sonuç diye sunulmaz; Meczup değişmediğini söyler ve neresinin değişeceğini sorar (`chain_keeper.degismedi`). Dosyalı ya da seçimli sonuçta bu denetim yapılmaz.
Risk ve bedeli: Kota doluyken on dakikada bir geri çevrilen istek; ücret doğurmaz.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_bekletmeyen` ve `oda_sonucu` ekran denemesi (yeni). Yerelde bütün Python ve 79 ekran denemesi koştu; ekranda düşen üçü (ikisi bu işten, biri zamanlama) düzeltilip ya da yeniden koşulup geçti. Gerçek Gemini, tablet ve GitHub takımı denenmedi.
İlgili sonraki iş: ADR-070.

## ADR-070 — 2026-12-31 — Kısa kaynak adı ve kalan orta bulgular
Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 20:04: "Ayrıca kaynaklarda komple url yazmasını da engelleyelim, çok fazla yer kaplıyor"; önerilen altı işle birlikte).
Bağlam / sorun: Haber kaynağının adresi ekranda satırlarca yer kaplıyordu. İncelemenin orta bulguları 1, 7, 9, 10, 12, 13 açıktı.
Karar:
1. Ekrandaki metinde 48 harften uzun adres, sitenin adını taşıyan bağlantı olur (`adresliYaz`; Google Haberler adresi "Google Haberler"). Kayıtta, modele giden istemde ve düzenleme kutusunda tam adres durur. Kısa adresler olduğu gibi yazılır.
2. Bugün'de onay bekleyenler, Meczup'un özetinden ve piyasa kartından önce gelir.
3. Ayarlar ve Bugün açılınca açık oda sohbetinin üstüne çıkar.
4. "Şifre" yalnız sahibin kendi şifresinden söz edilince hesap ayarı sayılır.
5. Sonuç mesajı işin adını taşır; karar verilmiş işin raporunda "Sıradaki adım" ve "Karar" satırları gösterilmez.
6. Meczup'un hâlini anlatan sözü (kota, bekleme, "başlıyorum") işe çevrilemez.
7. Ne yapılacağı söylenmeyen söz ("yarın yapalım") iş sorusu açmaz. Sahip sorudan sonra başka söz söylediyse soru onaydan düşer, sohbette durur; arkadan gelen söz de bir iş istediyse ikisi de bekler.
Açık kalan: 13. bulgunun iki küçük parçası (iş satırında açılmayan odaların sayılması, cevaptaki "Sonraki tur önerisi" satırı).
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_orta_kalanlar` ve `kaynak_adresi` ekran denemesi (yeni). Tam Python ve ekran takımı yerelde koştu; düşen dört dosya (eski beklenti, art arda iki iş isteği, zamanlama) düzeltilip ya da yeniden koşulup geçti. Son düzeltmeden sonra yalnız ilgili dosyalar koştu.
İlgili sonraki iş: GitHub tam takımı ve kurulum kararı (sahibin).

## Yeni karar şablonu
```md

## ADR-071 — 2026-12-31 — Etiketi doğru anlamak ve neden konuşulduğuna bakmak

Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 20:08–22:08).

Bağlam / sorun: "#Susuzyaz" dizinin etiketiydi, Meczup kuraklık diye içerik hazırladı. Erzurum kazası için yazılan "başımız sağ olsun" 6 Şubat'a bağlandı (kartın kaydı görülmedi). Kod etiketin dört harften kısa sözünü atıyor, haberin gününe bakmıyordu.

Karar:

1. Etiket bütün sözleriyle aranır, bitişik yazılmış olsa da. Yalnız son üç günün haberi sayılır. İlk aramada uyan yoksa ötekine bakılır.
2. Haberler ayrı olaylardan söz ediyorsa Meczup hangi olay için konuştuğunu açıkça söyler; belli değilse susar.
3. Süzerken neden konuşulduğuna bakar. Dizinin, kanalın kendi tanıtımı ilgisini çekmez; gündemi meşgul eden gündelik konu hayata bağlanabiliyorsa çeker. Konu yasağı yoktur.
4. Bilim ve teknikte bir sorun anlatılıyorsa çaresi için yapılanlar da aranır (tek açık arama, 0 token).
5. Sahibin düzelttiği gerçek örnekler gündem isteminde durur (`karakter.ORNEKLER`). Hesap sorup sormayacağını olay belirler; bunun için kural konmadı.

Açık kalan: gerçek modelin bu örneklerle nasıl yazdığı ve bitişik, küçük harfli etiketin gerçek aramada ne bulduğu denenmedi. K12 (bildirilen hatanın GitHub'a gitmesi) sahibin kararını bekliyor.

Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_etiket_anlama` (yeni). Tam Python takımı yerelde geçti; ekran kodu değişmediği için ekran takımı yeniden koşturulmadı.
İlgili sonraki iş: gerçek Gemini'yle deneme, K12.

## ADR-072 — 2026-12-31 — Sahibin bildirdiği hata GitHub'a kendiliğinden gider

Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 22:37: "gitsin").

Bağlam / sorun: Sohbette bildirilen hata yalnız Atölye'nin kaydında kalıyordu; GitHub'a ancak kayıttaki düğmeyle gidiyordu ve Meczup bunu söylemiyordu (K12).

Karar:

1. Sahibin sohbette bildirdiği hata bir dakika bekler ("geri al" payı), sonra GitHub Issues'a gider. Kendi işçisi vardır (`bildirim_worker`).
2. Meczup gittiğini iş numarası ve adresiyle, gitmediyse nedenini bir kez söyler. Gidemeyen on dakikada bir yeniden denenir. Cevabı okunamayan gönderim yinelenmez.
3. Bildirimde sahibin tırnak içindeki sözü kalır (hatayı o anlatır); anahtar, e-posta ve uzun sayı ayıklanır.
4. Atölye'nin kendi yakaladığı hatalar ve sonraki tur fikirleri eskisi gibi sahibin dokunuşuyla gider.

Not: Sahip depoyu gizli yapacak. Gizli depoda sürüm denetimi için belirtece Actions ve Contents okuma izni de gerekir.

Açık kalan: gerçek GitHub'a gönderim denenmedi.

Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_hata_bildirimi` (yeni). Tam Python ve 80 ekran denemesi yerelde geçti.
İlgili sonraki iş: gerçek Gemini'yle deneme.

## ADR-073 — 2026-12-31 — İş satırı ve cevap sadeleşir

Durum: kabul
Kararı veren: sahip (31 Aralık 2026, 23:17: "yap").

Bağlam / sorun: 13. bulgudan kalan iki parça. İş satırı açılmayan odaları nedenleriyle sayıyordu; modelin "Sonraki tur önerisi:" satırı sahibe giden cevabın içinde duruyordu.

Karar:

1. İş satırı yalnız açılan odaları ve bekleme sırasını yazar. Açılmayanlar ve nedenleri planın kaydında durur.
2. İşaretli öneri kutuya düşer, cevaptan çıkar. Cevabın kendisi öneriyse (sahip bunu sormuştur) öneri kalır, yalnız işareti düşer.

Açık kalan: cevap akarken satır bir an görünebilir, cevap bitince kalkar.

Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_s20_s21_scope_and_errors`, `test_m2b_meczup_sureci`, `test_m3_sahibin_yolu`.
İlgili sonraki iş: GitHub tam takımı, sahibin onayıyla `main`.

## ADR-074 — 2027-01-01 — Meczup verdiği sözü tutar

Durum: kabul
Kararı veren: sahip (1 Ocak 2027, 00:32: "Bir yıl başı mesajı paylaşamadım"; "yap" onayının süren işi).

Bağlam / sorun: Meczup "odalara vereyim mi?" diye soruyor, "ver" cevabına "veriyorum" diyor ama iş açılmıyordu. Soruyu model kendi cümlesiyle sorunca Atölye onu bir teklif olarak görmüyordu; onay sözü de yalnız "evet, olur, başlat" idi. "… odalarına ver" emir sayılmıyordu. Sinirle söylenen "Aç lan artık" kendisi iş oldu. Güncel dalda denenen bütün sözlerde aynen üretildi.

Karar:

1. Meczup'un son cevabı iş teklifiyle bitiyorsa ("vereyim mi", "açmamı ister misin") sahibin onay sözü işi doğrudan açar (`meczup_intent.teklifim`, 0 token). İşin adı teklifin kendisidir, sahibin onay sözü değil; konuşma tarife eklenir.
2. Onay, bütün sözleri onaydan ibaret kısa sözdür; "neden hâlâ başlatmadın" da başla demektir. Koşullu söz ("ver ama…") onay değildir. Paylaşma ve silme teklifleri bu yola girmez.
3. "… odalarına ver" emirdir. Adı söylenen eser serbest sohbette de bulunur.
4. Model, açılmamış işi açılmış gibi söylerse söz sahibe gitmez: "Daha başlatmadım. Bunu iş olarak başlatayım mı?" (`bos_vaat`).

Açık kalan: gerçek Gemini'nin başka biçimde kurduğu vaat cümlesi kaçabilir.

Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_soz_tutar` (yeni).
İlgili sonraki iş: sahibin onayıyla `main`.

## ADR-075 — 2027-01-01 — Model bağlıyken ne istendiğine Meczup karar verir, işi kendisi başlatır

Durum: kabul
Kararı veren: sahip (1 Ocak 2027: "bunlar kalıp değil mi, Meczup'un hele ki model bağlıyken zaten anlaması gerekmez mi"; "ver tabi … şablon yok"; "kalıp yok").

Bağlam / sorun: ADR-074 sahibin onayını kelime listesiyle tanıyordu. Listede olmayan söz ("o dediğini işte") iş açmıyor, listeye benzeyen söz ("ver bakalım şimdi bir mola") gereksiz eser açıyordu; ikincisi denemede aynen görüldü.

Karar:

1. Model bağlıyken Meczup konuşmanın bütününe bakar ve kararını cevabının sonundaki gizli satırla verir (`⟦yap|iş|…⟧`, `düzelt`, `bitti`, `paylaş`, `sil`; `anlama.ELLER`, `eller_oku`). Atölye satırı uygular (`elinden_geleni_yap`), ekranda yalnız Meczup'un kendi cümlesi kalır. Satır çok satırlı ya da yarıda kesilmiş olsa da ekranda görünmez; yarıda kesilmiş düzeltme uygulanmaz. Modele eserlerin adları ve eldeki işler numarasıyla verilir. Ayrı bir niyet çağrısı yoktur.
2. Yeni iş, düzeltme ve kapatma sorulmadan yapılır; yeni iş "geri al" ile kapanır. Paylaşma ve silme satırı hiçbir zaman kendiliğinden uygulanmaz, sahibe sorulur.
3. Emin değilse kendi cümlesiyle tek soru sorar; "İş olarak başlatayım mı?" ve "Hangisini?" kalıpları bu yolda çıkmaz.
4. Model satırı unutup "odalara veriyorum" derse iş gerçekten açılır. ADR-074, 4. maddenin yerine geçer.
5. Oda ve ajan sohbetinde de aynıdır.
6. Kelime kuralları yalnız yedektir: model kapalı, kota dolu, ya da sahip "önce sor" ayarını açmışsa. Kuralda kalanlar: bekleyen sonuca açıkça söylenen "düzelt", "paylaş", "sil"; kayıt ve durum komutları; aynı işin tekrarı; "bunu görev olarak al".

Risk ve bedeli: açık emir de artık bir model cevabını bekler (eskiden kuralla hemen başlıyordu). Ücretsiz modelin gizli satırı ne kadar düzenli yazdığı tablette görülecek.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_soz_tutar`, `test_a1_ne_isteniyor`, `test_a13_emir`. Yedekteki kelime kurallarını sınayan eski denemeler `Atolye(kural=True)` ile koşar.
İlgili sonraki iş: sahibin onayıyla `main`.

## ADR-076 — 2027-01-01 — Kayıtta duran cevap modeli beklemez

Durum: kabul
Kararı veren: sahip (1 Ocak 2027: "model yoksa atölye hiçbir işe yaramayacak mı?"; "bu hataları düzelt").

Bağlam / sorun: Model kapatılıp denendi. Yalnız "göster" ve "ne bekliyor?" cevabı kayıtta olduğu hâlde modeli bekliyordu; "… yazısını onayla" hiç tanınmıyordu; model istemeyen kapak çizimine de "kota açılınca başlarım" deniyordu (iş aslında başlamıştı).

Karar:

1. Model kapalıyken yalnız "göster / getir / oku" son gelen sonucu kayıttan gösterir; "ne bekliyor?" bekleyenleri sayar. Oda sohbetinde de aynıdır (`anlama.kisa_goster`).
2. "onayla" bekleyen sonucun onayıdır; "onaylama" değildir.
3. Model istemeyen iş (Ressam'ın çizimi, odanın kendi kaydı) kota doluyken "başlıyorum" der.
4. Model bağlıyken Meczup metni `⟦yap|göster|no|⟧` ile kayıttan getirtir; kendisi yazmaz.

Doğrulanan: "Eşik"e verilen yazı işi ücretsiz modelle yalnız planlanır, yazımı durur; eserdeki dizeler denemede ücretsiz modele gitmedi. Eserde hiç dize yokken de durur (Ses ve Yankı serisinden sayıldığı için); koruma gevşetilmedi.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_soz_tutar`.
İlgili sonraki iş: sahibin onayıyla `main`.

## ADR-077 — 2027-01-01 — İş söylenen esere gider; kota haberi işle ilgisiz kayıt dizmez

Durum: kabul
Kararı veren: sahip (1 Ocak 2027, 15:16–15:18 tablet görüntüleri, 0.87-test.3; "bunlara da bak").

Bağlam / sorun: "Merhaba eseri için … odalarına ver" denen iş, kayıtta "Merhaba" olmadığı için az önce konuşulan başka esere bağlandı; yazar sahipten iki konunun ilişkisini sordu. Aynı kusur ADR-075'in kodunda da üretildi. Kota haberi "Merhaba" adlı filmleri, platform gündemini ve bağlı hesapları dizdi, iki kez geldi. Sahibin "… emin misin?" sorusu ders sayılmıştı.

Karar:

1. Sahibin ya da modelin söylediği ad kayıtta yoksa iş o adla yeni esere açılır; konuşulan esere bağlanmaz. Model yeni iş için "yeni" yazar.
2. Yeni eserin adı talimatın tamamı değil, söylenen addır ("Merhaba eseri için …" → Merhaba). Uzun ad kelimenin ortasından kesilmez.
3. Eserin ve odaların adı konu sayılmaz; açık kaynakta aranmaz.
4. Kota haberinde platform gündemi ve hesap listesi yoktur; aynı talimat için haber bir kez gelir.
5. Soru ders değildir; daha önce deftere girmiş sorular da okunmaz. Kayıt silinmez. "Daha kısa yazar mısın?" istektir, derstir.
6. İş satırında model adları ve anahtar ayrıntısı yerine neden yazar: "Ücretsiz kota doluydu".

Önceki kararlarla bu dalda kapanmış olanlar: 429'da beş denemede vazgeçme (ADR-069), odadaki "Son bulgular", alttaki kutunun taşması, aynı onaydan kalan "Açık" kayıt (ADR-068).
Karar bekleyen: aynı gün aynı konuda (ör. aynı gündem etiketinin iki hâli) iki ayrı paylaşım kartı açılabiliyor.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_tablet_0101`, `test_duran_is_haberi`.
İlgili sonraki iş: sahibin onayıyla `main`.

## ADR-078 — 2027-01-01 — Biçimi de Meczup seçer; anket gerçek anket, Instagram'a görsel ve hikâye

Durum: kabul
Kararı veren: sahip (1 Ocak 2027: "ajanlar kendi platformlarının gündemine göre içerik önerecekti ve bu bazen oylama, etkinlik vs de olabilir"; "evet tabi yapalım").

Bağlam / sorun: 16 Aralık kararının yarısı yapılmıştı. Yer ve söz Meczup'undu, biçim hep listedeki ilk biçimdi: X'te düz söz. Anket hiç seçilmiyor, elle yazılsa düz yazı gidiyordu. Instagram tablette (FFmpeg yok) aday bile değildi; kart görseli yalnız indiriliyordu. Meta izinleri belirteç cevabında yazmadığı için hiç kaydedilmiyordu; Facebook Sayfası gönderisi de bu yüzden hiç açılmıyordu.

Karar:

1. Meczup her platform için biçimi de seçer: düz söz, anket, etkinlik; Instagram'da görselli gönderi, hikâye, soru kutusu. Sıra, oran ve şablon yoktur; seçim okunamazsa düz söz kalır (`bicim.py`).
2. X ve Threads'te anket gerçek anket olarak gider (2–4 seçenek, en çok 25 harf, bir gün). Metin yeniden yazılırsa seçenekler düşmez.
3. Instagram, Sayfası ve `pages_manage_posts` izni olan bağlantıda yeniden adaydır. Görsel, yayımlanmamış geçici Sayfa fotoğrafı olarak yüklenir, Instagram onu oradan alır.
4. Soru kutusu çıkartması dışarıdan eklenemez: görsel hazırlanır, sahip elle paylaşır. Kart bunu söyler.
5. Etkinlik, güven açık olsa da sahibe sorulur; sahibin adına çağrıdır. Gün ve saat sözü verilmez.
6. Instagram görselinde yalnız söz ve "Meczup" imzası vardır; "günlük not", platform adı yazmaz. Sahip onaylarken sözü düzeltirse görsel de yeniden çizilir.
7. Görsel, Atölye ekranı açıkken çizilir. Çizilmediyse yayın iki dakika arayla, en çok altı saat bekler; sonra nedeni yazılır.
8. Meta'nın verdiği izinler `me/permissions`'tan okunur; eski bağlantı için sahip yeniden bağlamadan tamamlanır. İzin verilmemişse Instagram aday olmaz.

Risk ve bedeli: Gerçek Meta, X ve Threads ile denenmedi; gövdeler resmî belgelere göre yazıldı ve taklitle doğrulandı. Gerçek modelin ne sıklıkta anket ya da etkinlik seçeceği bilinmiyor.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_bicim`, `test_c8_cizim`, `test_t4_meta_bagla`.
İlgili sonraki iş: "yapıldı" denen eski kararların çalıştırılarak denetlenmesi.

## ADR-079 — 2027-01-01 — Meczup kendiliğinden çalışan işlerin hâlini bilir; yorum okuma sessiz kalmaz

Durum: kabul (30 Aralık'taki "ondan habersiz kuş uçmamalı" kararının eksik kalan yarısı)
Kararı veren: sahip (30 Aralık 2026); 1 Ocak'taki "yapılmış işler bile eksik çıkıyor" sözüyle yapılan [denetimde](incelemeler/2027-01-01-karar-denetimi.md) bulundu.

Bağlam / sorun: Ekranlar kalktıkça (ADR-063–066) kayıt yalnız Meczup'tan sorulur oldu; ama gece yedeği, sürüm, yorumlar, platform gündemi, tarama, güven ve telefon onun isteminde yoktu. Yetenek satırı ADR-039'dan beri yanlıştı ("X → Threads aynı onayla"). Yorumlar her hesapta dakikada bir okunuyordu (Instagram'da turda altı çağrı); okunamayınca hiçbir yerde yazmıyordu. "Instagram'da paylaş" denen yazı, görseli Atölye çizebildiği hâlde geri çevriliyordu.

Karar:

1. Meczup'un isteminde `atölyenin_hâli` durur: yedi konu, her biri tek satır (`atolye_bilgisi.atolyenin_hali`). Model yokken aynı satır doğrudan cevaptır.
2. Paylaşım yeteneği bağlantının o anki hâlinden yazılır; elle yazılmış eski cümle kalktı.
3. Yorumlar 15 dakikada bir, X'te saatte bir okunur (X okumayı ücretlendirir). Onaylanmış yanıt beklemez.
4. Üst üste üç kez izin, plan ya da sınır yüzünden okunamazsa Meczup nedenini bir kez söyler. Ağ yokluğu sayılmaz.
5. Sahibin "Instagram'da paylaş" dediği yazının görselini Atölye çizer: üstüne ilk cümleler, açıklamaya metnin tamamı gider.

Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_ne_olup_bittigi`, `test_bicim`.
İlgili sonraki iş: sahibin onayıyla `main`.

## ADR-080 — 2027-01-01 — Ücretsiz modele kitabın az bir payı gider; aynı konu tek karttır

Durum: kabul (ADR-030 ve SON_HAL 6e'deki "kitap metni ücretsiz modele gitmez" kuralını değiştirir)
Kararı veren: sahip (1 Ocak 2027, 21.54: "eserlerimin tamamı çıkmadığı sürece sorun yok, örn. %20–30'u çıkarabilir ya da ihtiyaca yönelik bir özeti, anlattığı şey, üslubu"; aynı konu için "önerine katılıyorum").

Bağlam / sorun: Eşik ve serinin bütün yazı işleri ücretli modeli bekliyordu; içinde dize olmayan tanıtım yazısı da. Aynı gündemin iki etiketi iki ayrı kart açıyordu.

Karar:

1. Art arda her beş dizeden biri açıktır. Hangisi olduğu dizelerden belirlenir: kaç çağrı yapılırsa yapılsın aynı dizeler gider, toplam büyümez. Sürümler arasında bir yerde kapalı olan dize kapalıdır.
2. Kalan yerlere `[…]` yazılır; model eksik dizeyi tamamlamaz. Metnin tamamını isteyen iş (düzelti, çeviri, altyazı) "TAM METİN GEREK" der ve ücretli ya da yerel modeli bekler. Bölüm çevirisi ve seslendirme modele sorulmadan bekler.
3. Ücretli anahtar varsa düzen değişmez. Kitaptan mı bilinmeyen dosya yine sorulur. Kamuya çıkan dize sınırı değişmez.
4. Sohbete kitap şiiri yapıştırılırsa Meczup konuşur, ama tamamını görmediğini söyler.
5. Gündem yazılırken son üç günün kartları Meczup'un önündedir. Aynı konuysa bekleyen kartı yeni bilgiyle baştan yazar; yeni sözü olmayan platformun metni kalır. Onaylanmış konuda ikinci kart açılmaz. Aynı konu olup olmadığına model karar verir. Eski kart `birlesti` olur, ret sayılmaz.

Risk ve bedeli: Kitabın başka dile çevrilmiş dizesi tanınmaz. Ücretsiz Gemini'nin "TAM METİN GEREK" demeyi ve aynı konuyu ne kadar iyi tanıdığı gerçek modelle denenmedi.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_a9_kitap_korumasi`, `test_yer_secimi`, `test_m3_soru2_ucretsiz_onay`.
İlgili sonraki iş: ADR-081.

## ADR-081 — 2027-01-01 — Paylaşım kartı okunur

Durum: kabul
Kararı veren: sahip ("pencereyi açıyorum sanki kaotik ve göz yoran bir ortam"; "X için önerdiği metni okumak için yavaş yavaş aşağı inmek gerekiyor").

Karar:

1. Kartta önce başlık, neden ve metinler vardır. Hazırlayan, kaynak, güven ve oda adımları "Ayrıntı"dadır. Hassas konu açıkta yazar.
2. Yazı kutusu metni kadar uzar, pencerenin enini kullanır; içinde kaydırılmaz. Aynı kural öteki pencerelerdeki yazı kutularında da geçerlidir (sohbet kutusu hariç).
3. Düzeltme, yayın zamanı, ret ve onay altta hep görünür.

Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `paylasim_karti_browser.cjs`, `living_automation_085_browser.cjs`. 1280×800 ve 800×1232 ekranda bakıldı; tablette denenmedi.
İlgili sonraki iş: müzik kesme ve dikey videonun tablette yapılması; sahibin onayıyla `main`.

## ADR-082 — 2027-01-02 — "Bilgisayar yapar" denen ses ve video işini açık tablet ekranı yapar

Durum: kabul
Kararı veren: sahip (1 Ocak 2027, 23.45: "ne eksikse ekle, zaten yaptığımız şeyler bunlar"; "eksik olanı yap, çalışanı bozma").

Bağlam / sorun: Müzik kesme ve katman, ses düzeyi, kayıtlar arası boşluk ve dikey kesit FFmpeg istiyordu; eşli bilgisayar olmadığı için hiçbiri yapılmıyordu. Hazır bir videoya altyazı eklemek hiç yoktu.

Karar:

1. Kuyruk, teslim ve geri alma aynen kalır. İşi yapan değişir: eşli FFmpeg'li bilgisayar yoksa açık Atölye ekranı alır (`web/ekran-istasyonu.js`).
2. Video kaydı gerçek zamanlıdır. Ekran beş saniye boştaysa başlar; dokununca ya da ekran kapanınca bırakılır, sonra baştan alınır. Bu bırakma hata sayılmaz.
3. "Videoya altyazı ekle", "dikey yap", "0:10-0:40 arasını kes": eserdeki videoya uygulanır (`hazir_video.py`). Eserde altyazı dosyası varsa o kullanılır; yoksa ses dökülür, istenen dile çevrilir. Yanlış duyulan söz "düzelt" ile değişir, özgün video yerinde kalır.
4. Müzik çıktısı 48 kHz WAV'dır. Suno için küçültme MP3 değil, 20 MB'ın altında tek kanal WAV olur.

Bulunup düzeltilen: model yokken "Bunu iş olarak başlatayım mı?" sorusuna "evet" denince adı geçen eser yerine yeni eser açılıyordu.

Risk ve bedeli: Tablet WebView'inin kayıt biçimi (MP4 ya da WebM) ve hızı gerçek cihazda görülmedi; yavaşsa küçük kareyle yeniden alır. Döküm sınırı altı dakika, video on dakikadır. ComfyUI ile yerel görsel üretimi bilgisayar ister.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_hazir_video`, `ekran_istasyonu_browser.cjs`, `test_gel026_d4_istasyon`.
İlgili sonraki iş: ADR-083; tablette deneme.

## ADR-083 — 2027-01-02 — Hesabın ajanı profil ayarını önerir, onayla kendisi değiştirir

Durum: kabul
Kararı veren: sahip (1 Ocak 2027: "her ajan kendi bağlı olduğu mecranın ayarlarını yapabiliyor mu … bana neyi neden yaptığını açıklar ve onay ister").

Karar:

1. Ajan hesabın şimdiki ayarını okur, model gerçekten eksik olanı nedeniyle önerir. Hesaba ayda bir bakılır; sahip sohbette isteyince hemen.
2. Bugün'de ayar ayar "şimdi, yeni, neden" görünür. "Uygula" platformda değiştirir, "Geri al" eskisini geri yazar. Platform reddederse nedeni söylenir, öneri bekler.
3. X: ad, tanıtım, site, yer. Facebook Sayfası: hakkında, açıklama, site. YouTube: kanal açıklaması, anahtar kelimeler, ülke. Öteki ayarlar silinmez.
4. Instagram, Threads ve TikTok profil metnini uygulamalara açmaz; metin hazır gelir, sahip yapıştırır.
5. Parola, güvenlik, gizlilik, kullanıcı adı ve ödeme ayarına dokunulmaz.

Risk ve bedeli: Gerçek platformda denenmedi. Facebook ek izin (`pages_manage_metadata`) ister; bu izin yalnız bir ret sonrasındaki ilk yeniden bağlanmada istenir ki Meta uygulamasında tanımlı değilse bağlanma bozulmasın.
Etkilenen GEL, PR, sürüm ve test: 0.87-test.6; `test_hesap_ayari`.
İlgili sonraki iş: sahibin onayıyla `main`, tablette deneme.

## ADR-0XX — YYYY-AA-GG — Başlık
Durum: öneri / kabul / geçersiz kılındı
Kararı veren:
Bağlam / sorun:
Karar:
Alternatifler ve nedenleri:
Risk ve bedeli:
Etkilenen GEL, PR, sürüm ve test:
İlgili sonraki iş:
```
