# GEL-008 — Denetlenebilir oda teslimleri ve kullanıcı kabulü

**18 Kasım 2026.** Dal: `feature/GEL-008-plan-onay-ve-koordinasyon-069`, temel: GEL-007/PR #24. Durum: yalnız kaynak adayı.

**Sorun:** Ajan yanıtı, bağımsız oda denetimi olmadan “oda → Meczup” olay metniyle aktarılıyordu.

**Yapılan:** `task_coordination.py` her tamamlanan adım için SQLite'da oda, ajan, doğrudan/merkezî görev yolu, çıktı SHA-256, açık kabul durumu ve otomatik kanıt kontrolleri tutar. `atolye.py` kesintiden toparlar; retry raporu `inherited_from` kökeniyle taşır. `web/atolye.js` kullanıcıya gerçek eser incelemesi yapılmadığını açık gösterir. `tablet/test/test_gel008.py` regresyonları.

**Dürüst sınır:** Bu oda raporu **otomatik iz/kapsam kontrolüdür**; ayrı oda AI çağrısı, gerçek dosya doğrulaması, sanat kalitesi onayı veya otomatik yayın DEĞİLDİR. Dış ücretli servis/özel dosya kullanımı ayrıca izin gerektirir. Gerçek bağımsız oda çalışma ve öğrenme döngüsü sonraki geliştirmenin konusudur.

**Kanıt:** Başarılı CI ve Android sonuçları ilgili SHA ile eklenecek; **henüz imzalı APK, cihaz kabulü ve Codex denetimi yok**. Sıra PR #19 → #21 → #23 → #24 → GEL-008; main'e dokunma.

## Doğrulanmış otomatik testler
- Kaynak SHA `d000eb5e6de4034de02debe6c39ff1318181d65e` için [201/201 Python testi, JS ve proje güvenlik/bellek kontrolü geçti](https://github.com/meczupsanat/meczup-atolye/actions/runs/44361814455).
- Aynı kaynak için [imzasız Android build geçti](https://github.com/meczupsanat/meczup-atolye/actions/runs/44361795183), artefakt `meczup-069-room-receipts-candidate-unsigned`.
- Gerçek cihaz, gerçek içerik/oda yürütmesi ve Codex denetimi **geçmedi; henüz çalıştırılmadı**.
