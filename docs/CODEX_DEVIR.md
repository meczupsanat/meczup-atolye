# Codex devir dosyası — Meczup Atölye 0.64

**17 Kasım 2026 — en güncel geçerli durum**

> **Başlangıç:** Bu deponun `main` dalı artık 0.64-test.1 kaynak sürümünü içeriyor. 0.55'ten yeniden başlamayın. `docs/GUNCEL_DURUM_064.md` dosyasındaki kanıt düzeyleri ve sınırlamaları esas alın.

## Projenin amacı
Meczup Atölye, Meczup Sanat'ın yazı, şarkı, video, araştırma ve yayın çalışmalarını eser → kaynak/dosya → görev → ajan/oda → işlem → teslim/sürüm → bağımsız denetim → insan kararı → yayın taslağı → sonuç ve maliyet zincirinde saklayan yerel öncelikli çalışma alanıdır.

- **Ses ve Yankı:** Altı özgün şarkı etrafında şiir, besteleme, ses ve görsel anlatı; ilk gerçek pilot **Eşik / Eşikte Kalıyorum**.
- **İz ve Gölge:** Sanatçı ve eser incelemesi, uzak katılımcıların gerçek ses kayıtlarıyla (A/B/C) kaba kurgu; ilk çift **Barış Manço / Kimseye Etmem Şikâyet**.
- **Meczup — Bir Asıldan Arta Kalan:** 60 şiirli mühürlü kitabın çalışma kopyalarında fark, redaksiyon ve biçim korumalı çıktı. Asıl metin değiştirilemez.
- **MatePad:** Yerel Android hizmet ve ana çalışma yüzeyi. Eşleştirilmiş **telefon:** Talimat, durum ve doğru sürümlü teslim/yayın kararı. Masaüstü aynı Python sunucuyla çalışabilir.
- Kullanıcı yaratıcı kalite, dış paylaşım, canlı yayın, gerçek masraf ve riskli eylemler için son karar merciidir.

## Nereden başlanmalı?
1. `docs/GUNCEL_DURUM_064.md`: güncel SHA, uygulama sürümü, imzalı APK bütünlük değeri, gerçek cihaz bildirimi, açık kontroller.
2. `docs/TOPLU_GELISTIRME_PLANI.md`: kapsam, gereksinimler, eski P0/P1 sorunlar ve orijinal kabul ölçütleri (tamamlananlarla ayır).
3. `docs/DURUM_RAPORU.md`: **0.63 tarihi kanıtı**; güncel 0.64 kabulü yerine kullanma.
4. `tablet/MATEPAD_TOPLU_KABUL.md`: tablet/telefon kabul adımları.
5. `tablet/app/build.gradle`, `tablet/sunucu/project_center.py`, `tablet/sunucu/kurgu_subtitles.py`, `tablet/sunucu/document_word.py`, `tablet/sunucu/web/project-center.js`, `tablet/test/`: mevcut uygulama kodu ve testleri.
6. `.github/workflows/build-064.yml`: yalnızca **imzasız** release derleme. Anahtar/parola **yok**.

