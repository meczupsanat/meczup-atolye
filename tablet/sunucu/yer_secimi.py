"""Açık not 54, 58, 59 (ADR-041) · Meczup nerede konuşacağını bir insan gibi seçer; haber başına tek onay kartı.

Sahip (24 Aralık 2026): "Meczup'u yaşayan bir birey gibi düşünüyoruz. Bugün bir birey X'e yazdığı şeyi aynı şekilde Instagram'a da
atıyor mu?" Bazen tek yer, bazen birkaçı, bazen hepsi; "hepsi" de "tek yer" de varsayılan değildir. Değişmeyen: dil her yerde ayrıdır.

* **Seçim modelindir.** Adayların her biri için "burada ne söyleyeceğim?"e ayrı cevap (``soz``) ister; cevabı yoksa orada susar.
  Yeri ve metni tek çağrıda verir. Aynı söz iki yerde söylenmez (``platform_metni.ayikla``).
* **Gördüğü.** Konunun hangi platformun gündeminden geldiği, okunabilen gündemler, son paylaşımları nereye yazdığı ve sahibin karttan
  çıkardığı yerler. Gündemde geçmemesi yasak değil, bilgidir.
* **Platformun kendi gündemi** (L21) korunur: oradan gelen konu önce orada konuşulur; seçim bunun üstüne gelir.
* **Öğrenme.** Karttan çıkarılan yer konunun türüyle not edilir (``ders``); aynı tür aynı yerden arka arkaya ``KAPAT`` kez çıkarılırsa
  orada önerilmez. Not ``UNUTMA`` günde eskir; sahip o türü orada bir kez onaylarsa sayım baştan başlar.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

KAPAT = 3       # "iki üç kez": birinciden itibaren Meczup görür, üçüncüden sonra önerilmez
UNUTMA = 60     # gün
SON = 12        # seçerken gördüğü son paylaşım
CIKMADI = 'oraya özgü bir metin çıkmadı'  # model o platforma cevap vermedi ya da ötekinin kopyasını yazdı
BICIM = '{"soz": "burada ne söyleyeceğim (bir cümle)", "metin": "…"}'


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS yer_dersi(
        kart TEXT NOT NULL, platform TEXT NOT NULL, tur TEXT NOT NULL, konu TEXT NOT NULL, kaldi INTEGER NOT NULL,
        created TEXT NOT NULL, PRIMARY KEY(kart, platform));
      CREATE TABLE IF NOT EXISTS yer_sustu(marker TEXT PRIMARY KEY, konu TEXT NOT NULL, neden TEXT NOT NULL, created TEXT NOT NULL);
    ''')


def _since(now, days):
    return ((now or datetime.now(timezone.utc)) - timedelta(days=days)).isoformat()


def _tur(text):
    import anlama
    return [w for w, _, _, _ in anlama.kelimeler(text or '')]


def _ayni_tur(a, b):
    """"deprem" = "depremler" = "deprem haberi"; "gündem" gibi her şeye uyan ad tür sayılmaz."""
    import anlama
    bos = {'gündem', 'genel', 'haber', 'haberi', 'haberleri', 'güncel', 'konu', 'konusu', 'diğer'}
    a, b = ([w for w in _tur(x) if w not in bos] for x in (a, b))
    small, big = sorted((a, b), key=len)
    return bool(small) and all(any(anlama.ayni(w, k) for k in big) for w in small)


# ------------------------------------------------------------------ öğrenme

def ders(db, kart, platform, tur, konu, *, kaldi):
    """Sahibin karttaki kararı: o yer çıkarıldı mı, kaldı mı."""
    db.execute('INSERT OR REPLACE INTO yer_dersi VALUES(?,?,?,?,?,?)', (kart, platform, tur or '', studio.clip(konu, 120), int(kaldi), studio.stamp()))


def _dersler(db, now=None):
    return [dict(r) for r in db.execute('SELECT * FROM yer_dersi WHERE created>=? ORDER BY created DESC, rowid DESC', (_since(now, UNUTMA),))]


def cikarilan(db, platform, tur, now=None):
    """Bu tür bu yerden arka arkaya kaç kez çıkarıldı (son onaydan beri)."""
    count = 0
    for row in _dersler(db, now):
        if row['platform'] == platform and _ayni_tur(row['tur'], tur):
            if row['kaldi']:
                break
            count += 1
    return count


# ------------------------------------------------------------------ Meczup'un seçerken gördüğü

def son_paylasimlar(db, now=None, limit=SON):
    """[(konu, [platform])], en yeni önce: Meczup'un kendi paylaşımları ve sahibin paylaştırdığı işler; geri çevrilen sayılmaz."""
    since, out = _since(now, 14), {}
    rows = [tuple(r) for r in db.execute("SELECT title,platform,created FROM character_posts WHERE state!='rejected' AND created>=?", (since,))]
    rows += [tuple(r) for r in db.execute("SELECT title,platform,created FROM publication WHERE status!='İptal edildi' AND created>=?", (since,))]
    for title, platform, _ in sorted(rows, key=lambda r: str(r[2]), reverse=True):
        places = out.setdefault(title, [])
        if platform not in places:
            places.append(platform)
    return list(out.items())[:limit]


