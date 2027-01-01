"""GEL-026-D4: PC istasyonu işleri — tablet kuyruğa koyar, eşli bilgisayar açıkken yapar (0 token).

Sahip hiçbir şey başlatmaz; iş kendiliğinden kuyruğa girer, sonuç tek satırla gelir (ana ilke):

1. **Dikey kesit** — D2'nin ``KESİT`` kayıtları (``turev.clips``) + eserin en yeni yatay videosu → 9:16 kısa
   videolar (istasyonda ``dikey_kesit``). Sonuç toplanırken (``chain_keeper``) ve raporlama döngüsünde (video sonradan
   gelirse) kuyruğa girer. Eşli bilgisayar yoksa iş sırada bekler; sonuca "bilgisayar açılınca hazırlarım" satırı.
2. **Ölü boşluk** — İz ve Gölge eserinde sahibin ≥2 kaydı (``kaynak_dunya.owner_recordings``) eski → yeni sırayla
   birleşir, yalnız ARALARINDAKİ boşluk sıkılaşır; kaydın içine dokunulmaz (C4). Kayıt içi uzun sessizlik bulunursa
   Meczup sahibe bir kez sorar (``run_needs`` ``inner_silence``); "evet" → onaylı aralıklarla ikinci iş.
3. **ComfyUI** (isteğe bağlı) — kapak son seçimi "üretilecek kare" ise ve eşli bilgisayar ``comfyui`` yeteneği
   bildiriyorsa kare yerelde üretilir; gelen görsel ``kapak.on_image`` ile kapak olur. Yoksa bugünkü yol (Flow).
"""
import hashlib
import json

import workspace_tools as studio

KIND = 'd4'
NEED = 'inner_silence'
VIDEO = ('.mp4', '.mov', '.webm', '.mkv')
SKIP = ('dikey-kesit', 'dikey', 'shorts', '9x16', '9-16')
ROOM_CLIP = ('social', 'Sosyal Medya Koordinatörü')
ROOM_EDIT = ('Kurgu', 'Video Kurgucusu')
ROOM_IMAGE = ('Kurgu', 'Ressam')
MAX_INNER = 15  # sorulan kayıt içi sessizlik (kayıtta saklanan aralık) sınırı


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _open(db, ref):
    """Aynı kayda bağlı bekleyen/biten iş var mı (yeniden kuyruğa koymamak için)."""
    return db.execute("SELECT * FROM mp4_station_jobs WHERE ref=? AND state IN ('queued','claimed','done') "
                      'ORDER BY created DESC LIMIT 1', (ref,)).fetchone()


def _paired(db):
    import mp4_station
    return bool(mp4_station.stations(db))


def _wait_tail(db, needs=('ffmpeg',)):
    import mp4_station
    if mp4_station.can_do(db, needs):
        return 'bilgisayar istasyonunda hazırlanıyor.'
    if 'ffmpeg' in needs:
        return 'Atölye ekranı açık kalınca tablette hazırlarım.'
    return 'bilgisayar açılınca hazırlarım.' if _paired(db) else 'bilgisayar eşlenip açılınca hazırlarım.'


# ------------------------------------------------------------------ (1) dikey kesit

def horizontal_video(db, work):
    """Eserin en yeni (büyük olasılıkla yatay) videosu. Dikey çıktılar ve 9:16 sahne planı MP4'leri sayılmaz; yatay
    olduğunu istasyon ölçer (değilse iş bir kez düşer)."""
    vertical = set()
    if _has(db, 'cinecode_storyboards'):
        vertical = {r[0] for r in db.execute("SELECT rendered_mp4_asset FROM cinecode_storyboards WHERE work=? AND "
                                             "aspect='9:16' AND rendered_mp4_asset!=''", (work,))}
    for row in db.execute('SELECT id, name, size FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC',
                          (work,)):
        name = str(row['name']).lower()
        if name.endswith(VIDEO) and row['id'] not in vertical and not any(k in name for k in SKIP):
            return dict(row)
    return None


def _srt(db, work):
    row = db.execute("SELECT id FROM assets WHERE work=? AND url IS NULL AND lower(name) LIKE '%.srt' "
                     'ORDER BY created DESC LIMIT 1', (work,)).fetchone()
    return row['id'] if row else ''


