"""Silsileyle haber (4 Aralık 2026 kullanıcı kararı): dikkat isteyen her an sana ajan → oda → Meczup yoluyla ulaşır.

Kart karar yeridir (masada Bugün, telefonda Onay; düğmeler orada). Aynı haber Meczup sohbetine Meczup'un ağzından,
işin hangi odadan geldiğiyle birlikte tek mesaj olarak düşer; her durum için bir kez (aynı anahtar ikinci kez yazılmaz).
Cevabı karttaki düğmeyle verirsin (yazılı cevabı işe çeviren bir yol yok; bkz. SON_HAL 6w gözlem a). Yalnız son üç günün dikkat isteyen kayıtlarına bakılır (eski
veriyle sel olmaz). Bildirimler 0 token: metin yerelde yazılır ve modele giden sohbet geçmişine girmez (S9).

S9 (4 Aralık kullanıcı kararı): eski onay türleri de aynı sesle gelir — ekip teslimi (oda → Meczup → sen), yayın onayı
ve Meczup'un son onay paketi.
"""
import hashlib
import json
import re
import sqlite3

import workspace_tools as studio

ROOMS = {
    'Müzisyen': 'Müzik Atölyesi', 'Redaktör': 'Yazı Atölyesi', 'Kurgu': 'Görsel ve Kurgu',
    'Tasarı': 'Tasarı Odası', 'analysis': 'Analiz Masası', 'finance': 'Finans',
    'social': 'Sosyal Medya', 'marketing': 'Pazarlama', 'mail': 'İş Birlikleri', 'ledger': 'Muhasebe',
}
WINDOW_DAYS = 3


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


RESULT = 'sonuc'  # L8 (Ö12): sonucun kendisi bildirimden ayrı görünür ("Meczup · sonuç"); `model` sütununda işaret


def post(db, key, text, limit=2000, kind=''):
    """Meczup sohbetine bildirim turu (sahip mesajı yok). Aynı anahtar bir kez. M26: sonuç metni daha uzun olabilir.
    `kind=RESULT`: işin sonucu (ekranda "Meczup · sonuç"); modele giden geçmişe yine girmez (S9)."""
    request_id = 'bildirim:' + hashlib.sha256(key.encode()).hexdigest()[:40]
    if db.execute('SELECT 1 FROM meczup_conversation WHERE request_id=?', (request_id,)).fetchone():
        return False
    db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), request_id, '', text[:limit], 'bildirim', kind, 0, '', studio.stamp()))
    return True


TAIL = ' Kararın kartta.'


def line(room, work_title, message, ask=True, agent=''):
    tail = TAIL if ask else ''
    if not room:  # Meczup'un kendi haberi (son paket): "bildirdi" yok
        return f'{work_title}: {message}{tail}' if work_title else f'{message}{tail}'
    who = ROOMS.get(room, room) + (f' ({agent})' if agent else '')
    return f'{who} bildirdi · {work_title}: {message}{tail}'


def _since():
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)).isoformat(timespec='microseconds')


def _suno(db, titles, since):
    import json
    posted = 0
    for row in db.execute("SELECT * FROM suno_jobs WHERE seen=0 AND updated>=? AND state IN "
                          "('onay','soru','elle','secim','hata','baglanti','tamam') ORDER BY updated", (since,)).fetchall():
        note = row['note'] or ''
        state = row['state']
        title = row['title'] or titles.get(row['work'], '')
        if state == 'tamam' and note.startswith(('Sürüm ', 'Suno’dan getirdiğin')):
            continue  # sahibin kendi seçimi/eklemesi: haber gerekmez
        message = {
            'secim': f'Suno’da “{title}” için {len(json.loads(row["remote"] or "{}").get("clips") or []) or "birkaç"} sürüm üretti; dinleyip beğendiğini seçmeni bekliyorum.',
            'onay': f'{note} Onayını bekliyorum.',
            'soru': note,
            'elle': f'“{title}” işini Suno’da senin yapman gerekiyor: {note}',
            'hata': f'“{title}” Suno işi durdu: {note}',
            'baglanti': f'“{title}” için Suno bağlantısı gerekiyor; bağlarsan kendim üretirim.',
            'tamam': note,
        }[state]
        if post(db, f"suno:{row['id']}:{state}:{row['reason']}",
                line('Müzisyen', titles.get(row['work'], ''), message, ask=state != 'tamam')):
            posted += 1
    return posted


