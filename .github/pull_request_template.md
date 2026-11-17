## Kapsam ve karar
- İlgili GEL: `GEL-XXX`
- Hedef **kişisel Meczup Atölye**. Ticari ürün için **kod değişikliği yok**.
- Neden gerekli, hangi gerçek ihtiyacı karşılıyor?
- Mevcut kaynakta zaten olanlar incelendi mi? Yeniden yazılmayan işlevler:

## Bağımsız çalışma
- [ ] Değişiklik **`main` dışında ayrı dalda** hazırlandı.
- [ ] Doğrudan `main` güncellemesi yapılmadı.
- [ ] Uygulama kodu/JavaScript/Android değişiyorsa geriye uyum ve migrasyon etkisi değerlendirildi.

## Kontroller
- [ ] `Version / docs / secrets guard` — bu PR SHA'sında yeşil.
- [ ] `Python unit and regression suite` — bu PR SHA'sında yeşil.
- [ ] Değişen UI/Android/cihaz/gerçek eser/harici sağlayıcı için gerekli ilave testler kaydedildi ya da **çalıştırılmadı** yazıldı.
- [ ] Gereken gerçek MatePad/telefon/kullanıcı kabulü alındı; gerekmiyorsa gerekçesi yazıldı.
- [ ] Özel eser, canlı DB, gizli anahtar/parola/token veya kişisel gelir bilgisi GitHub'a yüklenmedi.
- [ ] Veri yedeği ve geri dönüş yolu değerlendirildi.

## Ticari Atölye — SADECE BELGE
- [ ] [Ticari ürün etki günlüğü](../docs/urun/TICARI_URUN_ETKI_GUNLUGU.md) bu PR için güncellendi (**etkisi yok** ise öyle yazıldı).
- [ ] Ticari kod, hesap, ödeme, reklam veya SaaS özelliği eklenmedi.
- Not edilen gelecek ürün hipotezi / belirsizlik:

## Birleştirme kararı
- Kullanıcıya özetlenen testler, kalan riskler, etkilenen sürümler:
- Karar: **PR'ı inceleme ve test tamamlanana kadar `main`e birleştirme**.
- Koruma durumu: GitHub ayarında aktif olarak teyit edildi mi? **[ ] Evet [ ] Hayır — Henüz kilit yok**
