# Atölye'nin bütünü ve eksikler (22–23 Aralık 2026) — özet

Kararları: [ADR-030](../KARAR_GUNLUGU.md). Ayrıntılı kayıt ve deneme cümleleri depo dışında; burada kişisel bilgi ve eser metni yok. Taban: `799ce95` (0.87-test.1). Yöntem: bütün belgeler ve kod birlikte okundu; Atölye taklit modelle çalıştırılıp işler **sohbetten** verildi. İki ayrı yapay zekâ aracı bağımsız inceledi; bulgular tek listede birleşti, liste 23 Aralık'ta kapandı.

**Sonuç:** İşi yürüten iskelet (silsile, onay, düzeltme, zamanlama) çalışıyor. Odayı oda yapan kısım (kendi verisi, defteri, modelsiz işi) parça parça var ama işe bağlı değil. Model kapalıyken on odaya verilen on işten sonuç çıkmadı.

**Neden testler yakalamadı:** parçanın var olması "Tamam" sayıldı; test gerçekte oluşmayan bir değeri kendisi yazdı ya da gerçek açılışta olan bir şeyi hiç yaşamadı. Bu yüzden "Tamam"ın şartı değişti (ADR-030, madde 9).

Durum sütunu iş bitince güncellenir. "Açık" = denemesi bugün kalıyor.

