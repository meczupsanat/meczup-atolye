"""ADR-067 (31 Aralık 2026) · Eserin adı sözle değişir (0 token).

"Bu eserin adını “Fener bekçileri” yap" eskiden yeni bir iş açıyor ya da yazıyı düzeltmeye kalkıyordu; adı değiştirmenin yolu sohbetteki
kutuydu. Kutu kalktı, söz çalışıyor; "geri al" eski ada döner (``sohbet_eylem``).

Yalnız **eserin** adı: kişisi ya da nesnesi söylenen ad ("kahramanın adı Ali olsun", "şarkının adını değiştir") metnin işidir, burada
okunmaz. Yeni ad yerine nasıl olacağı söylenirse ("daha kısa yap") yine okunmaz; onu model anlar.
"""
from __future__ import annotations

import json
import re

import meczup_routing
import workspace_tools as studio

HANGI = 'Hangi eserin adını değiştireyim?'
_KALIP = re.compile(
    r"^(?:(?:meczup|hocam|tamam|peki|lütfen)[\s,!.]+)*(?P<soz>[^,;:\n?]{0,120}?)\b(?:ad|ism)(?:ı|ını|i|ini)\s+(?:artık\s+|şöyle\s+)?"
    r"(?:değiştir(?:ip|elim)?\s*[:,]?\s*)?(?P<ad>.+?)"
    r"(?:\s+(?:olarak|diye|ile)\s+(?:değiştir|değişsin|düzelt|yaz|kaydet)\w*|\s+(?:yap|koy|olsun)(?:alım|ar mısın|sana|un)?)"
    r"(?:\s+(?:lütfen|artık))*[\s.!]*$", re.S)
_IKI_NOKTA = re.compile(r"^(?P<soz>[^,;:\n?]{0,120}?)\b(?:ad|ism)(?:ı|ını|i|ini)\s+(?:değiştir|yap|şu olsun)\s*:\s*(?P<ad>[^\n]+?)[\s.!]*$")
_TIRNAK = re.compile(r"^[“”\"'‘’«»](.+)[“”\"'‘’«»]$", re.S)
_TARIF = re.compile(r"(?:daha|biraz|çok|en|kısa\w*|uzun\w*|güzel\w*|başka\w*|farklı\w*|yeni\w*|ne|nasıl|hangi\w*|neden|niye|sen|böyle|şöyle|öyle|aynı\w*|"
                    r"türkçe\w*|ingilizce\w*|büyük|küçük|doğru\w*|yanlış\w*|bu|şu|o)\b")
_BASKA_IS = re.compile(r"[,;?\n]|\b(?:yap|koy|olsun|değiştir|paylaş|yaz|hazırla|sil)\b")
_BU = re.compile(r"(?:(?:bu|şu|o|son|az önceki|yeni)\s+)?(?:eserin|eserimin|işin|çalışmanın|projenin)|bunun|şunun|onun|")
_ESER = re.compile(r"\s*(?:adlı\s+|isimli\s+)?(?:eserinin|eserimin|eserin|işinin|işimin|işin|çalışmasının|çalışmamın|çalışmanın|projesinin|projenin)$")


def oku(message):
    """Söz ad değiştirme mi? → {'soz': eseri anlatan bölüm, 'ad': yeni ad} ya da None."""
    from sohbet_eylem import tr_lower
    raw = ' '.join(str(message or '').strip().split(' '))
    low = tr_lower(raw)
    match = _IKI_NOKTA.match(low) or _KALIP.match(low)
    if not match or len(raw) > 300:
        return None
    name = raw[slice(*match.span('ad'))].strip()
    quoted = _TIRNAK.match(name)
    if quoted:
        name = quoted.group(1).strip()
    elif _TARIF.match(tr_lower(name)) or _BASKA_IS.search(tr_lower(name)):
        return None
    name = ' '.join(name.split())
    return {'soz': raw[slice(*match.span('soz'))].strip(), 'ad': name} if 0 < len(name) <= 110 else None


def _bul(db, soz, work):
    """Hangi eser → (kimlik, soru). İkisi de boşsa söz bir eseri anlatmıyordur."""
    import anlama
    import meczup_intent
    from sohbet_eylem import tr_lower
    low = tr_lower(soz)
    if _BU.fullmatch(low):
        return (work, '') if work else ('', HANGI)
    works = meczup_intent.works_for(db)
    bare = _ESER.search(low)
    name = (soz[:bare.start()] if bare else re.sub(r"['’](?:n?[ıiuü]n)$", '', soz)).strip(' “”"\'‘’')
    same = [w['id'] for w in works if tr_lower(w['title']) == tr_lower(name)]
    if not same and not bare and not re.search(r"['’”\"]", soz):
        return '', ''  # "kahramanın adı": eserin değil, metnin içindekinin adı
    found = same or list(dict.fromkeys(i['work'] for i in anlama.adiyla(db, name, works, ad=True)['eserler']))
    if len(found) == 1:
        return found[0], ''
    titles = {w['id']: w['title'] for w in works}
    return '', (HANGI[:-1] + ': ' + ', '.join(f'“{titles[i]}” {anlama._mi(titles[i])}' for i in found[:4]) + '?') if found else (
        f'“{name}” diye bir eser bulamadım; h' + HANGI[1:])


