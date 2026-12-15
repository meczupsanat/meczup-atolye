"""GEL-026-D2 (c, d): Tek bölümden çoklu içerik + AEO/GEO künyesi (0 token; GEL-026 §4 D2, §3 #12).

Önce (kodda doğrulandı): yayın paketi her platforma tek metin yazıyordu; bölümden X dizisi, alıntı kartı ya da kısa
kesit türetilmiyordu; açıklamalarda yapay zekâ aramalarının (ChatGPT, Gemini, Perplexity) eseri doğru kaynak olarak
göstermesine yarayan yapısal künye yoktu. Şimdi, ekran ve form olmadan:

* **Türevler** — bölüm/yayın paketi işinde Sosyal Medya istemine kural: ``X DİZİSİ:`` başlığı altında en çok 6
  gönderi, en çok 3 ``ALINTI KARTI: <söz> @ dd:ss``, en çok 3 ``KESİT: dd:ss–dd:ss — <neden>`` (dikey kısa video
  adayı). Satırlar sahibe giden metinden ayrılır, eserde ``turevler.md`` olur, sonuca tek satır gelir. Kesitler PC
  istasyonunun 9:16 kesim kuyruğuna hazır kayıttır (D4).
* **Künye** — aynı istemde eserin yerelde kurulan künyesi (eser, seri, tür, yaratıcı, dil, tarih, kaynaklar,
  yapay zekâ beyanı): YouTube açıklamasının sonuna birebir. Sonuç toplanırken eserin schema.org künyesi
  (``<eser>-kunye.jsonld``, sitede kullanılmak üzere) eserde yazılır."""
import json
import re
from datetime import datetime, timezone

import workspace_tools as studio

WORDS = re.compile(r'bölüm|bolum|yayın paketi|yayin paketi|yayına hazırla|yayina hazirla|bütün süreç|butun surec|'
                   r'uçtan uca|uctan uca|tanıtım|tanitim')
MAX_THREAD, MAX_QUOTES, MAX_CLIPS = 6, 3, 3
RULE = ("Bu bölümden türevleri de yaz (sahibe ayrıca sorma): 'X DİZİSİ:' satırının altına en çok 6 gönderi, her biri "
        "ayrı satırda '1/5 …' biçiminde, insan gibi (kalıp açılış ve etiket yığını yok); en çok 3 'ALINTI KARTI: "
        "<bölümden en çok 20 kelimelik söz> @ dd:ss'; en çok 3 'KESİT: dd:ss–dd:ss — <tek cümle: neden bu an>' "
        "(15–60 sn, dikey kısa video adayı). Zamanları bilmiyorsan uydurma, o satırı yazma.")
KUNYE_RULE = ("YouTube açıklamasının EN SONUNA 'aeo_geo_kunye.kunye' metnini birebir ekle (yapay zekâ aramaları eseri "
              "doğru kaynak göstersin); diğer platformlarda gerekmez.")
_THREAD = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*X\s*DİZİSİ\s*(?:\*\*)?\s*[:：]?\s*(?:\*\*)?\s*(.*)$', re.IGNORECASE)
_QUOTE = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*ALINTI\s*KARTI\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.+?)\s*'
                    r'(?:@\s*(\d{1,2}):(\d{2}))?\s*$', re.IGNORECASE)
_CLIP = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*KESİT\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(\d{1,2}):(\d{2})\s*[–—-]+\s*'
                   r'(\d{1,2}):(\d{2})\s*(?:[—–-]+\s*(.*))?$', re.IGNORECASE)
_POST = re.compile(r'^\s*(?:[-*•]\s*)?(\d{1,2})\s*/\s*\d{1,2}\s*[.):-]?\s*(.+)$')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').replace('İ', 'i').replace('I', 'ı').lower().split())


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS turevler(run TEXT NOT NULL, round INTEGER NOT NULL, work TEXT NOT NULL, '
               'kind TEXT NOT NULL, no INTEGER NOT NULL, text TEXT NOT NULL, start_ms INTEGER NOT NULL DEFAULT 0, '
               'end_ms INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT \'hazir\', created TEXT NOT NULL, '
               'PRIMARY KEY(run, round, kind, no))')


