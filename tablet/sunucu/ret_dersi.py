"""Tur 2, 7. madde (ADR-052) · Sahibin geri çevirdiği paylaşım kartından ne öğrenilir (0 token).

* **Notu varsa** o öğrenilir: söyleyişe dair not Meczup'un paylaşım defterine, konuya dair not Araştırmacı'nın süzgecine gider.
* **Notu yoksa** hiçbir şeye yorulmaz: konu elenmez, tür sona atılmaz. Sahip kartları çoğunlukla söyleyiş yüzünden geri çevirdi.
* Üst üste ``ESIK`` sebepsiz ret gelirse Meczup sohbette bir kez sorar: konu mu, söyleyiş mi? Cevap gelmezse üstelemez, ``ARA`` gün
  dolmadan bir daha sormaz. Kayıt bu sürümle başlar; daha eski retlerden ders çıkarılmaz.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import work_context
import workspace_tools as studio

ESIK = 3
ARA = 60           # gün: aynı soru yeniden sorulmaz; konu notu da bu kadar geçerlidir
CEVAP_SOZU = 2     # sorudan sonra sahibin ilk kaç sözü cevap olabilir
SORU = ('Son üç paylaşımımı geri çevirdin, nedenini yazmadın. Bir kez sorayım: seni ilgilendirmeyen konu mu, yoksa söyleyiş mi? '
        '“Konu” ya da “söyleyiş” demen yeter; beğenmediğin cümleyi de söylersen onu bir daha kurmam.')
_SOYLEYIS = re.compile(r'\b(?:soyley\w*|uslu[bp]\w*|dil(?:i\w*|in\w*)?|anlat\w*|yazi[sl]\w*|cumle\w*|metin\w*|metn\w*|ton\w*|agz\w*|resmi\w*|yapay\w*|samimi\w*|haber (?:kanali|sitesi|sunucusu|dili|gibi)\w*)\b')
_KONU = re.compile(r'\b(?:konu(?!s(?:m|t|uy|an|ur|al|\b))\w*|gundem\w*|haber(?:i|ini|ler\w*|leri\w*)?|ilgi(?:len|mi|si|siz)\w*|alaka\w*|bana ne|umurumda)\b')
_KONU_DEGIL = re.compile(r'\bkonu\w*\s+(?:\w+\s+)?degil\b|\bkonuyla ilgisi yok\b|\bkonu\w* (?:iyi|guzel|tamam)\w*')
_SOYLEYIS_DEGIL = re.compile(r'\b(?:soyleyis\w*|uslup\w*|dil\w*|anlatim\w*)\s+(?:\w+\s+)?degil\b|\b(?:soyleyis\w*|uslup\w*|dil\w*) (?:iyi|guzel|tamam)\w*')
_CEVAP = re.compile(r'\b(?:konu(?!s(?:m|t|uy|an|ur|al|\b))\w*|ilgi(?:mi|len|siz)\w*|alaka\w*|bana ne|soyley\w*|uslu[bp]\w*|dili?|anlatim\w*|cumleler\w*|resmi|yapay|'
                    r'haber (?:kanali|sitesi|sunucusu|dili|gibi)\w*|(?:her )?ikisi(?: de)?)\b')
# "Olmamış", "beğenmedim": bir neden söylemiyor.
_BOS = re.compile(r'(?:(?:bunu|bu|hic|pek|ben|cok|de|da|reddet\w*|begenmedim|begenmiyorum|olmamis|olmaz|olmadi|hayir|yok|istemiyorum|istemem|gerek|paylasma\w*|sil|iptal|vazgectim|kotu|karttan|cikarildi)\W*)+')


def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS kart_ret(kart TEXT PRIMARY KEY, konu TEXT NOT NULL, tur TEXT NOT NULL, neden TEXT NOT NULL, yon TEXT NOT NULL, created TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS ret_sorusu(id INTEGER PRIMARY KEY, kartlar TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL)')


def yonu(text):
    """Not neyi anlatıyor: 'söyleyiş', 'konu', 'ikisi' ya da '' (nedeni yok)."""
    low = work_context.folded(text or '').strip()
    if not low or _BOS.fullmatch(low):
        return ''
    style = bool(_SOYLEYIS.search(_SOYLEYIS_DEGIL.sub(' ', low)))
    topic = bool(_KONU.search(re.sub(r'\bhaber (?:kanali|sitesi|sunucusu|dili|gibi)\w*', ' ', _KONU_DEGIL.sub(' ', low))))
    return 'ikisi' if style and topic else 'konu' if topic else 'söyleyiş'


def _ogren(db, note, dayanak, konu=''):
    import character_engine
    import defterler
    room, agent = character_engine.SES_DEFTERI
    defterler.duzeltme(db, work='', room=room, agent=agent, note=note, dayanak=dayanak, konu=konu)


def ret(db, kart, konu, tur, note):
    """Sahip kartı geri çevirdi."""
    initialize(db)
    way = yonu(note)
    if way in ('söyleyiş', 'ikisi'):
        _ogren(db, note, 'ret:' + kart)
    db.execute('INSERT OR REPLACE INTO kart_ret VALUES(?,?,?,?,?,?)', (kart, studio.clip(konu, 160), tur or '', studio.clip(note, 300) if way else '', way, studio.stamp()))
    if not way:
        _sor(db)


def geri(db, kart):
    """"Geri al": retten çıkan ders de silinir."""
    import defterler
    initialize(db)
    defterler.geri(db, 'ret:' + kart)
    db.execute('DELETE FROM kart_ret WHERE kart=?', (kart,))


def begendi(db, kart):
    """Onaylanan ya da düzelttirilen kart sebepsiz ret dizisini keser."""
    initialize(db)
    db.execute("INSERT OR REPLACE INTO kart_ret VALUES(?,'','','','kaldı',?)", (kart, studio.stamp()))


def _sor(db):
    import chain_voice
    last = [dict(r) for r in db.execute('SELECT * FROM kart_ret ORDER BY created DESC,rowid DESC LIMIT ?', (ESIK,))]
    since = (datetime.now(timezone.utc) - timedelta(days=ARA)).isoformat()
    if len(last) < ESIK or any(r['yon'] for r in last) or db.execute('SELECT 1 FROM ret_sorusu WHERE created>=?', (since,)).fetchone():
        return
    db.execute("INSERT INTO ret_sorusu(kartlar,state,created) VALUES(?,'soruldu',?)", (' '.join(r['kart'] for r in last), studio.stamp()))
    chain_voice.post(db, 'ret-sorusu:' + last[0]['kart'], SORU, kind='donus')  # cevabı anlasın diye modele giden geçmişe de girer


def cevap(db, message):
    """Meczup'un "konu mu, söyleyiş mi?" sorusuna cevap mı? Öyleyse öğrenir ve ne anladığını söyler; değilse None."""
    import modelsiz
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='ret_sorusu'").fetchone():
        return None
    ask = db.execute("SELECT * FROM ret_sorusu WHERE state='soruldu' ORDER BY created DESC LIMIT 1").fetchone()
    low = work_context.folded(message or '').strip()
    if not ask or len(low) > 400 or not _CEVAP.search(low) or low.endswith('?') or modelsiz.soru_mu(message):
        return None  # "gündemde ne var?", "yazısı güzel olmuş" bu sorunun cevabı değildir
    after = db.execute("SELECT COUNT(*) FROM meczup_conversation WHERE mode!='bildirim' AND created>?", (ask['created'],)).fetchone()[0]
    import anlama
    if after >= CEVAP_SOZU or anlama.is_emri(message) == 'kesin' and not re.match(r'(?:konu|soyley|uslup)', low):
        return None  # araya başka söz girdi ya da bu bir iş emri
    way = 'ikisi' if re.search(r'\bikisi\b', low) else yonu(message)
    if not way:
        return None
    db.execute("UPDATE ret_sorusu SET state='cevaplandı' WHERE id=?", (ask['id'],))
    out = []
    if way in ('söyleyiş', 'ikisi'):
        detail = _ayrinti(message)
        if detail:
            _ogren(db, detail, f"ret-sorusu:{ask['id']}")
        out.append(('Anladım, derdin söyleyişimle. ' if way == 'söyleyiş' else 'Anladım, söyleyişim de konu da olmamış. ')
                   + (f'Şunu defterime yazdım: “{detail}”. ' if detail else 'Bir dahaki kartta takıldığın cümleyi söylersen onu bir daha kurmam. ')
                   + ('Konulara dokunmuyorum.' if way == 'söyleyiş' else ''))
    if way in ('konu', 'ikisi'):
        cards = ask['kartlar'].split()
        note = studio.clip(' '.join(str(message).split()), 300)
        db.execute(f"UPDATE kart_ret SET yon='konu',neden=? WHERE kart IN ({','.join('?' * len(cards))})", (note, *cards))
        names = [r[0] for r in db.execute(f"SELECT konu FROM kart_ret WHERE kart IN ({','.join('?' * len(cards))}) ORDER BY created", cards)]
        out.append(('' if out else 'Anladım, konu seni ilgilendirmemiş. ') + 'Şunlara benzeyen haberi bir süre getirmeyeceğim: ' + '; '.join(f'“{n}”' for n in names) + '.')
    return ' '.join(' '.join(out).split())


