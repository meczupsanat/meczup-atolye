# 31 Aralık 2026 · Atölye'yi sahip gibi kullanma incelemesi

**0.87-test.6, dal `fix/tablet-denemesi-20261229`.** Gerçek sunucu, gerçek ekran (1176×754 ve 754×1176), taklit Gemini ve taklit X/Threads. İş verildi, düzeltildi, paylaşıldı, kart reddedildi, işin ortasında uygulama öldürüldü, kota dolduruldu. **Durum: K1–K9 düzeltildi (31 Aralık sabahı; aşağıdaki "Kapananlar"). Orta bulgular ve kaldırma önerileri açık. `main` ve kurulum bekler.**

## Kapananlar (31 Aralık, sahibin onayıyla)
Her birinde önce bozuk hâli gösteren deneme yazıldı. Gerçek Gemini'yle, gerçek hesapla ve tablette denenmedi.

| No | Şimdi | Deneme |
|---|---|---|
| K1 | Çizimin teslim notu metin sayılmaz; metni model yazar, sahibe gösterilir. Model yoksa hiçbir şey çıkmaz | `test_paylasim_sozu` |
| K2 | Söylenen saat duyulur ve tarihiyle gösterilir (`yayin_vakti`); saati belirsizse sorar. Onay bekleyen kartın saati de sözle değişir | `test_paylasim_sozu` |
| K3 | "tamam böyle paylaş" gösterilen metnin cevabıdır | `test_paylasim_sozu` |
| K4 | Kart yalnız Atölye'nin yayımlayabileceği yere hazırlanır (`yayin_plani.kartlik`). Kartın videosu tablette yapılamadığı için Instagram, TikTok ve YouTube'a orada kart çıkmaz. Hiç hesap bağlı değilse eskisi gibi | `test_kart_yeri` |
| K5 | Eser merkezinde "Yazılar": işlerin metni okunur, en yenisi açık | `yazi_ve_takvim_browser.cjs` |
| K6 | Sonuç sohbete tek satır düşer: nerede çıktı, nerede ve neden çıkmadı (`yayin_haberi`) | `test_yayin_haberi` |
| K7 | Meczup takvimdekileri metni ve saatiyle bilir; sözle geri alır, düzeltir, saatini değiştirir (`takvim_sohbet`). Düğme "Onayı geri al" oldu: kart metniyle onaya döner | `test_takvim_sohbet`, `yazi_ve_takvim_browser.cjs` |
| K8 | Eklenen görsel modele gider, okuma isteği iş açmaz; görselle verilen işte tarifini odalar okur (`sohbet_gorseli`). Metni korunan eserin görseli gitmez | `test_sohbet_gorseli` |
| K9 | Model kapalıyken söylenen söz (altı kelime ve üstü) sırada bekler, model gelince cevaplanır | `test_sohbet_gorseli` |

Orta bulgulardan kapananlar: 2 (nedeniyle ret; neden öğrenilir), 6 (liste numaraları), 8 (yayın saati), 11 (gece yarısı tarihi ve özel gün sayacı). 3. bulgu yalnız takvimdeki paylaşımda kapandı.

## Kritik (çalıştırıp görüldü; düzeltilmeden önceki hâl)
| No | Ne oluyor | Ne olmalı | Yeri |
|---|---|---|---|
| K1 | Kapak ya da afiş işi paylaşılınca X metni, Meczup'un sahibe yazdığı not oluyor ("… kapağı çizdim (1280×720, JPEG) …"). "X'te paylaş" denince sormadan yayına verildi; yalnız taklit düzende görsel yüklenemediği için çıkmadı | İş notu hiçbir yere paylaşım metni diye gitmez | `yayin_plani.plan` (X'e metni aynen verme kuralı) |
| K2 | "… yazısını yarın akşam 8'de paylaş": saat söylenmeden metin soruluyor, "evet" denince o an yayımlanıyor | Söylenen saate konur ya da anlaşılmadığı söylenir | `chain_keeper`, `atolye.platform_texts` (saat okunmuyor) |
| K3 | "Böyle paylaşayım mı?" sorusuna "tamam böyle paylaş": başka iş de bekliyorsa "Hangisini?" diye soruyor, tek işte aynı metni yeniden gösteriyor. "evet" ve "tamam" çalışıyor | Meczup'un kendi sorusunun cevabı sayılır | `platform_metni.paylas_mi` ("böyle" tanınmıyor) |
| K4 | Onaylanan bir haber kartı, bağlı olmayan YouTube, Instagram ve TikTok için üç bildirim ve üç bağlantı kutusu açıyor | Kart yalnız Atölye'nin yayımlayabileceği yere hazırlanır | `platform_gundem.choose`, `yayin_plani.hepsi` |
| K5 | Onaylanmış yazının eserinde "Henüz dosya yok" yazıyor; son iş satırı açılmıyor. Yazı yalnız sohbette "göster" denince geliyor | Biten iş eserinde okunur | eser merkezi (`web/calisma.js`) |
| K6 | Yayın hata verince sohbete haber gelmiyor; Meczup'un son sözü "paylaşıma verdim" olarak kalıyor. Hata yalnız Bugün'ün alt bölümünde | Söz verdiği yerde sonucu söyler | `atolye.finish_publication` (yalnız durumu yazıyor) |

