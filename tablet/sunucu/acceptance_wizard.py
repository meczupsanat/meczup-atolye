"""S16 — uygulama içi kabul sihirbazı. S29 (5 Aralık): Atölye kendini sınar, sahip yalnız yargı verir
(adım kipleri, denetimler ve olay yakalama `kabul_kendisi.py`'de).

Kurulumdan sonra Atölye sahibi kabul listesinde (``kabul_adimlari.STEPS``) adım adım yürütür:
"şuna bas → bunu gördün mü? Evet / Hayır / Not". Her cevaba sürüm, cihaz ve zaman kendiliğinden
eklenir; bazı adımlara Atölye kendi kanıtını da ekler (bağlı anahtar yuvaları, Suno araç listesi,
model kullanım satırları, 3B kare hızı…). Adım ekrandayken S20 hata kaydına düşen hatalar o adıma
bağlanır. Yarım kalan oturum kaldığı yerden sürer; "Sonra" denen adımlar listenin sonunda yeniden
gelir. Bitince rapor (Markdown) ve her "Hayır" için GitHub hata taslağı üretilir; taslak sahip
onaylayınca panoya hazırlanır — gönderim yine sahibin elindedir.

M7 (6 Aralık): yeni sürümün ilk açılışında oturum kendiliğinden açılır (``on_launch``; Bugün'de "Başla"
yok), eski sürümün yarım oturumu kapanır (silinmez). Olaylar ve "gerçek işte olan" denetimler yalnız oturum
açıldıktan sonraki kayıtları sayar: deneme verisinden yargı istenmez.

Kanıtlar yalnız sayı, ad ve durum taşır: anahtar, parola, yazılan metin ya da eser içeriği girmez.
Sahibin notu kendi yazdığıdır; taslakta yalnız anahtar ve e-posta ayıklanır.
"""
import json
import re
from datetime import datetime, timedelta, timezone

import build_info
import error_log
import kabul_adimlari
import kabul_kendisi
import telefon_kapisi
import workspace_tools as studio

ANSWERS = {'yes': 'Evet', 'no': 'Hayır', 'skip': 'Atlandı', 'later': 'Sonra'}
MARKS = {'yes': '✓', 'no': '✗', 'skip': '–', 'later': '⏳', None: '○'}
DEVICES = {'tablet': 'Tablet', 'phone': 'Telefon', 'pc': 'Bilgisayar', 'tablet+phone': 'Tablet + telefon',
           'tablet+pc': 'Tablet + bilgisayar'}
STEPS = kabul_adimlari.STEPS
STEP = {s['id']: s for s in STEPS}
ORDER = [s['id'] for s in STEPS]
assert len(STEP) == len(STEPS), 'Kabul adım kimlikleri tekil olmalı.'
assert all(s['group'] in kabul_adimlari.GROUPS for s in STEPS), 'Bilinmeyen kabul grubu.'

_NOTE_REDACT = (
    (re.compile(r'AIza[0-9A-Za-z_\-]{10,}'), '[anahtar]'),
    (re.compile(r'(?i)bearer\s+[0-9A-Za-z._\-]+'), 'Bearer [anahtar]'),
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+'), '[e-posta]'),
)


