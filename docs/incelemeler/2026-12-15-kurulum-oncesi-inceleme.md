# Kurulum öncesi inceleme (15–16 Aralık 2026) — özet

Commit mesajlarında geçen **K**, **Ö**, **L** ve **soru** numaralarının karşılığı. Ayrıntılı kayıt depo dışında; burada kişisel bilgi yok. Kaynak: `main` @ `bce5ef4` (0.86-test.2). Yöntem: yedi turda kod okuma, uygulamayı temiz veriyle tablet ve telefon boyutunda gezme, taklit modelle iş verme, tam test takımı. Kararları: [ADR-029](../KARAR_GUNLUGU.md).

> Buradaki maddeler L1–L23 ile PR #56'da kodlandı. 22 Aralık'taki denemeler bir kısmının tutmadığını gösterdi; bugünkü durum için [22 Aralık incelemesi](2026-12-22-butun-ve-eksikler.md) geçerlidir.

## Kritik bulgular (K)
Dikkat: 1 Aralık kararları da K1–K17 diye numaralı ([ADR-024](../KARAR_GUNLUGU.md); orada K1 tek odalık iş, K13 kitap koruması). Buradakiler 15 Aralık bulgularıdır.

| No | Bulgu |
|---|---|
| K1 | Model yokken şablon metin "teslim" diye geliyor |
| K2 | Kabul paneli incelenen ekranın üstüne biniyor |
| K3 | Aynı iş iki onay açıyor; onay sayıları ekranlar arasında çelişiyor |
| K4 | Yeni konudaki iş eski esere yapışıyor |
| K5 | Açık soru varken "sil" sözü sonuca gitmiyor |
| K6 | "paylaş" içeriğe bakmadan sabit üç platforma veriyor |
| K7 | Dosya ekleme ayrı form; yazılan not yok sayılıyor |
| K8 | Elenen haber yine kaydediliyor ve iş hattına giriyor |
| K9 | Ajana doğrudan verilen iş kaybolmuş görünüyor, esere yapışıyor |
| K10 | Gündem ve haftalık plan kodda gömülü sabit metin |
| K11 | Bekleyen plan yarışı: tek emir üç iş açıyor |
| K12 | "paylaş" yayına iç özeti ve ham sahne klibini koyuyor |
| K13 | Hak kapısı yalnız bir yayın yolunda |
| K14 | Kota dolunca uygun fiyatlı modele geçiş yok |
| K15 | Sanal portföy esere bağlı ve iki ayrı sistem |
| K16 | Siyasi ad geçen yorum kalıp sayılıp onaysız yanıtlanıyor |
| K17 | Gece yedeği yeni cihazda açılamıyor |
| K18 | Tablette finans işçisi hiç çalışmıyor |

## Önemli bulgular (Ö), konu konu
| Konu | Numaralar |
|---|---|
| Ana ekran, sohbet yerleşimi, düğmeler, teknik dil | Ö1, Ö2, Ö4, Ö5, Ö8–Ö11, Ö17, Ö18 |
| Ara rapor, sonuç etiketi, kabul bildirimi | Ö6, Ö7, Ö12, Ö13 |
| "Ayarlar'a git" yerine Meczup'un sorması | Ö3, Ö31, Ö45, Ö54 |
| Model, kota, bütçe | Ö14–Ö16, Ö45–Ö47 |
| Kaynak süzgeci, fırsat, ad algısı, sanata kodlu tarama | Ö19–Ö24 |
| Oda, ajan, rutin, hafıza ve esin ekranları | Ö25–Ö28, Ö30 |
| Hata kaydı | Ö29 |
| Üretim hatları: Suno, Flow, kurgu, dublaj | Ö32–Ö35 |
| Eser merkezi, "elle yap", yayın takvimi, paylaş menüsü | Ö36–Ö39 |
| Bağlantılar ve dış servisler | Ö40–Ö43, Ö58 |
| Yorum yanıtının dili ve kimliği | Ö44 |
| Finans ekranı ve öngörü satırı | Ö48, Ö49 |
| Yedek ve geri yükleme | Ö50–Ö53 |
| Güncelleme | Ö55, Ö56 |
| Ayarlar pencereleri, dil | Ö57, Ö59 |

## Düzeltme listesi (L)
| No | Ne |
|---|---|
| L1 | Arka plan iş listesi tek yerde (K18) |
| L2 | Yedek ve geri yükleme (K17, Ö50–Ö54) |
| L3 | Google için tek "Bağla" (Ö40) |
| L4 | Model yokken şablon teslim yok (K1, Ö14, Ö15, Ö22) |
| L5 | Model kademesi ve bütçe (K14, Ö16, Ö45–Ö47) |
| L6 | Konu ve eser yapışması (K4, K7, K9) |
| L7 | Tek iş, tek kayıt, tek onay (K3, K9, K11, Ö1, Ö32) |
| L8 | Ara rapor yok, sonuç ayrı (Ö6, Ö12, Ö13, Ö49) |
| L9 | Meczup sorar (Ö3, Ö31, Ö54) |
| L10 | Dışa giden her şey (K5, K6, K12, K13, K16) |
| L11 | Kaynak süzgecinde tek karar (K8, Ö19–Ö21, Ö23) |
| L12 | Gömülü sabit metin kalkar (K10) |
| L13 | Güncelleme yolu (Ö55, Ö56) |
| L14 | Kabul ve küçük düzen (K2, Ö7–Ö9, Ö11, Ö17) |
| L15 | Hata kaydı (Ö29) |
| L16 | Belgeler ve sürüm kaydı |
| L17 | Üretimde elle kalanlar (Ö33–Ö35) |
| L18 | Finans, tek portföy (K15, Ö48) |
| L19 | Bağlantılar tek yerde (Ö41, Ö42, Ö58) |
| L20 | Ekran yükü (Ö2, Ö4, Ö5, Ö10, Ö18, Ö25–Ö28, Ö30, Ö36–Ö38, Ö57) |
| L21 | Kapsam ve dil, tek tarama (Ö24, Ö39, Ö43, Ö44, Ö59) |
| L22 | Kod bakımı: iş motorlarının birleşmesi, `atolye.py`'nin bölünmesi. **Kurulumdan sonra** |
| L23 | Yaşayan hafıza: bilgi kasası, "doğrulanmalı" etiketi, açık veri, iş sınıfları |

## Sahibe sorulan yedi soru
| Soru | Cevap (16 Aralık) |
|---|---|
| 1. Listenin ikinci kısmı da kurulumdan önce mi? | Evet; yalnız L22 sonraya |
| 2. İmza parolası | Cihaz kasasında, tek dokunuş |
| 3. Taramanın kapsamı | Tek oda tarar, genel gündem dahil |
| 4. Esin taraması dalı | İşe yarayanı katılır, dal sonra silinir |
| 5. "paylaş" hangi platforma | Varsayılan hepsi, her biri kendi yapısında; uymayan atlanır, Meczup söyler |
| 6. Sanal portföy kendiliğinden işlem yapsın mı | Evet, sanal para; getirisi kıyaslanır |
| 7. Eser başı bütçe sınırı | Kalkar; yalnız aylık sınır |
