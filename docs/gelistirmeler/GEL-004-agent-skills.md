# GEL-004 — Ajan beceri kataloğu, onaylı yöntemler ve güvenli kullanım

**Tarih:** 18 Kasım 2026  
**Statü:** **Ayrı dalda kodlandı; CI ve Codex incelemesi bekliyor; MatePad kabulü yok**  
**Dal:** `feature/GEL-004-agent-skills-katalog`  
**Taslak PR:** [#19](https://github.com/meczupsanat/meczup-atolye/pull/19)  
**İzleme görevi:** [#18](https://github.com/meczupsanat/meczup-atolye/issues/18)  
**Başlangıç:** `main` @ `30f0257bb40333daff909ec6696b25e02eb0938c`

## Kullanıcı kararı / kapsam

Kullanıcı, sohbet bağlamı kaybolmadan **konuştuğumuz doğru ve uygulanabilir ajan promptu/skill fikirlerinin gerçekten geliştirilmesini**, yeni bir sürüm adayına eklenmesini, **`main`e merge edilmemesini** ve daha sonra Codex kotası açıldığında **Codex'e bağımsız inceleme/test/düzeltme ve uygun olduğunda birleştirme denetimi yaptırılmasını** istedi.

Bu geliştirme **mevcut kişisel Meczup Atölye** içindir. Ticari ürün yalnızca etki günlüğünde analiz edilir; ticari kod yok. Mevcut `GEL-001` 0.64 gerçek cihaz kabulü ve `GEL-002` kişisel Rehber tasarımı **ayrı işlerdir**. `GEL-002` bu PR'da uygulanmış sayılmaz.

## Doğrulanan eski çekirdek — yenilenmedi

- `workspace_tools.py`: `ROOMS`, `METHODS`, eser+oda+ajan kapsamı, konuşma/hafıza ve sohbet bağlamı.
- `company_ops.py`: sürümlü `company_methods`, Meczup iş yönlendirmesi ve teslim bağları.
- `agent_specialization.py`: özellikle Kurgu için yöntem/kural taslağı, kullanıcı onayı, kapsam önceliği ve bağlam snapshot'ları.
- `agent_evaluation.py`: ajan çalışma yöntemlerinin örnekler üstünde karşılaştırmalı testi.
- `atolye.py`: yerel/demo vs harici Gemini; önizleme/onay, ücret/bütçe/yayın güvenlik sınırları.

**Ajan ≠ prompt ≠ beceri ≠ araç ≠ hafıza:** Ajan görev sahibidir; yöntem/prompt çalışma biçimidir; beceri belirli işin tekrar kullanılabilir talimatıdır; araç gerçek işlem hakkıdır; hafıza tarihli karar ve tercihtir. Bir `SKILL.md` kendi başına ağ, dosya, shell, yayın veya ödeme yetkisi vermez.

## Bu dalda eklenenler

1. **Paketlenmiş beceri çekirdeği:** `tablet/sunucu/agent_skills.py`, üç taşınabilir `skills/<kimlik>/SKILL.md` kaydı:
   - `kaynak-incele` → Tasarı / Araştırmacı: erişilebilir kaynaklardan tekil esin/kanıt/Atölye eşleme; erişilemeyeni uydurmaz.
   - `gufte-degerlendir` → Müzisyen: güfte/müzik/vokal değerlendirmesi, kullanıcı onaylı tercihlere uyum ve gerçek sesi duymadan tını iddiası yok.
   - `sahne-surekliligi` → Kurgu / Görsel Yönetmen: karakter, oda, ışık, giyim, referans sürümü ve sahne devamlılığı.
   - APK'nin Markdown dosyalarını paketlemesine bağımlı kalmamak için **aynı metnin Python içinde güvenilen gömülü kopyası** bulunur. Test, `SKILL.md` ile birebir eşitliği zorunlu kılar. Değişiklikte her ikisi birlikte güncellenir.

2. **Ajan + eser kapsamlı beceri izinleri:** `agent_skill_bindings` kullanıcı açık kararı, SHA-256 içerik bağlama, kapatma, eski paket sürümü değişmişse yeniden onay zorunluluğu. `agent_skill_events` eklemeli geçmiş. İzin verilmiş olması bile **bütün konuşmalarda otomatik kullanmak değildir**.

3. **Kullanıcının tanımladığı yeni beceri taslakları:** `agent_skill_proposals` ve `agent_skill_versions`. Yalnız `ozel-...` kimlikli, **instruction-only** talimatlar. Taslak hiçbir işi değiştirmez. Mevcut sürümle farkı UI'de gösterilir, onay verilince yeni değişmez sürüm + yalnız ilgili eserde izinli kayıt oluşur. Aynı eski sürüme dayanmış ikinci taslak `stale` olur. Sonraki düzeltme yeni sürümdür; geçmiş çıktılar değişmez.

4. **İhtiyaç anında bağlama (opt-in):** Sohbet ve Meczup görevi `skill_ids` içeriyorsa yalnız **o eser/oda/ajan için yetkili** 1–3 beceri prompt'a bağlanır. `skill_ids=[]` eski prompt'u değiştirmez. Seçili talimatın tam metni + SHA-256 + sürüm görev önizlemesine ve HMAC kapsamına girer. Eskimiş/izinsiz/kapsam dışı beceri reddedilir.

5. **Kaynak ve çıktı soy ağacı:** Konuşma için `agent_skill_conversation_snapshots`, görev için `agent_context_snapshots` ile kullanılan beceri metni/sürümü değişmeden saklanır. İzin daha sonra kapansa bile eski işin gerçekten ne kullandığı korunur.

6. **Mevcut arayüzde yönetim:** ajan sohbetindeki `Ajanın beceri kataloğu ve izinleri`; ayrıntılı talimatı oku, izin ver/kapat; yeni beceriyi öner ve farkını inceleyip onayla. Sohbetin Gemini bağlamı ayarlarında izinli beceriler ayrıca işaretlenir. Meczup görev formunda **tek belirlenmiş ajanın ve eserin** izinli becerileri seçilir; önizleme bağlamı gösterir.

7. **Sıfır yeni dış yetki:** Bu pilot hiçbir komut çalıştırmaz, üçüncü taraf `SKILL.md` kurmaz, remote code import etmez, dosya yüklemez, gerçek medya analizi başlatmaz, herhangi bir API'yi otomatik çağırmaz. Şimdiki “beceri” gerçekten **talimat ve çalışma prosedürüdür**, işlem yapan tool değildir. Yerel demo modu, AI'nın beceriyi uyguladığını iddia etmez.

## Kod/ekran haritası

`tablet/sunucu/agent_skills.py`; `tablet/sunucu/skills/*/SKILL.md`; `tablet/sunucu/workspace_tools.py`; `tablet/sunucu/agent_specialization.py`; `tablet/sunucu/atolye.py`; `tablet/sunucu/web/calisma.js`; `tablet/sunucu/web/atolye.js`; `tablet/sunucu/web/index.html`; `tablet/test/test_agent_skills.py`. Android sürüm işaretçileri, CI ve devri ayrıca güncellenir.

API: GET `/api/ajan-becerileri` (ana cihaz, yetkili eser/oda/ajan); POST `/api/ajan-beceri-karar`, `/api/ajan-beceri-oner`, `/api/ajan-beceri-onay` (aynı kimlik/yetki); sohbet/görev önizleme ve çalıştırma `skill_ids` kullanır.

## Otomatik kabul ve sınırlar

- Beklenen: temel eski regresyon + yeni `test_agent_skills.py`; GitHub Actions bağlantısı ve run kesin sonuçlara göre kayda geçirilir. Python test sayıları, başarısız ilk deneme ile son yeşil denemeyi karıştırmadan yazılır.
- Kontroller: portable `SKILL.md`/embedded eşliği, yetkisiz içerik/ajan/eser reddi, eski prompt eşliği, izin/iptal/yeniden onay, önizleme imzası ve eski snapshot, özel beceri önerisi-fark-onay-stale sürüm ve yanlış girişler.
- **Gerçek cihaz:** Android WebView içinde beceri kartı, aç-kapat, sohbet/görev önizlemesi, eski eserlerin korunması, yedek/geri yükleme, arayüz ve paket sürümü **henüz kullanıcı tarafından kabul edilmedi**.
- **Gerçek üretim:** Sesin doğruluğu, altyazı veya video çıktısı bu beceri kataloğu testinin konusu değildir. `GEL-001` gerçek Eşik pilotu hâlâ açık.
- **Ticari ürün:** Kodlanmadı; yalnız belge.

## Codex açıldığında bağımsız inceleme görevi (kullanıcının uygulayacağı talimat değil; kalıcı kontrol kaydı)

1. `main` ve bu dalı karşılaştır. `AGENTS.md`, `docs/00_BASLA.md`, `project-state.json`, `GEL-001`, `GEL-002` ve bu dosyayı oku. Eski fonksiyonları kopyalayıp ikinci Meczup/Tasarı oluşturma.
2. `agent_skills.py` ile `SKILL.md` aynılığı, güvenilmeyen metin/prompt injection, veri izolasyonu, custom beceri öneri/onay eşzamanlılığı, sürüm/digest çatışması, yedek/göç, kesinti, eski uygulama uyumu ve API ana cihaz/telefon sınırını **eleştirel incele**.
3. Görev `skill_ids` önizleme/HMAC ile çalıştırma anında aynen korunuyor mu? Geriye dönük görev, düzeltme, tekrar çağrı ve fiyat/izin/sağlayıcı akışlarının etkisini ölç. Gerçek içerik ya da ücretli API çağrısı kullanma.
4. Node sözdizimi, Python testleri ve Android unsigned build al; eksikleri **aynı taslak PR dalında** düzelt, etkilerini belgeye ekle. Android WebView ve MatePad davranışını kullanıcı gerçek cihazda kabul etmedikçe tamamlandı yazma.
5. `GEL-002` rehber gereksinimiyle birleşme/ayrışma ve sürüm numaralandırma kararını not et; eksik rehber çalışmasını beceri sürümünde yapılmış gibi gösterme.
6. Ancak gerekli testler yeşil ve kullanıcı uygun bulduktan sonra PR'ı incelemeye hazır hâle getirip birleştirme için kullanıcıya sun. **Main otomatik merge yok**; GitHub Free özel depoda teknik branch protection yok.

**Bu görev, Codex kotası yenilenene kadar bekler; kullanıcıya elle prompt taşıma yükü çıkarma.**
