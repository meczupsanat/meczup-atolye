"""M29 · Ödeme ve tahsilat vadesi form doldurmadan kaydedilir (sahip, 9 Aralık 13:35).

Eskiden vade kaydı (``work_payments``) yalnız eser muhasebesindeki kapalı "Elle seçenekler · Yeni ödeme veya tahsilat"
formuyla giriliyordu. Şimdi (0 token, yalnız kayıt; para hareketi yok):

* **Ajanlar kendileri açar.** İş Birlikleri (``mail``) ve Pazarlama odası ajanları bir anlaşmayı, teklifi ya da
  faturayı işlerken tutar + vade + karşı taraf çıkarsa teslimin sonuna gizli bir satır koyar (``RULE``, taslak
  isteminde). Teslim alınırken (``company_ops.delivery_action``) satır nottan silinir, kayıt açılır (teslim dosyası
  eserde yerelse belge olarak bağlanır), Meczup sohbetine tek satır düşer; sahip hemen ardından "geri al" derse silinir.
  Aynı kayıt (eser, yön, karşı taraf, tutar, vade) sürüm yenilense de ikinci kez açılmaz.
* **Sahip sohbette söyler.** "X markası 20 Aralık'ta 5.000 TL ödeyecek" → Meczup'un zaten yapılan sohbet çağrısı gizli
  satır yazar (d2 türü ``ödeme``); yön cümleden; tutar ya da tarih eksikse tek satır sorar; "geri al" siler; "X
  ödedi" kaydı kapatır.
* **Hatırlatır.** Raporlama işçisi açık vadeleri günde bakar: 3 gün kala ve vade geçince Meczup sohbetine birer kez
  tek satır.
Form kapalı "Elle seçenekler" altında kalır.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import workspace_tools as studio

ROOMS = ('mail', 'marketing')
SOON_DAYS = 3
TAG = re.compile(r'[⟦\[]{1,2}\s*vade\s*\|([^⟧\]\n]{0,600})[⟧\]]{1,2}', re.I)
RULE = ('Vade kaydı: Bu iş bir anlaşma, teklif ya da fatura içeriyor ve tutar, vade tarihi ve karşı taraf belliyse '
        'taslağın en sonuna her biri için ayrı satır ekle: ⟦vade|Tahsilat ya da Ödeme|karşı taraf|tutar para birimi|'
        'YYYY-AA-GG|kısa başlık⟧ (Tahsilat: bize ödenecek; Ödeme: bizim ödeyeceğimiz). Biri belli değilse satır '
        'ekleme. Satırı açıklama; Atölye kaydı kendisi açar.')
MONTHS = {'ocak': 1, 'şubat': 2, 'subat': 2, 'mart': 3, 'nisan': 4, 'mayıs': 5, 'mayis': 5, 'haziran': 6,
          'temmuz': 7, 'ağustos': 8, 'agustos': 8, 'eylül': 9, 'eylul': 9, 'ekim': 10, 'kasım': 11, 'kasim': 11,
          'aralık': 12, 'aralik': 12}
CURRENCY = {'tl': 'TRY', 'lira': 'TRY', '₺': 'TRY', 'try': 'TRY', 'usd': 'USD', 'dolar': 'USD', '$': 'USD',
            'eur': 'EUR', 'euro': 'EUR', 'avro': 'EUR', '€': 'EUR'}
_AMOUNT = re.compile(r'(?<![\d.,])(\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?|\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?|\d+(?:[.,]\d{1,2})?)'
                     r'\s*(tl|lira|₺|try|usd|dolar|\$|eur|euro|avro|€)?(?![\w])', re.I)
_ISO = re.compile(r'\b(20\d\d)-(\d\d)-(\d\d)\b')
_DOTTED = re.compile(r'\b(\d{1,2})[./](\d{1,2})[./](20\d\d)\b')
_NAMED = re.compile(r'\b(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\w*(?:\s+(20\d\d))?', re.I)
_IN = re.compile(r'tahsil|bize|alaca|ödeyecek(?!im)|odeyecek(?!im)|ödeyecekler|gönderecek|yatıracak|kazan|gelir|sponsor', re.I)
_OUT = re.compile(r'ödeyece[ğg]im|ödeyeceğiz|odeyecegim|ödeme yapaca|borç|borc|ödememiz|ödeyeceğim|vereceğim|gider', re.I)
_SETTLED = re.compile(r'^\s*(ödendi|odendi|tahsil edildi|kapandı|kapandi|ödedi|odedi|ödedim|odedim)\b', re.I)


def _lower(text):
    return str(text or '').replace('I', 'ı').replace('İ', 'i').lower()


def _istanbul():
    try:
        return ZoneInfo('Europe/Istanbul')
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=3))


def today(now=None):
    return (now or datetime.now(timezone.utc)).astimezone(_istanbul()).date()


def _amount(text):
    """"5.000 TL" → (500000 kuruş, 'TRY'|None). Tarih parçaları sayılmaz."""
    cleaned = _ISO.sub(' ', _DOTTED.sub(' ', _NAMED.sub(' ', str(text or ''))))
    best = None
    for m in _AMOUNT.finditer(cleaned):
        raw, unit = m.group(1), (m.group(2) or '').lower()
        if re.fullmatch(r'\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?', raw):
            value = raw.replace('.', '').replace(',', '.')
        elif re.fullmatch(r'\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?', raw):
            value = raw.replace(',', '')
        else:
            value = raw.replace(',', '.')
        try:
            cents = round(float(value) * 100)
        except ValueError:
            continue
        if cents <= 0:
            continue
        if unit:
            return cents, CURRENCY[unit]
        best = best or (cents, None)
    return best


def _date(text, now=None):
    text = str(text or '')
    m = _ISO.search(text)
    try:
        if m:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = _DOTTED.search(text)
        if m:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        m = _NAMED.search(_lower(text))
        if m:
            base = today(now)
            month = MONTHS[next(k for k in MONTHS if m.group(2).startswith(k))]
            found = date(int(m.group(3)) if m.group(3) else base.year, month, int(m.group(1)))
            if not m.group(3) and found < base - timedelta(days=30):
                found = found.replace(year=found.year + 1)  # "20 Ocak" Aralık'ta söylenirse gelecek yıl
            return found
    except ValueError:
        return None
    return None


def parse(content, now=None):
    """Gizli satırın içeriği ya da sahibin cümlesi → alanlar. Eksik alan None kalır.

    Biçim: "Tahsilat|Ödeme; karşı taraf; tutar para birimi; YYYY-AA-GG; başlık" (alanlar ``;`` ya da ``|`` ile);
    biçim tutmazsa cümleden çıkarılır."""
    text = str(content or '').strip()
    parts = [p.strip() for p in re.split(r'\s*[;|]\s*', text)]
    low = _lower(text)
    kind = None
    positional = False
    if parts and _lower(parts[0]) in ('tahsilat', 'ödeme', 'odeme'):
        kind = 'Tahsilat' if _lower(parts[0]) == 'tahsilat' else 'Ödeme'
        parts = parts[1:]
        positional = len(parts) >= 3  # karşı taraf; tutar; tarih[; başlık] — boş alan boş kalır
    elif _OUT.search(low):
        kind = 'Ödeme'
    elif _IN.search(low):
        kind = 'Tahsilat'
    money = _amount(text)
    due = _date(text, now)
    counterparty = ''
    title = ''
    if positional:
        counterparty = parts[0] if not _amount(parts[0]) and not _date(parts[0], now) else ''
        title = parts[3] if len(parts) > 3 else ''
    else:
        for m in re.finditer(r'([A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ.&-]*(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşüÇĞİÖŞÜ.&-]*){0,3})'
                             r'(?:\s+(?:markası|firması|şirketi|ajansı|stüdyosu|yayınevi|dergisi))?', text):
            word = _lower(m.group(1).split()[0])
            if word in CURRENCY or word in ('tahsilat', 'ödeme', 'odeme') or any(word.startswith(k) for k in MONTHS):
                continue
            counterparty = m.group(0).strip()
            break
    counterparty = re.sub(r"['’](?:a|e|ya|ye|ın|in|un|ün|dan|den|tan|ten)$", '', counterparty)[:150]
    return {'kind': kind, 'counterparty': counterparty, 'title': title[:150],
            'amount': money[0] if money else None, 'currency': (money[1] if money else None) or 'TRY',
            'due': due.isoformat() if due else None}


def _money_text(cents, currency):
    text = f'{cents / 100:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return (text[:-3] if text.endswith(',00') else text) + ' ' + currency


def _date_text(iso):
    value = date.fromisoformat(iso)
    names = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']
    return f'{value.day} {names[value.month - 1]} {value.year}'


def _describe(fields):
    who = fields['counterparty'] or 'karşı taraf'
    money = _money_text(fields['amount'], fields['currency'])
    if fields['kind'] == 'Tahsilat':
        return f'{who} tarafından {_date_text(fields["due"])} vadeli {money} tahsilat'
    return f'{who} için {_date_text(fields["due"])} vadeli {money} ödeme'


def create(db, work, fields, *, document=None):
    """Kaydı açar (aynısı varsa yenisini açmaz). Döner: (kimlik, yeni mi)."""
    import work_reporting
    same = db.execute('SELECT id FROM work_payments WHERE work=? AND kind=? AND counterparty=? AND amount=? AND due=? '
                      'AND currency=? AND cancelled IS NULL', (work, fields['kind'], fields['counterparty'],
                                                               fields['amount'], fields['due'], fields['currency'])
                      ).fetchone()
    if same:
        return same['id'], False
    title = fields['title'] or f'{fields["counterparty"] or "Karşı taraf"} · {fields["kind"].lower()}'
    work_reporting.payment_action(db, {
        'work': work, 'action': 'create', 'kind': fields['kind'], 'title': title[:150],
        'counterparty': fields['counterparty'], 'currency': fields['currency'],
        'amount': f"{fields['amount'] / 100:.2f}", 'due': fields['due'], 'document': document or ''})
    row = db.execute('SELECT id FROM work_payments WHERE work=? ORDER BY created DESC, rowid DESC LIMIT 1',
                     (work,)).fetchone()
    return row['id'], True


def _settle(db, work, content):
    low = _lower(content)
    rows = [dict(r) for r in db.execute('SELECT * FROM work_payments WHERE work=? AND settled IS NULL AND cancelled IS NULL '
                                        'ORDER BY due', (work,))]
    named = [r for r in rows if r['counterparty'] and _lower(r['counterparty']).split()[0] in low]
    pick = named if named else rows if len(rows) == 1 else []
    if len(pick) != 1:
        if not rows:
            return 'Bu eserde açık bir ödeme ya da tahsilat kaydı yok.', None
        names = '; '.join(f'{r["counterparty"] or r["title"]} ({_date_text(r["due"])})' for r in rows[:5])
        return f'Hangisi kapandı: {names}?', None
    row = pick[0]
    db.execute('UPDATE work_payments SET settled=? WHERE id=?', (studio.stamp(), row['id']))
    label = 'tahsilatı' if row['kind'] == 'Tahsilat' else 'ödemesi'
    return (f'{row["counterparty"] or row["title"]} {label} kapandı olarak işaretlendi.',
            {'kind': 'payment_settle', 'id': row['id']})


def from_chat(db, work, content, now=None):
    """d2 türü ``ödeme`` → (cevap, geri alma). Eksik alanda tek satır soru, kayıt açılmaz."""
    if _SETTLED.match(str(content or '')):
        return _settle(db, work, content)
    fields = parse(content, now)
    if fields['amount'] is None and fields['due'] is None:
        return 'Tutarı ve vade tarihini yazar mısın?', None
    if fields['amount'] is None:
        return 'Tutar ne kadar?', None
    if fields['due'] is None:
        return 'Vade hangi gün?', None
    if fields['kind'] is None:
        return 'Bu bize yapılacak bir tahsilat mı, yoksa bizim yapacağımız bir ödeme mi?', None
    identity, new = create(db, work, fields)
    title = studio.work_row(db, work)['title']
    if not new:
        return f'{title} için bu kayıt zaten var: {_describe(fields)}.', None
    return (f'{title} için {_describe(fields)} kaydettim; vade yaklaşınca hatırlatırım.',
            {'kind': 'payment', 'id': identity})


def strip(note):
    """Teslim notundaki gizli vade satırları → (temiz not, [içerik])."""
    found = []

    def take(match):
        found.append(match.group(1).strip())
        return ''

    clean = TAG.sub(take, str(note or ''))
    clean = re.sub(r'[ \t]+\n', '\n', clean)
    return re.sub(r'\n{3,}', '\n\n', clean).strip(), found


def _asset_text(root, asset):
    if not root or not asset:
        return ''
    path = root / asset
    try:
        if path.is_file() and path.stat().st_size <= 256 * 1024:
            return path.read_text(encoding='utf-8', errors='ignore')
    except OSError:
        return ''
    return ''


def from_delivery(db, job, note, *, root=None, asset=None, now=None):
    """Ajan teslimi: gizli vade satırlarını kayda çevirir, nottan siler. Döner: temiz not."""
    clean, items = strip(note)
    if job['room'] not in ROOMS:
        return clean if items else note
    _, in_file = strip(_asset_text(root, asset))
    wanted = []
    for content in [*items, *in_file][:5]:
        fields = parse(content, now)
        if None in (fields['kind'], fields['amount'], fields['due']) or not fields['counterparty']:
            continue  # biri belli değil: kayıt açılmaz (ajan kuralı da böyle)
        wanted.append(fields)
    if not wanted:
        return clean
    opened, changed = _record(db, job, wanted, asset)
    if opened:
        _announce(db, job, opened)
    if changed:
        _announce_change(db, job, changed)
    return clean


_ALAN = ('kind', 'counterparty', 'amount', 'due', 'currency')


def _record(db, job, wanted, asset):
    """B13: aynı işin düzeltilmiş teslimi eski kaydı günceller, ikincisini açmaz. Sahibin sildiği, kapattığı ya da
    iptal ettiği kayda dokunulmaz ve yerine yenisi açılmaz. Döner: ([yeni açılan], [güncellenen])."""
    db.execute('CREATE TABLE IF NOT EXISTS vade_teslim(job TEXT NOT NULL, sira INTEGER NOT NULL, payment TEXT NOT NULL, '
               'alanlar TEXT NOT NULL, PRIMARY KEY(job, sira))')
    held = [dict(r) for r in db.execute('SELECT * FROM vade_teslim WHERE job=? ORDER BY sira', (job['id'],))]
    left, opened, changed = [], [], []

    def key(fields):
        return json.dumps([fields[k] for k in _ALAN], ensure_ascii=False)

    for fields in wanted:  # değişmeyenler
        same = next((h for h in held if h['alanlar'] == key(fields)), None)
        if same:
            held.remove(same)
        else:
            left.append(fields)
    for fields in left:
        old = held.pop(0) if held else None
        before = db.execute('SELECT * FROM work_payments WHERE id=?', (old['payment'],)).fetchone() if old else None
        if not old:
            identity, new = create(db, job['work'], fields, document=asset)
            place = db.execute('SELECT COALESCE(MAX(sira),0)+1 FROM vade_teslim WHERE job=?', (job['id'],)).fetchone()[0]
            db.execute('INSERT INTO vade_teslim VALUES(?,?,?,?)', (job['id'], place, identity, key(fields)))
            if new:
                opened.append((identity, fields))
            continue
        done = db.execute('UPDATE work_payments SET kind=?,counterparty=?,amount=?,due=?,currency=?,document=? WHERE id=? '
                          'AND settled IS NULL AND cancelled IS NULL',
                          (*(fields[k] for k in _ALAN), asset, old['payment'])).rowcount
        db.execute('UPDATE vade_teslim SET alanlar=? WHERE job=? AND sira=?', (key(fields), job['id'], old['sira']))
        if done:
            changed.append((old['payment'], fields, {k: before[k] for k in _ALAN}))
    for old in held:  # düzeltilmiş teslimde artık yok
        db.execute('UPDATE work_payments SET cancelled=? WHERE id=? AND settled IS NULL AND cancelled IS NULL',
                   (studio.stamp(), old['payment']))
        db.execute('DELETE FROM vade_teslim WHERE job=? AND sira=?', (job['id'], old['sira']))
    return opened, changed


def _announce_change(db, job, changed):
    import chain_voice
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meczup_conversation'").fetchone():
        return
    import sohbet_eylem
    title = studio.work_row(db, job['work'])['title']
    if not chain_voice.post(db, 'vade-degisti:' + ','.join(i + _describe(f) for i, f, _ in changed), f'{title}: vade '
                            'kaydını düzeltmene göre yeniledim: ' + '; '.join(_describe(f) for _, f, _ in changed) + '.'):
        return
    sohbet_eylem.remember(db, 'meczup', sohbet_eylem._latest_turn(db, 'meczup'), [
        {'kind': 'payment', 'work': job['work'], 'content': _describe(old), 'state': 'done',
         'undo': {'kind': 'payment_fields', 'id': identity, 'fields': old}} for identity, _, old in changed])


def restore_fields(db, identity, fields):
    """"Geri al": düzeltmeyle yenilenen kayıt önceki tutarına ve gününe döner."""
    return bool(db.execute('UPDATE work_payments SET ' + ','.join(k + '=?' for k in _ALAN) + ' WHERE id=?',
                           (*(fields[k] for k in _ALAN), identity)).rowcount)


def job_removed(db, jobs):
    """İş silindi: onun açtığı, kapanmamış vade kayıtları iptal olur. Döner: iptal edilenler (geri alınabilsin diye)."""
    if not jobs or not db.execute("SELECT 1 FROM sqlite_master WHERE name='vade_teslim'").fetchone():
        return []
    marks = ','.join('?' * len(jobs))
    ids = [r[0] for r in db.execute('SELECT p.id FROM vade_teslim v JOIN work_payments p ON p.id=v.payment '
                                    f'WHERE v.job IN ({marks}) AND p.settled IS NULL AND p.cancelled IS NULL', jobs)]
    db.executemany('UPDATE work_payments SET cancelled=? WHERE id=?', [(studio.stamp(), i) for i in ids])
    return ids


def _announce(db, job, opened):
    import chain_voice
    import sohbet_eylem
    room = {'mail': 'İş Birlikleri', 'marketing': 'Pazarlama'}[job['room']]
    title = studio.work_row(db, job['work'])['title']
    what = '; '.join(_describe(f) for _, f in opened)
    key = 'vade-acildi:' + ','.join(i for i, _ in opened)
    line = f'{room} ({job["agent"]}) · {title}: {what} kaydını açtı; vade yaklaşınca hatırlatırım.'
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meczup_conversation'").fetchone():
        return
    chain_voice.post(db, key, line)
    turn = sohbet_eylem._latest_turn(db, 'meczup')
    sohbet_eylem.remember(db, 'meczup', turn, [  # sahip hemen ardından "geri al" derse silinir
        {'kind': 'payment', 'work': job['work'], 'content': _describe(f), 'state': 'done',
         'undo': {'kind': 'payment', 'id': identity}} for identity, f in opened])


def reminders(db, now=None):
    """Açık vadeler: 3 gün kala ve vade geçince birer kez tek satır. Döner: söylenen satır sayısı."""
    import chain_voice
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='work_payments'").fetchone():
        return 0
    day = today(now)
    soon = (day + timedelta(days=SOON_DAYS)).isoformat()
    said = 0
    for row in db.execute('SELECT p.*, w.title AS work_title FROM work_payments p JOIN works w ON w.id=p.work '
                          'WHERE p.settled IS NULL AND p.cancelled IS NULL AND p.due<=? ORDER BY p.due', (soon,)):
        row = dict(row)
        due = date.fromisoformat(row['due'])
        fields = {'kind': row['kind'], 'counterparty': row['counterparty'], 'amount': row['amount'],
                  'currency': row['currency'], 'due': row['due']}
        if due < day:
            gap = (day - due).days
            line = f'{row["work_title"]}: {_describe(fields)} vadesi {gap} gün önce geçti; kapanmış görünmüyor.'
            key = 'vade-gecti:' + row['id']
        else:
            left = (due - day).days
            when = 'bugün' if left == 0 else 'yarın' if left == 1 else f'{left} gün sonra'
            line = f'{row["work_title"]}: {_describe(fields)} vadesi {when}.'
            key = 'vade-yakin:' + row['id']
        if chain_voice.post(db, key, line):
            said += 1
    return said


def cycle(database, stop=None, now=None):
    """Raporlama işçisi turu."""
    if stop is not None and stop.is_set():
        return 0
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        return reminders(db, now)
