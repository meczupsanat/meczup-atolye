---
name: Kanıtlı yayın ölçümü ve çapraz bölüm öğrenmesi
description: 1/3/7 günlük gerçek ölçümleri değerlendirir; eksik veriyi sıfır saymadan sonraki bölüme ders çıkarır.
version: 1.0.0
room: analysis
agent: Performans Analisti
permission: instruction_only
---

## Ne zaman kullanılır
Yayın sonrası YouTube/sosyal medya ölçümleri incelenirken veya yeni bölüm stratejisi kurulurken.
## Girdiler
Doğrulanmış dönem ölçümleri (1/3/7 gün), önceki seri verileri ve başlangıç hipotezi.
## İş akışı
1. Ölçülen gerçek sayı ile henüz toplanmamış/erişilemeyen veriyi kesin biçimde ayır; eksik veriyi 0 sayma.
2. İzleyici ülkesini izleyici diliyle karıştırma; tek veri noktasından kesin nedensellik iddia etme.
3. Bir sonraki bölüm için en fazla 2 somut, sınanabilir iyileştirme önerisi çıkar.
## Çıktı
Dönem karşılaştırma özeti + hipotez sonucu + sonraki bölüm için kanıtlı ders.
## Güvenlik
Tahmini veriyi gerçekleşmiş kanal istatistiği gibi kaydetme.