def dikey(db, root, work):
    """KESİT kayıtları hazırsa ve yatay video varsa istasyon işi. Döner: sonuca tek satır ya da ''."""
    import mp4_station
    import turev
    clips = [c for c in turev.clips(db, work) if c['state'] == 'hazir' and c['end_ms'] > c['start_ms']]
    if not clips:
        return ''
    video = horizontal_video(db, work)
    if not video:
        return ''
    latest = (clips[0]['run'], clips[0]['round'])
    clips = sorted((c for c in clips if (c['run'], c['round']) == latest), key=lambda c: c['no'])
    ref = f"dikey:{work}:{latest[0]}:{latest[1]}:{video['id']}"
    if _open(db, ref):
        return ''
    try:
        files = [mp4_station._file(db, root, work, video['id'])]
        args = {'asset': video['id'], 'sha256': files[0]['sha256'],
                'clips': [{'no': c['no'], 'start_ms': c['start_ms'], 'end_ms': c['end_ms']} for c in clips]}
        srt = _srt(db, work)
        if srt:
            files.append(mp4_station._file(db, root, work, srt, 512 * 1024))
            args.update(srt=srt, srt_sha256=files[-1]['sha256'])
    except (ValueError, OSError):
        return ''  # video 256 MB'den büyük ya da erişilemiyor: kesit yazı olarak kalır
    from production_quality import caption_layout
    spec = {'tool': 'dikey_kesit', 'args': args, 'files': files, 'room': ROOM_CLIP[0], 'agent': ROOM_CLIP[1], 'kutu': caption_layout('9:16'),
            'd4': 'dikey', 'run': latest[0], 'round': latest[1]}
    mp4_station._insert(db, KIND, work, ref, f'Dikey kesit · {len(clips)} kesit', spec, ('ffmpeg',))
    db.execute("UPDATE turevler SET state='sirada' WHERE run=? AND round=? AND kind='kesit'", latest)
    return f'{len(clips)} kısa kesitin 9:16 videosunu ' + _wait_tail(db)


# ------------------------------------------------------------------ (2) ölü boşluk

def _recordings(db, work):
    import kaynak_dunya
    if not kaynak_dunya.is_inceleme(db, work):
        return []
    return list(reversed(kaynak_dunya.owner_recordings(db, work)))  # eski → yeni: sahibin kaydettiği sıra


def bosluk(db, root, work, cuts=None, need=''):
    """İz ve Gölge: sahibin ≥2 kaydı → kayıtlar arası boşluk sıkılaşır. ``cuts`` yalnız sahibin "evet"iyle."""
    import mp4_station
    recs = _recordings(db, work)
    if len(recs) < 2:
        return ''
    key = hashlib.sha256('|'.join(r['id'] for r in recs).encode()).hexdigest()[:16]
    ref = f"bosluk:{work}:{key}" + (':onayli' if cuts else '')
    if _open(db, ref):
        return ''
    try:
        files = [mp4_station._file(db, root, work, r['id']) for r in recs]
    except (ValueError, OSError):
        return ''
    args = {'recordings': [{'asset': f['id'], 'sha256': f['sha256']} for f in files]}
    if cuts:
        args['cuts'] = cuts
    spec = {'tool': 'bosluk_sikilastir', 'args': args, 'files': files, 'room': ROOM_EDIT[0], 'agent': ROOM_EDIT[1],
            'd4': 'bosluk', 'need': need}
    mp4_station._insert(db, KIND, work, ref, 'Kayıtlar arası boşluk' + (' · onaylı kısaltma' if cuts else ''),
                        spec, ('ffmpeg',))
    return 'Kayıtlarını birleştirip aralarındaki boşluğu ' + _wait_tail(db)


# ------------------------------------------------------------------ (3) ComfyUI kapak karesi