## Değişiklik geçmişi ve güvenilir başlangıç
- `main` 17 Kasım'da **force olmadan ileri taşındı**; 0.64 uygulama kodu `0ceb0d018fae18cf555b9bcf6f79beab583ce8c6` commit'indendir. CI dosyası bu kaynak commit'ine eklenmiştir.
- `archive/main-v055-before-v064-20261117`: önceki `main` v55 geri dönüş noktası.
- 0.63 tarihsel temel PR #8, 0.64 değişiklikleri PR #9. İç içe PR'ları birbirinden bağımsız yeni özellikler sanıp iki kez uygulama.
- Önceki rapor: **152/152 Python testi**. **Bu turda yeniden çalıştırılmış test raporu değildir.**
- GitHub Actions [43952979401](https://github.com/meczupsanat/meczup-atolye/actions/runs/43952979401) imzasız 0.64 release derlemesinde başarılı.
- İmzalı 0.64 dağıtım kullanıcının MatePad'ine kuruldu, uygulama açıldı ve eski eser/görev/dosyaların yerinde olduğu kullanıcı tarafından bildirildi. Fiziksel kapsamlı fonksiyon testi **henüz yapılmadı**.
- Dağıtım dosyası SHA-256: `4469f16ebf81d348f777624acec4d82ada3aace6b8a11bd2a9db134e1845b376` (imzalı APK GitHub deposunda değil).

## Tek sıradaki iş — cihaz ve gerçek içerik kabulü
**0.64'ün tamamını yeniden kodlamadan** gerçek verilerle aşağıdaki kabul adımlarını planla:
- MatePad'den 0.64 parola korumalı yedek; boş hedefte güvenli restore.
- **Eşik** gerçek güncel master/PCM WAV kesiti → kanıta bağlı sahne planı ve SRT/VTT, tek teslim/sürüm → telefonda v1/v2 geçersiz eski onay ve doğru güncel devir → yayın paketi. Önceki 03–15 s teknik prova; yaratıcı seçim ayrı.
- Meczup kitabından **mühürlü metni değiştirmeden** gerçek bir şiir DOCX'inde dize/paragraf/italik ve redaksiyon sürümü.
- İz ve Gölge'de **üç gerçek kaynak ve izin durumu hazır olduğunda** A/B/C plan ve ZIP köken/hak/onay akışı.
- Cihazda yeni bir hata çıkarsa kusuru yeniden üret, önce regresyon testini yaz, ayrı geliştirme dalında düzelt ve kontrol et.

**Cihazda yetki olmayan otomatik testte** gerçek hesap/sağlayıcı veya sanat kalitesi başarılı varsayılmayacak. Kullanıcıya her küçük kod düzeltmesi sonrası yeni APK yükletme; hedefli testleri çalıştır, kabul için tek toplu aday çıkar.

## Yeni sürüm planlamasının yöntemi
1. `docs/gelistirmeler/` altında **her bağımsız iş için bir dosya** aç: örn. `GEL-001-esik-gercek-kabul.md`.
2. Dosyada **amaç, bugünkü davranış, etkilenen kod, girdiler/sürüm, bağımlılıklar, test koşulları, geri dönüş, risk, kullanıcı kabulü, durum ve commit** olsun.
3. Önce eksik mi yoksa daha eski bir raporda tamamlanmış mı araştır. Kayıtların sürüm düzeyini kontrol et; gerçekte var olan kodu yeniden yazma.
4. Yeni kodu `main` üzerinde doğrudan riskli deney olarak oluşturma; ayrı dal ve PR kullan, gerektiğinde stabil sürümü etiketle.
5. Yapılan her değişiklikten sonra `docs/GUNCEL_DURUM_064.md` veya sonraki sürüm durum dosyasında **geçen/kalmış/çalıştırılmamış** ayrımıyla kayıt tut.
6. Sohbet uzarsa bu dosyaları güncelle; kullanıcıdan geçmişi tekrar anlatmasını isteme.

## Koruma ve dağıtım kuralları
- Gizli `.p12` imza deposu, parola, OAuth token, özel dosya, kullanıcı veritabanı veya gerçek eser **GitHub'a ve CI artefaktlarına yüklenmez**.
- GitHub Actions yalnızca **imzasız** APK üretir. Yetkili imza ayrı ortamda; sertifika ve manifest uygunluğu kontrol edilir.
- Mevcut 0.64 uygulaması kaldırılmaz veya verisi silinmez. Kurulumdan önce yedek; restore yalnız boş test hedefinde.
- Üç farklı kararı birleştirme: **iş/ücretli işlem izni**, **belirli teslim sürümü onayı**, **gerçek dış yayın onayı**.
- Doğrudan otomatik mesaj, gerçek yayın, finansal emir, ücretli API veya özel eser aktarımı için kullanıcı kararı gerekir.
- Sürümler/kararlar, testler, imza, canlı cihaz kabulü ve yaratıcı kalite ayrı kanıtlardır.

## Bir sonraki Codex için hazır başlangıç görevi
> GitHub `meczupsanat/meczup-atolye` deposunun `main` dalındaki 0.64-test.1 kaynağını aç. Önce `AGENTS.md`, `docs/GUNCEL_DURUM_064.md`, `docs/CODEX_DEVIR.md` ve `tablet/MATEPAD_TOPLU_KABUL.md` oku. 0.64 imzalı APK MatePad'de açılmış, önceki kayıtlar kullanıcıya göre korunmuştur. İmza anahtarına veya canlı eserlere GitHub üzerinden erişmeye çalışma. İlk iş gerçek Eşik/telefon/DOCX/ZIP kabulü için doğru dosyalı, tek oturumluk plan ve güvenli test düzeneği; eksik kod veya regresyon tespit edilirse ayrı PR. Aynı şeyi sıfırdan yazma, mevcut testleri kontrol et ve doğrulanmamış özellikleri tamamlanmış ilan etme.