def istem(db, platforms, *, geldigi='', now=None):
    """Seçim kuralı ve Meczup'un gördükleri; platformların biçimi ve ``platform_metni.KURAL`` çağıranın isteminde durur."""
    import platform_gundem
    lines = ['NEREDE KONUŞACAĞINI SEN SEÇ. Meczup yaşayan bir insan gibidir: her konuyu her yere yazmaz, bir yere yazdığını öteki yere '
             'taşımaz. Bazen tek yerde konuşur, bazen birkaçında, bazen hepsinde; sayı baştan belli değildir. Yukarıdaki her platform için '
             'kendine ayrı ayrı sor: "Burada, bu insanlara ne söyleyeceğim?" Oraya ayrı bir sözün varsa söyle; yoksa orada sus.']
    if geldigi:
        lines.append(f'Bu konu {geldigi} gündeminden geldi: önce orada konuş; başka yere ancak oraya ayrı bir sözün de varsa yaz.')
    for platform in platforms:
        titles = platform_gundem.basliklar(db, platform, now)
        if titles:
            lines.append(f'{platform} gündeminde şimdi: ' + ' · '.join(titles) + '. (Bilgidir; konunun burada geçmemesi yazmana engel değil.)')
    import bicim
    bicimler = bicim.istem(db, platforms)
    if bicimler:
        lines.append(bicimler)
    past = son_paylasimlar(db, now)
    if past:
        lines.append('Son paylaşımların (hep aynı yere yazmaya alışma): ' + '; '.join(f"{studio.clip(t, 80)} → {', '.join(p)}" for t, p in past) + '.')
    out = [r for r in _dersler(db, now) if not r['kaldi'] and r['platform'] in platforms][:8]
    if out:
        lines.append('Sahibin karttan çıkardığı yerler (benzer konuda orada konuşma): '
                     + '; '.join(f"{r['konu']}" + (f" ({r['tur']})" if r['tur'] else '') + f" → {r['platform']}" for r in out) + '.')
    turler = list(dict.fromkeys(r['tur'] for r in _dersler(db, now) if r['tur']))[:12]
    lines.append(f'Konuşacağın platforma {BICIM}, susacağın platforma {{"uymuyor": "kısa neden"}} yaz. Ayrıca "yer_nedeni": nerede konuşmak istediğin ve '
                 'neden (sahibine tek kısa cümle; henüz yayınlanmadı, “paylaştım” deme); "konu_turu": konunun türü, bir iki söz (ör. ekonomi, deprem, şiir)'
                 + (', uyuyorsa bunlardan: ' + ', '.join(turler) if turler else '') + '.')
    return '\n'.join(lines)


def sec(db, data, platforms, now=None):
    """Modelin cevabı → {'metinler': {platform: metin}, 'susan': {platform: neden}, 'neden', 'tur'}. Sahibin öğrettiği yer düşer."""
    import platform_metni
    if isinstance(data, str):
        start, end = data.find('{'), data.rfind('}')
        try:
            data = json.loads(data[start:end + 1]) if start != -1 else {}
        except ValueError:
            data = {}
    data = data if isinstance(data, dict) else {}
    inner = data.get('metinler') if isinstance(data.get('metinler'), dict) else data
    import bicim
    bicimler, secenekler = bicim.hazirla(inner)
    texts, silent, left = platform_metni.ayikla(inner, platforms)
    texts, bicimler = bicim.uygula(texts, bicimler, secenekler)
    silent.update({p: CIKMADI for p in left})
    one = lambda key, size: studio.clip(' '.join(str(data.get(key) or '').split()), size)
    tur = one('konu_turu', 40)
    for p in list(texts):
        if cikarilan(db, p, tur, now) >= KAPAT:
            silent[p] = f'bu türü ({tur}) oradan {KAPAT} kez çıkardın'
            del texts[p]
    return {'metinler': texts, 'susan': silent, 'neden': _henuz(one('yer_nedeni', 200)) if texts else '', 'tur': tur, 'bicimler': bicimler}