def wanted(goal):
    return bool(WORDS.search(_fold(goal)))


def kunye(db, work, now=None):
    """Eserin künyesi (yerel kayıttan): (metin, schema.org sözlüğü)."""
    import agent_skills
    row = studio.work_row(db, work)
    series = agent_skills.series_of(db, work)
    now = now or datetime.now(timezone.utc)
    sources = [r[0] for r in db.execute('SELECT url FROM inspiration_sources WHERE work=? AND url LIKE ? '
                                        'ORDER BY created DESC LIMIT 5', (work, 'https://%'))] if _has(
        db, 'inspiration_sources') else []
    ai = bool(_has(db, 'suno_jobs') and db.execute("SELECT 1 FROM suno_jobs WHERE work=?", (work,)).fetchone())
    lines = ['— Künye —', f"Eser: {row['title']}"]
    if series:
        lines.append(f'Seri: {series}')
    lines += [f"Tür: {row['kind']}", 'Yaratıcı: Meczup (Meczup Sanat)', 'Dil: Türkçe', f'Tarih: {now.date().isoformat()}']
    if sources:
        lines.append('Kaynaklar: ' + ' · '.join(sources))
    lines.append('Yapay zekâ beyanı: ' + ('müzik Suno ile yapay zekâ destekli üretildi' if ai else
                                          'üretimde yapay zekâ yardımcı araç olarak kullanıldı'))
    data = {'@context': 'https://schema.org', '@type': 'CreativeWork', 'name': row['title'], 'genre': row['kind'],
            'inLanguage': 'tr', 'dateCreated': now.date().isoformat(),
            'creator': {'@type': 'Person', 'name': 'Meczup', 'alternateName': 'Meczup Sanat'}}
    if series:
        data['isPartOf'] = {'@type': 'CreativeWorkSeries', 'name': series}
    if sources:
        data['citation'] = sources
    return '\n'.join(lines), data


def prompt_part(db, goal, room, work):
    if room != 'social' or not wanted(goal) or not work:
        return {}
    text, _ = kunye(db, work)
    return {'coklu_icerik': RULE, 'aeo_geo_kunye': {'kural': KUNYE_RULE, 'kunye': text}}


def _ms(minutes, seconds):
    return (int(minutes) * 60 + int(seconds)) * 1000


def split(text):
    """Teslimden türev satırları → (satırsız metin, {'dizi': [..], 'alinti': [(söz, ms)], 'kesit': [(a, b, neden)]})."""
    found = {'dizi': [], 'alinti': [], 'kesit': []}
    keep, in_thread = [], False
    for line in str(text or '').split('\n'):
        head = _THREAD.match(line)
        if head:
            in_thread = True
            rest = head.group(1).strip()
            post = _POST.match(rest) if rest else None
            if post:
                found['dizi'].append(post.group(2).strip())
            continue
        if in_thread:
            post = _POST.match(line)
            if post and len(found['dizi']) < MAX_THREAD:
                found['dizi'].append(post.group(2).strip())
                continue
            if not line.strip() and found['dizi']:
                in_thread = False
                continue
            if not post:
                in_thread = False
        quote = _QUOTE.match(line)
        if quote:
            if len(found['alinti']) < MAX_QUOTES:
                ms = _ms(quote.group(2), quote.group(3)) if quote.group(2) else 0
                found['alinti'].append((quote.group(1).strip(' "“”'), ms))
            continue
        clip = _CLIP.match(line)
        if clip:
            a, b = _ms(clip.group(1), clip.group(2)), _ms(clip.group(3), clip.group(4))
            if b > a and len(found['kesit']) < MAX_CLIPS:
                found['kesit'].append((a, b, (clip.group(5) or '').strip()))
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def strip(text):
    return split(text)[0]


