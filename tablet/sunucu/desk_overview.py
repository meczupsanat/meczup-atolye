"""S12 — Masa özeti (0 token, yalnız yerel sayım).

* ``live_status``: üst durum çubuğu ve oda düğümü rozetleri için **aktif çalışanlar**
  (kullanıcı tasarımı): hangi odada kaç iş yürüyor, kaç onay bekliyor. Bir Meczup zinciri
  hem bir koşu hem bir oda işi açtığı için aynı iş iki kez sayılmaz.
* ``model_status``: "Yerel Kip" yerine anlaşılır model durumu (bağlı model + bütçe uyarısı).
* ``daily_brief``: Bugün paneli boşken dört "0" yerine Meczup'un günlük özeti.
* ``work_cards``: Eserler listesi için tür, durum, sıradaki adım ve küçük görsel.
"""
import json
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp', '.gif')
THUMB_MAX_BYTES = 4 * 1024 * 1024
RUNNING_JOB_STATES = ('Açık', 'Çalışıyor', 'Düzeltme istendi')


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone())


def live_status(db, tasks=()):
    role_room = {agent: room for room, agents in studio.ROOMS.items() for agent in agents}
    rooms = {key: {'running': 0, 'approvals': 0} for key in studio.ROOMS}
    agents = set()
    # Koşuya bağlı oda işleri koşunun parçasıdır; ayrı iş sayılmaz.
    linked = set()
    if _has(db, 'autonomous_goal_steps') and _has(db, 'personal_runs'):
        linked = {r[0] for r in db.execute(
            "SELECT s.job FROM autonomous_goal_steps s JOIN personal_runs r ON r.goal=s.goal "
            "WHERE s.job IS NOT NULL AND r.state IN ('running','queued','awaiting_review')")}
        # Duran koşunun oda işi "çalışıyor" sayılmaz (cihazda "1 iş çalışıyor" yanılgısı).
        stopped_jobs = {r[0] for r in db.execute(
            "SELECT s.job FROM autonomous_goal_steps s JOIN personal_runs r ON r.goal=s.goal "
            "WHERE s.job IS NOT NULL AND r.state='blocked'")}
    else:
        stopped_jobs = set()
    loose_jobs = 0
    for row in db.execute('SELECT id,room,agent,state FROM company_jobs WHERE state IN (?,?,?,?)',
                          RUNNING_JOB_STATES + ('Onay bekliyor',)):
        bucket = rooms.setdefault(row['room'], {'running': 0, 'approvals': 0})
        if row['state'] == 'Onay bekliyor':
            bucket['approvals'] += 1
            continue
        if row['id'] in stopped_jobs:
            continue
        bucket['running'] += 1
        if row['agent']:
            agents.add(row['agent'])
        if row['id'] not in linked:
            loose_jobs += 1
    running_tasks = 0
    for task in tasks:
        state = task.get('state')
        roles = task.get('roles') or ()
        if isinstance(roles, str):
            try:
                roles = json.loads(roles)
            except ValueError:
                roles = ()
        if state in ('Kuyrukta', 'Çalışıyor'):
            running_tasks += 1
            for role in roles:
                agents.add(role)
                room = role_room.get(role) or (role if role in rooms else '')
                if room:
                    rooms[room]['running'] += 1
        elif state == 'Onay bekliyor':
            for role in roles[:1]:
                room = role_room.get(role) or (role if role in rooms else '')
                if room:
                    rooms[room]['approvals'] += 1
    runs = db.execute("SELECT COUNT(*) FROM personal_runs WHERE state IN ('running','queued')").fetchone()[0] \
        if _has(db, 'personal_runs') else 0
    meczup_approvals = db.execute(
        "SELECT COUNT(*) FROM hierarchy_chains WHERE state IN ('awaiting_owner_approval','awaiting_owner')"
    ).fetchone()[0] if _has(db, 'hierarchy_chains') else 0
    active_rooms = sorted(k for k, v in rooms.items() if v['running'])
    stopped = db.execute("SELECT COUNT(*) FROM personal_runs WHERE state='blocked'").fetchone()[0] \
        if _has(db, 'personal_runs') else 0
    return {'rooms': rooms, 'active_rooms': active_rooms, 'agents': len(agents), 'stopped': stopped,
            'jobs': runs + loose_jobs + running_tasks, 'meczup_approvals': meczup_approvals,
            'room_count': len(studio.ROOMS)}


