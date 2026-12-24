"""M18 · ajan ihtiyacını Meczup yönetir (sahip, 9 Aralık 2026, 0 token).

"Bir ihtiyaç varsa Meczup bana sorar; ben onaylarım, düzeltirim ya da reddederim, o da buna göre devam eder.
Odalar arası devir ve süreci Meczup yönetir."

* **İhtiyaç → Sahip** (``need``): ajan teslimi için sahipten gerçekten bir *malzeme* (kayıt, görsel, dosya, gerçek
  bir bilgi) ya da para harcayacak / geri alınamaz bir adım için *onay* gerekiyorsa yanıtının ilk satırına
  ``İHTİYAÇ → Sahip: …`` yazar ve teslimini yine varsayımla tam yazar. Aşama bekler (öteki odalar sürer); Meczup
  işin verildiği sohbete tek satır sorar ve aynı satır Bugün'e (M15) düşer. Sahibin doğal cevabı ya da eklediği
  dosya ajana gider, ajan teslimini yalnız bunun gerektirdiği yerde günceller; "hayır / gerek yok" denirse
  varsayımla sürer. Aşama başına bir hak; tercih, beğeni ya da plan onayı için kullanılmaz (M27 sürer).
* **Oda önerisi** (``room_offer``, M18-c): sahibin yolunda Meczup'un "…'yu da ekleyeyim mi?" önerisi.
"""
from __future__ import annotations

import json
import re

import workspace_tools as studio

ROOM_NAMES = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}
REPLY_DAYS = 7
# M22 / M21-b: zincire değil başka bir kayda bağlı sorular — kendi modülleri live/decline/reply verir.
OTHER = {'campaign_result': 'kampanya_sonuc', 'publication_link': 'elle_yayin',
         'cover_choice': 'kapak',  # GEL-026-C4: kapak son seçimi
         'mail_recipients': 'eposta_teslim',  # GEL-026-D1: e-postanın alıcıları
         'inner_silence': 'istasyon_isleri',  # GEL-026-D4: kayıt içi uzun sessizlik kısaltılsın mı
         'release_rights': 'hak_kapisi',  # yol haritası 27: yayından önce dış dosyanın kaynağı ve lisansı
         'book_text': 'kitap_metni',  # A9/C6: bu metin kitabından mı (cevaba kadar ücretsiz modele gitmez)
         'late_decision': 'karar_sorusu',  # açık not 33: model yokken söylenip sonradan sorulan karar
         'budget_overage': 'butce_asimi',  # L5: aylık model bütçesi doldu, aşımı Meczup sorar
         'backup_password': 'yedek_sorusu', 'backup_google': 'yedek_sorusu'}  # L9: gece yedeğinin eksiğini Meczup sorar


def _other(kind):
    import importlib
    return importlib.import_module(OTHER[kind]) if kind in OTHER else None
NEED_RULE = ("Teslimi tamamlamak için sahipten gerçekten bir MALZEME (ses kaydı, görsel, dosya, yalnız onun bildiği gerçek "
             "bir bilgi) ya da para harcayacak / geri alınamaz bir adım için ONAY gerekiyorsa, yanıtının İLK satırına yalnız "
             "'İHTİYAÇ → Sahip: <tek kısa istek>' yaz. Meczup sahibe sorar; cevap gelince teslimini güncellersin. Satırdan "
             "sonra teslimini ELİNDEKİYLE, makul varsayımla yine TAM yaz. Tercih, beğeni ya da plan onayı için kullanma; "
             "aşama başına tek hak.")
_FOLD = str.maketrans('İIıÇçĞğŞşÖöÜü', 'IIiCcGgSsOoUu')
_HEAD = re.compile(r'^IHTIYAC\s*(?:→|->|=>)?\s*(?:SAHIP\w*|SEN)?\s*:\s*')
_DENY = re.compile(r'^(hayır|hayir|yok|gerek yok|gerekmez|istemiyorum|istemem|vazgeç|vazgec|boş ?ver|bos ?ver|olmasın|'
                   r'olmasin|sen (karar ver|bil|seç|sec)|kendin (karar ver|seç|sec|bul)|varsayım|varsayim|eklemeyelim|'
                   r'ekleme|gerek görmüyorum|gerek gormuyorum)\b')