_BITMIS = tuple((re.compile(rf'\b{kok}(?:t[ıi]m|d[ıi]m|dum|düm|tum|tüm)\b', re.I), yeni) for kok, yeni in (
    ('paylaş', 'paylaşmak istiyorum'), ('yaz', 'yazmak istiyorum'), ('konuş', 'konuşmak istiyorum'), ('söyle', 'söylemek istiyorum'),
    ('anlat', 'anlatmak istiyorum'), ('sor', 'sormak istiyorum'), ('gönder', 'göndermek istiyorum')))


def _henuz(text):
    """Kart onay bekler, hiçbir yere gitmemiştir: "X’te paylaştım" → "X’te paylaşmak istiyorum"."""
    for done, plan in _BITMIS:
        text = done.sub(plan, text)
    return text


def sustu(db, marker, konu, susan):
    """Hiçbir yerde söyleyecek sözü olmayan konu yeniden sorulmaz."""
    db.execute('INSERT OR REPLACE INTO yer_sustu VALUES(?,?,?,?)', (marker, studio.clip(konu, 200), '; '.join(f'{p}: {w}' for p, w in susan.items())[:600],
                                                                    studio.stamp()))


def susuldu(db, marker):
    return bool(db.execute('SELECT 1 FROM yer_sustu WHERE marker=?', (marker,)).fetchone())


# ------------------------------------------------------------------ aynı konu (ADR-080)

AYNI_GUN = timedelta(days=3)


def acik_konular(db, now=None):
    """Son üç günün gündem kartları: [{'kart','title','bekliyor','metinler','bekleyen'}], en yeni önce. Reddedilen konu ``ret_dersi``'nindir."""
    since = ((now or datetime.now(timezone.utc)) - AYNI_GUN).isoformat()
    out = {}
    for r in db.execute(f"SELECT {ANAHTAR} AS kart,title,platform,body,format,state FROM character_posts WHERE source_kind='gundem_otomatik' AND created>=? "
                        "AND state IN ('pending_approval','approved','meczup_approved') ORDER BY created DESC,rowid", (since,)):
        card = out.setdefault(r['kart'], {'kart': r['kart'], 'title': r['title'], 'bekliyor': False, 'metinler': {}, 'bekleyen': {}})
        if r['state'] == 'pending_approval':
            card['bekliyor'], card['bekleyen'][r['platform']] = True, (r['body'], r['format'])
        card['metinler'][r['platform']] = r['body']
    return list(out.values())[:8]


def ayni_istem(konular):
    if not konular:
        return ''
    lines = [f"{n}. {studio.clip(k['title'], 110)} ({'sahibin onayını bekliyor' if k['bekliyor'] else 'onaylandı'}): "
             + ' | '.join(f'{p}: {studio.clip(t, 220)}' for p, t in k['metinler'].items()) for n, k in enumerate(konular, 1)]
    return ('\nSON KARTLARIN (aynı konuda ikinci kart açılmaz):\n' + '\n'.join(lines) + '\nBu haber onlardan biriyle aynı olayı ya da aynı konuşmayı '
            'anlatıyorsa (etiketi, başlığı başka olsa da) "ayni_kart" olarak numarasını yaz; değilse 0. Aynıysa: onay bekleyen kartın metinlerini bu '
            'haberdeki yeni bilgiyle birlikte baştan yaz; yeni bir bilgi yoksa ya da kart onaylanmışsa "metinler"de her yere uymuyor de.\n')


def ayni_kart(parsed, konular):
    try:
        no = int(parsed.get('ayni_kart') or 0)
    except (TypeError, ValueError):
        return None
    return konular[no - 1] if 1 <= no <= len(konular) else None


# ------------------------------------------------------------------ kart

ANAHTAR = "COALESCE(NULLIF(card,''),id)"  # eski sürümün paylaşımı tek başına bir karttır


