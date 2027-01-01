"""S12 (b) — Meczup sohbetinde niyeti Meczup anlar (0 token, yerel, geri alınabilir).

Kullanıcı kararı (3 Aralık 2026, sıkılaştırılmış): iş yalnız iki yoldan başlar —
**2. kişi emir kipi** ("hazırla", "yap", "yaz", "hazırlayın", "kurgulayın") ya da sahibin
mesaj seçip "Talimata çevir" demesi. Şunlar iş başlatmaz: "-alım/-elim" ("hazırlayalım"),
"-sın/-sin" ("yazsın"), kibar rica ("yazabilir misin?"), "lazım/gerek", "şöyle yapsak iyi
olur" gibi öneri cümleleri.

* ``classify`` yalnız mesajın biçimine bakar, model çağırmaz:
  - **instruction**: bir cümle iş fiilinin 2. kişi emriyle biter ve mesaj soruyla
    bitmez. Meczup işi kendisi başlatır (ayarda "Emir kipinde de önce sor" açıksa sorar).
  - **ask**: talimata benzeyen ama emir olmayan cümle (yukarıdaki kalıplar), emirden
    sonra gelen soru, ya da eseri çıkarılamayan emir. Meczup sohbete devam eder ve tek
    satırla "İş olarak başlatayım mı?" diye sorar; "evet" ya da satırdaki "Başlat"
    başlatır, cevap verilmezse hiçbir şey olmaz.
  - **chat**: geri kalan her şey (selam, soru, fikir). Hiçbir iş açılmaz. ``belirsiz`` işaretliyse (A13) kural emin
    olamadı: zaten yapılan sohbet çağrısında modele sorulur, "iş" derse Meczup sahibe sorar.
* A13 (ADR-031): hangi cümlenin emir olduğuna ``anlama.is_emri`` cümlenin kuruluşundan karar verir; aşağıdaki fiiller
  yalnız başlangıç bilgisidir, sahibin "evet" dediği yeni fiil deftere yazılır.
* M3-soru (3): emirden sonra gelen **yol cümlecikleri** ("…'yi üret: önce Yazı Atölyesi, sonra Müzik
  Atölyesi; Sosyal Medya açılmasın") emri örtmez; ayıklanıp emre bakılır. Yol tek başına (emirsiz,
  "Yazı Atölyesi yazsın") yine iş başlatmaz.
* Başlatılan her iş sohbet turuna bağlanır; "Geri al" zinciri durdurur ve **yanlış anlama**
  olarak kaydedilir. Kendiliğinden başlatılan işlerde yanlışlar sıklaşırsa Meczup "Emir
  kipinde de önce sor" ayarını açmayı önerir.
"""
import json
import re

import meczup_routing
import work_context
import workspace_tools as studio

# İş fiilleri (aksansız kök).
WORK_STEMS = (
    'hazirla', 'yaz', 'uret', 'olustur', 'cikar', 'duzenle', 'kurgula', 'tasarla', 'planla',
    'bestele', 'cevir', 'ozetle', 'derle', 'yap', 'arastir', 'incele', 'ciz', 'seslendir',
    'tamamla', 'gelistir', 'toparla', 'hazirlat', 'yazdir', 'kurgulat', 'cikart',
    'gonder',  # GEL-026-D1: "bülteni hazırla, listeme gönder" (gönderim yine sahibin onayıyla, S2)
)
_STEMS = '(' + '|'.join(WORK_STEMS) + ')'
# 2. kişi emir: yalın kök, -(y)In, -(y)InIz, -sana/-sene (aksansız, ünlü uyumu kabaca).
_IMPERATIVE = r'(?:|in|iniz|un|unuz|yin|yiniz|yun|yunuz|sana|sene)'
# Talimata benzeyen ama emir olmayan ekler: 1. çoğul istek ve 3. kişi emir.
_HORTATIVE = r'(?:alim|elim|yalim|yelim|sin|sinler|sun|sunlar)'
_FILLER = r'(?:\s+(?:lutfen|hemen|artik|bakalim|simdi|bugun|ya|da|de|hadi|bence))*'
_TAIL = _FILLER + r'\s*[.!…]*\s*$'
_END = re.compile(r'\b' + _STEMS + _IMPERATIVE + _TAIL)
_SOFT_END = re.compile(r'\b' + _STEMS + _HORTATIVE + _TAIL)
_POLITE = re.compile(r'\b' + _STEMS + r'\w*\s+(?:ebilir|abilir|ar|er|ir|ur)?\s*'
                     r'(?:mi|mu)(?:sin|siniz|sun|sunuz)\b')
_POLITE_SPLIT = re.compile(r'\b' + _STEMS + r'\w*(?:ebilir|abilir|ar|er|ir|ur)\s+'
                           r'(?:mi|mu)(?:sin|siniz|sun|sunuz)\b')
_WANT = re.compile(r'\b(lazim|gerek(?:iyor|li)?|istiyorum|ihtiyacim var)\s*[.!…]*\s*$')
# "şöyle yapsak iyi olur", "kapak olsa güzel olur", "yazsan fena olmaz"
_SUGGEST = re.compile(r'\b\w+(?:sak|sek|sam|sem|san|sen|sa|se)\s+(?:cok\s+)?'
                      r'(?:iyi|guzel|hos|harika|fena)\s+(?:olur|olmaz|olabilir)\b|'
                      r'\b(?:iyi|guzel|hos)\s+olur\s*[.!…]*\s*$')
WORK_NOUNS = re.compile(
    r'\b(klip|video|sahne|kapak|kapag|afis|metn|kayd|gorsel|siir|sarki|guft\w*|beste|metin|senaryo|altyazi|'
    r'paylasim|post|kurgu|bolum|tanitim|kampanya|rapor|analiz|plan|taslak|duzenleme|kayit|'
    r'dublaj|ceviri|ozet|aciklama|baslik)\w*')
_STEM_ANYWHERE = re.compile(r'\b' + _STEMS)
_QUESTION = re.compile(r'\?|\b(mi|mu|misin|musun|miyiz|muyuz)\b')
# Bugün'deki kartları elemek ya da onaylamak iş açmaz: o düğmelere yalnız sahip basar (30 Aralık, tablette görüldü).
_KART_KARARI = re.compile(r'\b(?:elemeyi|eleme\s+yap\w*|kart\w*\s+ele(?:yin)?|onayla(?:yin|r\s+misin(?:iz)?)?|'
                          r'reddet(?:in)?|reddeder\s+misin(?:iz)?)\b')
