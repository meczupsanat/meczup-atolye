# GEL-005 — Görev zinciri ve geri bildirim güvencesi
Tarih: 2026-11-19
Durum: Planlandı — kodlanmadı
Öncelik: P1
Dal: feature/gel-005-gorev-zinciri-guvencesi

## Amaç
Kullanıcı doğrudan oda veya ajana görev vermediği sürece emir akışı kullanıcı → Meczup → oda → ajan; geri dönüş ajan → oda → Meczup → kullanıcıdır. Mevcut sistemde yalnızca yönlendirme etiketi bulunması gerçek aşama yürütümünün kanıtı sayılmaz.

## Mevcut kaynak işaretleri
- tablet/sunucu/atolye.py: task_target, new_task, add_event; /api/gorev ve ajan görev uçları.
- tablet/sunucu/web/atolye.js: route=meczup/room/agent ve görev oluşturma.
- tablet/sunucu/company_ops.py: oda/ajan atama ve ekip görevleri.
- tablet/sunucu/delivery_review.py, phone_deliveries.py: teslim ve sürümlü onay.
Bunların tüm uçtan uca davranışı henüz doğrulanmadı; yapılmış iş yeniden yazılmamalı.

## Gereksinimler
1. Her görev için yetkili kaynak, başlangıç yolu, sorumlu oda/ajan, geçerli aşama, sürüm ve olay geçmişi tekil biçimde tutulur.
2. Normal sohbet görev başlatmaz; görev yalnız açık kullanıcı talimatı veya onaylanmış taslakla açılır.
3. Meczup rotasında Meczup görevi uygun odaya iletir, oda ajanı atar, ajan oda üzerinden teslim eder, oda denetler, Meczup kullanıcıya raporlar.
4. Kullanıcı doğrudan oda/ajan seçtiğinde açık istisna uygulanır; aradaki aşamalar olmuş gibi sahte olay yazılmaz. Sonuç görünürlüğü kullanıcıda kalır.
5. Görev ekranı 'Kimde bekliyor?', 'Sıradaki işlem', 'Engel' ve 'Son onaylanan sürüm' bilgilerini gösterir.
6. Ajan teslimi oda incelemesi olmadan nihai kullanıcı teslimi olarak işaretlenmez; oda/Meczup gerekçeli iade edebilir.
7. Tekrar istek, ağ kopması, eşzamanlı onay, iptal ve yeniden başlatma aynı işi ikinci kez başlatmaz; olaylar izlenebilir.
8. Eser, sürüm, hak, dış paylaşım ve harcama izinleri mevcut denetimleri aşamaz.

## Teknik çalışma sırası
A. Mevcut company_ops / task / teslim kodunu ve testleri okuyup gerçek durum makinesini çıkar.
B. Eksik geçişleri ve yetki kontrollerini geriye uyumlu olarak ekle; canlı veriyi değiştirme.
C. Kullanıcı, Meczup, oda, ajan olaylarını tek görev zaman çizelgesinde görünür kıl.
D. Otomatik Python ve tarayıcı testleri; gerçek MatePad/telefon kabulü ayrıca.
E. PR incelemesi ve kullanıcı onayı olmadan main'e birleştirme yok.

## Kabul testleri
- Meczup üzerinden tek ve çok odalı görev; ajan dönüşü → oda kontrolü → Meczup raporu.
- Doğrudan oda ve doğrudan ajan istisnaları.
- Sohbetten yanlışlıkla görev açılmaması.
- Eksik oda teslimi, reddetme, yeniden atama, iptal, yeniden deneme.
- İki cihazdan eşzamanlı karar, yinelenen request_id, ağ kesintisi.
- Eski 0.64 görevleri ve veritabanı açılabilmeli; önceki onaylar korunmalı.

## Bağımlılıklar
GEL-004 Talimat Derleyici'nin oluşturduğu görev taslakları mevcut görev onayına bağlanır. GEL-001 gerçek cihaz kabulü P0 olarak devam eder.