def _clean_note(text):
    value = str(text or '').replace('\x00', '').strip()
    for pattern, repl in _NOTE_REDACT:
        value = pattern.sub(repl, value)
    return value[:1500]


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS acceptance_sessions(
        id TEXT PRIMARY KEY, version TEXT NOT NULL, version_code INTEGER NOT NULL,
        device TEXT NOT NULL DEFAULT '', state TEXT NOT NULL, current TEXT NOT NULL DEFAULT '',
        current_since TEXT NOT NULL DEFAULT '', started TEXT NOT NULL, updated TEXT NOT NULL,
        finished TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS acceptance_answers(
        session TEXT NOT NULL, step TEXT NOT NULL, answer TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
        version TEXT NOT NULL, device TEXT NOT NULL DEFAULT '', shown TEXT NOT NULL DEFAULT '',
        answered TEXT NOT NULL, evidence TEXT NOT NULL DEFAULT '{}', errors TEXT NOT NULL DEFAULT '[]',
        draft TEXT NOT NULL DEFAULT '', PRIMARY KEY(session, step));
      CREATE TABLE IF NOT EXISTS acceptance_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    ''')
    kabul_kendisi.note_boot(db)  # S29: kalıcılık ve "kaldığı yerden sürdü" kanıtı


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='acceptance_sessions'").fetchone())


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


# ------------------------------------------------------------------ Atölye'nin kendi kanıtı

def _ev_build(db, ctx):
    tables = db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
    return f'Sürüm {build_info.VERSION} (kod {build_info.VERSION_CODE}) · {build_info.APPLICATION_ID} · {tables} tablo'


def _ev_works(db, ctx):
    rows = db.execute('SELECT title FROM works').fetchall()
    names = {}
    for r in rows:
        key = str(r['title'] or '').strip().casefold()
        names[key] = names.get(key, 0) + 1
    twins = sorted(k for k, n in names.items() if n > 1 and k)
    assets = db.execute('SELECT COUNT(*) FROM assets').fetchone()[0] if _has(db, 'assets') else 0
    line = f'{len(rows)} eser · {assets} dosya'
    return line + (' · aynı adlı eser: ' + ', '.join(twins) if twins else ' · aynı adlı eser yok')


def _ev_series(db, ctx):
    if not _has(db, 'project_profiles'):
        return 'Eser profili tablosu yok.'
    linked = {r['work']: r['series'] for r in db.execute('SELECT work,series FROM project_profiles') if r['series']}
    works = db.execute('SELECT id,title FROM works').fetchall()
    esik = [w for w in works if 'eşik' in str(w['title']).casefold() or 'esik' in str(w['title']).casefold()]
    parts = [f"{len(linked)} / {len(works)} eserin seri bağı var"]
    for w in esik[:3]:
        parts.append(f"{w['title']} → {linked.get(w['id']) or 'bağ yok'}")
    return ' · '.join(parts)


def _ev_keys(db, ctx):
    keys = ctx.get('keys') or {}
    return ('Birinci yuva (ücretsiz): ' + ('bağlı' if keys.get('free') else 'yok') +
            ' · ikinci yuva (ücretli): ' + ('bağlı' if keys.get('paid') else 'yok') +
            (' · canlı katalog yüklü' if keys.get('catalog') else ' · canlı katalog yüklenmedi'))


def _ev_budget(db, ctx):
    import autonomy_policy
    b = autonomy_policy.budget_status(db)
    return f"{b['month']}: {b['spent_usd']:.2f} $ / {b['cap_usd']:.2f} $ · {b['message']}"


def _ev_model_usage(db, ctx):
    if not _has(db, 'model_usage'):
        return 'Model kullanım kaydı yok.'
    rows = db.execute('SELECT model,state,micros,purpose,created FROM model_usage ORDER BY created DESC LIMIT 6').fetchall()
    week = db.execute("SELECT COUNT(*) FROM model_usage WHERE created>=datetime('now','-7 day')").fetchone()[0]
    import model_catalog
    hydro = sum(n for model, n in db.execute("SELECT model,COUNT(*) FROM model_usage WHERE created>=datetime('now','-7 day') GROUP BY model")
                if model_catalog.role_of(model) == 'free_agent')
    full = db.execute("SELECT COUNT(*) FROM model_usage WHERE purpose LIKE '%kotası doldu)%' "
                      "AND created>=datetime('now','-7 day')").fetchone()[0]
    head = f'Son 7 gün: {week} çağrı · ücretsiz Gemini 4 {hydro} · “kotası doldu” {full}'
    lines = [f"{r['created'][:16].replace('T', ' ')} · {r['model']} · {r['state']} · "
             f"{(r['micros'] or 0) / 1_000_000:.4f} $ · {error_log.scrub(r['purpose'], 60)}" for r in rows]
    return head + ('\n' + '\n'.join(lines) if lines else '')


def _ev_suno_tools(db, ctx):
    try:
        import suno_music
        srv = suno_music.server(db)
    except Exception:
        srv = None
    if not srv:
        return 'Suno bağlantısı kurulmadı.'
    names = [str(t.get('name', ''))[:60] for t in srv.get('tools') or [] if isinstance(t, dict)]
    skipped = json.loads(srv.get('skipped') or '[]') if isinstance(srv.get('skipped'), str) else []
    try:
        caps = suno_music.summary(suno_music.caps_now(db))
    except Exception:
        caps = ''
    out = ('Suno bağlı' if srv.get('connected') else 'Suno kayıtlı, oturum yok') + f' · {len(names)} araç'
    if caps:
        out += ' · ' + caps
    if names:
        out += '\ntools/list: ' + ', '.join(names)
    if skipped:
        out += '\natlanan: ' + ', '.join(str(s.get('name', s) if isinstance(s, dict) else s)[:60] for s in skipped[:12])
    return out


def _ev_finance(db, ctx):
    if not _has(db, 'finance_reports'):
        return 'Finans masası tablosu yok.'
    row = db.execute('SELECT day,created,model,note FROM finance_reports ORDER BY day DESC LIMIT 1').fetchone()
    if not row:
        return 'Henüz piyasa özeti yok.'
    return f"Son rapor {row['day']} · üretildi {row['created'][:16].replace('T', ' ')} · {row['model'] or 'model yok'}" + \
        (f" · {error_log.scrub(row['note'], 160)}" if row['note'] else '')


def _ev_station(db, ctx):
    if not _has(db, 'mp4_stations'):
        return 'İstasyon tablosu yok.'
    rows = db.execute('SELECT name,platform,last_seen FROM mp4_stations WHERE revoked=0 ORDER BY last_seen DESC').fetchall()
    waiting = db.execute("SELECT COUNT(*) FROM mp4_station_jobs WHERE state IN ('queued','claimed')").fetchone()[0] \
        if _has(db, 'mp4_station_jobs') else 0
    if not rows:
        return 'Eşli bilgisayar yok' + (f' · {waiting} iş bekliyor' if waiting else '')
    return ' · '.join(f"{error_log.scrub(r['name'], 40)} ({r['platform']}, son {r['last_seen'][:16].replace('T', ' ')})"
                      for r in rows) + f' · bekleyen iş {waiting}'


def _ev_phone(db, ctx):
    paired = _has(db, 'phone_session') and telefon_kapisi.telefon_esli(db)
    return 'Eşli telefon var' if paired else 'Eşli telefon yok'


def _ev_errors(db, ctx):
    if not _has(db, 'app_errors'):
        return 'Hata kaydı tablosu yok.'
    new = db.execute("SELECT COUNT(*) FROM app_errors WHERE state='new'").fetchone()[0]
    total = db.execute('SELECT COUNT(*) FROM app_errors').fetchone()[0]
    return f'Hata kaydında {total} kayıt · {new} yeni'


def _ev_backup(db, ctx):
    if not _has(db, 'nightly_backup'):
        return 'Gece yedeği tablosu yok.'
    r = db.execute('SELECT target,last_ok,last_try,last_error,last_summary FROM nightly_backup WHERE id=1').fetchone()
    if not r:
        return 'Gece yedeği ayarı yok.'
    parts = [f"hedef {r['target']}", 'son başarılı ' + (r['last_ok'][:16].replace('T', ' ') if r['last_ok'] else 'yok')]
    if r['last_summary']:
        parts.append(error_log.scrub(r['last_summary'], 200))
    if r['last_error']:
        parts.append('hata: ' + error_log.scrub(r['last_error'], 160))
    return ' · '.join(parts)


def _ev_power(db, ctx):
    """D7 + D8: pil muafiyeti ve kaçan zamanlı işler."""
    import device_power
    import schedule_watch
    p = device_power.status()
    out = p['line'] + (f" · üretici {p['manufacturer']}" if p['manufacturer'] else '')
    if p['huawei_step']:
        out += '\n' + p['huawei_step']
    misses = schedule_watch.recent(db, 5)
    out += '\nKaçan zamanlı iş: ' + ('; '.join(f"{m['day']} {m['job']} ({m['reason']})" for m in misses)
                                     if misses else 'yok')
    return out


EVIDENCE = {
    'build': _ev_build, 'works': _ev_works, 'series': _ev_series, 'keys': _ev_keys, 'budget': _ev_budget,
    'model_usage': _ev_model_usage, 'suno_tools': _ev_suno_tools, 'finance': _ev_finance, 'station': _ev_station,
    'phone': _ev_phone, 'errors': _ev_errors, 'backup': _ev_backup, 'power': _ev_power,
    # 'fps3d' ekrandan gelir (cihaz başına tarayıcı deposundaki 3B ölçümü).
}
CLIENT_EVIDENCE = {'fps3d'}


def evidence(db, key, ctx=None):
    if key in CLIENT_EVIDENCE:
        return 'Bu cihazdaki 3B ölçümü cevapla birlikte eklenir.'
    fn = EVIDENCE.get(key)
    if not fn:
        return ''
    try:
        return fn(db, ctx or {})
    except Exception as exc:  # kanıt hiçbir zaman adımı düşürmez
        return f'Atölye bunu kontrol edemedi ({type(exc).__name__}).'


def _client_evidence(key, data):
    if key != 'fps3d':
        return ''
    raw = data.get('fps3d')
    if raw is None:
        return 'Bu cihazda 3B yavaşlık kaydı yok (ölçüm akıcı çıktı ya da 3B henüz oynatılmadı).'
    if isinstance(raw, dict):
        fps = raw.get('fps')
        at = str(raw.get('at', ''))[:16].replace('T', ' ')
        if isinstance(fps, (int, float)):
            return f'3B bu cihazda yavaş ölçüldü: ort. {fps:.1f} kare/sn ({at}).'
    return '3B ölçüm kaydı okunamadı.'


# ------------------------------------------------------------------ oturum

def _session(db, session_id=None):
    if session_id:
        return db.execute('SELECT * FROM acceptance_sessions WHERE id=?', (session_id,)).fetchone()
    return db.execute("SELECT * FROM acceptance_sessions WHERE state IN ('open','paused') "
                      "ORDER BY updated DESC LIMIT 1").fetchone()


def _answers(db, session_id):
    return {r['step']: dict(r) for r in db.execute('SELECT * FROM acceptance_answers WHERE session=?', (session_id,))}


ATOLYE = 'Atölye (kendisi)'


def _sweep(db, row, ctx=None):
    """S29: Atölye'nin kendi denetimleri ve gerçek işte yaşanan olaylar.

    Geçen otomatik adımlar kanıtıyla "Evet" yazılır; sorunlular ve yaşanan olaylar sahibe sunulur;
    henüz doğrulanamayanlar ve yaşanmamış olaylar izlenir. Döner: {'problems', 'occurred', 'watching'}."""
    answers = _answers(db, row['id'])
    ctx = {**(ctx or {}), 'session_started': row['started']}
    problems, occurred, watching = {}, {}, []
    now = studio.stamp()

    def own(sid, key, line):
        db.execute('INSERT OR REPLACE INTO acceptance_answers(session,step,answer,note,version,device,shown,'
                   'answered,evidence,errors,draft) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   (row['id'], sid, 'yes', '', build_info.VERSION, ATOLYE, now, now, json.dumps({key: line}, ensure_ascii=False), '[]', ''))
    for s in STEPS:
        sid = s['id']
        mode = kabul_kendisi.mode_of(sid)
        if mode not in ('auto', 'event') or (sid in answers and answers[sid]['answer'] != 'later'):
            continue
        if mode == 'auto':
            state, line = kabul_kendisi.check(db, sid, ctx)
            if state == kabul_kendisi.OK and sid not in answers:
                own(sid, 'auto', line)
            elif state == kabul_kendisi.PROBLEM:
                problems[sid] = line
            elif state != kabul_kendisi.OK:
                watching.append({'id': sid, 'mode': 'auto', 'line': line})
        else:
            line = kabul_kendisi.happened(db, sid, row['started'])
            if line:  # C5: yaşandı; tek tek "iyi miydi?" diye sorulmaz
                occurred[sid] = line
                if sid not in answers:
                    own(sid, 'event', 'Gerçek işte oldu: ' + line)
            else:
                watching.append({'id': sid, 'mode': 'event', 'line': 'Gerçek işte yaşanınca işaretlenir.'})
    return {'problems': problems, 'occurred': occurred, 'watching': watching, 'work': kabul_kendisi.biten_is(db, row['started'])}


def _presentable(sweep):
    """Sahibe sunulacak adımlar: üç sahip adımı ve Atölye'nin kendi denetiminde sorun gördükleri."""
    return {sid for sid in ORDER if kabul_kendisi.mode_of(sid) == 'owner' or sid in sweep['problems']}


def _opened(db, row, sid=None):
    """Listeden açılan adım (sırada olmasa da ekranda kalır). ``sid`` verilirse yazar; '' temizler."""
    key = 'opened:' + row['id']
    if sid is None:
        found = db.execute('SELECT value FROM acceptance_meta WHERE key=?', (key,)).fetchone()
        return found['value'] if found and found['value'] in STEP else ''
    if sid:
        db.execute('INSERT OR REPLACE INTO acceptance_meta VALUES(?,?)', (key, sid))
    else:
        db.execute('DELETE FROM acceptance_meta WHERE key=?', (key,))
    return sid


def _next_step(answers, after=None, presentable=None):
    """Sıradaki adım: önce hiç cevaplanmamışlar (``after``dan sonra, sonra baştan), sonra "Sonra" denenler.
    S29: yalnız sahibe sunulabilen adımlar arasından."""
    allowed = presentable if presentable is not None else set(ORDER)
    order = [sid for sid in ORDER if sid in allowed]
    if after in order:
        start = order.index(after) + 1
    elif after in STEP:
        start = next((i for i, sid in enumerate(order) if ORDER.index(sid) > ORDER.index(after)), 0)
    else:
        start = 0
    rotated = order[start:] + order[:start]
    for sid in rotated:
        if sid not in answers:
            return sid
    for sid in rotated:
        if answers[sid]['answer'] == 'later' and sid != after:
            return sid
    if after in answers and answers[after]['answer'] == 'later' and after in allowed:
        return after
    return ''


def _device_label(data, phone=False):
    if phone:
        return 'Telefon'
    raw = data.get('device') if isinstance(data, dict) else None
    if not isinstance(raw, dict):
        return 'Tablet'
    parts = [str(raw.get('kind') or 'Tablet')[:20]]
    android = re.search(r'Android\s+([\d.]+)', str(raw.get('ua', '')))
    if android:
        parts.append('Android ' + android.group(1))
    model = re.search(r';\s*([^;()]{2,40})\s+Build/', str(raw.get('ua', '')))
    if model:
        parts.append(model.group(1).strip())
    w, h = raw.get('w'), raw.get('h')
    if isinstance(w, int) and isinstance(h, int) and 0 < w < 10000 and 0 < h < 10000:
        parts.append(f'{w}×{h}')
    return error_log.scrub(' · '.join(parts), 120)


def _step_view(db, sid, ctx, answer=None, sweep=None):
    step = STEP[sid]
    mode = kabul_kendisi.mode_of(sid)
    view = {'id': sid, 'group': step['group'], 'group_title': kabul_adimlari.GROUPS[step['group']],
            'device': step['device'], 'device_label': DEVICES.get(step['device'], step['device']),
            'do': step['do'], 'see': step['see'], 'source': step.get('source', ''), 'later': step.get('later', ''),
            'index': ORDER.index(sid) + 1, 'evidence_key': step.get('evidence', ''), 'mode': mode,
            'evidence': evidence(db, step['evidence'], ctx) if step.get('evidence') else ''}
    sweep = sweep or {}
    if sid == kabul_kendisi.CONNECT_STEP:
        view['baglantilar'] = kabul_kendisi.baglantilar(db, ctx)
    elif sid == kabul_kendisi.WORK_STEP and sweep.get('work'):
        view['do'] = f"Gerçek iş bitti: “{sweep['work']}”."
        view['see'] = 'Sonucu işine yaradı mı? Yolda takılan ya da yanlış anlaşılan bir şey olduysa notuna yaz.'
    elif mode == 'event' and answer and answer['device'] == ATOLYE:
        view['do'] = json.loads(answer['evidence']).get('event', step['do'])
        view['later'] = ''
    elif mode == 'auto' and sid in sweep.get('problems', {}):
        view['do'] = 'Atölye kendi denetiminde bir sorun gördü; bakar mısın? ' + step['do']
        view['evidence'] = (sweep['problems'][sid] + ('\n' + view['evidence'] if view['evidence'] else ''))
        view['later'] = ''
    elif sid == kabul_kendisi.SCREEN_STEP:
        view['screens'] = [{'id': s, 'group': kabul_adimlari.GROUPS[STEP[s]['group']], 'do': STEP[s]['do'],
                            'see': STEP[s]['see'], 'device': DEVICES.get(STEP[s]['device'], STEP[s]['device'])}
                           for s in ORDER if kabul_kendisi.mode_of(s) == 'screens']
    if answer:
        view['answer'] = answer['answer']
        view['note'] = answer['note']
    return view


def _progress(answers, sweep=None):
    asked = [sid for sid in ORDER if kabul_kendisi.mode_of(sid) == 'owner' or sid in (sweep or {}).get('problems', {})
             or kabul_kendisi.mode_of(sid) == 'auto' and sid in answers and answers[sid]['device'] != ATOLYE]
    done = sum(1 for sid in asked if sid in answers and answers[sid]['answer'] in ('yes', 'no', 'skip'))
    counts = {k: sum(1 for a in answers.values() if a['answer'] == k) for k in ANSWERS}
    counts['auto'] = sum(1 for a in answers.values() if a['device'] == ATOLYE)
    counts['watching'] = len((sweep or {}).get('watching', []))
    groups = []
    for code, title in kabul_adimlari.GROUPS.items():
        ids = [s['id'] for s in STEPS if s['group'] == code]
        if not ids:
            continue
        groups.append({'code': code, 'title': title, 'total': len(ids),
                       'done': sum(1 for i in ids if i in answers and answers[i]['answer'] != 'later'),
                       'no': sum(1 for i in ids if i in answers and answers[i]['answer'] == 'no')})
    return {'total': len(asked), 'own': len(STEPS) - len(asked), 'done': done, 'counts': counts, 'groups': groups}


def status(db, ctx=None):
    if not _ready(db):
        return {'session': None, 'total': len(STEPS)}
    row = _session(db)
    finished = db.execute("SELECT * FROM acceptance_sessions WHERE state='done' ORDER BY finished DESC LIMIT 1").fetchone()
    out = {'version': build_info.VERSION, 'total': len(STEPS), 'session': None,
           'last_done': ({'id': finished['id'], 'version': finished['version'], 'finished': finished['finished']}
                         if finished else None)}
    if not row:
        return out
    sweep = _sweep(db, row, ctx)
    answers = _answers(db, row['id'])
    allowed = _presentable(sweep)
    current = _opened(db, row) or (row['current'] if row['current'] in allowed else _next_step(answers, row['current'] or None, allowed))
    out['session'] = {'id': row['id'], 'state': row['state'], 'version': row['version'], 'started': row['started'],
                      'device': row['device'], 'stale_version': row['version'] != build_info.VERSION}
    out['progress'] = _progress(answers, sweep)
    out['current'] = _step_view(db, current, ctx, answers.get(current), sweep) if current else None
    out['watching'] = [{**w, 'group': kabul_adimlari.GROUPS[STEP[w['id']]['group']], 'do': studio.clip(STEP[w['id']]['do'], 90)}
                       for w in sweep['watching']]
    out['steps'] = [{'id': s['id'], 'group': s['group'], 'do': studio.clip(s['do'], 90), 'mode': kabul_kendisi.mode_of(s['id']),
                     'answer': answers.get(s['id'], {}).get('answer')} for s in STEPS]
    return out


def sweep_open(db, ctx=None):
    """Arka planda (5 dk): denetimler ve gerçek işte yaşanan olaylar yakalanır. Sahibin adımları bittikten sonra da (bu sürümde, iki hafta)
    sürer; o sırada bir denetim sorun görürse oturum yeniden açılır ve yalnız o sorulur."""
    if not _ready(db):
        return None
    row = _session(db)
    if row:
        return _sweep(db, row, ctx)
    since = (datetime.now(timezone.utc) - timedelta(days=14)).isoformat()
    row = db.execute("SELECT * FROM acceptance_sessions WHERE state='done' AND version=? AND finished>=? ORDER BY finished DESC LIMIT 1",
                     (build_info.VERSION, since)).fetchone()
    if not row:
        return None
    sweep = _sweep(db, row, ctx)
    answers = _answers(db, row['id'])
    if any(sid not in answers for sid in sweep['problems']):
        db.execute("UPDATE acceptance_sessions SET state='open', current='', finished='', updated=? WHERE id=?", (studio.stamp(), row['id']))
    return sweep


def _open_session(db, device):
    identity = studio.identifier()
    now = studio.stamp()
    first = ''  # S29: ilk sunulacak adımı status() denetimlerden sonra seçer
    db.execute('INSERT INTO acceptance_sessions(id,version,version_code,device,state,current,current_since,started,updated)'
               ' VALUES(?,?,?,?,?,?,?,?,?)',
               (identity, build_info.VERSION, build_info.VERSION_CODE, device, 'open', first, now, now, now))
    return identity


def _note_device(db, row, data, phone=False):
    """Kendiliğinden açılan oturumun cihazı ilk dokunuşta yazılır."""
    if row and not row['device'] and isinstance(data, dict) and (phone or isinstance(data.get('device'), dict)):
        db.execute('UPDATE acceptance_sessions SET device=? WHERE id=?', (_device_label(data, phone), row['id']))


def on_launch(db):
    """M7: uygulama açılışında (cihazda) bir kez. Bu sürüm için hiç oturum yoksa yenisini kendisi açar; eski sürümün
    yarım kalan oturumu kapanır (silinmez, raporu durur). Bu sürümün oturumu varsa (açık, duraklatılmış ya da
    bitmiş) dokunmaz: duraklatmak sahibin kararı. Döner: açılan oturumun kimliği ya da None."""
    if not _ready(db):
        return None
    if db.execute('SELECT 1 FROM acceptance_sessions WHERE version=?', (build_info.VERSION,)).fetchone():
        return None
    db.execute("UPDATE acceptance_sessions SET state='closed', updated=? WHERE state IN ('open','paused')",
               (studio.stamp(),))
    return _open_session(db, '')


def start(db, data=None, ctx=None, phone=False):
    """Açık ya da duraklatılmış oturumu sürdürür; yoksa (bu sürüm kabul edildikten sonra yeniden) yenisini açar."""
    data = data or {}
    row = _session(db)
    if row:
        db.execute("UPDATE acceptance_sessions SET state='open', updated=? WHERE id=?", (studio.stamp(), row['id']))
        _note_device(db, row, data, phone)
        return status(db, ctx)
    _open_session(db, _device_label(data, phone))
    return status(db, ctx)


def _linked_errors(db, since):
    if not since or not _has(db, 'app_errors'):
        return []
    return [r['id'] for r in db.execute('SELECT id FROM app_errors WHERE last_seen>=? ORDER BY last_seen', (since,))][:10]


def answer(db, data, ctx=None, phone=False):
    row = _session(db)
    if not row:
        raise ValueError('Açık bir kabul oturumu yok. Önce “Başla”ya bas.')
    sid = studio.field(data, 'step', 40)
    if sid not in STEP:
        raise ValueError('Bilinmeyen kabul adımı.')
    kind = studio.field(data, 'answer', 8)
    if kind not in ANSWERS:
        raise ValueError('Cevap Evet, Hayır, Atla ya da Sonra olmalı.')
    note = _clean_note(data.get('note'))
    _note_device(db, row, data, phone)
    step = STEP[sid]
    ev = {}
    if step.get('evidence'):
        key = step['evidence']
        ev[key] = _client_evidence(key, data) if key in CLIENT_EVIDENCE else evidence(db, key, ctx)
    now = studio.stamp()
    opened = _opened(db, row)
    since = row['current_since'] if sid in (row['current'], opened) else now
    errors = _linked_errors(db, since)
    old = db.execute('SELECT draft FROM acceptance_answers WHERE session=? AND step=?', (row['id'], sid)).fetchone()
    db.execute('INSERT OR REPLACE INTO acceptance_answers(session,step,answer,note,version,device,shown,answered,'
               'evidence,errors,draft) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               (row['id'], sid, kind, note, build_info.VERSION, _device_label(data, phone), since, now,
                json.dumps(ev, ensure_ascii=False), json.dumps(errors),
                (old['draft'] if old and kind == 'no' else '')))
    if sid == kabul_kendisi.SCREEN_STEP:  # S29: tek bakışın cevabı ekran adımlarının hepsine
        for other in ORDER:
            if kabul_kendisi.mode_of(other) == 'screens':
                db.execute('INSERT OR REPLACE INTO acceptance_answers(session,step,answer,note,version,device,shown,'
                           'answered,evidence,errors,draft) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                           (row['id'], other, kind, 'Ekran bakışıyla (ekran-bakis).', build_info.VERSION,
                            _device_label(data, phone), since, now, '{}', '[]', ''))
    _opened(db, row, '')
    sweep = _sweep(db, row, ctx)
    answers = _answers(db, row['id'])
    allowed = _presentable(sweep)
    nxt = _next_step(answers, None if opened == sid and sid not in allowed else sid, allowed)
    finished = not nxt  # C5: sahibin adımları bitti; Atölye kendi denetimini `sweep_open`da sürdürür
    if finished:
        db.execute("UPDATE acceptance_sessions SET state='done', current='', updated=?, finished=? WHERE id=?",
                   (now, now, row['id']))
    else:
        db.execute('UPDATE acceptance_sessions SET current=?, current_since=?, updated=? WHERE id=?',
                   (nxt, now, now, row['id']))
    out = status(db, ctx)
    if finished:
        out['finished'] = row['id']
    return out


def goto(db, data, ctx=None):
    row = _session(db)
    if not row:
        raise ValueError('Açık bir kabul oturumu yok.')
    sid = studio.field(data, 'step', 40)
    if sid not in STEP:
        raise ValueError('Bilinmeyen kabul adımı.')
    now = studio.stamp()
    db.execute("UPDATE acceptance_sessions SET current=?, current_since=?, state='open', updated=? WHERE id=?",
               (sid if sid in kabul_kendisi.OWNER else row['current'], now, now, row['id']))
    _opened(db, row, '' if sid in kabul_kendisi.OWNER else sid)
    return status(db, ctx)


def back(db, ctx=None):
    row = _session(db)
    if not row:
        raise ValueError('Açık bir kabul oturumu yok.')
    # Yol haritası 2: Geri, sahibe sorulabilen bir önceki adıma gider. Eskiden 110 adımlık tam listede
    # bir önceki adımı seçiyordu; o adım Atölye'nin kendi yaptığı bir adımsa status() onu atlayıp yine
    # bulunduğun adıma dönüyordu (Geri çalışmıyor gibi görünüyordu).
    sweep = _sweep(db, row, ctx)
    allowed = _presentable(sweep)
    answers = _answers(db, row['id'])
    if _opened(db, row):  # listeden açılan adımdan sıradakine döner
        _opened(db, row, '')
        return status(db, ctx)
    current = row['current'] if row['current'] in allowed else _next_step(answers, row['current'] or None, allowed)
    idx = ORDER.index(current) if current in STEP else len(ORDER)
    previous = next((sid for sid in reversed(ORDER[:idx]) if sid in allowed), '')
    if not previous:
        out = status(db, ctx)
        out['at_start'] = True  # ilk sorulan adımdasın; geri gidilecek adım yok
        return out
    return goto(db, {'step': previous}, ctx)


def pause(db):
    row = _session(db)
    if row:
        db.execute("UPDATE acceptance_sessions SET state='paused', updated=? WHERE id=?", (studio.stamp(), row['id']))
    return {'paused': bool(row)}


def restart(db, ctx=None, data=None):
    """Açık oturumu kapatır (silmez) ve baştan yeni bir oturum açar."""
    row = _session(db)
    if row:
        db.execute("UPDATE acceptance_sessions SET state='closed', updated=? WHERE id=?", (studio.stamp(), row['id']))
    return start(db, data, ctx)


def brief(db):
    """Bugün kartı yalnız duraklatılmış oturum için ("Sürdür"). M7: açık oturumda kayan panel zaten ekranda;
    yeni sürümde oturum kendiliğinden açıldığı için "Başla" / "Şimdilik değil" kartı yok (erteleme = Duraklat)."""
    if not _ready(db):
        return None
    row = _session(db)
    if not row or row['state'] != 'paused':
        return None
    sweep = _sweep(db, row)
    answers = _answers(db, row['id'])
    p = _progress(answers, sweep)
    waiting = sum(1 for sid in _presentable(sweep) if sid not in answers or answers[sid]['answer'] == 'later')
    return {'state': row['state'], 'version': row['version'], 'done': p['done'], 'total': p['total'],
            'no': p['counts']['no'], 'later': p['counts']['later'], 'auto': p['counts']['auto'],
            'watching': p['counts']['watching'], 'ask': waiting}


# ------------------------------------------------------------------ rapor ve hata taslakları

def _pick_session(db, session_id=None):
    if session_id:
        row = _session(db, session_id)
    else:
        row = _session(db) or db.execute("SELECT * FROM acceptance_sessions ORDER BY updated DESC LIMIT 1").fetchone()
    if not row:
        raise ValueError('Kabul oturumu bulunamadı.')
    return row


def _error_lines(db, ids):
    if not ids or not _has(db, 'app_errors'):
        return []
    marks = ','.join('?' * len(ids))
    return [f"{error_log.ORIGINS.get(r['origin'], r['origin'])} · {r['message'][:160]} · {r['count']} kez"
            for r in db.execute(f'SELECT origin,message,count FROM app_errors WHERE id IN ({marks})', ids)]


def report(db, session_id=None):
    row = _pick_session(db, session_id)
    answers = _answers(db, row['id'])
    p = _progress(answers)
    c = p['counts']
    out = [f"# Meczup Atölye kabul raporu · {row['version']}", '',
           f"- Sürüm: {row['version']} (kod {row['version_code']}) · {build_info.APPLICATION_ID}",
           f"- Cihaz: {row['device'] or '—'}",
           f"- Başladı: {row['started'][:16].replace('T', ' ')} UTC · "
           + (f"bitti: {row['finished'][:16].replace('T', ' ')} UTC" if row['finished'] else 'sürüyor'),
           f"- Sonuç: {c['yes']} evet (Atölye kendisi {c['auto']}) · {c['no']} hayır · {c['skip']} atlandı · "
           f"{c['later']} sonraya · {len(STEPS) - len(answers)} denenmedi ya da izleniyor / {len(STEPS)} denetim", '']
    for g in p['groups']:
        out.append(f"## {g['title']} · {g['done']}/{g['total']}" + (f" · {g['no']} hayır" if g['no'] else ''))
        for s in [s for s in STEPS if s['group'] == g['code']]:
            a = answers.get(s['id'])
            mark = MARKS[a['answer'] if a else None]
            who = ' · Atölye doğruladı' if a and a['device'] == ATOLYE else '' if a else ' · ' + {
                'event': 'yaşanmadı', 'auto': 'izleniyor'}.get(kabul_kendisi.mode_of(s['id']), 'denenmedi')
            out.append(f"- {mark} **{s['id']}** ({DEVICES.get(s['device'], s['device'])}{who}) {s['see']}")
            if a and a['note']:
                out.append(f"  - Not: {a['note']}")
            if a:
                for key, text in json.loads(a['evidence'] or '{}').items():
                    if text:
                        out.append('  - Atölye: ' + text.replace('\n', '\n    '))
                errs = _error_lines(db, json.loads(a['errors'] or '[]'))
                for e in errs:
                    out.append('  - Hata kaydı: ' + e)
        out.append('')
    out.append('_Atölye kabul sihirbazının raporu; sürüm, cihaz ve zaman kendiliğinden eklendi._')
    return {'session': row['id'], 'markdown': '\n'.join(out), 'progress': p}


def _draft(db, row, a):
    s = STEP[a['step']]
    title = f"[Kabul {row['version']}] {kabul_adimlari.GROUPS[s['group']].split(' ', 1)[0]} · {s['id']}: " + \
        (a['note'].splitlines()[0][:70] if a['note'] else s['see'][:70])
    body = [f"**Sürüm:** {a['version']}  ", f"**Cihaz:** {a['device'] or row['device'] or '—'}  ",
            f"**Adım:** {s['id']} · {kabul_adimlari.GROUPS[s['group']]} · {DEVICES.get(s['device'], s['device'])}  ",
            f"**Zaman:** {a['answered'][:16].replace('T', ' ')} UTC  ", f"**Kaynak:** docs/SON_HAL.md {s.get('source', '')}",
            '', '**Yapılan**', s['do'], '', '**Beklenen**', s['see'], '',
            '**Görülen (sahibin notu)**', a['note'] or '—']
    ev = {k: v for k, v in json.loads(a['evidence'] or '{}').items() if v}
    if ev:
        body += ['', '**Atölye’nin eklediği kanıt**', '```', *ev.values(), '```']
    errs = _error_lines(db, json.loads(a['errors'] or '[]'))
    if errs:
        body += ['', '**Bu adım sırasında hata kaydına düşenler**', *(f'- {e}' for e in errs),
                 '(Ayrıntılı taslak: Çalışma araçları → Gelişim → Hata kaydı → Hata taslağı)']
    body += ['', '_Atölye kabul sihirbazından taslak. Göndermeden önce gözden geçir._']
    return {'step': s['id'], 'title': title, 'body': '\n'.join(body), 'state': a['draft'] or 'new'}


def drafts(db, session_id=None):
    row = _pick_session(db, session_id)
    answers = _answers(db, row['id'])
    items = [_draft(db, row, answers[sid]) for sid in ORDER if sid in answers and answers[sid]['answer'] == 'no']
    return {'session': row['id'], 'items': items,
            'note': 'Her “Hayır” için bir GitHub hata taslağı. Onaylayınca metin panoya hazırlanır; gönderim sende.'}


def decide_draft(db, data):
    row = _pick_session(db, studio.field(data, 'session', 32, False) or None)
    sid = studio.field(data, 'step', 40)
    action = studio.field(data, 'action', 16)
    target = {'draft_approve': 'approved', 'draft_dismiss': 'dismissed', 'draft_reopen': ''}.get(action)
    if target is None:
        raise ValueError('Geçerli bir taslak işlemi seç.')
    a = db.execute("SELECT * FROM acceptance_answers WHERE session=? AND step=? AND answer='no'", (row['id'], sid)).fetchone()
    if not a:
        raise ValueError('Bu adım için hata taslağı yok.')
    db.execute('UPDATE acceptance_answers SET draft=? WHERE session=? AND step=?', (target, row['id'], sid))
    a = dict(a)
    a['draft'] = target
    return _draft(db, row, a)


def handle(db, data, ctx=None, phone=False):
    action = studio.field(data, 'action', 16)
    if action == 'start':
        return start(db, data, ctx, phone)
    if action == 'answer':
        return answer(db, data, ctx, phone)
    if action == 'goto':
        return goto(db, data, ctx)
    if action == 'back':
        return back(db, ctx)
    if action == 'pause':
        return pause(db)
    if action == 'restart':
        return restart(db, ctx, data)
    if action == 'fps':
        return kabul_kendisi.record_fps(db, data)
    if action == 'report':
        return report(db, studio.field(data, 'session', 32, False) or None)
    if action == 'drafts':
        return drafts(db, studio.field(data, 'session', 32, False) or None)
    if action.startswith('draft_'):
        return decide_draft(db, data)
    raise ValueError('Geçerli bir kabul işlemi seç.')