def kapak_karesi(db, work):
    import kapak
    import mp4_station
    if not mp4_station.can_do(db, ('comfyui',)):
        return ''
    sec = kapak.chosen(db, work)
    if not sec or sec['state'] != 'bekliyor':
        return ''
    prompt = str(sec['label']).split(':', 1)[-1].strip()
    ref = f"comfyui:{work}:{sec['updated']}"
    if not prompt or _open(db, ref):
        return ''
    spec = {'tool': 'comfyui_gorsel', 'args': {'prompt': prompt, 'width': 1344, 'height': 768, 'purpose': 'kapak'},
            'files': [], 'room': ROOM_IMAGE[0], 'agent': ROOM_IMAGE[1], 'd4': 'kapak'}
    mp4_station._insert(db, KIND, work, ref, 'Kapak karesi · yerel ComfyUI', spec, ('comfyui',))
    return 'Kapak karesini bilgisayardaki ComfyUI ile üretiyorum.'


# ------------------------------------------------------------------ döngü ve istasyon kancaları

def cycle(db, root):
    """Raporlama işçisinde: sonradan gelen video, yeni sahip kaydı, ComfyUI'nin açılması. Döner: kuyruğa giren."""
    if not _has(db, 'mp4_station_jobs'):
        return 0
    works = set()
    if _has(db, 'turevler'):
        works |= {r[0] for r in db.execute("SELECT DISTINCT work FROM turevler WHERE kind='kesit' AND state='hazir'")}
    if _has(db, 'sahip_dosyalari'):
        works |= {r[0] for r in db.execute('SELECT DISTINCT work FROM sahip_dosyalari')}
    if _has(db, 'kapak_secimi'):
        works |= {r[0] for r in db.execute("SELECT work FROM kapak_secimi WHERE state='bekliyor'")}
    done = 0
    for work in sorted(w for w in works if w):
        if not db.execute('SELECT 1 FROM works WHERE id=?', (work,)).fetchone():
            continue
        for step in (lambda: dikey(db, root, work), lambda: bosluk(db, root, work), lambda: kapak_karesi(db, work)):
            if step():
                done += 1
    return done


def valid(db, job, spec):
    if spec.get('d4') == 'kapak':
        import kapak
        sec = kapak.chosen(db, job['work'])
        return '' if sec and sec['state'] == 'bekliyor' else 'Kapak karesi artık beklenmiyor.'
    if not db.execute('SELECT 1 FROM works WHERE id=?', (job['work'],)).fetchone():
        return 'Eser silindi.'
    if spec.get('d4') in ('hazir', 'ses'):
        import hazir_video
        return hazir_video.gecerli(db, spec)
    return ''


def _say(db, spec, key, line):
    import chain_keeper
    import chain_voice
    conversation = (chain_keeper.conversation_of(db, spec['run']) if spec.get('run') else '') or 'meczup'
    chain_voice.say(db, conversation, key, line)


