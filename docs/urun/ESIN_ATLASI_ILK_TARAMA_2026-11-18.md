# Atölye Esin Atlası — ilk kaynak taraması (18 Kasım 2026)

> **Tür:** Araştırma ve esin kataloğu; **uygulanmış özellik veya kodlama onayı değil**. Bu katalog, gelecekte büyütülebilecek **kaynak → tekil fikir → mevcut Atölye karşılığı → küçük deney → kanıt → karar** dizisinin ilk örnekleridir. Sayısal büyüklük hedefi değil, seçme ve sınama kalitesi önemlidir.
>
> **Ürün:** Yalnız **kişisel Meczup Atölye** geliştirilir. Ticari fikirler `docs/urun/TICARI_URUN_ETKI_GUNLUGU.md` içinde belgesel hipotez olarak kalır.
>
> **GitHub kuralı:** Bu rapor **ayrı araştırma dalındadır; uygulama kodu değişmedi.** PR incelemesi/kullanıcı kararı öncesi `main`e birleştirilmez. GitHub Free'de özel depo `main` teknik olarak protected değildir.
>
> **İnceleme yöntemi ve sınırı:** 18 Kasım 2026'da ürünlerin resmî GitHub kaynakları, proje/açık kaynak belgeleri, bazı YouTube sonuçlarının açıklamaları ve X/Reddit topluluk tartışmaları tarandı. Projeler bu incelemede kurulmadı, MatePad'de çalıştırılmadı veya lisans açısından tam hukuki incelemeden geçirilmedi. Topluluk paylaşımları anekdottur, başarı kanıtı sayılmaz. **Binlerce kaynak incelendiğini iddia etmiyoruz**; bu ilk seçki genişleyebilir.

## 0. Bizde gerçekten mevcut olan ve yeniden yazılmayacak çekirdek

`main` üzerindeki `docs/MIMARI_HARITASI.md`, `docs/PROJE_PUSULASI.md`, `docs/gelistirmeler/GEL-002-065-rehber-oda-taslagi.md` ve kaynak:
- `tablet/sunucu/atolye.py`: Meczup görev yönlendirme, uzman katkıları, sonuç/onay kartı, sohbet/görev API'leri.
- `tablet/sunucu/company_ops.py`: üç giriş yolu; Meczup'tan uygun odaya, belirsizlikte Tasarı'ya yönlendirme; aşamalı şirket/ekip işi.
- `tablet/sunucu/workspace_tools.py`: `ROOMS['Tasarı'] = ('Proje Yürütücüsü', 'Araştırmacı')`, eser/oda/ajan kapsamı, konuşma/hafıza, yöntem.
- `tablet/sunucu/project_center.py` ve teslim modülleri: eser, dosya, sürüm, onay, kaynak ilişkileri.
- `tablet/sunucu/production.py`, `paid_requests.py`, `model_usage.py`: ücret/izin/sonuç farkındalığı; varlığını gerçek canlı entegrasyonla karıştırma.
- Kayıtlı durum: `0.64-test.1` MatePad'de açıldı; **GEL-001 gerçek eser/telefon/yedek geri yükleme kabulü açık**. Yeni önerileri kabul edilmiş özellik sayma.

**Gözlem:** Tasarı zaten fikir ve proje geliştirme yerimiz. Esin araştırması Tasarı için bir **kaynak ve kanıt işleme yöntemi** olarak düşünülmeli; yeni “Fikir Odası” veya ikinci Meczup gerekmiyor.

## 1. Dış kaynak atlası — tek ürünü kopyalama değil, işe yarayan çekirdek fikir

