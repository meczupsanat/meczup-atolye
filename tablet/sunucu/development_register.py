"""Local development debt / evidence register derived from the user-approved gap audit.

The registry does not contact GitHub or automatically mark anything 'tested'.
Only review notes are editable in the app; facts about CI/device are separately verified.
"""
import json
import re

import workspace_tools as studio

# id, area, title, state, priority, reference, next evidence / acceptance
ITEMS = [
("GEL-001","Kabul","0.64 Eşik, telefon, DOCX, ZIP ve yedek gerçek kabulü","device_pending","P0","docs/gelistirmeler/GEL-001-064-gercek-kabul.md","Gerçek MatePad, eser, güncel dosya/önizleme, eski onay ret ve boş test hedefi."),
("GEL-006","Sohbet","Meczup serbest sohbet, açık talimat ve oda/ajan hiyerarşisi","source_candidate_067","P0","docs/gelistirmeler/GEL-006-serbest-meczup-sohbeti-hiyerarsi-067.md","Gerçek cihazda selam görev değildir; konuşmadan talimat ayrı onaylanır, üç doğrudan/merkezî yol sınanır."),
("GEL-007","Yönlendirme","Oda yetkisine uygun merkezî görev ve doğru yeniden deneme rotası","source_candidate_068","P0","docs/gelistirmeler/GEL-007-gorev-yonlendirme-yeniden-deneme-068.md","Hem ana talimat hem ekip işi izinli odaya gider; muğlak/yetkisiz iş durur, eski rota ve veriler korunur."),
("GEL-008","Oda izleri","Ajan tesliminin otomatik ön kontrol ve kaynak özeti","unsigned_candidate_069","P1","docs/gelistirmeler/GEL-008-oda-teslimleri-ve-kabul-069.md","Oda kaydı gerçek eser kontrolü değildir; imzalı cihaz/gerçek teslim kabulü açık."),
("GEL-009","Araştırma","Esin Atlası Crossref künye araması","unsigned_candidate_070","P1","docs/gelistirmeler/GEL-009-esin-atlasi-kaynak-kesfi-070.md","Makale okundu varsayılmaz; canlı kaynak/DOI/canlı cihaz testi gerekli."),
("GEL-010","Oda analizi","İsteğe bağlı ücretli ikinci Gemini oda metin denetimi","unsigned_candidate_071","P1","docs/gelistirmeler/GEL-010-oda-ai-denetimi-onayli-071.md","Açık onay, model maliyet, gerçek Gemini, cihaz ve özel bağlam sınırları test edilir."),
("GEL-011","Koordinasyon","Meczup planının oda/ajanlara açık onayla sıralı devri","source_candidate_072","P0","docs/gelistirmeler/GEL-011-meczup-plan-onayli-oda-akisi-072.md","Konuşma kendiliğinden emir değil; yetkili oda planı onaylanır ve sonraki iş için teslim incelemesi şart."),
("GEL-012","Akıllı planlama","Gemini’den isteğe bağlı plan önerisi ve ayrı insan plan onayı","source_candidate_073","P0","docs/gelistirmeler/GEL-012-gemini-meczup-plan-onerisi-073.md","Harici modele sadece hedef+izinli oda/ajan gider; JSON doğrulanır; ücretli öneri görev açmaz, gerçek Gemini/MatePad kabulü ayrı."),
("GEL-013","Geri bildirim","Oda/ajan/teslim/insan incelemesi sonuçlarını Meczup üzerinden kullanıcıya döndürme","source_candidate_074","P0","docs/gelistirmeler/GEL-013-meczup-oda-teslim-geribildirim-074.md","Gerçek teslim/denetim sürümü ve sıradaki karar yalnız kayıtlardan okunur; ses/video incelemesi, gerçek MatePad ve kullanıcı kabulü açık."),
("GEL-014","Sohbet kurtarma","Meczup serbest sohbette sonuç belirsizken ek ücret önleme ve tam yanıt kurtarma","source_candidate_075","P0","docs/gelistirmeler/GEL-014-meczup-sohbet-istek-kurtarma-075.md","Yeniden başlama ve model timeout belirsiz kalır; aynı istek yeni ücretli çağrı açmaz, eski sohbetler korunur."),
("GEL-015","Durum bağlamı","Meczup sohbetinde seçili odalı planın güncel durumunu açık onaylı model bağlamına ekleme","source_candidate_076","P0","docs/gelistirmeler/GEL-015-meczup-sohbet-gercek-plan-durumu-076.md","Plan durumu yerelde ücretsiz görülebilir; sadece seçilen tek planın gerçek oda/ajan/teslim durumu HMAC önizlemeyle ve açık onayla modele gider. MatePad/gerçek Gemini/Codex ayrı."),
("GEL-016","Yerel video","KURGU-03 onaylı ses kurgusunu cihazda gerçek WebM konuşmacı kartlı video olarak kodla","source_candidate_077","P1","docs/gelistirmeler/GEL-016-kurgu03-yerel-webm-video-077.md","320×180 gerçek WebM/Opus, kaynak kanıtı, yerel manuel indirme; Chromium/ffprobe ve MatePad gerçek eser sınaması ayrı. MP4/AI animasyon/yayın yok."),
("GEL-019","Altyazılı gerçek video","Son üç insan sesli kaba kurgu zamanına göre insanın doğruladığı SRT'yi gerçek WebM Canvas karelerine yak ve ayrıca SHA kaynak iziyle eserde sakla","source_candidate_080","P0","docs/gelistirmeler/GEL-019-kurgu07-insan-srt-gercek-webm-kare-080.md","Gerçek FFmpeg VP8/Opus altyazı pikseli+audible PCM, SRT kaynak SHA, açık ikinci kayıt onayı; MatePad/gerçek Eşik/Codex/imza/MP4 ayrı."),
("GEL-018","Video inceleme","Kayıtlı gerçek WebM'yi yerelde oynat ve izlenen saniyeye kaynak SHA'lı not veya açık onaylı Kurgu oda işi oluştur","source_candidate_079","P0","docs/gelistirmeler/GEL-018-webm-yerel-izleme-zaman-kodlu-yorum-079.md","Gerçek Chromium video oynatma, sınırlandırılmış zaman kodlu not, ağ kopmasında tek iş, ses ve kaynak SHA kontrolü; gerçek MatePad/Codex/onaylı yayın ayrıca."),
("GEL-017","Eser arşivi","KURGU-04 gerçek WebM'yi onaylı ses kaynak izi ve ayrı insan onayıyla kalıcı eser taslağına bağlama","source_candidate_078","P0","docs/gelistirmeler/GEL-017-webm-eser-arsivi-kaynak-izi-078.md","Dosya ve A/B/C sürüm SHA-256 kontrolü, iki aşamalı onay, kayıp yanıt idempotent; gerçek video+ses Firefox/Chromium, MatePad, Eşik, Codex ve main ayrı."),
("GEL-002","Meczup hafızası","Mevcut Meczup'un eser/hafıza/görev yansıması ve onaylı kişisel ilkeler; ticari onboarding yok","source_candidate_066","P1","docs/KARAR_GUNLUGU.md","ADR-017: kişisel sürümde tanışma/oda oluşturma yok; yerel kayıtlar ve açık model paylaşım izni test edilir."),
("GEL-004","Beceriler","SKILL.md, izin, sürümlü yöntem ve beceri kataloğu","source_candidate_065","P1","docs/gelistirmeler/GEL-004-agent-skills.md","PR #19 Codex incelemesi; gerçek fayda, UI/Android ve yeni sürüm onayı."),
("GEL-004-C","Beceriler","Yetkili araç/komut bağlama, sağlayıcı/kota ve sandbox","not_implemented","P2","https://github.com/meczupsanat/meczup-atolye/issues/18","MCP/allowlist ve cihaz güvenliği için ayrı onay; prompt tek başına işlem değildir."),
("GEL-004-D","Beceriler","Görev kalitesinden beceri seçimi ve geri beslemeyle gelişim","not_implemented","P2","https://github.com/meczupsanat/meczup-atolye/issues/18","Ölçülebilir kıyas/ret/kabul ve kullanıcı onaylı sürüm terfisi."),
("GEL-005-ATLAS","Araştırma","Kaynaklardan atomik esin, kanıt, karşılaştırma ve karar","source_candidate_066","P1","docs/urun/ESIN_ATLASI_ILK_TARAMA_2026-11-18.md","İlk aşama elle kaynak/kanıt girişi; gerçek dış içerik okuma sonra ayrı izinli araç."),
("GEL-005-MATRIX","Süreklilik","Karar, geliştirme, test, cihaz kabulü ve belge tutarlılığı","source_candidate_066","P1","docs/gelistirmeler/GEL-005-rehber-esin-karar-066.md","Kayda alınan durumlar delille gözden geçirilecek; otomatik GitHub senkronu yok."),
("VERSIYON-065","Sürüm","0.65 Rehber ile 0.65 skills isim/kapsam çakışması","needs_review","P0","docs/gelistirmeler/GEL-002-065-rehber-oda-taslagi.md","0.65 yalnız skills taslağı; 0.66 birleşik kaynak adayı, Codex sıralı PR incelemesi."),
("PR-2-9","GitHub","Eski üst üste duran PR #2–#9 tarihsel değişiklik değerlendirmesi","needs_review","P1","https://github.com/meczupsanat/meczup-atolye/pulls","Mevcut main ile fark, öncül dal ilişkisi ve gereken arşivleme; toplu merge yok."),
("PR-17","Araştırma","Esin Atlası araştırma kaynaklarının yöntem / lisans incelemesi","research_only","P1","https://github.com/meczupsanat/meczup-atolye/pull/17","Kaynak sayısı gerçek tarama sayısı değildir; doğrulanmamış video korunmalı."),
("PR-19","Beceriler","0.65 skills taslağının bağımsız Codex ve cihaz değerlendirmesi","source_candidate_065","P1","https://github.com/meczupsanat/meczup-atolye/pull/19","163 Python, Node ve unsigned build; gerçek MatePad/JavaScript davranışı ayrı."),
("DEVIR","Koordinasyon","Araçlar arasında görev/bağlam/eksik/test devri paketi","partial","P1","docs/arsiv/CODEX_DEVIR.md","İş kimliği, kaynak, yöntem, blokaj ve sonraki adım tek görünümde aktarılmalı."),
("HATA-HAFIZA","Koordinasyon","Önceki başarısız denemelerden kullanıcı denetimli öğrenme","partial","P2","docs/TOPLU_GELISTIRME_PLANI.md","Başarısızlık nedeni, geçerlilik süresi ve önleyici kararlar göreve bağlanmalı."),
("ESIK","Yaratıcı kalite","Eşik gerçek master, güfte senkronu ve final yayın paketi","device_pending","P0","docs/gelistirmeler/GEL-001-064-gercek-kabul.md","Kaynak izinli gerçek ses ve dinleyerek doğrulanan çıktı; gerçek yayın yok."),
("IZ-GOLGE","Yaratıcı kalite","İz ve Gölge üç uzak ses, animasyon ve yayın bölümü","partial","P1","docs/PROJE_PUSULASI.md","A/B/C gerçek ses izinleri, video sahne ve ortak paket kabulü."),
("MEZCUP-KITAP","Yaratıcı kalite","Meczup 60 şiir, metin biçimi, son mizanpaj ve kitap","partial","P1","docs/PROJE_PUSULASI.md","Asıl nüsha (son hal) korunur; gerçek şiir DOCX ve basım provasını kabul."),
("RENDER","Medya","Gerçek video/animasyon renderı ve tekrar üretilebilir reçete","not_implemented","P2","tablet/VIDEO_KURGU_YETKINLIK.md","Mevcut plan/sesli roughcut final video değildir; uygun cihaz/editör doğrula."),
("SES-ASR","Medya","Gerçek ses içerik analizi, Türkçe döküm ve güfte hizalama","partial","P2","tablet/VIDEO_KURGU_YETKINLIK.md","PCM ölçümü dinleme değildir; model/izin/maliyet/kalite testi ayrı."),
("OCR","Kitap","Taranmış PDF OCR ve tam kitap son mizanpajı","not_implemented","P2","docs/TOPLU_GELISTIRME_PLANI.md","Gerçek tarama, Türkçe metin karşılaştırma, format koruma."),
("UZAK-EKIP","İşbirliği","A/B/C ekibinin farklı ağdan güvenli ortak çalışma/devir","partial","P2","docs/TOPLU_GELISTIRME_PLANI.md","Bugün ZIP; uzaktan paylaşım için ayrı kimlik/izin/son kullanma."),
("YAYIN-API","Yayın","YouTube/Instagram/TikTok/X gerçek hesap, yayın ve mutabakat","live_unverified","P2","docs/arsiv/DURUM_RAPORU.md","Gerçek yayın yok; sağlayıcı kapsamı ve kullanıcı izni gerekir."),
("FLOW-SUNO","Üretim","Suno/Flow gerçek üretim ve kredi/sonuç mutabakatı","manual_path","P2","tablet/URETIM_DOGRULAMA.md","Suno: resmî MCP ile Atölye kendisi üretir (6v; kredi freni, sonuç indirme) — canlı bağlantı kabulde. Flow: API yok; istem kartı + klibi getir (S26)."),
("FIRSAT","Otomasyon","Yarışma, çağrı, özel gün ve fırsatların düzenli kaynak takibi","partial","P2","docs/TOPLU_GELISTIRME_PLANI.md","Resmî kaynak ve uygunluk/güncellik; tekrar uyarı üretmeme."),
("BULTEN","Otomasyon","ChatGPT fırsat bülteniyle Atölye'nin çift kayıtsız içe alması","not_implemented","P2","docs/TOPLU_GELISTIRME_PLANI.md","Kullanıcı izinli dışa/içe aktarım; iki ayrı uygulama otomatik birleşmez."),
("YOUTUBE-OLCUM","Analiz","YouTube ölçümünden kaynaklı yeni yaratıcı deneme önerisi","partial","P2","docs/TOPLU_GELISTIRME_PLANI.md","Ölçüm dönemi, içerik sürümü ve kullanıcı kararı."),
("FINANS","Finans","TCMB/EVDS/KAP/SEC kaynakları ve sürümlü strateji araştırması","partial","P3","docs/TOPLU_GELISTIRME_PLANI.md","Veri lisansı ve zaman damgası; gerçek emir yok."),
("KASA","Finans","Canlı broker/24 saat robot ve gerçek emir yürütme","deferred","P3","docs/TOPLU_GELISTIRME_PLANI.md","Bu sürümde kodlama yok; güvenli simülasyon ve ayrı karar gerektirir."),
("MASAUSTU","Taşınabilirlik","Windows/macOS/Linux kolay kurulum/bağımlılık paketi","partial","P3","docs/arsiv/DURUM_RAPORU.md","Mevcut Python başlatıcı, gerçek dağıtım paketi değildir."),
("TICARI","Ticari (belge)","Kişiye özel ticari Atölye, hesap/ödeme/çok kullanıcı","deferred","P3","docs/gelistirmeler/GEL-003-ticari-karsilama-pilotu.md","Yalnız etki günlüğü; kodlama ve müşteri pilotu izni yok.")
]


