# Meczup Atölye'de çalışma standardı

Bu özel depoda insan veya yapay zekâ araçları **aynı çalışma kurallarını** kullanır.

- İşe [docs/00_BASLA.md](docs/00_BASLA.md) ve [project-state.json](project-state.json) ile başla.
- Ana dalın sürüm adını tahmin etme: `tablet/app/build.gradle` ve `project-state.json` eşleşmeli.
- **`main`e doğrudan push yapma.** Önce [dal koruma / PR kurallarını](docs/GIT_DAL_KORUMA_VE_PR_KURALI.md) oku: her değişiklik ayrı dal ve PR'da; test ve gerekli cihaz/kullanıcı kabulü geçmeden merge yok. GitHub korumasının **gerçekten etkin olduğu ayrı doğrulanır**.
- Her kapsamlı iş `docs/gelistirmeler/GEL-XXX-*.md` dosyasına dayanır; ayrı dal ve PR ile ilerler.
- **Sadece kişisel Meczup Atölye için kod yaz.** Ticari ürün **yalnızca belgelerde hazırlık/hipotez**; analiz/yeniden açık kullanıcı kararı olmadan ticari kodlama, ödeme, SaaS yok.
- **Her yeni GEL / PR'da** [ticari etki günlüğüne](docs/urun/TICARI_URUN_ETKI_GUNLUGU.md) bir değerlendirme ekle (ticari etkisi yoksa bunu belirt); bu bir ticari geliştirme izni değil.
- Kullanıcı kabulü, kaynak testleri, imzasız CI, imzalı APK ve gerçek eser doğrulaması ayrı raporlanır.
- Yapılan her değişikliği [sürüm protokolüne](docs/SURUM_VE_DEVIR_PROTOKOLU.md) göre kaydet.
- GitHub'a özel eser, veritabanı, API anahtarı, token, imza parolası veya `.p12` koyma. [Güvenlik ve dosya haritası](docs/GUVENLIK_VE_DOSYA_HARITASI.md).
- Yayıma ya da canlı maliyete yol açan eylemler için açık kullanıcı onayı gerekir.
- Kaynak tutarlılık kontrolü: `python3 scripts/check_project_memory.py`.
- Python regresyonu: `cd tablet && PYTHONPATH=sunucu:test python3 -m unittest discover -s test -v`. Uygun ortam/deps yoksa test “çalıştırılmadı” yazılır.
- Android imzasız derleme: genelleştirilmiş `.github/workflows/android-unsigned.yml` süreci. İmzalama **yalnız yetkili ayrı ortamda**.

PR açıklaması: **Neden**, **hangi GEL/sürüm**, **değişen dosyalar**, **nasıl test edildi**, **hangi gerçek cihaz/hesap kabulü eksik**, **geri dönüş / veri etkisi** ve **ticari ürün etki günlüğü kaydı** alanlarını içersin. Sadece “yaptım” mesajıyla iş kapanmaz.
