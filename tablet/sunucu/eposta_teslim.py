"""GEL-026-D1 (b): E-postayla giden teslim (0 token; GEL-026 §4 D1-3 bülten, D1-4 teklif; S30-1 Gmail).

Sahip "her pazartesi finans bülteni hazırla, listeme gönder" ya da "şu firmaya iş birliği teklifi yaz, mail at" der;
süreci Meczup kurar. Bu modül teslimin e-posta olarak gitmesini tamamlar, form ve komut olmadan:

* **İstem** — işte e-posta isteniyorsa (bülten, e-posta, mail, abone, teklif) son aşamaya ya da İş Birlikleri
  odasına kural: teslim e-postanın kendisidir; sona ``E-POSTA KONU: …`` ve biliyorsa ``E-POSTA KİME: …`` (adres
  uydurma yasak).
* **Sonuç** — satırlar sahibe giden metinden ayrılır; e-posta kaydedilir (``eposta_teslimleri``), sonucun altına
  tek satır ("E-posta hazır: “konu” → 3 alıcı. Onaylarsan gönderirim.").
* **Alıcı** — satırda adres yoksa eserin listesi (``eposta_listeleri``; bir önceki sayının alıcıları) kullanılır;
  o da yoksa Meczup aynı sohbete bir kez sorar (``run_needs`` ``mail_recipients``: sohbet + Bugün + telefon Onay).
  Sahibin yazdığı adresler e-postaya ve eserin listesine geçer; bülten sonraki sayılarda yeniden sormaz.
* **Gönderim** — S2: yalnız sahibin açık onayıyla. Sonuca "paylaş / gönder" demek onaydır (``send``): her alıcıya
  ayrı taslak (adresler birbirine görünmez) Gmail'de açılır ve gönderilir. "Teşekkürler" e-postayı göndermez."""
import json
import re

import workspace_tools as studio

WORDS = ('bülten', 'bulten', 'e-posta', 'eposta', 'e posta', 'mail', 'abone', 'teklif')
MAX_TO = 50
KIND = 'mail_recipients'
RULE = ("Bu işin teslimi e-postayla gidecek; teslimin e-postanın KENDİSİ olsun (selamlama, metin, imza: Meczup "
        "Sanat). Teslimin sonuna ayrı satırla 'E-POSTA KONU: <kısa konu>' yaz. Alıcının adresi talimatta ya da "
        "kaynaklarda açıkça yazıyorsa 'E-POSTA KİME: <adres(ler), virgülle>' de yaz; adres UYDURMA, bilmiyorsan "
        "KİME satırı yazma (Meczup sahibe sorar). Sahibe ayrıca 'göndereyim mi' diye sorma.")

