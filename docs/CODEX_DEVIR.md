# Codex devir kapısı — sürümden bağımsız

> **Bu dosya artık ayrı bir sürüm belleği değildir.** Codex'in okumasını kolaylaştıran kalıcı yönlendirmedir. 0.64'ün tarihsel teknik ve cihaz kabul bilgisi [0.64 sürüm kaydında](surumler/0.64-test.1.md) korunur.

**Codex veya başka bir kod aracı:**
1. [Genel başlangıcı](00_BASLA.md) aç.
2. Depo kökündeki [`project-state.json`](../project-state.json) dosyasından güncel sürümü ve onun `release_record` / `open_acceptance` yollarını oku.
3. [Proje pusulası](PROJE_PUSULASI.md), [mimari harita](MIMARI_HARITASI.md), [yol haritası](YOL_HARITASI.md) ve [karar günlüğünü](KARAR_GUNLUGU.md) incele.
4. Sonra gerçek kodu, ilgili birim ve entegrasyon testlerini kontrol et. Eski `docs/DURUM_RAPORU.md` gibi raporların tarihini/commit'ini karıştırma.
5. Eksik iş için [bağımsız GEL kaydı](gelistirmeler/README.md) oluştur/ilerlet; [sürüm/devir protokolünü](SURUM_VE_DEVIR_PROTOKOLU.md) izle.
6. Kodda ve/veya kaynak kabulünde ilerledikten sonra GitHub'da özetin yanı sıra **kanıtlı ayrıntıyı** da bırak: sürüm/commit, çıktılar, geçen/geçmeyen/çalışmayan testler, açık risk, bir sonraki tek iş.

**Temel sınır:** İmza anahtarı, parolalar, özel eserler ve uygulamanın canlı veritabanı GitHub'da değildir. Yetki veya materyal gereken adımı uydurma; sır paylaşımı istemeden güvenli ayrımı koru.

**Kısa görev:** “Bu depodaki `AGENTS.md` ve `docs/00_BASLA.md` ile başla; `project-state.json` hangi sürüme işaret ediyorsa onun son açık GEL işinden devam et. Geçmişi yeniden üretme; yapılan değişiklikleri GitHub'da kaydet.”
