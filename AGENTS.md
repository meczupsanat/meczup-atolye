# Meczup Atölye — kod ajanları için kalıcı çalışma talimatı

**Sürümden bağımsız dosya. Bu talimatları başka yerlere kopyalayarak iki farklı hafıza yaratma.**

## İlk açılışta zorunlu okuma sırası
1. `docs/00_BASLA.md` — ürünün başlangıç yolu ve hangi dosyanın neye karşılık geldiği.
2. `project-state.json` — o anki sürüm, kaynak, kabul düzeyi, sonraki iş ve sabit dosya yolları.
3. `docs/PROJE_PUSULASI.md` ve `docs/MIMARI_HARITASI.md` — sanat hedefi, kullanıcı ihtiyacı, sistemin sınırları.
4. `project-state.json.current.release_record` — güncel sürümün kanıtı ve eksikleri.
5. `docs/YOL_HARITASI.md` ve `project-state.json.current.open_acceptance` — somut sıradaki iş.
6. `docs/SURUM_VE_DEVIR_PROTOKOLU.md` ve `docs/GUVENLIK_VE_DOSYA_HARITASI.md` — çalışma güvenliği ve devretme.
7. `docs/KARAR_GUNLUGU.md`, `docs/gelistirmeler/`, ilgili kaynak kodu ve testleri.

## Temel davranış
- Depodaki `main` son bilinen cihazda açılmış **kaynak referansıdır**; tam kabul düzeyini sürüm kaydından oku.
- Bir özellik/kusur konuşuluyorsa önce mevcut implementasyon ve testlerine bak; tarihsel PR'ları yeniden uygulama.
- Yeni işi ayrı `feature/`, `fix/` veya `docs/` dalında, GEL dosyasına bağlı, tekrar edilebilir test ve PR ile ilerlet. **`main`e hiçbir zaman doğrudan yazma**; [PR / koruma protokolü](docs/GIT_DAL_KORUMA_VE_PR_KURALI.md) ile yönet. Koruma GitHub'da etkin değilse etkinmiş gibi davranma. Testler ve ilgili kullanıcı kabulü bitmeden PR birleştirme.
- **Kod hedefi yalnız kişisel Atölye.** Ticari sürüm yalnızca belgelenir; açık yeni karar ve ayrı analiz olmadan ticari kod/API/hesap/ödeme/reklam/SaaS geliştirmesi yok.
- **Her kişisel yeni özellik, düzeltme ve kapsamlı PR'da** [ticari etki günlüğünü](docs/urun/TICARI_URUN_ETKI_GUNLUGU.md) güncelle; ilgiliyse olası uyarlamayı yalnız fikir olarak yaz, ilgisizse “ticari etkisi yok” kaydet.
- `tablet/app/build.gradle`, `project-state.json` ve yeni `docs/surumler/<sürüm>.md` birbirine uymalı; `python3 scripts/check_project_memory.py` çalıştır.
- Uygun ortam varsa `cd tablet && PYTHONPATH=sunucu:test python3 -m unittest discover -s test -v` uygula. Testi çalıştırmadıysan başarısını iddia etme.
- Tek kapsamlı aday ve toplu fiziksel kabul; kullanıcıya gereksiz kurulum ve karar soruları oluşturma.
- Dış harcama, yayın, mesaj, özel eser aktarımı ve finansal eylem için açık kullanıcı kararı şart.
- **Gizli imza anahtarı, parola, API/OAuth sırrı, eser master'ı, gerçek kullanıcı veritabanı ve yedek GitHub'a/CI'a koyulmaz.**
- İmzalı APK'nın gerçek güncelleme uyumu kaynak revizyonu, uygulama kimliği, versionCode, imza sertifikası ve cihaz kabulüyle kanıtlanır.
- Teknik test, Android imza, fiziki kullanım, gerçek eser kalitesi ve canlı hesap yetkisi farklı kategorilerdir.

## Çalışmayı kapatma
Bir sohbet, model veya hesap kotası dolmadan **GitHub kayıtlarını güncelle**:
- GEL dosyası: yapılanlar, kaydedilmiş değişikliklerin SHA/PR'si, sorunlar, testler.
- Yeni sürüm çıktıysa: `project-state.json`, tarihsel sürüm kaydı, yol haritası ve varsa yeni ADR.
- Yalnız plan yaptıysan “öneri/plan” olarak bırak; kodlanmış ve test edilmiş diye etiketleme.

**Hiçbir zaman:** Kullanıcıya tüm proje tarihini baştan anlattırma; yalnız GitHub'da ve erişilebilir özel varlıklarda gerçekten eksik olan kritik bilgiyi iste.
