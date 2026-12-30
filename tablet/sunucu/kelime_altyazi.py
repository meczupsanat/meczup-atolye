"""C10b (ADR-050) · Kelime düzeyinde altyazı: satır baştan görünür, söylenen kelime parlar (sahip, 25 Aralık 2026).

* **Zaman tahmindir ve öyle söylenir.** Şarkıyı dinleyip sözü tanıyan bir şey yoktur (ES-05). Satırın aralığı sahibin altyazı dosyasından
  (SRT) gelir; dosya yoksa sözler sahnelere hece sayısıyla dağıtılır. Aralığın içindeki kelimeler de hece sayısıyla dağılır, sesteki
  vuruşların başına oturur (``cinecode_studio.beat_grid`` zarfı). Hepsi burada hesaplanır, model yok: sözler dışarı çıkmaz.
* **Düzeltme sohbetten.** "Üçüncü sahnede söz yarım saniye geç gelsin", "deniz kelimesi biraz erken gelsin" (``sohbet``). Sahnede yalnız
  düzeltme saklanır (``scene['soz']``), kelimelerin zamanı her seferinde yeniden hesaplanır.
* **Çizim.** Oynatıcı ve önizleme ``web/altyazi.js`` ile, FFmpeg'le üretilen MP4 ``ass`` ile aynı satırları kullanır.
"""
from __future__ import annotations

import functools
import json
import re
import sys

import anlama
import workspace_tools as studio

KIND = 'altyazi'
VARSAYILAN_KAYMA = 300  # "biraz geç kalıyor"
EN_COK_KAYMA = 5000
SATIR_EN_AZ = 700       # bir satır ekranda en az bu kadar durur (ms)
PARLAK, HALE = (0xff, 0xe8, 0x78), (0xff, 0xbe, 0x50)  # kelimenin rengi (kutunun arkası beyazken de okunur) ve çevresindeki ışık
_SESLI = re.compile(r'[aeıioöuüâîûAEIİOÖUÜÂÎÛ]')


# ------------------------------------------------------------------ kelimelerin zamanı

def _vuruslar(board, scene):
    """Sahnede sesin yükseldiği anlar (sahne başına göre ms). Ses ya da zarf yoksa boş."""
    grid = board.get('beat_grid') or {}
    env, hop = grid.get('envelope') or [], grid.get('envelope_hop_ms') or 50
    if len(env) < 10:
        return []
    rise = [max(0.0, b - a) for a, b in zip(env, env[1:])]
    mean = sum(rise) / len(rise)
    limit = max(.04, mean + (sum((r - mean) ** 2 for r in rise) / len(rise)) ** .5)
    shift = int(grid.get('start_ms') or 0) - scene['start_ms']
    return [at for i, r in enumerate(rise) if r >= limit and r >= max(rise[max(0, i - 1):i + 2])
            for at in [(i + 1) * hop + shift] if 0 <= at < scene['duration_ms']]


def _dagit(words, start, end, fixed, onsets):
    """Kelimeler [start, end) içine hece sayısıyla; ``fixed``: {sıra: ms} sahibin verdiği başlangıçlar. → [[kelime, bas, son]]"""
    weight = [max(1, len(_SESLI.findall(w))) + .5 for w in words]
    pause = [1.2 if re.search(r'[.!?…]["”’)]*$', w) else .7 if re.search(r'[,;:—–]["”’)]*$', w) else 0 for w in words]
    points = sorted({0: start, **{i: min(max(ms, start), end - 80) for i, ms in fixed.items() if 0 <= i < len(words)}}.items())
    starts = [0.0] * len(words)
    for (i, at), (j, until) in zip(points, [*points[1:], (len(words), end)]):
        until = max(until, at + 80 * (j - i))
        total = sum(weight[i:j]) + sum(pause[i:j])
        for k in range(i, j):
            starts[k] = at + (until - at) * (sum(weight[i:k]) + sum(pause[i:k])) / total
    ends = [min(starts[k + 1] if k + 1 < len(words) else end, starts[k] + (  # noktalamadan sonra susulur
        (starts[k + 1] if k + 1 < len(words) else end) - starts[k]) * weight[k] / (weight[k] + pause[k])) for k in range(len(words))]
    free = [k for k in range(len(words)) if k not in fixed]
    for k in free:  # en yakın vuruşun başına oturur; komşularını geçmez
        before, after = starts[k - 1] if k else start, starts[k + 1] if k + 1 < len(words) else end
        room = min(200, .4 * min(starts[k] - before if k else 200, after - starts[k]))
        near = min(onsets, key=lambda o: abs(o - starts[k]), default=None)
        if near is not None and abs(near - starts[k]) <= room and near >= start:
            starts[k] = near
            if k:
                ends[k - 1] = near if not pause[k - 1] else min(ends[k - 1], near)
    return [[w, round(s), round(max(s + 40, e))] for w, s, e in zip(words, starts, ends)]