CURRENT = {
  **{code:('source_integrated_081','docs/gelistirmeler/GEL-020-birlesik-uretim-ve-064-gecisi.md')
     for code in ('GEL-002','GEL-004','GEL-005-ATLAS','GEL-006','GEL-007','GEL-008','GEL-009','GEL-010','GEL-011','GEL-012','GEL-013','GEL-014','GEL-015','GEL-016','GEL-017','GEL-018','GEL-019')},
  **{code:('source_candidate_082','docs/gelistirmeler/GEL-022-kisisel-atolye-toplu-tamamlama.md')
     for code in ('SES-ASR','OCR','UZAK-EKIP','BULTEN','FINANS','MASAUSTU','FIRSAT')},
  **{code:('source_candidate_083','docs/gelistirmeler/GEL-023-bolum-yayin-tanitim-denetim-dongusu.md')
     for code in ('GEL-004-C','GEL-004-D','DEVIR','HATA-HAFIZA','RENDER','YOUTUBE-OLCUM','FLOW-SUNO')},
  'VERSIYON-065':('historical_resolved_source','docs/gelistirmeler/GEL-020-birlesik-uretim-ve-064-gecisi.md'),
  'PR-2-9':('historical_reviewed_unmerged','docs/incelemeler/2026-11-21-kapsamli-proje-incelemesi.md'),
}
ITEMS=[(code,area,title,*(CURRENT.get(code,(state,reference))[:1]),priority,
        CURRENT.get(code,(state,reference))[1],acceptance) for code,area,title,state,priority,reference,acceptance in ITEMS]
