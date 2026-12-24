"""Açık not 33 (ADR-036; sahip, 5 Aralık 2026: "cevap bekleyen her şey Onay'a da gelsin") · Model yokken söylenip sonradan
sorulan karar ("karar olarak ekleyeyim mi?") Bugün'de ve telefonda Onay'da da durur (0 token).

Soru tek kayıttır (``chat_actions``): sohbette cevaplanırsa buradan, buradan cevaplanırsa sohbetten kalkar. Sahip sohbette başka
bir şey konuşsa da burada bekler; cevapsız kalırsa yedi gün sonra düşer. ``meczup_ihtiyac.OTHER`` arayüzüdür.
"""
from __future__ import annotations

import workspace_tools as studio

NEED = 'late_decision'
_ACIK = ('asked', 'needs_work')


def _kayit(db, need):
    row = db.execute('SELECT * FROM chat_actions WHERE id=?', (need['generation'],)).fetchone()
    return dict(row) if row else None


def ac(db, turn, sorulan):
    """Soru sohbete düştü: aynı satır Bugün'e ve Onay'a da gelir."""
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    row = db.execute("SELECT * FROM chat_actions WHERE turn=? AND kind='decision' AND state IN ('asked','needs_work') ORDER BY created DESC LIMIT 1", (turn,)).fetchone()
    if not row:
        return
    need, now = studio.identifier(), studio.stamp()
    work = row['work'] if db.execute('SELECT 1 FROM works WHERE id=?', (row['work'],)).fetchone() else ''
    db.execute('INSERT INTO run_needs(id,kind,run,work,position,generation,room,agent,text,conversation,state,answer,created,updated) '
               "VALUES(?,?,?,?,-1,?,'','',?,'meczup','waiting','',?,?)", (need, NEED, need, work, row['id'], sorulan, now, now))


def satir(db, need, title):
    """Bugün ve telefon satırı."""
    row = _kayit(db, need) or {'state': 'asked', 'work': ''}
    open_place = row['state'] == 'needs_work'
    return {'kind': 'owner_need', 'id': need['id'], 'need_kind': NEED, 'work': need['work'], 'work_title': title, 'title': need['text'][:300], 'from': 'Meczup',
            'question': 'Meczup soruyor', 'created': need['created'], 'goal': 'Söylediğin karar', 'apply_label': 'Ekle',
            'needs_answer': open_place and not row['work'], 'optional_answer': open_place and bool(row['work'])}


# ------------------------------------------------------------------ meczup_ihtiyac.OTHER arayüzü

def live(db, need):
    import sohbet_eylem
    sohbet_eylem.initialize(db)
    row = need['state'] == 'waiting' and _kayit(db, need)
    return bool(row) and row['state'] in _ACIK


def _acik(database, need_id):
    with database() as db:
        need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, NEED)).fetchone()
        if not need or not live(db, dict(need)):
            raise ValueError('Bu soru artık cevap beklemiyor.')
        return dict(need), _kayit(db, dict(need))


def _tut(database, need_id, old, new):
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        return bool(db.execute('UPDATE run_needs SET state=? WHERE id=? AND state=?', (new, need_id, old)).rowcount)


def _bitir(database, need, state, text=''):
    import chain_voice
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        meczup_ihtiyac._finish(db, need, state, text)
        if text and chain_voice.post(db, 'karar-cevabi:' + need['id'], text, kind='donus'):  # "geri al" son söze denir
            turn = db.execute('SELECT id FROM meczup_conversation ORDER BY created DESC,rowid DESC LIMIT 1').fetchone()[0]
            db.execute('UPDATE chat_actions SET turn=? WHERE id=?', (turn, need['generation']))


def reply(database, need_id, text, *, via='sohbet', **_):
    """Bugün / telefon: "Ekle" (gerekiyorsa eserin adıyla). Sohbetteki cevabı ``sohbet_eylem.pending_reply`` karşılar."""
    if via == 'sohbet':
        return None
    import sohbet_eylem
    need, row = _acik(database, need_id)
    if not _tut(database, need_id, 'waiting', 'answering'):  # çift dokunuş, telefon ve tablet aynı anda: karar bir kez yazılır
        raise ValueError('Bu soru artık cevap beklemiyor.')
    try:
        said = sohbet_eylem.pending_reply(database, str(text or '').strip() or 'evet', 'meczup', satir=row['id'])
        with database() as db:
            done = _kayit(db, need)
    except BaseException:
        _tut(database, need_id, 'answering', 'waiting')
        raise
    if not said or done['state'] in _ACIK:
        _tut(database, need_id, 'answering', 'waiting')
        raise ValueError('Hangi esere, seriye ekleyeyim? Adını yaz ya da “her yerde” de.')
    _bitir(database, need, 'answered', said)
    return said


def decline(database, need_id, *, via='sohbet'):
    need, row = _acik(database, need_id)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute("UPDATE chat_actions SET state='dropped' WHERE id=?", (row['id'],))
    _bitir(database, need, 'declined')
    return 'Tamam, kaydetmedim.'