def satirlar(board, scene):
    """Sahnenin altyazısı: [{'metin', 'bas', 'son', 'kelime': [[kelime, bas, son]]}], sahne başına göre ms. Altyazı kapalıysa boş."""
    if not (scene.get('show_caption') and str(scene.get('lyric') or '').strip()):
        return []
    if scene.get('altyazi'):  # bilgisayar istasyonuna hesaplanmış gider (ses zarfı orada yok)
        return scene['altyazi']
    length, own = scene['duration_ms'], scene.get('soz') or {}
    lines = own.get('satir') or [[scene['lyric'], 0, length]]
    scale = length / own['sure'] if own.get('sure') and own.get('kaynak') != 'srt' else 1
    shift, fixed, onsets, out, seen = own.get('kayma') or 0, dict(map(tuple, own.get('sabit') or [])), _vuruslar(board, scene), [], 0
    for text, start, end in lines:
        start, end = min(start * scale, length - 80), min(end * scale, length)
        words, whole = str(text).split(), own.get('kaynak') == 'srt'
        edge = 0 if whole else min(300, (end - start) * .06)
        own_fixed = {i - seen: ms * scale for i, ms in fixed.items() if seen <= i < seen + len(words)}
        spoken = _dagit(words, start + edge, max(end - edge, start + edge + 80), own_fixed, onsets) if words else []
        if shift:
            spoken = [[w, min(max(0, s + (0 if i in own_fixed else shift)), length - 40), min(max(40, e + (0 if i in own_fixed else shift)), length)]
                      for i, (w, s, e) in enumerate(spoken)]
            for a, b in zip(spoken, spoken[1:]):
                b[1] = max(b[1], a[1])
                b[2] = max(b[2], b[1])
        out.append({'metin': ' '.join(words), 'bas': round(start if start <= 0 else min(max(0, start + shift), length - 80)),
                    'son': round(end if end >= length else min(max(80, end + shift), length)), 'kelime': spoken})
        seen += len(words)
    return out


def tahmini(board):
    """Altyazısı olan bir sahnede kelime zamanı tahmin mi? (Kelime kelime sahibin verdiği yer yoksa hep öyledir.)"""
    return any(set(range(len(' '.join(l[0] for l in (s.get('soz') or {}).get('satir') or [[s['lyric']]]).split())))
               - {i for i, _ in (s.get('soz') or {}).get('sabit') or []} for s in _altyazili(board))


def _altyazili(board):
    return [s for s in board['scenes'] if s.get('show_caption') and str(s.get('lyric') or '').strip()]


def dogrula(raw, lyric, duration):
    """Sahne kaydındaki ``soz`` alanı; söz başka bir şeyle değiştirildiyse ya da biçimi bozuksa None."""
    if not isinstance(raw, dict):
        return None
    out, lines = {}, raw.get('satir')
    if lines:
        if not isinstance(lines, list) or len(lines) > 24 or any(
                not (isinstance(l, (list, tuple)) and len(l) == 3 and isinstance(l[0], str) and 0 < len(l[0]) <= 160 and all(type(x) is int for x in l[1:])
                     and 0 <= l[1] < l[2] <= 60000) for l in lines) or metin(lines) != lyric:
            return None
        out['satir'] = [list(l) for l in lines]
        out['kaynak'] = 'srt' if raw.get('kaynak') == 'srt' else 'tahmini'
    if type(raw.get('kayma')) is int and raw['kayma']:
        out['kayma'] = max(-EN_COK_KAYMA, min(EN_COK_KAYMA, raw['kayma']))
    fixed = [[i, ms] for i, ms in raw.get('sabit') or [] if type(i) is int and type(ms) is int and 0 <= i < 200 and 0 <= ms <= 60000]
    if fixed:
        out['sabit'] = fixed[:40]
    return {**out, 'sure': raw['sure'] if type(raw.get('sure')) is int and raw['sure'] >= 1000 else duration} if out else None


def metin(lines):
    """Satırların sahne kaydındaki tek satırlık hâli (form ve denetimler bunu görür)."""
    return ' / '.join(l[0] for l in lines)[:240].strip()


def tum_metin(board):
    """Videoda görünen bütün sözler, satır satır (kitap kapısı bunu da sayar)."""
    return '\n'.join(l[0] for s in _altyazili(board) for l in (s.get('soz') or {}).get('satir') or [[s['lyric']]])


# ------------------------------------------------------------------ sözleri sahnelere yerleştirme

_ETIKET = re.compile(r'^\s*[\[(][^\])]*[\])]\s*$')
_YABANCI = re.compile(r'(?:^|[-_. ])(?:en|eng|de|fr|es|ar|ja|ru|it)(?:[-_. ]|$)', re.I)


def _srt(raw):
    import istasyon_araclari
    out = []
    for block in raw.decode('utf-8-sig', errors='replace').replace('\r\n', '\n').split('\n\n'):
        lines = [l.strip() for l in block.strip().split('\n') if l.strip()]
        at = next((i for i, l in enumerate(lines) if '-->' in l), None)
        try:
            start, end = (istasyon_araclari._srt_ms(x) for x in lines[at].split('-->'))
        except (TypeError, ValueError, IndexError):
            continue
        text = re.sub(r'<[^>]*>', '', ' '.join(lines[at + 1:])).strip()
        if text and end > start:
            out.append([text[:160], start, end])
    return out


