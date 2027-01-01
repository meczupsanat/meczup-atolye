"""L17 (Ö34) · Atölye klibi kendisi kurgular: birleştirme, kırpma, ses, jüri.

Sahip yalnız Flow'da üretir (karar). Son Flow klibi de sahnesine yerleşince gerisi Atölye'nindir:

1. **Hazır mı?** Bekleyen Flow sahnesi yok, klip sesinin incelemesi bitti, bu plan sürümünün videosu yok. Flow'suz
   (yalnız boyalı kare) planda sahibin tarz onayı beklenir; Flow'lu planda tarzı Atölye kendisi kilitler, sahip kararını
   biten klibe verir.
2. **Kurgu.** FFmpeg varsa sahneler sunucuda birleştirilir (``cinecode_studio.render_mp4``). Yoksa (tablet) açık Atölye
   ekranı aynı planı kendisi kaydeder (``web/kendi-kurgu.js``); kaydı tek ekran üstlenir. Üç kez olmazsa plan eşli
   bilgisayara gider.
3. **Jüri.** Altı soruluk jüri ücretsiz modelle bir kez çalışır; modele ulaşılamazsa puan uydurulmaz, klip jürisiz gelir.
4. **Sonuç.** Klip işin verildiği sohbete tek sonuç olarak gelir ve işin tek onayıdır ("düzelt / paylaş / teşekkürler /
   sil"); "paylaş" bu videoyu verir. Sahne değişirse (yeni klip, ses geri alındı) yeni sürüm yeniden kurgulanır.
"""
import json
from datetime import datetime, timedelta, timezone

import cinecode_studio
import flow_requests
import workspace_tools as studio