### Tablette, gerçek Gemini'yle görülenler (sahip, 31 Aralık 01:01–01:28)
İlk üçü bu dalın kodunda da taklit modelle yeniden üretildi; düzeltilmedi.

| No | Ne oluyor | Ne olmalı | Yeri |
|---|---|---|---|
| K7 | Takvime düşen paylaşımın metnini Meczup göremiyor ve iptal edemiyor; "metni yapıştır" diyor. "Planlanan paylaşımı iptal et" denince yeni bir yazı işi açıyor, paylaşım takvimde kalıp yayına çıkıyor | Meczup takvimdekini metniyle bilir, sözle değiştirir ve iptal eder (30 Aralık ilkesi: ondan habersiz bir şey olmaz) | `atolye_bilgisi`, `kart_sohbet` (yalnız onay bekleyen kartı biliyor) |
| K8 | Sohbete eklenen görseli ne Meczup ne oda görüyor. "Üzerindeki yazıyı yaz" yeni bir iş ve eser açıyor, oda aynı görseli sahipten yeniden istiyor | Eklenen görsel cevabı veren modele gider; iş açılmaz | `atolye.chat_attach_followup`, sohbet isteği (yalnız dosya adı gidiyor) |
| K9 | Model o an cevap vermezse sahibin sözü cevapsız kalıyor; model gelince dönülmüyor. "?" yazınca "Buyur, buradayım" | Söz sırada bekler, model gelince cevaplanır | `modelsiz.cevap` (yalnız soruya dönülüyor) |

K7'ye ek (sahip, 02:26): onayladığı paylaşımı takvimde ne düzeltebildi ne geri alabildi; tek düğme "İptal et" olduğu için üç paylaşımı iptal etti. Kartı onay kutusuna düzeltilebilir hâlde geri getiren işlem kodda var (`character_engine.undo_post`), takvim onu sunmuyor. Paylaşımlar iptal edildiği için X ve Threads yayını tablette hâlâ sınanmadı.

K4'e ek: Instagram'a otomatik yayın yalnız MP4 ile yapılıyor (`character_engine._schedule_publication`). Görselli kart, hesap bağlı olsa da "Elle yayın"a düşüyor.

## Yeni kritikler (sahip, 31 Aralık 20:08–20:10; kapandı)
K10 ve K11'in etiket okuması işlev düzeyinde, taklit haber sonuçlarıyla üretildi. Tabletteki kartın kaydı görülmedi.

- **(kapandı, ADR-071) K10 · Etiket yanlış konuya bağlanıyor.** "#Susuzyaz" dizinin adı, susuzluk haberi de aynı etikete uyuyor. `meczup_sesi._kokler` dört harften kısa sözü atıyor ("yaz"), kalanı beş harfe kesiyor ("susuz").
- **(kapandı, ADR-071) K11 · Taziye sözü başka acıya bağlanıyor.** "#BaşımızSağOlsun" için eski yılın 6 Şubat haberi de bugünkü kaza da uyuyor. `meczup_sesi.baglam` ve `oku` haberin gününe bakmıyor. Özel gün takvimi neden değil: o yalnız iki gün kala yazar.
- **(kapandı, ADR-072) K12 · Bildirilen düzeltme GitHub'a kendiliğinden gitmiyor.** Sohbetteki bildirim hata kaydına yazılır; GitHub'a ancak kayıttaki "GitHub'a gönder" düğmesiyle gider. Atölye'den gelen son kayıtlar 29 Aralık 22:52 (57–64).

## Orta (çalıştırıp görüldü)
1. **(kapandı, ADR-070)** Bugün'de karar bekleyenler ilk ekranda görünmüyor; önünde sayaç satırları ve piyasa kartı var.
2. "… kartını reddet, bu konu ilgimi çekmiyor": kart yerinde kaldı. Nedensiz "kartını reddet" çalışıyor. (Gerçek modelin bu sözü nasıl anlayacağı denenmedi.)
3. **(kapandı, ADR-069)** Düzeltme metni hiç değiştirmeden dönerse yeni sonuç diye sunuluyor.
4. **(kapandı, ADR-069)** Oda sohbeti açıkken işin sonucu pencereye düşmüyor; kapatıp açınca geliyor.
5. **(kapandı, ADR-069)** Kota doluyken verilen iş "birazdan başlar" diyor; kota açılınca da sıradaki deneme on dakikada bir.
6. Aralarında boş satır olan numaralı liste ekranda 1, 1, 1 diye görünüyor.
7. **(kapandı, ADR-070)** Oda sohbeti açıkken Ayarlar açılınca sohbet Ayarlar'ın üstünü kapatıyor.
8. Bugün'deki "Sıradaki yayın" saati üç saat geri (UTC): 01:16 yerine 22:16.
9. **(kapandı, ADR-070)** İçinde "şifre" geçen haberin kartı "Hesap ayarı ya da silme" nedeniyle onaya düşüyor.
10. **(kapandı, ADR-070)** Onaylanmış işin ayrıntısında hâlâ "okuyup karar ver" yazıyor; sonuç balonunda işin adı yok; her işte ad değiştirme kutusu ve model ayrıntısı çıkıyor.