def _dosyadan(db, root, work, total):
    """Sahibin en yeni SRT'si: filmin süresine uyuyorsa satırları."""
    for row in db.execute("SELECT id,name FROM assets WHERE work=? AND url IS NULL AND size BETWEEN 1 AND 65536 AND lower(name) LIKE '%.srt' ORDER BY created DESC LIMIT 8", (work,)):
        if _YABANCI.search(row['name'][:-4]):
            continue
        try:
            lines = _srt((root / row['id']).read_bytes())
        except OSError:
            continue
        if lines and lines[0][1] < total and lines[-1][2] <= total + 1500:
            return lines
    return []


def yerlestir(db, root, work, board, sozler=''):
    """Sözleri sahnelere dağıtır → (yeni sahneler, kaynak: 'srt' | 'soz') ya da (None, neden)."""
    import suno_music
    scenes, total = [dict(s) for s in board['scenes']], board['scenes'][-1]['end_ms']
    timed = [] if sozler else _dosyadan(db, root, work, total)
    if timed:
        parts = [[] for _ in scenes]
        for text, start, end in timed:
            at = max(range(len(scenes)), key=lambda i: min(end, scenes[i]['end_ms']) - max(start, scenes[i]['start_ms']))
            s = scenes[at]
            parts[at].append([text, max(0, start - s['start_ms']), min(s['duration_ms'], end - s['start_ms'])])
        parts = [[l for l in p if l[2] > l[1]] for p in parts]
    else:
        text = sozler or suno_music.owner_lyrics(db, root, work, '')[0]
        lines = [' '.join(l.split())[:160] for l in text.split('\n') if l.strip() and not _ETIKET.match(l)]
        if not lines:
            return None, 'yok'
        if total / len(lines) < SATIR_EN_AZ:
            return None, f'Klip {round(total / 1000)} saniye, sözler {len(lines)} satır; hepsi sığmaz. Hangi bölümünü koyayım? O satırları yazman yeter.'
        weight = [max(1, len(_SESLI.findall(l))) for l in lines]
        parts, done = [[] for _ in scenes], 0
        for line, w in zip(lines, weight):
            middle = total * (done + w / 2) / sum(weight)
            done += w
            parts[next(i for i, s in enumerate(scenes) if middle < s['end_ms'] or i == len(scenes) - 1)].append((line, w))
        for i, part in enumerate(parts):
            length, at, out = scenes[i]['duration_ms'], 0, []
            for n, (line, w) in enumerate(part):
                until = length if n == len(part) - 1 else at + length * w / sum(x for _, x in part)
                out.append([line, round(at), round(until)])
                at = until
            parts[i] = out
    for s, part in zip(scenes, parts):
        s.pop('soz', None)
        s['lyric'], s['show_caption'] = metin(part), bool(part)
        if part:
            s['soz'] = {'satir': part, 'kaynak': 'srt' if timed else 'tahmini', 'sure': s['duration_ms']}
    return scenes, 'srt' if timed else 'soz'


# ------------------------------------------------------------------ sohbet

