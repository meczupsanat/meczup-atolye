# Sürüm geçmişi — tarihsel, geri alınamaz kayıt düzeni

Bu klasör **her kaynak/cihaz sürümüne ait doğrulanabilir geçmişi** saklar. Bir öncekinin üzerine yazılmaz. Her kayıt bir sürümün teknik kaynak ve gerçek kabul kanıtını birlikte taşır.

## Şu anda
- **En güncel ayrı dal kaynak adayı:** [0.70-test.1 · Meczup sohbetinde sözlü talimat taslağı](0.70-test.1.md), `feature/GEL-009-sohbetten-sozlu-talimata-070`. 203 Python testi, JavaScript komut regresyonu ve imzasız Android build kaynak SHA `e851a74b5fbb` için başarılı; **Codex, canlı model ve MatePad kabulü yapılmadı, main/kurulu 0.64 değişmedi**.

- **En güncel ayrı dal kaynak adayı:** [0.69-test.1 · Gerçek opsiyonel oda denetimi](0.69-test.1.md), `feature/GEL-008-gercek-oda-denetimi-069`. 203 Python testi ve imzasız Android build kaynak SHA `d615c913842a` için geçti; Codex, cihaz ve canlı hesap kabulü ayrı izlenir; **main ve kurulu 0.64 korunur**.

- **En güncel ayrı dal kaynak adayı:** [0.68-test.1 · Oda yetkisi ve doğru görev yeniden denemesi](0.68-test.1.md), `feature/GEL-007-gorev-yonlendirme-ve-yeniden-deneme-068`. 196 Python testi, JS ve imzasız Android build kaynak SHA `499ff182450f` için başarılı; **Codex, imza ve cihaz kabulü yapılmadı, main ve kurulu 0.64 değişmedi**.

- **En güncel ayrı dal kaynak adayı:** [0.67-test.1 · Serbest Meczup sohbeti, açık talimat ve hiyerarşi](0.67-test.1.md), [taslak PR #23](https://github.com/meczupsanat/meczup-atolye/pull/23). 186 Python test, JS/sürüm kontrolü ve imzasız Android build başarılı. **İmzalı/kurulu sürüm değil, main'de değil.**

- **Yeni ayrı dal kaynak adayı:** [0.66-test.1 · Kişisel Rehber, Esin Atlası ve Gelişim](0.66-test.1.md), `feature/GEL-005-rehber-esin-karar-066`, önceki 0.65 skills temel alınmıştır. **Main ve kurulu 0.64 değişmedi.**

- **Ayrı dalda, henüz imzasız ve kurulu olmayan aday:** [0.65-test.1 · Ajan becerileri](0.65-test.1.md), [taslak PR #19](https://github.com/meczupsanat/meczup-atolye/pull/19). **Main'de değil.**
- **Kullanıcının MatePad'de açtığı son gerçek sürüm:** [0.64-test.1 — imzalı kurulum, MatePad açılışı ve önceki kayıtlar korundu](0.64-test.1.md).
- **Önceki 0.63 ve daha eski sürümler:** PR #1–#9, `docs/DURUM_RAPORU.md` ve `docs/GUNCEL_DURUM_064.md` tarihsel referanstır. Bu eski sürümler için tüm ayrıntıyı tek tek yeniden oluşturulmuş sürüm manifesti varmış gibi sunma.

**Yeni sürümde:** `SABLON.md` kopyasıyla `<version>.md` aç. `project-state.json` yalnız **güncel** kaydı gösterir. `AGENTS.md` ve `docs/00_BASLA.md` genel kaldığı için sürüm numarasıyla eskimez.

## Değişmez iz ilkeleri
- Tarihsel sürüm kaydı ve belirli commit'e bağlanan test delili korunur. Sonradan bir kusur bulunursa eski delili silmek yerine tarihli düzeltme/not eklenir.
- İmzasız APK'nın SHA-256'sı, imzalı APK'nın SHA-256'sı ile aynı değildir; paket türü açık yazılır.
- Kaynak commit, GitHub Actions derlemesi, son imzalı APK ve gerçek cihaz kabulü **ayrı kimlikler/kanıtlardır**.
- CI artefaktları süreli olabilir; kalıcı sürüm kaydı en az dosya adı/özeti/kaynak ve güvenli teslim konumunu tanımlar.
- `main` sonraki sürüme ilerlerken önceki kaynak commit ve sürüm delili kaybolmaz.
- İmza anahtarı, şifreli yedek parolası, OAuth sırları ve özel eserler GitHub'da yoktur.

[Her sürümün kapanış protokolü](../SURUM_VE_DEVIR_PROTOKOLU.md)
