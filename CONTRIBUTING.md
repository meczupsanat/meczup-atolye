# Meczup Atölye'de çalışma standardı

Bu özel depoda insan veya yapay zekâ araçları **aynı çalışma kurallarını** kullanır.

- İşe [docs/00_BASLA.md](docs/00_BASLA.md) ve [project-state.json](project-state.json) ile başla.
- Ana dalın sürüm adını tahmin etme: `tablet/app/build.gradle` ve `project-state.json` eşleşmeli.
- Her kapsamlı iş `docs/gelistirmeler/GEL-XXX-*.md` dosyasına dayanır; ayrı dal ve PR ile ilerler.
- Kullanıcı kabulü, kaynak testleri, imzasız CI, imzalı APK ve gerçek eser doğrulaması ayrı raporlanır.
- Yapılan her değişikliği [sürüm protokolüne](docs/SURUM_VE_DEVIR_PROTOKOLU.md) göre kaydet.
- GitHub'a özel eser, veritabanı, API anahtarı, token, imza parolası veya `.p12` koyma. [Güvenlik ve dosya haritası](docs/GUVENLIK_VE_DOSYA_HARITASI.md).
- Yayıma ya da canlı maliyete yol açan eylemler için açık kullanıcı onayı gerekir.
- Kaynak tutarlılık kontrolü: `python3 scripts/check_project_memory.py`.
- Python regresyonu: `cd tablet && PYTHONPATH=sunucu:test python3 -m unittest discover -s test -v`. Uygun ortam/deps yoksa test “çalıştırılmadı” yazılır.
- Android imzasız derleme: genelleştirilmiş `.github/workflows/android-unsigned.yml` süreci. İmzalama **yalnız yetkili ayrı ortamda**.

PR açıklaması: **Neden**, **hangi GEL/sürüm**, **değişen dosyalar**, **nasıl test edildi**, **hangi gerçek cihaz/hesap kabulü eksik**, **geri dönüş / veri etkisi** alanlarını içersin. Sadece “yaptım” mesajıyla iş kapanmaz.
