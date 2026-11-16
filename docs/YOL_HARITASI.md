# Güncel iş yönü ve sıradaki tek adım

**Bu bir yaşayan belgedir; yeni sürümde güncellenir.** Geçerli sürümün kesin adı ve testi için `../project-state.json` (depo kökü) ve [sürüm kaydına](surumler/README.md) bak.

## Şu anda
- **Kurulu ve kullanıcı tarafından açılmış:** `0.64-test.1`. MatePad'de eski eser/görev/dosyalar kullanıcıya göre korunuyor.
- **Henüz tamamlanmadı:** gerçek uçtan uca özellik, telefon, yedek geri yükleme ve sanatsal/gerçek hesap kabulü.
- **Sıradaki tek iş:** [GEL-001 — 0.64 gerçek cihaz ve eser kabulü](gelistirmeler/GEL-001-064-gercek-kabul.md). Kullanıcı yeni özel yedek alır, sonra gerçek Eşik ve telefon zinciri dener. Diğer modüller bir toplu oturumda.
- **Değişiklik yapmadan önce:** `main` kaynak ağacındaki mevcut implementasyonu oku, PR #8 ve #9'da zaten tamamlanan işleri tekrar etme.

## Sıralı büyüme
| Öncelik | Amaç | Dayanak / kabul |
| --- | --- | --- |
| **P0** | 0.64 cihaz, yedek, gerçek Eşik, telefon sürümlü onay, paket, gerçek DOCX ve ekip kökeni | GEL-001; yalnız geçmiş otomatik test yetmez |
| **P1** | Eşik'in gerçek sahne/güfte/sesle hizalı kısa tesliminden nelerin eksik olduğu; final video render/kurgu kararı | Yeni GEL aç; gerçek master/izin ve cihaz koşullarını ayır |
| **P1** | İz ve Gölge'de üç gerçek kayıt, seçili dosya/sıra/izin ve okunur ses-görüntü pilotu | Gerçek A/B/C dosyası ve kişi izinleri |
| **P1** | Meczup kitabından gerçek bir şiirin biçim korunarak redaksiyon/çıkış kabulü | Mühürlü asıl ile çalışma nüshası ayrımı |
| **P2** | Tekrarlanan ses/görsel/belge işlerini azaltan güvenli otomasyon, günlük kullanım sadeleşmesi | İlk gerçek üretimden ölçülen sürtünmeler |
| **P2** | Uygun zamanda güvenli uzaktan erişim, yetkili sağlayıcılar, daha taşınabilir masaüstü ve yayın ölçümü | Ayrı gereksinim, yetki ve ücret doğrulaması |

## Bu dosyanın kapanış kuralı
Her çalışmanın sonunda şu satırları güncelle:
- **En son doğrulanan sürüm/commit**, geçerli GEL ve PR.
- **Neyi teknik olarak tamamladık?** Hangi test tam olarak geçti?
- **Kullanıcı hangi gerçek cihaz/yaratıcı kararı verdi?**
- **Engel, risk ve tek sıradaki iş** nedir?

İşin izini yalnız sohbet mesajında tutma. Açık görünen, henüz onaylanmamış bir fikri bitmiş özellik diye taşıma.