_YES = re.compile(r'^(evet|olur|ekle|tamam|peki|uygun|ok|okey|tabii|tabi|elbette|lütfen|lutfen|aynen)\b')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS run_needs(
        id TEXT PRIMARY KEY, kind TEXT NOT NULL, run TEXT NOT NULL, work TEXT NOT NULL,
        position INTEGER NOT NULL DEFAULT -1, ordinal INTEGER NOT NULL DEFAULT -1, generation TEXT NOT NULL DEFAULT '',
        room TEXT NOT NULL, agent TEXT NOT NULL DEFAULT '', text TEXT NOT NULL, conversation TEXT NOT NULL,
        notice TEXT NOT NULL DEFAULT '', state TEXT NOT NULL, answer TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL, updated TEXT NOT NULL)""")
    db.execute('CREATE INDEX IF NOT EXISTS run_needs_open ON run_needs(state,conversation,created)')


def fold(text):
    return ' '.join(str(text or '').replace('İ', 'i').replace('I', 'ı').lower().split())


def parse(answer):
    """Ajan yanıtının ilk satırındaki 'İHTİYAÇ → Sahip: …'. Yoksa None. Dönen: {'text', 'rest'}."""
    text = str(answer or '').strip()
    if not text:
        return None
    first, _, rest = text.partition('\n')
    head = first.strip().strip('*').strip()
    m = _HEAD.match(head.translate(_FOLD).upper())
    if not m:
        return None
    need = ' '.join(head[m.end():].split()).strip(' *')[:300]
    if len(need) < 3:
        return None
    return {'text': need, 'rest': rest.strip()}


def _label(room):
    return ROOM_NAMES.get(room, room)


def _goal(db, run_id):
    row = db.execute('SELECT g.goal FROM personal_runs r JOIN autonomous_goals g ON g.id=r.goal WHERE r.id=?',
                     (run_id,)).fetchone()
    text = ' '.join(str(row[0] if row else '').split())
    return (text[:70] + ('…' if len(text) > 70 else '')) if text else 'iş'


def _event(db, run, work, sender, recipient, layer, kind, note):
    import atelier_hierarchy
    atelier_hierarchy._log_event(db, run, work, sender, recipient, layer, kind, note)


def _ask(db, need_id, run_id, conversation, text):
    """Meczup'un tek satırı işin verildiği sohbete; Bugün'e ``items`` ile düşer."""
    import chain_voice
    notice = chain_voice.say(db, conversation, f'ihtiyac:{need_id}', text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need_id))
    return notice


# ------------------------------------------------------------------ (b) ihtiyaç → sahip

def open_need(db, root, run, position, operation, args, need):
    """Ajanın ihtiyacı: aşama sahibi bekler (ajanın güncelleme adımı 'owner' durumunda), Meczup sorar.
    Döner: kayıt kimliği ya da None (hak kullanıldıysa)."""
    initialize(db)
    meta = args.get('_stage_meta') or {}
    room = meta.get('room', '')
    agent = (args.get('_agent_step') or {}).get('agent') or meta.get('agent', '')
    label = _label(room)
    if db.execute("SELECT 1 FROM run_needs WHERE kind='need' AND run=? AND position=? AND generation=?",
                  (run['id'], position, operation['generation'])).fetchone():
        _event(db, run['id'], run['work'], label, 'Meczup', 'room_to_meczup', 'owner_need_skipped',
               f"İhtiyaç sorulmadı: {label} (aşama başına bir hak kullanıldı) · “{need['text'][:160]}” · "
               f"{label} varsayımıyla devam ediyor.")
        return None
    current = operation['ordinal']
    rows = [dict(r) for r in db.execute('SELECT ordinal,args,state FROM personal_tool_operations WHERE run=? AND position=?',
                                        (run['id'], position))]
    after = current
    for r in rows:  # odalar arası soru az önce eklendiyse ihtiyaç onun cevabından sonra gelir
        if r['ordinal'] > current and r['state'] == 'pending':
            a = json.loads(r['args'])
            if a.get('_room_question') or (a.get('_agent_step') or {}).get('role') == 'question_revision':
                after = max(after, r['ordinal'])
    for o in sorted((r['ordinal'] for r in rows if r['ordinal'] > after), reverse=True):
        db.execute('UPDATE personal_tool_operations SET ordinal=? WHERE run=? AND position=? AND ordinal=?',
                   (o + 1, run['id'], position, o))
    need_id = studio.identifier()
    step = dict(args.get('_agent_step') or {'agent': agent})
    step.update({'role': 'need_revision', 'feedback': ''})
    wait = {k: v for k, v in args.items() if k not in ('effective_prompt', 'prompt_snapshot')}
    wait.update({'prompt_snapshot': '', '_agent_step': step, 'chain_previous': True, '_owner_need': need_id})
    db.execute("INSERT INTO personal_tool_operations VALUES(?,?,?,?,?,'owner',0,'','',?)",
               (run['id'], position, after + 1, 'model_draft', json.dumps(wait, ensure_ascii=False, sort_keys=True),
                operation['generation']))
    import chain_keeper
    conversation = chain_keeper.conversation_of(db, run['id'])
    now = studio.stamp()
    db.execute('INSERT INTO run_needs(id,kind,run,work,position,ordinal,generation,room,agent,text,conversation,state,'
               "created,updated) VALUES(?,'need',?,?,?,?,?,?,?,?,?,'waiting',?,?)",
               (need_id, run['id'], run['work'], position, after + 1, operation['generation'], room, agent,
                need['text'], conversation, now, now))
    who = label + (f' ({agent})' if agent else '')
    _ask(db, need_id, run['id'], conversation,
         f"{who} “{_goal(db, run['id'])}” için senden şunu istiyor: {need['text']} "
         "Cevabını yaz ya da dosyayı ekle; gerek yoksa varsayımla sürdürür.")
    _event(db, run['id'], run['work'], label, 'Meczup', 'room_to_meczup', 'owner_need',
           f"İhtiyaç: {who} → Meczup → Sen · “{need['text'][:200]}”")
    return need_id


def _live(db, need):
    """Kayıt hâlâ cevap bekliyor mu (zincir çalışıyor, bekleyen adım yerinde)."""
    if need['state'] != 'waiting':
        return False
    if need['kind'] in OTHER:  # M22 / M21-b: zincire değil kampanyaya / gönderiye bağlı
        return _other(need['kind']).live(db, need)
    chain = db.execute('SELECT state FROM hierarchy_chains WHERE run=?', (need['run'],)).fetchone()
    if not chain or chain['state'] != 'running':
        return False
    if need['kind'] == 'need':
        return bool(db.execute("SELECT 1 FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=? "
                               "AND state='owner'", (need['run'], need['position'], need['ordinal'])).fetchone())
    return True


def waiting(db, work='', conversation=None):
    """Cevap bekleyen kayıtlar (en yeni önce)."""
    if not _has(db, 'run_needs'):
        return []
    import memory_layers
    since = memory_layers.stamp(memory_layers.now() - memory_layers.timedelta(days=REPLY_DAYS))
    sql = "SELECT * FROM run_needs WHERE state='waiting' AND created>=?"
    params = [since]
    if work:
        sql += ' AND work=?'
        params.append(work)
    if conversation is not None:
        sql += ' AND conversation=?'
        params.append(conversation)
    rows = [dict(r) for r in db.execute(sql + ' ORDER BY created DESC LIMIT 30', params)]
    return [r for r in rows if _live(db, r)]


def _finish(db, need, state, answer=''):
    db.execute('UPDATE run_needs SET state=?,answer=?,updated=? WHERE id=?',
               (state, str(answer or '')[:1500], studio.stamp(), need['id']))


def answer(database, root, need_id, text, *, wake=None, via='sohbet'):
    """Sahibin cevabı (yazı ya da eklediği dosya): ajanın güncelleme adımı çalışmaya açılır."""
    import atelier_hierarchy
    text = ' '.join(str(text or '').split())[:1500]
    if not text:
        raise ValueError('Cevap boş.')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        need = db.execute("SELECT * FROM run_needs WHERE id=? AND kind='need'", (need_id,)).fetchone()
        if not need or not _live(db, dict(need)):
            raise ValueError('Bu istek artık cevap beklemiyor.')
        need = dict(need)
        run = dict(db.execute('SELECT * FROM personal_runs WHERE id=?', (need['run'],)).fetchone())
        op = db.execute('SELECT args FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=?',
                        (need['run'], need['position'], need['ordinal'])).fetchone()
        args = json.loads(op['args'])
        step = dict(args['_agent_step'])
        step['feedback'] = text
        contract = json.loads(run['contract'])
        total = db.execute('SELECT COUNT(*) FROM autonomous_goal_steps WHERE goal=?', (run['goal'],)).fetchone()[0]
        args['prompt_snapshot'] = atelier_hierarchy._specialist_prompt(
            db, run['work'], args.get('_stage_meta') or {}, contract.get('goal', ''), need['position'], total,
            revision_note=args.get('revision_note', ''), root=root, agent_step=step)
        args['_agent_step'] = step
        db.execute("UPDATE personal_tool_operations SET args=?,state='pending' WHERE run=? AND position=? AND ordinal=?",
                   (json.dumps(args, ensure_ascii=False, sort_keys=True), need['run'], need['position'], need['ordinal']))
        _finish(db, need, 'answered', text)
        label = _label(need['room'])
        _event(db, need['run'], need['work'], 'Sen', label, 'meczup_to_room', 'owner_need_answer',
               f"Cevap ({via}): Sen → Meczup → {label} · “{text[:200]}”")
    if wake is not None:
        wake.set()
    return f"Tamam, ilettim; {label} teslimini buna göre güncelliyor."


def kind_of(database, need_id):
    with database() as db:
        initialize(db)
        row = db.execute('SELECT kind FROM run_needs WHERE id=?', (need_id,)).fetchone()
    return row[0] if row else ''


def decline(database, need_id, *, wake=None, via='sohbet'):
    """“hayır / gerek yok”: güncelleme adımı düşer, ajanın varsayımlı teslimi sürer."""
    other = _other(kind_of(database, need_id))  # M22 / M21-b
    if other:
        return other.decline(database, need_id, via=via)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        need = db.execute('SELECT * FROM run_needs WHERE id=?', (need_id,)).fetchone()
        if not need or not _live(db, dict(need)):
            raise ValueError('Bu istek artık cevap beklemiyor.')
        need = dict(need)
        label = _label(need['room'])
        if need['kind'] == 'need':
            db.execute("DELETE FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=? AND state='owner'",
                       (need['run'], need['position'], need['ordinal']))
            _finish(db, need, 'declined')
            _event(db, need['run'], need['work'], 'Sen', label, 'meczup_to_room', 'owner_need_answer',
                   f"Cevap ({via}): gerek yok · {label} varsayımıyla sürdürüyor.")
            reply = f'Tamam; {label} varsayımıyla sürdürüyor.'
        else:
            _finish(db, need, 'declined')
            _event(db, need['run'], need['work'], 'Sen', 'Meczup', 'owner_to_meczup', 'room_offer_answer',
                   f"Öneri ({via}): {label} eklenmedi.")
            reply = 'Tamam, eklemiyorum.'
    if wake is not None:
        wake.set()
    return reply


def _addressed(db, need):
    """Sahibin bu mesajı bu kayda mı cevap: Meczup'un sorusu sohbetin son turu. Oda önerisinde soru, işi başlatan
    sohbet turunun plan satırındadır ("…'yu da ekleyeyim mi?")."""
    import chain_voice
    if need['notice'] and chain_voice.latest_turn(db, need['conversation']) == need['notice']:
        return True
    if need['kind'] != 'room_offer' or not _has(db, 'meczup_chat_launches') or not _has(db, 'meczup_conversation'):
        return False
    link = db.execute('SELECT turn FROM meczup_chat_launches WHERE run=? ORDER BY updated DESC LIMIT 1',
                      (need['run'],)).fetchone()
    latest = db.execute('SELECT id FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()
    return bool(link and latest and link[0] == latest[0])


def reply(database, root, message, conversation, *, wake=None, add_room=None, youtube=None):
    """Sohbette sahibin cevabı (0 token) → tek satır ya da None (sohbet olağan akar).

    Yalnız Meczup'un sorusu sohbetin son turuysa yakalanır; soru cümlesi (?) yakalanmaz."""
    text = str(message or '').strip()
    low = fold(text)
    if not low or low.endswith('?') or len(text) > 4000:
        return None
    with database() as db:
        initialize(db)
        open_needs = waiting(db, conversation=conversation)
        need = next((n for n in open_needs if _addressed(db, n)), None)
        if not need:  # GEL-026-C4: soru son söz değilken de açıkça ona verilen cevap (ör. "kapak 2")
            need = next((n for n in open_needs if n['kind'] in OTHER and hasattr(_other(n['kind']), 'explicit')
                         and _other(n['kind']).explicit(text)), None)
    if not need:
        return None
    if need['kind'] in OTHER:  # M22: onay · düzeltme · hayır · tutar — M21-b: gönderinin bağlantısı
        extra = {'youtube': youtube} if youtube else {}
        if need['kind'] in ('cover_choice', 'inner_silence'):
            extra['root'] = root
        return _other(need['kind']).reply(database, need['id'], text, **extra)
    if need['kind'] == 'room_offer':
        if _DENY.match(low):
            return decline(database, need['id'], wake=wake)
        if _YES.match(low) and add_room is not None:
            return add_room(need['id'])
        return None
    if _DENY.match(low) and len(low.split()) <= 8:
        return decline(database, need['id'], wake=wake)
    return answer(database, root, need['id'], text, wake=wake)


