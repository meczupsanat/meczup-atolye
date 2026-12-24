"""GEL-026-B6 · Etiketli kütüphane + başarısız istem kara listesi (0 token).

1. **Etiket:** Esere kaydedilen her dosya 4 eksende kendiliğinden etiketlenir — işlev (müzik, sahne, kapak…),
   duygu (hüzünlü, dingin…), içerik (eser / seri), biçim (ses, video, görsel, metin). Yerel kurallarla; sahip
   etiket girmez, ekranda yeni alan yoktur.
2. **Önce ara, sonra üret:** Müzik ve Kurgu ajanı işe başlarken istemine `kutuphane` kartı girer: aynı eser ve
   serideki uyan dosyalar, 2 kez başarılı olmuş istem kalıpları, reddedilmiş istemler. Suno/Flow işi açılırken
   kütüphane araması `kutuphane_aramalari`na kaydedilir (§6.2 soğuk başlangıç: kendiliğinden üretimi atlamaz;
   ölçüt birikince eşik ilk gerçek kullanımdan sonra ayarlanır).
3. **Kara liste:** Sahibin reddettiği üretimin istemi + ret nedeni `istem_sonuclari`nda tek satır kalır; aynı
   denemeye ikinci kez Suno kredisi harcanmaz (`blocked`). Reddedilen ağır dosya 7 gün sonra gece öğrenmesinde
   eserden kaldırılır (onaylı teslimde kullanılmıyorsa).
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

KEEP_DAYS = 7          # reddedilen ağır dosyanın "Geri al" payı
PATTERN_OK = 2         # bu kadar başarılı kullanımda istem kalıbı saklanır
ROOM_KIND = {'Müzisyen': 'suno', 'Kurgu': 'flow'}
KIND_ISLEV = {'suno': 'müzik', 'flow': 'sahne'}
# C3: her oda işe başlarken bakar; işine yarayan dosya türleri (öndeki önce).
GORSEL = ('kapak', 'tanıtım', 'görsel', 'sahne', 'video', 'müzik', 'ses', 'belge')
ODA_ISLEV = {'Müzisyen': ('müzik', 'ses', 'seslendirme'), 'Kurgu': ('sahne', 'kapak', 'görsel', 'video', 'tanıtım', 'müzik', 'ses', 'altyazı'),
             'social': GORSEL, 'marketing': GORSEL, 'Redaktör': ('belge', 'altyazı', 'kapak'), 'mail': ('belge', 'dosya', 'tanıtım', 'kapak')}
DIGER_ISLEV = ('belge', 'dosya')

BICIM = (('ses', ('.mp3', '.wav', '.m4a', '.ogg', '.flac', '.aac', '.opus')),
         ('video', ('.mp4', '.webm', '.mov', '.mkv')),
         ('görsel', ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg')),
         ('metin', ('.txt', '.md', '.docx', '.doc', '.pdf', '.srt', '.vtt', '.json')))
ISLEV = (('altyazı', r'\.(srt|vtt)$|altyaz'),
         ('seslendirme', r'dublaj|seslendirme|tts|okuma kayd|vokal kayd'),
         ('müzik', r'suno|şarkı|sarki|müzik|muzik|beat|enstr[uü]man|stem|miks|melodi'),
         ('tanıtım', r'reels|shorts|tanıtım|tanitim|fragman|teaser|tiktok'),
         ('kapak', r'kapak|thumbnail|küçük resim|afiş|afis'),
         ('sahne', r'flow|sahne|klip|scene|2\.5d'))
DEFAULT_ISLEV = {'ses': 'ses', 'video': 'video', 'görsel': 'görsel', 'metin': 'belge', 'diğer': 'dosya'}
DUYGU = {
    'hüzünlü': ('hüzün', 'huzun', 'melankoli', 'melankolik', 'sad', 'melanchol', 'ağıt', 'agit', 'keder', 'yas', 'sorrow'),
    'dingin': ('sakin', 'dingin', 'huzur', 'calm', 'ambient', 'soft', 'yumuşak', 'serene', 'peaceful', 'sessiz'),
    'karanlık': ('karanlık', 'karanlik', 'dark', 'gergin', 'tense', 'ominous', 'ürkütücü', 'gerilim', 'brooding'),
    'coşkulu': ('coşku', 'cosku', 'epic', 'epik', 'energetic', 'enerjik', 'hareketli', 'upbeat', 'uplifting', 'triumphant'),
    'umutlu': ('umut', 'hopeful', 'aydınlık', 'aydinlik', 'warm', 'sıcak', 'bright'),
    'nostaljik': ('nostalji', 'nostaljik', 'nostalgic', 'vintage', 'retro'),
    'öfkeli': ('öfke', 'ofke', 'angry', 'aggressive', 'agresif', 'rage', 'hiddet'),
}
REJECT_WORDS = {
    'suno': r'müzik|muzik|şarkı|sarki|melodi|beat|ritim|vokal|aranje|tını|tini|enstr|nakarat|tempo|ses',
    'flow': r'klip|sahne|görüntü|goruntu|video|kamera|ışık|isik|plan|kare|renk',
}


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS asset_tags(
            asset TEXT PRIMARY KEY, work TEXT NOT NULL, islev TEXT NOT NULL, duygu TEXT NOT NULL,
            icerik TEXT NOT NULL, bicim TEXT NOT NULL, source TEXT NOT NULL, created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS asset_tags_work ON asset_tags(work, islev);
        CREATE TABLE IF NOT EXISTS istem_sonuclari(
            source TEXT PRIMARY KEY, kind TEXT NOT NULL, fp TEXT NOT NULL, pattern TEXT NOT NULL,
            prompt TEXT NOT NULL, outcome TEXT NOT NULL, reason TEXT NOT NULL, work TEXT NOT NULL,
            series TEXT NOT NULL, room TEXT NOT NULL, asset TEXT NOT NULL, created TEXT NOT NULL,
            pruned TEXT NOT NULL DEFAULT '');
        CREATE INDEX IF NOT EXISTS istem_sonuclari_fp ON istem_sonuclari(kind, fp, outcome);
        CREATE TABLE IF NOT EXISTS kutuphane_aramalari(
            id TEXT PRIMARY KEY, work TEXT NOT NULL, kind TEXT NOT NULL, query TEXT NOT NULL,
            hits TEXT NOT NULL, source TEXT NOT NULL, created TEXT NOT NULL);
    """)


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='istem_sonuclari'").fetchone())


