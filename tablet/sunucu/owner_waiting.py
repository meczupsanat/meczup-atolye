"""M15 — sahibi bekleyen her şey sohbete bağlı kalmasın (sahip, 5 Aralık 2026 16:01).

"İşi verdikten sonra başka sohbete geçmiş, sohbeti ya da ekranı kapatmış olabilirim; onaya da gelmesi gerekmez mi?"
Burada (0 token, yerel):

* **Sohbetteki sorular Onay'a da düşer.** "İş olarak başlatayım mı?" ve "Hangi eser için?" yalnız sohbet satırındaydı;
  sohbet kapanınca sessizce bekliyordu. Artık Bugün'de "Onay bekliyor" altında ve telefonda Onay'da tek satır:
  Başlat / Sohbet olarak kalsın (eser belirsizse eser seçimi). Kaynak aynı kayıt (``meczup_chat_launches``):
  hangi yerden cevaplanırsa öteki kendiliğinden kapanır. Son ``OFFER_DAYS`` günün soruları gelir; daha eskisi
  sohbette kalır (cevap verilmeyen soru zaten hiçbir şey başlatmaz).
* **Plan bekliyor** (M2b) Bugün'de "Kuyrukta ve yürüyen" altında tek satır (karar istemez) + Geri al.
* **Bildirim:** sahibin kararını bekleyen yeni bir şey olunca (son paket, oda sorusu, sohbet sorusu, duran iş,
  karakter önerisi, paylaşım/yorum/yayın onayı, Suno'da yanıt, Flow'da üretim…) tablette Android bildirimi;
  telefonda sekme başlığında sayı ve güvenli bağlantıda tarayıcı bildirimi. Bilgi amaçlı haber (plan kuruldu,
  iş başladı) ve kendiliğinden yeniden denenecek duran iş bildirim olmaz. Sahip Atölye'ye bakarken (tablette
  uygulama önde ya da telefonda sayfa açık) bildirim gelmez; o an görülenler sonradan da bildirilmez.
"""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

OFFER_DAYS = 3
PRESENCE_SECONDS = 25
_presence = {'phone': 0.0}
_lock = threading.Lock()

ROOM_LABELS = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _when(stamp):
    import meczup_self
    return meczup_self.tr_time(stamp)


