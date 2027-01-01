"""6v (4 Aralık 2026 kullanıcı kararı): Müzik odası aranje/miksaj işlerini kendisi halleder.

- FFmpeg ile yapılabilenler Atölye'de: kesme, giriş/çıkış geçişi, ses dengesi (kazanç), sıkıştırma, EQ (hazır ayar),
  stem/katman karışımı, konuşma altına kısma (sidechain), -16 LUFS. Tablette FFmpeg yok → S8 istasyonuna
  ``music`` işi (bilgisayar açıkken alır); FFmpeg'li cihazda (bilgisayarda çalışan Atölye) yerelde.
- FFmpeg'le yapılamayanlar (yeniden aranje, bölüm değiştirme, uzatma, stem ayırma) Suno'ya (``suno_music``):
  MCP'de araç varsa Atölye kendisi, yoksa "Suno'da elle" görevi.
- Tetik: Müzisyen teslimindeki ``MİKS →`` satırları (yerelde ayrıştırılır, 0 token). Kaynak Suno'dan bekleniyorsa
  iş Suno sonucu gelince kendiliğinden sıraya girer.
- Her iş tek dokunuşla geri alınır (sıradaysa iptal; bittiyse çıktı dosyası eserden kalkar).
"""
import json
import re
import shutil

import workspace_tools as studio

ROOM, AGENT = 'Müzisyen', 'Ses Prodüktörü'
EQ_PRESETS = {
    'sicaklik': 'equalizer=f=220:t=q:w=1:g=2.5,equalizer=f=3500:t=q:w=1:g=-1',
    'netlik': 'highpass=f=80,equalizer=f=3000:t=q:w=1.2:g=2.5,equalizer=f=300:t=q:w=1:g=-2',
    'parlaklik': 'equalizer=f=9000:t=q:w=0.8:g=3',
    'bas_kes': 'highpass=f=90',
    'yumusat': 'equalizer=f=4500:t=q:w=1:g=-3,lowpass=f=15000',
}
EQ_WORDS = (('sıcak', 'sicaklik'), ('sicak', 'sicaklik'), ('warm', 'sicaklik'), ('net', 'netlik'), ('clar', 'netlik'),
            ('parlak', 'parlaklik'), ('bright', 'parlaklik'), ('bas kes', 'bas_kes'), ('low cut', 'bas_kes'),
            ('yumuşa', 'yumusat'), ('yumusa', 'yumusat'), ('soft', 'yumusat'))
SUNO_WORDS = (('yeniden aranj', 'cover'), ('bölüm değiş', 'bolum'), ('bolum degis', 'bolum'), ('uzat', 'uzat'),
              ('stem ayır', 'stem'), ('stem ayir', 'stem'), ('ayrıştır', 'stem'), ('separate', 'stem'))