_SIRA = {'ilk': 1, 'birinci': 1, 'ikinci': 2, 'üçüncü': 3, 'dördüncü': 4, 'beşinci': 5, 'altıncı': 6, 'yedinci': 7, 'sekizinci': 8, 'dokuzuncu': 9, 'onuncu': 10, 'son': -1}
_SAYI = {'yarım': .5, 'çeyrek': .25, 'bir': 1, 'iki': 2, 'üç': 3, 'dört': 4, 'beş': 5, 'bir buçuk': 1.5, 'iki buçuk': 2.5}
_SOZ = r'(?:söz(?:ler)?(?:[iü]|in|ün|ünü|ini)?|altyaz[ıi](?:lar)?(?:y[ıi]|n[ıi]n?|s[ıi]n?[ıi]?|[ıi])?|kelimeler(?:i|in)?)'
_YAZI = r'yaz[ıi](?:y[ıi]|s[ıi]n?[ıi]?)?'  # "yazı" ancak sahneyle ya da kliple anılınca altyazıdır
_SAHNE = re.compile(r'\b(?:(\d{1,2})\.?|(' + '|'.join(_SIRA) + r'))\s+sahne\w*|\bsahne\s+(\d{1,2})\b')
_MIKTAR = re.compile(r'(?<![\w,.])(\d+(?:[.,]\d+)?|' + '|'.join(sorted(_SAYI, key=len, reverse=True)) + r')\s*(milisaniye|ms|salise|saniye|sn)\b')
_GEC, _ERKEN = r'(?:gecikmeli|gecikerek|geç|gec|sonra|geriden|geride|gerisinde|arkasında|arkadan)', r'(?:erken|önce|once|önde|önden|önünde|ilerisinde)'
# İstenen ("geç gelsin", "erkene al") ile şikâyet ("geç kalıyor") ters yöne düzeltilir.
_ISTENEN = re.compile(r'\b(' + _GEC + '|' + _ERKEN + r')(?:[aey]{0,2})?\s+(?:gelsin|başlasın|olsun|çıksın|girsin|parlasın|yansın|al(?:sana|ır mısın|ın)?|kaydır(?:sana|ır mısın|ın)?|getir|başlat)\s*[.!?]*$')
_SIKAYET = re.compile(r'\b(' + _GEC + '|' + _ERKEN + r')\s+(?:(?:gel|kal|başl|çık|gir|parl|yan|geç|git|gid|ilerl)\w*?(?:[ıiuü]yor|m[ıiuü]ş|[dt][ıiuü])|(?:gel|kal|başla|çık|gir|parla|yan)m[ae]s[ıi]n)\s*[.!]*$|\b(gecik)(?:iyor|miş|ti)\s*[.!]*$')
_KAYDIR = re.compile(r'\b(ileri|geri)(?:ye)?\s+(al|kaydır|it|çek)\w*\s*(?:m[ıi]s[ıi]n)?\s*[.!?]*$')
_KAYMIS = re.compile(r'\b(?:kaymış|kayıyor|kaymıyor mu|tutmuyor|uymuyor|oturmuyor|oturmamış|uyumsuz|senkron değil)\s*[.!]*$')
_KELIME = re.compile(r'[“"\'‘]([^”"\'’]{2,40})[”"\'’]\s*(?:kelime|söz|sözcü)\w*|(\w{2,})\s+(?:kelimesi|sözcüğü)\w*')
_YER = re.compile(r'(\d+(?:[.,]\d+)?)\s*\.?\s*saniye(?:de|sinde|ye|sine)\b')
_KLIP = re.compile(r'\b(?:kli[pb]|video|film)(?!l[ae]r|ol[ae]r|ler|lar)\w*')
_BASKA_DIL = re.compile(r'\b(?:ingilizce|almanca|fransızca|ispanyolca|arapça|rusça|japonca|italyanca|yabancı dil)\w*|\b(?:iki|çok) dil')
_EKLE = re.compile(r'\b(?:sözleri(?:ni|mi|mizi)?|altyaz[ıi](?:y[ıi]|s[ıi]n[ıi]|lar[ıi]?(?:n[ıi])?)?)\s+(?:de\s+|da\s+)?(?:ekle|koy|yerleştir|bas|göster)(?:sene|sana|y?[ei]n|(?:[ea])?r m[ıi]s[ıi]n(?:[ıi]z)?|yalım|elim|alım)?\s*[.!?]*$|\baltyaz[ıi]l[ıi]\s+(?:olsun|yap)\s*[.!]*$')
_KALDIR = re.compile(r'\b(?:sözleri(?:ni|mi|mizi)?|altyaz[ıi](?:y[ıi]|s[ıi]n[ıi]|lar[ıi]?(?:n[ıi])?)?)\s+(?:kaldır|sil|kapat|olmasın|istemiyorum|görünmesin)\w*(?:\s+m[ıi]s[ıi]n)?\s*[.!?]*$')
_YAZSIN = re.compile(r'[“"]([^”"]{2,160})[”"]\s*(?:yaz(?:sın|)|olsun|koy|geçsin)\s*[.!]*$')
_GENEL = re.compile(r'\bhep\b|her yerde|bundan (?:sonra|böyle)|serisi|\bkarar')