11. Tablette: Bugün'ün tarihi gece yarısından sonra eski günde kalıyor (sayfa açılırken bir kez yazılıyor); özel gün sayacı UTC gününe bakıyor, 00.00–03.00 arası bir gün fazla.
12. **(kapandı, ADR-070)** Tablette: Meczup'un "Model şu an cevap vermiyor" cümlesi "Talimata çevir" simgesiyle işe döndü; o cümleyle eser açıldı, oda sahipten konu istedi.
13. **(büyük bölümü kapandı, ADR-070)** Tablette: sohbetteki sözler "İş olarak başlatayım mı?" diye onaya birikiyor; iş satırında açılmayan odalar tek tek sayılıyor; "Sonraki tur önerisi" satırı cevabın içinde görünüyor; sohbet küçükken yazı kutusundan taşıyor.

## Kaldırılması önerilenler (karar sahibin)
~~Yönetim~~ **kalktı (31 Aralık, ADR-063)** · ~~Haftalık plan~~ **kalktı (31 Aralık, ADR-064)** · ~~Gündem ve Fırsatlar~~ **kalktı (31 Aralık, ADR-065; son günü Meczup söylüyor)** · ~~Bugün'deki dokunuş, teslim, harcama ve model çağrısı satırları~~ **kalktı (31 Aralık, ADR-066; harcama yalnız %80'den sonra)** · ~~her işteki "Eser adını Atölye verdi" kutusu~~ **kalktı (31 Aralık, ADR-067; ad sözle değişiyor)**.

## Çalışan
İş verme, adıyla düzeltme, silme ve geri alma, metni platforma göre düzelttirme, kart onayı ve reddi, kapak çizimi, kota doluyken cevap. İşin ortasında öldürülen uygulama açılınca iş kendiliğinden sürdü, kayıp olmadı.

## Denenmedi
Burada gerçek Gemini, gerçek hesaplar ve MatePad (tablettekiler sahibin ekranlarından), telefon paneli, Suno, Flow ve video, gece yedeği.

## 31 Aralık 16:15–17:06 tablet görüntüleri (tablette eski sürüm; güncel dalda karşılıkları)
ADR-068 ile 1–4 kapandı; 5 için önlem kondu, tablette görülecek.

1. **Çalıştırıp görüldü, kapandı:** Araştırma önerisi onaylanınca iki kayıt açılıyor: odanın yürüttüğü iş (`launch_chain`) ve ona bağlı olmayan bir ekip işi (`decide_pitch` → `make_job`). İkincisi asıl iş onaylandıktan sonra da "Açık" kalıyor; elle teslim formu onun penceresi.
2. **Çalıştırıp görüldü, kapandı:** "Cevabı yarıda kesti (çıktı sınırı doldu)" nedeninde yeniden deneme aynı sınırla yapılıyor.
3. **Kapandı:** Oda ekranında "Son bulgular" haber başlıklarını diziyor (`oda_karti._findings`).
4. **Kapandı:** "Çalışmanın durumu" penceresi iç durumu gösteriyor ("Hedef · Çalışıyor", "Son durum · Engel var", üç "Ajan taslağı · Sırada") ve engeli sahibe giderttiriyor.
5. **Burada üretilemedi:** Alttaki Meczup kutusunun yazısı tablette kutunun dışına taşıyor.
6. Bugün'ün tarihi eski günde kalıyor: bu dalda düzeltildi (orta 11), kurulum bekler.
7. **Çalıştırıp görüldü, kapandı:** "Yeniden dene"nin ilk denemesi ücretsiz modelde de "Bu istek belirsiz. Yeni ücretli işlem başlatılmadı" diye boşa gidiyordu; kendiliğinden denemede bu 10 dakikalık bekleme demekti.
8. **Üretilemedi:** çalışan ajana (Araştırmacı) dokununca kartının açılmadığı bildirildi; güncel kodda, test.3 ve test.4'te açıldı. Sahip kendi hatası olabileceğini söyledi, izlenir.
