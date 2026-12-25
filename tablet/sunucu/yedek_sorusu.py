"""L9 (Ö3, Ö54): gece yedeğinin eksiğini Meczup sorar; sahip Ayarlar'a gönderilmez.

Sahip kararı (9 Aralık): kayıt ya da bağlantı gerektiren bir eksik varsa Meczup sorar, sahip doğal dille cevaplar;
komut ya da form ezberletilmez. Gece yedeği için iki eksik olabilir:

* **parola yok** (``backup_password``): Meczup sohbette, Bugün'de ve telefon Onay'da sorar. Parola sorunun altındaki
  gizli kutuya (iki kez) yazılır ve doğrudan cihaz kasasına gider; sohbete yazılmaz. Parola telefondan gönderilmez
  (yalnız tablette; telefonda kart bunu söyler). Sahip parolayı yine de sohbete yazarsa mesaj sohbet kaydına
  parola olarak düşmez (``redact``) ve parola olarak da kaydedilmez: gizli kutu istenir. A6: günlük söz
  ("teşekkürler") parola sayılmaz; emin olunamayan tek kelimede Meczup sorar.
* **Drive için Google bağlı değil ya da izni doldu** (``backup_google``): yedek o arada tablet içine alınır (L2);
  Meczup Google'ı bağlamayı sorar, sorunun altındaki "Google’ı bağla" izin ekranını açar (yalnız tablette).

"Sonra" (hayır) denirse üç gün sorulmaz. Eksik giderilince soru kendiliğinden kapanır.
``meczup_ihtiyac.OTHER`` arayüzü: ``live`` · ``explicit`` · ``reply`` · ``decline``.
"""
from __future__ import annotations

import hashlib
import re
import threading
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

PASSWORD = 'backup_password'
GOOGLE = 'backup_google'
KINDS = (PASSWORD, GOOGLE)
ASK_AGAIN_DAYS = 3
PASSWORD_TEXT = ('Gece yedeği için bir parola belirleyelim mi? Sorunun altındaki gizli kutuya iki kez yaz (yalnız '
                 'tablette); sohbete yazılmaz, cihaz kasasında durur. Kâğıda da not et: tablet kaybolursa yedeği '
                 'yalnız bu parola açar.')
GOOGLE_TEXT = ('Yedek şimdilik tablet içinde; Drive’a gitmesi için Google bağlantısı gerekiyor (bağlı değil ya da '
               'izni doldu). Bağlayalım mı? Sorunun altındaki “Google’ı bağla”ya dokun (tablette); izin ekranı açılır.')
_REDACT: set[str] = set()
_REDACT_LOCK = threading.Lock()
REDACTED = '•••••• (sohbete yazılan parola silindi; kaydedilmedi)'


def _digest(text):
    return hashlib.sha256(str(text or '').strip().encode()).hexdigest()


def redact(message):
    """Sohbet turu kaydedilirken: bu mesaj parola denemesiyse yerine ``REDACTED`` döner (bir kez), değilse None."""
    key = _digest(message)
    with _REDACT_LOCK:
        if key in _REDACT:
            _REDACT.discard(key)
            return REDACTED
    return None


def _latest(db, kind):
    row = db.execute('SELECT * FROM run_needs WHERE kind=? ORDER BY created DESC, rowid DESC LIMIT 1', (kind,)).fetchone()
    return dict(row) if row else None


