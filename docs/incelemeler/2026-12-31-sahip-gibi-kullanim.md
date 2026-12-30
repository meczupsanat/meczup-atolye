# 31 Aralık 2026 · Atölye'yi sahip gibi kullanma incelemesi

**0.87-test.6, dal `fix/tablet-denemesi-20261229`.** Gerçek sunucu, gerçek ekran (1176×754 ve 754×1176), taklit Gemini ve taklit X/Threads. İş verildi, düzeltildi, paylaşıldı, kart reddedildi, işin ortasında uygulama öldürüldü, kota dolduruldu. **Durum: sahip listeyi görmeden kritikler düzeltilmez; liste temizlenmeden `main` ve kurulum istenmez.**

## Kritik (çalıştırıp görüldü)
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

## Orta (çalıştırıp görüldü)
1. Bugün'de karar bekleyenler ilk ekranda görünmüyor; önünde sayaç satırları ve piyasa kartı var.
2. "… kartını reddet, bu konu ilgimi çekmiyor": kart yerinde kaldı. Nedensiz "kartını reddet" çalışıyor. (Gerçek modelin bu sözü nasıl anlayacağı denenmedi.)
3. Düzeltme metni hiç değiştirmeden dönerse yeni sonuç diye sunuluyor.
4. Oda sohbeti açıkken işin sonucu pencereye düşmüyor; kapatıp açınca geliyor.
5. Kota doluyken verilen iş "birazdan başlar" diyor; kota açılınca da sıradaki deneme on dakikada bir.
6. Aralarında boş satır olan numaralı liste ekranda 1, 1, 1 diye görünüyor.
7. Oda sohbeti açıkken Ayarlar açılınca sohbet Ayarlar'ın üstünü kapatıyor.
8. Bugün'deki "Sıradaki yayın" saati üç saat geri (UTC): 01:16 yerine 22:16.
9. İçinde "şifre" geçen haberin kartı "Hesap ayarı ya da silme" nedeniyle onaya düşüyor.
10. Onaylanmış işin ayrıntısında hâlâ "okuyup karar ver" yazıyor; sonuç balonunda işin adı yok; her işte ad değiştirme kutusu ve model ayrıntısı çıkıyor.

11. Tablette: Bugün'ün tarihi gece yarısından sonra eski günde kalıyor (sayfa açılırken bir kez yazılıyor); özel gün sayacı UTC gününe bakıyor, 00.00–03.00 arası bir gün fazla.
12. Tablette: Meczup'un "Model şu an cevap vermiyor" cümlesi "Talimata çevir" simgesiyle işe döndü; o cümleyle eser açıldı, oda sahipten konu istedi.
13. Tablette: sohbetteki sözler "İş olarak başlatayım mı?" diye onaya birikiyor; iş satırında açılmayan odalar tek tek sayılıyor; "Sonraki tur önerisi" satırı cevabın içinde görünüyor; sohbet küçükken yazı kutusundan taşıyor.

## Kaldırılması önerilenler (karar sahibin)
Yönetim (Eserler, Yayın takvimi ve Gelişim'in tekrarı) · Haftalık plan (Yayın takvimi'nin tekrarı) · Gündem ve Fırsatlar (yalnız Fırsat takibine götürüyor) · Bugün'deki dokunuş, teslim, harcama ve model çağrısı satırları · her işteki "Eser adını Atölye verdi" kutusu.

## Çalışan
İş verme, adıyla düzeltme, silme ve geri alma, metni platforma göre düzelttirme, kart onayı ve reddi, kapak çizimi, kota doluyken cevap. İşin ortasında öldürülen uygulama açılınca iş kendiliğinden sürdü, kayıp olmadı.

## Denenmedi
Burada gerçek Gemini, gerçek hesaplar ve MatePad (tablettekiler sahibin ekranlarından), telefon paneli, Suno, Flow ve video, gece yedeği.
