# GEL-014 — Meczup sohbeti: yanıtı kurtarma, ücretli isteği belirsiz bırakma ve gizlilik

**Tarih:** 18 Kasım 2026. **Dal:** `feature/GEL-014-meczup-sohbet-istek-kurtarma-075` (0.74 / PR #32 üzerinde). Durum: ayrı geliştirme adayı; `main` ve 0.64 cihaz kurulumu değişmez.

## Sorun
0.67–0.74 Meczup serbest sohbetinde aynı `request_id` ile başarılı mesaj tekrar gönderilirse yanıt yerine sadece kimlik dönüyordu. Gemini çağrısı zaman aşımına uğrarsa istek veritabanında sonsuza dek `pending` kalabiliyor, kullanıcı hatanın ne olduğunu bilmeden yeni ücretli bir istek açabiliyordu. Sunucu yeniden başladıktan sonra yarım kalmış ücretli isteğin sonucu belirsizdi. Arayüz ortak çalışma bağlamı paylaşımını varsayılan açık gösteriyordu.

## Uygulama
- `meczup_dialogue.py`: Eski sohbeti/dosyaları silmeden istek tablosuna yalnız `error` alanı eklenir; sunucu yeniden açıldığında `pending` kayıtlar `uncertain` durumuna geçer, **otomatik model çağrısı yeniden denenmez**. Çağrının ağ sonucu ya da kayıt edilmesi başarısız olduğunda bilinmeyen sonuç kalıcıdır. Başarılı istek tekrarında **aynı tam yanıt** SQLite kaydından döner (ücretli modele yeniden gitmeden).
- GET `/api/meczup-sohbet-durum?request_id=...` yalnız ana Atölye kimlik kontrolünden sonra `not_found`, `pending`, `uncertain` veya `done` döner; başarılı kayıt varsa cevap da okunur. Genel sohbet ekranı en fazla 12 çözülmemiş istek kimliği/tarih/durumunu listeler, mesajın metnini burada tekrarlamaz.
- `web/meczup-dialogue.js`: Başarısız/askıda gönderim için **durumu kontrol et** düğmesi, yeniden açılışta bekleyen veya belirsiz isteklerin kontrolü. Ortak eser ve hafıza özeti paylaşımı **varsayılan kapalı**. Her Gemini isteği için onaylı tam istem önizlemesi korunur; sırlar veya özel eser dosyaları otomatik alınmaz. Normal sohbet hiçbir zaman göreve dönüşmez.
- `tablet/test/test_gel014.py`: Tam yanıtı ücret ödemeden tekrar alma, sahte Gemini timeout ve tekrar engeli, restart migration/korunmuş kayıt, kimlik doğrulaması, GET status, UI privacy ve sohbet görev sayısının değişmemesi.

## Bilinçli sınırlar
- **Bilinemeyen çağrı sonucu** dış sağlayıcıdan teyit edilmeden "başarısız, ücretsiz" sayılmaz. `uncertain` mesajı otomatik yeni Gemini çağrısına çevrilmez; kullanıcı yeni mesaj göndermek isterse **ayrı** önizleme, açık onay ve muhtemel yeni maliyet gerekir.
- Gerçek Gemini ücretlendirme bilgisi, geçmiş tamamlanmamış sağlayıcı yanıtı, teknik ağ kesintisinin kesin nedeni ve gerçek MatePad cihazı yalnız taklitle doğrulanmış sayılamaz.
- Bu geliştirme Gemini kalitesini, bağımsız oda yürütmesini, medya üretimini veya yayın entegrasyonunu tamamlamaz. Kişisel Atölye kapsamı, ticari kullanıcı hesabı yok (ADR-017).

## CI ve Codex
Başarılı kaynak test SHA'sı, Android imzasız artefakt, sonuç ve URL ancak gerçek koşudan sonra eklenir. Codex bağımsız incelemesi PR #19 → #21 → #23 → #24 → #27 → #28 → #29 → #30 → #31 → #32 → GEL-014 olarak ilerler. İmzalı APK, gerçek MatePad/Eşik kabulü ve kullanıcı kararı olmadan `main` merge yok.

## Otomatik kaynak doğrulama
`85cd793a67f977e85efd707d29b8ea987040c59a` kodu için [235/235 Python, JS ve proje güvenliği testleri](https://github.com/meczupsanat/meczup-atolye/actions/runs/44400922429) ve [0.75 imzasız Android release build](https://github.com/meczupsanat/meczup-atolye/actions/runs/44400922451) başarılıdır. Artefakt `meczup-075-meczup-chat-recovery-candidate-unsigned`. Başlangıç CI'ı migrasyon eski `INSERT` sorgusunu ve belirsiz çağrı mesajını yakaladı; **düzeltildi ve yeniden 235 test geçti**. Gerçek cihaz/Gemini faturası ayrıca gerekli.