def finish(db, root, job, spec, adopted, station):
    """Çıktılar esere alındı (``mp4_station._finish``). Döner: istasyon sonucuna not."""
    kind = spec.get('d4')
    if kind in ('hazir', 'ses'):
        import hazir_video
        return hazir_video.bitti(db, spec, adopted)
    if kind == 'dikey':
        db.execute("UPDATE turevler SET state='kesildi' WHERE run=? AND round=? AND kind='kesit'",
                   (spec['run'], spec['round']))
        videos = [o for o in adopted if o['name'].endswith(('.mp4', '.webm'))]
        line = f'Dikey kesitler hazır: {len(videos)} kısa video (9:16) eserde. Beğenirsen “paylaş” demen yeter.'
        _say(db, spec, f"d4-dikey:{job['id']}", line)
        return line
    if kind == 'kapak':
        import kapak
        image = next((o for o in adopted if o['name'].endswith('.png')), None)
        if image and kapak.on_image(db, job['work'], image['asset'], image['name']):
            line = 'Kapak karesi ComfyUI ile üretildi ve kapak oldu.'
        else:
            line = 'ComfyUI karesi eserde (kapak seçimi bu arada değişmiş).'
        _say(db, spec, f"d4-kapak:{job['id']}", line)
        return line
    report = {}
    proof = next((o for o in adopted if o['name'] == 'bosluk-raporu.json'), None)
    if proof:
        try:
            report = json.loads((root / proof['asset']).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            report = {}
    merged = next((o['name'] for o in adopted if o['name'].endswith('.wav')), 'kayitlar-birlesik.wav')
    line = f'Kayıtların birleşti, aralar sıkılaştı: {merged} eserde.'
    _say(db, spec, f"d4-bosluk:{job['id']}", line)
    inner = [f for f in report.get('inner_silences', []) if f.get('where') == 'iç']
    if inner and not spec['args'].get('cuts'):
        ask(db, job, inner)
    return line


def failed(db, job, spec, message):
    if spec.get('d4') in ('hazir', 'ses'):
        import hazir_video
        hazir_video.olmadi(db, spec, message)
    if spec.get('d4') == 'dikey':
        db.execute("UPDATE turevler SET state='hata' WHERE run=? AND round=? AND kind='kesit' AND state='sirada'",
                   (spec['run'], spec['round']))
        _say(db, spec, f"d4-hata:{job['id']}", 'Dikey kesitleri çıkaramadım: ' + message[:200])


def undone(db, job, spec):
    if spec.get('d4') in ('hazir', 'ses'):
        import hazir_video
        hazir_video.olmadi(db, spec, 'Geri alındı.')
    if spec.get('d4') == 'dikey':
        db.execute("UPDATE turevler SET state='geri' WHERE run=? AND round=? AND kind='kesit' AND state='sirada'",
                   (spec['run'], spec['round']))


# ------------------------------------------------------------------ kayıt içi sessizlik: Meczup sahibe sorar

def _seconds(ms):
    return f'{ms / 1000:.1f}'.replace('.', ',')


def ask(db, job, inner):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    if db.execute('SELECT 1 FROM run_needs WHERE kind=? AND run=?', (NEED, job['id'])).fetchone():
        return False
    longest = max(inner, key=lambda f: f['end_ms'] - f['start_ms'])
    text = (f"Kayıtlarının içinde {len(inner)} uzun sessizlik var (en uzunu {_seconds(longest['end_ms'] - longest['start_ms'])} sn, "
            f"{longest['name']}). Kaydın kendisine dokunmadım. Bunları da kısaltayım mı?")
    need, now = studio.identifier(), studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,position,room,agent,text,conversation,state,answer,created,updated) "
               "VALUES(?,?,?,?,-1,?,'',?,'meczup','waiting',?,?,?)",
               (need, NEED, job['id'], job['work'], ROOM_EDIT[0], text,
                json.dumps([[f['asset'], f['start_ms'], f['end_ms']] for f in inner[:MAX_INNER]]), now, now))
    import chain_voice
    notice = chain_voice.say(db, 'meczup', f'd4-sessizlik:{need}', text)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    return True


def live(db, need):
    return need['state'] == 'waiting'


def explicit(text):
    return False


def _need(db, need_id):
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = db.execute('SELECT * FROM run_needs WHERE id=? AND kind=?', (need_id, NEED)).fetchone()
    if not need or need['state'] != 'waiting':
        raise ValueError('Bu soru artık cevap beklemiyor.')
    return dict(need)


def reply(database, need_id, text, *, via='sohbet', root=None, **_):
    """"evet / kısalt" (Bugün'de boş onay da evet) → onaylı aralıklarla ikinci iş; "hayır" → kayıt olduğu gibi."""
    import meczup_ihtiyac
    low = meczup_ihtiyac.fold(text)
    if low and meczup_ihtiyac._DENY.match(low):
        return decline(database, need_id, via=via)
    if low and not (meczup_ihtiyac._YES.match(low) or 'kisalt' in low or 'kes' in low.split()):
        return None if via == 'sohbet' else 'Anlayamadım; “evet” ya da “hayır” demen yeter.'
    if root is None:
        import atolye
        root = atolye.asset_root()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        cuts = {}
        for asset, start, end in json.loads(need['answer'] or '[]'):
            cuts.setdefault(asset, []).append([start, end])
        line = bosluk(db, root, need['work'], cuts=cuts, need=need_id)
        meczup_ihtiyac._finish(db, need, 'answered', need['answer'])
    return ('Tamam, kayıt içi sessizlikleri de kısaltıyorum; ' + line.split('boşluğu ', 1)[-1]) if line else \
        'Tamam; ama kayıtlar bu arada değişmiş, yeni birleştirme kendiliğinden gelecek.'


def decline(database, need_id, *, via='sohbet'):
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        need = _need(db, need_id)
        meczup_ihtiyac._finish(db, need, 'declined')
    return 'Tamam, kayıtların içine dokunmuyorum.'
