"""L5 · Bütçe aşımını Meczup sorar (Ö45; sahip: "10 $ gerekirse aşılır", "Meczup sorar").

Aylık ücretli model bütçesi dolunca ücretli çağrı durur (``model_usage.BudgetExceeded``) ve Meczup sohbette, Bugün'de ve
telefon Onay'da tek satırla sorar: "Bu ay için 5 $ daha açayım mı?". Sahip doğal dille cevaplar: "evet" önerilen tutarı,
"3 dolar" o tutarı açar; "hayır" bu ay yeniden sorulmaz. Aşım yalnız bu ay geçerlidir (``autonomy_policy.grant_overage``).
Form ya da komut yok. ``meczup_ihtiyac.OTHER`` arayüzü: ``live`` · ``explicit`` · ``reply`` · ``decline``.
"""
from __future__ import annotations

import re

import workspace_tools as studio

NEED = 'budget_overage'
_AMOUNT = re.compile(r'(\d+(?:[.,]\d{1,2})?)')
# Sohbette yalnız kısa tutar cevabı tutar sayılır ("5", "3 dolar", "evet 4 $ aç"); içinde sayı geçen başka bir iş
# ("Bölüm 3 için kapak yap") bütçe cevabı değildir, sohbet olağan akar.
_CHAT_AMOUNT = re.compile(r'^(?:(?:evet|olur|tamam|peki|aç|ac)[\s,]*)?\$?\s*\d+(?:[.,]\d{1,2})?\s*'
                          r'(?:\$|dolar|usd)?(?:\s*(?:daha|ek|fazla))?(?:\s*(?:aç|ac|açabilirsin|acabilirsin|olsun|ekle))?'
                          r'(?:\s*(?:lütfen|lutfen))?[\s.!]*$')


def _money(value):
    return f'{value:.2f}'.replace('.', ',').removesuffix(',00')


def suggestion(db):
    import autonomy_policy
    base = int(autonomy_policy.get_policy(db)['layer2_monthly_cap_micros'] or 0)
    return max(1, min(100, round(base / 2_000_000))) if base > 0 else 5


def ask(db, month=None):
    """Bütçe doldu: bu ay henüz sorulmadıysa Meczup sorar. Döner: soru metni ya da None (bu ay soruldu)."""
    import autonomy_policy
    import chain_voice
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    month = month or studio.stamp()[:7]
    old = db.execute('SELECT text,state FROM run_needs WHERE kind=? AND generation=? ORDER BY created DESC LIMIT 1',
                     (NEED, month)).fetchone()
    if old and old['state'] != 'answered':  # açık soru aynen kalır; "hayır" denen ay yeniden sorulmaz
        return old['text'] if old['state'] == 'waiting' else None
    status = autonomy_policy.budget_status(db, month)
    extra = suggestion(db)
    text = (f'Bu ayın model bütçesi ({_money(status["cap_usd"])} $) doldu; ücretli adımlar durdu. '
            f'Bu ay için {extra} $ daha açayım mı?')
    need, now = studio.identifier(), studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,generation,room,agent,text,conversation,state,answer,"
               "created,updated) VALUES(?,?,?,'',-1,?,'','',?,'meczup','waiting',?,?,?)",
               (need, NEED, need, month, text, str(extra), now, now))
    notice = chain_voice.say(db, 'meczup', f'butce:{need}', text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    return text


# ---------------------------------------------------------------- meczup_ihtiyac.OTHER arayüzü

def live(db, need):
    return need['state'] == 'waiting' and need['generation'] == studio.stamp()[:7]


def explicit(text):
    return False


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, NEED)).fetchone()
    if not need or need['state'] != 'waiting':
        raise ValueError('Bu soru artık cevap beklemiyor.')
    return dict(need)


def reply(database, need_id, text, *, via='sohbet', **_):
    import autonomy_policy
    import meczup_ihtiyac
    low = meczup_ihtiyac.fold(text)
    if low and meczup_ihtiyac._DENY.match(low):
        return decline(database, need_id, via=via)
    found = _AMOUNT.search(low or '')
    if found and via == 'sohbet' and not _CHAT_AMOUNT.match(low or ''):
        found = None  # sohbette sayı geçen başka bir mesaj tutar sayılmaz
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        if found:
            amount = float(found.group(1).replace(',', '.'))
        elif (low and meczup_ihtiyac._YES.match(low)) or (not low and via != 'sohbet'):
            amount = float(need['answer'] or suggestion(db))
        elif via == 'sohbet':
            return None  # soru değil: sohbet olağan akar
        else:
            return 'Ne kadar açayım? Bir tutar yaz ya da “evet” de.'
        before = autonomy_policy.budget_status(db, need['generation'])['overage_micros'] / 1_000_000
        status = autonomy_policy.grant_overage(db, before + amount, need['generation'])
        meczup_ihtiyac._finish(db, need, 'answered', _money(amount))
    return (f'Tamam, bu ay için {_money(amount)} $ açtım (bu ay toplam {_money(status["cap_usd"])} $); '
            'ay sonunda kendiliğinden düşer.')


def decline(database, need_id, *, via='sohbet'):
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        meczup_ihtiyac._finish(db, need, 'declined')
    return 'Tamam; bu ay ücretli adım yok, odalar ve sohbet ücretsiz kotayla sürer.'