def kartlar(db, posts=None):
    """Onay bekleyen kartlar: [{'id','title','why','posts': [bekleyenler], 'gone': [güvenle giden platformlar], …}], en yeni önce."""
    import bicim
    rows = [dict(r) for r in db.execute(
        f"SELECT *,{ANAHTAR} AS kart FROM character_posts WHERE {ANAHTAR} IN (SELECT {ANAHTAR} FROM character_posts WHERE state='pending_approval') "
        'ORDER BY created DESC, rowid')]
    out = {}
    for row in rows:
        for field, empty in (('poll_options', '[]'), ('pipeline_trace', '[]')):
            try:
                row[field] = json.loads(row.get(field) or empty)
            except ValueError:
                row[field] = []
        row['bicim_etiketi'] = bicim.etiket(row['platform'], row['format'], row['body'])
        card = out.setdefault(row['kart'], {'id': row['kart'], 'posts': [], 'gone': []})
        if row['state'] == 'pending_approval':
            card['posts'].append(row)
        elif row['state'] == 'meczup_approved':
            card['gone'].append(row['platform'])
    for card in out.values():
        first = card['posts'][0]
        card.update({k: first[k] for k in ('title', 'topic', 'why', 'agent', 'used_core_triad', 'source_evidence', 'pipeline_trace',
                                           'scheduled_for', 'created')})
        card['platforms'] = [p['platform'] for p in card['posts']]
        card['sensitivity'] = next((p['sensitivity'] for p in card['posts'] if p['sensitivity'] != 'normal'), 'normal')
        card['owner_reason'] = _nedenler(card['posts'])
    return list(out.values())


def _nedenler(posts):
    """Onayın nedenleri bir kez: beş platformun "güven açık değil · 0/5" satırı tek satırdır."""
    if len(posts) == 1:
        return posts[0]['owner_reason']
    return ' · '.join(dict.fromkeys(re.sub(r' · \d+/\d+ .*$', '', p['owner_reason'].removeprefix(p['platform'] + ' · ')) for p in posts if p['owner_reason']))


def karar(db, data, *, decide_post, model_call=None, root=None):
    """Kartın tek kararı. ``approve``: ``texts`` {paylaşım: sahibin gördüğü/düzelttiği metin}, ``cikar`` [paylaşım]. Birden çok metinli kartta
    ikisinden birinde geçmeyen metin varsa onaylanmaz: sahip görmediği metni onaylamış olmaz. ``revise``: notta adı geçen yerler, yoksa hepsi."""
    pid, decision = studio.field(data, 'id', 32), studio.field(data, 'decision', 20)
    row = db.execute(f'SELECT {ANAHTAR} AS kart FROM character_posts WHERE id=?', (pid,)).fetchone()
    posts = [dict(r) for r in db.execute(f"SELECT * FROM character_posts WHERE {ANAHTAR}=? AND state='pending_approval' ORDER BY rowid",
                                         (row['kart'],))] if row else []
    texts, drop = data.get('texts'), data.get('cikar')
    if decision == 'undo' or len(posts) < 2 and not texts and not drop and decision != 'geri':
        one = {**data, 'id': posts[0]['id']} if posts and decision != 'undo' else data
        out = decide_post(db, one, model_call=model_call, root=root)
        if posts and decision == 'approve' and posts[0]['konu_turu']:
            ders(db, row['kart'], posts[0]['platform'], posts[0]['konu_turu'], posts[0]['title'], kaldi=True)
        if posts:
            _ogren(db, row['kart'], posts[0], decision, data)
        return out
    if decision == 'geri':
        return _geri(db, row['kart'] if row else '', drop)
    if not posts:
        raise ValueError('Bu paylaşım zaten karara bağlandı.' if row else 'Günlük paylaşım taslağı bulunamadı.')
    note = studio.field(data, 'note', 1000, False)
    if decision == 'reject':
        done = [decide_post(db, {'id': p['id'], 'decision': 'reject', 'note': note}) for p in posts]
        _ogren(db, row['kart'], posts[0], decision, data)
        return {**done[0], 'posts': done}
    if decision == 'revise':
        done = _duzelt(db, posts, note, texts if isinstance(texts, dict) else {}, decide_post=decide_post, model_call=model_call, root=root,
                       yerler=data.get('yerler') or ())
        _ogren(db, row['kart'], posts[0], decision, data)  # modele sorulurken yazma kilidi tutulmaz (A16)
        return done
    if decision == 'cikar':  # sohbetten (ADR-043): yer hemen çıkar, kalanlar onay bekler
        return {'posts': _cikar(db, row['kart'], [p for p in posts if p['id'] in {str(d) for d in drop or ()}], note, decide_post)}
    if decision != 'approve':
        raise ValueError('Geçerli karar seç (approve, revise, reject, undo).')
    texts = {str(k): str(v or '').strip() for k, v in texts.items()} if isinstance(texts, dict) else {}
    drop = {str(d) for d in drop} if isinstance(drop, list) else set()
    if any(p['id'] not in drop and not texts.get(p['id']) for p in posts):
        raise ValueError('Bu kartta birden çok metin var; hepsini görmeden onaylanmaz. Kartı yeniden aç.')
    keep = [p for p in posts if p['id'] not in drop]
    if not keep:
        raise ValueError('Bütün platformları çıkardın. Hiçbir yere gitmesin istiyorsan Reddet’e bas.')
    done = [decide_post(db, {'id': p['id'], 'decision': 'approve', 'body': texts[p['id']],
                             'scheduled_for': studio.field(data, 'scheduled_for', 40, False)}, root=root) for p in keep]
    _cikar(db, row['kart'], [p for p in posts if p['id'] in drop], note, decide_post)
    _ogren(db, row['kart'], keep[0], decision, data)
    for p in keep:
        ders(db, row['kart'], p['platform'], p['konu_turu'], p['title'], kaldi=True)
    return {**done[0], 'posts': done}


