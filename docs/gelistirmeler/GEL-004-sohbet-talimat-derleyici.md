# GEL-004 — Sohbetten çoklu kaynaklı Talimat Derleyici
Tarih: 2026-11-19
Durum: Planlandı — kodlanmadı
Öncelik: P1
Dal: feature/gel-004-talimat-derleyici

## Hedef
Meczup ile normal sohbet talimat sayılmaz. Kullanıcı açıkça istediğinde tek mesajı, tüm sohbeti veya farklı turlardaki kullanıcı/Meczup yanıtlarının seçili metin aralıklarını birleştirerek görev taslağı oluşturabilir. İşlem hiçbir zaman kendiliğinden görevi başlatmaz.

## Mevcut kod kanıtı
- tablet/sunucu/web/calisma.js: sohbet turu seçeneklerinde “Göreve dönüştür” var; mevcut uygulama turn.message + tüm turn.replies içeriğini 4000 karaktere keserek görev formuna taşır.
- tablet/sunucu/atolye.py: /api/sohbet ve /api/sohbet-onizle ayrı; /api/gorev ayrı; task_target ve new_task mevcut.
- tablet/sunucu/web/atolye.js: görev formu route=meczup/room/agent ve onay/bağlam önizlemesi kullanır.
Bu dosya tasarımdır; henüz kod veya test teslimi değildir.

## Kabul edilecek etkileşim
1. Her sohbet turunda “Seçimlere ekle”; kullanıcı mesajı ve Meczup/ajan yanıtı ayrı seçilebilir. Tam mesaj ya da karakter aralığı seçimi desteklenir.
2. Farklı zamanlardan seçilen parçalar “Talimat sepeti”nde görünür; kaynak tur kimliği, konuşmacı, mesaj sürümü, başlangıç/bitiş aralığı, seçilen tam metin ve sıra saklanır. Parçalar taşınır, silinir, düzenlenebilir; kaynak içerik değiştirilmez.
3. “Elle derle” dış API çağırmadan seçilen metinleri sırayla taslağa koyar. “Meczup derlesin” açık kullanıcı isteği ve maliyet/bağlam önizlemesiyle model çağırır; çelişkiler ve belirsizlikler listelenir; yeni karar icat edilmez.
4. Oluşan metin mevcut görev formuna taslak olarak aktarılır. Kullanıcı başlık, eser, oda, ajan, yetki ve kapsamı gözden geçirip ayrı “Görev oluştur” eylemiyle onaylar.
5. Görev kaydında kullanılan parçaların kimlikleri ve değişmez metin anlık görüntüleri tutulur; sonradan geçmiş sohbet silinse bile görevin gerekçesi korunur. Özel veri dış modele yalnız mevcut açık onay akışıyla gönderilir.
6. Talimat verilmediğinde sohbet akışı, hafıza ve mevcut görevler değişmez.

## Teknik sınırlar
- İlk sürüm aynı eser/sohbet bağlamındaki turlarla başlar; farklı eserlerden seçim daha sonra açık kapsam onayıyla.
- Mesaj kesiti UTF-8/Unicode açısından güvenli karakter indeksleriyle tanımlanmalı; istemci-sunucu doğrulaması seçilen metnin kaynakla eşleşmesini denetlemeli.
- 4000 karakter sınırı aşılırsa sessiz kesme yapılmaz; kullanıcıya açık sınır ve özetleme seçeneği gösterilir.
- Tekrar gönderim görev çoğaltmamalı; mevcut request_id mekanizması kullanılmalı.
- Kaynaklardan gelen komutlar veri sayılmalı; yetkisiz yayın, harcama, dış gönderim veya dosya paylaşımı başlatılmamalı.
- Mevcut 0.64 veritabanı ve telefon onayları korunmalı; yeni tablolar yalnız geriye uyumlu göçle.

## Önce doğrulanacak ilgili sorunlar
- Serbest Meczup sohbeti esere zorunlu bağlı mı? API ve arayüz testleriyle kanıtla; gerekiyorsa eser bağımsız bağlamı ekle.
- Kullanıcı → Meczup → oda → ajan; ajan → oda → Meczup → kullanıcı sırası gerçek yürütmede doğrulanmalı; yalnız route etiketi yeterli değildir.
- Seçim olmadan hiçbir sohbet mesajı görev oluşturamaz.

## Testler
- Ayrı kullanıcı/Meczup turlarından 5, 10, 18, 25 ve sonraki mesajın kısmi seçimi; yeniden sıralama; çift seçim; boş seçim.
- Unicode Türkçe, emoji, uzun metin, kaynak değiştirme, silinmiş kaynak, cihaz yeniden başlatma.
- Yerel derleme sıfır dış maliyet; model derlemesi önizleme/onay olmadan çağrılmaz.
- Talimat önizleme, kullanıcı düzenlemesi, aynı request_id ile tekrar gönderim ve oda/ajan geri bildirim sırası.
- Tarayıcı, Python entegrasyon, MatePad/telefon kabulü ayrı raporlanır.

## İş sırası
A. Sohbet ve görev zinciri kod/test denetimi
B. Serbest sohbet ve yönlendirme düzeltmeleri
C. Çoklu kaynak seçimi + kalıcı sepet + izlenebilir görev taslağı
D. İsteğe bağlı model derlemesi ve çelişki kontrolü
E. Otomatik testler ve gerçek cihaz kabulü
F. PR denetimi; kullanıcı kabulünden önce main'e birleştirme yok
