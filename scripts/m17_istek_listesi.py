"""M17 · "istek" inceleme listesi (sahibin talimatı, 8 Aralık 2026): kodlamadan önce, ekran envanterinde "istek"
sınıfındaki her öğe için — ne başlatıyor, söylenerek yapılabilir mi, Meczup'a mı yoksa ilgili oda/ajan sohbetine mi
söylenir, neden. Liste sahibe gider; kod sahibin kararından sonra yazılır.

Kullanım: python3 scripts/m17_istek_listesi.py  →  docs/M17_ISTEK_LISTESI.md (üretilir, elle düzenlenmez)
Öğeler ``scripts/ekran_envanteri.py``'den (güncel kod); karar satırları aşağıdaki kurallardan (ilk eşleşen).
"""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import ekran_envanteri as env  # noqa: E402

M = "Meczup"
EVET, KISMEN, HAYIR, YANLIS = "Evet", "Kısmen", "Hayır", "Sınıf yanlış"

# (dosya ya da *, etiket kalıbı, ne başlatıyor, söylenerek?, kime, neden)
RULES = [
    # --- sohbetin kendisi / pencere / seçim: söylenecek bir iş değil
    ("chat-workspace.js", r"^[−×]$", "Sohbet penceresini küçültür / kapatır", HAYIR, "—", "Pencere denetimi; iş başlatmaz (gezinme sınıfına alınmalı)."),
    ("chat-workspace.js", r"«title»", "Açık sohbet sekmesine geçer", HAYIR, "—", "Gezinme; iş başlatmaz."),
    ("chat-workspace.js", r"^Seç$", "Sohbette mesaj seçme kipini açar", HAYIR, "—", "Talimata çevirmenin ön adımı; seçimin kendisi söylenemez."),
    ("chat-workspace.js", r"Talimata çevir|^Derle$", "Seçilen mesajları talimata çevirip işi başlatır", EVET, M, "Zaten sohbetin içinde; “şu üç mesajı iş yap” diye söylenebilir (M17-A3)."),
    ("chat-workspace.js", r"action\.label", "Mesaj altı simgeleri (kopyala, alıntıla, talimata çevir…)", KISMEN, M, "Talimata çevirme söylenebilir; kopyala/alıntı sahibin kendi kullanımı."),
    ("meczup-dialogue.js", r"Meczup’a sohbet mesajı gönder", "Meczup'a mesaj gönderir", HAYIR, "—", "Söylemenin kendisi bu düğme."),
    ("meczup-dialogue.js", r"^Sesle söyle$", "Sesle mesaj (konuşmayı yazıya çevirir)", HAYIR, "—", "Söylemenin sesli yolu."),
    ("meczup-dialogue.js", r"^Dosya ekle$", "Sohbete dosya ekler (📎)", HAYIR, "—", "Dosyayı yalnız sahip seçebilir (cihazdaki dosya)."),
    ("meczup-dialogue.js", r"◉", "Sohbetin bağlı olduğu eseri gösterir / değiştirir", EVET, M, "“Bundan sonra Tecrit üzerine konuşalım” denebilir; Meczup bağlamı kendisi değiştirir."),
    ("meczup-dialogue.js", r"Son eser|Yeni eser / araştırma", "Sohbet bağlamını son esere / yeni esere çevirir", EVET, M, "Eser adıyla söylenir; tek satır soru zaten sohbette."),
    ("meczup-dialogue.js", r"«label»", "Sohbet satırındaki iş düğmeleri (Başlat, Geri al, Yeniden dene…)", EVET, M, "M26 ile doğal cevap: “başlat”, “geri al”, “yeniden dene”."),
    ("calisma.js", r"^Gönder$", "Oda/ajan sohbetine mesaj gönderir", HAYIR, "—", "Söylemenin kendisi."),
    ("calisma.js", r"^@ ", "Oda sohbetinde ajanı anar (@Ajan)", HAYIR, "—", "Mesajın bir parçası; zaten yazarak yapılır."),
    ("calisma.js", r"^Çıkar$", "Önizlemeden bir hafıza kaydını çıkarır", HAYIR, "—", "Ücretli gönderim önizlemesinin parçası (yalnız sahip seçerse görünür)."),
    ("calisma.js", r"Gemini’ye gönder", "Önizlenen bağlamı modele gönderir", HAYIR, "—", "Yalnız sahip “önizle” ayarını açtıysa; varsayılanda yok (M3-soru 2)."),
    ("calisma.js", r"^«boş»$", "Sohbet çalışma biçimi düğmesi / eser kartı açma / Bugün satırı açma", HAYIR, "—", "Gezinme ya da ayar menüsü (gezinme sınıfına alınmalı)."),
    ("calisma.js", r"Son eser|Yeni eser / araştırma", "Eser belirsizken tek satır soru: son eser / yeni eser", EVET, M, "Cevap sohbette eser adıyla verilebilir."),
    ("calisma.js", r"^«label»$", "Ortak düğme yardımcısı (studioButton)", HAYIR, "—", "Envanter yapıtı: yardımcı işlevin kendisi, ekranda tek öğe değil."),
    # --- yeni eser, dosya, bağlantı
    ("calisma.js", r"Eseri güncelle / Eseri oluştur", "Eser kartını oluşturur / adını-türünü-odalarını değiştirir", EVET, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Tecrit adında video eseri aç, Kurgu ve Müzik olsun” denebilir; form yedekte kalır."),
    ("calisma.js", r"^Dosyayı ekle$", "Esere dosya ekler", HAYIR, "—", "Dosyayı yalnız sahip seçebilir; sohbette 📎 aynı işi yapar."),
    ("calisma.js", r"Bağlantıyı ekle", "Esere dış bağlantı (URL) ekler", EVET, M, "Bağlantı mesajla verilir: “şu videoyu Eşik'e ekle”."),
    ("calisma.js", r"«roomNames\[room\]»", "Eser kartından oda sohbetini açar", HAYIR, "—", "Gezinme."),
    ("calisma.js", r"Kural önerisini hazırla", "Kurgu ajanı için kural önerisi hazırlar", EVET, "Ajan sohbeti: Görsel ve Kurgu (ilgili ajan)", "Ajanın kendi yöntemi; ajan sohbetinde “bunu kural yap” denir."),
    ("calisma.js", r"^Görev ver$", "Oda/ajana görev formu açar", EVET, "Oda ya da ajan sohbeti", "Sohbette emir kipiyle zaten görev olur; form yedekte."),
    ("calisma.js", r"Yeni hafıza kaydı|Karar olarak kaydet|Yeni sürüm kaydet", "Hafızaya not / karar / sürüm yazar", EVET, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu karar olarak kaydet” denebilir; karar yine sahibin."),
    ("calisma.js", r"Yanıttan beceri taslağı çıkar", "Ajan cevabından beceri taslağı çıkarır", EVET, "Ajan sohbeti", "“Bu yöntemi beceri yap” ajan sohbetinde denir."),
    ("calisma.js", r"Yayın taslağına al", "Cevabı yayın taslağına aktarır", EVET, "Oda sohbeti: Sosyal Medya", "“Bunu X için taslak yap” Sosyal Medya sohbetinde."),
    ("calisma.js", r"Kampanya taslağına al", "Cevabı kampanya taslağına aktarır", EVET, "Oda sohbeti: Pazarlama", "Pazarlama odasının işi."),
    ("calisma.js", r"Yanıtı ajan klasörüne kaydet|^Dosyayı kaydet$", "Ajan cevabını ajan klasörüne dosya olarak kaydeder", EVET, "Ajan sohbeti", "“Bunu taslaklarına kaydet” denebilir."),
    ("calisma.js", r"Üretim teklifine al", "Cevabı üretim teklifine çevirir", EVET, M, "Üretim teklifi işi Meczup üzerinden açılır."),
    ("calisma.js", r"Yanıtı teslim için düzenle", "Cevabı açık iş teslimine dönüştürür", EVET, "Ajan sohbeti", "Teslimi ajan yapar; “bunu teslim et” denir."),
    ("calisma.js", r"«directLabel»", "⚡ Oda/ajan görev olarak alsın (doğrudan zincir)", EVET, "Oda ya da ajan sohbeti", "Emir kipindeki mesaj zaten görev; düğme M17-A1'de kalkabilir."),
    # --- finans
    ("calisma.js", r"Coinbase fiyatını getir", "Anlık fiyat çeker", EVET, "Oda sohbeti: Finans", "“BTC fiyatı ne?” — Finans odası veriyi kendisi çeker."),
    ("calisma.js", r"Sanal işlemi kaydet", "Sanal portföyde al/sat kaydı", KISMEN, "Oda sohbeti: Finans", "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Sanal işlem söylenebilir; tutar ve yön sahibin kararı (al-sat şimdilik sanal)."),
    ("calisma.js", r"Geçmiş veride dene", "Stratejiyi geçmiş veride sınar", EVET, "Oda sohbeti: Finans", "“Bu stratejiyi son 1 yılda dene” denir."),
    # --- araştırma
    ("calisma.js", r"Crossref", "Akademik kaynak araması", EVET, "Oda sohbeti: Tasarı", "Araştırma Tasarı Odası'nın işi."),
    ("calisma.js", r"Kaynak notu oluştur", "Bulunan kaynaktan not oluşturur", EVET, "Oda sohbeti: Tasarı", "“Şu kaynağı nota al” denir."),
    # --- yayın
    ("calisma.js", r"YouTube’a özel yükle", "Videoyu YouTube'a özel olarak yükler", KISMEN, "Oda sohbeti: Sosyal Medya", "Söylenebilir; yükleme dışa dönük işlem, onay kartı yine gelir."),
    ("calisma.js", r"^Düzenle$|Kartı düzenle", "Yayın / kart taslağını düzenleme ekranını açar", EVET, "Oda sohbeti: Sosyal Medya", "“Açıklamayı kısalt” denir; ekran yedekte."),
    ("calisma.js", r"Yayın bağlantısını kaydet", "Yayımlanmış içeriğin bağlantısını kaydeder", EVET, M, "Yapıldı (M21-b): Meczup bağlantıyı sohbette ve Bugün'de sorar, cevaptaki bağlantı kaydedilir (YouTube ise takibe de girer); form kapalı “Elle seçenekler” altında."),
    ("calisma.js", r"Fırsatı kaydet", "Fırsat / yarışma kaydı açar", EVET, "Oda sohbeti: Analiz Masası", "Fırsat takibi Analiz Masası'nın işi."),
    ("calisma.js", r"Veriyi getir", "Google raporunu çeker", EVET, "Meczup", "Yapıldı (M21-d): Search Console, AdSense, Gmail (ve geliştirici belirteci bir kez verilmişse Google Ads) bağlı Google hesabından kendiliğinden gelir, belirteç istenmez; sohbette istenince getirilir; belirli sorgu formu kapalı “Elle seçenekler” altında."),
    ("calisma.js", r"^Kaydet$", "Model bildirimini kabul eder", YANLIS, "—", "Karar sınıfına alınmalı (bildirime evet)."),
    ("calisma.js", r"Yerel müzik kaydını kurtar", "Yarım kalan müzik isteğinin yerel kaydını kurtarır", EVET, "Oda sohbeti: Müzik Atölyesi", "Meczup takılan işi kendisi kurtarmalı (M26 ilkesi)."),
    ("calisma.js", r"Kaynak ses aralığını sabitle", "Kurgu için kaynak ses aralığını sabitler", EVET, "Oda sohbeti: Görsel ve Kurgu", "“Vokal 0:12–1:40 arası” denir."),
    ("calisma.js", r"görevini aç", "Destek görevinin ekip işini açar", HAYIR, "—", "Gezinme."),
    ("calisma.js", r"labels\[action\]", "Açık işte teslim / düzelt / onayla eylemleri", KISMEN, "Ajan sohbeti", "Teslim ve düzeltme söylenebilir; onay karar sınıfında kalmalı."),
    ("calisma.js", r"Bu videoyu esere bağla ve takip et", "Videoyu esere bağlar, ölçüm takibine alır", EVET, "Oda sohbeti: Analiz Masası", "Yapıldı (M21-a): Atölye'den yayımlanan video kendiliğinden esere bağlanır ve takibe girer; başka video sohbette verilince bağlanır; form kapalı “Elle seçenekler” altında."),
    ("calisma.js", r"Takibe ekle", "Ödeme / tahsilat vadesini takibe ekler (eser muhasebesi; video değil)", EVET, M, "Yapıldı (M29): İş Birlikleri ve Pazarlama ajanları anlaşma/teklif/faturadaki vadeyi kendileri kaydeder; sahip sohbette söyleyince Meczup kaydeder (eksikse tek satır sorar, “geri al” siler); vade yaklaşınca/geçince tek satır hatırlatma; form kapalı “Elle seçenekler” altında."),
    ("calisma.js", r"Esere Pazarlama erişimi ekle", "Esere Pazarlama odasını açar", EVET, M, "Oda erişimini Meczup açar (işe göre kendisi de açıyor)."),
    ("calisma.js", r"«entry\.document_name»|Belgeyi güncelle", "Muhasebe belgesini açar / günceller", KISMEN, "Oda sohbeti: Muhasebe", "Güncelleme söylenebilir; belge dosyası sahipten gelir."),
    ("calisma.js", r"«work\.title»|«item\.title»", "Listeden eseri / yayını açar", HAYIR, "—", "Gezinme."),
    ("calisma.js", r"Kaynağı teslim sürümüne ekle", "Kaynak dosyayı teslim sürümüne bağlar", EVET, "Ajan sohbeti", "Teslimi hazırlayan ajanın işi."),
    ("calisma.js", r"Denetim sonucunu kaydet|Değerlendirmeyi kaydet", "Elle denetim / değerlendirme sonucu yazar", KISMEN, "Oda sohbeti (ilgili oda)", "Oda denetimi kendiliğinden; sahibin kendi değerlendirmesi söylenebilir."),
    ("calisma.js", r"Sesi yerelde oku ve sahne planını kaydet", "Sesten sahne planı çıkarır", EVET, "Oda sohbeti: Görsel ve Kurgu", "Kurgu odasının işi; “sesten sahne planı çıkar”."),
    ("calisma.js", r"Klasöre yerleştir", "Dosyayı oda/ajan klasörüne taşır", EVET, M, "“Bu dosya Kurgu'nun kaynaklarına” denir; çoğu zaman kendiliğinden."),
    ("calisma.js", r"Araç seçeneği ekle|Ajandan araç önerisi al", "Ajana üretim aracı ekler / araç önerisi ister", EVET, "Ajan sohbeti", "Ajanın kendi araç önerisi sohbetten."),
    ("calisma.js", r"Yerel kaydı ve işlem bağlantısını tamamla", "Uzak araç sonucunu yerel kayda bağlar", HAYIR, "—", "Teknik kurtarma; Meczup kendisi yapmalı (otomatik adayı)."),
    ("calisma.js", r"Sonucu seçilen işe bağla", "Kaydı kendiliğinden tamamlanan elle üretim sonucunu seçilen işe bağlar", KISMEN, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Kayıt kendiliğinden (M17-c4); hangi işe bağlanacağı sahibin seçimi, “bu sonucu Kurgu işine bağla” denebilir."),
    # --- atolye.js / masa / index
    ("atolye.js", r"Ekip teslimi", "Görevden ekip teslimini açar", HAYIR, "—", "Gezinme."),
    ("atolye.js", r"«boş»", "Odaya / ajana dokunma, haritada seçim", HAYIR, "—", "Gezinme (oda haritası)."),
    ("automation-studio.js", r"Oda eşlemesini kaydet", "RSS kaynağını odaya eşler", EVET, M, "“Bu kaynak Finans'a gitsin” denir."),
    ("automation-studio.js", r"Taslak oluştur", "Yorum için yanıt taslağı oluşturur", EVET, "Oda sohbeti: Sosyal Medya", "Rutin yorumlar zaten kendiliğinden; diğerleri “cevap yaz” denir."),
    ("cinecode-player.js", r"Kolaj", "6 kareden ön kontrol kolajı üretir", EVET, "Oda sohbeti: Görsel ve Kurgu", "“Ön kontrol kolajını hazırla” denir; çoğu zaman zincir içinde kendiliğinden."),
    ("dis-servisler.js", r"^Gönder$", "Gmail taslağını gönderir", HAYIR, "—", "Dışa gönderim: karar sınıfına alınmalı (yalnız sahip onayıyla)."),
    ("dis-servisler.js", r"Gmail'e taslak", "Gmail'e taslak koyar", EVET, "Oda sohbeti: İş Birlikleri", "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Taslak yazımı odanın işi; gönderim sahipte."),
    ("dis-servisler.js", r"Drive'da ara|Esere al", "Drive'da dosya arar / esere alır", EVET, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Drive'da Eşik notlarını bul, esere ekle” denir."),
    ("dis-servisler.js", r"Dağıtım paketini hazırla", "Müzik dağıtım paketini hazırlar", EVET, "Oda sohbeti: Müzik Atölyesi", "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Müzik odasının işi."),
    # --- bölüm stüdyosu
    ("episode-studio.js", r"«lbl»", "Bölüm stüdyosunda bölüme atlar", HAYIR, "—", "Gezinme."),
    ("episode-studio.js", r"uzman görüşünü al", "Örneklerle uzman görüşü ister", EVET, "Ajan sohbeti", "İlgili ajana sorulur."),
    ("episode-studio.js", r"önizle|maliyet\w* gör|hedeflerini gör", "Yayın / çeviri / tanıtım / reklam önizlemesi ve maliyeti", EVET, M, "Meczup önizlemeyi kendisi yapıp tek satır söyleyebilir; ücret varsa onay kartı gelir."),
    ("episode-studio.js", r"Aynı videoyu kontrol et", "Yüklenen videonun aynı olup olmadığını denetler", EVET, M, "Denetim kendiliğinden olmalı (otomatik adayı)."),
    ("episode-studio.js", r"Dil paketini sabitle", "Bölümün dil paketini dondurur", KISMEN, M, "Söylenebilir; dondurma sahibin kararı (karar sınıfına yakın)."),
    ("episode-studio.js", r"Seçili dillerde düzelt", "Seçili dillerde çeviri düzeltmesi başlatır", EVET, "Oda sohbeti: Yazı Atölyesi", "“İngilizce altyazıda şu satırı düzelt” denir."),
    ("episode-studio.js", r"Devir özetini şimdi yenile", "Orkestra devir özetini yeniler", HAYIR, "—", "Elle yenileme: olayla kendiliğinden olmalı (M13'ün devamı, otomatik adayı)."),
    ("episode-studio.js", r"Ek sahne|Yeni sahne ekle|Sahne değişikliklerini kaydet|Sahneyi sil|Yukarı|Aşağı", "Sahne listesini düzenler (ekle, sil, sırala)", EVET, "Oda sohbeti: Görsel ve Kurgu", "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “3. sahneyi sona al, gece sahnesi ekle” denir; liste yedekte."),
    ("episode-studio.js", r"2\.5D sahne planını oluştur|2\.5D HTML önizleme", "2.5D sahne planı / önizleme üretir", EVET, "Oda sohbeti: Görsel ve Kurgu", "Kurgu odasının işi."),
    ("episode-studio.js", r"Videoyu hazırla", "MP4 üretimini başlatır (bilgisayar istasyonu)", EVET, M, "“Bölüm 2 videosunu hazırla” denir; istasyonu Meczup seçer."),
    ("episode-studio.js", r"Seri oluştur", "Seri açar ve eseri bağlar", EVET, M, "“Eşik'i Ses ve Yankı serisine bağla” denir."),
    ("episode-studio.js", r"Ölçüm kaydı ekle", "Elle ölçüm kaydı girer", EVET, "Oda sohbeti: Analiz Masası", "Yapıldı (M21-c): Instagram/X/TikTok ölçümü 1. ve 7. günde bağlı hesaptan kendiliğinden çekilir (Atölye'den ya da elle paylaşılan gönderi); form kalktı."),
    ("episode-studio.js", r"Taslağı kaydet", "Bölüm metin taslağını kaydeder", EVET, "Oda sohbeti: Yazı Atölyesi", "Taslağı oda yazar; sahip düzeltmeyi söyler."),
    ("episode-studio.js", r"Kalan ölçüm dönemlerini sürdür", "Kalan ölçüm dönemlerini sürdürür", EVET, M, "Kendiliğinden olmalı (otomatik adayı)."),
    # --- flow
    ("flow.js", r"Yine de yerleştir|Klibi çıkar", "Yönü tutmayan Flow klibini yerleştirir / çıkarır", KISMEN, "Oda sohbeti: Görsel ve Kurgu", "Söylenebilir ama karar sahibin (karar sınıfına yakın)."),
    ("flow.js", r"Klibi getir", "Flow klibini cihazdan getirir", HAYIR, "—", "Dosyayı yalnız sahip seçebilir (Flow dışarıda üretilir)."),
    ("flow.js", r"sn$|…", "Flow isteğinin ayrıntısını açar", HAYIR, "—", "Gezinme."),
    # --- esin atlası, hafıza, kayıtlar
    ("gel005.js", r"Kaynaklarda ara", "Esin kaynaklarında arar", EVET, "Oda sohbeti: Tasarı", "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Araştırma Tasarı'nın işi."),
    ("gel005.js", r"Atlas’a kaydet|Kaynağı kaydet|esin kartını", "Kaynağı / esin kartını Atlas'a kaydeder", EVET, M, "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. “Bunu esin atlasına ekle” denir."),
    ("hafiza.js", r"Seriye bağla|Gündeme ekle", "Hafıza kaydını seriye / gündeme bağlar", EVET, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). Söylenebilir."),
    ("hafiza.js", r"«label»", "Hafıza şeridindeki hızlı eylemler", KISMEN, M, "Kayıt ekleme söylenebilir; silme/ayar sahipte."),
    ("kabul.js", r"Şimdi sor|Sürdür|Başla|Baştan başla", "Kabul sihirbazını sürdürür / yeniden başlatır", HAYIR, "—", "Kabul, sahibin kendi denetimi (vazgeç/ayar sınıfına yakın)."),
    ("kayitlar.js", r"«note»", "Hata/öneri kaydında karar eylemleri", YANLIS, "—", "Karar sınıfına alınmalı."),
    ("kayitlar.js", r"Kutuya ekle|Hata taslağı|GitHub’a gönder", "Sonraki tur kutusuna / GitHub'a hata kaydı", EVET, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Bunu hata olarak kaydet / GitHub'a gönder” denir; dışa gönderim onayla."),
    ("kurgu-review.js", r"zaman koduna gözlem", "İzlenen zaman koduna gözlem notu", EVET, "Oda sohbeti: Görsel ve Kurgu", "“1:20'de ışık sert” denir; zamanı oynatıcıdan sahip verir."),
    ("kurgu.js", r"Sesli kaba kurgu önizlemesini aç|SRT sürelerini denetle|WebM video kaydet|WebM videoyu eserin taslaklarına", "Kaba kurgu / altyazı denetimi / WebM üretimi", EVET, "Oda sohbeti: Görsel ve Kurgu", "Kurgu odasının işi; önizleme sonucu sohbete gelir (M26)."),
    ("kurgu.js", r"sn", "Kaba kurguda konuşmacı bölümüne atlar", HAYIR, "—", "Oynatıcıda gezinme (çıktı sınıfına alınmalı)."),
    ("masa.js", r"Meczup Havuzuna Bırak", "Dosyayı ortak havuza bırakır", HAYIR, "—", "Dosyayı yalnız sahip seçer; sohbette 📎 aynı işi yapar."),
    ("masa.js", r"^🎬|^🚀", "Masadaki öneriden üretim / zincir başlatır", EVET, M, "Öneri zaten Meczup'tan; “evet, başlat” denir."),
    ("masa.js", r"^· |·", "Alt akıştaki işi açar", HAYIR, "—", "Gezinme."),
    ("masa.js", r"Eser ekle", "Yeni eser açar", EVET, M, "Yapıldı (M17-d2): doğal cümleyle söylenir, Meczup ya da oda kendisi yapar (kalıp yok). “Yeni eser aç: …” denir."),
    ("masa.js", r"«work\.title»", "Eser seçer", HAYIR, "—", "Gezinme."),
    # --- pazarlama
    ("pazarlama.js", r"Kampanya brifini kaydet", "Kampanya brifi yazar", EVET, "Oda sohbeti: Pazarlama", "Pazarlama odasının işi."),
    ("pazarlama.js", r"Sonucu esere bağla|Kaydı ekle", "Kampanya sonucunu / harcamayı kaydeder", KISMEN, M, "Yapıldı (M22): sonucu ve çıkarımı Meczup YouTube ölçümünden yazar, sen Bugün'de ya da sohbette onaylarsın; harcama/gelir sohbette söylenir ya da Meczup sorarken ister; form kapalı “Elle seçenekler” altında."),
    # --- kişisel stüdyo
    ("personal-studio.js", r"Eseri aç ve Meczup’la devam et|İlk eseri ekle", "Eseri açar / ilk eseri ekler", EVET, M, "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Söylenebilir."),
    ("personal-studio.js", r"Başla, Meczup Yönetsin|Hikâyesini Derle|Bu kapsamla çalışmaya başla|Çalışma kapsamını gör|Düzeltme kapsamını hazırla", "Zinciri başlatır / kapsamı gösterir / hikâyeyi derler", EVET, M, "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Sohbetteki emir aynı zinciri başlatır (M2)."),
    ("personal-studio.js", r"bülten|kaynağı içe aktar", "Bülten / kaynak dosyasını içe aktarır", KISMEN, M, "Yapıldı (M17-e): form kapalı “Elle seçenekler” altında. Dosya sahipten; içe aktarmayı Meczup yapar."),
    ("personal-studio.js", r"görsel kimliği|Sahne tarifini kaydet", "Görsel kimlik / sahne tarifi kaydeder", EVET, "Oda sohbeti: Görsel ve Kurgu", "Kurgu odasına söylenir."),
    ("personal-studio.js", r"beceri öner", "Ajana beceri önerir", EVET, "Ajan sohbeti", "Ajan kendi becerisini önerir."),
    ("personal-studio.js", r"seçili araca gönder|Şablon:", "İçeriği MCP aracına gönderir / şablon seçer", EVET, M, "“Suno'da üret” gibi söylenir; araç Meczup seçer."),
    ("personal-studio.js", r"sanal işlemi|CSV ekstre", "Sanal işlem / ekstre karşılaştırma", KISMEN, "Oda sohbeti: Finans", "İşlem söylenebilir; ekstre dosyası sahipten."),
    ("personal-studio.js", r"«out\.name»", "Çıktı dosyasını indirir", YANLIS, "—", "Çıktı sınıfına alınmalı."),
    ("personal-studio.js", r"«label»|· |/ \(", "Koşu listesinde koşuyu açar / eylem", HAYIR, "—", "Gezinme."),
    # --- eser merkezi
    ("project-center.js", r"«label»", "Eser merkezi form yardımcısı (projectForm)", HAYIR, "—", "Envanter yapıtı: yardımcı işlev."),
    ("project-center.js", r"Seçili dosyaları ekle", "Esere toplu dosya ekler", HAYIR, "—", "Dosyayı yalnız sahip seçer."),
    ("project-center.js", r"Uçtan uca zincir", "Uçtan uca zinciri açar", EVET, M, "Sohbetteki emir aynı."),
    ("project-center.js", r"Teslim paketini kaydet", "Çok dosyalı teslim paketi kurar", EVET, "Ajan sohbeti", "Paketi teslim eden ajan kurar."),
    ("project-center.js", r"kurtar", "Yarım kalan döküm sonucunu yerelden kurtarır", EVET, M, "Takılan işi Meczup kendisi kurtarmalı (M26 ilkesi)."),
    ("project-center.js", r"Yerel kullanım ölçümünü sil", "Yerel ölçüm kaydını siler", YANLIS, "—", "Karar sınıfına alınmalı (silme)."),
    # --- suno
    ("suno.js", r"«option\.label»", "Suno sorusuna cevap verir", EVET, "Oda sohbeti: Müzik Atölyesi", "Cevap sohbette verilebilir."),
    ("suno.js", r"«out\.name»", "Suno çıktısını indirir", YANLIS, "—", "Çıktı sınıfına alınmalı."),
    # --- index.html
    ("index.html", r"Bir hedef üzerinde çalış|Yeni talimat|#task-form|#bottom-brief", "Hedef / talimat formu açar", EVET, M, "Meczup sohbetine yazmak aynı işi yapar; form yedekte."),
    ("index.html", r"Odaya görev ver|Bu ajana görev ver", "Odaya / ajana görev verir", EVET, "Oda ya da ajan sohbeti", "Emir kipindeki mesaj görev olur."),
    ("index.html", r"Meczup’a gönder", "Alt satırdan Meczup'a mesaj gönderir", HAYIR, "—", "Söylemenin kendisi."),
    ("index.html", r"Dosya ekle", "Alt satırdan dosya ekler", HAYIR, "—", "Dosyayı yalnız sahip seçer."),
    ("index.html", r"^Kaydet$|#note-form", "Masa notunu kaydeder", EVET, M, "“Not al: …” denir."),
]


# GEL-026 §1.2 "Sıfır Gereksiz Manuel Adım Yasası" (Gemini planı 9c07983; sahip, 8 Aralık: "önce otomasyon, olmuyorsa
# Elle seçenekler"): para harcamayan, S2 her zaman onayında olmayan, sanatsal/hukuki son yargı istemeyen ve dış API
# imkânsızlığı taşımayan işlem elle kalmaz. Burada söylenmeden, kendiliğinden olabilecekler (ilk eşleşen):
AUTO = [
    ("calisma.js", r"Klasöre yerleştir", "Yapıldı (M17-c5): yüklenen dosya türüne ve eserin odalarına göre kendisi yerleşir; değiştirmek “Elle seçenekler · klasörü değiştir”."),
    ("calisma.js", r"Kaynak notu oluştur", "Yapıldı (M17-c5): Fed/gündem kaynaklarını Meczup kendisi okur (ders + Esin Atlası); sahibin kendi akademik aramasındaki seçim tek dokunuşla nota döner."),
    ("calisma.js", r"Yerel müzik kaydını kurtar|Yerel kaydı ve işlem bağlantısını tamamla", "Takılan işi Meczup kendisi kurtarır (M26 ilkesi)."),
    ("project-center.js", r"kurtar", "Takılan dökümü Meczup kendisi kurtarır (M26 ilkesi)."),
    ("episode-studio.js", r"Aynı videoyu kontrol et|Devir özetini şimdi yenile|Kalan ölçüm dönemlerini sürdür", "Vakti gelince ya da değişince kendisi yapılır."),
    ("calisma.js", r"Bu videoyu esere bağla ve takip et", "Yapıldı (M21-a): Atölye'den yayımlanan her video esere bağlanır, ölçümü kendiliğinden çekilir."),
    ("calisma.js", r"Veriyi getir", "Yapıldı (M21-d): Google raporları bağlı hesaptan kendiliğinden gelir; sohbette istenince de getirilir."),
    ("calisma.js", r"Coinbase fiyatını getir", "Finans masası fiyatı zaten kendisi çeker; ekranda güncel fiyat durur."),
    ("calisma.js", r"Esere Pazarlama erişimi ekle", "Yapıldı (M17-c6): iş Pazarlama'ya gidince eserde erişim kendisi açılır."),
    ("automation-studio.js", r"Oda eşlemesini kaydet", "Yapıldı (M17-c6): oda seçimi değişince kendisi kaydedilir; düğme kalktı."),
    ("calisma.js", r"Kaynağı teslim sürümüne ekle|Kaynak ses aralığını sabitle", "Yapıldı (M17-c5): kampanya işinin fırsat kaynağı teslime kendisi bağlanır; aralık seçilmezse ses bütünüyle kullanılır. Başka kaynak ya da bölüm seçmek Elle’de."),
    ("project-center.js", r"Teslim paketini kaydet", "Yapıldı (M17-c5): ajan teslimi tek dosya, paket gerekmez; sahibin dosyalarıyla paket Elle’de, roller dosya türünden kendisi dolar."),
    ("episode-studio.js", r"önizle|maliyet\w* gör|hedeflerini gör", "Önizleme ve maliyet sonucun yanında kendiliğinden yazılır; ücret varsa onay kartı gelir."),
    ("episode-studio.js", r"Dil paketini sabitle", "Sonucu onayladığında dil paketi kendiliğinden dondurulur."),
    ("cinecode-player.js", r"Kolaj", "Yapıldı (M17-c5): oynatıcı açılınca kendisi çizilir."),
    ("calisma.js", r"Sesi yerelde oku ve sahne planını kaydet", "Yapıldı (M17-c5): üretimde sahne planı film tahtasında sesten kendisi çıkar; KURGU-01 ajan denemesi Elle’de."),
    ("kurgu.js", r"SRT sürelerini denetle", "Yapıldı (M17-c5): dosya seçilip kutular işaretlenince kendisi denetlenir."),
    ("calisma.js", r"Kural önerisini hazırla|Yanıttan beceri taslağı çıkar", "Yapıldı (B1): benzer 3 düzeltmenden somut kural + altın örnek kendiliğinden çıkar, Bugün'de tek dokunuşla onaylanır; elle yazmak Elle’de."),
    ("calisma.js", r"Ajandan araç önerisi al", "Yapıldı (B1): brief hazır gelince ajanın araç önerisi kendiliğinden alınır; düğme Elle’de."),
    ("personal-studio.js", r"beceri öner", "Yapıldı (B1): ajanın kural/beceri önerisi düzeltmelerinden kendiliğinden çıkar; elle önermek Elle’de."),
    ("kayitlar.js", r"Kutuya ekle|Hata taslağı", "Yapıldı (M17-c6): kutu kendisi dolar, kendi fikrin Elle’de; hata taslağı bölüm açılınca kendisi yazılır."),
    ("hafiza.js", r"Seriye bağla", "Yapıldı (M17-c6): adı seriyi taşıyan eser kendisi bağlanır (auto_link); adı geçmeyeni bağlamak Elle’de."),
    ("pazarlama.js", r"Sonucu esere bağla", "Yapıldı (M22): kampanya sonucunu Meczup yazar, sen yalnız onaylarsın."),
    ("episode-studio.js", r"Ölçüm kaydı ekle", "Yapıldı (M21-c): ölçüm bağlı hesaptan kendiliğinden çekilir; form kalktı."),
    ("calisma.js", r"Yayın bağlantısını kaydet", "Yapıldı (M21-b): API'li yayının bağlantısı kendiliğinden kaydedilir; elle yayında Meczup sorar."),
    ("calisma.js", r"Fırsatı kaydet", "Yapıldı (M17-c6): radar ve oda taramaları çağrıları kendisi işler (GEL-025 K9); kendin eklemek/düzeltmek Elle’de."),
    ("hafiza.js", r"Gündeme ekle", "Yapıldı (M17-c6): gündem ve özel günler kendiliğinden izlenir (K9); kendi gündem kaydın Elle’de."),
    ("automation-studio.js", r"Taslak oluştur", "Yapıldı (M17-c6): gündem ve rutin yorum taslakları kendisi yazılır; belirli bir konu Elle’de."),
]


def classify():
    rows = [r for r in env.classify(env.inventory()) if r["karar"] == "istek"]
    compiled = [(f, re.compile(p), rest) for f, p, *rest in RULES]
    out, missing = [], []
    for r in rows:
        name = r["dosya"].removeprefix("web/")
        hit = next((rest for f, p, rest in compiled if f in ("*", name) and p.search(r["etiket"])), None)
        if hit is None:
            missing.append(r)
            continue
        auto = next((why for f, p, why in AUTO if f in ("*", name) and re.search(p, r["etiket"])), "")
        out.append({**r, "ne": hit[0], "soyle": hit[1], "kime": hit[2], "neden": hit[3], "oto": auto})
    return out, missing


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def report(rows):
    counts = collections.Counter(r["soyle"] for r in rows)
    whom = collections.Counter((r["kime"] if r["kime"].startswith(("Meczup", "Oda", "Ajan")) else "—")
                               .split(":")[0].split(" (")[0] for r in rows if r["soyle"] in (EVET, KISMEN))
    lines = [
        "# M17 · \"İstek\" inceleme listesi (sahibin kararı için)",
        "",
        "Bu dosya `python3 scripts/m17_istek_listesi.py` ile üretilir; elle düzenleme. Öğeler güncel koddan "
        "(`scripts/ekran_envanteri.py`, \"istek\" sınıfı), karar satırları betikteki kurallardan.",
        "",
        f"**Toplam {len(rows)} öğe.** (M17 yazıldığında 173 idi; M4–M13 arası sınıflama ve yeni öğelerle bugün "
        f"{len(rows)}.) Sütunlar: ne başlatıyor · söylenerek yapılabilir mi · kime söylenir (Meczup'a mı, ilgili "
        "oda/ajan sohbetine mi) · neden.",
        "",
        "| Söylenerek | Sayı | Anlamı |",
        "| --- | --- | --- |",
        f"| {EVET} | {counts[EVET]} | Sohbette söylenince aynı iş olur; form/düğme \"Elle seçenekler\" altına iner. |",
        f"| {KISMEN} | {counts[KISMEN]} | Söylenebilir ama bir parça sahipte kalır (dosya, tutar, karar). |",
        f"| {HAYIR} | {counts[HAYIR]} | Söylemenin kendisi, dosya seçimi ya da gezinme; söylenecek iş değil. |",
        f"| {YANLIS} | {counts[YANLIS]} | \"İstek\" değil: karar ya da çıktı sınıfına alınmalı (envanter düzeltmesi). |",
        "",
        "Söylenebilenlerin (Evet + Kısmen) gideceği yer: "
        + " · ".join(f"{k} {v}" for k, v in whom.most_common()) + ".",
        "",
        "**Önce otomasyon (GEL-026 §1.2, sahip 8 Aralık):** para harcamayan, her zaman onay listesinde olmayan, "
        "sanatsal/hukuki son yargı istemeyen ve dış API'si olan işlem elle kalmaz. Bu ölçüyle "
        f"**{sum(1 for r in rows if r['oto'])} öğe söylemeye bile gerek kalmadan kendiliğinden** olabilir "
        "(\"Kendiliğinden\" sütunu). Geri kalan \"Evet/Kısmen\" öğeler senin isteğinle başlayan işlerdir (ne "
        "istediğini sen söylersin); onların formları da kapalı \"Elle seçenekler\" altına iner.",
        "",
        "| # | Dosya:satır | Öğe | Ne başlatıyor | Kendiliğinden | Söylenerek | Kime | Neden |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for i, r in enumerate(rows, 1):
        lines.append(f"| {i} | {r['dosya'].removeprefix('web/')}:{r['satır']} | {cell(r['etiket'])} | {cell(r['ne'])} | "
                     f"{cell(('Evet — ' + r['oto']) if r['oto'] else '—')} | {r['soyle']} | {cell(r['kime'])} | {cell(r['neden'])} |")
    lines += [
        "",
        "## Ek · Eser ekranındaki \"Diğer\" (sahip, 8 Aralık: \"bir birini doğuran pencere/düğme/form\")",
        "",
        "Bunlar envanterde \"gezinme\" (iş başlatmıyor, başka ekran açıyor); M17'ye öneri olarak eklendi, **senin onayınla** "
        "kodlanır. Hedef: eser tek sayfa, ayrı ekran açılmaz, en çok bir katman katlanır; eserden bir işe en çok 2 dokunuş.",
        "",
        "| Diğer'deki ekran | Ne olur (önce otomasyon) |",
        "| --- | --- |",
        "| ⚡ Uçtan uca zincir & onay paketi | Kalkar: işin durumu sohbet satırında, sonuç sohbete gelir (M26). |",
        "| Ekip akışı | Eser sayfasında küçük \"Son işler\" bölümü (çalışan / sonucu gelen); ayrıntı Meczup'a sorulur. |",
        "| Rutinler ve karar kutusu | Kalkar: rutinler kendiliğinden çalışıyor, kararlar zaten Bugün'de. Ayar \"Elle seçenekler\"de. |",
        "| Oda erişimini düzenle | Kalkar: Meczup işe göre odayı kendisi açıyor; istersen \"Pazarlama'yı aç\" dersin. |",
        "| Kampanyalar ve çıkarımlar | Sonucu Meczup yazar (M22); sayfada tek satır \"son kampanya: …\". |",
        "| Üretim teklifleri | Bekleyen teklif varsa Bugün'de karar; ekran kalkar. |",
        "| Oda ve ajan dosyaları | Dosyalar bölümü yeter; klasöre yerleştirme kendiliğinden. Ayrıntı \"Elle seçenekler\"de. |",
        "| Performans | Ölçüm kendiliğinden çekilir (M21); sayfada tek satır özet, Meczup haftalık söyler. |",
        "| Muhasebe | Sayfada tek satır (bu ay gelir/gider); girişler sohbetten ya da belgeyle. |",
        "| Sağlayıcılar ve biçimler | Eserle ilgisi yok: Ayarlar'a taşınır. |",
        "| Bölüm stüdyosu, üretim, belgeler, klasörler, gelişmiş araçlar | Otomatik olanlar (yukarıdaki \"Kendiliğinden\" sütunu) kalkar; kalanlar tek kapalı \"Elle seçenekler\" altında. |",
    ]
    return "\n".join(lines) + "\n"


def main():
    rows, missing = classify()
    if missing:
        for r in missing:
            print("kuralsız:", r["dosya"], r["satır"], r["etiket"], file=sys.stderr)
        return 1
    (ROOT / "docs" / "M17_ISTEK_LISTESI.md").write_text(report(rows), encoding="utf-8")
    print(len(rows), "öğe → docs/M17_ISTEK_LISTESI.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