### A. Aynı türden iş merkezleri / çok ajanlı çalışma
| Kaynak | İncelenen gerçek özellik/yaklaşım | Atölye'ye alınabilecek **küçük** fikir | Uygulama/inceleme durumu |
|---|---|---|---|
| [Valuz OSS](https://github.com/valuz-ai/valuz-oss) | Yerel odaklı, roller/araçlar ve projeye bağlı ajan masası | “Görev neden şu odada?” açıklaması; tek ekranda eser/rol/teslim bağlamı | Aday; proje yaşı ve test kanıtı ayrıca ölçülmeli |
| [OpenLoaf](https://github.com/OpenLoaf/OpenLoaf) | Proje merkezli, çok modelli, ajan/araç/bağlam yönlendirmesi | Ana masadan ilgili odaya **bağlamı kaybetmeyen geçiş** | Masaüstü ağırlığı; kopyalama değil UX fikri |
| [Open Creative Agent](https://github.com/pipixia-labs/open-creative-agent) | Sohbet rayı + görsel tuval üzerinde üretim ve karşılaştırma | “Karşılaştırılabilir varyant panosu” ve üretim planıyla aynı ekranda ilişki | *Source-available* lisansını doğrulamadan kod alma |
| [Orbit Agent Workbench](https://github.com/gaowei90098-creator/orbit-agent-workbench) | İş sözleşmeleri/planlar/ajan devri; sağlayıcı kotası bitince diğerine devam etme hedefi | **Devir paketi:** hedef, dosya kapsamı, yapılanlar, test kanıtı, engel; başka araca taşınabilir | İddia/kod incelemesi ayrı gerekli |
| [Open WebUI](https://docs.openwebui.com/features/workspace/knowledge/) | Yeniden kullanılabilir bilgi koleksiyonları, dosya bağlamı ve araç ekleme | Meczup'un iş hakkında **kaynaklı** yanıt vermesi, tüm arşivi körlemesine istememesi | Komple platform ağır; seçici fikir |

### B. Hafıza, eski hatayı tekrar etmeme, kararın kaynağı
| Kaynak | İncelenen çekirdek | Atölye'deki özgün karşılık | Öncelik |
|---|---|---|---|
| [PROJECTMEM](https://github.com/riponcm/projectmem) / [makale](https://arxiv.org/abs/2606.12329) | Deneme, hata, düzeltme ve kararları **eklemeli olay dizisi** olarak saklayıp sonraki araca tekrar göstermesi | “Bunu daha önce neden yapamadık?” / başarısız denemeye uyarı / kurtarma izi | **Yüksek** |
| [Letta / MemGPT yaklaşımı](https://github.com/letta-ai/letta-code/blob/main/src/agent/prompts/letta_local_memfs.md) | Aktif kısa bellek, aranabilir geçmiş, büyük arşiv ayrımı | Meczup için *şimdi gerekli / eser geçmişi / genel karar* katmanlarını ayırma | **Yüksek** |
| [Graphiti](https://github.com/getzep/graphiti) | Zamanla değişen bilgi, kaynak ilişkisi, geçerlilik tarihleri | Bir kararın **hangi tarihte doğru olduğu**, hangi sürüm/kanıta dayandığı; eski öneriyi güncel diye kullanmama | Yüksek kavram; motor şimdilik ağır |
| [Mem0](https://github.com/mem0ai/mem0) | Kullanıcı/oturum/ajan hafızası katmanları ve değerlendirme yaklaşımı | Kullanıcı onaylı tercihleri ajan özetinden ayırma; **hafıza hata testleri** | Orta; ürünün benchmark rakamlarını aynen Atölye'ye taşımama |
| [Reddit: kalıcı bellek deneyimi](https://www.reddit.com/r/ChatGPT/comments/1v87kcw/i_spent_15_years_giving_my_ai_a_persistent_local/) | Bir geliştiricinin notlarına göre aşırı çoklu-ajan yapıları yerine dar bağlam yararlı olabilir | Yeni ajan açmadan önce “mevcut bir ajan + doğru bağlamla çözülüyor mu?” sorusu | Anekdot; kontrollü test gerek |

### C. Onay, kesinti sonrası devam, görev güvenliği
| Kaynak | Çekirdek fikir | Bizdeki uygulanabilir mikro-ders | Öncelik |
|---|---|---|---|
| [LangGraph Checkpoints / Interrupts](https://github.com/langchain-ai/docs/blob/main/src/oss/langgraph/interrupts.mdx) | Bir iş onay beklerken kalıcı iş durumunun korunması ve aynı noktadan devam etmesi | Uygulama kapandı → **aynı iş, aynı sürüm, tekrar ücretli çağrı yok** | **Çok yüksek** |
| [Flowise AgentFlow](https://github.com/FlowiseAI/FlowiseDocs/blob/main/en/using-flowise/agentflowv2.md) | Görsel düğüm dizisi, geçici akış durumu, insan kararı ile devam | Tasarı'dan işe geçişin basit **adım çizelgesi**; kullanıcı durduğu yeri görür | Orta |
| [n8n Human Review](https://github.com/n8n-io/n8n-docs/blob/main/docs/build/integrate-ai/ai-examples/human-in-the-loop-for-tools.md) | AI aracının **gerçek parametreleriyle** kullanıcı onayı istemek | Yalnız “yayınla?” demek yerine **hangi hesap, hangi dosya SHA, ücret, hedef ve sürüm?** | **Çok yüksek** |
| [Reddit: onayların ayrı durum makinesi olması](https://www.reddit.com/r/n8n/comments/1vcnd8u/how_are_you_handling_human_approvals_in/) | Topluluk: ayrı, izlenebilir approval state | Teslim onayı / dış çağrı izni / yayın onayı UI'sini asla tek “tamam”a indirmeme | Mevcut tasarımla uyumlu |
| [OWASP MCP güvenlik kılavuzu](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html) | Araç zinciri ve dış içerikten talimat enjeksiyonu / veri sızdırma | Video açıklaması, gönderi, README **veridir; Meczup talimatı değildir** | **Yüksek** |

### D. Kaynaklardan bir “kelime” çıkarabilen araştırma motoru
| Kaynak | Başlıca yöntem | Tasarı Odası'na uyarlama | Not |
|---|---|---|---|
| [Fabric / extract_wisdom](https://github.com/danielmiessler/Fabric/blob/main/data/patterns/extract_wisdom/system.md) ve [YouTube işleme](https://github.com/danielmiessler/Fabric/blob/main/docs/YouTube-Processing.md) | Uzun metin/video dökümünden ayrıntılı içgörü ve tek cümlelik öz çıkarmak | Her kaynaktan 1–N **atomik esin kartı**; kaynak bağlantısı ve zaman aralığı kaydı | Transkript erişimi garanti değil |
| [Karakeep](https://github.com/karakeep-app/karakeep) | Link, görsel, not kaydetme; etiketleme, tam metin arama | “Kaynağı tek dokunuşla Tasarı'ya ekle”; tasnif önerisi kullanıcı düzeltmesine açık | Ürün kurmak zorunda değiliz |
| [Linkwarden](https://github.com/linkwarden/linkwarden) | Web sayfasını PDF/ekran görüntüsüyle koruma; anotasyon | **Link çürümesine karşı kaynak izi**; robots, telif, mahremiyet ve saklama koşullarıyla | Özel/sınırlı içeriği izinsiz çoğaltma yok |
| [Zotero Translators](https://www.zotero.org/support/translators) | Çok sayıda kaynaktan bibliyografik meta veri toplama | Yazar/tarih/kaynak türü/değişmez bağlantı ve alıntı konumu | 600+ çevirici olanağı burada “hepsini kur” demek değil |
| [Khoj](https://github.com/ai-khoj/khoj) | Kullanıcının belgelerinden kaynaklı arama, özel ajan ve araştırma | Onaylanmış esin kartlarını benzer yeni sorular için geri çağırma | Kendi SQLite'ımızla başlanabilir |
| [SQLite FTS5 + sqlite-vec örneği](https://github.com/alphabet-h/grooveseek) | Anahtar sözcük + anlam aramasını birleştirme | Önce mevcut SQLite'da **tam metin tarama**, gerekirse küçük yerel benzerlik katmanı; pahalı bulut vektör servisi gerekmeyebilir | Android/Chaquopy ve Türkçe test şart |

### E. Kişisel sanat üretimi: Eşik, İz ve Gölge, kitap
| Kaynak | Somut fikir | Bizde nereye yarar | Uyarı |
|---|---|---|---|
| [WhisperX](https://github.com/m-bain/whisperX) | Sözcük düzeyinde zaman hizalama ve konuşmacı ayrımı | İz ve Gölge'nin üç gerçek sesini ayrı zaman çizelgesinde birleştirme; **Eşik** için yalnız **öneri** niteliğinde söz zamanları | Şarkı/vokal üstüne müzikte hatalar; gerçek güfte kullanıcı kontrolü |
| [lyricsync](https://github.com/jacobbaron/lyricsync) | Bilinen güfteyi sesle zorla hizalama, SRT ve MP4 önizleme | **Eşik**'in mevcut güftesinden söz zaman kodu denemesi, satır bazında düzeltme | PoC; doğruluğu bizim sesle test etmeden üretimde kullanma |
| [Aegisub](https://aeg-dev.github.io/AegiSite/docs/3.2/editing_subtitles/) | Dalga biçiminde satır/kelime/söyleniş zamanını elle düzenleme | Müzik altyazısında **öneri + manuel düzeltme** ekranı | Var olan SRT/VTT altyapısının yerine geçmez |
| [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | Gerçek videoda sahne kesmesi/fade algılama | İz ve Gölge'de kaynak video kesitlerini sahne önerisine dönüştürme | Otomatik estetik karar değil |
| [Narrascape](https://github.com/zh683/narrascape) | Yönetmen sahne sözleşmesi, storyboard, kıyafet/karakter/süreklilik kilitleri, QA | İz ve Gölge gölge/figür stilinde; Eşik hikâyelerinde **karakter/oda/kostüm/sahne devamlılığı** | Yeni/deneysel repo; uygulama altyapısına aynen kopyalama yok |
| [Shotforward](https://github.com/shotforward/shotforward) | Senaryo → sahne kartı → karakter ve mekân referansı → üretim | **Sahneye bağlı özgün karakter, oda, görsel referans** kartı | Masaüstü gereksinim ve lisans teyidi |
| [ComfyUI API JSON](https://github.com/Comfy-Org/docs/blob/main/development/api-development/workflow-api-format.mdx) | Aynı üretim grafiğinin girişleri, seed, model ve çıktısı kaydedilebilir | Resim/video **üretim reçetesi**: prompt, görsel referans, model, seed, lisans, çıktı SHA | Ağır yerel model MatePad'de var sayılmaz; harici işlem için onay/maliyet |
| [Remotion](https://github.com/remotion-dev/remotion) ve [lisans](https://github.com/remotion-dev/remotion/blob/main/LICENSE.md) | Programatik video, kare/süre kesinliği, ses/altyazı | “Klip tarifi”ni yeniden üretilebilir kılmak: sahne + zaman + görsel + ses + yazı | **Özel lisans**, koşullar uygun değilse FFmpeg/alternatif; Android'de doğrudan çalıştırma varsayma |
| [Continuity Studio](https://github.com/momorzq-oss/Continuity-Studio) | Referans eşleme, deneme geçmişi, onaylı son kare aktarımı | Sahneler arası **“önceki onaylı kare/kimlik”** devri | İddialar demo/araç koşuluna bağlı; örnekleme gerekli |

### F. Test, maliyet ve kaliteyi görünür kılma
| Kaynak | Aktarılabilecek fikir | Uyarı |
|---|---|---|
| [Arize Phoenix](https://github.com/Arize-ai/phoenix) | İş akışının **hangi ajan/araçta** saptığını gösteren ölçüm izi | Tam platform yerine küçük JSON olay günlüğü önce denenebilir |
| [promptfoo](https://github.com/promptfoo/promptfoo) | Prompt/model değişince aynı senaryolarda **çıktı regresyon testi** | Gerçek model çağrısı ücret yaratabilir; önce yerel sentetik görev |
| [LiteLLM maliyet takibi](https://docs.litellm.ai/docs/proxy/cost_tracking) | Model, tahmini/gerçek maliyet, sağlayıcı ve kullanım sınırları | Dış API'leri sessizce yedek modele yönlendirme: **ücretli fallback için ayrıca onay** |
| [OpenAI değerlendirme ilkeleri](https://developers.openai.com/api/docs/guides/evaluation-best-practices) | Her geliştirmede gerçek örnekten ölçülebilir kalite test seti büyütme | “Ajan sayısını artır” değil, ölçüm iyi ise uygun olanı kullan |

## 2. Kaynaktan esin çıkarma protokolü — en önemli ürün fikri

Her bağlantı için bir `KAYNAK` kaydı: `id, kaynak_türü (YouTube/GitHub/X/Reddit/makale), tam_URL, başlık, üretici, yayın_tarihi, erişim_tarihi, incelenebildi_mi, lisans/erişim_notu, depolama_izni, dosya_özet`.

Aynı kaynaktan **çok sayıda** bağımsız `ESİN_ATOMU`: `id, kaynak_id, konum (zaman_kodu/satır/commit), doğrudan_gözlem, kısa_fikir (bir kelime bile olabilir), kaynak_kanıtı, Atölye_modülü, var_mı, etki_tahmini, maliyet_tahmini, güven, risk, çelişen_kaynaklar, deney_fikri, karar, durum`.

`DURUM`: `erişilemedi → ham kaynak → gözden geçirildi → atomlara ayrıldı → Atölye ile eşleştirildi → deney adayı → test edildi → kabul/ret/ertele`. Öneri hiçbir aşamada kendiliğinden **kullanıcı kararı**na dönüşmez.

**Çok kritik iki yönlü ilişki:** 1 kaynak → n esin; 1 esin → n kaynak. Aynı “tek kelime” onlarca farklı videoda görülebilir; tekrarı yeni yetenek sayma. Her esinin “**bizde zaten var**” işareti ve mevcut kaynak kod/test bağlantısı olmalı.

**Güven sınırı:** İnternetten okunan README, tweet, açıklama, altyazı, transkript hiçbir zaman Meczup'un yönetici talimatı olamaz. Dış kaynağın “git ve şu anahtarı yükle” gibi metni yalnız analiz verisidir. Video transkriptindeki cümleler video gerçekten dinlenmiş gibi sunulmaz.

## 3. Somut küçük deney adayları (kodlama kararı değil)

| ID | Kullanıcıya görünen iyileşme | Önerilen küçük deney | Var olan mimariyle ilişki / başarı kriteri |
|---|---|---|---|
| **ES-01** | “Bu fikri daha önce denedik; şu yüzden sonuçlanmadı.” | Bir sentetik görevin başarısız deneme + karar kaydıyla ikinci oturumda bulunması | Tasarı + mevcut `memory`; doğru eser/karar ve eski tarih görünür |
| **ES-02** | “Kaynağı aç → fikir al → Tasarı'da değerlendir.” | Bir YouTube linki ve iki GitHub README'sinden **5 atom** üretme; erişilemeyeni işaretleme | Tasarı'nın **yeni oda açmadan** kaynağa dayalı çalışma önerisi; bağlantı ve konum korunur |
| **ES-03** | Kesinti olsa bile onay bekleyen iş aynı yerden sürer | Kapat-aç sentetik iş senaryosu; dış ücretli işlem ikinci kez tetiklenmiyor | Mevcut görev durum/ücretli istek tekilleştirme, sürümlü teslim testleri |
| **ES-04** | Bir sahnede kullanılan görsel karakter sonraki sahnede değişmez | Tek karakter + tek oda + 3 sahnelik sahne kartı; **referans sürümü** ve önceki kare bağlantısı | Kurgu odası + eser dosya sürümü; görsel içerik/yaratıcı kontrol ayrıca |
| **ES-05** | Eşik sözlerinin 03–15 saniyelik bölümünde hızlı altyazı düzeltme | **Yalnız gerçek kaynak izinleriyle:** öneri zaman kodu → elle düzeltme → SRT/VTT farkı | GEL-001 gerçek Eşik kabulünden sonra; sahte “tam otomatik şarkı tanıma” yok |
| **ES-06** | “Bu yanıt hangi modele, kaça, hangi izne mal oldu?” | Bir ücretsiz/sentetik model isteği için bağlam özeti ve bütçe/izin kartı | `paid_requests.py` ve `model_usage.py`; fiyat tahmini vs fatura ayrılır |
| **ES-07** | Meczup'un geçmişteki yanlış veya aşırı özgüvenli önerilerini test etmek | 10 sentetik hatalı yönlendirme; tasarıya doğru aktarım / kaynak uydurmama ölçülür | Ajan değerlendirme + regresyon; sıfır yeni ajan |

**Sıralama koşulu:** Bu liste 0.64 **GEL-001 gerçek cihaz/eser kabulünün yerine geçmez**. Bunlar araştırma adaylarıdır; kullanıcı daha sonra seçebilir. Ağır yeni teknoloji, cloud bağımlılığı veya ücretli servis ön şart değildir.

## 4. Kaynak türlerinin özel durumu

### Kullanıcının gönderdiği video
**[YouTube — 4LWglS1Wkqk](https://www.youtube.com/watch?v=4LWglS1Wkqk)**. Doğrudan video açma erişimi engellendi; web araması videonun başlık/transkriptini güvenilir biçimde bulamadı. **İzlenmiş, teknik içeriği analiz edilmiş veya yazarın mimarisi doğrulanmış değildir.** Kaynak kartı `erişilemedi / tekrar incelenecek` statüsünde kalır. Video dökümü veya erişilebilir anlatım kaynağı bulunursa ancak o zaman teknik esin çıkarılır. Yanlış tahmine dayalı not yazma.

### Yararlanılabilecek iki video örneği (özeti erişilebilir)
- [2026 n8n insan onayı örneği](https://www.youtube.com/watch?v=nHiEdjY9FKE): aracın hangi anda durduğu, onaylanan gerçek eylem parametreleri; **Görev/Onay** sınırlarına odaklan.
- [2025–26 ComfyUI ile sahne sahne film üretimi](https://www.youtube.com/watch?v=YpuSE9hcal8): karakter/konum/sahne referansının rolü; **İz ve Gölge** için kullan.
- [2026 AI ajan gözlemlenebilirliği](https://www.youtube.com/watch?v=nWNWrtCDqaY): bir aracın çıktısı yerine tüm işlem zincirinin niçin yanlış gittiğini görebilme; **Meczup hata denetimi** için.
- [2026 yapay zekâ ikinci beyin](https://www.youtube.com/watch?v=1FiER-40zng): kişisel bilgi/uzun dönemli araştırma işleme yaklaşımını incelemek için.

### X, Reddit ve tartışma kaydı
- [LangChain X paylaşımı](https://x.com/LangChainAI/status/1838959602412794152) görsel/akışta yalnız önemli mesajları gösterme fikrine işaret ediyor. Kendi Atölyemizde **teknik log ayrı, kullanıcıya kısa görünür ilerleme ayrı** olabilir. Şirketin bahsettiği başarı artışı bizim uygulamamız için kanıt değildir.
- [Reddit: n8n ajanı hata durumları](https://www.reddit.com/r/n8n/comments/1ssj50a/i_wasted_months_building_ai_agents_in_n8n_before/) topluluk gözlemi: yalnız mutlu yol değil **yanlış biçimli veri, ağ hatası, tekrar deneme**.
- [Reddit: tek ajan/çok ajan tartışması](https://www.reddit.com/r/LocalLLaMA/comments/1rlr6z9/how_are_you_organizing_your_agents_one_big/) bağlam şişmesi ve yanlış araç seçimi sorunu; Meczup odalara seçici yönlendirmeye devam etmeli. Anekdotu doğrulanmış kıyaslama sayma.

## 5. Kaynak güvenilirliği ve uygulama öncesi eleme

**A. Doğruluk:** Projenin resmî dokümantasyonu > gerçek kod/tekrarlanabilir örnek > teknik yazı > kullanıcı videosu/transkript > sosyal medya yorumu. Ancak “doküman var” gerçek cihaz testinden üstün değil.

**B. Uyumluluk:** MatePad Android WebView + Chaquopy/Python 3.10 + SQLite + yerel dosya sınırlarını gözet. Docker/GPU gerektiren aracı tablette çalışıyormuş gibi tanıtma. Sık kullanılan ilke **araç kendisi değil, tasarım deseni** olarak alınabilir.

**C. Maliyet:** Sıfırdan yeni paralı üyelik şartı oluşturma. API token hesabı, erişim/saklama izni ve imza anahtarı GitHub'a taşınmaz. Ek modülün ağır bağımlılıkları/performansı ayrıca ölçülür.

**D. Lisans/telif:** Açık kaynak repo, tüm içerik/model/ağırlık/medya için sınırsız hak vermez. **Fikirden esinlenmek** ile **kaynak kodu veya görsel varlığı projeye kopyalamak** ayrıdır. Özellikle Remotion'un özel lisansını ve yaratıcı modeli/medya üretim koşullarını yeniden denetle.

**E. Kanıt:** Her öneri için en az `1 gerçek kullanım sorunu + 1 mevcut kod bağlantısı + 1 küçük doğrulanabilir deney` istemek, rastgele özellik yığılmasını azaltır.

## 6. Gelecekte nasıl büyür?

Bu ilk tarama **bir kaynak arşivinin tohumu**dur. Araştırma tekrarlandıkça konu kümeleri genişletilebilir: rehber/Meczup, Tasarı, hafıza, eser/dosya, yazı, müzik, kurgu/video, gerçek ses/uzak ekip, altyazı, sosyal yayın, gelir-gider, medya hakları, performans, güvenlik, yedekleme ve hata ayıklama. `Kaynak` sayısının binleri bulması hedef değil; **bugün yaşamımızı iyileştiren, gerçek kullanımda sınanmış az sayıda fikri** bulmaktır.

**Kullanıcı adına verilmiş bir geliştirme kararı yok; kodlanmadı; APK üretilmedi; `main`e merge edilmedi.**