def oku(message):
    """Söz altyazıya mı söylendi? → {'op', 'sahne', …} ya da None. Yalnız biçime bakar; hangi klip olduğuna ``sohbet`` karar verir."""
    raw = str(message or '').strip()
    low = anlama.kucuk(raw)
    if not raw or len(raw) > 1500 or _GENEL.search(low) or len(low) != len(raw):
        return None
    found = _SAHNE.search(low)
    scene = int(found.group(1) or found.group(3) or _SIRA[found.group(2)]) if found else 0
    head, sep, tail = raw.partition(':')
    if sep and tail.strip() and _KLIP.search(anlama.kucuk(head)) and re.search(r'\b(?:söz|altyaz)\w*', anlama.kucuk(head)) and '\n' in raw \
            and not re.search(r'\b(?:hazırla|üret|çek|tasarla|bestele)\w*', anlama.kucuk(head)):
        return {'op': 'ekle', 'sahne': 0, 'sozler': tail.strip()}
    if len(raw) > 300 or low.rstrip().endswith('?') and not re.search(r'm[ıi]s[ıi]n(?:[ıi]z)?\s*\?$', low):
        return None
    quoted = _YAZSIN.search(raw)
    if quoted and scene:
        return {'op': 'yaz', 'sahne': scene, 'metin': ' '.join(quoted.group(1).split())}
    word = _KELIME.search(low)
    want, moan, push = _ISTENEN.search(low), _SIKAYET.search(low), _KAYDIR.search(low)
    about = word or re.search(r'\b' + _SOZ + r'\b', low) or (scene or _KLIP.search(low)) and re.search(r'\b' + _YAZI + r'\b', low)
    if re.search(r'\bsöz\s+(?:ver|al|dinle|konusu|et|sahibi)', low) or want and want.group(1) in ('sonra', 'önce', 'once') \
            and not (scene or word or re.search(r'\b(?:biraz|daha)\b', low) or _MIKTAR.search(low)):
        return None  # "söz verdim", "şarkı sözleri sonra gelsin"
    said = want or moan or push or _KAYMIS.search(low)
    if about and (not said or about.start() < said.start()):
        name = (word.group(1) or word.group(2) or '') if word else ''
        if name in ('bu', 'o', 'şu', 'bir', 'her', 'son', 'ilk') or not re.fullmatch(r'\w+', name or 'a'):
            return None
        way = 0
        if want or moan:
            late = re.fullmatch(_GEC, (want or moan).group(1) or 'geç') is not None
            way = 1 if late == bool(want) else -1
        elif push and push.group(1) == 'geri' and push.group(2) == 'al' and not _MIKTAR.search(low):
            return None if name else {'op': 'kaldir', 'sahne': scene}  # "sözleri geri al"
        elif push:
            way = 1 if push.group(1) == 'ileri' else -1
        elif said:
            return {'op': 'yon', 'sahne': scene, 'kelime': name}
        if name and not way and _YER.search(low):
            return {'op': 'kelime', 'sahne': scene, 'kelime': name, 'yer': round(float(_YER.search(low).group(1).replace(',', '.')) * 1000)}
        if way:
            amount = _MIKTAR.search(low)
            if amount:
                value = _SAYI.get(amount.group(1)) or float(amount.group(1).replace(',', '.'))
                ms = value * (1 if amount.group(2) in ('ms', 'milisaniye') else 10 if amount.group(2) == 'salise' else 1000)
            else:
                ms = 200 if re.search(r'\b(?:biraz|azıcık|hafif)\b', low) else 600 if re.search(r'\b(?:çok|epey|bayağı)\b', low) else VARSAYILAN_KAYMA
            if not 0 < ms <= EN_COK_KAYMA:
                return None
            return {'op': 'kelime' if name else 'kaydir', 'sahne': scene, 'kelime': name, 'ms': round(way * ms), 'tahmin': not amount}
    if _BASKA_DIL.search(low):
        return None
    if _KLIP.search(low) and _EKLE.search(low):
        return {'op': 'ekle', 'sahne': 0, 'sozler': ''}
    if _KALDIR.search(low) and (_KLIP.search(low) or scene):
        return {'op': 'kaldir', 'sahne': scene}
    return None


def _planlar(db, op):
    """Söz hangi sahne planlarına olabilir? En son sohbete gelen ya da değişen önde. Düzeltme yalnız altyazılı plana."""
    import cinecode_studio
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='cinecode_storyboards'").fetchone():
        return []
    rows = db.execute("SELECT b.id,b.work,w.title,MAX(b.updated) AS yeni FROM cinecode_storyboards b JOIN works w ON w.id=b.work "
                      "WHERE b.updated>datetime('now','-30 days') GROUP BY b.work ORDER BY yeni DESC LIMIT 40").fetchall()
    boards = [{**cinecode_studio.get_storyboard(db, r['work'], r['id']), 'eser': r['title']} for r in rows]
    return boards if op in ('ekle', 'yaz') else [b for b in boards if _altyazili(b)]


def _adi(title):
    """"İskele türküsü için kısa bir klip" → “İskele türküsü” (ardından zaten "klibi" denir)."""
    name = anlama.etiket(title)
    return f"“{re.sub(r'\s+(?:için|üzerine)\s+(?:\w+\s+){0,2}(?:klip|video|film)$', '', name) or name}”"


def _hangisi(db, message, boards):
    """→ (plan, '') ya da (None, soru) ya da (None, '') (başka bir eserden söz ediyor)."""
    hepsi = _planlar(db, 'ekle')
    said = anlama.adiyla(db, _KELIME.sub(' ', message.split('\n')[0]), [{'id': b['work'], 'title': b['eser']} for b in hepsi])  # "“deniz” kelimesi" eserin adı değildir
    named = {i['work'] for i in said['eserler'] or said['belki']}
    if len(named) == 1:
        found = next((b for b in boards if b['work'] in named), None)
        return found, '' if found else _adi(next(b['eser'] for b in hepsi if b['work'] in named)) + ' klibinde altyazı yok.'
    if said['bilinmeyen']:
        return None, ''
    boards = [b for b in boards if b['work'] in named] or boards
    if len(boards) == 1:
        return boards[0], ''
    son = []  # en son konuşulan: sohbete gelen klip ya da altyazısına dokunulan
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='kendi_kurgu_sonuc'").fetchone():
        son += db.execute("SELECT created,(SELECT work FROM cinecode_storyboards WHERE id=board) FROM kendi_kurgu_sonuc WHERE created>datetime('now','-1 day') ORDER BY created DESC LIMIT 1").fetchall()
    son += db.execute("SELECT created,work FROM chat_actions WHERE kind=? AND work<>'' AND created>datetime('now','-1 day') ORDER BY created DESC LIMIT 1", (KIND,)).fetchall()
    last = max(map(tuple, son), default=('', ''))[1]
    shown = next((b for b in boards if b['work'] == last), None)
    return (shown, '') if shown else (None, 'Hangi klip: ' + ', '.join(_adi(b['eser']) for b in boards[:5]) + '?')


