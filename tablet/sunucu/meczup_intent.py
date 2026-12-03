"""S12 (b) — Meczup sohbetinde niyeti Meczup anlar (0 token, yerel, geri alınabilir).

Kullanıcı kararı (3 Aralık 2026): sohbet altındaki "Talimatı başlat / Meczup yönetsin /
Çok odalı plan / Talimata çevir" düğmeleri kalkar; yalnız "Dosya ekle" ve "Gönder"
kalır, niyeti Meczup kendisi anlar.

* ``classify`` yalnız mesajın biçimine bakar, model çağırmaz:
  - **instruction**: cümle bir iş fiilinin emir/istek kipiyle biter ("Eşik için klip
    girişi hazırla", "kapak tasarlayalım"). Meczup işi kendisi başlatır.
  - **ask**: kibar rica ya da istek ("… yazabilir misin?", "kapak lazım"), ya da açık
    talimatın hangi esere ait olduğu çıkarılamıyor. Meczup sohbet eder ve tek satırla
    "İş olarak başlatayım mı?" diye sorar.
  - **chat**: geri kalan her şey (selam, soru, fikir). Hiçbir iş açılmaz (GEL-006).
* Başlatılan her iş sohbet turuna bağlanır; "Geri al" zinciri durdurur (hedef iptal,
  henüz teslim gelmemiş işler "Geri alındı"), "Yeniden başlat" aynı turdan yeni bir
  zincir açar. Başlamış bir model çağrısı yarıda kesilemez; sonraki aşamalar çalışmaz.
"""
import json
import re

import work_context
import workspace_tools as studio

# İş fiilleri (aksansız kök). Emir (2. tekil/çoğul), istek (1. çoğul) ve 3. kişi emir ekleri kabul edilir.
WORK_STEMS = (
    'hazirla', 'yaz', 'uret', 'olustur', 'cikar', 'duzenle', 'kurgula', 'tasarla', 'planla',
    'bestele', 'cevir', 'ozetle', 'derle', 'yap', 'arastir', 'incele', 'ciz', 'seslendir',
    'tamamla', 'gelistir', 'toparla', 'hazirlat', 'yazdir', 'kurgulat', 'cikart',
)
# Kökten sonra gelebilecek ekler (ünlü uyumu kabaca; aksansız).
_SUFFIX = r'(?:|in|iniz|un|unuz|yin|yiniz|yun|yunuz|alim|elim|yalim|yelim|sin|sinler|sun|sunlar|ir|ar|er)'
_FILLER = r'(?:\s+(?:lutfen|hemen|artik|bakalim|simdi|bugun|ya|da|de|hadi))*'
_END = re.compile(r'\b(' + '|'.join(WORK_STEMS) + r')' + _SUFFIX + _FILLER + r'\s*[.!…]*\s*$')
_POLITE = re.compile(r'\b(' + '|'.join(WORK_STEMS) + r')\w*\s+(?:ebilir|abilir|ar|er|ir|ur)?\s*'
                     r'(?:mi|mi|mu|mu)(?:sin|siniz|sun|sunuz)\b')
_POLITE_SPLIT = re.compile(r'\b(' + '|'.join(WORK_STEMS) + r')\w*(?:ebilir|abilir|ar|er|ir|ur)\s+'
                           r'(?:mi|mu)(?:sin|siniz|sun|sunuz)\b')
_WANT = re.compile(r'\b(lazim|gerek(?:iyor|li)?|istiyorum|ihtiyacim var)\s*[.!…]*\s*$')
WORK_NOUNS = re.compile(
    r'\b(klip|video|sahne|kapak|afis|gorsel|siir|sarki|guft\w*|beste|metin|senaryo|altyazi|'
    r'paylasim|post|kurgu|bolum|tanitim|kampanya|rapor|analiz|plan|taslak|duzenleme|kayit|'
    r'dublaj|ceviri|ozet|aciklama|baslik)\w*')
_QUESTION = re.compile(r'\?|\b(mi|mu|misin|musun|miyiz|muyuz)\b')
_GREETING = re.compile(r'^(merhaba|selam|gunaydin|iyi (aksamlar|geceler|gunler)|nasilsin|tesekkur\w*|sag ol)\b')
_SENTENCE = re.compile(r'(?<=[.!?…])\s+|\n+')