## A · Yanlış davranış
| No | Ne oluyor | Durum |
|---|---|---|
| A1 | Sonuç beklerken günlük söz ya da başka bir iş emri "paylaş" sanılıyor | Denemesi geçti, 23 Aralık (`test_a1_ne_isteniyor.py`) |
| A2 | Yeni emir, önceki yazının düzeltmesi sanılıyor | Denemesi geçti, 23 Aralık (`test_a1_ne_isteniyor.py`) |
| A3 | Günlük söz bekleyen işi onaylıyor | Denemesi geçti, 23 Aralık (`test_a1_ne_isteniyor.py`) |
| A4 | "tara" ya da "araştır" geçen cümle on odayı taramaya çıkarıyor | Denemesi geçti, 23 Aralık (`test_a4_arastirma.py`) |
| A5 | Yeni konu eski esere yapışıyor (25 ilgisiz emrin 13'ü) | Denemesi geçti, 23 Aralık (`test_a5_yeni_konu.py`); 24 Aralık eki: konusu örtüşen yeni yazı sorulur (ADR-038) |
| A6 | Parola sorusu açıkken uzun tek kelime parola sanılıp siliniyor | Denemesi geçti, 23 Aralık (`test_a6_parola.py`) |
| A7 | Meczup getirdiği sonucun metnini görmüyor | Denemesi geçti, 23 Aralık (`test_a7_sonucun_metni.py`) |
| A8 | Dinî hüküm cümlesi onaya düşmüyor | Denemesi geçti, 23 Aralık (`test_a8_dini_hukum.py`) |
| A9 | Adında "şiir" ya da "kitap" geçen her iş sahibin kitabı sayılıyor | Denemesi geçti, 23 Aralık (`test_a9_kitap_korumasi.py`); 24 Aralık eki: başlayamayacağı işi baştan söyler (ADR-038) |
| A10 | Karar, adı söylenen esere değil başka esere yazılabiliyor | Denemesi geçti, 23 Aralık (`test_a10_dogru_eser.py`) |
| A11 | Kitap koruması metne değil eserin adına bakıyor | Denemesi geçti, 23 Aralık (`test_a9_kitap_korumasi.py`) |
| A12 | Birkaç saat sonra az çok adıyla anılan eser tanınmıyor | Denemesi geçti, 23 Aralık (`test_a12_ertesi_gun.py`) |
| A13 | Günlük emirlerin yarıya yakını emir sayılmıyor | Denemesi geçti, 23 Aralık (`test_a13_emir.py`); 24 Aralık eki: ajana söylenen emir (ADR-038) |
| A14 | Birden çok iş beklerken adı söylenene değil en son gelene işlem yapılıyor | Denemesi geçti, 23 Aralık (`test_a14_hangi_is.py`); 24 Aralık eki: paylaşma sorusuna yalnız açık evet (ADR-038) |
| A15 | Yeni tablette yedekten dönülemiyor: Atölye kendi yazdığı satırı sahibin kaydı sayıyor | Denemesi geçti, 23 Aralık (`test_a15_yeni_tablet.py`); cihazda denenmedi |
| A16 | Veritabanı kilidi tutulurken modele soruluyor: donma, kalıp metin, reddedilen mesaj | Denemesi geçti, 23 Aralık (`test_a16_kilit.py`). Hiç model bağlı değilken yazılan yerel taslak C11'de kalktı |
| A17 | Güncelleme, paketin main'in çıktısı olduğunu doğrulamadan imza parolasını kullanmaz; emin değilse Meczup sorar | Denemesi geçti, 24 Aralık (`test_a17_paketin_kaynagi.py`) |

## B · Kararlaştırılmış, kodda yok
| No | Karar |
|---|---|
| B1 | Yarım iş birikince yeni iş önerisi dursun. **Denemesi geçti, 24 Aralık (`test_b1_yarim_is.py`)** |
| B2 | Ücretsiz kotadan sahibin payı ayrılsın. **Denemesi geçti, 24 Aralık (`test_b2_sahibin_payi.py`)**; gerçek kota sınırlarıyla denenmedi |
| B3 | Çelişkide sahibin kararı, resmî ve akademik kaynak haberin üstünde. **Denemesi geçti, 24 Aralık (`test_b3_kaynak_sirasi.py`)** |
| B4 | Meczup hatayı söylesin, pohpohlamasın. **Denemesi geçti, 24 Aralık (`test_b4_hatayi_soyler.py`)**; gerçek modelin kurala uyması denenmedi |
| B5 | Bilgi kasası ve eski konuşmalar sohbette de çalışsın. **Denemesi geçti, 24 Aralık (`test_b5_hafiza_sohbette.py`)** |
| B6 | 17 başlangıç kararı kendiliğinden yüklensin. **Denemesi geçti, 24 Aralık (`test_b6_baslangic.py`)** |
| B7 | Her platform kendi metnini alsın. **Denemesi geçti, 24 Aralık (`test_b7_kendi_metni.py`)** |
| B8 | Önce kotasız dene. **Kuralın denemesi geçti, 23 Aralık (`test_b8_once_kendi_araci.py`)**; görsel kısmının (açık arşiv, çizim) denemesi geçti, 25 Aralık (`test_c8_cizim.py`, `s17_cizim_browser.cjs`, ADR-046); gerçek arşivle ve cihazda denenmedi |
| B9 | Model yokken ve kota doluyken soruya cevap. **Denemesi geçti, 24 Aralık (`test_b9_modelsiz_cevap.py`, `test_b9_soylenen_karar.py`; karşılaştırma, sahibin sınırı, eş anlam, iki kaydı birleştirme, modelin cevabından kalan ve akademik kapılar `test_b9_kalan.py`; benzer ad, gündem, kendi yazımız ve bulunmuş yayın `test_b9_bes_eksik.py`)**; gerçek Vikipedi, Crossref ve cihazda denenmedi |
| B10 | Oda kendi verisi ve aracıyla çalışsın. **Denemesi geçti, 23 Aralık (`test_b10_oda_verisi.py`)**; gerçek hesapların verisiyle denenmedi |
| B11 | Aynı bilgi için ikinci kez model harcanmasın. **Denemesi geçti, 23 Aralık (`test_b11_tekrar.py`)** |
| B12 | Öğrenilen plan devreye girsin. **Denemesi geçti, 23 Aralık (`test_b12_ogrenilen_plan.py`)** |
| B13 | Öğrenme ve kayıt, ajanın yazdığı gerçek metinden beslensin. **Denemesi geçti, 23 Aralık (`test_b13_gercek_metin.py`)** |

## C · Yarım
| No | Konu |
|---|---|
| C1 | Sanat kuralı sanat dışı işe sızıyordu. **Denemesi geçti, 24 Aralık (`test_c1_sanat_sizmasin.py`)**; model yokken yazılan kalıp metindeki sanat dili C11'de |
| C2 | Günlük notun konusu sabitti. **Denemesi geçti, 24 Aralık (`test_c1_sanat_sizmasin.py`)** |
| C3 | Kendi kütüphanesine bakma yalnız iki odadaydı. **Denemesi geçti, 24 Aralık (`test_c3_kutuphane.py`)** |
| C4 | Tek düzeltmeden çıkan ders eserde kalıyor. **Denemesi geçti, 23 Aralık (`test_c12_defterler.py`)** |
| C5 | Kabul sihirbazı uzun ve eski ölçüte bağlıydı. **Denemesi geçti, 24 Aralık (`test_c5_kabul.py`)** |
| C6 | Sohbete yapıştırılan kitap metni ücretsiz modele gidiyor. Denemesi geçti, 23 Aralık (`test_a9_kitap_korumasi.py`) |
| C7 | Düzeltmede önceki metin gereksiz yere yeniden gidiyordu. **Denemesi geçti, 24 Aralık (`test_c7_duzeltme_istemi.py`)** |
| C8 | Sıfırdan resim çizen yol yok. **Denemesi geçti, 25 Aralık (`test_c8_cizim.py`, `s17_cizim_browser.cjs`, ADR-046)**; cihazda denenmedi |
| C9 | Meczup'un karakterinin dayanağı yoktu. **Denemesi geçti, 25 Aralık (`test_c9_karakter.py`, ADR-048)**; gerçek modelin sesi tutturması denenmedi |
| C10 | Sahneler arası aynı karakter, kelime düzeyi altyazı yoktu. **Denemesi geçti, 25 Aralık (`test_c10_ayni_kisi.py`, `test_c10_kelime_altyazi.py`, ADR-049, ADR-050)**; gerçek Flow'la ve tablette denenmedi |
| C11 | Kota dolunca ya da model yokken kalıp paylaşım metni yazılmaz. **Denemesi geçti, 25 Aralık (`test_c11_kalip_metin.py`, ADR-044)** |
| C12 | Ortak havuzun düzeni, dosya kopyaları. **Denemesi geçti, 23 Aralık (`test_c12_defterler.py`)**; tablette denenmedi |
| C13 | İş sınıfı kelimenin ilk harflerine bakıyordu. **Denemesi geçti, 24 Aralık (`test_c13_is_siniflari.py`)** |
| C14 | Seriye ve her yere söyleyerek karar. **Denemesi geçti, 24 Aralık (`test_c14_karar_yeri.py`)** |
| C15 | Esin kaynağı, hata kaydı ve referans söyleyerek geri alınır. **Denemesi geçti, 24 Aralık (`test_c15_geri_al.py`)** |
| C16 | Uygulama kapanınca iş ancak 15 dakika sonra sürüyordu. **Denemesi geçti, 24 Aralık (`test_c16_kapaninca.py`)** |
| C17 | Telefon kapısı yalnız gerekince açılır. **Denemesi geçti, 24 Aralık (`test_c17_telefon_kapisi.py`)** |
| C18 | Sahip bakarken de bildirim geliyordu. **Denemesi geçti, 24 Aralık (`test_c18_bakarken_bildirim.py`); cihazda denenmedi** |

## D · Belge ve kayıt
| No | Konu | Durum |
|---|---|---|
| D1 | 16 ve 22 Aralık kararları günlükte yoktu | ADR-029, ADR-030 (23 Aralık) |
| D2 | İki incelemenin özeti depoda yoktu | Bu dosya ve [15 Aralık özeti](2026-12-15-kurulum-oncesi-inceleme.md) (23 Aralık) |
| D3 | Geçilmiş kararların yanında "geçti" yazmıyor | Yazıldı (25 Aralık) |
| D4 | Eski yer ve sürüm anlatan belgeler | Bugünkü hâle çekildi (25 Aralık) |
| D5 | Denemede kalan işlerde "Tamam" yazıyordu | Kaldırıldı (23 Aralık) |
| D6 | PR #56'nın açıklaması, eski dal ve kayıtlar | Yapıldı (25 Aralık): açıklama güncellendi, 5 kayıt kapandı, esin taraması dalının (`756f486`) notları alındı; dalı silmek sahipte, oturumun izni yetmedi |
| D7 | Aynı sürüm adıyla farklı kod | 0.87-test.2, kod 92 (25 Aralık) |

## Sıra (sahip 23 Aralık'ta onayladı)
0. D1, D2, D5; sonra A16 ve A15.
1. Önce A14, sonra A1–A13 ve C6: tek tasarım. Meczup önce hangi işten ve eserden söz edildiğini, sonra ne istendiğini anlar; emin değilse sorar; cevabında işin adını söyler.
2. Önce B13, sonra C12, C4, B10–B12 ve B8'in kuralı.
3. ~~B5, B9~~ (ADR-034).
4. ~~B1–B4~~ (ADR-035).
5. ~~B9'un kalanı, C14, C15~~ (ADR-036); ~~ajan birleştirme (36 → 30, `test_ajan_birlesimi.py`), B6, C1–C3, C7, C13~~ (ADR-037; kalan üç kontrol ve iki eski kusur ADR-038); ~~B7~~ (ADR-039), ~~C5~~ (ADR-040); ~~gündem paylaşımı~~ (ADR-041); ~~C16–C18, A17~~ (ADR-042). 5. adım bitti.
6. ~~Paylaşım kartı sohbetten de yönetilir~~ (ADR-043), ~~C11~~ (ADR-044), ~~B8'in görsel kısmı ve C8~~ (ADR-046).
7. ~~Model açıkken de önce kendi hafızası ve taraması (`test_once_kendisi.py`)~~ (ADR-047); ~~C9~~ (ADR-048); ~~C10~~ (ADR-049, ADR-050). 7. adım bitti.
8. Kapanış: ~~D3, D4, D7, 0.87-test.2, 0.86-test.2 geçiş denemesi (`migrate_086.py`), D6, CI, imzasız APK~~; kalan: kurulum, S29 kabulü.