def live_label(status, approvals=0):
    """"2 oda · 3 ajan · 1 iş çalışıyor" ya da "Sakin · 10 oda hazır". L7 (Ö1): duran iş varken "Sakin" yazılmaz."""
    stopped = f"{status['stopped']} iş durdu" if status.get('stopped') else ''
    if status['jobs'] or status['active_rooms']:
        text = (f"{len(status['active_rooms'])} oda · {status['agents']} ajan · "
                f"{max(status['jobs'], 1 if status['active_rooms'] else 0)} iş çalışıyor")
        if stopped:
            text += ' · ' + stopped
    else:
        text = stopped or f"Sakin · {status['room_count']} oda hazır"
    if approvals:
        text += f' · {approvals} onay'
    return text


def model_status(db, *, gemini=False, gemini_paid=False, gateways=()):
    connected = [g for g in gateways if g.get('connected') and g.get('enabled', True)]
    names = {'local_openai': 'Yerel model', 'anthropic': 'Claude', 'openai': 'OpenAI'}
    if gemini or gemini_paid:
        label, level = 'Gemini bağlı', 'ok'
        if gemini_paid and not gemini:
            label = 'Gemini bağlı · ücretli'
        import model_hali
        down = model_hali.kesinti()  # anahtar kayıtlı diye yeşil kalmaz: son dakikalarda cevap verdi mi?
        if down and model_hali.deneniyor():
            label = 'Gemini · yedek model deneniyor'
        elif down:
            label, level = model_hali.ETIKET[down['neden']], 'warn'
    elif connected:
        label, level = names.get(connected[0]['provider'], connected[0]['provider']) + ' bağlı', 'ok'
    else:
        label, level = 'Model bağlı değil · yerel çalışma', 'off'
    detail = 'Modeller Ayarlar → Bağlantılar’dan bağlanır.'
    if level == 'warn':
        detail = model_hali.cumle()
    try:
        import autonomy_policy
        budget = autonomy_policy.budget_status(db)
        if budget['level'] in ('warn', 'over') and level != 'off':
            label += f" · bütçe %{int(budget['ratio'] * 100)}"
            level = budget['level']
            detail = budget['message']
    except Exception:
        pass
    return {'label': label, 'level': level, 'detail': detail}


def _greeting(now):
    hour = (now + timedelta(hours=3)).hour  # Europe/Istanbul (UTC+3, yaz saati yok)
    if hour < 6:
        return 'İyi geceler.'
    if hour < 12:
        return 'Günaydın.'
    if hour < 18:
        return 'İyi günler.'
    return 'İyi akşamlar.'