def _ayrinti(message):
    """"konu değil, söyleyiş. haber sunucusu gibi konuşma" → "haber sunucusu gibi konuşma"."""
    parts = [p.strip() for p in re.split(r'[.,;:!\n]+', str(message)) if p.strip()]
    only = re.compile(r'(?:(?:konu\w*|soyley\w*|uslu[bp]\w*|dil\w*|ikisi|degil|de|da|ama|evet|hayir|yok|bence|sorun|sorunu\w*|derdim|mesele|daha cok|iyi|guzel|kotu|begenmedim)\W*)+')
    return ', '.join(p for p in parts if not only.fullmatch(work_context.folded(p)))[:240]


def istem(db, now=None):
    """Süzgecin istemine: sahibin konusu yüzünden geri çevirdikleri. Sebepsiz ret burada yoktur."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='kart_ret'").fetchone():
        return ''
    since = ((now or datetime.now(timezone.utc)) - timedelta(days=ARA)).isoformat()
    rows = db.execute("SELECT konu,neden FROM kart_ret WHERE yon IN ('konu','ikisi') AND created>=? ORDER BY created DESC LIMIT 8", (since,)).fetchall()
    return ('Sahibin konusu yüzünden geri çevirdiği paylaşımlar (benzerini paylaşım için seçme; açık bir işe yarıyorsa seçebilirsin): '
            + '; '.join(f"“{r['konu']}” (dediği: {r['neden']})" for r in rows) + '.\n') if rows else ''


BEKLEYEN = 3  # Meczup'un kendi paylaşımı: bu kadar kart karar beklerken yenisi açılmaz


def birikti(db):
    """8. madde: bekleyen gündem ve günlük kartı birikti mi? Tarihi olan özel gün ve sahibin istediği paylaşım beklemez."""
    import yer_secimi
    return db.execute(f"SELECT COUNT(DISTINCT {yer_secimi.ANAHTAR}) FROM character_posts WHERE state='pending_approval' "
                      "AND (source_kind LIKE 'gundem%' OR source_kind='gunluk_otomatik')").fetchone()[0] >= BEKLEYEN
