"""KURGU-01: bounded local PCM analysis, never semantic listening or a provider call."""
import array
import hashlib
import io
import json
import math
import re
import sys
import wave

import agent_specialization
import company_ops
import delivery_review
import workspace_tools as studio

MAX_BYTES = 64 * 1024 * 1024
ENGINE = 'KURGU-01 / yerel PCM ölçümü v1'
LIMITATION = ('Ses PCM örnekleri olarak çözümlendi; model sesi dinlemedi. Söz, vokal, '
              'enstrüman veya müzikal anlam tanınmadı. Görseller brife dayalı öneridir; '
              'kurgu niteliği bağımsız dinleme/görsel inceleme bekliyor. '
              'Yerel motor Eşik sahne şablonunu kullanır; serbest metin brifi ve '
              'iş tanımı/kurallar iz için saklanır, bir model tarafından yorumlanmış sayılmaz.')


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS agent_audio_evidence (
        run_id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE,
        fingerprint TEXT NOT NULL, report TEXT NOT NULL
    )''')


def tc(ms):
    ms = round(ms)
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}'


def decode(raw, start, end):
    """Only selected frames are decoded; hashing the whole container is separate."""
    try:
        with wave.open(io.BytesIO(raw), 'rb') as audio:
            rate, channels, width, frames = (audio.getframerate(), audio.getnchannels(),
                                             audio.getsampwidth(), audio.getnframes())
            if audio.getcomptype() != 'NONE' or width != 2 or channels not in (1, 2) or not 8000 <= rate <= 96000:
                raise ValueError('Yalnız 16-bit PCM WAV, mono/stereo, 8–96 kHz okunabilir.')
            if end * rate > frames * 1000:
                raise ValueError('Seçilen aralık ses kaydının süresini aşıyor.')
            first, stop = (start * rate + 999) // 1000, end * rate // 1000
            audio.setpos(first)
            position = first
            windows, digest = [], hashlib.sha256()
            peak, samples_total = 0, 0
            while position < stop:
                count = min(rate // 4, stop - position)
                block = audio.readframes(count)
                if len(block) != count * channels * width:
                    raise ValueError('Ses verisi eksik; istenen aralık bütünüyle okunamadı.')
                digest.update(block)
                values = array.array('h', block)
                if sys.byteorder != 'little':
                    values.byteswap()
                squares = sum(value * value for value in values)
                local_peak = max(abs(value) for value in values)
                rms = math.sqrt(squares / len(values)) / 32768
                windows.append({'source_ms': round(position * 1000 / rate, 6),
                                'rms_dbfs': round(20 * math.log10(max(rms, 1 / 32768)), 2)})
                peak = max(peak, local_peak)
                samples_total += len(values)
                position += count
    except (wave.Error, EOFError) as exc:
        raise ValueError('Ses okunamadı: geçerli PCM WAV değil veya başlık eksik.') from exc
    return {'tool': 'Python wave / array', 'python': sys.version.split()[0],
            'settings': 'PCM signed 16-bit little-endian; 250 ms RMS pencereleri; kanal birleşimi',
            'sample_rate': rate, 'channels': channels, 'sample_width': width,
            'source_frames': frames, 'source_duration_ms': frames * 1000 / rate,
            'first_frame': first, 'end_frame_exclusive': stop, 'frames_read': stop - first,
            'samples_read': samples_total, 'pcm_bytes_read': (stop - first) * width * channels,
            'actual_start_ms': first * 1000 / rate, 'actual_end_ms': stop * 1000 / rate,
            'pcm_sha256': digest.hexdigest(), 'peak_dbfs': round(20 * math.log10(max(peak, 1) / 32768), 2),
            'windows': windows}


def scene_plan(measurement):
    start, end = measurement['actual_start_ms'], measurement['actual_end_ms']
    cuts = {start: 'Seçili kaynak girişinden başla; Eşik için karanlık yakın plan açılışı öner.'}
    if end - start > 5000:
        cuts[start + 3000] = 'Önerilen üç saniyelik açılış biter; bu kesme işitsel bulgu değil, anlatı önerisidir.'
    windows = measurement['windows']
    changes = {}
    for previous, current in zip(windows, windows[1:]):
        at = current['source_ms']
        delta = current['rms_dbfs'] - previous['rms_dbfs']
        if abs(delta) >= 6 and (at in cuts or (at - max(cuts) >= 2000 and end - at >= 2000 and len(cuts) < 8)):
            changes[at] = delta
            cuts[at] = (cuts.get(at, '') + f' Kaynak {tc(at)} anında ölçülen RMS {previous["rms_dbfs"]} → '
                        f'{current["rms_dbfs"]} dBFS ({delta:+.2f} dB). '
                        'Bu enerji değişiminde görsel ölçeği değiştir; anlamsal/vokal geçiş iddiası yok. '
                        'Sabit aralıklı kesme yerine ölçülen değişim seçildi.')
    points = sorted(cuts) + [end]
    scenes = []
    for index, (left, right) in enumerate(zip(points, points[1:])):
        visual = ('Karanlık eşik, sabit yakın plan; başlık sade.' if index == 0 else
                  'Mekânı geniş planda aç; izinli görsel henüz seçilmedi.' if changes.get(left, 0) >= 0 else
                  'Eşik/doku ayrıntısına yakın plana dön; izinli görsel henüz seçilmedi.')
        scenes.append({'source_in_ms': left, 'source_out_ms': right,
                       'output_in_ms': left - start, 'output_out_ms': right - start,
                       'visual': visual, 'cut_reason': cuts[left]})
    return scenes


def render(report):
    source = report['source']
    lines = [ENGINE, f'Girdi: {source["name"]} · teslim v{source["version"]} · dosya {source["asset"]}',
             'Dosya SHA-256: ' + source['sha256'],
             f'İstenen kaynak aralığı: {tc(report["requested_start_ms"])}–{tc(report["requested_end_ms"])}',
             'Brif: ' + report['brief']]
    if not report['readable']:
        return '\n'.join(lines + ['SES OKUNAMADI: ' + report['error'],
                                  'Sahne planı üretilmedi; dinlenmiş gibi gerekçe yazılmadı.'])
    m = report['measurement']
    lines += [f'Gerçek okuma: {tc(m["actual_start_ms"])}–{tc(m["actual_end_ms"])}; '
              f'kareler [{m["first_frame"]}, {m["end_frame_exclusive"]}); {m["frames_read"]} kare.',
              LIMITATION, 'Görsel ihtiyaç: izinli karanlık eşik yakın planı, doku ve mekân genel planı.',
              'Kaynak IN–OUT | Çıktı IN–OUT | Sahne | Kesme gerekçesi']
    for scene in report['scenes']:
        lines.append(f'{tc(scene["source_in_ms"])}–{tc(scene["source_out_ms"])} | '
                     f'{tc(scene["output_in_ms"])}–{tc(scene["output_out_ms"])} | '
                     f'{scene["visual"]} | {scene["cut_reason"]}')
    lines.append('Teknik kontrol: ' + json.dumps(report['checks'], ensure_ascii=False))
    return '\n'.join(lines)


def run(db, data, root):
    work, _, agent = studio.scope(db, {**data, 'room': 'Kurgu', 'agent': 'Video Kurgucusu'})
    request = studio.field(data, 'request_id', 32)
    if not re.fullmatch('[0-9a-f]{32}', request):
        raise ValueError('Geçerli bir deneme istek kimliği gerekli.')
    fingerprint = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    old = db.execute('SELECT e.*,r.case_id FROM agent_audio_evidence e '
                     'JOIN agent_evaluation_runs r ON r.id=e.run_id WHERE request_id=?', (request,)).fetchone()
    if old:
        if old['fingerprint'] != fingerprint:
            raise ValueError('Aynı deneme isteği farklı girdiyle kullanılamaz.')
        return {'id': old['run_id'], 'case_id': old['case_id'], 'report': json.loads(old['report'])}
    job = studio.field(data, 'source_job', 32)
    version = data.get('source_version')
    if type(version) is not int or version < 1:
        raise ValueError('Onaylı ses tesliminin sürüm numarasını seç.')
    row = db.execute('''SELECT d.*,a.name,a.url,j.work,j.state,j.room,j.agent FROM company_deliveries d
        JOIN company_jobs j ON j.id=d.job JOIN assets a ON a.id=d.asset AND a.work=j.work
        WHERE d.job=? AND d.version=? AND j.work=?''', (job, version, work)).fetchone()
    if (type(version) is not int or not row or row['state'] not in ('Onaylandı', 'Devredildi') or
            company_ops.latest_delivery(db, job)['version'] != version or row['url']):
        raise ValueError('Bu eserin güncel, onaylı yerel ses teslim sürümünü seç.')
    studio.scope(db, dict(row))
    delivery_review.require_pass(db, job, version)
    if not re.fullmatch('[0-9a-f]{32}', row['asset']):
        raise ValueError('Kaynak dosya kimliği geçersiz.')
    start, end = data.get('start_ms'), data.get('end_ms')
    if type(start) is not int or type(end) is not int or not 0 <= start < end or end - start > 120000:
        raise ValueError('Kaynak aralığı pozitif olmalı; seçki en çok 120 saniye olabilir.')
    brief = studio.field(data, 'brief', 1600)
    context = agent_specialization.resolve(db, work, agent)
    report = {'task': 'KURGU-01', 'engine': ENGINE, 'brief': brief, 'readable': False,
              'requested_start_ms': start, 'requested_end_ms': end,
              'source': {'job': job, 'version': version, 'asset': row['asset'], 'name': row['name'],
                         'sha256': row['digest']}, 'context': context, 'scenes': [],
              'limitations': LIMITATION, 'assessment': 'Bağımsız değerlendirme bekliyor'}
    try:
        path = root / row['asset']
        if path.is_symlink():
            raise ValueError('Kaynak dosya sembolik bağlantı olamaz.')
        with path.open('rb') as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Yerel ses okuma sınırı 64 MB; daha kısa PCM WAV kullan.')
        digest = hashlib.sha256(raw).hexdigest()
        report['observed_sha256'] = digest
        if digest != row['digest']:
            raise ValueError('Dosya özeti onaylı teslim sürümüyle uyuşmuyor; ses çözümlenmedi.')
        report['measurement'] = decode(raw, start, end)
        report['readable'] = True
        report['scenes'] = scene_plan(report['measurement'])
        scenes = report['scenes']
        report['checks'] = {'within_source': all(start <= s['source_in_ms'] < s['source_out_ms'] <= end for s in scenes),
                            'gaps_ms': sum(max(0, b['source_in_ms'] - a['source_out_ms']) for a, b in zip(scenes, scenes[1:])),
                            'overlaps_ms': sum(max(0, a['source_out_ms'] - b['source_in_ms']) for a, b in zip(scenes, scenes[1:])),
                            'output_duration_ms': sum(s['output_out_ms'] - s['output_in_ms'] for s in scenes),
                            'frame_rounding_tolerance_ms': 1000 / report['measurement']['sample_rate'],
                            'transition_rule': '250 ms RMS; >=6 dB değişim; kesmeler arası >=2 sn',
                            'visuals_available': False, 'semantic_listening': False}
    except (OSError, ValueError) as exc:
        report['error'] = str(exc) if isinstance(exc, ValueError) else 'Yerel ses dosyası açılamadı veya okunamadı.'
    identity, run_id = studio.identifier(), studio.identifier()
    method = context['method']
    db.execute('INSERT INTO agent_evaluation_cases VALUES (?,?,?,?,?,?,?,?)',
               (identity, work, 'Kurgu', agent, 'KURGU-01 · ' + row['name'][:90],
                f'Teslim {job} v{version}; {start}–{end} ms. ' + brief,
                'Doğru sürüm/aralık; sahne ve kesme gerekçeleri; gerçek okuma kanıtı; bağımsız inceleme.', studio.stamp()))
    db.execute('INSERT INTO agent_evaluation_runs VALUES (?,?,?,?,?,?,?,?)',
               (run_id, identity, method['version'] if method else 0, ENGINE, render(report),
                'Değerlendirme bekliyor', '', studio.stamp()))
    db.execute('INSERT INTO agent_audio_evidence VALUES (?,?,?,?)',
               (run_id, request, fingerprint, json.dumps(report, ensure_ascii=False)))
    agent_specialization.record(db, 'evaluation', run_id, work, '', agent, context)
    return {'id': run_id, 'case_id': identity, 'report': report}