def _music(db, titles, since):
    posted = 0
    for row in db.execute("SELECT * FROM music_ops WHERE seen=0 AND updated>=? AND state IN ('tamam','hata','soru')",
                          (since,)).fetchall():
        message = {'tamam': f"{row['label']} bitti; dosya eserde. Beğenmezsen kartta Geri al var.",
                   'hata': row['note'], 'soru': row['note']}[row['state']]
        if post(db, f"miks:{row['id']}:{row['state']}",
                line('Müzisyen', titles.get(row['work'], ''), message, ask=row['state'] != 'tamam', agent='Ses Prodüktörü')):
            posted += 1
    return posted


def _flow(db, titles, since):
    posted = 0
    if _has(db, 'flow_requests'):
        for row in db.execute("SELECT * FROM flow_requests WHERE state IN ('bekliyor','uyumsuz') AND updated>=?",
                              (since,)).fetchall():
            what = (f"{row['label']} Flow’da üretilecek; istem, biçim ve süre hazır. Klibi getirince sahnesine kendim yerleştiririm."
                    if row['state'] == 'bekliyor' else
                    f"{row['label']} için gelen klibin yönü tutmuyor; yerleştireyim mi, çıkarayım mı?")
            if post(db, f"flow:{row['id']}:{row['state']}", line('Kurgu', titles.get(row['work'], ''), what)):
                posted += 1
    if _has(db, 'flow_sound'):
        for row in db.execute("SELECT * FROM flow_sound WHERE seen=0 AND updated>=? AND state IN ('yenilendi','efekt-bekliyor','sorunlu')",
                              (since,)).fetchall():
            if post(db, f"flowses:{row['request']}:{row['state']}",
                    line('Kurgu', titles.get(row['work'], ''), row['note'], ask=row['state'] != 'yenilendi')):
                posted += 1
    return posted


def _deliveries(db, titles, since):
    """Ekip teslimi onay bekliyor: her (iş, sürüm) için bir kez."""
    posted = 0
    if not (_has(db, 'company_jobs') and _has(db, 'company_deliveries')):
        return 0
    chained = _chain_jobs(db)
    for row in db.execute("SELECT j.id,j.work,j.room,j.agent,j.title,MAX(d.version) AS version,MAX(d.created) AS created "
                          "FROM company_jobs j JOIN company_deliveries d ON d.job=j.id WHERE j.state='Onay bekliyor' "
                          "GROUP BY j.id HAVING MAX(d.created)>=?", (since,)).fetchall():
        if row['id'] in chained:
            continue
        message = f"“{row['title']}” teslimi geldi (v{row['version']}); onayını bekliyor."
        if post(db, f"teslim:{row['id']}:{row['version']}",
                line(row['room'], titles.get(row['work'], ''), message, agent=row['agent'])):
            posted += 1
    return posted


def _publications(db, titles, since):
    """Yayın onayı: yayın odası (Sosyal Medya) adına, her yayın için bir kez."""
    posted = 0
    if not _has(db, 'publication'):
        return 0
    for row in db.execute("SELECT id,work,title,platform,due FROM publication WHERE status='Onay bekliyor' AND created>=?",
                          (since,)).fetchall():
        when = str(row['due'] or '')[:16].replace('T', ' ')
        message = f"“{row['title']}” {row['platform']} için hazır ({when}); yayın onayını bekliyor."
        if post(db, f"yayin:{row['id']}", line('social', titles.get(row['work'] or '', '') or 'Yayın', message)):
            posted += 1
    return posted


def _goal_text(db, goal_id):
    """Zincirin hedef kimliği → sahibin talimat metni (ekrana ham kimlik çıkmaz)."""
    row = None
    if _has(db, 'autonomous_goals'):
        row = db.execute('SELECT goal FROM autonomous_goals WHERE id=?', (goal_id,)).fetchone()
    raw = str(row[0] if row else goal_id or '')
    if not row and re.fullmatch(r'[0-9a-f]{32}', raw):
        raw = ''  # kaydı bulunamayan kimlik ekrana çıkmaz
    text = ' '.join((raw.split('Konuşmada kararlaştırılan iş:')[0].strip() or raw).split())  # altındaki konuşma odalar içindir, ad değildir
    return (text[:80] + ('…' if len(text) > 80 else '')) if text else 'iş'


def _chain_jobs(db):
    """Bir zincirin aşaması olan ekip işleri: teslimleri sahibe son paketle gelir, ayrıca haber olmaz."""
    if not (_has(db, 'hierarchy_chains') and _has(db, 'personal_runs') and _has(db, 'autonomous_goal_steps')):
        return set()
    return {r[0] for r in db.execute("""SELECT s.job FROM autonomous_goal_steps s
        JOIN personal_runs r ON r.goal=s.goal JOIN hierarchy_chains c ON c.run=r.id WHERE s.job IS NOT NULL""")}