def _fold(text):
    return re.sub(r'\s+', ' ', str(text or '').casefold()).strip()


def _series(db, work):
    import agent_skills
    try:
        return agent_skills.series_of(db, work)
    except sqlite3.Error:
        return ''


# ------------------------------------------------------------------ etiket

def bicim_of(name):
    low = str(name or '').lower()
    return next((b for b, exts in BICIM if low.endswith(exts)), 'diğer')


def duygu_of(text):
    low = _fold(text)
    if not low:
        return ''
    scores = {d: sum(low.count(w) for w in words) for d, words in DUYGU.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else ''


def islev_of(name, room='', agent='', text='', bicim=''):
    low = _fold(' '.join((name, agent, text)))
    if bicim == 'ses' and (room == 'Müzisyen' or re.search(r'suno', low)):
        return 'müzik'
    for label, rx in ISLEV:
        if re.search(rx, low):
            return label
    if room == 'Müzisyen' and bicim == 'ses':
        return 'müzik'
    if room == 'Kurgu' and bicim == 'video':
        return 'sahne'
    return DEFAULT_ISLEV.get(bicim or bicim_of(name), 'dosya')


def tag(db, asset, *, name=None, room='', agent='', text='', work=None, source='kayıt'):
    """Dosyayı 4 eksende etiketler (varsa yeniler; önceki duygu boş metinle silinmez). 0 token."""
    if not _ready(db):
        return None
    row = db.execute('SELECT work,name FROM assets WHERE id=?', (asset,)).fetchone()
    if not row:
        return None
    work = work or row['work']
    name = name or row['name']
    old = db.execute('SELECT * FROM asset_tags WHERE asset=?', (asset,)).fetchone()
    bicim = bicim_of(name)
    islev = islev_of(name, room, agent, text, bicim)
    duygu = duygu_of(' '.join((name, text))) or (old['duygu'] if old else '')
    if old and not text and old['islev'] not in DEFAULT_ISLEV.values():
        islev = old['islev']  # zengin kaynaktan gelen işlev yalnız adla ezilmez
    title = db.execute('SELECT title FROM works WHERE id=?', (work,)).fetchone()
    series = _series(db, work)
    icerik = ((title['title'] if title else '') + (' · seri: ' + series if series else ''))[:160]
    db.execute('INSERT INTO asset_tags VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(asset) DO UPDATE SET '
               'islev=excluded.islev,duygu=excluded.duygu,icerik=excluded.icerik,bicim=excluded.bicim,'
               'source=excluded.source',
               (asset, work, islev, duygu, icerik, bicim, source, studio.stamp()))
    return {'islev': islev, 'duygu': duygu, 'icerik': icerik, 'bicim': bicim}


def safe_tag(db, asset, **kw):
    """Kayıt yolunu asla bozmaz."""
    try:
        return tag(db, asset, **kw)
    except (sqlite3.Error, ValueError, TypeError):
        return None


def _ensure(db, works):
    marks = ','.join('?' * len(works))
    for r in db.execute(f'SELECT a.id,a.name,a.work FROM assets a LEFT JOIN asset_tags t ON t.asset=a.id '
                        f'WHERE a.work IN ({marks}) AND a.url IS NULL AND t.asset IS NULL LIMIT 200', works).fetchall():
        tag(db, r['id'], name=r['name'], work=r['work'], source='sonradan')


def _library_works(db, work):
    series = _series(db, work)
    works = [work]
    if series and db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone():
        works += [r['work'] for r in db.execute('SELECT work FROM project_profiles WHERE work!=?', (work,))
                  if _series(db, r['work']) == series]
    import is_siniflari
    return works + sorted(is_siniflari.kardesler(db, work) - set(works))  # L23: aynı iş sınıfının eserleri


def search(db, work, *, islev='', duygu='', bicim='', text='', limit=6, islevler=()):
    """Eserde, serisinde ve iş sınıfında uyan dosyalar (reddedilenler hariç), puana göre. ``islevler``: odanın işine yarayan
    türler (C3); verilince başka tür gelmez, işin sözü adında geçen öne çıkar."""
    import anlama
    import bilgi_kasasi
    if not _ready(db):
        return []
    works = _library_works(db, work)
    _ensure(db, works)
    rejected = {r['asset'] for r in db.execute("SELECT asset FROM istem_sonuclari WHERE outcome='ret' AND asset!=''")}
    words = {w for w in re.findall(r'\w{4,}', _fold(text))}
    marks = ','.join('?' * len(works))
    found = []
    for r in db.execute(f'SELECT t.*,a.name,w.title FROM asset_tags t JOIN assets a ON a.id=t.asset '
                        f'JOIN works w ON w.id=t.work WHERE t.work IN ({marks}) AND a.url IS NULL', works):
        if r['asset'] in rejected or bilgi_kasasi._INTERNAL.match(r['name']) and (r['work'] == work or not r['name'].startswith('oda-teslimi-')):
            continue  # iç kayıt; eserin kendi teslimi zaten malzemede
        if islevler:
            if r['islev'] in islevler:
                named = sum(any(anlama.ayni(w, n, 4) for w in words) for n in set(re.findall(r'\w{4,}', _fold(r['name']))))
                found.append((2 * named + len(islevler) - islevler.index(r['islev']) + (1 if r['work'] == work else 0), r))
            continue
        score = (3 if islev and r['islev'] == islev else 0) + (2 if duygu and r['duygu'] == duygu else 0) + \
                (1 if bicim and r['bicim'] == bicim else 0) + len(words & set(re.findall(r'\w{4,}', _fold(r['name']))))
        if islev and r['islev'] != islev and score < 3:
            continue
        if score:
            found.append((score + (1 if r['work'] == work else 0), r))
    found.sort(key=lambda x: (-x[0], x[1]['name']))
    return [{'asset': r['asset'], 'ad': r['name'], 'eser': r['title'], 'islev': r['islev'], 'duygu': r['duygu'],
             'bicim': r['bicim']} for _, r in found[:limit]]


def lookup(db, work, kind, query, source):
    """Üretimden önce kütüphane araması (soğuk başlangıç: yalnız kaydedilir, üretimi durdurmaz)."""
    if not _ready(db):
        return []
    hits = search(db, work, islev=KIND_ISLEV.get(kind, ''), duygu=duygu_of(query), text=query, limit=4)
    db.execute('INSERT INTO kutuphane_aramalari VALUES(?,?,?,?,?,?,?)',
               (studio.identifier(), work, kind, str(query)[:300],
                json.dumps([h['ad'] for h in hits], ensure_ascii=False), source, studio.stamp()))
    return hits


# ------------------------------------------------------------- istem sonucu

def pattern_of(text):
    """İstem kalıbı: virgüllü parçalar sıralı, küçük harf, fazla boşluksuz."""
    parts = sorted({p.strip(' .;') for p in _fold(text).split(',') if p.strip(' .;')})
    return ', '.join(parts)[:300]


def fingerprint(kind, prompt, extra=''):
    return hashlib.sha256(f'{kind}\n{pattern_of(prompt)}\n{extra}'.encode()).hexdigest()[:32]


def _suno_prompt(job):
    return job.get('style') or job.get('title') or ''


def suno_fp(job):
    return fingerprint('suno', _suno_prompt(job), f"{job.get('kind', '')}:{job.get('lyrics_sha', '')}")


def flow_fp(req):
    return fingerprint('flow', req.get('prompt', ''), req.get('aspect', ''))


def record(db, *, source, kind, prompt, fp, outcome, work, room, reason='', asset=''):
    """Bir üretimin sonucu (basarili | ret). Aynı kaynak bir kez sayılır; sonra gelen karar yerini alır."""
    if not _ready(db):
        return None
    reason = re.sub(r'\s+', ' ', str(reason or '')).strip()[:200]
    db.execute('INSERT INTO istem_sonuclari(source,kind,fp,pattern,prompt,outcome,reason,work,series,room,asset,created) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(source) DO UPDATE SET outcome=excluded.outcome,'
               "reason=excluded.reason,asset=CASE WHEN excluded.asset!='' THEN excluded.asset ELSE asset END,"
               'created=excluded.created',
               (source, kind, fp, pattern_of(prompt), re.sub(r'\s+', ' ', str(prompt))[:300], outcome, reason,
                work, _series(db, work), room, asset, studio.stamp()))
    return outcome


def suno_outcome(db, job, outcome, reason='', asset=''):
    return record(db, source='suno:' + job['id'], kind='suno', prompt=_suno_prompt(job), fp=suno_fp(job),
                  outcome=outcome, work=job['work'], room='Müzisyen', reason=reason, asset=asset)


def flow_outcome(db, req, outcome, reason='', asset=''):
    return record(db, source='flow:' + req['id'], kind='flow', prompt=req.get('prompt', ''), fp=flow_fp(req),
                  outcome=outcome, work=req['work'], room='Kurgu', reason=reason, asset=asset)


def blocked(db, kind, fp):
    """Aynı deneme daha önce reddedildiyse (sonradan başarılı olmadıysa) ret satırı."""
    if not _ready(db):
        return None
    row = db.execute("SELECT * FROM istem_sonuclari WHERE kind=? AND fp=? ORDER BY created DESC LIMIT 1",
                     (kind, fp)).fetchone()
    return dict(row) if row and row['outcome'] == 'ret' else None


def patterns(db, kind, *, work='', limit=4):
    """En az PATTERN_OK kez başarılı olmuş, sonradan daha çok reddedilmemiş istem kalıpları (önce aynı seri)."""
    if not _ready(db):
        return []
    series = _series(db, work) if work else ''
    rows = db.execute("SELECT pattern, SUM(outcome='basarili') ok, SUM(outcome='ret') ret, MAX(prompt) prompt, "
                      "SUM(series=? AND series!='') same FROM istem_sonuclari WHERE kind=? AND pattern!='' "
                      "GROUP BY pattern HAVING ok>=? AND ok>ret ORDER BY same DESC, ok DESC LIMIT ?",
                      (series, kind, PATTERN_OK, limit)).fetchall()
    return [{'kalip': r['pattern'], 'basari': r['ok']} for r in rows]


def blacklist(db, kind, *, work='', limit=6):
    if not _ready(db):
        return []
    series = _series(db, work) if work else ''
    rows = db.execute("SELECT prompt, reason FROM istem_sonuclari s WHERE kind=? AND outcome='ret' AND "
                      "(work=? OR (series!='' AND series=?)) AND NOT EXISTS (SELECT 1 FROM istem_sonuclari b "
                      "WHERE b.fp=s.fp AND b.outcome='basarili' AND b.created>s.created) "
                      "ORDER BY created DESC LIMIT ?", (kind, work, series, limit)).fetchall()
    return [f"{r['prompt'][:160]} → {r['reason'] or 'reddedildi'}" for r in rows]


def on_delivery(db, job_id, approved, note=''):
    """Oda teslimi onayı/düzeltmesi: bu işten açılan Suno/Flow üretimleri başarılı ya da (not o üretimi
    kastediyorsa) reddedilmiş sayılır."""
    if not _ready(db):
        return 0
    n = 0
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='suno_jobs'").fetchone():
        for r in db.execute("SELECT * FROM suno_jobs WHERE job=? AND state='tamam'", (job_id,)).fetchall():
            job = dict(r)
            assets = json.loads(job['assets'] or '[]')
            first = (assets[0].get('asset', '') if assets and isinstance(assets[0], dict) else '')
            if approved:
                n += bool(suno_outcome(db, job, 'basarili', asset=first))
            elif re.search(REJECT_WORDS['suno'], _fold(note)):
                n += bool(suno_outcome(db, job, 'ret', reason=note, asset=first))
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='flow_requests'").fetchone():
        for r in db.execute("SELECT * FROM flow_requests WHERE job=? AND state='yerlesti'", (job_id,)).fetchall():
            req = dict(r)
            if approved:
                n += bool(flow_outcome(db, req, 'basarili', asset=req['asset']))
            elif re.search(REJECT_WORDS['flow'], _fold(note)):
                n += bool(flow_outcome(db, req, 'ret', reason=note, asset=req['asset']))
    return n


# ------------------------------------------------------------------ istem kartı

def card(db, work, room, goal=''):
    """Zincir istemine giren `kutuphane` kartı (her odada, doluysa); istem kalıpları yalnız üreten iki odada."""
    kind = ROOM_KIND.get(room)
    if not _ready(db):
        return None
    out = {
        'once_ara': [f"{h['ad']} · {h['islev']}{'/' + h['duygu'] if h['duygu'] else ''}/{h['bicim']} · {h['eser']}"
                     for h in search(db, work, text=goal, limit=6, islevler=ODA_ISLEV.get(room, DIGER_ISLEV))],
        'basarili_kaliplar': [f"{p['kalip']} ({p['basari']} kez beğenildi)" for p in (patterns(db, kind, work=work) if kind else ())],
        'reddedilen_istemler': blacklist(db, kind, work=work) if kind else [],
    }
    out = {k: v for k, v in out.items() if v}
    if not out:
        return None
    out['kural'] = ("Üretim satırı yazmadan önce 'once_ara'ya bak: işe uyan dosya varsa yeniden üretme, teslimde adını "
                    "yaz. 'reddedilen_istemler'deki istemi aynen tekrarlama; nedenini gözeterek değiştir. "
                    "'basarili_kaliplar' uyuyorsa ondan başla.") if kind else (
        "Yenisini istemeden ya da baştan yazmadan önce 'once_ara'ya bak: işe uyan dosya varsa onu kullan, teslimde adını yaz.")
    return out


# ------------------------------------------------------------------ gece

def prune(db, root, now=None):
    """Reddedilen üretimin ağır dosyası KEEP_DAYS sonra kalkar (onaylı teslimde ya da sahnede kullanılmıyorsa).
    İstem + neden satırı kalır."""
    if root is None or not _ready(db):
        return 0
    now = now or datetime.now(timezone.utc)
    limit = (now - timedelta(days=KEEP_DAYS)).isoformat()
    import suno_music
    removed = 0
    for r in db.execute("SELECT * FROM istem_sonuclari WHERE outcome='ret' AND asset!='' AND pruned='' "
                        "AND created<?", (limit,)).fetchall():
        asset = r['asset']
        used = db.execute("SELECT 1 FROM company_deliveries d JOIN company_jobs j ON j.id=d.job WHERE d.asset=? "
                          "AND j.state IN ('Onaylandı','Devredildi') LIMIT 1", (asset,)).fetchone() if db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='company_deliveries'").fetchone() else None
        if not used and db.execute("SELECT 1 FROM sqlite_master WHERE name='flow_requests'").fetchone():
            used = db.execute("SELECT 1 FROM flow_requests WHERE asset=? AND state='yerlesti'", (asset,)).fetchone()
        if used:
            continue
        removed += suno_music.remove_assets(db, root, [asset])
        db.execute('DELETE FROM asset_tags WHERE asset=?', (asset,))
        db.execute("UPDATE istem_sonuclari SET pruned=? WHERE source=?", (studio.stamp(), r['source']))
    return removed