def answer_file(database, root, work, names, *, wake=None):
    """Sohbete eklenen dosya bekleyen bir malzeme isteğinin cevabıdır (aynı eser, Meczup sohbeti). Tek satır ya da None."""
    with database() as db:
        initialize(db)
        need = next((n for n in waiting(db, work=work) if n['kind'] == 'need'), None)
    if not need:
        return None
    listed = ', '.join(str(n) for n in names)[:300]
    try:
        return answer(database, root, need['id'], f'Sahip dosya ekledi: {listed} (eserin dosyalarında).', wake=wake,
                      via='dosya')
    except ValueError:
        return None


def items(db, work=''):
    """Bugün (M15) ve telefon Onay için satırlar."""
    out = []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')} if _has(db, 'works') else {}
    for need in waiting(db, work=work):
        label = _label(need['room'])
        if need['kind'] == 'late_decision':
            out.append(_other(need['kind']).satir(db, need, titles.get(need['work'], '')))
            continue
        if need['kind'] == 'campaign_result':  # M22: Meczup'un yazdığı kampanya sonucu
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                        'work_title': titles.get(need['work'], ''), 'title': need['text'][:160],
                        'from': label + (f" ({need['agent']})" if need['agent'] else ''),
                        'question': 'Meczup sonucu yazdı', 'created': need['created'], 'goal': 'Kampanya sonucu',
                        'apply_label': 'Onayla', 'needs_answer': False, 'optional_answer': True})
            continue
        if need['kind'] == 'publication_link':  # M21-b: elle yayımlanan gönderinin bağlantısı
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                        'work_title': titles.get(need['work'], ''), 'title': need['text'][:160], 'from': 'Meczup',
                        'question': 'Senden istiyor', 'created': need['created'], 'goal': 'Elle yayın',
                        'apply_label': 'Bağlantıyı kaydet', 'needs_answer': True})
            continue
        if need['kind'] == 'mail_recipients':  # GEL-026-D1: e-postanın alıcıları (adres yazılır)
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                        'work_title': titles.get(need['work'], ''), 'title': need['text'][:160], 'from': 'Meczup',
                        'question': 'Meczup soruyor', 'created': need['created'], 'goal': _goal(db, need['run']),
                        'apply_label': 'Adresleri kaydet', 'needs_answer': True})
            continue
        if need['kind'] == 'release_rights':  # yol haritası 27: yayın öncesi hak kapısı
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                        'work_title': titles.get(need['work'], ''), 'title': need['text'][:160], 'from': 'Meczup',
                        'question': 'Meczup soruyor', 'created': need['created'], 'goal': 'Yayın öncesi kaynak',
                        'apply_label': 'Kaynağı kaydet', 'needs_answer': True})
            continue
        if need['kind'] == 'budget_overage':  # L5: aşımı Meczup sorar; boş onay önerilen tutarı açar
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': '',
                        'work_title': '', 'title': need['text'][:160], 'from': 'Meczup',
                        'question': 'Meczup soruyor', 'created': need['created'], 'goal': 'Model bütçesi',
                        'apply_label': f"{need['answer'] or 5} $ aç", 'needs_answer': False,
                        'optional_answer': True})
            continue
        if need['kind'] == 'book_text':  # A9/C6: "Hayır" yalnız sorulan metni ücretsiz modele açar
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                        'work_title': titles.get(need['work'], ''), 'title': need['text'][:200], 'from': 'Meczup',
                        'question': 'Meczup soruyor', 'created': need['created'], 'goal': 'Kitap koruması',
                        'apply_label': 'Evet, kitabımdan', 'needs_answer': False})
            continue
        if need['kind'] in ('backup_password', 'backup_google'):  # L9: gizli kutu / Google'ı bağla (yalnız tablette)
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': '',
                        'work_title': '', 'title': need['text'][:300], 'from': 'Meczup',
                        'question': 'Meczup soruyor', 'created': need['created'], 'goal': 'Gece yedeği',
                        'apply_label': 'Parolayı kaydet' if need['kind'] == 'backup_password' else 'Google’ı bağla',
                        'needs_answer': False, 'tablet_only': True})
            continue
        if need['kind'] == 'inner_silence':  # GEL-026-D4: kaydın içine yalnız sahibin "evet"iyle dokunulur
            out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                        'work_title': titles.get(need['work'], ''), 'title': need['text'][:160], 'from': 'Meczup',
                        'question': 'Meczup soruyor', 'created': need['created'], 'goal': 'Kayıt içi sessizlik',
                        'apply_label': 'Kısalt', 'needs_answer': False})
            continue
        out.append({'kind': 'owner_need', 'id': need['id'], 'need_kind': need['kind'], 'work': need['work'],
                    'work_title': titles.get(need['work'], ''), 'title': need['text'][:160],
                    'from': label + (f" ({need['agent']})" if need['agent'] else ''),
                    'question': 'Senden istiyor' if need['kind'] == 'need' else 'Meczup soruyor',
                    'created': need['created'], 'goal': _goal(db, need['run']),
                    'apply_label': 'Cevabı gönder' if need['kind'] == 'need' else 'Ekle',
                    'needs_answer': need['kind'] == 'need'})
    return out