def _packages(db, titles, since):
    """Meczup'un son paketi. M26 (sahip, 8 Aralık): sohbete kayıt ya da "kararın kartta" satırı değil, sonucun
    kendisi gelir (yazının / dosyanın kendisi); sahip doğal dille cevap verir (düzelt / paylaş / teşekkürler /
    sil). Sonuç işin verildiği sohbete düşer: oda sohbetinden verilen iş o oda sohbetine de. Her tur bir kez."""
    import chain_keeper
    posted = 0
    if not _has(db, 'hierarchy_chains'):
        return 0
    for row in db.execute("SELECT run,work,goal,revision_round,supervisor FROM hierarchy_chains "
                          "WHERE state IN ('awaiting_owner_approval','awaiting_owner') AND updated>=?", (since,)).fetchall():
        import kendi_kurgu
        if kendi_kurgu.announced(db, row['run']):
            continue  # L17: biten klip sohbete kendi satırıyla (izlenebilir) geldi
        goal = _goal_text(db, row['goal'])
        found = chain_keeper.result(db, row['run'], row['revision_round'])
        text = chain_keeper.result_message(found)
        key = f"paket:{row['run']}:{row['revision_round']}"
        ayni = bool(text) and chain_keeper.degismedi(db, row['run'], row['revision_round'])
        if ayni:  # ADR-069: aynı yazı yeni sonuç diye sunulmaz
            import anlama
            text = (f"“{anlama.is_adi(db, row['run'])}” düzeltmesini denedim ama yazı öncekiyle aynı kaldı. "
                    'Neresi nasıl değişsin, biraz daha açık söylersen yeniden denerim.')
        if text:
            # L7 (K9): oda/ajan sohbetinden verilen işin sonucu yalnız o sohbete döner (Meczup sohbetine ikinci kez değil).
            if _room_scope(db, row['run']) is not None:
                if _to_room(db, row['run'], key, text):
                    posted += 1
            elif post(db, key, text, limit=chain_keeper.RESULT_LIMIT + 1500, kind=RESULT):
                posted += 1
            if ayni:
                continue
            import usta  # GEL-026-C3: sonuçtan sonra Meczup'un usta gözü (okuma bittiyse, bir kez)
            if usta.offer(db, row['run'], row['revision_round']):
                posted += 1
            import kapak  # GEL-026-C4: kapak adayları varsa son seçimi Meczup sorar (Bugün'e de düşer)
            if kapak.ask(db, row['run'], row['revision_round']):
                posted += 1
            import eposta_teslim  # GEL-026-D1: alıcısı olmayan e-postada Meczup kimlere gideceğini sorar
            if eposta_teslim.ask(db, row['run'], row['revision_round']):
                posted += 1
            continue
        direct = row['supervisor'] and row['supervisor'] != 'Meczup'
        room = row['supervisor'] if direct else ''
        message = f"“{goal}” hazır; eserde."
        if say(db, chain_keeper.conversation_of(db, row['run']) if _room_scope(db, row['run']) else 'meczup',
               key, line(room, titles.get(row['work'], ''), message, ask=False), kind=RESULT):
            posted += 1
    return posted


def _room_scope(db, run):
    """İş bir oda/ajan sohbetinden verildiyse o sohbetin kapsamı, değilse None."""
    import chain_keeper
    import meczup_intent
    conversation = chain_keeper.conversation_of(db, run)
    if not conversation or conversation == 'meczup' or not _has(db, 'conversation'):
        return None
    try:
        scope = meczup_intent.parse_conversation(conversation)
    except ValueError:
        return None
    return scope if scope.get('room') else None


def _to_room(db, run, key, text):
    """İş bir oda sohbetinden verildiyse sonuç o sohbete düşer (bir kez)."""
    scope = _room_scope(db, run)
    if scope is None:
        return False
    marker = 'bildirim:' + hashlib.sha256(key.encode()).hexdigest()[:40]
    if db.execute('SELECT 1 FROM conversation WHERE id=?', (marker[:64],)).fetchone():
        return False
    speaker = scope['agent'] or ROOMS.get(scope['room'], scope['room'])
    db.execute('INSERT INTO conversation VALUES (?,?,?,?,?,?,?,?)',
               (marker[:64], scope['work'], scope['room'], scope['agent'], '',
                json.dumps([{'agent': speaker, 'text': text[:6000]}], ensure_ascii=False), '[]', studio.stamp()))
    return True