def _ogren(db, kart, post, decision, data):
    """Kartın bütününe verilen karar (``ret_dersi``). ``komut``: ret sohbetten söylendi; not komutun kendisidir, nedeni değildir."""
    import ret_dersi
    if decision == 'reject':
        ret_dersi.ret(db, kart, post['title'], post['konu_turu'], '' if data.get('komut') else studio.field(data, 'note', 1000, False))
    elif decision in ('approve', 'revise'):
        ret_dersi.begendi(db, kart)


def _cikar(db, kart, posts, note, decide_post):
    done = []
    for p in posts:
        done.append(decide_post(db, {'id': p['id'], 'decision': 'reject', 'note': note or 'Karttan çıkarıldı.'}))
        ders(db, kart, p['platform'], p['konu_turu'], p['title'], kaldi=False)
    return done


def _geri(db, kart, ids):
    """Sahip sohbette "geri al" dedi: çıkarılan, reddedilen ya da henüz çıkmamış gönderi yeniden onay bekler; dersi silinir. Güven dizisi
    geri verilmez (daha çok sorar, daha az değil). Döner: {'posts': geri gelenler, 'cikmis': platformda yayımlanmış olanlar}."""
    import ret_dersi
    back, out = [], []
    for pid in ids or ():
        p = db.execute(f"SELECT * FROM character_posts WHERE id=? AND {ANAHTAR}=? AND state IN ('rejected','approved')", (str(pid), kart)).fetchone()
        if not p:
            continue
        if p['state'] == 'approved' and not (p['publication_id'] and studio.publication_action(db, {'id': p['publication_id'], 'action': 'cancel'})):
            out.append(p['platform'])
            continue
        db.execute("UPDATE character_posts SET state='pending_approval',publication_id='',updated=? WHERE id=?", (studio.stamp(), p['id']))
        db.execute('DELETE FROM yer_dersi WHERE kart=? AND platform=?', (kart, p['platform']))
        ret_dersi.geri(db, kart)
        back.append(p['platform'])
    return {'posts': back, 'cikmis': out}


def _duzelt(db, posts, note, edited, *, decide_post, model_call, root, yerler=()):
    """"Threads'teki daha kısa olsun" yalnız Threads'i, adsız not hepsini yeniden yazdırır; tek çağrı, kopya çıkarsa o metin olduğu gibi kalır."""
    import character_engine
    import karakter
    import platform_metni
    if not note:
        raise ValueError('Nasıl bir düzeltme istediğini kısaca yaz.')
    named = yerler or platform_metni.platformlar(note)
    asked = [p for p in posts if p['platform'] in named] or posts
    now = {p['platform']: str(edited.get(p['id']) or p['body']).strip() for p in posts}
    fresh = {}
    if callable(model_call):
        ask = [p['platform'] for p in asked]
        try:
            fresh, _ = platform_metni.yaz(model_call, ask, posts[0]['title'], f"Konu: {posts[0]['topic']}\n" + '\n\n'.join(
                f'[{p}] için şimdiki metin:\n{now[p]}' for p in ask), digerleri={p: t for p, t in now.items() if p not in ask}, note=note, istendi=True,
                ses=karakter.paylasim(posts[0]['topic'], son=character_engine._son_sozler(db, posts[0]['card'] or posts[0]['id'])))
        except Exception:
            fresh = {}
    done = []
    for p in posts:
        body = fresh.get(p['platform']) or (now[p['platform']] if now[p['platform']] != p['body'] else '')
        if p in asked:
            done.append({**decide_post(db, {'id': p['id'], 'decision': 'revise', 'note': note, 'body': body}, root=root),
                         'rewritten': p['platform'] in fresh})
        elif body:  # sahibin kutuda değiştirdiği öteki metin kaybolmaz
            db.execute('UPDATE character_posts SET body=? WHERE id=?', (body[:4000], p['id']))
    return {**done[0], 'posts': done, 'rewritten': any(d['rewritten'] for d in done)}
