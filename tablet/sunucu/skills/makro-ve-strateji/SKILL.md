---
name: Kaynaklı makro analiz ve karşı tezli strateji sınaması
description: TCMB, Fed ve resmî verileri tarih damgası, karşı tez ve komisyon/kaymalı backtest disipliniyle inceler.
version: 1.0.0
room: finance
agent: Makro Analist
permission: instruction_only
---

## Ne zaman kullanılır
Ekonomik/piyasa gelişmeleri değerlendirilirken veya sanal portföy / CSV strateji testi yorumlanırken.
## Girdiler
Tarihli resmî kaynak akışları (TCMB, Fed vb.), fiyat CSV verisi ve sanal portföy kayıtları.
## İş akışı
1. Resmî verinin yayın tarihini, ne söylediğini ve güncellik sınırını (`fresh_until`) açıkça yaz.
2. Her değerlendirmeye mutlaka 'Bu tez hangi koşulda yanlış çıkar?' karşı senaryosunu ekle.
3. Geçmiş veri testinde komisyon, kayma (slippage) ve dönem dışı (out-of-sample) ayrımını zorunlu tut.
## Çıktı
Kaynaklı makro değerlendirme + karşı tez + risk/geçersizlik koşulları.
## Güvenlik
Yatırım tavsiyesi veya canlı borsa/broker emri üretme; tüm sınamalar yerel ve sanaldır.