def _sentences(text):
    return [s.strip() for s in _SENTENCE.split(text) if s.strip()]


def _match_work(folded_message, works):
    best = None
    for work in works:
        title = work_context.folded(work['title']).strip()
        if len(title) < 3:
            continue
        if re.search(r'(?<![a-z0-9])' + re.escape(title) + r'(?![a-z0-9])', folded_message):
            if best is None or len(title) > len(work_context.folded(best['title'])):
                best = work
    return best


def classify(message, works=(), focus_work=''):
    """Mesajın niyeti: {'kind': instruction|ask|chat, 'work': id|'', 'reason': str}."""
    text = str(message or '').strip()
    folded = work_context.folded(text)
    result = {'kind': 'chat', 'work': '', 'reason': ''}
    if not folded or len(folded) > 4000 or _GREETING.match(folded) and len(folded.split()) <= 4:
        return result
    sentences = [work_context.folded(s) for s in _sentences(text)] or [folded]
    last = sentences[-1]
    words = folded.split()
    instruction = bool(_END.search(last)) and '?' not in last and len(words) >= 2
    polite = bool(_POLITE.search(folded) or _POLITE_SPLIT.search(folded))
    want = bool(_WANT.search(last) and WORK_NOUNS.search(folded))
    if instruction:
        kind = 'instruction'
        result['reason'] = 'Cümle bir iş fiilinin emir/istek kipiyle bitiyor.'
    elif polite or want:
        kind = 'ask'
        result['reason'] = 'Rica ya da istek; iş mi sohbet mi kesin değil.'
    else:
        return result
    works = list(works or ())
    matched = _match_work(folded, works)
    if matched:
        result['work'] = matched['id']
    elif focus_work and any(w['id'] == focus_work for w in works):
        result['work'] = focus_work
    elif len(works) == 1:
        result['work'] = works[0]['id']
    elif not works:
        result['work'] = ''  # launch_chain yeni eser açar
    elif kind == 'instruction':
        kind = 'ask'
        result['reason'] = 'Hangi esere ait olduğu çıkarılamadı.'
        result['needs_work'] = True
    result['kind'] = kind
    return result


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS meczup_chat_launches(
        turn TEXT PRIMARY KEY, intent TEXT NOT NULL, state TEXT NOT NULL,
        work TEXT NOT NULL DEFAULT '', run TEXT NOT NULL DEFAULT '', summary TEXT NOT NULL DEFAULT '',
        goal TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, updated TEXT NOT NULL);
    ''')


STATE_LABELS = {'launched': 'Başlatıldı', 'undone': 'Geri alındı', 'offered': 'Soruldu',
                'dismissed': 'Sohbet olarak kaldı'}


def link(db, turn, *, intent, state, work='', run='', summary='', goal='', reason=''):
    now = studio.stamp()
    db.execute('INSERT OR REPLACE INTO meczup_chat_launches VALUES(?,?,?,?,?,?,?,?,?,?)',
               (turn, intent, state, work, run, summary[:400], goal[:4000], reason[:200], now, now))


def for_turns(db, turn_ids):
    if not turn_ids:
        return {}
    marks = ','.join('?' * len(turn_ids))
    rows = db.execute(f'SELECT turn,intent,state,work,run,summary,reason FROM meczup_chat_launches '
                      f'WHERE turn IN ({marks})', tuple(turn_ids)).fetchall()
    return {r['turn']: {**dict(r), 'label': STATE_LABELS.get(r['state'], r['state'])} for r in rows}


def stage_summary(stages, names):
    return ' → '.join(names.get(s['room'], s['room']) for s in stages)


def launched_reply(work_title, summary):
    return (f'Tamam, işi başlattım: {summary}. Eser: {work_title}. Teslimleri ben denetleyip '
            'son onay paketini sana getireceğim. Yanlış anladıysam “Geri al”a dokun.')


def ask_reply():
    return ('Bunu iş olarak başlatabilirim ama hangi esere ait olduğunu çıkaramadım. '
            'Eseri seçip “İş olarak başlat”a dokun; istersen sohbet olarak kalsın.')


def get(db, turn):
    row = db.execute('SELECT * FROM meczup_chat_launches WHERE turn=?', (turn,)).fetchone()
    if not row:
        raise ValueError('Bu sohbet turuna bağlı bir iş yok.')
    return dict(row)


def dismiss(db, turn):
    row = get(db, turn)
    if row['state'] != 'offered':
        raise ValueError('Yalnız sorulan bir öneri sohbet olarak bırakılabilir.')
    db.execute("UPDATE meczup_chat_launches SET state='dismissed',updated=? WHERE turn=?", (studio.stamp(), turn))
    return for_turns(db, [turn])[turn]


def undo(db, turn):
    """Zinciri durdurur; teslim gelmemiş işler "Geri alındı" olur. Tek dokunuş, geri alınabilir."""
    import autonomous_goals
    row = get(db, turn)
    if row['state'] != 'launched' or not row['run']:
        raise ValueError('Geri alınacak başlatılmış bir iş yok.')
    run = db.execute('SELECT * FROM personal_runs WHERE id=?', (row['run'],)).fetchone()
    kept = 0
    if run:
        try:
            goal = autonomous_goals.get(db, run['goal'])
            if goal['state'] not in ('completed', 'cancelled', 'expired'):
                autonomous_goals.transition(db, run['goal'], 'cancel')
        except (ValueError, KeyError):
            pass
        db.execute("UPDATE personal_runs SET state='cancelled',owner='',lease_until='' WHERE id=? "
                   "AND state NOT IN ('completed')", (run['id'],))
        for step in db.execute('SELECT job FROM autonomous_goal_steps WHERE goal=? AND job IS NOT NULL',
                               (run['goal'],)).fetchall():
            delivered = db.execute('SELECT 1 FROM company_deliveries WHERE job=?', (step['job'],)).fetchone()
            if delivered:
                kept += 1
                continue
            db.execute("UPDATE company_jobs SET state='Geri alındı' WHERE id=? AND state IN ('Açık','Düzeltme istendi')",
                       (step['job'],))
    now = studio.stamp()
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='hierarchy_chains'").fetchone():
        db.execute("UPDATE hierarchy_chains SET state='cancelled',updated=? WHERE run=?", (now, row['run']))
        if run:
            import atelier_hierarchy
            atelier_hierarchy._log_event(db, row['run'], run['work'], 'Sen', 'Meczup', 'owner_to_meczup',
                                         'owner_undo', 'Sahip sohbetten geri aldı; zincir durduruldu.')
    db.execute("UPDATE meczup_chat_launches SET state='undone',updated=? WHERE turn=?", (now, turn))
    message = 'Geri alındı: zincir durdu, sonraki aşamalar çalışmayacak.'
    if kept:
        message += f' Gelmiş {kept} teslim silinmedi; eserde duruyor.'
    return {**for_turns(db, [turn])[turn], 'message': message}


def relaunch_payload(db, turn, work=''):
    """Sorulan ya da geri alınan turdan yeniden başlatma için launch_chain girdisi."""
    row = get(db, turn)
    if row['state'] not in ('offered', 'undone', 'dismissed'):
        raise ValueError('Bu tur zaten çalışan bir işe bağlı.')
    target = studio.field({'work': work}, 'work', 32, False) or row['work']
    if not target and db.execute('SELECT COUNT(*) FROM works').fetchone()[0] > 1:
        raise ValueError('İşin hangi esere ait olduğunu seç.')
    if target:
        studio.work_row(db, target)
    return {'action': 'launch', 'route': 'meczup', 'work': target, 'brief': row['goal'],
            'title': row['goal'].splitlines()[0][:90] if row['goal'] else ''}


def works_for(db):
    return [dict(r) for r in db.execute('SELECT id,title FROM works ORDER BY created DESC')]


def goal_from(message):
    return str(message or '').strip()[:4000]


def summary_json(stages):
    return json.dumps([s['room'] for s in stages])