def say(db, conversation, key, text, kind=''):
    """M18: Meczup'un tek satırı işin verildiği sohbete (bir kez, 0 token). Döner: tur kimliği ('' yazılmadıysa)."""
    import meczup_intent
    marker = 'bildirim:' + hashlib.sha256(key.encode()).hexdigest()[:40]
    if not conversation or conversation == 'meczup':
        return marker if _has(db, 'meczup_conversation') and post(db, key, text, kind=kind) else ''
    try:
        scope = meczup_intent.parse_conversation(conversation)
    except ValueError:
        return ''
    if not _has(db, 'conversation') or db.execute('SELECT 1 FROM conversation WHERE id=?', (marker[:64],)).fetchone():
        return ''
    speaker = scope['agent'] or 'Meczup'
    db.execute('INSERT INTO conversation VALUES (?,?,?,?,?,?,?,?)',
               (marker[:64], scope['work'], scope['room'], scope['agent'], '',
                json.dumps([{'agent': speaker, 'text': text[:2000]}], ensure_ascii=False), '[]', studio.stamp()))
    return marker[:64]


def latest_turn(db, conversation):
    """Sohbetin son turunun kimliği (Meczup sohbetinde istek kimliği)."""
    import meczup_intent
    if not conversation or conversation == 'meczup':
        if not _has(db, 'meczup_conversation'):
            return ''
        row = db.execute('SELECT request_id FROM meczup_conversation ORDER BY created DESC, rowid DESC LIMIT 1').fetchone()
        return row[0] if row else ''
    try:
        scope = meczup_intent.parse_conversation(conversation)
    except ValueError:
        return ''
    if not _has(db, 'conversation'):
        return ''
    row = db.execute('SELECT id FROM conversation WHERE work=? AND room=? AND agent=? ORDER BY created DESC, rowid DESC '
                     'LIMIT 1', (scope['work'], scope['room'], scope['agent'])).fetchone()
    return row[0] if row else ''


def _approved(db, titles, since):
    """M2: sahip son paketi onaylayınca sonuç aynı sohbete bir kez döner (karar istemez)."""
    posted = 0
    if not _has(db, 'hierarchy_chains'):
        return 0
    import chain_keeper
    for row in db.execute("SELECT run,work,goal,revision_round FROM hierarchy_chains "
                          "WHERE state='approved' AND updated>=?", (since,)).fetchall():
        if chain_keeper.decided_in_chat(db, row['run'], row['revision_round']):
            continue  # M26: sahip sohbette cevap verdi; Meczup'un cevabı o turda
        goal = _goal_text(db, row['goal'])
        if post(db, f"onaylandi:{row['run']}:{row['revision_round']}",
                line('', titles.get(row['work'], ''), f"“{goal}” onaylandı; teslimler esere işlendi.", ask=False)):
            posted += 1
    return posted


def _finance(db, since):
    """S10: günlük piyasa özeti — Makro Analist → Finans → Meczup → sen; her rapor için bir kez."""
    if not _has(db, 'finance_reports'):
        return 0
    posted = 0
    for row in db.execute("SELECT id,headline,day FROM finance_reports WHERE state='hazir' AND seen=0 AND created>=?",
                          (since,)).fetchall():
        import oda_verisi
        message = f"Günlük piyasa özeti hazır ({oda_verisi._gun(row['day'])}): {row['headline']}"
        if post(db, f"finans:{row['id']}", line('finance', 'Piyasa', message, ask=False, agent='Makro Analist')):
            posted += 1
    return posted


def sync(db):
    """Dikkat isteyen yeni anları Meczup sohbetine taşır. Döner: yazılan mesaj sayısı."""
    if not _has(db, 'meczup_conversation'):
        return 0
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    since = _since()
    posted = 0
    if _has(db, 'suno_jobs'):
        posted += _suno(db, titles, since)
    if _has(db, 'music_ops'):
        posted += _music(db, titles, since)
    posted += _flow(db, titles, since)
    posted += _deliveries(db, titles, since)
    posted += _publications(db, titles, since)
    posted += _packages(db, titles, since)
    posted += _approved(db, titles, since)
    posted += _finance(db, since)
    try:
        import meczup_ihtiyac  # M18-c: sohbetten başlamayan işin oda önerisi sohbete tek satır
        posted += meczup_ihtiyac.post_offers(db)
        import elle_yayin  # M21-b: elle yayınlanan gönderinin bağlantısını Meczup sorar
        posted += elle_yayin.post_asks(db)
    except sqlite3.Error:
        pass
    return posted
