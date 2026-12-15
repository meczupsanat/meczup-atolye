# GEL-009 — Esin Atlası kaynak keşfi (kanıtla ayrılmış)

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-009-esin-kaynak-kesfi-070` (öncül: 0.69/PR #27), **kişisel Atölye**. Ana dal ve kurulu 0.64 değişmedi.

**Sorun:** Esin Atlası sadece kullanıcının elle girdiği bağlantıları takip ediyordu; mevcut Crossref bibliyografik araması ekranla birleştirilmemişti.

**Kodlandı:** `tablet/sunucu/web/gel005.js`, mevcut `/api/acik-kaynak` aramasını kullanır. Yalnız kullanıcının girdiği sorgu kamuya açık Crossref'e gider, en fazla sekiz bibliyografik kayıt güvenli metin olarak gösterilir. Kullanıcı tek kaydı açıkça seçerek `/api/esin-kaynak` yoluyla yalnız **link_only** kaynak kaydeder; makale okundu iddiası yok, otomatik fikir/deney/harcama/yayın yok. Oda/ajan özel dosyaları bu araştırmaya gönderilmez. Mevcut URL, kapsam, tekrar ve karar kontrolleri korunur.

**Testler:** `tablet/test/test_gel009.py`; arama ve import ayrımı, kullanıcı kanıtı olmadan “okundu” diyememe, duplicate engeli, UI kaydı. CI/Android sonucu yalnız doğru kaynak SHA'sına göre kaydedilecek.

**Sınır:** Genel interneti tarayan aracı, YouTube videolarını otomatik izleme, web sayfalarını güvenli parse etme, OCR veya fikirlerin otomatik uygulanması değildir. Crossref kaydının doğrulanması ile tam metnin okunması ayrı. Dış hizmet erişimi ve güncellik cihazda test edilir. **İmzalı APK, gerçek MatePad kabulü ve Codex denetimi yok.**

## Doğrulanmış otomatik test
Kaynak `c8a4054de50c5dfb6d7e14a6ec207119cc0a033a`: [205/205 Python/JS/proje koruma](https://github.com/meczupsanat/meczup-atolye/actions/runs/44363271844), [imzasız Android release build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44363227020) başarılı. Artefakt `meczup-070-atlas-crossref-candidate-unsigned`. Canlı Crossref bağlantısı ve gerçek MatePad deneyimi test edilmedi; otomatik kaynak okuyucu sanılmamalı.
