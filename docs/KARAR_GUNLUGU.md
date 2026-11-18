# Kalıcı mimari ve proje karar günlüğü

**Kural:** Kararı değiştirmek gerektiğinde eski kaydı silme; yeni bir tarihli ADR kaydı ekle, önceki kararı `superseded` olarak işaretle. Kullanıcının kararını teknik uygulamanın varsayımıyla karıştırma.

## ADR-001 — 2026-11-17 — GitHub kalıcı proje merkezi
**Durum:** Kabul edilmiş proje çalışma tercihi.  
**Karar:** Kaynak kodu, sürüm durumu, ürün kimliği, mimari, görevler, teknik kararlar ve kabul sonuçları özel GitHub deposunda sürümlenir. Her araç `docs/00_BASLA.md` ve `project-state.json` ile başlar.  
**Gerekçe:** Çok uzun sohbetlerin bağlamı taşınamıyor; herhangi bir araçtan devam etmek mümkün olmalı.  
**Sonuç:** Sohbette kalmış karar GitHub'a aktarılmadıkça kalıcı proje kararı sayılmaz.

## ADR-002 — 2026-11-17 — `main` son bilinen çalışan kaynak, geliştirme ayrı PR
**Durum:** Kabul edilmiş.  
**Karar:** `main` 0.64-test.1 ile eşleştirildi; eski v55 `archive/main-v055-before-v064-20261117` dalında korundu. Riskli geliştirme, sürüm yükseltme ve geçişler ayrı dal/PR'da hazırlanır.  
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
**Kullanıcı kararı:** Kendi 11 sayfalık Word analizindeki eksikleri kalıcı GitHub kaydına geçir ve uygulanabilirlerini yeni ayrı dalda geliştir. Orijinal Word dosyası depoya taşınmadı; [GEL-005 matrisi](gelistirmeler/GEL-005-ACIK_ISLER_MATRISI.md) içerikteki 8 bölümü takip eder.  
**Sürüm:** 0.64 `main` kurulu imzalı kalır. Önceki 0.65-test.1 beceri PR #19 birleşmez. `feature/GEL-005-rehber-esin-karar-066` bu dalın üzerine kurulu 0.66-test.1 **kaynak/imzasız adaydır**. Daha önce GEL-002'ye 0.65 denmiş olması tarihsel kayıt olarak görünür; birleşme kararı sonraki Codex+insan kabulünde.  
**Kodlanan sınır:** Meczup'un isteğe bağlı kişisel Rehber profili ve oda sürümü; Tasarı/Araştırmacı atomik kaynak/esin kayıtları; gelişim/karar kanıt defteri. **Hiçbir beceri yeni araç kullanma hakkı veya canlı üretim yetkisi kazanmadı.**  
**Açık işler:** 0.64 GEL-001 gerçek eser/yedek/telefon kabulü, 0.66 fiziksel cihaz, eski PR #2–#9 fark incelemesi, harici sağlayıcı/medya/OCR/ekip/finans/ticari ayrı kapsam.  
**Birleştirme:** main'e doğrudan push ve otomatik merge yok. İmzalı APK/parola/özel eser GitHub'a girmez. Codex bağımsız test/güvenlik ve sürüm kapsamı incelemesi kullanıcı onayı olmadan birleşmeye yol açmaz.

## ADR-019 — 2026-11-18 — Codex erişimi açılana kadar izole hazırlık, ardından bağımsız inceleme
**Kullanıcının kararı:** Codex 21 Kasım 2026 Cumartesi gününe kadar kullanılamıyor. O zamana kadar mümkün olan eksikler ve geliştirmeler **ayrı geliştirme dalında** kod, test ve devir kaydıyla hazırlanacak. Codex açıldığında tüm adaylar bağımsız biçimde analiz ve denetimden geçirilecek; hatalar düzeltilerek main'e birleştirme hedeflenecek.
**Güvenlik/teslim sınırı:** Bu karar sınırsız API çağrısı, para harcama, gerçek yayın, canlı işlem, uygulama imzası veya kurulu cihaz verilerinin değiştirilmesi izni değildir. Main'e doğrudan push yok; PR zinciri #19 → #21 → #23 → GEL-007. Codex sonucunu ve CI/kullanıcı kabulünü görmeden otomatik merge yok. Kullanıcı gerçek cihazla ilgili gereken kabulü yapar.
**GEL-007:** Oda kapsamına aykırı merkezî görev atamalarını ve tekrar denemede bozulan doğrudan rota kaydını onarır. Kişisel/ticari ürün sınırı ADR-017 korunur. Diğer 29 kayıt, kaynak ve dış bağımlılık durumuna göre ayrı iş kalır.

## ADR-020 — 2026-11-18 — Gerçek oda modeli ücretli ve yalnız açık seçimle çalışır
**Karar kaydı / tasarım:** Kullanıcı ajan ve odaların gerçekten çalışmasını, Cumartesi Codex denetimine dek eksiklerin kodlanmasını istedi. Ek oda Gemini denetimi varsayılan **kapalıdır**: görevi onaylayan kullanıcı, buna ilişkin ayrı model/görev bağlamı, yaklaşık maliyet belirsizliği ve gizlilik etkisini HMAC önizlemesinde görür. Ana/oda görevleri ek gerçek denetimi seçebilir; doğrudan ajan görevine gizlice Meczup veya başka ücretli model çağrısı sokulmaz. Sağlayıcı durumu belirsizse aynı task otomatik ücretli tekrara zorlanmaz. Bu yalnız metin kalitesi denetimidir, gerçek medya dosyası inceleme veya otonom araç çalıştırma iddiası değildir.
**GEL-008:** `docs/gelistirmeler/GEL-008-gercek-oda-denetimi-069.md`; Codex, gerçek hesap, cihaz ve main kabulü açık.

## ADR-021 — 2026-11-18 — Sohbette açık talimat komutu yalnız taslak açar
**Kullanıcının isteği:** Meczup'la konuşup bir konuda anlaşınca “bunu talimat olarak al” diyebilmek; her cümleyi kendiliğinden talimat saymamak. **Uygulama:** Açık olumlu ifadeler yalnız son yerel konuşmadan düzenlenebilir görev taslağı açar; olumsuz/alıntı/olağan konuşma tetiklemez. Bu komut dış modele ayrıca ücretli çağrı yapmaz, `/api/gorev` çağırmaz; kullanıcı ayrıca formu gönderir. Gerçek Gemini sohbeti bağımsız ve mevcut izinli yolda kalır. GEL-009, 0.70 ayrı dal/PR; gerçek MatePad kabulü açık. Ticari onboarding yok (ADR-017).

## Yeni karar şablonu
```md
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