def _sure(ms):
    ms = abs(ms)
    return 'yarım saniye' if ms == 500 else f'{ms / 1000:g} saniye'.replace('.', ',') if ms >= 1000 and ms % 100 == 0 else f'{ms} milisaniye'


def _kelime_yeri(board, name, numbers):
    """[(sahne sırası, sahnedeki kelime sırası, başlangıç ms)]"""
    out, plain = [], anlama.kelimeler(name)
    if not plain:
        return out
    for i in numbers:
        words = [k for line in satirlar(board, board['scenes'][i]) for k in line['kelime']]
        keys = [(anlama.kelimeler(w[0]) or [('',)])[0][0] for w in words]
        exact = [n for n, k in enumerate(keys) if k == plain[0][0]] or [n for n, k in enumerate(keys) if k and anlama.ayni(k, plain[0][0])]
        out += [(i, n, words[n][1]) for n in exact]
    return out


def uygula(db, root, board, act):
    """→ (yeni sahneler ya da None, sahibe cevap)."""
    scenes = [dict(s) for s in board['scenes']]
    name, number = _adi(board['eser']), act.get('sahne') or 0
    number = len(scenes) if number == -1 else number
    if number > len(scenes):
        return None, f'{name} klibinde {len(scenes)} sahne var, {number}. sahne yok.'
    where = [number - 1] if number else list(range(len(scenes)))
    if act['op'] == 'ekle':
        out, why = yerlestir(db, root, board['work'], board, act.get('sozler') or '')
        if out is None:
            return None, (f'{name}: sözleri bulamadım. Sözleri sohbete yaz ya da dosyasını esere ekle, ben yerleştiririm.' if why == 'yok' else f'{name}: {why}')
        count = sum(len((s.get('soz') or {}).get('satir') or []) for s in out)
        return out, (f'{name} klibine sözleri ekledim ({count} satır). Satır baştan görünür, söylenen kelime parlar. '
                     + ('Satırların zamanı altyazı dosyandan; kelimelerinki tahmini.' if why == 'srt' else 'Zamanları sözün hecelerinden ve sesten tahmin ettim.')
                     + ' Kayan yer olursa söyle: “üçüncü sahnede söz geç kalıyor” gibi.')
    if act['op'] == 'yaz':
        s = scenes[number - 1]
        s.pop('soz', None)
        s.update(lyric=act['metin'], show_caption=True)
        return scenes, f'{name}, {number}. sahne: “{act["metin"]}” yazacak.'
    capt = [i for i in where if scenes[i].get('show_caption') and scenes[i].get('lyric')]
    if not capt:
        return None, f'{name}, {number}. sahnede altyazı yok.'
    if act['op'] == 'kaldir':
        for i in capt:
            scenes[i].pop('soz', None)
            scenes[i]['show_caption'] = False
        return scenes, f'{name}' + (f', {number}. sahnenin' if number else ' klibinin') + ' altyazısını kaldırdım.'
    if act['op'] == 'kelime':
        found = _kelime_yeri(board, act['kelime'], capt)
        if not found:
            return None, f'{name} altyazısında “{act["kelime"]}” kelimesini bulamadım.'
        if len({i for i, _, _ in found}) > 1:
            return None, f'“{act["kelime"]}” birkaç sahnede geçiyor: ' + ', '.join(f'{i + 1}.' for i in sorted({i for i, _, _ in found})) + ' sahne. Hangisi?'
        for i, n, at in found[:1]:
            own = dict(scenes[i].get('soz') or {})
            to = max(0, min(scenes[i]['duration_ms'] - 80, act['yer'] if 'yer' in act else at + act['ms']))
            scale = own['sure'] / scenes[i]['duration_ms'] if own.get('sure') and own.get('kaynak') != 'srt' else 1
            scenes[i]['soz'] = {**own, 'sabit': [p for p in own.get('sabit') or [] if p[0] != n] + [[n, round(to * scale)]], 'sure': own.get('sure') or scenes[i]['duration_ms']}
            return scenes, f'{name}, {i + 1}. sahne: “{act["kelime"]}” artık sahne başladıktan {f"{to / 1000:g}".replace(".", ",")} saniye sonra parlayacak.'
    for i in capt:
        own = dict(scenes[i].get('soz') or {})
        shift = max(-EN_COK_KAYMA, min(EN_COK_KAYMA, (own.get('kayma') or 0) + act['ms']))
        scenes[i]['soz'] = {**own, 'kayma': shift, 'sure': own.get('sure') or scenes[i]['duration_ms']}
    return scenes, (f'{name}' + (f', {number}. sahne' if number else ', bütün sahneler') + f': söz {_sure(act["ms"])} daha {"geç" if act["ms"] > 0 else "erken"} parlayacak.'
                    + (' Az ya da çok geldiyse söyle.' if act.get('tahmin') else ''))