def _clock(ms):
    return f'{ms // 60000:02d}:{ms // 1000 % 60:02d}'


def save(db, root, run, round_no, work, goal, texts):
    """Sonuç toplanırken: türevler kaydedilir ve eserde ``turevler.md``; yayın paketinde künye JSON-LD. Döner:
    {'line', 'files'} ya da None."""
    import project_center
    if not wanted(goal) or not work:
        return None
    got = {'dizi': [], 'alinti': [], 'kesit': []}
    social = False
    for room, text in texts:
        if room == 'social':
            social = True
            for k, v in split(text)[1].items():
                got[k].extend(v)
    if not social:
        return None
    initialize(db)
    round_no, now = int(round_no or 1), studio.stamp()
    db.execute('DELETE FROM turevler WHERE run=? AND round=?', (run, round_no))
    for no, post in enumerate(got['dizi'][:MAX_THREAD], 1):
        db.execute('INSERT INTO turevler(run,round,work,kind,no,text,created) VALUES(?,?,?,?,?,?,?)',
                   (run, round_no, work, 'dizi', no, post[:280], now))
    for no, (quote, ms) in enumerate(got['alinti'][:MAX_QUOTES], 1):
        db.execute('INSERT INTO turevler(run,round,work,kind,no,text,start_ms,created) VALUES(?,?,?,?,?,?,?,?)',
                   (run, round_no, work, 'alinti', no, quote[:200], ms, now))
    for no, (a, b, why) in enumerate(got['kesit'][:MAX_CLIPS], 1):
        db.execute('INSERT INTO turevler(run,round,work,kind,no,text,start_ms,end_ms,created) VALUES(?,?,?,?,?,?,?,?,?)',
                   (run, round_no, work, 'kesit', no, why[:200], a, b, now))
    files, parts = [], []
    _, data = kunye(db, work)
    slug = re.sub(r'[^a-z0-9]+', '-', studio.work_row(db, work)['title'].lower().translate(
        str.maketrans('çğıöşü', 'cgiosu'))).strip('-')[:50] or 'eser'
    name = slug + '-kunye.jsonld'
    project_center.save_file(db, root, work, name, json.dumps(data, ensure_ascii=False, indent=2).encode(),
                             room='social', agent='Sosyal Medya Koordinatörü')
    files.append(name)
    if any(got.values()):
        md = ['# Türevler', '']
        if got['dizi']:
            md += ['## X dizisi', *[f'{n}/{len(got["dizi"])} {p}' for n, p in enumerate(got['dizi'], 1)], '']
        if got['alinti']:
            md += ['## Alıntı kartları', *[f'- {q}' + (f' @ {_clock(ms)}' if ms else '') for q, ms in got['alinti']], '']
        if got['kesit']:
            md += ['## Kısa kesitler (9:16)', *[f'- {_clock(a)}–{_clock(b)} {why}'.rstrip() for a, b, why in got['kesit']]]
        project_center.save_file(db, root, work, 'turevler.md', '\n'.join(md).encode(), room='social',
                                 agent='Sosyal Medya Koordinatörü')
        files.append('turevler.md')
        if got['dizi']:
            parts.append(f"X dizisi ({len(got['dizi'])} gönderi)")
        if got['alinti']:
            parts.append(f"{len(got['alinti'])} alıntı kartı")
        if got['kesit']:
            parts.append(f"{len(got['kesit'])} kısa kesit")
    line = ('Türevler eserde: ' + ', '.join(parts) + '. ' if parts else '') + 'Künye eserde (yapay zekâ aramaları için).'
    return {'line': line, 'files': files}


def clips(db, work):
    """D4 için: eserin kısa kesit adayları (en yeni tur)."""
    if not _has(db, 'turevler'):
        return []
    return [dict(r) for r in db.execute("SELECT * FROM turevler WHERE work=? AND kind='kesit' ORDER BY created DESC, no "
                                        'LIMIT 6', (work,))]