_ADDR = re.compile(r'[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,190}\.[A-Za-z]{2,24}')
_LINE = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*E[\s-]?POSTA\s*(?P<key>KONU\w*|KİME|KIME|ALICI\w*)\s*(?:\*\*)?\s*[:：]'
                   r'\s*(?:\*\*)?\s*(?P<value>.+?)\s*(?:\*\*)?\s*$', re.IGNORECASE)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _fold(text):
    return ' '.join(str(text or '').casefold().replace('i̇', 'i').translate(
        str.maketrans('çğıöşüâîû', 'cgiosuaiu')).split())


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS eposta_teslimleri(
        run TEXT NOT NULL, round INTEGER NOT NULL, work TEXT NOT NULL, room TEXT NOT NULL, subject TEXT NOT NULL,
        body TEXT NOT NULL, recipients TEXT NOT NULL, state TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(run, round));
      CREATE TABLE IF NOT EXISTS eposta_listeleri(work TEXT PRIMARY KEY, recipients TEXT NOT NULL, updated TEXT NOT NULL);
    """)


def wants_mail(goal):
    low = _fold(goal)
    return any(re.search(r'(?<!\w)' + re.escape(_fold(w)), low) for w in WORDS)


def prompt_part(goal, room, last):
    """Kural yalnız e-posta istenen işte; İş Birlikleri odasına ya da (oda yoksa) son aşamaya."""
    if not wants_mail(goal) or not (room == 'mail' or last):
        return {}
    return {'eposta_teslimi': RULE}


def addresses(text):
    out = []
    for addr in _ADDR.findall(str(text or '')):
        addr = addr.strip('.').lower()
        if addr not in out:
            out.append(addr)
    return out[:MAX_TO]


def split(text):
    """Teslimden E-POSTA satırları → (satırsız metin, {'konu': str, 'kime': [adres]})."""
    found, keep = {}, []
    for line in str(text or '').split('\n'):
        hit = _LINE.match(line)
        if hit:
            key = 'konu' if _fold(hit.group('key')).startswith('konu') else 'kime'
            value = ' '.join(hit.group('value').split()).strip(' *"“”')
            if key == 'konu':
                found.setdefault('konu', value[:200])
            else:
                found['kime'] = [*found.get('kime', []), *[a for a in addresses(value) if a not in found.get('kime', [])]]
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def strip(text):
    return split(text)[0]


def work_list(db, work):
    if not _has(db, 'eposta_listeleri'):
        return []
    row = db.execute('SELECT recipients FROM eposta_listeleri WHERE work=?', (work,)).fetchone()
    return json.loads(row[0]) if row else []


def remember_list(db, work, recipients):
    initialize(db)
    db.execute('INSERT INTO eposta_listeleri VALUES(?,?,?) ON CONFLICT(work) DO UPDATE SET recipients=excluded.recipients,'
               'updated=excluded.updated', (work, json.dumps(recipients[:MAX_TO]), studio.stamp()))


def _who(recipients):
    shown = ', '.join(recipients[:3]) + (f' (+{len(recipients) - 3})' if len(recipients) > 3 else '')
    return f'{len(recipients)} alıcı' + (f' ({shown})' if recipients else '')


def save(db, run, round_no, work, goal, texts):
    """Sonuç toplanırken: ``texts`` = [(oda, ham teslim)] sırayla. Konu satırı yazan son aşama e-postadır.
    Döner: sonucun altına tek satır ya da ''."""
    if not wants_mail(goal):
        return ''
    chosen = None
    for room, text in texts:
        body, fields = split(text)
        if fields.get('konu') and body:
            chosen = (room, body, fields)
    if not chosen:
        return ''
    initialize(db)
    room, body, fields = chosen
    recipients = fields.get('kime') or work_list(db, work)
    state = 'hazir' if recipients else 'alici_bekliyor'
    now = studio.stamp()
    old = db.execute('SELECT state FROM eposta_teslimleri WHERE run=? AND round=?', (run, int(round_no or 1))).fetchone()
    if old and old['state'] == 'gonderildi':
        return ''
    db.execute('INSERT OR REPLACE INTO eposta_teslimleri VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (run, int(round_no or 1), work, room, fields['konu'], body[:20000], json.dumps(recipients), state, '',
                now, now))
    if recipients:
        return f"E-posta hazır: “{fields['konu']}” → {_who(recipients)}. Onaylarsan gönderirim."
    return f"E-posta hazır: “{fields['konu']}”."


def delivery(db, run, round_no):
    if not _has(db, 'eposta_teslimleri'):
        return None
    row = db.execute('SELECT * FROM eposta_teslimleri WHERE run=? AND round=?', (run, int(round_no or 1))).fetchone()
    return dict(row) if row else None


# ------------------------------------------------------------------ alıcı sorusu

def _key(run, round_no):
    return f'eposta-alici:{run}:{int(round_no or 1)}'


def ask(db, run, round_no):
    """Alıcısı olmayan e-posta: Meczup aynı sohbete bir kez sorar (Bugün / telefon Onay'a da düşer)."""
    import chain_keeper
    import chain_voice
    import meczup_ihtiyac
    item = delivery(db, run, round_no)
    if not item or item['state'] != 'alici_bekliyor':
        return False
    meczup_ihtiyac.initialize(db)
    round_no = int(round_no or 1)
    if db.execute('SELECT 1 FROM run_needs WHERE kind=? AND run=? AND position=?', (KIND, run, round_no)).fetchone():
        return False
    conversation = chain_keeper.conversation_of(db, run) or 'meczup'
    text = f"“{item['subject']}” kimlere gitsin? Adresleri yazman yeter."
    need, now = studio.identifier(), studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,room,agent,text,conversation,state,created,updated) "
               "VALUES(?,?,?,?,?,?,'',?,?,'waiting',?,?)",
               (need, KIND, run, item['work'], round_no, item['room'] or 'mail', text, conversation, now, now))
    notice = chain_voice.say(db, conversation, _key(run, round_no), text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    return bool(notice)


def live(db, need):
    item = delivery(db, need['run'], need['position'])
    return bool(need['state'] == 'waiting' and item and item['state'] == 'alici_bekliyor')


def explicit(text):
    """Soru son söz değilken de bu kayda cevap: mesajda e-posta adresi var."""
    return bool(addresses(text))


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, KIND)).fetchone()
    if not need or not live(db, dict(need)):
        raise ValueError('Bu e-posta artık alıcı beklemiyor.')
    return dict(need)