def _bekleyen(db, conversation):
    """Meczup'un az önce sorduğu "hangi klip / hangi sahne" sorusu."""
    import sohbet_eylem
    sohbet_eylem.initialize(db)
    turn = sohbet_eylem._latest_turn(db, conversation)
    row = turn and db.execute("SELECT content FROM chat_actions WHERE conversation=? AND turn=? AND kind=? AND state='soru'", (conversation, turn, KIND)).fetchone()
    return json.loads(row['content']) if row else None


def sohbet(database, root, message, conversation='meczup', *, work='', kayit=None):
    """Sahibin altyazıya söylediği söz (0 token) → cevap ya da None. ``work``: söz o eserin odasında söylendi. ``kayit``: "geri al" ve sorulan soru sohbet turuna bağlanır."""
    kayit = [] if kayit is None else kayit
    with database() as db:
        act = oku(message)
        asked = _bekleyen(db, conversation) if not act else None
        if asked:
            low = anlama.kucuk(message).strip()
            number = _SAHNE.search(low + ' sahne') if len(low) <= 40 else None
            if asked.get('hangi') == 'sahne' and number:
                act = {**asked['act'], 'sahne': int(number.group(1) or number.group(3) or _SIRA[number.group(2)])}
                message = asked['mesaj']
            elif asked.get('hangi') == 'yon' and re.fullmatch(r'(?:söz(?:ler)?\s+|sesten\s+|biraz\s+|çok\s+)*(?:' + _GEC + '|' + _ERKEN + r')\w*(?:\s+\w+)?\s*[.!]*', low):
                early = re.search(r'\b' + _ERKEN, low) is not None
                act = {'op': 'kelime' if asked['act']['kelime'] else 'kaydir', 'sahne': asked['act']['sahne'], 'kelime': asked['act']['kelime'],
                       'ms': VARSAYILAN_KAYMA * (1 if early else -1), 'tahmin': True}
            elif asked.get('hangi') == 'klip' and len(low) <= 120:
                boards = _planlar(db, asked['act']['op'])
                if anlama.adiyla(db, message, [{'id': b['work'], 'title': b['eser']} for b in boards], ad=True)['eserler']:
                    act = asked['act']
        if not act:
            return None
        boards = [b for b in _planlar(db, act['op']) if not work or b['work'] == work]
        if not boards:
            return None
        board, question = _hangisi(db, message, boards)
        if asked and asked.get('board'):
            board, question = next((b for b in boards if b['id'] == asked['board']), None), ''
        if question.endswith('?'):
            kayit.append({'kind': KIND, 'work': '', 'content': json.dumps({'hangi': 'klip', 'act': act, 'mesaj': message}, ensure_ascii=False), 'state': 'soru'})
            return question
        if question:
            return question
        if not board:
            return None
        if act['op'] == 'yon':
            kayit.append({'kind': KIND, 'work': board['work'], 'state': 'soru', 'content': json.dumps({'hangi': 'yon', 'act': act, 'mesaj': message, 'board': board['id']}, ensure_ascii=False)})
            return 'Söz sesten önce mi parlıyor, sonra mı?'
        import cinecode_studio
        db.execute('BEGIN IMMEDIATE')
        board = {**cinecode_studio.get_storyboard(db, board['work'], board['id']), 'eser': board['eser']}
        scenes, reply = uygula(db, root, board, act)
        if scenes is None:
            if reply.endswith('Hangisi?'):
                kayit.append({'kind': KIND, 'work': board['work'], 'state': 'soru', 'content': json.dumps({'hangi': 'sahne', 'act': act, 'mesaj': message, 'board': board['id']}, ensure_ascii=False)})
            return reply
        old = {str(i): {k: s.get(k) for k in ('lyric', 'show_caption', 'soz')} for i, s in enumerate(board['scenes'])}
        cinecode_studio.replace_scenes(db, root, board, scenes)
        kayit.append({'kind': KIND, 'work': board['work'], 'content': act['op'], 'state': 'done', 'undo': {'kind': KIND, 'work': board['work'], 'board': board['id'], 'eski': old}})
        import flow_requests
        waiting = flow_requests.pending_count(board)
        return reply + (f' {waiting} sahnenin klibi gelince böyle kurgularım.' if waiting else ' Klibi yeniden kurgulayıp getiriyorum.' if board['style_frames_approved'] else '')


def geri(db, root, undo):
    """"Geri al": altyazı önceki hâline döner; sahnelerin öteki alanlarına dokunulmaz."""
    import cinecode_studio
    board = cinecode_studio.get_storyboard(db, undo['work'], undo['board'])
    scenes = [dict(s) for s in board['scenes']]
    if len(scenes) != len(undo['eski']):
        return False
    for i, old in undo['eski'].items():
        scenes[int(i)].pop('soz', None)
        scenes[int(i)].update({k: v for k, v in old.items() if v is not None})
    cinecode_studio.replace_scenes(db, root, board, scenes)
    return True


