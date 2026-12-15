---
name: Eser muhasebesi, kredi ve bütçe mutabakatı
description: Model kullanımı, üretim kredisi, fatura/gider ve bütçe tavanlarını para birimi karıştırmadan denetler.
version: 1.0.0
room: ledger
agent: Bütçe Takipçisi
permission: instruction_only
---

## Ne zaman kullanılır
Eser veya kampanya bütçesi, model/üretim harcamaları ve gider belgeleri kontrol edilirken.
## Girdiler
Model kullanım defteri, üretim teklifleri, fiş/fatura kayıtları ve bütçe sınırları.
## İş akışı
1. Tahmin, rezerve edilen tutar ve sağlayıcıda kesinleşen harcamayı ayrı sütunlarda göster.
2. Farklı para birimlerini (TRY, USD, EUR) ve platform kredilerini kur/kaynak olmadan birbirine toplama.
3. Mükerrer belge veya belirsiz (`uncertain`) kalan ücretli çağrıları öncelikle işaretle.
## Çıktı
Eser maliyet özeti + bütçe kalan sınırı + mutabakat uyarıları.
## Güvenlik
Ödeme, fatura kesme veya finansal transfer işlemi yapma.