def reply(database, need_id, text, *, via='sohbet', **_):
    """Sahibin cevabı (sohbet, Bugün, telefon): adresler e-postaya ve eserin listesine geçer."""
    import meczup_ihtiyac
    found = addresses(text)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        if not found:  # sohbette: sonuca cevap ("teşekkürler", "düzelt") olağan akar; "gerek yok" decline yolu
            return None if via == 'sohbet' else 'Adres bulamadım; e-posta adreslerini yazman yeter.'
        db.execute("UPDATE eposta_teslimleri SET recipients=?,state='hazir',updated=? WHERE run=? AND round=?",
                   (json.dumps(found), studio.stamp(), need['run'], need['position']))
        remember_list(db, need['work'], found)
        meczup_ihtiyac._finish(db, need, 'answered', ', '.join(found)[:1500])
    return f'Tamam, {_who(found)}. Onaylarsan gönderirim.'


def decline(database, need_id, *, via='sohbet'):
    """"Gerek yok": e-posta gönderilmez; sonuç (yazı) olduğu gibi kalır."""
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        db.execute("UPDATE eposta_teslimleri SET state='iptal',updated=? WHERE run=? AND round=?",
                   (studio.stamp(), need['run'], need['position']))
        meczup_ihtiyac._finish(db, need, 'declined', via)
    return 'Tamam, e-postayı göndermiyorum; yazı eserde.'


# ------------------------------------------------------------------ gönderim

def send(database, folder, run, round_no, *, call=None):
    """"Paylaş / gönder" (S2 açık onay): her alıcıya ayrı Gmail taslağı açılır ve gönderilir. Döner: tek cümle
    (önünde boşluk) ya da '' (bu sonucun e-postası yok)."""
    import dis_servisler
    with database() as db:
        item = delivery(db, run, round_no)
    if not item or item['state'] in ('gonderildi', 'iptal'):
        return ''
    recipients = json.loads(item['recipients'] or '[]')
    if not recipients:
        return ' E-posta için alıcıları bekliyorum; yazınca gönderirim.'
    done = json.loads(item['note']) if item['note'].startswith('[') else []
    error = ''
    for addr in recipients:
        if addr in done:
            continue
        try:
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                ident = dis_servisler.gmail_prepare(db, {'to': addr, 'subject': item['subject'], 'body': item['body'],
                                                         'room': item['room'] or 'mail', 'work': item['work']})
            out = dis_servisler.gmail_push(database, folder, ident, call=call, quiet=True)
            if out['state'] != 'taslak':
                error = out['note']
                break
            dis_servisler.gmail_send(database, folder, ident, confirmed=True, call=call)
            done.append(addr)
        except Exception as exc:  # bağlantı/izin/ağ: kalanlar sonraki onayda gider (gidenler yeniden gitmez)
            error = str(exc)
            break
    state = 'gonderildi' if len(done) == len(recipients) else 'hazir'
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('UPDATE eposta_teslimleri SET state=?,note=?,updated=? WHERE run=? AND round=?',
                   (state, json.dumps(done), studio.stamp(), run, int(round_no or 1)))
    if state == 'gonderildi':
        return f' E-postayı gönderdim: {_who(recipients)}.'
    sent = f'{len(done)} alıcıya gitti; ' if done else ''
    return f' E-posta gitmedi ({sent}neden: {" ".join(error.split())[:160]}).'