_ISTENDI = re.compile(r'\baltyaz[ıi]l[ıi]\b|\b(?:sözleri|sözler)\s+(?:ekranda|altyazı)|\baltyaz[ıi]s[ıi]\s+(?:olsun|da)')


def ile_istendi(db, root, work, goal):
    """"Altyazılı bir klip hazırla": plan kurulurken sözler de yerleşir → teslim notuna bir satır ya da ''."""
    import cinecode_studio
    if not _ISTENDI.search(anlama.kucuk(goal)):
        return ''
    boards = cinecode_studio.list_storyboards(db, work)
    if not boards or _altyazili(boards[0]):
        return ''
    scenes, _why = yerlestir(db, root, work, boards[0])
    if scenes is None:
        return 'Altyazı için sözleri bulamadım; sözleri sohbete yaz ya da dosyasını esere ekle.'
    cinecode_studio.replace_scenes(db, root, boards[0], scenes)
    return 'Sözler sahnelere yerleşti; kelime zamanları tahmini.'


# ------------------------------------------------------------------ MP4: ASS altyazısı

@functools.lru_cache(maxsize=1)
def basilabilir():
    """Bu cihazdaki FFmpeg altyazıyı videoya basabiliyor mu (libass)?"""
    import local_studio_tools
    try:
        return b' ass ' in local_studio_tools.native(['ffmpeg', '-hide_banner', '-filters'], timeout=20)
    except (ValueError, OSError):
        return False


def _genislik(text):
    """Yazının yaklaşık eni (harf boyu cinsinden)."""
    return sum(.34 if c in "iılİIjtfr.,;:'’!| " else .92 if c in 'mwMWÖÜOQ@' else .74 if c.isupper() else .6 for c in text)


def _saat(ms):
    ms = max(0, round(ms / 10) * 10)
    return f'{ms // 3600000}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms // 10 % 100:02d}'


def _renk(rgb):
    return '&H{2:02X}{1:02X}{0:02X}&'.format(*rgb)


def ass(board, scene, w, h):
    """Sahnenin ASS altyazısı ya da ''. Yer ve boy oynatıcıyla aynıdır (``production_quality.caption_layout``)."""
    import production_quality as pq
    lines = satirlar(board, scene)
    if not lines:
        return ''
    cap = pq.caption_layout(board['aspect'])
    x0, y0, x1, y1 = (round(v) for v in (cap['box'][0] * w, cap['box'][1] * h, cap['box'][2] * w, cap['box'][3] * h))
    size, back = cap['size'] * h, pq.CAPTION_BACK
    font = 'DejaVu Serif' if sys.platform.startswith('linux') else 'Georgia'
    head = (f'[Script Info]\nScriptType: v4.00+\nPlayResX: {w}\nPlayResY: {h}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n'
            'Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,'
            'BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n'
            f'Style: S,{font},{size * 1.15:.1f},{_renk(pq.CAPTION_TEXT)[:-1]},&H0,&H0,&H0,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n\n'
            '[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n')
    kutu = f'{{\\an7\\pos(0,0)\\bord0\\shad0\\1c{_renk(back[:3])}\\1a&H{round((1 - back[3]) * 255):02X}&\\p1}}m {x0} {y0} l {x1} {y0} {x1} {y1} {x0} {y1}'
    out = []

    def yaz(layer, start, end, text):
        if round(end / 10) > round(start / 10):
            out.append(f'Dialogue: {layer},{_saat(start)},{_saat(end)},S,,0,0,0,,{text}')
    for n, line in enumerate(lines):
        until = max(line['son'], scene['duration_ms'] if n == len(lines) - 1 and line['son'] >= scene['duration_ms'] - 20 else 0)
        yaz(0, line['bas'], until, kutu)
        safe = [re.sub(r'[{}\\]', '', k[0]) for k in line['kelime']] or [re.sub(r'[{}\\]', '', line['metin'])]
        wide = _genislik(' '.join(safe)) * size
        fit = min(1, cap['max_width'] * w / wide) if wide else 1
        place = f'{{\\pos({(x0 + x1) / 2:.0f},{cap["baseline"] * h - .33 * size:.0f})\\fscx{fit * 100:.0f}}}'
        glow = f'{{\\1c{_renk(PARLAK)}\\3c{_renk(HALE)}\\3a&H78&\\bord{size * .07:.1f}\\blur{size * .16:.1f}}}'
        at = line['bas']
        for i, (_w, start, end) in enumerate(line['kelime']):
            start, end = max(start, at), min(end, until)
            yaz(1, at, start, place + ' '.join(safe))
            yaz(1, start, end, place + ' '.join((glow + s + f'{{\\r\\fscx{fit * 100:.0f}}}') if j == i else s for j, s in enumerate(safe)))
            at = max(at, end)
        yaz(1, at, until, place + ' '.join(safe))
    return head + '\n'.join(out) + '\n'