def daily_brief(db, now=None):
    """Meczup'un günlük özeti: kısa, yerel, her satır bir gözlem. Boş satır yazılmaz."""
    now = now or datetime.now(timezone.utc)
    stamp = now.isoformat()
    lines = []
    since = (now - timedelta(days=1)).isoformat()
    if _has(db, 'nightly_backup'):
        # S7: yalnız dikkat gerektiğinde tek satır (ilk yedek yok ya da 3 günden eski).
        row = db.execute('SELECT * FROM nightly_backup WHERE id=1').fetchone()
        if row and (not row['last_ok'] or row['last_ok'] < (now - timedelta(days=3)).isoformat()):
            import nightly_backup
            head = 'Gece yedeği ' + ('henüz alınmadı' if not row['last_ok'] else '3 günden uzun süredir alınmadı')
            error = row['last_error']
            wait = row['last_wait'] if 'last_wait' in row.keys() else ''
            if error and nightly_backup.needs_owner(error):
                # L9 (Ö3): Ayarlar'a yönlendirme yok; Meczup sohbette ve Onay'da soruyor (yedek_sorusu).
                lines.append(head + f" ({error.rstrip('.')}); Meczup soruyor.")
            elif error:
                lines.append(head + f" ({error.rstrip('.')}); Atölye saatte bir kendisi yeniden deniyor.")
            elif wait:
                lines.append(head + f" ({wait}); koşullar uyunca Atölye kendisi alacak.")
            elif row['last_ok']:
                lines.append(head + '; Atölye bu gece kendisi yeniden deneyecek.')
        elif row and '"fallback": true' in (row['last_summary'] or ''):
            # L2: Google yokken tablet içine geçici yedek alındı; asıl hedef için tek satır.
            lines.append('Gece yedeği şimdilik tablet içinde; Drive’a gitmesi için Google hesabı bağlanmalı.')
    if _has(db, 'update_checks'):
        try:  # L13 (Ö55): sürüm denetimi susmasın — sahibin yapacağı bir şey varsa ya da bir gündür yapılamıyorsa tek satır
            import guncelleme
            update = guncelleme.status(db, now)
            if update['attention']:
                lines.append(update['line'])
        except Exception:  # noqa: BLE001 — özet satırı Bugün'ü düşürmez
            pass
    notices = []
    try:
        # S27: yeni modelin fiyatı doğrulanmadı / rolü belirsiz (tek satır); kapanan model taşındı (geri al).
        import model_catalog
        import model_usage
        for item in model_catalog.brief(db, model_catalog.catalog(), model_usage.price_verified):
            if item.get('id'):
                notices.append(item)
            else:
                lines.append(item['text'])
    except Exception:
        pass
    if _has(db, 'mp4_station_jobs'):
        # S8: yalnız iş bir günden uzun süredir bilgisayarı bekliyorsa.
        import mp4_station
        line = mp4_station.brief_line(db)
        if line:
            lines.append(line)
    if _has(db, 'company_deliveries'):
        delivered = db.execute('SELECT COUNT(*) FROM company_deliveries WHERE created>=?', (since,)).fetchone()[0]
        if delivered:
            lines.append(f'Son 24 saatte {delivered} teslim geldi.')
    if _has(db, 'character_special_days'):
        try:
            import character_engine
            upcoming = character_engine.upcoming_special_days(db, days_ahead=7, now=now)
        except Exception:
            upcoming = []
        if upcoming:
            day = upcoming[0]
            when = 'Bugün' if day['days_left'] == 0 else ('Yarın' if day['days_left'] == 1 else f"{day['days_left']} gün sonra")
            more = f' (+{len(upcoming) - 1} özel gün bu hafta)' if len(upcoming) > 1 else ''
            lines.append(f"{when}: {day['title']}{more}.")
    try:  # S30-3: Google Takvim'deki bir sonraki etkinlik (önbellekten, 0 token)
        import dis_servisler
        line = dis_servisler.calendar_brief(db, now)
        if line:
            lines.append(line)
    except Exception:
        pass
    publication = db.execute(
        "SELECT title,platform,due FROM publication WHERE status IN ('Onaylandı','Planlandı','Onay bekliyor') "
        "AND due>? ORDER BY due LIMIT 1", (stamp,)).fetchone() if _has(db, 'publication') else None
    if publication:
        lines.append(f"Sıradaki yayın: {publication['title']} · {publication['platform']} · {publication['due'][:16].replace('T', ' ')}.")
    if _has(db, 'memory_agenda'):
        agenda = db.execute("SELECT title FROM memory_agenda WHERE state='active' AND expires>? "
                            "ORDER BY created DESC LIMIT 2", (stamp,)).fetchall()
        if agenda:
            lines.append('Gündemde: ' + ' · '.join(r['title'] for r in agenda) + '.')
    if _has(db, 'inspiration_sources'):
        unread = db.execute("SELECT COUNT(*) FROM inspiration_sources WHERE access_state='link_only'").fetchone()[0]
        if unread:
            lines.append(f'Esin Atlası’nda {unread} okunmamış kaynak var.')
    if _has(db, 'next_round_ideas'):
        fresh = db.execute("SELECT COUNT(*) FROM next_round_ideas WHERE state='new'").fetchone()[0]
        if fresh:
            lines.append(f'Sonraki tur kutusunda {fresh} yeni öneri (kod gerektirir).')
    try:
        import autonomy_policy
        budget = autonomy_policy.budget_status(db)
        if budget['level'] != 'off':
            spent = f"{budget['spent_usd']:.2f}".replace('.', ',')
            cap = f"{budget['cap_usd']:.2f}".replace('.', ',').removesuffix(',00')
            lines.append(f'Bu ay model harcaması {spent} $ / {cap} $.')
    except Exception:
        pass
    try:  # L5: ücretsiz anahtar faturalı projedeyse "ücretsiz" çağrılar ücretlenir (bağlanırken denetlendi)
        row = db.execute("SELECT value FROM atelier_prefs WHERE key='free_key_billing'").fetchone()
        if row and row[0] and json.loads(row[0]).get('state') == 'billed':
            lines.append('Ücretsiz Gemini anahtarının projesinde faturalama açık: o anahtarla yapılan çağrılar da '
                         'ücretlenip bütçeye yazılıyor. Ücretsiz anahtarı faturalamasız ayrı bir projeden almak gerekir.')
    except Exception:
        pass
    try:
        import studio_automation  # M6: kaynak başına kart yerine tek satır (Meczup okudu, K'si işine yarar)
        line = studio_automation.sources_line(db, now.isoformat())
        if line:
            lines.append(line)
    except Exception:
        pass
    try:
        import model_learning  # M2c: model çağrısı haftalık sayısı + öğrenilmiş iniş satırları (Geri al)
        line = model_learning.weekly_line(db, now)
        if line:
            lines.append(line)
        import is_siniflari  # L23: benzer işler birikince belirginleşen iş sınıfı (Geri al)
        notices = model_learning.notices(db) + is_siniflari.notices(db) + notices
        import owner_actions  # M4: uygulanan otomasyon önerisi (Geri al / Tamam)
        notices = owner_actions.notices(db) + notices
        import meczup_self  # M2c: karakter önerileri (Ekle / Hayır)
        notices = meczup_self.character_notices(db) + notices
    except Exception:
        pass
    try:
        import flow_requests  # S26: Flow'da üret görevleri ve sahnesi sorulan klipler (kart olarak)
        flow = flow_requests.brief(db)
        import flow_sound  # S26-b: ses yenilendi / efekt bekliyor satırları, ElevenLabs önerisi
        flow.update(flow_sound.brief(db))
        import kendi_kurgu  # L17: tablette klibi açık ekran kaydeder
        making = kendi_kurgu.waiting_record(db)
        if making:
            lines.append(f"“{making['title']}” klibini kurguluyorum ({making['seconds']} sn); bu ekran açık kaldıkça sürer, bitince sohbete getiririm.")
    except Exception:
        flow = {'requests': [], 'unmatched': [], 'sound': [], 'offer': None}
    try:
        import suno_music  # 6v: Suno işleri (onay, elle görev, soru, tamam + Geri al)
        suno = suno_music.brief(db)
    except Exception:
        suno = []
    try:
        import music_room  # 6v: miksaj işleri (tamam + Geri al, hata, soru)
        music = music_room.brief(db)
    except Exception:
        music = []
    try:
        advice = suno_music.studio_advice(db)
    except Exception:
        advice = None
    if advice:
        lines.append('Suno Studio önerim var (Müzik paneli): gerekçesi orada.')
    waiting = sum(1 for j in suno if j['state'] in ('onay', 'soru'))
    if waiting:
        lines.insert(0, f'Suno’da senden yanıt bekleyen {waiting} müzik işi var.')
    picking = sum(1 for j in suno if j['state'] == 'secim')
    if picking:
        lines.insert(0, f'Suno’da dinleyip seçmeni bekleyen {picking} şarkı var.')
    if flow['requests']:
        lines.insert(0, f"Flow’da üretilecek {len(flow['requests'])} sahne var; istemler kartlarda hazır.")
    try:
        import finance_desk  # S10: günlük piyasa özeti kartı (Finans → Meczup)
        finance = finance_desk.brief(db)
    except Exception:
        finance = None
    try:
        import acceptance_wizard  # S16/M7: duraklatılmış oturumda "Sürdür" kartı (yeni sürümde kendisi başlar)
        acceptance = acceptance_wizard.brief(db)
    except Exception:
        acceptance = None
    if not lines:
        lines.append('Bugün sakin: yürüyen iş, bekleyen onay ya da yaklaşan yayın yok.')
    try:
        import owner_touch  # M4: en üstte "Bugünkü dokunuş N (dün M)" (S28 ölçüsü)
        line = owner_touch.daily_line(db, now)
        if line:
            lines.insert(0, line)
    except Exception:
        pass
    return {'acceptance': acceptance, 'greeting': _greeting(now), 'lines': lines[:6], 'model_notices': notices[:4], 'flow': flow, 'suno': suno, 'music': music,
            'finance': finance,
            'hint': 'Meczup’a bir iş yazdığında burada yürüyen işler ve onayların görünür.'}