SOUND_WAIT_MINUTES = 30   # klip sesinin incelemesi bundan uzun sürerse beklenmez
RUN_MINUTES = 60          # yarıda kalan (uygulama kapanan) sunucu kurgusu bu süreden sonra yeniden sahiplenilir
RETRY_MINUTES = (5, 30, 120, 720)
RECORD_TRIES = 3
AWAITING = ('awaiting_owner_approval', 'awaiting_owner')


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS kendi_kurgu(
        board TEXT PRIMARY KEY, work TEXT NOT NULL, version INTEGER NOT NULL, state TEXT NOT NULL,
        run TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0, next_at TEXT NOT NULL DEFAULT '',
        error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS kendi_kurgu_sonuc(
        turn TEXT PRIMARY KEY, board TEXT NOT NULL, asset TEXT NOT NULL, name TEXT NOT NULL, created TEXT NOT NULL);
    """)


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _after(minutes):
    return (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat(timespec='microseconds')


def video_of(board):
    return board.get('rendered_mp4_asset') or board.get('rendered_webm_asset') or ''


def _clips(board):
    return [s['flow_request'] for s in board['scenes'] if s.get('source_kind') == 'flow_clip' and s.get('flow_request')]


def _sound_settled(db, clips, listening):
    """Klibin sesi incelenirken (yeniden üretilen ses sahneyi değiştirir) kurgu beklenir; model yoksa beklenmez."""
    if not (listening and clips and _has(db, 'flow_sound')):
        return True
    marks = ','.join('?' * len(clips))
    return not db.execute(f"SELECT 1 FROM flow_sound WHERE request IN ({marks}) AND state='bekliyor' AND updated>?",
                          (*clips, _after(-SOUND_WAIT_MINUTES))).fetchone()


def ready(db, board, *, listening=False):
    clips = _clips(board)
    if flow_requests.pending_count(board) or not (clips or board['style_frames_approved']):
        return False
    return _sound_settled(db, clips, listening)


def _boards(db):
    """Henüz sonuçlanmamış planlar (bu sürümü sahibine gelmemiş)."""
    rows = db.execute("SELECT b.id,b.work FROM cinecode_storyboards b JOIN works w ON w.id=b.work "
                      "LEFT JOIN kendi_kurgu k ON k.board=b.id "
                      "WHERE k.board IS NULL OR k.version!=b.version OR k.state!='bitti' ORDER BY b.updated").fetchall()
    return [cinecode_studio.get_storyboard(db, r['work'], r['id']) for r in rows]


def _row(db, board):
    """Planın bu sürümünün kurgu satırı (yeni sürümde baştan)."""
    now = studio.stamp()
    db.execute("INSERT INTO kendi_kurgu(board,work,version,state,created,updated) VALUES(?,?,?,'bekliyor',?,?) "
               "ON CONFLICT(board) DO UPDATE SET version=excluded.version,state='bekliyor',attempts=0,next_at='',error='',"
               'updated=excluded.updated WHERE kendi_kurgu.version!=excluded.version',
               (board['id'], board['work'], board['version'], now, now))
    return dict(db.execute('SELECT * FROM kendi_kurgu WHERE board=?', (board['id'],)).fetchone())


def _set(db, board, state, *, next_at='', error='', tried=False):
    db.execute('UPDATE kendi_kurgu SET state=?,next_at=?,error=?,attempts=attempts+?,updated=? WHERE board=? AND version=?',
               (state, next_at, str(error)[:300], int(tried), studio.stamp(), board['id'], board['version']))


def _lock_style(db, board):
    """Flow'lu planda tarz onayı sorulmaz: ilk iki kareyi Atölye kilitler (kilit kurgu yolunun ön koşulu)."""
    if not board['style_frames_approved']:
        cinecode_studio.approve_style_frames(db, {
            'work': board['work'], 'storyboard': board['id'], 'confirmed': True, 'note': 'Atölye kendisi kurguladı.',
            'frame_indices': list(range(min(2, len(board['scenes']))))})


def _next(db, *, listening):
    """Vakti gelen tek iş (çağıran ``BEGIN IMMEDIATE`` içinde): ('kurgu'|'bitir', plan) ya da None."""
    now = studio.stamp()
    for board in _boards(db):
        if video_of(board):
            row = _row(db, board)
            if row['next_at'] <= now or row['state'] in ('kayit', 'kaydediliyor'):
                _set(db, board, 'bitiriliyor', next_at=_after(RUN_MINUTES))
                return 'bitir', board
            continue
        if not ready(db, board, listening=listening):
            continue
        row = _row(db, board)
        if row['state'] == 'bilgisayar' or row['next_at'] > now:
            continue
        if cinecode_studio.ffmpeg_available() and not cinecode_studio.has_space(board):
            _lock_style(db, board)
            _set(db, board, 'kurguluyor', next_at=_after(RUN_MINUTES))
            return 'kurgu', cinecode_studio.get_storyboard(db, board['work'], board['id'])
        if row['state'] != 'kayit':  # 3B mekân ve FFmpeg'siz cihaz: açık ekran kaydeder
            _lock_style(db, board)
            _set(db, board, 'kayit')
    return None


def cycle(database, root, *, listening=False, jury=None, on_error=None):
    """Bir tur: vakti gelen bir planı kurgular ya da biten videoyu sahibine getirir. Döner: yapılan iş ya da ''."""
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        found = _next(db, listening=listening)
    if not found:
        return ''
    kind, board = found
    try:
        if kind == 'kurgu':
            with database() as db:
                cinecode_studio.render_mp4(db, root, board['work'], board['id'])
            with database() as db:
                _set(db, board, 'bekliyor')
        else:
            _finish(database, root, board, jury)
    except Exception as exc:  # iş kaybolmaz; bekleyip yeniden denenir, neden hata kaydına düşer
        with database() as db:
            row = db.execute('SELECT attempts FROM kendi_kurgu WHERE board=?', (board['id'],)).fetchone()
            wait = RETRY_MINUTES[min(row['attempts'] if row else 0, len(RETRY_MINUTES) - 1)]
            _set(db, board, 'bekliyor', next_at=_after(wait), error=exc, tried=True)
        if on_error:
            on_error(exc)
        return ''
    return kind


# ------------------------------------------------------------------ açık ekranda kayıt (FFmpeg yoksa)

def waiting_record(db):
    """Açık Atölye ekranının kaydedeceği plan ya da None."""
    if not _has(db, 'kendi_kurgu'):
        return None
    now = studio.stamp()
    for row in db.execute("SELECT k.* FROM kendi_kurgu k JOIN cinecode_storyboards b ON b.id=k.board AND b.version=k.version "
                          "WHERE k.state IN ('kayit','kaydediliyor') AND k.next_at<=? ORDER BY k.updated", (now,)):
        board = cinecode_studio.get_storyboard(db, row['work'], row['board'])
        if not video_of(board):
            return {'work': board['work'], 'board': board['id'], 'title': studio.work_row(db, board['work'])['title'],
                    'seconds': round(board['scenes'][-1]['end_ms'] / 1000)}
    return None


def take(db, work, board_id):
    """Kaydı tek ekran üstlenir; kayıt süresi kadar (artı pay) öteki ekranlar başlamaz."""
    item = waiting_record(db)
    if not item or item['board'] != board_id or item['work'] != work:
        return {'taken': False}
    board = cinecode_studio.get_storyboard(db, work, board_id)
    _set(db, board, 'kaydediliyor', next_at=_after(2 + board['scenes'][-1]['end_ms'] / 60000))
    return {'taken': True}


def drop(db, root, work, board_id, reason, *, retry):
    """Kayıt olmadı. ``retry``: ekran kapandı/gizlendi, deneme sayılmaz. Üç gerçek hatada plan bilgisayara gider."""
    board = cinecode_studio.get_storyboard(db, work, board_id)
    row = db.execute('SELECT * FROM kendi_kurgu WHERE board=? AND version=?', (board_id, board['version'])).fetchone()
    if not row or row['state'] != 'kaydediliyor' or video_of(board):
        return {'ok': True}
    if retry:
        _set(db, board, 'kayit', error=reason)
    elif row['attempts'] + 1 < RECORD_TRIES:
        _set(db, board, 'kayit', next_at=_after(RETRY_MINUTES[0]), error=reason, tried=True)
    else:
        import chain_voice
        import mp4_station
        queued = None if cinecode_studio.has_space(board) else mp4_station.enqueue_storyboard(db, root, work, board)
        _set(db, board, 'bilgisayar', error=reason, tried=True)
        title = studio.work_row(db, work)['title']
        chain_voice.say(db, _conversation(db, _run(db, board)), f"kurgu-olmadi:{board_id}:{board['version']}",
                        f'{title}: klibi bu cihazda kaydedemedim ({str(reason)[:160]}). '
                        + ('Eşli bilgisayar açılınca orada kurgulanacak.' if queued and mp4_station.can_do(db, ('ffmpeg',)) else
                           'Bilgisayarı eşlersen (Ayarlar → Kurallar ve kurulum → MP4 istasyonu) orada kurgularım.'))
    return {'ok': True}


# ------------------------------------------------------------------ sonuç

def _run(db, board):
    """Klibi isteyen zincir (Flow isteğinin geldiği Kurgu işinin zinciri) ya da ''."""
    ids = [s['flow_request'] for s in board['scenes'] if s.get('flow_request')]
    if not ids or not (_has(db, 'hierarchy_chains') and _has(db, 'autonomous_goal_steps')):
        return ''
    marks = ','.join('?' * len(ids))
    row = db.execute(f"""SELECT c.run FROM hierarchy_chains c JOIN personal_runs r ON r.id=c.run
        JOIN autonomous_goal_steps s ON s.goal=r.goal JOIN flow_requests f ON f.job=s.job AND f.job!=''
        WHERE f.id IN ({marks}) ORDER BY c.updated DESC LIMIT 1""", ids).fetchone()
    return row['run'] if row else ''


def _conversation(db, run):
    import chain_keeper
    return chain_keeper.conversation_of(db, run) if run else 'meczup'


def _jury_line(review):
    if not review:
        return ''
    fixes = [f"{f['timecode']} {f['change']}" for f in review['fixes'][:2]]
    return f"Jüri: {review['score']}/10" + ('. Önerisi: ' + ' · '.join(fixes) if fixes else '.')


def _finish(database, root, board, jury):
    review = None
    if callable(jury):
        with database() as db:
            review = cinecode_studio.auto_ai_jury_review(
                db, root, {'work': board['work'], 'storyboard': board['id']}, model_call=lambda p: jury(p, board['work']),
                fallback=False)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        now = cinecode_studio.get_storyboard(db, board['work'], board['id'])
        if now['version'] != board['version']:
            return  # bu arada sahne değişti; yeni sürüm yeniden kurgulanır
        _deliver(db, now, _jury_line(review))
        _set(db, now, 'bitti')


def _altyazi_notu(board):
    """C10b: kelime zamanı tahminiyse öyle söylenir; bu cihazın FFmpeg'i altyazı basamadıysa gizlenmez."""
    import kelime_altyazi
    if not kelime_altyazi._altyazili(board):
        return ''
    if board.get('rendered_mp4_asset') and cinecode_studio.ffmpeg_available() and not cinecode_studio.has_space(board) and not kelime_altyazi.basilabilir():
        return ' Altyazı bu videoda yok: buradaki FFmpeg yazı basamıyor.'
    return ' Altyazıda kelimelerin zamanı tahmini; kayan sahneyi söyle, düzeltirim.' if kelime_altyazi.tahmini(board) else ''


def _deliver(db, board, jury_line):
    import chain_keeper
    import chain_voice
    title = studio.work_row(db, board['work'])['title']
    asset = video_of(board)
    name = db.execute('SELECT name FROM assets WHERE id=?', (asset,)).fetchone()['name']
    seconds, count = round(board['scenes'][-1]['end_ms'] / 1000), len(board['scenes'])
    text = f'“{title}” klibi hazır: {seconds} sn, {count} sahne.' + (' ' + jury_line if jury_line else '') + _altyazi_notu(board)
    run = _run(db, board)
    chain = db.execute('SELECT state,revision_round FROM hierarchy_chains WHERE run=?', (run,)).fetchone() if run else None
    if chain and chain['state'] in ('product', *AWAITING):
        chain_keeper.initialize(db)
        import toplu_karar
        toplu_karar.initialize(db)
        # ``content`` paylaşım metnidir: iç cümle değil, eserin adı (K12).
        db.execute("INSERT INTO chain_results(run,round,text,files,created,choices,content) VALUES(?,?,?,?,?,'[]',?) "
                   'ON CONFLICT(run,round) DO UPDATE SET text=excluded.text,files=excluded.files,created=excluded.created,'
                   "choices='[]',content=excluded.content,decided='',via=''",
                   (run, int(chain['revision_round'] or 1), text, json.dumps([name], ensure_ascii=False), studio.stamp(), title))
        db.execute("UPDATE hierarchy_chains SET state='awaiting_owner_approval',final_summary=?,updated=? WHERE run=?",
                   (text[:3500], studio.stamp(), run))
        db.execute("UPDATE personal_runs SET state='awaiting_review',owner='',lease_until='',error='',heartbeat=? WHERE id=?",
                   (studio.stamp(), run))
        db.execute('UPDATE kendi_kurgu SET run=? WHERE board=?', (run, board['id']))
        chain_keeper.keep_alive(db, run=run)
    turn = chain_voice.say(db, _conversation(db, run), f"kurgu:{board['id']}:{board['version']}",
                           text + f'\n\nDosyalar eserde: {name}', kind=chain_voice.RESULT)
    if turn:
        db.execute('INSERT OR REPLACE INTO kendi_kurgu_sonuc VALUES(?,?,?,?,?)',
                   (turn, board['id'], asset, name, studio.stamp()))


def announced(db, run):
    """Bu zincirin sonucu klip olarak sohbete geldi mi (``chain_voice`` ikinci kez yazmasın)?"""
    return bool(_has(db, 'kendi_kurgu') and db.execute(
        "SELECT 1 FROM kendi_kurgu k JOIN hierarchy_chains c ON c.run=k.run JOIN chain_results r ON r.run=c.run "
        "AND r.round=c.revision_round WHERE k.run=? AND r.text LIKE '%klibi hazır:%'", (run,)).fetchone())


def media(db, run):
    """"paylaş" için işin videosu: kurgulanan klip (bilgisayar MP4'e çevirdiyse o) ya da None."""
    if not _has(db, 'kendi_kurgu'):
        return None
    row = db.execute("SELECT b.rendered_mp4_asset AS mp4,b.rendered_webm_asset AS webm FROM kendi_kurgu k "
                     'JOIN cinecode_storyboards b ON b.id=k.board WHERE k.run=? ORDER BY k.updated DESC LIMIT 1', (run,)).fetchone()
    asset = (row['mp4'] or row['webm']) if row else ''
    found = db.execute('SELECT id,name FROM assets WHERE id=?', (asset,)).fetchone() if asset else None
    return {'asset': found['id'], 'name': found['name'], 'kind': 'video'} if found else None


def videos(db, turns):
    """Sohbetteki sonuç mesajlarının klipleri: {mesaj isteği: {'asset','name'}}."""
    import hazir_video
    if not turns or not _has(db, 'kendi_kurgu_sonuc'):
        return hazir_video.videolar(db, turns)
    marks = ','.join('?' * len(turns))
    return {**hazir_video.videolar(db, turns), **{r['turn']: {'asset': r['asset'], 'name': r['name']} for r in db.execute(
        f'SELECT s.* FROM kendi_kurgu_sonuc s JOIN assets a ON a.id=s.asset WHERE s.turn IN ({marks})', list(turns))}}