# ------------------------------------------------------------------ (c) oda önerisi (M18)

OFFER_DELAY_SECONDS = 30


def _rooms_of(need):
    return [r for r in str(need['room'] or '').split(',') if r]


def open_offer(db, run_id, work, suggestion, rooms, chain_rooms):
    """Plan satırındaki "…'yu da ekleyeyim mi?" önerisi kayda geçer (Bugün + sohbet). Döner: kimlik ya da None."""
    import owner_path
    initialize(db)
    rooms = [r for r in rooms if r in ROOM_NAMES]
    if not rooms:
        rooms = (owner_path.extract(suggestion) or {}).get('rooms') or []
    rooms = [r for r in dict.fromkeys(rooms) if r not in chain_rooms][:2]
    if not rooms:
        return None
    now = studio.stamp()
    offer_id = studio.identifier()
    db.execute("INSERT INTO run_needs(id,kind,run,work,room,text,conversation,state,created,updated) "
               "VALUES(?,'room_offer',?,?,?,?,'meczup','waiting',?,?)",
               (offer_id, run_id, work, ','.join(rooms), ' '.join(str(suggestion).split())[:200], now, now))
    return offer_id


def post_offers(db, now=None):
    """Sohbetten başlamayan iş (telefon talimatı, Bugün) için öneri Meczup sohbetine tek satır düşer (0 token).
    Sohbetten başlayan işte soru zaten başlatma turunun plan satırında."""
    if not _has(db, 'run_needs'):
        return 0
    import memory_layers
    limit = memory_layers.stamp((now or memory_layers.now()) - memory_layers.timedelta(seconds=OFFER_DELAY_SECONDS))
    posted = 0
    for need in [dict(r) for r in db.execute("SELECT * FROM run_needs WHERE kind='room_offer' AND state='waiting' "
                                             "AND notice='' AND created<=?", (limit,))]:
        if not _live(db, need):
            continue
        linked = _has(db, 'meczup_chat_launches') and db.execute(
            'SELECT 1 FROM meczup_chat_launches WHERE run=?', (need['run'],)).fetchone()
        if linked:
            db.execute("UPDATE run_needs SET notice='sohbet' WHERE id=?", (need['id'],))
            continue
        if _ask(db, need['id'], need['run'], need['conversation'], f"“{_goal(db, need['run'])}” için: {need['text']}"):
            posted += 1
    return posted