ITEMS.extend([
 ('GEL-020','Entegrasyon','Tek üretim ve sürümlü onay zinciri','signed_candidate_081','P0','docs/gelistirmeler/GEL-020-birlesik-uretim-ve-064-gecisi.md','Tek toplu MatePad, telefon ve gerçek eser kabulü açık.'),
 ('GEL-021','İnceleme','Kaynak, amaç ve tarihsel fikir denetimi','source_audited','P0','docs/incelemeler/2026-11-21-kapsamli-proje-incelemesi.md','391 taban testi yeni geliştirmeyi doğrulamaz.'),
 ('GEL-022','Kişisel Atölye','Ticari kapsam dışındaki toplu geliştirme','source_integrated_082','P0','docs/gelistirmeler/GEL-022-kisisel-atolye-toplu-tamamlama.md','Kaynak, toplu otomatik test, tek aday; cihaz, sanat ve canlı hesap kabulü ayrı.'),
 ('GEL-023','Küresel Atölye','Orkestra yönetimi, 2.5D Canlı Sahne, MCP OAuth, YouTube ekleri, seri büyüme ve modern arayüz','source_candidate_083','P0','docs/gelistirmeler/GEL-023-bolum-yayin-tanitim-denetim-dongusu.md','Otomatik Python/Chromium ve 0.83 imzasız APK adayı; imzalama, MatePad/telefon, canlı API ve gerçek eser kabulü ayrı.'),
 ('GEL-024','Yaşayan Atölye','Şifreli kasa, Ben-Meczup-Oda-Ajan canlı zinciri, 3-katmanlı klasörler, FFmpeg-siz 2.5D sesli WebM ve MatePad UX 2.0','source_candidate_084','P0','docs/gelistirmeler/GEL-024-yasayan-atolye-084.md','Otomatik Python/Chromium ve 0.84 imzasız APK adayı; yerel imzalama, MatePad/telefon, canlı API ve gerçek eser kabulü ayrı.'),
 ('GEL-025','Yaşayan Otomasyon','K1-K17 kalıcı bağlantılar, 3-katmanlı K4 onay/bütçe, çoklu sosyal hesap/OAuth, yaşayan Meczup + canlı yorumlar, K11/K12 global dublaj/tek kişi kurgu ve K14 ev dışından telefon','source_candidate_085','P0','docs/gelistirmeler/GEL-025-yasayan-otomasyon-085.md','Otomatik Python/Chromium, 0.64 geçiş ve 0.85 imzasız APK adayı; yerel .p12 imzalama, MatePad/telefon ve canlı hesap tek toplu kabulü ayrı.')])


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS development_register (
        id TEXT PRIMARY KEY, category TEXT NOT NULL, title TEXT NOT NULL,
        state TEXT NOT NULL, priority TEXT NOT NULL, reference TEXT NOT NULL,
        acceptance TEXT NOT NULL, seeded TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS development_evidence (
        request_id TEXT PRIMARY KEY, item TEXT NOT NULL,
        kind TEXT NOT NULL, note TEXT NOT NULL, reference TEXT NOT NULL,
        created TEXT NOT NULL
      );
    """)
    for code,category,title,state,priority,reference,acceptance in ITEMS:
        db.execute("""INSERT INTO development_register VALUES(?,?,?,?,?,?,?,?)
          ON CONFLICT(id) DO UPDATE SET category=excluded.category,title=excluded.title,
          state=excluded.state,priority=excluded.priority,reference=excluded.reference,
          acceptance=excluded.acceptance,seeded=excluded.seeded""",
                   (code,category,title,state,priority,reference,acceptance,studio.stamp()))


def listing(db):
    items=[dict(row) for row in db.execute("""SELECT * FROM development_register
       ORDER BY CASE priority WHEN 'P0' THEN 0 WHEN 'P1' THEN 1 WHEN 'P2' THEN 2 ELSE 3 END,id""")]
    notes=[dict(row) for row in db.execute("""SELECT * FROM development_evidence
       ORDER BY created DESC,request_id DESC LIMIT 250""")]
    groups={}
    for item in items:groups[item["state"]]=groups.get(item["state"],0)+1
    return {"items":items,"notes":notes,"summary":groups,
            "warnings":[
                "0.65/0.66 adları tarihsel kayıt; güncel birleşik taban 0.82/0.83/0.84, aktif kaynak adayı 0.85 / GEL-025.",
                "Kayıtlar cihazı/GitHub'ı kendiliğinden doğrulamaz; CI ve kullanıcı delili olmadan tamamlandı sayılmaz.",
                "Eski PR #2–#9 topluca birleştirilmemeli; fark ve bağımlılıklar ayrı incelenmeli.",
                "GEL-001 gerçek Eşik ve yedek geri yükleme kabulü hâlâ açıktır."
            ]}


def note(db,data):
    item=studio.field(data,"item",40)
    row=db.execute("SELECT id FROM development_register WHERE id=?",(item,)).fetchone()
    if not row:raise ValueError("Bu geliştirme kaydı bulunamadı.")
    request=studio.field(data,"request_id",32)
    if not re.fullmatch("[a-f0-9]{32}",request):raise ValueError("Tekil kayıt kimliği gerekli.")
    kind=studio.field(data,"kind",40)
    if kind not in ("comment","blocker","candidate_evidence","review_request"):
        raise ValueError("Not türünü seç.")
    body=studio.field(data,"note",1500)
    reference=studio.field(data,"reference",1000,False)
    previous=db.execute("SELECT * FROM development_evidence WHERE request_id=?",(request,)).fetchone()
    if previous:
        if any(previous[k]!=v for k,v in (("item",item),("kind",kind),("note",body),("reference",reference))):
            raise ValueError("Aynı kayıt kimliği farklı içerikle kullanıldı.")
        return {"item":item,"replayed":True}
    db.execute("INSERT INTO development_evidence VALUES(?,?,?,?,?,?)",
               (request,item,kind,body,reference,studio.stamp()))
    return {"item":item,"replayed":False,"claim":"Not kaydedildi; resmi durum otomatik tamamlandıya çevrilmedi."}
