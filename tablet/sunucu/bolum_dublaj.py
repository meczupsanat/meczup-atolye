"""L17 (Ö35) · Dublaj bölüm çevirisinden kendiliğinden üretilir.

Dublajı açık eserde (varsayılan yalnız İz ve Gölge; ``dubbing_studio.setting``) bir dilin çevirisi onaylanınca
Atölye o dilin dublajını kendisi üretir; sahip metin kopyalamaz.

* **Kaynak.** Onaylı ve güncel hedef dil altyazısı (zamanı bilindiği için önce o), yoksa onaylı çeviri metni. Planda
  dublaj dili seçilmişse yalnız o diller; seçilmemişse çevrilen bütün diller. Dil başına tek dublaj; aynı kaynağın yeni
  sürümü onaylanınca yenilenir.
* **Üretim.** Uzun metin parçalara bölünür (sınırda bir parça düşerse öncekiler yeniden üretilmez), altyazıda her parça
  kendi zamanında başlar. Çağrılar ``dubbing_studio.synthesize`` ile model defterine yazılır, bütçe ve fren aynıdır.
* **Sonuç.** WAV esere girer; dil planda dublaj diliyse bölümün dublaj çıktısı olarak insan incelemesini bekler.
  Kota ya da bütçe dolarsa iş bekler ve kendisi yeniden dener.
"""
import io
import json
import re
import wave
from datetime import datetime, timedelta, timezone

import dubbing_studio
import episode_package as episodes
import project_center
import workspace_tools as studio

PART_CHARS = 2500
RETRY_HOURS = (1, 2, 4, 8, 12)
STALE_HOURS = 6
RUN_MINUTES = 90   # yarıda kalan (uygulama kapanan) üretim bu süreden sonra yeniden sahiplenilir
LANGUAGE_NAMES = {'en': 'İngilizce', 'de': 'Almanca', 'es': 'İspanyolca', 'fr': 'Fransızca', 'ar': 'Arapça',
                  'it': 'İtalyanca', 'pt': 'Portekizce', 'ru': 'Rusça', 'fa': 'Farsça', 'ja': 'Japonca', 'tr': 'Türkçe'}