def degistir(db, work, title):
    """→ (cevap, geri alma bilgisi)."""
    old = studio.work_row(db, work)['title']
    if old == title:
        return f'Adı zaten “{title}”.', None
    auto = bool(meczup_routing.auto_named(db, [work]))
    twin = db.execute('SELECT 1 FROM works WHERE title=? AND id!=?', (title, work)).fetchone()
    title = meczup_routing.rename_work(db, work, title)
    return (f'“{old}” eserinin adı artık “{title}”.' + (' Aynı adda bir eserin daha var.' if twin else ''),
            {'kind': 'work_name', 'work': work, 'eski': old, 'yeni': title, 'auto': auto})


def _planlanan(db, name=''):
    """Eseri henüz açılmamış (planlanan ya da modeli bekleyen) son iş: ad şimdiden söylenmişti, sahip onu da değiştirebilir."""
    import meczup_planner
    from sohbet_eylem import tr_lower
    meczup_planner.initialize(db)
    for row in db.execute("SELECT id,payload FROM meczup_plan_waits WHERE state='waiting' AND work='' ORDER BY created DESC,rowid DESC LIMIT 5"):
        data = json.loads(row['payload'])
        old = data.get('eser_adi') or meczup_routing.new_work_title(data.get('goal') or data.get('instruction') or '')
        if not name or tr_lower(old) == tr_lower(name):
            return {'id': row['id'], 'data': data, 'ad': old}
    return None


def _planlananin_adi(db, wait, title):
    db.execute('UPDATE meczup_plan_waits SET payload=? WHERE id=?', (json.dumps({**wait['data'], 'eser_adi': title}, ensure_ascii=False), wait['id']))
    return f"“{wait['ad']}” eserinin adı artık “{title}”.", {'kind': 'work_name', 'work': '', 'wait': wait['id'], 'eski': wait['ad'], 'yeni': title, 'auto': True}


def bekleyen_ad(db, wait_id):
    """Plan kurulurken sahibin verdiği ad; eser açılırken o an okunur."""
    import meczup_planner
    row = meczup_planner.get_wait(db, wait_id) if wait_id else None
    return str(json.loads(row['payload']).get('eser_adi') or '') if row else ''


def geri(db, undo):
    if undo.get('wait'):
        import meczup_planner
        wait = meczup_planner.get_wait(db, undo['wait'])
        if not wait:
            return False
        if wait['state'] == 'waiting':
            data = json.loads(wait['payload'])
            data.pop('eser_adi', None)
            db.execute('UPDATE meczup_plan_waits SET payload=? WHERE id=?', (json.dumps(data, ensure_ascii=False), wait['id']))
            return True
        chain = db.execute('SELECT work FROM hierarchy_chains WHERE run=?', (wait['run'],)).fetchone()
        if not chain:
            return False
        meczup_routing.mark_auto_named(db, chain['work'])
        undo = {**undo, 'work': chain['work']}
    row = db.execute('SELECT title FROM works WHERE id=?', (undo['work'],)).fetchone()
    if not row:
        return False
    if row['title'] != undo['yeni']:
        return f"Adı sonradan “{row['title']}” yapmıştın; ona dokunmadım."
    db.execute('UPDATE works SET title=? WHERE id=?', (undo['eski'], undo['work']))
    if undo.get('auto'):
        db.execute('UPDATE meczup_auto_named SET renamed=0 WHERE work=?', (undo['work'],))
    return True


def sohbet(db, message, work, kayit):
    """Sahibin sözü → Meczup'un cevabı; söz ad değiştirme değilse ''."""
    said = oku(message)
    if not said:
        return ''
    target, question = _bul(db, said['soz'], work)
    if question:
        from sohbet_eylem import tr_lower
        name = '' if _BU.fullmatch(tr_lower(said['soz'])) else _ESER.sub('', said['soz']).strip(' “”"')
        wait = _planlanan(db, name)
        if wait:
            reply, undo = _planlananin_adi(db, wait, said['ad'])
            kayit.append({'kind': 'work_name', 'work': '', 'content': said['ad'], 'state': 'done', 'undo': undo})
            return reply
        kayit.append({'kind': 'work_name', 'work': '', 'content': said['ad'], 'state': 'needs_work'})
        return question
    if not target:
        return ''
    reply, undo = degistir(db, target, said['ad'])
    if undo:
        kayit.append({'kind': 'work_name', 'work': target, 'content': said['ad'], 'state': 'done', 'undo': undo})
    return reply