_GREETING = re.compile(r'^(merhaba|selam|gunaydin|iyi (aksamlar|geceler|gunler)|nasilsin|tesekkur\w*|sag ol)\b')
_SENTENCE = re.compile(r'(?<=[.!?…])\s+|\n+')
# "İş olarak başlatayım mı?" sorusuna sözlü onay: "evet", "evet başlat", "başlat", "olur", "evet, Eşik".
_AFFIRM = re.compile(r'^(?:evet|evt|olur|baslat|basla)(?:[\s,]+(?:baslat|basla|lutfen|hadi|olur))*'
                     r'(?P<rest>[\s,].*)?$')
MISREAD_WINDOW = 10
MISREAD_SUGGEST = 3


def _sentences(text):
    return [s.strip() for s in _SENTENCE.split(text) if s.strip()]


def _match_work(folded_message, works):
    return meczup_routing.match_work(folded_message, works)


def _is_question(sentence):
    return '?' in sentence or bool(re.search(r'\b(mi|mu|misin|musun|miyiz|muyuz)\s*[.!…]*\s*$', sentence))


def _path_clause(clause):
    import owner_path
    return not _is_question(clause) and owner_path.extract(clause) is not None


def _without_path_tail(sentence):
    """Cümlenin sonundaki yol cümleciklerini ayıklar (yalnız emir aramak için)."""
    parts = [p for p in re.split(r'\s*[,;:]\s*', sentence) if p.strip()]
    while len(parts) > 1 and _path_clause(parts[-1]):
        parts.pop()
    return ', '.join(parts)


_BOS_SOZ = set('bu bunu bunlari su sunu o onu onlari sen ben biz siz ne neyi oyle boyle soyle sonra once yarin bugun simdi artik hadi haydi tamam peki '
               'bence de da ya ki ile bir biraz cok daha en iyi guzel hos harika fena olur olmaz olabilir lazim gerek gerekiyor istiyorum birlikte '
               'beraber hep hepsini yine tekrar bakalim nasil istersen'.split())


def _isi_var(folded):
    """ADR-070: "yarın yapalım", "öyle yapsak güzel olur" iş değildir; ne yapılacağı söylenmemiş söze "İş olarak başlatayım mı?" denmez."""
    if WORK_NOUNS.search(folded):
        return True
    words = re.findall(r'[a-z0-9]+', folded)
    return any(len(w) > 2 and w not in _BOS_SOZ and not _STEM_ANYWHERE.match(w) for w in words)


# Meczup'un hâlini anlatan sözleri (kota, bekleme, "başlıyorum"…): iş tarifi değildir.
_DURUM_SOZU = re.compile(r'model (?:su an|bekleniyor)|cevap vermiyor|kota\w* (?:su an )?dol|kendim (?:basla|surdur)|gelince (?:donecegim|kendim)|bakip donecegim|'
                         r'baslayamadim|bitiremedim|baslatamadim|^tamam, (?:basliyorum|isi baslattim)|^isi aldim|oncekiyle ayni kaldi|bagli model yok')


def durum_sozu(text):
    folded = work_context.folded(str(text or '')).strip()
    return len(folded) < 500 and bool(_DURUM_SOZU.search(folded))


_ODAYA_VER = re.compile(r'\b(?:oda|atolye|masa|ekib|ekip|medya)\w*\W+(?:ver|ilet|gonder|aktar|yolla)' + _IMPERATIVE + _TAIL)


def classify(message, works=(), focus_work='', *, ask_first=False, context_work='', auto_pick=True, new_work=False,
             defter=None):
    """Mesajın niyeti: {'kind': instruction|ask|chat, 'work': id|'', 'reason': str}.

    Eser (6k): adı geçen → sohbet bağlamı (``context_work``) → odak → tek eser → yoksa yeni.
    ``defter`` (``anlama.defter``): sahibin öğrettiği fiiller ve bu sözün bilinen anlamı."""
    text = str(message or '').strip()
    folded = work_context.folded(text)
    result = {'kind': 'chat', 'work': '', 'reason': ''}
    if not folded or len(folded) > 4000 or _GREETING.match(folded) and len(folded.split()) <= 4:
        return result
    if _KART_KARARI.search(folded) and not WORK_NOUNS.search(folded):
        return result
    sentences = [work_context.folded(s) for s in _sentences(text)] or [folded]
    last = sentences[-1]
    asking = _is_question(last)
    defter = defter or {'fiiller': (), 'istek': ''}
    import anlama
    order = anlama.is_emri(text, defter['fiiller']) or anlama.is_emri(
        ' '.join(_without_path_tail(s) for s in _sentences(text)), defter['fiiller'])
    if defter['istek'] == 'sohbet' and order != 'kesin':
        return result
    if _ODAYA_VER.search(last) and not asking:  # ADR-074: "taslakları Yazı Atölyesi ve Sosyal Medya odalarına ver"
        order = 'kesin'
    imperative = order == 'kesin'
    polite = bool(_POLITE.search(folded) or _POLITE_SPLIT.search(folded))
    soft = any(_SOFT_END.search(s) and not _is_question(s) for s in sentences)
    want = bool(_WANT.search(last) and (WORK_NOUNS.search(folded) or _STEM_ANYWHERE.search(folded)))
    suggest = bool(_SUGGEST.search(folded) and (WORK_NOUNS.search(folded) or _STEM_ANYWHERE.search(folded)))
    if imperative and not asking:
        kind = 'instruction'
        result['reason'] = 'Cümle bir iş fiilinin 2. kişi emriyle bitiyor.'
    elif imperative:
        kind = 'ask'
        result['reason'] = 'Emirden sonra soru geldi; iş mi sohbet mi kesin değil.'
    elif polite:
        kind = 'ask'
        result['reason'] = 'Kibar rica; emir değil.'
    elif soft:
        kind = 'ask'
        result['reason'] = '“-alım / -sın” kipi; emir değil.'
    elif (want or suggest) and not asking:
        kind = 'ask'
        result['reason'] = 'İstek ya da öneri cümlesi; emir değil.'
    else:
        return {**result, 'belirsiz': order == 'belki'}
    if kind == 'ask' and not imperative and not polite and not _isi_var(folded):
        return {**result, 'reason': ''}
    works = list(works or ())
    matched = _match_work(folded, works)
    if matched:
        result['work'] = matched['id']
        result['work_why'] = 'talimatta adı geçiyor'
    elif new_work:
        result['work'] = ''  # "Yeni eser / araştırma" seçili: ilk talimat eseri açar, adını Atölye verir
        result['work_why'] = meczup_routing.NAMED_WHY
    elif not auto_pick:
        # Serbest sohbet: eser adı geçmeyen talimat hiçbir esere kendiliğinden bağlanmaz.
        if kind == 'instruction':
            kind = 'ask'
            result['reason'] = 'Serbest sohbet: hangi eser için olduğunu soruyorum.'
            result['needs_work'] = True
    elif context_work and any(w['id'] == context_work for w in works):
        result['work'] = context_work
        result['work_why'] = 'sohbet bağlamı'
    elif focus_work and any(w['id'] == focus_work for w in works):
        result['work'] = focus_work
    elif len(works) == 1:
        result['work'] = works[0]['id']
    elif not works:
        result['work'] = ''  # launch_chain yeni eser açar
    else:
        # Yol haritası 8: eser belirsiz → sorulmaz; Atölye yeni eser açıp ona kendisi ad verir.
        result['work'] = ''
        result['work_why'] = meczup_routing.NAMED_WHY
    if kind == 'instruction' and defter['istek'] == 'sohbet':  # açık emir yutulmaz; "onu demedim" dendiyse sorulur
        kind = 'ask'
        result['reason'] = 'Bu sözü daha önce iş saymamı istememiştin.'
    if kind == 'instruction' and ask_first:
        kind = 'ask'
        result['reason'] = 'Ayar: emir kipinde de önce sor.'
    result['kind'] = kind
    return result