def _ask(db, kind, text):
    import chain_voice
    need, now = studio.identifier(), studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,generation,room,agent,text,conversation,state,answer,"
               "created,updated) VALUES(?,?,?,'',-1,?,'','',?,'meczup','waiting','',?,?)",
               (need, kind, need, now[:10], text, now, now))
    notice = chain_voice.say(db, 'meczup', f'yedek:{kind}:{need}', text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    return need


def wanted(state, has_password, google_ready):
    """Hangi soru gerekli: {tür: metin}."""
    if not has_password:
        return {PASSWORD: PASSWORD_TEXT}
    if state.get('target') == 'drive' and not google_ready:
        return {GOOGLE: GOOGLE_TEXT}
    return {}


def sync(db, data_dir, google_ready, now=None):
    """Eksik varsa Meczup sorar (bir kez); giderilen eksiğin sorusu kapanır. Döner: açılan soru türleri."""
    import meczup_ihtiyac
    import nightly_backup
    meczup_ihtiyac.initialize(db)
    state = nightly_backup.settings(db)
    if google_ready and 'Drive izni' in str(state.get('last_error') or ''):
        google_ready = False  # hesap bağlı ama Drive izni yok ya da süresi doldu
    want = wanted(state, bool(nightly_backup.password(data_dir)), google_ready)
    now = now or datetime.now(timezone.utc)
    opened = []
    for kind in KINDS:
        old = _latest(db, kind)
        if kind not in want:
            if old and old['state'] == 'waiting':
                meczup_ihtiyac._finish(db, old, 'answered', 'giderildi')
            continue
        if old and old['state'] == 'waiting':
            continue
        if old and old['state'] == 'declined' and old['updated'] > (now - timedelta(days=ASK_AGAIN_DAYS)).isoformat():
            continue
        _ask(db, kind, want[kind])
        opened.append(kind)
    return opened


# ---------------------------------------------------------------- meczup_ihtiyac.OTHER arayüzü

def live(db, need):
    return need['state'] == 'waiting'


def explicit(text):
    """Parola sorusu açıkken sohbete yazılan ve gerçekten parola gibi olan söz (A6): soru son söz olmasa da yakalanır
    ki modele ve sohbet kaydına gitmesin. "teşekkürler" gibi günlük söz parola sayılmaz."""
    import anlama
    return anlama.parola_mi(text) is True


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute('SELECT * FROM run_needs WHERE id=?', (need_id,)).fetchone()
    if not need or need['kind'] not in KINDS or need['state'] != 'waiting':
        raise ValueError('Bu soru artık cevap beklemiyor.')
    return dict(need)


def reply(database, need_id, text, *, via='sohbet', **_):
    import meczup_ihtiyac
    low = meczup_ihtiyac.fold(text)
    with database() as db:
        need = _need(db, need_id)
    if low and meczup_ihtiyac._DENY.match(low):
        return decline(database, need_id, via=via)
    if need['kind'] == PASSWORD:
        raw = str(text or '').strip()
        import anlama
        password = anlama.parola_mi(raw)
        if via == 'sohbet' and password is not False and not meczup_ihtiyac._YES.match(low):
            with _REDACT_LOCK:
                _REDACT.add(_digest(raw))
            if password is None:  # sorunun hemen ardından gelen tek düz kelime: emin değil, sorar
                return ('Bu parola mıydı? Öyleyse sohbete yazma; sorunun altındaki gizli kutuya iki kez yaz (tablette). '
                        'Ne olur ne olmaz diye sohbetten sildim; parola değilse bir cümleyle yeniden söyle.')
            return ('Parolayı sohbete yazma; yazdığını sohbetten sildim ve kaydetmedim. Sorunun altındaki gizli '
                    'kutuya iki kez yaz (tablette).')
        if via == 'sohbet' and not (meczup_ihtiyac._YES.match(low) or re.search(r'parola|şifre|sifre', low)):
            return None  # başka bir söz (iş, soru): yutulmaz, sohbet olağan akar
        return 'Parolayı sorunun altındaki gizli kutuya iki kez yaz (tablette); sohbete yazılan parola kaydedilmez.'
    if via == 'sohbet' and not (low and meczup_ihtiyac._YES.match(low)):
        return None  # soru değil: sohbet olağan akar
    return 'Tamam; sorunun altındaki “Google’ı bağla”ya dokun (tablette), izin ekranı açılır.'


def decline(database, need_id, *, via='sohbet'):
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        meczup_ihtiyac._finish(db, need, 'declined')
    return f'Tamam; {ASK_AGAIN_DAYS} gün sonra yeniden sorarım. O zamana kadar ' + (
        'gece yedeği alınmaz.' if need['kind'] == PASSWORD else 'yedek tablet içinde kalır.')