def add_room(database, root, need_id, *, api_key='', default_gemini_model='', model_resolver=None, wake=None):
    """“evet / ekle”: önerilen oda çalışan zincire eklenir (önceki adımlar kapanmaz)."""
    import atelier_hierarchy
    import owner_path
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        need = db.execute("SELECT * FROM run_needs WHERE id=? AND kind='room_offer'", (need_id,)).fetchone()
        if not need or need['state'] != 'waiting':
            raise ValueError('Bu öneri artık beklemiyor.')
        need = dict(need)
        if not _live(db, need):
            _finish(db, need, 'expired')
            raise ValueError('İş o arada bitti; oda eklenmedi.')
        added, waits = [], []
        for room in _rooms_of(need):
            result = atelier_hierarchy.add_stage(db, root, need['run'], room, need['text'], api_key=api_key,
                                                 default_gemini_model=default_gemini_model, model_resolver=model_resolver)
            added.append(_label(room))
            waits = result['waits'] or waits
        _finish(db, need, 'added')
        _event(db, need['run'], need['work'], 'Sen', 'Meczup', 'owner_to_meczup', 'room_offer_answer',
               f"Öneri: {', '.join(added)} eklendi.")
    if wake is not None:
        wake.set()
    acc = owner_path.accusative(added[-1])
    names = ' ve '.join(added[:-1] + [acc])
    tail = f"{', '.join(waits)} bitince başlıyor." if waits else 'ötekilerle aynı anda çalışıyor.'
    return f"Tamam, {names} {owner_path._also(acc)} ekledim; {tail}"