VOICES = ('Orus', 'Kore', 'Puck', 'Fenrir', 'Charon', 'Aoede')


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS bolum_dublaj(
        artifact TEXT PRIMARY KEY, work TEXT NOT NULL, language TEXT NOT NULL, state TEXT NOT NULL,
        dub TEXT NOT NULL DEFAULT '', attempts INTEGER NOT NULL DEFAULT 0, next_at TEXT NOT NULL DEFAULT '',
        error TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL)""")


def language_name(tag):
    return LANGUAGE_NAMES.get(str(tag)[:2].lower(), str(tag))


def _after(**delta):
    return (datetime.now(timezone.utc) + timedelta(**delta)).isoformat(timespec='microseconds')


def _approved(db, work):
    """Eserin onaylı son dil çıktıları (altyazı önce): [(satır, dil)]."""
    out = []
    for row in episodes.latest(db, work):
        kind, tag, platform = row['slot'].split(':', 2)
        if kind not in ('subtitle', 'translation') or platform:
            continue
        verdict = db.execute('SELECT verdict FROM episode_artifact_reviews WHERE artifact=? ORDER BY version DESC LIMIT 1',
                             (row['id'],)).fetchone()
        if verdict and verdict[0] == 'approved':
            out.append((row, tag, kind))
    return [(row, tag) for row, tag, kind in sorted(out, key=lambda item: item[2] != 'subtitle')]


def discover(db, root):
    """Dublajı eksik onaylı çevirileri sıraya alır. Döner: yeni iş sayısı."""
    initialize(db)
    made = 0
    for (work,) in db.execute('SELECT DISTINCT work FROM episode_plan_versions').fetchall():
        try:
            if not dubbing_studio.setting(db, work)['enabled']:
                continue
        except ValueError:  # silinmiş eser
            continue
        contract, seen = episodes.plan(db, work), set()
        for row, tag in _approved(db, work):
            wanted = contract['dubbing_languages']
            if tag == contract['source_language'] or tag in seen or (wanted and tag not in wanted):
                continue
            seen.add(tag)
            # Bu dilin güncel bir kaynağından dublaj zaten var ya da sırada (ör. önce çeviri, sonra altyazı onaylandı).
            newest = {r['id'] for r, t in _approved(db, work) if t == tag}
            if any(r[0] in newest for r in db.execute(
                    "SELECT artifact FROM bolum_dublaj WHERE work=? AND language=?", (work, tag))):
                continue
            db.execute("INSERT INTO bolum_dublaj(artifact,work,language,state,created,updated) VALUES(?,?,?,'bekliyor',?,?)",
                       (row['id'], work, tag, studio.stamp(), studio.stamp()))
            made += 1
    return made


def claim(db):
    """Vakti gelen işi tek yürütücü alır (çağıran ``BEGIN IMMEDIATE`` içinde)."""
    now = studio.stamp()
    for row in db.execute("SELECT * FROM bolum_dublaj WHERE state IN ('bekliyor','calisiyor') AND next_at<=? "
                          'ORDER BY created', (now,)).fetchall():
        try:
            enabled = dubbing_studio.setting(db, row['work'])['enabled']
        except ValueError:
            enabled = False
        if not enabled:
            continue  # sahip dublajı kapattı; açarsa sürer
        db.execute("UPDATE bolum_dublaj SET state='calisiyor',next_at=?,updated=? WHERE artifact=?",
                   (_after(minutes=RUN_MINUTES), now, row['artifact']))
        return dict(row)
    return None


def parts(root, content, duration_ms):
    """Seslendirilecek parçalar: [(başlangıç_ms ya da None, metin)]."""
    file = content.get('file')
    if content['kind'] == 'subtitle':
        import production_quality
        cues = production_quality.check_srt((root / file['asset']).read_bytes(), duration_ms)['cues']
        units = [(cue['start_ms'], ' '.join(cue['text'].split())) for cue in cues]
    else:
        text = (root / file['asset']).read_bytes().decode('utf-8-sig') if file else content['body']
        units = []
        for block in re.split(r'\n\s*\n', text):
            for piece in re.findall(r'.{1,%d}(?:\s+|$)|\S{%d,}' % (PART_CHARS, PART_CHARS), ' '.join(block.split())):
                units.append((None, piece.strip()))
    out = []
    for start, text in units:
        if not text:
            continue
        if out and len(out[-1][1]) + len(text) < PART_CHARS:
            out[-1] = (out[-1][0], out[-1][1] + ('\n\n' if start is None else ' ') + text)
        else:
            out.append((start, text))
    return out


def join(pieces):
    """WAV parçalarını tek dosyada birleştirir; zamanı bilinen parça, sırası gelmediyse sessizlikle kendi yerine oturur."""
    rate, frames = 0, bytearray()
    for start, raw in pieces:
        with wave.open(io.BytesIO(raw), 'rb') as wav:
            if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or (rate and wav.getframerate() != rate):
                raise RuntimeError('Dublaj parçalarının ses biçimi aynı değil.')
            rate = wav.getframerate()
            body = wav.readframes(wav.getnframes())
        if start is not None:
            gap = int(start * rate / 1000) * 2 - len(frames)
            if gap > 0:
                frames += bytes(gap)
        frames += body
    return dubbing_studio._pcm_to_wav_bytes(bytes(frames), sample_rate=rate)


def _voice(db, work, tag):
    return dubbing_studio.identity(db, work, tag) or dubbing_studio.DEFAULT_VOICES.get(tag[:2].lower(), 'Orus')


def produce(database, root, row, *, speak):
    """Bir dilin dublajını üretir. ``speak(metin, ses, eser, dil) → (wav, süre_ms, model)``; ağ işi işlem dışında."""
    with database() as db:
        artifact = episodes.artifact(db, row['artifact'], row['work'])
        if episodes.freshness(db, root, artifact)['stale']:
            db.execute("UPDATE bolum_dublaj SET state='bekliyor',next_at=?,error=?,updated=? WHERE artifact=?",
                       (_after(hours=STALE_HOURS), 'Çevirinin kaynağı değişti; güncel çeviriyi bekliyor.', studio.stamp(),
                        row['artifact']))
            return None
        contract = episodes.plan(db, row['work'])
        voice = _voice(db, row['work'], row['language'])
        content = json.loads(artifact['content'])
        if content.get('file'):
            project_center.asset(db, root, row['work'], content['file']['asset'], 512 * 1024)
    spoken = parts(root, content, contract['duration_ms'])
    if not spoken:
        raise ValueError('Çeviride seslendirilecek metin yok.')
    hold = root.parent / 'dublaj-gecici'
    hold.mkdir(exist_ok=True)
    pieces, files, model = [], [], ''
    for index, (start, text) in enumerate(spoken):
        file = hold / f"{row['artifact']}-{voice}-{index}.wav"
        files.append(file)
        if not file.is_file():
            raw, _, model = speak(text, voice, row['work'], row['language'])
            part = file.with_suffix('.part')
            part.write_bytes(raw)
            part.replace(file)
        pieces.append((start, file.read_bytes()))
    wav, duration = join(pieces)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        current = db.execute('SELECT state FROM bolum_dublaj WHERE artifact=?', (row['artifact'],)).fetchone()
        if not current or current['state'] != 'calisiyor' or _voice(db, row['work'], row['language']) != voice:
            return None  # sahip bu arada sesi değiştirdi; yeni sesle yeniden sırada
        dub = dubbing_studio._save_dub(db, root, row['work'], row['language'], '\n\n'.join(t for _, t in spoken), voice,
                                       wav, duration, model)
        reviewed = _into_episode(db, root, row, contract, artifact, dub, voice)
        db.execute("UPDATE bolum_dublaj SET state='hazir',dub=?,error='',next_at='',updated=? WHERE artifact=?",
                   (dub['id'], studio.stamp(), row['artifact']))
        import chain_voice
        title = studio.work_row(db, row['work'])['title']
        chain_voice.say(db, 'meczup', f"dublaj:{dub['id']}",
                        f"{title}: {language_name(row['language'])} dublajı hazır ({_length(duration)}, {voice}); "
                        + ('bölümde dinleyip onaylamanı bekliyor.' if reviewed else 'dosyası eserde.'),
                        kind=chain_voice.RESULT)
    for file in files:
        file.unlink(missing_ok=True)
    return dub


def _length(ms):
    seconds = max(1, round(ms / 1000))
    return f'{seconds} sn' if seconds < 60 else f'{seconds // 60} dk {seconds % 60} sn'


def _into_episode(db, root, row, contract, artifact, dub, voice):
    """Dil bölüm planında dublaj diliyse çıktı bölüme girer ve insan incelemesini bekler (yayına kendiliğinden girmez)."""
    if row['language'] not in contract['dubbing_languages']:
        return False
    old = db.execute('SELECT version FROM episode_artifacts WHERE work=? AND slot=? ORDER BY version DESC LIMIT 1',
                     (row['work'], f"dub:{row['language']}:")).fetchone()
    episodes.save_artifact(db, {
        'work': row['work'], 'kind': 'dub', 'language': row['language'], 'version': old[0] if old else 0,
        'asset': dub['asset_id'], 'voice_source': f'Gemini TTS · {voice}',
        'voice_permission': 'Yapay ses; gerçek bir kişinin sesi değil.', 'performance': 'spoken',
        'input_artifacts': [artifact['id']]}, root)
    return True


def failed(db, row, message):
    attempts = int(row['attempts']) + 1
    wait = RETRY_HOURS[min(attempts, len(RETRY_HOURS)) - 1]
    db.execute("UPDATE bolum_dublaj SET state='bekliyor',attempts=?,next_at=?,error=?,updated=? "
               "WHERE artifact=? AND state='calisiyor'",
               (attempts, _after(hours=wait), str(message)[:300], studio.stamp(), row['artifact']))


def cycle(database, root, *, speak, on_error=None):
    """Bir tur: eksikleri bulur, vakti gelen bir işi üretir. Döner: üretilen dublaj ya da None."""
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        discover(db, root)
        row = claim(db)
    if not row:
        return None
    try:
        return produce(database, root, row, speak=speak)
    except Exception as exc:  # kota/bütçe/ağ: iş kaybolmaz, bekleyip yeniden dener
        with database() as db:
            failed(db, row, exc)
        if on_error:
            on_error(exc)
        return None


def change_voice(db, work, language, voice):
    """Sahip dublajın sesini değiştirir: dilin ses kimliği bu olur, dublaj yeni sesle yeniden üretilir."""
    initialize(db)
    if voice not in VOICES:
        raise ValueError('Listeden bir ses seç.')
    row = db.execute("SELECT * FROM bolum_dublaj WHERE work=? AND language=? ORDER BY created DESC LIMIT 1",
                     (work, language)).fetchone()
    if not row:
        raise ValueError('Bu dilin dublajı henüz üretilmedi.')
    db.execute('INSERT OR REPLACE INTO ses_kimligi VALUES(?,?,?,?,?,?)',
               (dubbing_studio.identity_scope(db, work), language[:2].lower(), voice, work, row['dub'], studio.stamp()))
    db.execute("UPDATE bolum_dublaj SET state='bekliyor',attempts=0,next_at='',error='',updated=? WHERE artifact=?",
               (studio.stamp(), row['artifact']))
    return {'ok': True, 'notice': f'{language_name(language)} dublajını {voice} sesiyle yeniden üretiyorum.'}


def listing(db, work):
    initialize(db)
    out = []
    for row in db.execute('SELECT * FROM bolum_dublaj WHERE work=? ORDER BY created DESC LIMIT 20', (work,)):
        line = language_name(row['language']) + ' · ' + {
            'hazir': 'hazır', 'calisiyor': 'üretiliyor',
            'bekliyor': 'sırada' if not row['error'] else 'bekliyor, kendim yeniden deneyeceğim'}[row['state']]
        out.append({'language': row['language'], 'state': row['state'], 'voice': _voice(db, work, row['language']),
                    'line': line, 'dub': row['dub']})
    return {'items': out, 'voices': list(VOICES)}