def affirmation(message, works=()):
    """"evet" / "başlat" / "olur" (isteğe bağlı eser adıyla). Değilse None; eşleşirse {'work': id|''}."""
    folded = re.sub(r'[.!…]+$', '', work_context.folded(str(message or '')).strip()).strip()
    if not folded or len(folded) > 80:
        return None
    match = _AFFIRM.match(folded)
    if not match:
        return {'work': '', 'son': True} if onay(message) else None  # geniş onay yalnız en son soruya sayılır
    rest = (match.group('rest') or '').strip(' ,')
    if not rest:
        return {'work': ''}
    matched = _match_work(rest, list(works or ()))
    if not matched:
        if onay(message):
            return {'work': '', 'son': True}
        return None  # "evet ama önce şunu konuşalım" gibi: onay değil, sohbet.
    leftover = rest.replace(work_context.folded(matched['title']).strip(), ' ')
    if re.sub(r'\b(icin|eseri|eserine|ve|baslat|basla|lutfen|hadi)\b|[\s,]', '', leftover):
        return None
    return {'work': matched['id']}


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS meczup_chat_launches(
        turn TEXT PRIMARY KEY, intent TEXT NOT NULL, state TEXT NOT NULL,
        work TEXT NOT NULL DEFAULT '', run TEXT NOT NULL DEFAULT '', summary TEXT NOT NULL DEFAULT '',
        goal TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, updated TEXT NOT NULL,
        conversation TEXT NOT NULL DEFAULT 'meczup');
      CREATE TABLE IF NOT EXISTS meczup_chat_replacements(
        anchor TEXT NOT NULL, old_turn TEXT NOT NULL, old_row TEXT NOT NULL, created TEXT NOT NULL,
        PRIMARY KEY(anchor, old_turn));
      CREATE TABLE IF NOT EXISTS meczup_intent_settings(
        id INTEGER PRIMARY KEY CHECK(id=1), ask_first INTEGER NOT NULL DEFAULT 0,
        suggestion_dismissed TEXT NOT NULL DEFAULT '', updated TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS meczup_intent_misreads(
        id INTEGER PRIMARY KEY AUTOINCREMENT, turn TEXT NOT NULL, intent TEXT NOT NULL,
        reason TEXT NOT NULL DEFAULT '', message TEXT NOT NULL DEFAULT '', created TEXT NOT NULL);
    ''')
    columns = {r[1] for r in db.execute('PRAGMA table_info(meczup_chat_launches)')}
    if 'conversation' not in columns:  # S12 geliştirme veritabanları (cihazda bu tablo hiç yoktu)
        db.execute("ALTER TABLE meczup_chat_launches ADD COLUMN conversation TEXT NOT NULL DEFAULT 'meczup'")


QUOTA_LINE = 'Ücretsiz kota doldu; açılınca kendim sürdürürüm.'


# intent: instruction (Meczup kendiliğinden başlattı) · ask (sordu, sahip "Başlat" dedi)
#         confirm ("evet" yazıldı) · convert (Talimata çevir / Derle).
STATE_LABELS = {'launched': 'Başlatıldı', 'undone': 'Geri alındı', 'offered': 'Soruldu',
                'dismissed': 'Sohbet olarak kaldı', 'accepted': 'Evet dedin · iş aşağıda',
                'replaced': 'Yerine yeni talimat geçti',
                'waiting': 'Plan bekliyor · modele ulaşınca başlar'}


def settings(db):
    row = db.execute('SELECT ask_first,suggestion_dismissed FROM meczup_intent_settings WHERE id=1').fetchone()
    return {'ask_first': bool(row and row[0]), 'suggestion_dismissed': row[1] if row else ''}


def set_ask_first(db, enabled):
    if type(enabled) is not bool:
        raise ValueError('Ayarı aç ya da kapat.')
    now = studio.stamp()
    db.execute('INSERT INTO meczup_intent_settings(id,ask_first,updated) VALUES(1,?,?) '
               'ON CONFLICT(id) DO UPDATE SET ask_first=excluded.ask_first,updated=excluded.updated',
               (int(enabled), now))
    return intent_state(db)


def dismiss_suggestion(db):
    now = studio.stamp()
    db.execute('INSERT INTO meczup_intent_settings(id,suggestion_dismissed,updated) VALUES(1,?,?) '
               'ON CONFLICT(id) DO UPDATE SET suggestion_dismissed=excluded.suggestion_dismissed,'
               'updated=excluded.updated', (now, now))
    return intent_state(db)


def record_misread(db, row):
    db.execute('INSERT INTO meczup_intent_misreads(turn,intent,reason,message,created) VALUES(?,?,?,?,?)',
               (row['turn'], row['intent'], row.get('reason', '')[:200], row.get('goal', '')[:300], studio.stamp()))


def suggestion(db):
    """Kendiliğinden başlatılan son 10 işten en az 3'ü geri alındıysa "önce sor" önerisi."""
    state = settings(db)
    if state['ask_first']:
        return None
    since = state['suggestion_dismissed']
    recent = [r[0] for r in db.execute(
        "SELECT turn FROM meczup_chat_launches WHERE intent='instruction' AND state IN ('launched','undone') "
        "AND created>? ORDER BY created DESC LIMIT ?", (since, MISREAD_WINDOW))]
    if not recent:
        return None
    marks = ','.join('?' * len(recent))
    missed = db.execute(f'SELECT COUNT(DISTINCT turn) FROM meczup_intent_misreads WHERE turn IN ({marks}) '
                        'AND created>?', (*recent, since)).fetchone()[0]
    if missed < MISREAD_SUGGEST:
        return None
    return {'missed': missed, 'window': len(recent),
            'text': f'Kendiliğinden başlattığım son {len(recent)} işten {missed} tanesini geri aldın. '
                    '“Emir kipinde de önce sor” ayarını açayım mı?'}


def intent_state(db):
    return {'ask_first': settings(db)['ask_first'], 'suggestion': suggestion(db)}


WAIT_PREFIX = 'wait:'


def link(db, turn, *, intent, state, work='', run='', summary='', goal='', reason='', conversation='meczup'):
    """M2b: ``run`` "wait:<kimlik>" ise iş başlamadı, plan bekliyor (modele ulaşılamadı); satır "waiting"
    olur ve bekleme sohbet turuna bağlanır (Geri al beklemeyi iptal eder, plan kurulunca satır güncellenir)."""
    now = studio.stamp()
    if run.startswith(WAIT_PREFIX):
        import meczup_planner
        state = 'waiting'
        meczup_planner.attach_turn(db, run[len(WAIT_PREFIX):], turn)
    db.execute('INSERT OR REPLACE INTO meczup_chat_launches'
               '(turn,intent,state,work,run,summary,goal,reason,created,updated,conversation) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (turn, intent, state, work, run, summary[:400], goal[:4000], reason[:200], now, now, conversation))


def for_turns(db, turn_ids):
    if not turn_ids:
        return {}
    marks = ','.join('?' * len(turn_ids))
    rows = db.execute(f'SELECT turn,intent,state,work,run,summary,reason,conversation FROM meczup_chat_launches '
                      f'WHERE turn IN ({marks})', tuple(turn_ids)).fetchall()
    result = {r['turn']: {**dict(r), 'label': STATE_LABELS.get(r['state'], r['state'])} for r in rows}
    for item in result.values():
        if item['run'] and item['state'] == 'launched':
            item['progress'] = progress(db, item['run'])
        elif item['state'] == 'waiting' and item['run'].startswith(WAIT_PREFIX):
            import meczup_planner  # M13: arka planda hemen kurulan plan "bekliyor" değil, "planlıyor"
            wait = meczup_planner.get_wait(db, item['run'][len(WAIT_PREFIX):])
            if wait:  # ADR-069: satır o anki gerçek durumu söyler; saklanan "birazdan başlar" gösterilmez
                import model_hali
                item['label'] = model_hali.bekleme() or ('Plan bekliyor · ' + meczup_planner.waiting_line(wait['note']) if wait['tries'] else 'Meczup planlıyor · birazdan başlar')
                item['summary'] = ''
                item['deferred'] = not wait['tries']
    choice = None
    for item in result.values():
        # Eseri belirsiz soru: tek satır "son eser · başka eser · yeni eser / araştırma".
        if item['state'] in ('offered', 'undone', 'dismissed') and not item['work']:
            if choice is None:
                choice = meczup_routing.choice_payload(db)
            if len(choice['works']) > 1:
                item['choice'] = choice
    return result


ROOM_LABELS = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}


def progress(db, run):
    """M2: sohbetten başlayan işin canlı durumu (0 token): sohbet satırı bununla güncellenir.

    phase: running · awaiting (son paket sahipte) · approved · revising · blocked · stopped."""
    def has(table):
        return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())
    if not has('hierarchy_chains') or not has('personal_runs'):
        return None
    chain = db.execute('SELECT state,revision_round,supervisor FROM hierarchy_chains WHERE run=?', (run,)).fetchone()
    pr = db.execute('SELECT goal,state FROM personal_runs WHERE id=?', (run,)).fetchone()
    if not chain or not pr:
        return None
    rows = []
    if has('autonomous_goal_steps'):
        rows = db.execute('SELECT room,agent,status FROM autonomous_goal_steps WHERE goal=? ORDER BY position',
                          (pr['goal'],)).fetchall()
    done = sum(1 for r in rows if r['status'] == 'completed')
    total = len(rows)
    state = chain['state']
    if state == 'removed':
        return {'phase': 'stopped', 'text': 'Silindi · “geri al” dersen geri gelir'}
    if state in ('awaiting_owner_approval', 'awaiting_owner'):
        import chain_keeper
        if chain_keeper.result(db, run, chain['revision_round']):  # M26: sonucun kendisi sohbette
            return {'phase': 'awaiting', 'text': 'Sonuç sohbette · “düzelt”, “paylaş”, “teşekkürler” ya da “sil” de'}
        direct = chain['supervisor'] and chain['supervisor'] != 'Meczup'
        who = ROOM_LABELS.get(chain['supervisor'], chain['supervisor']) if direct else 'Meczup'
        return {'phase': 'awaiting', 'text': f'Son paket hazır · {who} onayını bekliyor · kararın Bugün’de'}
    if state == 'approved':
        return {'phase': 'approved', 'text': 'Onayladın · teslimler esere işlendi'}
    if state == 'product':  # L7 (Ö32): iç plan onay beklemez; şarkı/klip gelince kartı gelir
        return {'phase': 'product', 'text': 'Üretimde · şarkı/klip gelince kartı Bugün’de'}
    if state == 'blocked' or pr['state'] == 'blocked':
        reason = ''
        if has('stopped_runs'):
            sr = db.execute('SELECT reason,state,next_try FROM stopped_runs WHERE run=?', (run,)).fetchone()
            if sr:
                if sr['state'] == 'waiting':  # M26: sessiz yeniden deneme; ara haber yok, satırda görünür
                    import stopped_runs
                    if stopped_runs.model_waiting(sr['reason']):  # L4: tek satır, iş bekler
                        return {'phase': 'waiting_model', 'text': sr['reason'].rstrip('.') + '.'}
                    if stopped_runs.transient(sr['reason']):  # L4 (Ö15): teknik kod yok, tek tutum
                        return {'phase': 'waiting_model', 'text': QUOTA_LINE}
                    return {'phase': 'blocked', 'text': 'Takıldı · ' + sr['reason'] + ' · kendim yeniden deniyorum'}
                reason = sr['reason']
        return {'phase': 'blocked', 'text': 'Durdu · ' + (reason or 'nedeni Bugün’de')}
    if pr['state'] in ('stopped', 'cancelled', 'failed'):
        return {'phase': 'stopped', 'text': 'Durduruldu'}
    current = next((r for r in rows if r['status'] != 'completed'), None)
    where = (ROOM_LABELS.get(current['room'], current['room']) + (f" ({current['agent']})" if current['agent'] else '')
             if current else 'Meczup son paketi topluyor')
    step = f' · {done}/{total} aşama' if total else ''
    if (chain['revision_round'] or 1) > 1:  # tur 1 ilk çalışmadır; 2+ sahibin düzeltmesi
        return {'phase': 'revising', 'text': f"Düzeltme turu {chain['revision_round'] - 1} · {where}{step}"}
    return {'phase': 'running', 'text': f'Çalışıyor · {where}{step}'}


def stage_summary(stages, names):
    return ' → '.join(names.get(s['room'], s['room']) for s in stages)


def _short_summary(summary):
    """Sohbette tek satırlık özet: odalar ve sıra (kim kimi bekler iş satırında ve kartta). M2b: planı
    üstteki model kuramadıysa bu da söylenir ("Pro'ya ulaşılamadı … · plan ücretsiz Hydrogen ile kuruldu")."""
    parts = str(summary or '').split(' · ')
    notes = [p for p in parts[1:] if 'ulaşılamadı' in p or 'onaylı planını' in p or 'ile kuruldu' in p]
    return ' · '.join([parts[0], *notes])


def named_note(work_title):
    """Yol haritası 8: Atölye'nin verdiği ad, nerede görüleceği ve nasıl değişeceği. ADR-067: ad sözle değişir."""
    return (f'Bu işe “{work_title}” adını verdim; Eserler penceresinde görebilirsin. '
            'Adı uymadıysa söyle, değiştireyim.')


def _offer_question(summary):
    """L8: planın içinde sahibe soru varsa (M18-c oda önerisi: "…'yu da ekleyeyim mi?") cevapta kalır; plan ve
    model durumu kalmaz."""
    asks = [p.strip() for p in str(summary or '').split(' · ') if p.strip().endswith('?')]
    return (' '.join(asks) + ' ') if asks else ''


def launched_reply(work_title, summary, why='', waiting=False, deferred=False, kitap=False, kendi=False):
    if kitap:  # başlayamayacağı baştan belli: "başlıyorum, getireceğim" denmez
        return (f'İşi aldım ama şimdi başlayamam. “{work_title}” senin kitabından metin taşıyor; onu ücretsiz modele göndermem. '
                'Ücretli Gemini anahtarı ya da yerel model bağlanınca kendim başlar, sonucu buraya getiririm. ' + _offer_question(summary)).strip()
    import model_hali
    kapali = '' if kendi or waiting and not deferred else model_hali.bekleme()  # ADR-069: kota doluyken "başlıyorum" denmez
    if why == meczup_routing.NAMED_WHY:
        note = named_note(work_title)
        if kapali:
            return f'İşi aldım. {kapali} {note} Sonucu buraya getireceğim.'
        if deferred:
            return f'Tamam, başlıyorum. {note} Sonucu buraya getireceğim.'
        if waiting:
            return f'{note} {str(summary or "").strip()}. Bekleyeni istersen “Geri al” ile iptal et.'
        return (f'Tamam, işi başlattım. {note} {_offer_question(summary)}Sonucu buraya getireceğim. '
                'Yanlış anladıysam “Geri al”a dokun.')
    eser = f'{work_title} ({why})' if why else work_title
    if kapali:
        return f'İşi aldım. {kapali} Eser: {eser}. Sonucu buraya getireceğim.'
    if deferred:  # M13: plan arka planda kuruluyor; M26: ara rapor yok, sonuç buraya gelir
        return f'Tamam, başlıyorum. Eser: {eser}. Sonucu buraya getireceğim.'
    if waiting:
        return (f'Eser: {eser}. {str(summary or "").strip()}. Bekleyeni istersen “Geri al” ile iptal et.')
    # L8 (Ö13): sohbette plan ve model durumu yok (hangi odalar, Pro'ya ulaşılıp ulaşılamadığı iş satırında durur).
    return (f'Tamam, işi başlattım. Eser: {eser}. {_offer_question(summary)}Sonucu buraya getireceğim. '
            'Yanlış anladıysam “Geri al”a dokun.')


def ask_reply():
    return ('Bunu iş olarak başlatabilirim. “Başlat”a dokunursan işe adını ben veririm; '
            'istersen satırdan bir eser seç ya da sohbet olarak kalsın.')


def ask_first_reply():
    return 'Bunu iş olarak başlatabilirim; ayarın gereği önce soruyorum.'


def which_work_reply():
    return ('Hangi eser için başlatayım? “evet, Eşik” gibi eserin adını yaz ya da satırdan seç: '
            'son eser, başka eser ya da yeni eser / araştırma.')


# ------------------------------------------------------------------ ADR-074: Meczup'un kendi iş teklifi ve sahibin cevabı

_TEKLIF_FIIL = r'(?P<kok>ver|aç|başlat|hazırla|yaz|çiz|çıkar|üret|araştır|topla|derle|kayded|çevir|kurgula|tasarla)'
_TEKLIF = (re.compile(r'\b' + _TEKLIF_FIIL + r'y?[ae]y[ıi]m\s+m[ıi]\s*\?\s*$', re.I),
           re.compile(r'\b' + _TEKLIF_FIIL + r'm[ae]m[ıi]\s+ister\s+misin\s*\?\s*$', re.I))
_ODA_SOZU = re.compile(r'\b(?:oda\w*|atolye\w*|masasi\w*|sosyal medya\w*|ekip\w*|is olarak)\b')
_ONAY_SOZ = frozenset('evet evt olur tamam tamamdir aynen tabii tabi elbette hadi haydi ver ac baslat basla yap hazirla yaz ciz uret kaydet cikar arastir topla gonder hallet bitir'.split())
_ONAY_EK = frozenset('lan ya yahu be abi amk aq artik hizli hizlica hemen simdi lutfen bi bir an once ise isi iste bunu onu sunu bakalim sana dedim diyorum gitsin de da kardesim dostum canim guzel iyi'.split())
_SITEM = re.compile(r'\b(?:neden|niye|hala|daha)\b.*\b(?:baslat|basla|ac|ver|yap|hazirla|yaz)(?:il)?ma(?:din|di|mis|yor)\w*|\b(?:neden|niye|hala|daha)\b.*\bvermedin\b')


def teklif(answer):
    """Meczup'un cevabı bir iş teklifiyle bitiyorsa işin emir hâli ("… odalarına vereyim mi?" → "… odalarına ver"); değilse ''."""
    text = re.sub(r'[*_`]+', '', str(answer or '')).strip()
    last = (_sentences(text) or [''])[-1]
    found = next((m for m in (p.search(last) for p in _TEKLIF) if m), None)
    if not found or 'yoksa' in last.lower():
        return ''
    folded, kok = work_context.folded(last), found.group('kok')
    if not _ODA_SOZU.search(folded) and (work_context.folded(kok) in ('ver', 'ac', 'baslat', 'kayded') or not WORK_NOUNS.search(folded) and 'yazi' not in folded):
        return ''  # "pencereyi açayım mı", "anlatayım mı": iş değildir
    return last[:found.start('kok')] + ('kaydet' if kok.lower() == 'kayded' else kok)


def onay(message):
    """Az önceki teklife söylenen "ver", "aç lan artık", "tamam hadi": bütün sözleri onaydan ibaret. "Neden hâlâ başlatmadın?" da başla demektir."""
    folded = work_context.folded(str(message or '')).strip()
    if not folded or len(folded) > 120:
        return False
    if _SITEM.search(folded):
        return True
    words = re.findall(r'[a-z0-9]+', folded)
    return '?' not in folded and bool(words) and len(words) <= 8 and all(w in _ONAY_SOZ or w in _ONAY_EK for w in words) and any(w in _ONAY_SOZ for w in words)


def teklifim(db, message):
    """Son sözü iş teklifi olan Meczup'a sahip "ver" dediyse açılacak iş: {'goal', 'work'}; değilse None. Araya bildirim girebilir."""
    if not onay(message):
        return None
    row = db.execute("SELECT id,message,answer FROM meczup_conversation WHERE mode!='bildirim' ORDER BY created DESC,rowid DESC LIMIT 1").fetchone()
    order = teklif(row['answer']) if row else ''
    if not order or db.execute('SELECT 1 FROM meczup_chat_launches WHERE turn=?', (row['id'],)).fetchone():
        return None  # tura bağlı soru zaten var: o yol (pending_offer) yürür
    named = _match_work(work_context.folded(order), works_for(db))
    work = named['id'] if named else meczup_routing.chat_binding(db, message=order)['context_work']
    return {'goal': tarif(db, order), 'work': work}


def oda_turlari(db, work, room, agent, limit):
    turns = []
    for row in db.execute('SELECT message,replies FROM conversation WHERE work=? AND room=? AND agent=? ORDER BY created DESC,rowid DESC LIMIT ?',
                          (work, room, agent, limit)).fetchall()[::-1]:
        try:
            replies = json.loads(row['replies'] or '[]')
        except ValueError:
            replies = []
        turns.append({'message': row['message'], 'answer': '\n'.join(str(r.get('agent') or '') + ': ' + str(r.get('text') or '') for r in replies)})
    return turns


def tarif(db, order, son='', turlar=None):
    """İşin tarifi: ilk satır işin kendisi, altında konuşma (sahibin asıl ne istediği orada)."""
    if son and work_context.folded(son).strip(' .!') == work_context.folded(order).strip(' .!'):
        return order.strip()[:4000]  # söz zaten tam: önceki sohbet işe karışmaz
    rows = turlar if turlar is not None else [dict(r) for r in db.execute("SELECT message,answer FROM meczup_conversation WHERE mode!='bildirim' ORDER BY created DESC,rowid DESC LIMIT 4")][::-1]
    talk = conversation_goal([{**r, 'speaker': 'Meczup'} for r in rows if not onay(r['message'])] + ([{'message': son}] if son and not onay(son) else []))
    return (order.strip() + ('\n\n' + talk if talk else ''))[:4000]


# Açılmamış işe verilen söz: "… devreye alıyorum", "odalarına veriyorum", "işi başlattım", "taslaklar çıkmak üzere".
_BOS_VAAT = re.compile(r'\b(?:devreye aliyorum|(?:oda\w*|atolye\w*|medya\w*|ekib\w*|is\w*|calisma\w*)\W+(?:\w+\W+){0,2}(?:veriyorum|aciyorum|baslatiyorum|iletiyorum|aktariyorum))\b')
_INKAR = re.compile(r'\b(?:baslatma\w*|acma\w*|verme\w*|yok|degil|demis\w*|deyip|dedi\w*)\b')


def bos_vaat(answer):
    """Cevapta açılmamış bir iş açılmış gibi söyleniyorsa o cümle; "veriyorum demiştim ama açılmadı" itiraftır, sayılmaz."""
    for sentence in _sentences(re.sub(r'[*_`]+', '', str(answer or ''))):
        folded = work_context.folded(sentence)
        if '?' not in sentence and _BOS_VAAT.search(folded) and not _INKAR.search(folded):
            return sentence
    return ''


def pending_offer(db, son=False):
    """Son iki sohbet turundaki en yeni "İş olarak başlatayım mı?" sorusu (cevapsız kalanlar düşer). ``son``: yalnız son tur."""
    turns = [r[0] for r in db.execute("SELECT id FROM meczup_conversation WHERE mode!='bildirim' ORDER BY created DESC,id DESC LIMIT 2")]
    for turn in turns[:1 if son else 2]:
        row = db.execute("SELECT * FROM meczup_chat_launches WHERE turn=? AND state='offered'", (turn,)).fetchone()
        if row:
            return dict(row)
    return None


def accept(db, turn):
    db.execute("UPDATE meczup_chat_launches SET state='accepted',updated=? WHERE turn=? AND state='offered'",
               (studio.stamp(), turn))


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
    """Zinciri durdurur; teslim gelmemiş işler "Geri alındı" olur. Tek dokunuş, geri alınabilir.

    Her "Geri al" yanlış anlama olarak kaydedilir (``meczup_intent_misreads``)."""
    row = get(db, turn)
    if row['state'] == 'waiting':
        import meczup_planner
        meczup_planner.cancel(db, turn=turn, wait_id=row['run'][len(WAIT_PREFIX):])
        now = studio.stamp()
        db.execute("UPDATE meczup_chat_launches SET state='undone',updated=? WHERE turn=?", (now, turn))
        return {**for_turns(db, [turn])[turn], 'message': 'Geri alındı: bekleyen iş iptal edildi, başlamayacak.',
                'intent_state': intent_state(db), 'restore': []}
    if row['state'] != 'launched' or not row['run']:
        raise ValueError('Geri alınacak başlatılmış bir iş yok.')
    kept = stop_run(db, row['run'])
    return _finish_undo(db, turn, {**row, '_kept': kept})


def stop_run(db, run_id):
    """Bir zinciri durdurur; teslim gelmemiş oda işleri "Geri alındı" olur. Gelmiş teslim sayısını döner."""
    import autonomous_goals
    run = db.execute('SELECT * FROM personal_runs WHERE id=?', (run_id,)).fetchone()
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
        db.execute("UPDATE hierarchy_chains SET state='cancelled',updated=? WHERE run=?", (now, run_id))
        if run:
            import atelier_hierarchy
            atelier_hierarchy._log_event(db, run_id, run['work'], 'Sen', 'Meczup', 'owner_to_meczup',
                                         'owner_undo', 'Sahip sohbetten geri aldı; zincir durduruldu.')
    return kept


def _finish_undo(db, turn, row):
    kept = row.get('_kept', 0)
    now = studio.stamp()
    db.execute("UPDATE meczup_chat_launches SET state='undone',updated=? WHERE turn=?", (now, turn))
    record_misread(db, row)
    message = 'Geri alındı: zincir durdu, sonraki aşamalar çalışmayacak.'
    if kept:
        message += f' Gelmiş {kept} teslim silinmedi; eserde duruyor.'
    restore = [json.loads(r[0]) for r in db.execute(
        'SELECT old_row FROM meczup_chat_replacements WHERE anchor=? ORDER BY created', (turn,))]
    db.execute('DELETE FROM meczup_chat_replacements WHERE anchor=?', (turn,))
    for old in restore:  # başlatılmamış eski satırlar olduğu gibi döner; çalışanlar sunucuda yeniden başlatılır
        if old['state'] != 'launched':
            _restore_row(db, old)
    result = {**for_turns(db, [turn])[turn], 'message': message, 'intent_state': intent_state(db),
              'restore': [old for old in restore if old['state'] == 'launched']}
    return result


def _restore_row(db, old, run=None):
    db.execute('INSERT OR REPLACE INTO meczup_chat_launches'
               '(turn,intent,state,work,run,summary,goal,reason,created,updated,conversation) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (old['turn'], old['intent'], old['state'], old['work'], run if run is not None else old['run'],
                old['summary'], old['goal'], old['reason'], old['created'], studio.stamp(),
                old.get('conversation', 'meczup')))


def restored(db, old, launched):
    """Yerine yeni talimat geçen eski iş, tek "Geri al" ile yeniden başlatıldıktan sonra."""
    _restore_row(db, {**old, 'summary': launched['summary'], 'work': launched['work']}, run=launched['run'])


# ---- Mesajdan talimata (Talimata çevir / Derle) ----------------------------------------------

def room_key(work, room, agent):
    return f'room:{work}:{room}:{agent}'


def parse_conversation(value):
    value = str(value or 'meczup')
    if value == 'meczup':
        return {'kind': 'meczup'}
    parts = value.split(':')
    if len(parts) != 4 or parts[0] != 'room' or not parts[2]:
        raise ValueError('Sohbet kaynağı geçersiz.')
    return {'kind': 'room', 'work': parts[1], 'room': parts[2], 'agent': parts[3]}


def verify_items(db, conversation, items):
    """Seçilen mesaj ve parçaları kayıtlı sohbetle doğrular; zaman sırasıyla döner."""
    scope = parse_conversation(conversation)
    if not isinstance(items, list) or not 1 <= len(items) <= 16:
        raise ValueError('Sohbetten 1–16 mesaj ya da parça seç.')
    chosen = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Seçim geçersiz.')
        turn = studio.field(item, 'turn', 64)
        side = item.get('side')
        text = studio.field(item, 'text', 4000)
        if scope['kind'] == 'meczup':
            row = db.execute('SELECT message,answer,created FROM meczup_conversation WHERE id=?', (turn,)).fetchone()
            sources = {'message': row[0], 'answer': row[1]} if row else {}
            speaker = 'Sen' if side == 'message' else 'Meczup'
        else:
            row = db.execute('SELECT message,replies,created FROM conversation WHERE id=? AND work=? AND room=? '
                             'AND agent=?', (turn, scope['work'], scope['room'], scope['agent'])).fetchone()
            sources = {'message': row[0], 'answer': '\n\n'.join(r.get('text', '') for r in json.loads(row[1]))} if row else {}
            speaker = 'Sen' if side == 'message' else (scope['agent'] or 'Oda')
        if side not in ('message', 'answer') or not row or text not in sources[side]:
            raise ValueError('Seçilen metin kayıtlı sohbet mesajında bulunamadı.')
        entry = {'turn': turn, 'side': side, 'speaker': speaker, 'text': text, 'created': row[2]}
        if any(c['turn'] == turn and c['side'] == side and c['text'] == text for c in chosen):
            continue
        chosen.append(entry)
    order = {'message': 0, 'answer': 1}
    chosen.sort(key=lambda c: (c['created'], c['turn'], order[c['side']]))
    return chosen


def joined(items):
    """Model yokken derleme: parçalar sırayla birleşir (tek parça olduğu gibi kalır)."""
    if len(items) == 1:
        return items[0]['text'][:4000]
    return '\n\n'.join(c['text'] for c in items)[:4000]


def compile_prompt(items):
    body = '\n\n'.join(f"{c['speaker']}: {c['text']}" for c in items)
    return ('Sen Meczup\'sun. Aşağıda sahibinle sohbetinden seçilmiş mesajlar var. Sahibin ne yapılmasını '
            'istediğini tek, açık bir talimat olarak yaz: 2. kişi emir kipiyle, Türkçe, en çok 120 kelime. '
            'Seçimde olmayan yeni bir istek ekleme; eser adını ve önemli ayrıntıları koru. Yalnız talimatı yaz.\n\n'
            '<secilen_mesajlar>\n' + body[:6000] + '\n</secilen_mesajlar>')


def launched_rows(db, items):
    turns = sorted({c['turn'] for c in items})
    marks = ','.join('?' * len(turns))
    return [dict(r) for r in db.execute(f"SELECT * FROM meczup_chat_launches WHERE turn IN ({marks}) "
                                        "AND state='launched' AND run!=''", tuple(turns))]


def replace_note(rows):
    if not rows:
        return ''
    return ('Seçtiğin mesajlardan biri zaten bir iş başlatmıştı; bu talimat onun yerine geçer '
            '(eski zincir durur, tek “Geri al” ikisini de eski hâline döndürür).' if len(rows) == 1 else
            f'Seçtiğin mesajlar zaten {len(rows)} iş başlatmıştı; bu talimat onların yerine geçer '
            '(eski zincirler durur, tek “Geri al” hepsini eski hâline döndürür).')


def resolve_work(db, scope, goal, requested='', previous=(), focus='', work_choice=''):
    """Talimata çevir için eser: oda kapsamı → seçilen → adı geçen → yerine geçilen işin eseri →
    sohbet bağlamı → odak → tek eser; belirsizse tek satır soru (``WorkChoiceNeeded``).
    Boş dönüş "yeni eser aç" demektir (hiç eser yokken ya da "yeni eser / araştırma" seçilince)."""
    works = works_for(db)
    if scope['kind'] == 'room' and scope['work']:
        return scope['work']
    if requested:
        studio.work_row(db, requested)
        return requested
    if work_choice == 'last':
        last = meczup_routing.last_work(db)
        if last:
            return last['id']
    if work_choice in ('new', 'research'):
        return ''
    matched = _match_work(work_context.folded(goal), works)
    if matched:
        return matched['id']
    for row in previous:
        if row.get('work'):
            return row['work']
    return meczup_routing.choose_work(db, goal, focus=focus)['work']


def prepare_convert(db, conversation, items, text='', work='', focus='', work_choice=''):
    """Talimata çevir (salt okunur adım): seçimi doğrular, talimatı, hedef turu ve eseri bulur."""
    scope = parse_conversation(conversation)
    chosen = [c for c in verify_items(db, conversation, items) if c['side'] == 'message' or not durum_sozu(c['text'])]
    if not chosen:
        raise ValueError('Bu, Meczup’un kendi durumunu anlattığı söz; işe çevrilecek bir şey yok. İstediğin işi kendi sözünle yaz.')
    goal = str(text or '').strip()[:4000] or joined(chosen)
    if not goal:
        raise ValueError('Talimat boş olamaz.')
    previous = launched_rows(db, chosen)
    choice = work_choice if work_choice in ('last', 'new', 'research') else ''
    target = resolve_work(db, scope, goal, studio.field({'w': work}, 'w', 32, False), previous,
                          focus=focus, work_choice=choice)
    return {'scope': scope, 'conversation': str(conversation or 'meczup'), 'goal': goal, 'work': target,
            'anchor': chosen[-1]['turn'], 'previous': previous,
            'work_choice': '' if target else (choice or 'new')}


def commit_convert(db, plan, launched):
    """Yeni zincir başladıktan sonra: eski zincirleri durdurur (çift iş olmasın), saklar ve turu bağlar."""
    anchor, now = plan['anchor'], studio.stamp()
    keep = {}
    for row in plan['previous']:
        current = db.execute('SELECT * FROM meczup_chat_launches WHERE turn=?', (row['turn'],)).fetchone()
        if current and current['state'] == 'launched' and current['run']:
            stop_run(db, current['run'])
            keep[row['turn']] = dict(current)
    own = db.execute('SELECT * FROM meczup_chat_launches WHERE turn=?', (anchor,)).fetchone()
    if own and anchor not in keep:
        keep[anchor] = dict(own)
    db.execute('DELETE FROM meczup_chat_replacements WHERE anchor=?', (anchor,))
    for old_turn, row in keep.items():
        db.execute('INSERT OR REPLACE INTO meczup_chat_replacements VALUES(?,?,?,?)',
                   (anchor, old_turn, json.dumps(row, ensure_ascii=False), now))
        if old_turn != anchor:
            db.execute("UPDATE meczup_chat_launches SET state='replaced',updated=? WHERE turn=?", (now, old_turn))
    link(db, anchor, intent='convert', state='launched', work=launched['work'], run=launched['run'],
         summary=launched['summary'], goal=plan['goal'], reason='Sahip “Talimata çevir” dedi.',
         conversation=plan['conversation'])
    replaced = sum(1 for row in keep.values() if row['state'] == 'launched')
    return {**for_turns(db, [anchor])[anchor], 'replaced': replaced,
            'message': converted_reply(launched['work_title'], launched['summary'], replaced,
                                       launched.get('work_why', ''), waiting=bool(launched.get('waiting')))}


def converted_reply(work_title, summary, replaced, why='', waiting=False):
    eser = f'{work_title} ({why})' if why else work_title
    if waiting:
        return f'Eser: {eser}. {summary}. Yanlışsa “Geri al”.'
    text = f'İş başladı. Eser: {eser}. {_short_summary(summary)}.'
    if replaced:
        text += ' Önceki iş durdu; yerine bu geçti.'
    return text + ' Yanlışsa “Geri al”.'


def relaunch_payload(db, turn, work='', work_choice=''):
    """Sorulan ya da geri alınan turdan yeniden başlatma için launch_chain girdisi."""
    row = get(db, turn)
    if row['state'] not in ('offered', 'undone', 'dismissed'):
        raise ValueError('Bu tur zaten çalışan bir işe bağlı.')
    target = studio.field({'work': work}, 'work', 32, False) or row['work']
    scope = parse_conversation(row.get('conversation'))
    if scope['kind'] == 'room' and scope['work']:
        target = scope['work']
    choice = work_choice if work_choice in ('last', 'new', 'research') else ''
    if not target and choice == 'last':
        last = meczup_routing.last_work(db)
        target = last['id'] if last else ''
        choice = '' if target else 'new'
    manual = meczup_routing.manual_context(db) if not target and not choice else None
    if manual and manual['mode'] == 'work':
        target = manual['work']
    elif manual and manual['mode'] == 'new':
        choice = 'new'
    elif manual and manual['mode'] == 'free':
        choice = 'new'  # serbest sohbette sahip "Başlat" dedi: eski esere bağlanmaz, Atölye ad verir
    if not target and not choice:
        works = works_for(db)
        import anlama
        if len(works) == 1 and anlama.ayni_is(db, row['goal'], works[0]) is not False:  # A5
            target = works[0]['id']
        else:
            choice = 'new'  # yol haritası 8: belirsizse Atölye yeni esere kendisi ad verir
    if target:
        studio.work_row(db, target)
    return {'action': 'launch', 'route': 'meczup', 'work': target, 'brief': row['goal'],
            'title': row['goal'].splitlines()[0][:90] if row['goal'] else '',
            'conversation': row.get('conversation') or 'meczup', 'work_choice': choice}


def works_for(db):
    return meczup_routing.works_for(db)


def goal_from(message):
    return str(message or '').strip()[:4000]


# M17 (GEL-026-A3): "bunu görev olarak al", "konuştuklarımızı talimata çevir", "bu konuşmadan görev çıkar".
# Eskiden düzenlenecek bir görev formu açıyordu; şimdi son konuşmadan iş doğrudan başlar (iş → sonuç).
_CONVERT_SUBJECT = (r'(?:bunu|bu konusmayi|konustuklarimizi|konustugumuz konuyu|konusup kararlastirdigimiz seyi|'
                    r'kararlastirdigimizi|kararlastirdigimiz seyi|anlastigimiz konuyu|uzerinde anlastigimiz konuyu)')
_CONVERT = re.compile(r'^(?:' + _CONVERT_SUBJECT + r'\s+(?:bir\s+)?(?:talimat|gorev|is)\s+olarak\s+(?:al|kaydet|hazirla|baslat)'
                      r'|' + _CONVERT_SUBJECT + r'\s+(?:goreve|talimata|ise)\s+(?:donustur|cevir)'
                      r'|bu konusmadan\s+(?:bir\s+)?(?:talimat|gorev|is)\s+(?:cikar|hazirla|baslat))$')


def explicit_convert(message):
    """Sahip son konuşmanın işe dönüşmesini açıkça istedi mi? (0 token)"""
    folded = re.sub(r'[.!?…]+$', '', work_context.folded(str(message or '')).strip()).strip()
    return bool(folded) and len(folded) <= 120 and bool(_CONVERT.match(re.sub(r'\s+', ' ', folded)))


def conversation_goal(turns, limit=6):
    """Son turlardan işin talimatı (eski taslak metninin sırası; sahibin sözü önce)."""
    parts = []
    for turn in list(turns)[-limit:]:
        said = str(turn.get('message') or '').strip()
        answer = str(turn.get('answer') or '').strip()
        if said and not explicit_convert(said):
            parts.append('Sen: ' + said[:1400])
        if answer:
            parts.append(str(turn.get('speaker') or 'Cevap') + ': ' + answer[:1400])
    text = '\n'.join(parts).strip()
    return ('Konuşmada kararlaştırılan iş:\n' + text[-3900:])[:4000] if text else ''


def summary_json(stages):
    return json.dumps([s['room'] for s in stages])