def _thumb(db, work, root):
    if root is None:
        return None
    rows = db.execute('SELECT id,name,size FROM assets WHERE work=? ORDER BY created DESC LIMIT 40', (work,)).fetchall()
    for row in rows:
        if str(row['name']).lower().endswith(IMAGE_EXT) and 0 < int(row['size'] or 0) <= THUMB_MAX_BYTES:
            return row['id']
    return None


def work_cards(db, root=None):
    """Her eser için kart bilgisi: durum, sıradaki adım, küçük görsel (varsa)."""
    cards = {}
    chains = {}
    if _has(db, 'hierarchy_chains'):
        for row in db.execute("SELECT work,state FROM hierarchy_chains WHERE state IN "
                              "('running','awaiting_owner','awaiting_owner_approval') ORDER BY updated DESC"):
            chains.setdefault(row['work'], set()).add(row['state'])
    profiles = {}
    if _has(db, 'project_profiles'):
        profiles = {r['work']: r['series'] for r in db.execute('SELECT work,series FROM project_profiles') if r['series']}
    for work in db.execute('SELECT id,title,kind FROM works'):
        wid = work['id']
        jobs = {r['state']: r['n'] for r in db.execute(
            'SELECT state,COUNT(*) AS n FROM company_jobs WHERE work=? GROUP BY state', (wid,))}
        open_job = db.execute("SELECT title FROM company_jobs WHERE work=? AND state IN ('Açık','Düzeltme istendi') "
                              "ORDER BY created LIMIT 1", (wid,)).fetchone()
        assets = db.execute('SELECT COUNT(*) FROM assets WHERE work=?', (wid,)).fetchone()[0]
        states = chains.get(wid, set())
        waiting = jobs.get('Onay bekliyor', 0)
        if states & {'awaiting_owner', 'awaiting_owner_approval'}:
            status, tone, step = 'Onayını bekliyor', 'approval', 'Meczup’un son onay paketini incele.'
        elif waiting:
            status, tone, step = f'{waiting} teslim onay bekliyor', 'approval', 'Gelen teslimi incele.'
        elif 'running' in states or open_job:
            status, tone = 'Çalışıyor', 'running'
            step = (open_job['title'] if open_job else 'Meczup zinciri yürüyor.')
        elif not assets and not jobs:
            status, tone, step = 'Yeni', 'idle', 'İlk dosyayı ekle ya da Meczup’a ilk işi yaz.'
        else:
            done = jobs.get('Onaylandı', 0)
            status, tone = ('Sakin' if not done else f'{done} teslim onaylandı'), 'idle'
            step = 'Yeni bir hedef belirle.'
        cards[wid] = {'status': status, 'tone': tone, 'next': step[:140], 'assets': assets,
                      'series': profiles.get(wid, ''), 'thumb': _thumb(db, wid, root)}
    return cards
