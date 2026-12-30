# Yol haritası ve bu gecenin kararları

**13 Aralık 2026 · 0.86-test.2 · temiz kurulum sonrası inceleme, esin kaynakları ve tek yol haritası**

Bu kayıt, 12–13 Aralık gecesi sahiple konuşularak verilen kararları ve üzerinde anlaşılan 33 maddelik yol haritasını depoda tek yerde tutar. Bir sorun çıkarsa ne planlandığı ve neden böyle karar verildiği buradan görülür. İnceleme kodu `docs/son-hal-plani-20261203` dalında `1f2f6e9` üzerinde okudu; uygulama kodu, APK ve `main` bu kayıtla değişmedi. Karar özeti [ADR-027](../KARAR_GUNLUGU.md).

## 1. Kararlar (sahip, 12–13 Aralık)

| Konu | Karar |
|---|---|
| Depo düzeni | [ADR-026](../KARAR_GUNLUGU.md) planı `chore/depo-duzeni-20261212` dalında hazır: PR #49 merge commit ile `main`e, 3 `arsiv/` etiketi, diğer dallar ve boş taslak sürüm sayfası silinir. **15 Aralık'ta sahibin "Uygula" kararıyla `main`e alındı (`40f2d2a`); eski dallar ve taslak sürüm sayfası sahip tarafından silindi, `arsiv/` etiketleri açılamadı (noktalar `main` geçmişinde) (ADR-026).** Sahip `main` güncellemesini en sona aldı: önce inceleme ve yol haritası, düzeltmeler, ardından `main` (yol haritası 16. madde). |
| GEL-008, GEL-009, GEL-010 | Etiket yok. Sahip: "Bu gel 8 9 10 etiketleri ihtiyaç değil gördüğüm kadarıyla." GEL-008/009 kapalı PR #25/#26 sayfalarında kalır; GEL-010'un 4 commit'i dalıyla silinir. |
| Belgeler | Sahip: "Eğer bunlar bizim için faydalı olacaksa düzenlemeyi dahil edelim ama şuanki halleri daha doğru ya da kullanışlı ise karışmayalım." Yalnız 11 platform sayfası [KURULUM](../KURULUM.md)'da toplandı (130 → 120 belge); Windows, macOS, Linux, Android, iPadOS, HarmonyOS ve telefon yolları korunur. |
| Eşik Bölüm 2 bağı | Sahip: "eşik bölüm 2 yı sen onu karıştırma." Yol haritası Eşik Bölüm 2 yayınına bağlanmaz; 10 Aralık'taki "Eşik yayınına kadar yeni özellik yok" dondurması (Dİ-2) bu iş için kalktı. Yol haritası tek sırada yürür. Sahip: "işimizi bitince o süreci yürüteceğim ve sonucunu paylaşacağım." |
| Elle seçenekler | Silinmez, geri plana çekilir. Tasarım düzeltmesi (13) sırasında her ekranda tek küçük "elle yap" bağlantısının arkasına saklanır, göze batan formlar o sırada kalkar. Haftalık otomasyon önerisi elle yapılanları saymaya devam eder; formların tamamen kalkması zamanla bu önerilere göre olur (30). Sahip: "Bu daha mantıklı bence." |
| İleriye kalanlar | Telefon uygulaması (M16), Telif Takip Ajanı (K3) ve kabul sihirbazından tanıtım kipi (ticari fikir, kişisel Atölye'de kodlanmaz) sona kalır. |
| Kolay kurulum paketleri | Sahip: "kolay kurulum paketleri ihtiyaç ama onları dışarıda bırakmamak lazım." Windows, macOS ve Linux paketleri yeni özellikler arasına girdi (29). |
| Mevcut özellikler | Ajan önerisi, kademeli model düzeni (sohbet ücretsiz modelde, işler ücretli modelde, pahalı model yalnız Meczup'ta; odalar ve ajanlar ücretsiz sürümde, kota bitince uygun fiyatlı modelle %80 barajına kadar), tıklama kaydından haftalık otomasyon önerisi ve GitHub'a hata kaydı gönderme kodda var; yeniden önerilmez. GitHub bağlantısı henüz kurulmadı (18). Hedef çalışması bir esere bağlı olmak zorunda değildir. |

## 2. Temiz kurulum sonrası görülen sorunlar (11–13 Aralık)

Tablete 11 Aralık'ta temiz kurulan 0.86-test.2'de sahibin ekran görüntüleri ve anlatımıyla görülenler (kabul 17–18/110):

- Bazı düğmeler genel "Yerel işlem tamamlanamadı" uyarısı veriyor, asıl hata hiçbir yere yazılmıyor.
- Kabul sihirbazı geri gitmiyor; ileri adımlarda zaman zaman hataya düşüyor.
- Pencereler boş ya da yarım açılıyor ("Ses dökümü tarifesi", "Bir hedef üzerinde çalış").
- "Bir hedef üzerinde çalış" işi doğrudan başlatmıyor, form zincirine açılıyor.
- Kartlarda yarım cümleler, ham iç kimlikler, uzun ham adresler, çevrilmemiş ve iki kez yazılan kaynak metni, İngilizce iç oda adı, ham iç düzeltme notu.
- Kişi adı algısı İngilizce başlıklarda anlamsız isim çiftleri çıkarıyor; alakasız haberler süzgeçten geçiyor.
- Çelişen sayılar: "Benim Atölyem" 17 karar varken 0 gösteriyor, haftalık hafıza özeti hep 0, boş ilke formları.
- Gece yedeği alınmayınca sahibi elle Ayarlar'a yönlendiriyor.
- Her ekranda "Elle seçenekler" katmanları ve 43 ayrı açılır pencere; pencere içinde pencere.
- Tasarım yoruyor: hiyerarşi yok, kutu içinde kutu, satırlar tablet genişliği boyunca, boşluk az. Renk ve kimlik iyi.

Sahibin amacı: "Atölye benim tüm işlerimi otomatize edecek, yalnız manuel kalması gerekenler ve manuel olması çok daha mantıklı olanlar bana kalacak."

## 3. Esin kaynakları

Sahibin paylaştığı 4 X gönderisi incelendi. Ajan kurma rehberi özetinden "her değişikliği küçük bir sınama kümesiyle ölç" dersi; oyun araçları listesinden "ajan arayüzü gerçek tarayıcıda gezip bozuk ekranı yakalasın" fikri (19); model harcama denetimi isteminden radarın toplu okunması, uzun talimatların önbelleğe alınması ve döngülere tavan (25) alındı. 230 hazır rol ajanı deposu işe yaramadı.

## 4. Yol haritası (tek liste)

> **25 Aralık'taki durum.** Aşağısı 13 Aralık'ın kaydıdır; yapılanlar burada işaretlidir. Kodda: 1–11, 13, 17 (Dİ-5 kod biçimi dışında), 19–29, 34–40. Cihaz bekleyen: 12, 14, 15. Sahipte: 16'nın Private kısmı, 18. Açık: 30–32 ve Dİ-5. 33 yalnız fikirdir. Kurulum sürümü 0.87-test.2 oldu ([sürüm kaydı](../surumler/0.87-test.2.md)); sıra artık [22 Aralık incelemesinde](2026-12-22-butun-ve-eksikler.md).

Sahip: "hepsini yapacağız." Büyüklük: küçük = bir çalışma oturumu, orta = 1–2 gün, büyük = birkaç gün. Her adımdan sonra sahip yeni APK'yı kurup ekrana bakar; "tamam" ölçütü o ekranda hata, boş pencere ya da yarım cümle kalmaması.

### A. Düzeltmeler

| # | Ne | Büyüklük |
|---|---|---|
| 1 | Asıl hatayı var olan hata kaydına yaz, ekranda tek satır Türkçe neden göster | Küçük |
| 2 | Kabul sihirbazında Geri, bir önceki sorulan adıma dönsün | Küçük |
| 3 | Pencere veri gelmeden açılmasın; boş ve yarım pencereler | Orta |
| 4 | Ses dökümü tarifesini sahibe sormayı kaldır | Küçük |
| 5 | Metni ortadan kesmeyi kaldır | Küçük |
| 6 | Kartı sadeleştir: kısa kaynak adı, iç kimlik ve oda anahtarı yok, ham iç not yok, kaynak metni iki kez yok, "Listeyi kopyala" ham işaretleme vermesin | Orta |
| 7 | Alaka süzgecini puanlı yap, isim algısını düzelt | Orta |
| 8 | "Bir hedef üzerinde çalış" tek adım, eser isteğe bağlı | Orta |
| 9 | Çelişen sayılar ve boş ilke formları | Küçük |
| 10 | Gece yedeği alınmayınca kendisi yeniden denesin | Küçük |
| 11 | Termux güncelleme betiği: imza parmak izi okuma, Huawei'de dosya açma, GitHub bağlantısı | Küçük |
| 12 | Cihazda doğrulanacaklar: etiketsiz mavi kutucuk, Redaktör bağlam paneli, "Senfoni" eserinin kaynağı; ekran kapalıyken uzun işin durup durmadığı (WakeLock, 14 Aralık incelemesi; manifestte izin yok, cihaz kanıtı yok); sunucu durdurulunca ekranın yeniden açılıp açılmadığı | Küçük |
| 13 | Tasarım düzeni (şart): kutu içinde kutu yok, dar satır, hiyerarşi, boşluk; "Elle seçenekler" tek küçük "elle yap" bağlantısına iner | Büyük |

### A-Ek. Hafıza Sarayı incelemesinden gelen düzeltmeler (14 Aralık)

Sahip (14 Aralık): "5 düzeltme nedir bunlar eğer yapılmalıysa yapalım tabi kurulum öncesi". Kaynak: [GEL-027](../gelistirmeler/GEL-027-hafiza-sarayi-ve-evrensel-irade-mimarisi.md) (Taslak PR #51, bu dala birleştirildi) notundaki iddiaların kodda doğrulananları. Kurulumu değiştirmez, ekrana yeni pencere eklemez.

| # | Ne | Büyüklük |
|---|---|---|
| 34 | Temiz kurulumda yedekten geri yükleme: ilk açılışın kurduğu boş veri klasörü yedeğe engel olmasın (kenara alınır); hata olunca asıl Türkçe neden ekranda; sahip durdurunca Atölye kendiliğinden yeniden başlamasın | Küçük |
| 35 | Gece öğrenmesi model çağrısını veritabanı yazma kilidi açıkken yapmasın | Küçük |
| 36 | Havuzdaki ve okunan kaynaktaki PDF'in metni ajana ulaşsın; trend sentezi kaynak başına 500 harfte kesilmesin | Küçük |
| 37 | Sahibin onayladığı uzman çoklu oda yönlendirmesinde odanın ilk ajanıyla ezilmesin | Küçük |
| 38 | "Satılabilir / Etsy / Gumroad" sözü tek başına işi PDF ürününe çevirmesin | Küçük |
| 39 | Sanat dışı yeni işe Ses ve Yankı sahne/vokal kuralı yapışmasın ("Genel" anayasa); tek eser ya da son sohbet, açıkça başka konudaki işi eski esere bağlamasın (GEL-027 C-Ek 1, sahip 15 Aralık: "Yap") | Küçük |
| 40 | Seri aitliği türden/başlık kelimesinden değil, seriye aitlikten (sahip 15 Aralık: "şablonlara sıkıştırma atölyeyi", "tahminle de yürüsün"): seri bağı ya da seri kararının eseri adıyla anması → bağ kendiliğinden; yalnız kavram benzerliği → Atölye sorar; yeni eser formunda isteğe bağlı seri seçimi; 39'daki tür/kelime kuralı kaldırıldı. Başla belgesine gerçek `main` durumu yazıldı | Küçük |

### B. Kapanış: sürümü `main`e almak

| # | Ne | Kim |
|---|---|---|
| 14 | A'daki düzeltmelerle yeni APK: CI yeşil, imzasız APK, Termux'ta imza ve kurulum | Kurulum sahibin |
| 15 | Kabul sihirbazını bitir (S29, şu an 18/110) | Sahip yalnız yargı verir |
| 16 | `main`i güncelle (ADR-026 planı), sürüm etiketi kendiliğinden, depoyu yeniden Private yap | Private yapmak sahibin. **15 Aralık: `main` güncellendi (`40f2d2a`), `v0.86-test.2` etiketi açıldı, eski dallar silindi; Private sahibin.** |
| 17 | Dİ-7 (yapıldı, depo düzeni dalında), Dİ-8 PR boyut uyarısı, Dİ-5 kod biçim temizliği ayrı PR, Dİ-11 sürüm başına "kaç elle adım kalktı" satırı | Kendiliğinden |
| 18 | GitHub belirtecini bağla: hatalar ve kabul raporu tek dokunuşla GitHub'a gider (kod hazır) | Bağlantı sahibin |

### C. Yeni özellikler

| # | Ne | Büyüklük |
|---|---|---|
| 19 | Ajan arayüzü kendisi gezsin: her sürümde pencereleri açıp boş, yarım ya da hatalı olanı raporlasın | Büyük |
| 20 | Aynı olayı tek kartta topla | Orta |
| 21 | Görülüp geçilen kartı ölç, "bu kart gelmesin mi?" önerisine çevir | Orta |
| 22 | Ekran bütçesi: her sürümde pencere ve form sayısı | Küçük |
| 23 | "Bu sürümde ne değişti" ekranı | Küçük |
| 24 | Tek dokunuşla güncelleme: yeni APK'yı bulup indirme ve kurma | Orta |
| 25 | Model harcaması: radarı toplu oku, uzun talimatları önbelleğe al, döngülere tavan | Orta |
| 26 | "Paylaş → Meczup Atölye" (Dİ-9) | Orta |
| 27 | Yayın öncesi hak kapısı (Dİ-10) | Orta |
| 28 | Odaların önerileri ayda bir paket, seçilenler GitHub'a iş olur (S30-9) | Orta |
| 29 | Windows, macOS ve Linux için kolay kurulum paketi | Orta |

### D. İleriye

| # | Ne |
|---|---|
| 30 | Elle formların tamamen kalkması: haftalık otomasyon önerilerine göre zamanla; elle yapılması gereken işler kalır |
| 31 | Telefon uygulaması (M16) |
| 32 | Telif Takip Ajanı (K3, ayrı geliştirme) |
| 33 | Kabul sihirbazından tanıtım kipi (yalnız fikir; kişisel Atölye'de kodlanmaz) |

## 5. Çalışma sırası (sahip, 13 Aralık 23:40)

Sahip: "evet önerdiğin yoldan gidelim." İlk 5 düzeltme (1–5) bitince ekranlara dokunmayan dört yeni özellik sıraya girer: model harcaması (25), kolay kurulum paketleri (29), "Paylaş → Meczup Atölye" (26), yayın öncesi hak kapısı (27). Bunlar tasarım düzeltmesini beklemez, ama hepsi aynı haftalık kullanım sınırını paylaştığı için aynı anda değil sırayla yapılır. Kalan düzeltmeler (6–12) ve tasarım (13) bunları izler; ekran ve kart özellikleri (19–24, 28) tasarımdan sonra gelir.

İnceleme sonrası (14 Aralık): A-Ek (34–38) PR #50 dalında yapıldı; 15 Aralık'ta sahibin onayıyla C-Ek'in ilk parçası da 39 olarak eklendi. Aynı incelemenin önerdiği büyük işler (yaşayan iş sınıfları, yerel bilgi kasası, açık veri kapıları, tablo birleştirme) sahip ayrıca karar verince C ve D'ye eklenir.

## 6. Sıradaki adım

*(Geçti: sahibin evetiyle 13–15 Aralık'ta yapıldı; bugünkü sıra [22 Aralık incelemesinde](2026-12-22-butun-ve-eksikler.md).)* İlk düzeltmelere `main`den ve tabletteki uygulamadan bağımsız ayrı bir dalda başlamak sahibin "evet"ini bekliyor. Depo düzeni ("uygula") yol haritasının 16. maddesinde, düzeltmeler ve kabulden sonra yapılır.