AUDIO = ('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.oga', '.opus', '.flac')
MAX_LAYERS = 6


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS music_ops(
        id TEXT PRIMARY KEY, work TEXT NOT NULL, job TEXT NOT NULL DEFAULT '', source_asset TEXT NOT NULL DEFAULT '',
        ops TEXT NOT NULL DEFAULT '[]', layers TEXT NOT NULL DEFAULT '{}', state TEXT NOT NULL,
        waits_on TEXT NOT NULL DEFAULT '', station_job TEXT NOT NULL DEFAULT '', outputs TEXT NOT NULL DEFAULT '[]',
        label TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', seen INTEGER NOT NULL DEFAULT 0,
        created TEXT NOT NULL, updated TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS music_ops_state ON music_ops(state, created);
    ''')


def ffmpeg_here():
    return bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


# ---------------------------------------------------------------- işlemler

def _seconds(text):
    m = re.fullmatch(r'\s*(?:(\d{1,2}):)?(\d{1,3}(?:[.,]\d+)?)\s*(?:sn|s)?\s*', str(text))
    return round(int(m.group(1) or 0) * 60 + float(m.group(2).replace(',', '.')), 3) if m else None


def _db(text):
    m = re.search(r'([+-]?\d{1,2}(?:[.,]\d)?)\s*db', str(text).lower())
    return float(m.group(1).replace(',', '.')) if m else None


def validate_ops(ops):
    """Bilinen FFmpeg işlemleri ve sınırları; başka hiçbir şey komuta girmez."""
    clean = []
    for op in ops if isinstance(ops, list) else []:
        kind = op.get('op') if isinstance(op, dict) else None
        if kind == 'kes':
            start, end = float(op.get('start', 0)), float(op['end'])
            if not 0 <= start < end <= 7200:
                raise ValueError('Kesme aralığı geçersiz.')
            clean.append({'op': 'kes', 'start': start, 'end': end})
        elif kind == 'gecis':
            fin, fout = float(op.get('in', 0)), float(op.get('out', 0))
            if not (0 <= fin <= 30 and 0 <= fout <= 30) or fin + fout == 0:
                raise ValueError('Geçiş süresi 0–30 sn olmalı.')
            clean.append({'op': 'gecis', 'in': fin, 'out': fout})
        elif kind == 'denge':
            value = float(op['db'])
            if not -24 <= value <= 12:
                raise ValueError('Ses dengesi -24 ile +12 dB arasında olmalı.')
            clean.append({'op': 'denge', 'db': value})
        elif kind == 'sikistir':
            clean.append({'op': 'sikistir'})
        elif kind == 'eq':
            if op.get('preset') not in EQ_PRESETS:
                raise ValueError('EQ hazır ayarı geçersiz.')
            clean.append({'op': 'eq', 'preset': op['preset']})
        elif kind == 'kucult':  # D14(d): Suno'nun 20 MB sınırı için kaydı MP3'e küçült (istasyonda)
            kbps = int(op.get('kbps', 96))
            if kbps not in (64, 96, 128, 160):
                raise ValueError('Küçültme bit hızı 64/96/128/160 kbps olmalı.')
            suno = str(op.get('suno', ''))[:40]
            clean.append({'op': 'kucult', 'kbps': kbps, 'suno': suno})
        elif kind == 'lufs':
            target = float(op.get('target', -16))
            if not -24 <= target <= -9:
                raise ValueError('Ses yüksekliği hedefi -24 ile -9 LUFS arasında olmalı.')
            clean.append({'op': 'lufs', 'target': target})
        else:
            raise ValueError('Bilinmeyen müzik işlemi.')
    return clean


def build_filter(ops, *, stems=(), duck=False, duration=None):
    """FFmpeg filtre grafiği. Girdi 0 = ana parça, 1..n = stem/katman, son = konuşma (duck).
    Sıra: kes → EQ → sıkıştır → denge → katman karışımı → konuşma altına kısma → geçiş → LUFS."""
    ops = validate_ops(ops)
    chain = []
    cut = next((o for o in ops if o['op'] == 'kes'), None)
    if cut:
        chain.append(f"atrim=start={cut['start']}:end={cut['end']},asetpts=PTS-STARTPTS")
        duration = cut['end'] - cut['start']
    for o in ops:
        if o['op'] == 'eq':
            chain.append(EQ_PRESETS[o['preset']])
    if any(o['op'] == 'sikistir' for o in ops):
        chain.append('acompressor=threshold=-18dB:ratio=3:attack=20:release=250:makeup=2')
    for o in ops:
        if o['op'] == 'denge':
            chain.append(f"volume={o['db']}dB")
    graph = [f"[0:a]{','.join(chain) or 'anull'}[m0]"]
    last = 'm0'
    if stems:
        labels = []
        for idx, gain in enumerate(stems, 1):
            graph.append(f'[{idx}:a]volume={float(gain)}dB[s{idx}]')
            labels.append(f'[s{idx}]')
        graph.append(f"[{last}]{''.join(labels)}amix=inputs={len(stems) + 1}:normalize=0:duration=first[m1]")
        last = 'm1'
    if duck:
        sp = len(stems) + 1
        graph.append(f'[{sp}:a]apad,asplit=2[sp1][sp2]')  # kısa konuşma şarkıyı kısaltmasın
        graph.append(f'[{last}][sp1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[m2]')
        graph.append('[m2][sp2]amix=inputs=2:normalize=0:duration=first[m3]')
        last = 'm3'
    tail = []
    fade = next((o for o in ops if o['op'] == 'gecis'), None)
    if fade:
        if fade['in']:
            tail.append(f"afade=t=in:st=0:d={fade['in']}")
        if fade['out']:
            if not duration:
                raise ValueError('Çıkış geçişi için süre bilinmiyor.')
            tail.append(f"afade=t=out:st={max(0.0, round(duration - fade['out'], 3))}:d={fade['out']}")
    lufs = next((o for o in ops if o['op'] == 'lufs'), None)
    if lufs:
        tail.append(f"loudnorm=I={lufs['target']}:TP=-1.5:LRA=11")
    tail.append('aresample=48000')
    graph.append(f"[{last}]{','.join(tail)}[out]")
    return ';'.join(graph)


def command(main, out, ops, *, stems=(), speech=None, duration=None):
    """[(yol, kazanç)] stem'ler ve konuşma ile tam FFmpeg argümanları (kabuk yok)."""
    args = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-protocol_whitelist', 'file,pipe', '-i', str(main)]
    for path, _ in stems:
        args += ['-i', str(path)]
    if speech:
        args += ['-i', str(speech)]
    graph = build_filter(ops, stems=[g for _, g in stems], duck=bool(speech), duration=duration)
    shrink = next((o for o in validate_ops(ops) if o['op'] == 'kucult'), None)
    if shrink:  # D14(d): ses örneği için tek kanal MP3 yeter
        return args + ['-filter_complex', graph, '-map', '[out]', '-ac', '1', '-ar', '44100', '-c:a', 'libmp3lame',
                       '-b:a', f"{shrink['kbps']}k", str(out)]
    return args + ['-filter_complex', graph, '-map', '[out]', '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', str(out)]


def shrink_for_suno(db, suno_job, kbps=96):
    """D14(d): Suno'ya giden kayıt 20 MB'tan büyükse elle yükleme yerine küçültme işi açılır (tablette FFmpeg yok →
    bilgisayar açıkken S8 istasyonu). Bitince Suno işi küçük dosyayla kendiliğinden sürer (``finish``)."""
    open_op = db.execute("SELECT id FROM music_ops WHERE state IN ('sirada','istasyon','yerel') AND ops LIKE ?",
                         ('%"suno": "' + suno_job['id'] + '"%',)).fetchone()
    if open_op:
        return open_op['id']
    op = create(db, work=suno_job['work'], source=suno_job['voice_asset'],
                ops=[{'op': 'kucult', 'kbps': kbps, 'suno': suno_job['id']}],
                note='Suno için küçültme (kayıt 20 MB’tan büyük).')
    return op['id']


def describe(ops, layers):
    names = {'kes': lambda o: f"kes {o['start']:g}–{o['end']:g} sn", 'gecis': lambda o: f"geçiş {o['in']:g}/{o['out']:g} sn",
             'denge': lambda o: f"denge {o['db']:+g} dB", 'sikistir': lambda o: 'sıkıştırma',
             'eq': lambda o: f"EQ {o['preset']}", 'lufs': lambda o: f"{o['target']:g} LUFS",
             'kucult': lambda o: f"Suno için küçült ({o['kbps']} kbps MP3)"}
    parts = [names[o['op']](o) for o in ops]
    if layers.get('stems'):
        parts.append(f"{len(layers['stems'])} katman karışımı")
    if layers.get('speech'):
        parts.append('konuşma altına kısma')
    return ', '.join(parts)


# ---------------------------------------------------------------- Müzisyen teslimi → iş

LINE = re.compile(r'^\s*[-*•]?\s*M[İI]KS\s*(?:→|->|:)\s*(.+)$', re.IGNORECASE | re.MULTILINE)

STAGE_RULE = ('Aranje/miksaj işi varsa teslimine ayrı satır yaz: '
              "'MİKS → kaynak: <eserdeki şarkı dosyası ya da boş (Suno çıktısı)> · kes: 0:00-3:30 · geçiş: <giriş>/<çıkış> sn · "
              'denge: <±dB> · sıkıştır · eq: <sıcaklık | netlik | parlaklık | bas kes | yumuşat> · '
              "stem: <dosya (dB)>, <dosya> · konuşma: <dış ses dosyası> · ses: -16 LUFS'. FFmpeg'le yapılamayanları "
              "(yeniden aranje, bölüm değiştir, uzat, stem ayır) aynı satıra yaz; Atölye onları Suno'ya verir.")


def _find(rows, name):
    name = name.strip().strip('"“”').lower()
    if not name:
        return None
    return (next((r for r in rows if r['name'].lower() == name), None)
            or next((r for r in rows if name in r['name'].lower()), None))


def parse_line(text):
    """``MİKS →`` satırı → (ops, katman adları, Suno işleri)."""
    ops, layers, suno = [], {'source': '', 'stems': [], 'speech': ''}, []
    for part in re.split(r'\s*[·|]\s*', text):
        low = part.lower().strip()
        key, _, value = part.partition(':')
        key = key.strip().lower()
        if not low:
            continue
        hit = next((k for w, k in SUNO_WORDS if w in low), None)
        if hit:
            span = re.findall(r'\d{1,2}:\d{2}(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*sn', value or part)
            params = {}
            if len(span) >= 2:
                params = {'start': _seconds(span[0].replace('sn', '')), 'end': _seconds(span[1].replace('sn', ''))}
            elif span and hit == 'uzat':
                params = {'start': _seconds(span[0].replace('sn', ''))}
            suno.append({'kind': hit, 'params': params, 'style': value.strip() if hit == 'cover' else ''})
            continue
        if key == 'kaynak':
            layers['source'] = value.strip()
        elif key in ('kes', 'kesme'):
            a, _, b = value.partition('-')
            if _seconds(a) is not None and _seconds(b) is not None:
                ops.append({'op': 'kes', 'start': _seconds(a), 'end': _seconds(b)})
        elif key in ('geçiş', 'gecis', 'fade'):
            nums = [_seconds(x) for x in re.split(r'/|;|,\s+', value.replace('sn', '')) if _seconds(x) is not None]
            if nums:
                ops.append({'op': 'gecis', 'in': nums[0], 'out': nums[1] if len(nums) > 1 else nums[0]})
        elif key in ('denge', 'kazanç', 'kazanc', 'gain'):
            if _db(value) is not None:
                ops.append({'op': 'denge', 'db': _db(value)})
        elif low.startswith(('sıkıştır', 'sikistir', 'compress')):
            ops.append({'op': 'sikistir'})
        elif key == 'eq':
            preset = next((p for w, p in EQ_WORDS if w in value.lower()), None)
            if preset:
                ops.append({'op': 'eq', 'preset': preset})
        elif key in ('stem', 'stemler', 'katman', 'katmanlar'):
            for item in value.split(','):
                name = re.sub(r'\(.*?\)', '', item).strip()
                if name:
                    layers['stems'].append({'name': name, 'gain': _db(item) or 0.0})
        elif key in ('konuşma', 'konusma', 'dış ses', 'dis ses', 'speech'):
            layers['speech'] = value.strip()
        elif key in ('ses', 'lufs', 'loudness') or 'lufs' in low:
            m = re.search(r'-\d{1,2}(?:[.,]\d)?', value or part)
            ops.append({'op': 'lufs', 'target': float(m.group(0).replace(',', '.')) if m else -16.0})
    return ops, layers, suno


def from_stage(db, root, work, job, text):
    """Müzisyen teslimindeki MİKS satırları: FFmpeg işleri Atölye'de/istasyonda, kalanı Suno'ya. Teslim başına bir kez."""
    import suno_music
    lines = [m.group(1) for m in LINE.finditer(str(text or ''))][:3]
    if not lines or db.execute('SELECT 1 FROM music_ops WHERE job=? LIMIT 1', (job,)).fetchone():
        return [], []
    rows = [dict(r) for r in db.execute('SELECT id,name FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC LIMIT 300', (work,))]
    audio = [r for r in rows if r['name'].lower().endswith(AUDIO)]
    title = studio.work_row(db, work)['title']
    created_ops, created_suno = [], []
    for line in lines:
        ops, names, suno = parse_line(line)
        source = _find(audio, names['source'])
        waits = ''
        if not source:
            pending = db.execute("SELECT id FROM suno_jobs WHERE work=? AND state IN ('bekliyor','uretiliyor','onay','soru','elle','baglanti','secim') "
                                 "ORDER BY created DESC LIMIT 1", (work,)).fetchone()
            generated = suno_music._generated_ids(db)
            source = next((r for r in audio if r['id'] in generated), None) if not pending else None
            waits = pending['id'] if pending else ''
            source = source or (audio[0] if audio and not waits else None)
        for s in suno:
            created_suno.append(suno_music.create(
                db, work=work, kind=s['kind'], job=job, title=title, style=s['style'],
                source_asset=source['id'] if source else '', params=s['params'], vocal='suno',
                state='bekliyor' if source else 'soru', reason='' if source else 'kaynak',
                note='' if source else 'Hangi şarkıyla çalışayım? Şarkı dosyasını esere ekle; gelince kendiliğinden sürerim.'))
        if not ops and not names['stems'] and not names['speech']:
            continue
        layers = {'stems': [], 'speech': ''}
        missing = []
        for stem in names['stems'][:MAX_LAYERS]:
            hit = _find(audio, stem['name'])
            if hit:
                layers['stems'].append({'asset': hit['id'], 'gain': max(-24.0, min(12.0, stem['gain']))})
            else:
                missing.append(stem['name'])
        if names['speech']:
            hit = _find(audio, names['speech'])
            if hit:
                layers['speech'] = hit['id']
            else:
                missing.append(names['speech'])
        try:
            ops = validate_ops(ops)
        except (ValueError, KeyError) as exc:
            ops, missing = [], missing + [str(exc)]
        state, note = 'sirada', ''
        if waits:
            state, note = 'bekliyor-suno', 'Suno çıktısı gelince kendiliğinden işlenecek.'
        elif not source:
            state, note = 'soru', 'Miksajı hangi şarkıya yapayım? Şarkı dosyasını esere ekle.'
        if missing:
            note = (note + ' ' if note else '') + 'Bulunamayan dosya: ' + ', '.join(missing)[:200]
        created_ops.append(create(db, work=work, job=job, source=source['id'] if source else '', ops=ops, layers=layers,
                                  state=state, waits_on=waits, note=note))
    return created_ops, created_suno


def create(db, *, work, job='', source='', ops=(), layers=None, state='sirada', waits_on='', note=''):
    identity, now = studio.identifier(), studio.stamp()
    layers = layers or {'stems': [], 'speech': ''}
    label = describe(list(ops), layers) or 'miksaj'
    db.execute('INSERT INTO music_ops(id,work,job,source_asset,ops,layers,state,waits_on,label,note,created,updated) '
               'VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
               (identity, work, job, source, json.dumps(list(ops)), json.dumps(layers), state, waits_on, label, note, now, now))
    return item(db.execute('SELECT * FROM music_ops WHERE id=?', (identity,)).fetchone())


def item(row):
    if not row:
        raise ValueError('Müzik işi bulunamadı.')
    out = dict(row)
    for key, default in (('ops', []), ('layers', {}), ('outputs', [])):
        try:
            out[key] = json.loads(out[key] or json.dumps(default))
        except ValueError:
            out[key] = default
    return out


def on_suno_done(db, suno_job_id, assets):
    """Suno sonucu geldi: onu bekleyen miksaj işleri ilk sürümle sıraya girer."""
    if not assets:
        return 0
    first = assets[0].get('asset') if isinstance(assets[0], dict) else assets[0]
    rows = db.execute("SELECT id FROM music_ops WHERE waits_on=? AND state='bekliyor-suno'", (suno_job_id,)).fetchall()
    for row in rows:
        db.execute("UPDATE music_ops SET state='sirada',source_asset=?,waits_on='',note='',updated=? WHERE id=?",
                   (first, studio.stamp(), row['id']))
    return len(rows)


def on_new_asset(db, work, asset, name):
    """Kaynağı sorulan miksaj işi: esere gelen ilk şarkı dosyasıyla sıraya girer (tek iş varsa)."""
    if not str(name).lower().endswith(AUDIO):
        return []
    rows = db.execute("SELECT id FROM music_ops WHERE work=? AND state='soru' AND source_asset=''", (work,)).fetchall()
    if len(rows) != 1:
        return []
    db.execute("UPDATE music_ops SET state='sirada',source_asset=?,note='',updated=? WHERE id=?", (asset, studio.stamp(), rows[0]['id']))
    return [rows[0]['id']]


# ---------------------------------------------------------------- yürütme (istasyon ya da yerel)

def tool_args(db, root, op):
    """İstasyonda ``local_studio_tools.execute(..., 'music_process', args)`` girdisi + dosya listesi."""
    import project_center
    main = project_center.asset(db, root, op['work'], op['source_asset'], 256 * 1024 * 1024)
    args = {'asset': main['id'], 'sha256': main['sha256'], 'ops': op['ops'], 'stems': [], 'speech': None,
            'name': _out_name(main['name'], shrink=any(o.get('op') == 'kucult' for o in op['ops']))}
    ids = [main['id']]
    for stem in op['layers'].get('stems', []):
        rec = project_center.asset(db, root, op['work'], stem['asset'], 256 * 1024 * 1024)
        args['stems'].append({'asset': rec['id'], 'sha256': rec['sha256'], 'gain': stem['gain']})
        ids.append(rec['id'])
    if op['layers'].get('speech'):
        rec = project_center.asset(db, root, op['work'], op['layers']['speech'], 256 * 1024 * 1024)
        args['speech'] = {'asset': rec['id'], 'sha256': rec['sha256']}
        ids.append(rec['id'])
    return args, ids


def _out_name(name, shrink=False):
    base = re.sub(r'\.[A-Za-z0-9]{2,4}$', '', str(name))
    return f'{base[:80]} · Suno için.mp3' if shrink else f'{base[:80]} · müzik odası.wav'


def dispatch(db, root):
    """Sıradaki işleri yönlendirir: FFmpeg burada yoksa istasyona (S8), varsa yerel kuyruk. Döner: yerelde yapılacak işler."""
    import mp4_station
    local = []
    for row in db.execute("SELECT * FROM music_ops WHERE state='sirada' ORDER BY created LIMIT 6").fetchall():
        op = item(row)
        try:
            args, ids = tool_args(db, root, op)
        except (ValueError, OSError) as exc:
            db.execute("UPDATE music_ops SET state='hata',note=?,seen=0,updated=? WHERE id=?", (str(exc)[:300], studio.stamp(), op['id']))
            continue
        if ffmpeg_here():
            db.execute("UPDATE music_ops SET state='yerel',updated=? WHERE id=?", (studio.stamp(), op['id']))
            local.append((op, args))
        else:
            station_job = mp4_station.enqueue_music(db, root, op, args, ids)
            db.execute("UPDATE music_ops SET state='istasyon',station_job=?,note=?,updated=? WHERE id=?",
                       (station_job, 'Bilgisayar istasyonu bekleniyor (FFmpeg).' if mp4_station.can_do(db, ('ffmpeg',)) else 'Atölye ekranı açıkken tablette yapılır.', studio.stamp(), op['id']))
    return local


def run_local(database, root, op, args):
    """FFmpeg'li cihazda (ör. bilgisayarda çalışan Atölye) işler; FFmpeg veritabanı işlemi dışında çalışır."""
    import tempfile
    from pathlib import Path
    import local_studio_tools
    import project_center
    try:
        with tempfile.TemporaryDirectory(prefix='meczup-muzik-') as tmp:
            out = Path(tmp) / ('out' + Path(args['name']).suffix.lower())
            render(root, args, out)
            raw = out.read_bytes()
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            saved = project_center.save_file(db, root, op['work'], args['name'], raw, room=ROOM, agent=AGENT)
            finish(db, op['id'], [{'asset': saved['asset'], 'name': args['name'], 'sha256': saved['sha256'], 'bytes': saved['bytes']}],
                   where='Atölye (yerel FFmpeg)')
    except (ValueError, OSError) as exc:
        with database() as db:
            db.execute("UPDATE music_ops SET state='hata',note=?,seen=0,updated=? WHERE id=?",
                       (f'Miksaj yapılamadı: {str(exc)[:240]}', studio.stamp(), op['id']))


def render(root, args, out):
    """Hem istasyonda hem yerelde aynı: girdileri doğrular, FFmpeg'i çalıştırır."""
    import local_studio_tools
    main = root / args['asset']
    stems = [(root / s['asset'], s['gain']) for s in args.get('stems') or []]
    speech = root / args['speech']['asset'] if args.get('speech') else None
    duration = None
    if any(o.get('op') == 'gecis' and o.get('out') for o in args['ops']) and not any(o.get('op') == 'kes' for o in args['ops']):
        duration = float(local_studio_tools.probe(main).get('format', {}).get('duration', 0)) or None
    local_studio_tools.native(command(main, out, args['ops'], stems=stems, speech=speech, duration=duration), timeout=600)
    if not out.is_file() or out.stat().st_size < 1024:
        raise ValueError('FFmpeg çıktı üretmedi.')
    return out


def finish(db, identity, outputs, where='bilgisayar istasyonu'):
    op = item(db.execute('SELECT * FROM music_ops WHERE id=?', (identity,)).fetchone())
    db.execute("UPDATE music_ops SET state='tamam',outputs=?,seen=0,note=?,updated=? WHERE id=?",
               (json.dumps(outputs, ensure_ascii=False), f"{op['label']} · {where}.", studio.stamp(), identity))
    shrink = next((o for o in op['ops'] if o.get('op') == 'kucult' and o.get('suno')), None)
    if shrink and outputs:  # D14(d): bekleyen Suno işi küçük dosyayla kendiliğinden sürer
        size = outputs[0].get('bytes') or 0
        db.execute("UPDATE suno_jobs SET voice_asset=?, state='bekliyor', seen=0, note=?, updated=? "
                   "WHERE id=? AND state='kucultuluyor'",
                   (outputs[0]['asset'], f"Kayıt {where} küçültüldü ({size / 1048576:.1f} MB); Suno’ya kendim yüklüyorum.",
                    studio.stamp(), shrink['suno']))


def failed(db, identity, message):
    db.execute("UPDATE music_ops SET state='hata',note=?,seen=0,updated=? WHERE id=?",
               (f'Miksaj yapılamadı: {message[:240]}', studio.stamp(), identity))


def undo(db, root, identity):
    import mp4_station
    import suno_music
    op = item(db.execute('SELECT * FROM music_ops WHERE id=?', (identity,)).fetchone())
    if op['state'] in ('sirada', 'istasyon', 'bekliyor-suno', 'soru'):
        if op['station_job']:
            job = db.execute('SELECT * FROM mp4_station_jobs WHERE id=?', (op['station_job'],)).fetchone()
            if job and job['state'] in ('queued', 'claimed'):
                mp4_station._cancel(db, job, 'Sahip geri aldı.')
        db.execute("UPDATE music_ops SET state='iptal',seen=1,note='Geri alındı.',updated=? WHERE id=?", (studio.stamp(), identity))
        return {'ok': True, 'notice': 'Miksaj işi geri alındı.'}
    if op['state'] == 'tamam':
        removed = suno_music.remove_assets(db, root, op['outputs'])
        db.execute("UPDATE music_ops SET state='geri-alindi',seen=1,note=?,updated=? WHERE id=?",
                   (f'{removed} miksaj dosyası eserden kaldırıldı.', studio.stamp(), identity))
        return {'ok': True, 'notice': 'Miksaj çıktısı eserden kaldırıldı.'}
    raise ValueError('Bu müzik işi geri alınamaz.')


def seen(db, identity):
    db.execute('UPDATE music_ops SET seen=1 WHERE id=?', (identity,))
    return {'ok': True}


STATES = {'sirada': 'Sırada', 'yerel': 'Atölye’de işleniyor', 'istasyon': 'Bilgisayar istasyonu bekleniyor',
          'bekliyor-suno': 'Suno çıktısını bekliyor', 'soru': 'Sorum var', 'tamam': 'Esere eklendi', 'hata': 'Durdu',
          'iptal': 'İptal', 'geri-alindi': 'Geri alındı'}


def view(op, titles=None):
    return {'id': op['id'], 'work': op['work'], 'work_title': (titles or {}).get(op['work'], ''), 'label': op['label'],
            'state': op['state'], 'state_label': STATES.get(op['state'], op['state']), 'note': op['note'],
            'outputs': op['outputs'], 'undo': op['state'] in ('tamam', 'sirada', 'istasyon', 'bekliyor-suno', 'soru')}


def listing(db, work=None):
    if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='music_ops'").fetchone():
        return []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    rows = db.execute('SELECT * FROM music_ops' + (' WHERE work=?' if work else '') + ' ORDER BY created DESC LIMIT 20',
                      (work,) if work else ()).fetchall()
    return [view(item(r), titles) for r in rows]


def brief(db):
    if not db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='music_ops'").fetchone():
        return []
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    rows = db.execute("SELECT * FROM music_ops WHERE seen=0 AND state IN ('tamam','hata','soru') ORDER BY updated DESC LIMIT 3").fetchall()
    return [view(item(r), titles) for r in rows]
