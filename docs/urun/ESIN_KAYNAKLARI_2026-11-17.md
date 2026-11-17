# 17 Kasım 2026 görüşmesi — Atölye için esin ve ürün kararları

**Tür:** Gelecek kodlama oturumları için kaynak-gerekçe kaydı.  
**Dayanak:** Kullanıcının bu sohbet içinde açıkladığı hedef ve tercihleri; sonradan geliştirilmiş teknik tasarım alternatifleri ayrıca işaretlenir.  
**Durum:** Fikirler kaydedildi; 0.64'te uygulandığı iddia edilmez. Kullanıcıya ait özel finansal rakamlar, özel ilişki/yaşam bilgileri veya yayımlanmamış eserler kaydedilmez.

## Görüşmeden çıkan kabul edilmiş tasarım ilkeleri

| ID | Kullanıcı ihtiyacı / söylenen temel fikir | Ürün ilkesi | Uygulamadaki karşılığı |
| --- | --- | --- | --- |
| INS-01 | Fikirleri üretmek, gerçekleştirmek ve test etmek; zaman kazanmak | Atölye fikir → araştırma → prototip → test → karar → kayıt döngüsüne hizmet eder | Fikir kimliği, sonraki adım, ölçülebilir kabul, maliyet/zaman kaydı |
| INS-02 | Sanat ve gelir faaliyetleri bir arada olabilir | Ekonomik sürdürülebilirlik, sanat ve toplumsal fayda birbirini dışlamaz | Modül/oda seçenekleri; hiçbir oda zorunlu ücret veya canlı mali işlem açmaz |
| INS-03 | Atölye başka üreten insanlara hizmet verebilecek ticari ürüne dönüşebilir | Kişisel 0.64'ü koruyup ürüne dönüşme olasılığını **test edilebilir hipotez** yap | `docs/urun/TICARI_ATOLYE_VIZYONU.md`; ticari ürün ayrı kabul gerektirir |
| INS-04 | Kullanıcı uygulamayı indirir veya tarayıcıda açar; **kendi adını taşıyan sohbet düğmesi** görür | Karmaşık panellerden önce kişiye hitap eden erişilebilir giriş | Kullanıcının onayıyla görüntülenen ad / kişisel “Rehberimle konuş” çağrısı |
| INS-05 | Rehber kullanıcıyla bir süre sohbet eder, ihtiyaçları belirler | Form zorunluluğu değil; kısa, kademeli, atlanabilir sohbet | Amaç, mevcut işler, öncelik ve çalışma biçimini sor; konuşmayı kesip sonra sürdür |
| INS-06 | Sohbet sonunda **oda sürümü/taslağı ekrana gelir**, kullanıcı hemen ekleyebilir ya da sonraya bırakabilir | Çıkarım öneridir; kullanıcı istemeden oda veya görev oluşturulmaz | Öneri ekranı → düzenle → onayla/sonraya bırak → sürümlü çalışma alanı |
| INS-07 | Rehber **Meczup'un işini de yapar** | Sohbet karakteri ile koordinasyon merkezi aynı kullanıcı yüzüdür | İstek analizi, uzman odaya yönlendirme, görev takip, sonuç inceleme, izin isteme |
| INS-08 | İleride her kullanıcının farklı ihtiyaçları olabilir | Tek ortak güvenli çekirdek, kullanıcıya özgü oda seçimi, ad ve sunum | İlk kişiselleştirme; yeni kullanıcıya ayrı app kodu üretme |
| INS-09 | Tek araç veya sohbet hafızasına bağımlılık zararlı | Kullanıcı tarafından görülebilen/düzeltilebilen sürümlü hafıza ve GitHub'da kod/devir hafızası | Kalıcı ürün kayıtları ile kişisel özel veriyi ayır |
| INS-10 | Birden çok yapay zekâ yardımcı olabilir, ama eleştirel olmalı | Aynı fikir için otomatik alkış/uygulama değil; alternatif, risk, kanıt ve tercih | Rehber gerektiğinde olumsuz değerlendirme yapar; sonucu açıklamadan emredici karar üretmez |

## Teknik ekibin ürettiği öneriler — kullanıcının ayrı kabulüne ve teste açık

- Rehberin kullanıcıya görünen **kimliği/tonu** ile sunucunun **yetkisini** birbirinden ayır. İsim değişikliği izin artışı değildir.
- Bir **rehber profili** yalnız açıkça onaylanmış alanlardan oluşsun; ham sohbetten otomatik kalıcı kişisel profil çıkarma. Taslak/kanıt/onay ayrımı olmalı.
- Aynı uygulama çekirdeği kişisel kullanımda **tek çalışma alanı**, gelecekte ticari modelde **ayrı kullanıcı/tenant veri sınırları** ile çalışabilsin. Ticari kimlik/ödeme henüz mevcut kabul değildir.
- İlk sürümde yeni odalar **sabit ve kaynakta desteklenen** `workspace_tools.ROOMS` listesinden seçilsin. Modelin hayal ettiği oda, izin verilmiş çalışır özellikmiş gibi görünmesin.
- Eski kullanıcıya zorunlu “ilk tanışma” gösterme: **“Atölyemi Rehber ile gözden geçir”** seçeneği; mevcut eserler, dosyalar, roller ve onaylar yerinde kalır.
- Ticari fiyat stratejisi: abonelik / lisans / reklam veya karma biçimler **hipotez**. Net gelir ve maliyet gerçek pazar testi olmadan vaat edilmez.
- ArshivAI'nin daha önce tanımlanan **AI bağlamı/hafızası sorunu** bir esin noktasıdır; önceki ArshivAI kodu, tasarımı veya fikrî mülkiyeti burada aktarılmış kabul edilmez. Bu projeyle birleştirmek ayrı karardır.

## Gereksinimlerin öncelik sırası

**Yapılacak — kişisel Atölye için ilk uygulanabilir parça:** rehberin konuşması veya metinle yönlendirme; mevcut oda kataloğundan taslak çıkarması; kullanıcıya farkı sunması; açık onayla sürümlü tercih olarak saklanması; sonra düzenlenebilmesi. **GEL-002.**

**Sonra test edilecek — ticari keşif:** yeni kullanıcının adla başlayan ilk sohbeti, farklı profil örneklerinde uygun oda önerileri, hesaplar arasında veri izolasyonu, ödeme isteği ve destek maliyeti. **GEL-003.**

**Şimdilik kapsam dışı:** ilk sohbette sıfırdan modül kodlaması; otomatik dış servis hesabı bağlama; otomatik harcama/yayın/mesaj; gerçek ticari çok kullanıcılı sisteme taşınmadan önce kullanıcının özel Atölye verisini kopyalama.

## Bağlantılar
[Kuruluş felsefesi](../KURULUS_FELSEFESI.md) · [Ticari ürün vizyonu](TICARI_ATOLYE_VIZYONU.md) · [GEL-002](../gelistirmeler/GEL-002-065-rehber-oda-taslagi.md) · [GEL-003](../gelistirmeler/GEL-003-ticari-karsilama-pilotu.md) · [Mimari](../MIMARI_HARITASI.md)


## 18 Kasım 2026 — doğrulanabilir dış referanslara geçiş
[Atölye Esin Atlası — ilk dış kaynak taraması](ESIN_ATLASI_ILK_TARAMA_2026-11-18.md) bu görüşmeden türeyen ilkeleri gerçek GitHub kaynakları, resmî teknik dokümanlar, YouTube örnekleri ve topluluk geri bildirimleriyle karşılaştırır. **Araştırma dalında taslaktır; kodlanmış özellik veya geliştirme onayı değildir.**
