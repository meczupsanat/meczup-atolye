"""GEL-026-D1 (c): Sektör / şikâyet analizi → kanıtlı iş birliği teklifi (0 token; GEL-026 §4 D1-4).

Sahip "kitapçıların şikâyetlerine bak, bir yayınevine iş birliği teklifi yaz" der; süreci Meczup kurar (Analiz
Masası ya da Tasarı tarar, İş Birlikleri yazar). Bu modül eksik halkaları tamamlar:

* **Kanıt** — tarayan odanın istemine kural: her bulgu ``KANIT: <şikâyet ya da boşluk> | kaynak: <bağlantı/yer> |
  sıklık: …``; kaynaksız bulgu yazılmaz. Kendi kitlemizin yorumlarındaki şikâyet ve istekler (``live_comments``,
  yerel sözcük süzgeci) istemde salt veri olarak durur.
* **Teklif** — yazan odaya kural: teklif yalnız KANIT satırlarına dayanır, alıcıya özgüdür, tek somut öneri ve
  ölçülebilir ilk adım içerir; para/söz vaadi sahibindir. E-postayla gidecekse ``eposta_teslim`` aynı işte devreye
  girer (alıcı yoksa Meczup sorar, gönderim sahibin "gönder"iyle).
* **Okuma** — teklif işinde hiç KANIT satırı yoksa Meczup'un son okumasına yerel ipucu (``traces``).
* KANIT satırları sahibe giden sonuçta kalır: teklifin dayanağını sahip görür."""
import re

import workspace_tools as studio

OFFER = ('teklif',)
SCAN = ('şikayet', 'şikâyet', 'sikayet', 'sektör', 'sektor', 'pazar boşluğu', 'pazar boslugu', 'müşteri yorum',
        'musteri yorum')
SCAN_ROOMS = ('analysis', 'Tasarı')
WRITE_ROOMS = ('mail', 'marketing')
EVIDENCE_RULE = ("Bu iş sektör/şikâyet taramasına dayalı bir iş birliği teklifi. Taramanın her bulgusunu ayrı satırla "
                 "yaz: 'KANIT: <şikâyet ya da pazar boşluğu, tek cümle> | kaynak: <bağlantı ya da yer> | sıklık: "
                 "tek/çok/belirsiz'. Kaynağı olmayan bulgu yazma, sayı uydurma; en az 3 bulgu. 'kitle_yorumlari' "
                 "varsa kendi kitlemizin sesi olarak kullan (kaynak: yorum).")
OFFER_RULE = ("Bu iş kanıtlı bir iş birliği teklifi. Teklifi yalnız önceki odanın KANIT satırlarına dayandır; her iddianın "
              "hangi kanıta dayandığı okunsun. Alıcıya özgü yaz (adı, işi, onların sorunu), tek somut öneri ve "
              "ölçülebilir ilk adım öner; fiyat, ödeme ya da bağlayıcı söz verme (o sahibin kararı). Kısa ve saygılı.")
READ_RULE = "'yerel_teknik_izler'de teklif izi varsa (kanıtsız teklif) iddiaların dayanağını ayrıca sorgula. "
_EVIDENCE = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*KANIT\s*(?:\*\*)?\s*[:：]', re.IGNORECASE | re.MULTILINE)
_ASK = ('keşke', 'keske', 'olsa ', 'neden yok', 'niye yok', 'yapın', 'yapsanız', 'yapsaniz', 'istiyoruz', 'bekliyoruz',
        'lütfen', 'lutfen', 'eksik', 'olmamış', 'olmamis', 'sorun', 'şikayet', 'sikayet')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').replace('İ', 'i').replace('I', 'ı').lower().split())


def is_offer(goal):
    low = _fold(goal)
    return any(w in low for w in OFFER) and (any(w in low for w in SCAN) or 'iş birliği' in low or 'is birligi' in low)


def clean(text):
    """Dış metin (yorum) → tek satır, iç satırları tetiklemeyen biçim (GEL-026-D3 CANARY)."""
    import canary
    return canary.neutralize(' '.join(str(text or '').split()))


def audience(db, limit=12):
    """Kendi kitlemizin yorumlarından şikâyet ve istekler (0 token, yalnız okuma)."""
    if not _has(db, 'live_comments'):
        return []
    import community_sync
    cues = tuple(community_sync.NEGATIVE_CUES) + _ASK
    out = []
    for row in db.execute('SELECT platform,body FROM live_comments ORDER BY created DESC LIMIT 400'):
        body = ' '.join(str(row['body']).split())
        if len(body) >= 12 and any(c in _fold(body) for c in cues):
            out.append({'platform': row['platform'], 'yorum': clean(body)[:200]})
            if len(out) >= limit:
                break
    return out


def prompt_part(db, goal, room):
    if not is_offer(goal):
        return {}
    if room in SCAN_ROOMS:
        part = {'teklif_kaniti': EVIDENCE_RULE}
        voices = audience(db)
        if voices:
            part['kitle_yorumlari'] = voices
        return part
    if room in WRITE_ROOMS:
        return {'teklif_kurali': OFFER_RULE}
    return {}


def evidence(text):
    return len(_EVIDENCE.findall(str(text or '')))


def traces(goal, deliveries):
    if not is_offer(goal):
        return []
    rooms = {d.get('oda') for d in deliveries}
    out = []
    if not any(evidence(d.get('teslim', '')) for d in deliveries):
        out.append('Teklif: KANIT satırı yok (iddialar dayanaksız olabilir)')
    if not rooms & set(SCAN_ROOMS):
        out.append('Teklif: şikâyet/sektör taramasını yapan oda yok')
    return out