def _title(text, limit=90):
    line = ' '.join(str(text or '').split())
    return line[:limit].rstrip() + ('…' if len(line) > limit else '') if line else 'Sohbetteki talimat'


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS owner_notice_seen(
        key TEXT PRIMARY KEY, seen TEXT NOT NULL, notified INTEGER NOT NULL DEFAULT 0)''')


# ---- Sohbetteki sorular --------------------------------------------------------------------------

def _gecildi(db, row, scope):
    """ADR-070: sahip sorudan sonra aynı sohbette başka söz söylediyse soru geçilmiştir; sohbette durur, onayda birikmez.
    Arkadan gelen söz de iş sorusu açtıysa geçilmiş sayılmaz: art arda istenen iki işin ikisi de bekler."""
    yeni_is = ' AND id NOT IN (SELECT turn FROM meczup_chat_launches WHERE reason!=?)'
    import tekrar
    if scope['kind'] == 'meczup':
        return bool(_has(db, 'meczup_conversation') and db.execute(
            "SELECT 1 FROM meczup_conversation WHERE mode!='bildirim' AND id!=? AND created>(SELECT created FROM meczup_conversation WHERE id=?)" + yeni_is, (row['turn'], row['turn'], tekrar.NEDEN)).fetchone())
    return bool(_has(db, 'conversation') and db.execute(
        "SELECT 1 FROM conversation WHERE work=? AND room=? AND agent=? AND message!='' AND id!=? AND created>(SELECT created FROM conversation WHERE id=?)" + yeni_is,
        (scope['work'], scope['room'], scope['agent'], row['turn'], row['turn'], tekrar.NEDEN)).fetchone())


def chat_questions(db, work='', now=None):
    """Cevap bekleyen sohbet soruları ("İş olarak başlatayım mı?", eser belirsizse "Hangi eser için?")."""
    if not _has(db, 'meczup_chat_launches'):
        return []
    import meczup_intent
    import meczup_routing
    import tekrar
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=OFFER_DAYS)).isoformat()
    rows = db.execute("SELECT * FROM meczup_chat_launches WHERE state='offered' AND created>=? AND reason!=? "  # B11: iş yapılmış, bekleyen yok
                      "ORDER BY created DESC LIMIT 20", (since, tekrar.NEDEN)).fetchall()
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')} if _has(db, 'works') else {}
    choice = None
    out = []
    for row in rows:
        if work and row['work'] != work:
            continue
        try:
            scope = meczup_intent.parse_conversation(row['conversation'])
        except ValueError:
            continue
        if _gecildi(db, row, scope):
            continue
        source = ('Meczup sohbeti' if scope['kind'] == 'meczup'
                  else ROOM_LABELS.get(scope['room'], scope['room']) + ' sohbeti')
        item = {'kind': 'chat_offer', 'id': row['turn'], 'work': row['work'], 'work_title': titles.get(row['work'], ''),
                'title': _title(row['goal']), 'goal': str(row['goal'] or '')[:1600], 'from': source,
                'when': _when(row['created']), 'created': row['created'], 'question': 'İş olarak başlatayım mı?'}
        if not row['work'] and not (scope['kind'] == 'room' and scope['work']):
            if choice is None:
                choice = meczup_routing.choice_payload(db)
            if len(choice['works']) > 1:
                item['choice'] = choice
                item['question'] = 'Hangi eser için başlatayım?'
        out.append(item)
    return out


def plan_waits(db, work=''):
    """M2b: modele ulaşılamadığı için planı bekleyen işler (karar istemez; Geri al iptal eder)."""
    if not _has(db, 'meczup_plan_waits'):
        return []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')} if _has(db, 'works') else {}
    out = []
    for row in db.execute("SELECT * FROM meczup_plan_waits WHERE state='waiting' ORDER BY created DESC LIMIT 20"):
        try:
            payload = json.loads(row['payload'])
        except ValueError:
            payload = {}
        target = row['work'] or str(payload.get('work') or '')
        if work and target != work:
            continue
        goal = payload.get('goal') or payload.get('brief') or payload.get('instruction') or payload.get('title') or ''
        out.append({'kind': 'plan_wait', 'id': row['id'], 'turn': row['turn'], 'work': target,
                    'work_title': titles.get(target, ''), 'title': _title(goal), 'created': row['created'],
                    'note': str(row['note'] or '')[:200], 'next_try': _when(row['next_try'])})
    return out


def cancel_wait(db, wait_id):
    """Telefon talimatı ya da "Meczup'a ver" ile gelen bekleyen iş (sohbet turu yoksa) Bugün'den iptal edilir."""
    import meczup_planner
    row = meczup_planner.get_wait(db, wait_id)
    if not row or row['state'] != 'waiting':
        raise ValueError('Bu iş artık plan beklemiyor.')
    if row['turn']:
        import meczup_intent
        return meczup_intent.undo(db, row['turn'])
    meczup_planner.cancel(db, wait_id=wait_id)
    return {'ok': True, 'message': 'Geri alındı: bekleyen iş iptal edildi, başlamayacak.'}


def stopped_decisions(db):
    """Duran ve sahibin kararını bekleyen işler (kendiliğinden yeniden denenecek olanlar hariç)."""
    if not (_has(db, 'hierarchy_chains') and _has(db, 'personal_runs')):
        return []
    import chain_voice
    import stopped_runs
    stopped_runs.initialize(db)
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')} if _has(db, 'works') else {}
    out = []
    for row in db.execute("""SELECT c.run,c.work,c.goal,c.updated,p.error,sr.state AS sr_state,sr.reason
            FROM hierarchy_chains c JOIN personal_runs p ON p.id=c.run LEFT JOIN stopped_runs sr ON sr.run=c.run
            WHERE c.state='running' AND p.state='blocked' ORDER BY c.updated DESC LIMIT 20"""):
        if row['sr_state'] in ('waiting', 'resumed'):
            continue  # kendim yeniden deneyeceğim: karar istemez
        out.append({'kind': 'stopped', 'id': row['run'], 'work': row['work'], 'work_title': titles.get(row['work'], ''),
                    'title': _title(chain_voice._goal_text(db, row['goal'])), 'created': row['updated'],
                    'reason': row['reason'] or stopped_runs.reason_text(row['error'])})
    return out


# ---- İnşirah: yarım iş birikince yeni öneri durur (B1, ADR-030 madde 8) ----------------------------

YARIM_ESIK = 5  # GEL-027 §5: bu kadar yarım iş varken Atölye yenisini önermez


def yarim_isler(db):
    """Süren, duran, plan bekleyen ve sahibin cevabını bekleyen işler ile cevaplanmamış öneriler; en eskisi başta."""
    out = []
    if _has(db, 'hierarchy_chains'):
        import anlama
        out = [{'ad': anlama.is_adi(db, r['run']), 'bekliyor': r['state'] != 'running', 'created': r['updated']} for r in db.execute(
            "SELECT run,state,updated FROM hierarchy_chains WHERE state IN ('running','awaiting_owner_approval','awaiting_owner')")]
    out += [{'ad': w['title'], 'bekliyor': False, 'created': w['created']} for w in plan_waits(db)]
    if _has(db, 'trend_project_pitches'):
        out += [{'ad': r['title'], 'bekliyor': True, 'oneri': True, 'created': r['created']}
                for r in db.execute("SELECT title,created FROM trend_project_pitches WHERE state='pending'")]
    return sorted(out, key=lambda i: i['created'])


def oneri_dursun(db):
    """Atölye kendiliğinden yeni iş önermesin mi? Gündem izleme, paylaşım ve sahibin verdiği iş buna bakmaz."""
    return len(yarim_isler(db)) >= YARIM_ESIK


def bekleyeni_hatirlat(db, now=None):
    """Bir öneri tutulunca Meczup bekleyen işleri söyler: günde en çok bir kez, sahip önceki hatırlatmadan sonra bir şey
    yazmadıysa hiç."""
    import chain_voice
    import vade
    now = now or datetime.now(timezone.utc)
    items = yarim_isler(db)
    waits, offers = [i for i in items if i['bekliyor'] and not i.get('oneri')], sum(bool(i.get('oneri')) for i in items)
    if not waits and not offers or not _has(db, 'meczup_conversation'):
        return False
    last = db.execute("SELECT MAX(created) FROM meczup_conversation WHERE model=?", (HATIRLATMA,)).fetchone()[0]
    if last and (last >= (now - timedelta(days=1)).isoformat() or not db.execute(
            "SELECT 1 FROM meczup_conversation WHERE mode!='bildirim' AND created>? LIMIT 1", (last,)).fetchone()):
        return False

    def line(item):
        days = (vade.today(now) - vade.today(datetime.fromisoformat(item['created']))).days
        return f"“{studio.clip(item['ad'], 70)}”" + (f' ({days} gündür)' if days > 0 else '')
    more = f' ve {len(waits) - 4} tane daha' if len(waits) > 4 else ''
    asks = [f"Senden cevap bekleyenler: {', '.join(line(i) for i in waits[:4])}{more}."] if waits else []
    asks += [f"Kararını bekleyen {offers} önerim {'de ' if waits else ''}var."] if offers else []
    return chain_voice.post(db, 'yarim:' + now.isoformat(), f'Masada {len(items)} yarım iş var; önce bunlar bitsin diye yeni iş önermiyorum. '
                            f"{' '.join(asks)} Gündeme bakmayı ve paylaşımları "
                            'sürdürüyorum; senin vereceğin iş de beklemez.', kind=HATIRLATMA)


HATIRLATMA = 'hatirlatma'


# ---- Bildirim ------------------------------------------------------------------------------------

def decisions(db):
    """Sahibin kararını bekleyen her şey: (anahtar, kimden, başlık). Bildirim ve sayaç için tek kaynak."""
    out = []

    def add(key, source, title):
        out.append({'key': key, 'from': source, 'title': _title(title, 80)})

    for item in chat_questions(db):
        add('soru:' + item['id'], item['from'], item['question'] + ' ' + item['title'])
    try:  # M18: ajanın ihtiyacı ve Meczup'un oda önerisi
        import meczup_ihtiyac
        for item in meczup_ihtiyac.items(db):
            add('ihtiyac:' + item['id'], item['from'], item['title'])
    except Exception:
        pass
    for item in stopped_decisions(db):
        add('durdu:' + item['id'], 'Meczup', 'Durdu: ' + item['title'])
    if _has(db, 'hierarchy_chains'):
        for row in db.execute("SELECT run,goal,supervisor,work FROM hierarchy_chains "
                              "WHERE state IN ('awaiting_owner_approval','awaiting_owner')"):
            import chain_voice
            direct = row['supervisor'] and row['supervisor'] != 'Meczup'
            add('paket:' + row['run'], ROOM_LABELS.get(row['supervisor'], row['supervisor']) if direct else 'Meczup',
                'Son paket: ' + chain_voice._goal_text(db, row['goal']))
    simple = (
        ('character_posts', "state='pending_approval' GROUP BY COALESCE(NULLIF(card,''),id)", 'paylasim', 'Sosyal Medya', "'Paylaşım: ' || title"),
        ('live_comments', "state='pending_approval'", 'yorum', 'Sosyal Medya', "'Yorum yanıtı: ' || substr(body,1,60)"),
        ('tasks', "state='Onay bekliyor'", 'gorev', 'Meczup', "'Ajan görevi: ' || title"),
        ('production_quotes', "state='Onay bekliyor'", 'uretim', 'Meczup', "'Üretim onayı: ' || title"),
        ('publication', "status='Onay bekliyor'", 'yayin', 'Sosyal Medya', "'Yayın: ' || title"),
        ('specialist_suggestions', "state='proposed'", 'uzman', 'Meczup', "'Uzman önerisi: ' || suggested_agent"),
        ('trend_project_pitches', "state='pending'", 'arastirma', 'Meczup', "'Araştırma önerisi: ' || title"),
        ('skill_growth_candidates', "state='pending'", 'beceri', 'Meczup', "'Beceri önerisi: ' || skill_name"),
        ('meczup_character_proposals', "state='open'", 'karakter', 'Meczup', "'Karakterime ekleyeyim mi: ' || text"),
    )
    for table, where, prefix, source, title in simple:
        if not _has(db, table):
            continue
        key_column = "COALESCE(NULLIF(card,''),id)" if table == 'character_posts' else 'id'  # ADR-041: haber başına tek kart
        try:
            for row in db.execute(f'SELECT {key_column} AS k, {title} AS t FROM {table} WHERE {where} LIMIT 30'):
                add(f"{prefix}:{row['k']}", source, row['t'])
        except Exception:
            continue  # eski şema: o tür sayılmaz, bildirim düşmez
    if _has(db, 'company_jobs'):  # ekip işinin kendi onayı; zincire bağlı olan zincirin onayıyla kapanır (L7)
        import onay_sayisi
        bound = f"AND NOT {onay_sayisi.chain_bound('company_jobs.id')}" if onay_sayisi.ready(db) else ''
        for row in db.execute(f"SELECT id,room,title FROM company_jobs WHERE state='Onay bekliyor' {bound} ORDER BY created DESC LIMIT 30"):
            add('ekip:' + row['id'], ROOM_LABELS.get(row['room'], row['room']), 'Oda işi: ' + row['title'])
    try:  # M4: otomasyon önerileri (güven önerileri dahil; anahtar "guven:<birim>" ya da "oto:<kimlik>")
        import owner_actions
        for item in owner_actions.pending(db, 'tablet'):
            # L13: sürüm güncellemesi bildirimde de otomasyon önerisi diye gelmez.
            add(item['key'], item['from'], item['title'] if item['remedy'] in ('guncelleme', 'guncelleme_sor')
                else 'Otomasyon önerisi: ' + item['title'])
    except Exception:
        pass
    try:
        import suno_music
        for job in suno_music.brief(db):
            if job.get('state') in ('onay', 'soru', 'secim'):
                add(f"suno:{job.get('id')}:{job.get('state')}", 'Müzik Atölyesi', 'Suno: ' + str(job.get('title') or 'müzik işi'))
    except Exception:
        pass
    try:
        import flow_requests
        for req in flow_requests.brief(db).get('requests') or []:
            add(f"flow:{req.get('id')}", 'Görsel ve Kurgu', 'Flow’da üretilecek sahne: ' + str(req.get('label') or req.get('work_title') or ''))
    except Exception:
        pass
    return out


def phone_present():
    """Telefonda Atölye sayfası açık ve görünür mü? (telefon yalnız görünürken yoklar)."""
    with _lock:
        _presence['phone'] = time.monotonic()


def _phone_recent():
    with _lock:
        return time.monotonic() - _presence['phone'] < PRESENCE_SECONDS


def notice(db, *, visible=False, now=None):
    """Bildirim turu. ``visible``: tablette uygulama önde ve ekran açık.

    Döner: {'show': yeni bildirim, 'clear': bildirimi kaldır, 'count', 'title', 'text', 'key'}."""
    initialize(db)
    stamp = (now or datetime.now(timezone.utc)).isoformat()
    items = decisions(db)
    keys = [i['key'] for i in items]
    if keys:
        marks = ','.join('?' * len(keys))
        db.execute(f'DELETE FROM owner_notice_seen WHERE key NOT IN ({marks})', keys)
    else:
        db.execute('DELETE FROM owner_notice_seen')
    count = len(items)
    if visible or _phone_recent():
        # Sahip bakıyor: şimdi görülenler sonradan bildirilmez; tablet bildirimi kalkar.
        db.executemany('INSERT OR IGNORE INTO owner_notice_seen(key,seen,notified) VALUES(?,?,0)',
                       [(k, stamp) for k in keys])
        return {'show': False, 'clear': True, 'count': count}
    seen = {r[0] for r in db.execute('SELECT key FROM owner_notice_seen')}
    fresh = [i for i in items if i['key'] not in seen]
    if not fresh:
        return {'show': False, 'clear': count == 0, 'count': count}
    db.executemany('INSERT OR IGNORE INTO owner_notice_seen(key,seen,notified) VALUES(?,?,1)',
                   [(i['key'], stamp) for i in fresh])
    first = fresh[0]
    title = 'Kararını bekleyen ' + (f'{count} şey var' if count > 1 else 'bir şey var')
    text = f"{first['from']}: {first['title']}"
    if len(fresh) > 1:
        text += f' (+{len(fresh) - 1} yeni)'
    return {'show': True, 'clear': False, 'count': count, 'title': title, 'text': text, 'key': first['key']}


def count(db):
    """Telefonun sekme başlığı ve hafif yoklaması için: bekleyen karar sayısı ve en yenisinin anahtarı."""
    items = decisions(db)
    return {'count': len(items), 'keys': [i['key'] for i in items][:40],
            'first': (items[0]['from'] + ': ' + items[0]['title']) if items else ''}
