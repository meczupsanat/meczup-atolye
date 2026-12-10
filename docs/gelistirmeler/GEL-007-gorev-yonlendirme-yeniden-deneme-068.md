# GEL-007 — Görev yönlendirme yetkisi ve yeniden deneme hiyerarşisi

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-007-gorev-yonlendirme-ve-yeniden-deneme-068` (öncül: GEL-006 / PR #23). **Durum:** 0.68-test.1 kaynak adayı. **main DEĞİŞMEDİ.**

## Sorun ve değişmez kural
- Merkezî görevin anahtar kelimeleri izin verilmeyen odalara düşmemeli; eserde Tasarı yetkisi yoksa varsayılan Tasarı atanmamalı.
- Çok odalı belirsiz görevler sessizce ilk odada başlatılmamalı; farklı disiplinler gerekli olduğunda yetkisiz disiplin çıkarılıp atlanmamalı.
- Doğrudan oda/ajana verilen görevin onayı, düzeltmesi, yeniden denemesi **Meczup aracılıymış gibi** iz bırakmamalı. Talimat/sohbet karışmayacak.

## Uygulama
- `tablet/sunucu/company_ops.py`: doğrudan ekip görevinin merkezî ataması da aynı yetki/belirsizlik disiplinine bağlandı; çok odalı ihtiyacı sessizce tek odaya indirmez.
- `tablet/sunucu/development_register.py`: önceki GEL-006 ve yeni GEL-007 için takip/kabul kayıtları eklendi.
- `tablet/sunucu/atolye.py`: `task_roles` kaynak eserin gerçekten izinli odalarına göre eşleşir. Yetkisiz eşleşme açıklayıcı hata verir. Belirsiz çok odalı durumlar kullanıcıya bırakılır; yalnız tek oda açıksa o odanın temsilci uzmanı seçilir. Kullanıcının açıkça atadığı ajan/oda geçerlidir. Ana kanal, oda ve ajan izinleri korunur.
- Veritabanı `tasks.route` alanını **yalnız ekleyerek** eski kurulumları kaybetmeden taşır (varsayılan boş); önceki 0.67 kayıtlarında rota şirket atama kaydından geri bulunur.
- Tekrar çalıştırma, eski görevin rol/model/rota kaydını devralır; doğrudan onay/yeniden deneme olayında doğru hedefe gider.
- `tablet/sunucu/web/atolye.js`: bağlam önizlemesinde planlanan oda/ajan görünür, doğrudan görev ile Meczup görevi bildirimi ayrılır.
- `tablet/test/test_gel007.py`: gerçek HTTP + SQLite regresyon ve `/api/ekip`: tek oda, izin verilmeyen disiplin, karma görev, belirsiz oda, işsiz doğrudan oda, eski kayıt/yeniden deneme, doğrudan ajan onayı.

## Kapsam sınırı
Bu, **güvenli, açıklanabilir yönlendirme düzeltmesidir**, odaya bağımsız yapay zekâ yönetimi eklemez. Oda geçişlerinin bir kısmı hâlâ olay kaydıdır. Skills gerçek araçtır iddiası yok; model ücretleri, dış platform yayınları veya orijinal eser dosyaları eklenmedi. Meczup özgür sohbeti 0.67'deki gibi ayrı, kullanıcı onaylı görev üretimiyle devam eder.

## Kanıt ve kabul
- Bu dokümanı yazarken: **CI/BUNDLE sonucu bekleniyor**; kod değişikliği tek başına çalışır kabul edilmez.
- **İmzalı APK, MatePad'de yükleme, canlı Gemini sonucu ve gerçek Eşik kabulü YOK**.
- Uygulama korunan `0.64` verisini silmemeli; eski görevlerde rota doğru devralınmalı; doğrudan oda/ajan Meczup ek ücretli çağrısına dönüşmemeli.
- Codex denetimi: sırasıyla PR #19, #21, #23 ve GEL-007 PR; rol seçimindeki belirsizlik, yönlendirme izinleri, idempotency, eski DB migrasyonu, Android WebView, bütçe/harcama ve gizli bağlam sızıntıları, gerçek eser/cihaz kabul sınırları.
- `main`e doğrudan push ve otomatik birleştirme yok. Codex incelemesi ve gerekli kabul sonrası kullanıcı kararına göre PR birleştirilir.

## CI kanıtı — 18 Kasım 2026
- Kaynak SHA `499ff182450f70c3e154e3028c842ef89b6ee987`: [196/196 Python testleri, JS ve proje güvenliği geçti](https://github.com/meczupsanat/meczup-atolye/actions/runs/44352369343).
- Aynı kaynak SHA: [imzasız Android APK build geçti](https://github.com/meczupsanat/meczup-atolye/actions/runs/44352359522); artefakt `meczup-068-task-routing-candidate-unsigned`.
- Bu yalnız otomatik kaynak kabulüdür. İmza, cihaz, canlı Gemini, gerçek eser testi ve Codex bağımsız denetimi **yapılmadı**.
