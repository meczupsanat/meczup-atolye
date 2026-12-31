"""K7 (31 Aralık 2026) · Takvime düşen paylaşım Meczup'un gözünün önündedir (0 token).

Sahip onayladığı paylaşımın onayını geri alamadı, metnini düzeltemedi; tek yol iptaldi. "Planlanan paylaşımı iptal et" sözü de yeni bir iş açtı.

* **Geri çekmek yok etmez.** Paylaşım takvimden düşer, kartı (ya da taslağı) metniyle sahibin onayına döner. Takvim ekranındaki düğme ve
  sohbetteki söz aynı kapıdan geçer (``geri_cek``).
* **Söz.** "takvimdeki / planlanan paylaşım…" ya da onay bekleyen bir kart yokken haberin adı. Birden çoksa sorar. Metni değişen paylaşım
  yeniden gösterilir, evet demeden takvime dönmez; saati değişen hemen taşınır, metni zaten onaylıdır.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import anlama
import chain_keeper
import platform_metni
import workspace_tools as studio
import yayin_plani
import yayin_vakti
import yer_secimi

BEKLEYEN = ('Planlandı', 'Elle yayın bekliyor', 'Bağlantı bekliyor', 'Yeniden sırada', 'Kaynak bekliyor')
TASLAK = 'Onay bekliyor'
_TAKVIMDE = re.compile(r"takvim(?:de|den|deki\w*)|planla(?:nan|nmış|dığın|dığım|dığımız)\w*|planlı\w*|zamanla(?:nan|nmış|dığın|dığım)\w*|onayla(?:dığım|nan|nmış)\w*|(?:yayına )?girecek\w*")
_ONAYI = re.compile(r'onay(?:ı|ını|ımı|ından)')
_AL = re.compile(r'(?:al|alın|çek|ertele|kaydır|taşı|öne|geri|değiştir|olsun|çıksın|gitsin|paylaş|yayınla)')


def geri_cek(db, publication):
    """Onayı geri alır → {'yol': 'kart' | 'taslak' | 'iptal' | '', 'mesaj'}. '' : artık geri alınamaz (çıkmış ya da gidiyor)."""
    row = db.execute('SELECT * FROM publication WHERE id=?', (publication,)).fetchone()
    if not row:
        raise ValueError('Yayın kaydı bulunamadı.')
    if row['status'] in BEKLEYEN:
        post = db.execute("SELECT * FROM character_posts WHERE publication_id=? AND state IN ('approved','meczup_approved')", (publication,)).fetchone() \
            if chain_keeper._has(db, 'character_posts') else None
        if post:
            import character_engine
            if post['state'] == 'meczup_approved':
                character_engine.undo_post(db, post['id'])
                done = True
            else:
                done = bool(yer_secimi.karar(db, {'id': post['id'], 'decision': 'geri', 'cikar': [post['id']]}, decide_post=character_engine.decide_post)['posts'])
            if done:
                db.execute('UPDATE publication SET result=? WHERE id=?', ('Onayını geri aldın; metni Bugün’deki kartta.', publication))
                return {'yol': 'kart', 'mesaj': 'Takvimden düştü, metniyle birlikte onayına döndü. Bugün’de düzeltip yeniden onaylayabilir ya da reddedebilirsin.'}
        elif row['status'] == 'Planlandı' and row['due'] > studio.stamp() and _isten(db, publication):
            db.execute('UPDATE publication SET status=?,approved=NULL WHERE id=?', (TASLAK, publication))
            return {'yol': 'taslak', 'mesaj': 'Takvimden düştü, metniyle birlikte onayına döndü; düzeltip yeniden onaylayabilirsin.'}
    if studio.publication_action(db, {'id': publication, 'action': 'cancel'}):
        return {'yol': 'iptal', 'mesaj': 'Yayın iptal edildi.'}
    return {'yol': '', 'mesaj': ''}


def _isten(db, publication):
    return chain_keeper._has(db, 'chain_publications') and bool(db.execute('SELECT 1 FROM chain_publications WHERE publication=?', (publication,)).fetchone())


def kayitlar(db):
    """Yayına girmeyi bekleyenler, en yakını önce: [{'id','title','etiket','posts': [{'id','platform','body','post','status'}], 'platforms','due','kart'}]."""
    if not chain_keeper._has(db, 'publication'):
        return []
    cards = chain_keeper._has(db, 'character_posts')
    out = {}
    for r in db.execute(f"SELECT * FROM publication WHERE status IN ({','.join('?' * len(BEKLEYEN))}) AND approved IS NOT NULL OR status=? AND due>? ORDER BY due,rowid",
                        (*BEKLEYEN, TASLAK, studio.stamp())):
        post = db.execute(f"SELECT id,title,{yer_secimi.ANAHTAR} AS kart FROM character_posts WHERE publication_id=?", (r['id'],)).fetchone() if cards else None
        run = db.execute('SELECT run FROM chain_publications WHERE publication=?', (r['id'],)).fetchone() if chain_keeper._has(db, 'chain_publications') else None
        if r['status'] == TASLAK and not run:
            continue  # elle açılan taslak kendi yerinde onaylanır
        key = 'takvim:' + (post['kart'] if post else run[0] if run else r['id'])
        title = post['title'] if post else r['title']
        card = out.setdefault(key, {'id': key, 'run': key, 'work': '', 'goal': '', 'title': title, 'etiket': studio.clip(title, 70), 'posts': [], 'due': r['due'], 'kart': post['kart'] if post else '',
                                    'eser': r['work'] or ''})
        card['posts'].append({'id': r['id'], 'platform': r['platform'], 'body': r['body'], 'post': post['id'] if post else '', 'status': r['status'], 'due': r['due']})
    for card in out.values():
        card['platforms'] = [p['platform'] for p in card['posts']]
    return list(out.values())


def istem(db, kes):
    """Meczup isteminin ``takvimdekiler`` bölümü. ``kes``: (metin, eser → kapılardan geçmiş kısa metin)."""
    return [{'ne': c['etiket'], 'gönderiler': [{'nerede': p['platform'], 'ne_zaman': yayin_vakti.yaz(p['due']) or 'vakti geldi', 'durum': p['status'], 'metin': kes(p['body'], c['eser'])}
                                               for p in c['posts']]} for c in kayitlar(db)[:8]]


# ------------------------------------------------------------------ söz

def oku(db, text, words, noun, conversation, bekleyen_kart):
    """Söz takvimdeki bir paylaşıma mı? → eylem ya da None. ``bekleyen_kart``: söz onay bekleyen bir kartın adını anıyor ya da onlardan başkası yok."""
    import kart_sohbet as ks
    low = anlama.kucuk(text).strip()
    said = [i for i, (w, _, _, _) in enumerate(words) if _TAKVIMDE.fullmatch(w)]
    onayi = [i for i, (w, _, _, _) in enumerate(words) if _ONAYI.fullmatch(w)]
    if not said and not noun or len(words) > 24:
        return None
    if said and not noun and not any(re.fullmatch(r'.*(?:deki\w*|den|nan\w+|nmış\w+|ğın\w*|ğım\w*)|takvimde', words[i][0]) for i in said):
        return None
    if not said and bekleyen_kart:
        return None
    items = kayitlar(db)
    hits, spans = ks._adi(words, items)
    if not said and not hits and not (noun and all(ks._niteleyen(words, i) for i in noun)):
        return None
    if not said and onayi:
        said = onayi
    named = platform_metni.platformlar(text)
    when, ask, _ = yayin_vakti.oku(text, hits[0]['title'] if len(hits) == 1 else '')
    skip = spans | set(noun) | set(said) | set(onayi) if not named else set(noun) | spans | set(said) | set(onayi)
    kalan = ks._kalan(text, words, skip)
    left = [w for w, _, _, _ in anlama.kelimeler(kalan)]
    act = {'kind': ks.KART, 'note': str(text).strip(), 'aynen': '', 'conversation': conversation, 'message': text, 'yerler': named}
    if (when or ask) and any(_AL.match(w) for w in left):
        op = 'takvim:saat'
        act.update(vakit=when.astimezone(timezone.utc).isoformat(timespec='microseconds') if when else '')
    elif re.search(r'\bgeri\b', low) and re.search(r'\b(?:al|çek)\w*', low) or left and any(ks._at(w) or ks._red(w) for w in left) and all(
            ks._at(w) or ks._red(w) or w in ks._DOLU or platform_metni._ad(w) or w in ('istemiyorum', 'artık') for w in left):
        op = 'takvim:çek'
    elif low.endswith('?') or any(ks._goster_sozu(w) for w in left):
        if not said or not re.search(r'\b(?:ne|neler|var|göster|oku|getir|içeri\w*|metn\w*|yaz\w*|gör\w*|hangi\w*|kaç\w*)\b', low):
            return None
        op = 'takvim:göster'
    elif (chain_keeper.read(kalan) or chain_keeper.read(text) or ('',))[0] == 'revise' or re.search(r'\bdaha \w+', low):
        op = 'takvim:düzelt'
    else:
        return None
    if not items:
        return None if op == 'takvim:göster' or not said else {**act, 'op': 'takvim:yok'}
    pool = hits or items
    if named:
        pool = [c for c in pool if set(named) & set(c['platforms'])] or pool
    if not hits and noun and not all(ks._niteleyen(words, i) or _TAKVIMDE.fullmatch(words[i - 1][0]) for i in noun):
        return None
    if op != 'takvim:göster' and len(pool) > 1 and not any(w.startswith('hepsi') or w in ('tüm', 'bütün') for w, _, _, _ in words):
        return {**act, 'op': 'hangisi', 'istek': op, 'kartlar': pool}
    return {**act, 'op': op, 'secilen': pool}


def cevap(db, last, text, options, conversation):
    """Takvimle ilgili sorunun cevabı: hangisi olduğu ya da düzeltilmiş metne evet."""
    import kart_sohbet as ks
    low = anlama.kucuk(text).strip()
    act = {'kind': ks.KART, 'note': text, 'aynen': '', 'conversation': conversation, 'message': text, 'yerler': [], 'kayit': last}
    if last['kind'] == 'hangisi':
        if anlama._HAYIR.fullmatch(low) or anlama._VAZGEC.match(low):
            return {**act, 'op': 'takvim:bırak'}
        one = anlama._sec(text, options)
        if not one:
            return None
        words = anlama.kelimeler(last['message'])
        noun = [i for i, (w, _, _, _) in enumerate(words) if ks._ad(w)]
        again = oku(db, last['message'] + ' hepsi', anlama.kelimeler(last['message'] + ' hepsi'), noun, conversation, False)
        chosen = [c for c in kayitlar(db) if c['id'] == one['run']]
        return {**again, 'message': last['message'], 'note': last['message'], 'secilen': chosen, 'kayit': last} if again and chosen else None
    card = next((c for c in kayitlar(db) if c['id'] == options[0]['run']), None)
    if not card:
        return None
    if platform_metni.paylas_mi(text) or anlama._evet_mi(low, 'share', options):
        return {**act, 'op': 'takvim:onay', 'secilen': [card], 'metinler': options[0]['metinler']}
    if anlama._HAYIR.fullmatch(low) or anlama._VAZGEC.match(low):
        return {**act, 'op': 'takvim:bırak'}
    found = platform_metni.cevap(text, [p['platform'] for p in card['posts'] if p['id'] in options[0]['metinler']])
    if found and found[0] == 'düzelt':
        return {**act, 'op': 'takvim:düzelt', 'secilen': [card], 'yerler': found[1]}
    return None


# ------------------------------------------------------------------ yapılması

def _vakitler(posts):
    return ' ve '.join(dict.fromkeys(yayin_vakti.yaz(p['due']) for p in posts if yayin_vakti.yaz(p['due'])))


def _metinler(card, posts):
    return '\n\n'.join([f"“{card['etiket']}”"] + [f"**{p['platform']}** · {yayin_vakti.yaz(p['due']) or 'vakti geldi'}"
                                                 + ('' if p['status'] == 'Planlandı' else f" · {p['status'][0].lower() + p['status'][1:]}") + f"\n{p['body']}" for p in posts])


def uygula(db, act, arac):
    import kart_sohbet as ks
    op = act['op'].partition(':')[2]
    if op == 'yok':
        return 'Takvimde yayına girmeyi bekleyen bir paylaşım yok; bir şeye dokunmadım.'
    if op == 'bırak':
        db.execute("UPDATE anlama_kaydi SET state='bırakıldı' WHERE id=?", (act['kayit']['id'],))
        return 'Tamam, dokunmadım.'
    if act.get('kayit'):
        db.execute("UPDATE anlama_kaydi SET state='cevaplandı' WHERE id=?", (act['kayit']['id'],))
    chosen = act['secilen']
    if op == 'göster':
        return 'Takvimde yayına girmeyi bekleyen:\n\n' + '\n\n'.join(_metinler(c, c['posts']) for c in chosen[:6])
    if op == 'onay':
        return _onayla(db, act, chosen[0])
    lines = []
    for card in chosen:
        posts = [p for p in card['posts'] if not act['yerler'] or p['platform'] in act['yerler']]
        if not posts:
            lines.append(f"“{card['etiket']}” paylaşımının takvimde {ks._liste(act['yerler'])} gönderisi yok; bir şeyi değiştirmedim.")
        elif op == 'çek':
            lines.append(_cek(db, card, posts))
        elif op == 'saat':
            lines.append(_saat(db, act, card, posts))
        else:
            lines.append(_duzelt(db, act, card, posts, arac))
    return '\n\n'.join(lines)


def _cek(db, card, posts):
    import kart_sohbet as ks
    back, dropped, gone = [], [], []
    for p in posts:
        if p['status'] == TASLAK:
            studio.publication_action(db, {'id': p['id'], 'action': 'cancel'})
            dropped.append(p['platform'])
            continue
        way = geri_cek(db, p['id'])['yol']
        (back if way in ('kart', 'taslak') else dropped if way else gone).append(p['platform'])
    name, line = f"“{card['etiket']}”", ''
    if back:
        line = (f"{name} paylaşımını takvimden çektim ({', '.join(back)}); hiçbir yere gitmeyecek. "
                + (f"Metni Bugün’de onayını bekliyor: düzelttirebilir, yeniden onaylayabilir ya da reddedebilirsin."
                   if card['kart'] else 'Metni Yayın takvimi’nde taslak olarak duruyor; yeniden onaylamadıkça çıkmaz.'))
    if dropped:
        line += (' ' if line else '') + f"{name} için {ks._liste(dropped)} gönderisini iptal ettim."
    if gone:
        line += (' ' if line else '') + f"{ks._liste(gone)} gönderisi artık geri alınamıyor; çıktıysa platformdan kaldırmak sende."
    return line


def _saat(db, act, card, posts):
    import kart_sohbet as ks
    if not act.get('vakit'):
        return f"“{card['etiket']}”: Kaça alayım? “Takvimdeki paylaşımı yarın akşam 9’a al” gibi söyle."
    moved = [p for p in posts if p['status'] in ('Planlandı', TASLAK)
             and db.execute('UPDATE publication SET due=? WHERE id=? AND status=?', (act['vakit'], p['id'], p['status'])).rowcount]
    for p in moved:
        if p['post']:
            db.execute('UPDATE character_posts SET scheduled_for=? WHERE id=?', (act['vakit'], p['post']))
    if not moved:
        return f"“{card['etiket']}” paylaşımının saati artık değişmiyor."
    return f"“{card['etiket']}” paylaşımını {yayin_vakti.yaz(act['vakit'])} için ayarladım ({ks._liste(p['platform'] for p in moved)}); metni aynı."


def _duzelt(db, act, card, posts, arac):
    """Metin değişince onay düşer: yeni metin gösterilir, evet deyince takvime döner."""
    import kart_sohbet as ks
    if card['kart']:
        ids = [p['post'] for p in posts]
        pulled = [p for p in posts if geri_cek(db, p['id'])['yol'] == 'kart']
        if not pulled:
            return f"“{card['etiket']}” paylaşımı artık geri alınamıyor."
        for p in pulled:
            db.execute('UPDATE character_posts SET scheduled_for=? WHERE id=?', (p['due'], p['post']))
        db.commit()  # modele sorulurken yazma kilidi tutulmaz (A16)
        now = next(c for c in ks._kartlar(db) if c['id'] == card['kart'])
        mine = {p['platform']: p for p in now['posts'] if p['id'] in ids}
        return ks._duzelt(db, {**act, 'yerler': list(mine), 'kart': now, 'kayit': None}, now, {p['platform']: p for p in now['posts']}, arac)
    db.commit()
    fresh = {}
    if callable(arac.get('model_call')):
        try:
            fresh, _ = platform_metni.yaz(arac['model_call'], [p['platform'] for p in posts], card['title'], '\n\n'.join(
                f"[{p['platform']}] için şimdiki metin:\n{p['body']}" for p in posts), note=act['note'], istendi=True,
                digerleri={p['platform']: p['body'] for p in card['posts'] if p not in posts})
        except (ValueError, OSError, RuntimeError):
            fresh = {}
    changed = [p for p in posts if fresh.get(p['platform']) and fresh[p['platform']].strip() != p['body'].strip()]
    if fresh and not changed:
        return f"“{card['etiket']}”: yeniden yazdım ama metin aynı kaldı; takvimdeki yerinde. Ne değişsin, biraz daha açık söyler misin?"
    if not changed:
        return f"“{card['etiket']}”: metni şimdi yeniden yazamadım; takvimdeki eskisi duruyor."
    for p in changed:
        body = yayin_plani.body_for(p['platform'], '', fresh[p['platform']])
        if db.execute("UPDATE publication SET body=?,status=?,approved=NULL WHERE id=? AND status IN ('Planlandı','Onay bekliyor')", (body, TASLAK, p['id'])).rowcount:
            p.update(body=body, status=TASLAK)
    changed = [p for p in changed if p['status'] == TASLAK]
    if not changed:
        return f"“{card['etiket']}” paylaşımı artık değişmiyor; yayına girmiş."
    ks._yaz(db, act | {'kayit': None}, 'share', [{'run': card['id'], 'work': '', 'title': card['title'], 'goal': '', 'etiket': card['etiket'],
                                                  'metinler': {p['id']: p['body'] for p in changed}}])
    return (f"Düzelttim; “{card['etiket']}”:\n\n" + '\n\n'.join(f"**{p['platform']}**\n{p['body']}" for p in changed)
            + f"\n\nYayın zamanı: {_vakitler(changed)}. Onaylamadan çıkmaz.\n\n{platform_metni.SORU}")


def _onayla(db, act, card):
    posts = [p for p in card['posts'] if act['metinler'].get(p['id']) == p['body']]
    done = [p for p in posts if studio.publication_action(db, {'id': p['id'], 'action': 'approve', 'confirmed': True})]
    if not done:
        return f"“{card['etiket']}”: vakti geçti ya da metin değişti, takvime koyamadım. Yeni saatini söyle."
    import kart_sohbet as ks
    return f"“{card['etiket']}” paylaşımını {_vakitler(done)} için takvime koydum: {ks._liste(p['platform'] for p in done)}."
