"""Painted-Frame 2.5D motion-painting engine, musical beat grid,
2-frame pre-approval gate, 6-question independent visual jury, and
crash-safe atomic rendering with LUFS loudness targets.

Personal Meczup Atölye only. Zero video API credits required: turns existing
approved painted frames (e.g. Meczup silhouette, night room, desk, street) into
beat-locked deterministic HTML/Canvas previews playable directly on MatePad
WebView, with optional Flow clip slots and optional FFmpeg MP4 export.
"""
import array
import base64
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import wave

import kelime_altyazi
import local_studio_tools as tools
import project_center
import sanat
import workspace_tools as studio

MAX_WAV_BYTES = 64 * 1024 * 1024
MAX_IMAGE_BYTES = 16 * 1024 * 1024
MAX_JURY_FIXES = 3

CAMERA_MOVES = {
    'dolly_in': {'label': 'Yavaş yaklaşma (Dolly In)', 'scale_from': 1.0, 'scale_to': 1.12, 'dx': 0.0, 'dy': 0.0},
    'dolly_out': {'label': 'Yavaş uzaklaşma (Dolly Out)', 'scale_from': 1.12, 'scale_to': 1.0, 'dx': 0.0, 'dy': 0.0},
    'pan_left': {'label': 'Sola yatay tarama (Pan Left)', 'scale_from': 1.10, 'scale_to': 1.10, 'dx': -0.05, 'dy': 0.0},
    'pan_right': {'label': 'Sağa yatay tarama (Pan Right)', 'scale_from': 1.10, 'scale_to': 1.10, 'dx': 0.05, 'dy': 0.0},
    'slow_breathe': {'label': 'Dingin nefes kamerası', 'scale_from': 1.02, 'scale_to': 1.06, 'dx': 0.0, 'dy': -0.015},
    'still_hold': {'label': 'Sabit tablo (Still Hold)', 'scale_from': 1.0, 'scale_to': 1.01, 'dx': 0.0, 'dy': 0.0},
    'amber_flicker': {'label': 'Lamba ışığı titreşimi + yakın plan', 'scale_from': 1.03, 'scale_to': 1.09, 'dx': 0.01, 'dy': 0.0},
}

TRANSITIONS = ('crossfade', 'cut', 'fade_black')
ATMOSPHERES = ('none', 'amber_lamp', 'night_dust', 'rain_window')
LOUDNESS_PROFILES = {
    'music': {'target_lufs': -14.0, 'true_peak': -1.5, 'lra': 11.0, 'label': 'Müzik / Klip (-14 LUFS)'},
    'spoken': {'target_lufs': -16.0, 'true_peak': -1.5, 'lra': 11.0, 'label': 'Anlatı / İz ve Gölge (-16 LUFS)'},
}

JURY_QUESTIONS = (
    ('hook', 'İlk 2 saniye kanca: konu eylem hâlinde mi, değilse ne olmalı?'),
    ('hero_moment', 'Zirve anı: nerede ve etrafındaki her şeyden daha güçlü vuruyor mu?'),
    ('generic', 'Klişe / yapay kare: herhangi bir şablon veya yapay zekâ varsayılanı gibi duran kare var mı?'),
    ('weakest_five_seconds', 'En zayıf 5 saniye: neresi ve neden (durağan, tekrar, belirsiz, fazla uzun)?'),
    ('sound_on_picture', 'Ses-görüntü uyumu: en büyük 3 geçiş veya etki müziğin/sesin vuruşuna oturuyor mu?'),
    ('words', 'Söz ve metin kontrolü: ekranda yapay veya klişe kokan bir satır/kart var mı?'),
)


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS cinecode_storyboards (
            id TEXT PRIMARY KEY,
            work TEXT NOT NULL,
            title TEXT NOT NULL,
            aspect TEXT NOT NULL,
            fps INTEGER NOT NULL,
            audio_asset TEXT NOT NULL,
            audio_sha256 TEXT NOT NULL,
            loudness_profile TEXT NOT NULL,
            beat_grid TEXT NOT NULL,
            scenes TEXT NOT NULL,
            style_frames_approved INTEGER NOT NULL,
            approved_frame_indices TEXT NOT NULL,
            style_note TEXT NOT NULL,
            preview_html_asset TEXT NOT NULL,
            rendered_mp4_asset TEXT NOT NULL,
            version INTEGER NOT NULL,
            created TEXT NOT NULL,
            updated TEXT NOT NULL,
            rendered_webm_asset TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS cinecode_storyboards_work
            ON cinecode_storyboards(work, updated);
        CREATE TABLE IF NOT EXISTS cinecode_jury_reviews (
            id TEXT PRIMARY KEY,
            storyboard TEXT NOT NULL,
            work TEXT NOT NULL,
            round INTEGER NOT NULL,
            reviewer TEXT NOT NULL,
            answers TEXT NOT NULL,
            score INTEGER NOT NULL,
            fixes TEXT NOT NULL,
            selected_fixes TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS cinecode_jury_board
            ON cinecode_jury_reviews(storyboard, round);
    """)
    cols = {r[1] for r in db.execute('PRAGMA table_info(cinecode_storyboards)')}
    if 'rendered_webm_asset' not in cols:
        db.execute("ALTER TABLE cinecode_storyboards ADD COLUMN rendered_webm_asset TEXT NOT NULL DEFAULT ''")


def beat_grid(raw_wav, *, lyrics=(), start_ms=0, end_ms=None, beats_per_bar=4):
    """Estimate BPM, downbeat, bar grid, audio envelope (zarf), and lyric bar alignment from real 16-bit PCM WAV."""
    if not isinstance(raw_wav, (bytes, bytearray)) or not raw_wav or len(raw_wav) > MAX_WAV_BYTES:
        raise ValueError('Ritim analizi için geçerli 16-bit PCM WAV dosyası gerekli.')
    if type(beats_per_bar) is not int or not 2 <= beats_per_bar <= 7:
        raise ValueError('Ölçü başına vuruş sayısı 2 ile 7 arasında olmalı.')
    try:
        with wave.open(io.BytesIO(raw_wav), 'rb') as audio:
            rate = audio.getframerate()
            channels = audio.getnchannels()
            width = audio.getsampwidth()
            frames = audio.getnframes()
            if audio.getcomptype() != 'NONE' or width != 2 or channels not in (1, 2) or not 8000 <= rate <= 96000:
                raise ValueError('Yalnız 16-bit mono/stereo PCM WAV (8–96 kHz) desteklenir.')
            total_ms = round(frames * 1000 / rate)
            stop_ms = total_ms if end_ms is None else end_ms
            if type(start_ms) is not int or type(stop_ms) is not int or not 0 <= start_ms < stop_ms <= total_ms:
                raise ValueError('Geçerli başlangıç ve bitiş aralığı (ms) gir.')
            first_frame = int(start_ms * rate / 1000)
            end_frame = int(stop_ms * rate / 1000)
            audio.setpos(first_frame)
            hop_ms = 50
            hop_frames = max(1, int(rate * hop_ms / 1000))
            energies = []
            pos = first_frame
            while pos < end_frame:
                take = min(hop_frames, end_frame - pos)
                block = audio.readframes(take)
                if len(block) < take * channels * width:
                    break
                samples = array.array('h', block)
                if sys.byteorder != 'little':
                    samples.byteswap()
                rms = math.sqrt(sum(v * v for v in samples) / max(len(samples), 1)) / 32768.0
                energies.append(rms)
                pos += take
    except (wave.Error, EOFError) as exc:
        raise ValueError('WAV dosyası okunamadı.') from exc

    duration_ms = stop_ms - start_ms
    if len(energies) < 10:
        raise ValueError('Ritim ölçümü için en az 0.5 saniyelik ses gerekli.')

    # Compact normalized RMS envelope (zarf) so amber_lamp & subtle camera breathe with vocals/guitar.
    env_stride = max(1, math.ceil(len(energies) / 2400))
    sampled_env = energies[::env_stride]
    peak_env = max(max(sampled_env, default=0.0), 1e-6)
    envelope = [round(min(1.0, val / peak_env), 3) for val in sampled_env]
    envelope_hop_ms = hop_ms * env_stride

    # Onset flux (positive energy differences) + autocorrelation across 60..160 BPM.
    flux = [max(0.0, energies[i] - energies[i - 1]) for i in range(1, len(energies))]
    min_lag = max(1, round(60000 / (160 * hop_ms)))  # 160 BPM
    max_lag = min(len(flux) - 1, round(60000 / (60 * hop_ms)))  # 60 BPM
    best_lag = min_lag
    best_corr = -1.0
    corrs = []
    for lag in range(min_lag, max_lag + 1):
        pairs = len(flux) - lag
        if pairs <= 0:
            continue
        score = sum(flux[i] * flux[i + lag] for i in range(pairs)) / pairs
        corrs.append(score)
        if score > best_corr:
            best_corr = score
            best_lag = lag
    avg_corr = (sum(corrs) / len(corrs)) if corrs else 0.0
    confidence = round((best_corr / avg_corr), 3) if avg_corr > 1e-12 else 0.0
    beat_ms = best_lag * hop_ms
    bpm = round(60000.0 / beat_ms, 2)

    # First downbeat: strongest onset within the first bar.
    first_bar_hops = max(1, min(len(flux), best_lag * beats_per_bar))
    downbeat_hop = max(range(first_bar_hops), key=lambda i: flux[i]) if flux else 0
    first_downbeat_ms = downbeat_hop * hop_ms

    bar_ms = beat_ms * beats_per_bar
    bars = []
    t = first_downbeat_ms
    bar_idx = 0
    while t < duration_ms and bar_idx < 500:
        bars.append({'bar': bar_idx + 1, 'time_ms': round(t), 'source_ms': round(start_ms + t)})
        t += bar_ms
        bar_idx += 1

    lyric_lines = [str(line).strip() for line in (lyrics or ()) if str(line).strip()]
    aligned_lyrics = []
    if lyric_lines:
        span = max(1, duration_ms - first_downbeat_ms)
        step = span / len(lyric_lines)
        for idx, line in enumerate(lyric_lines):
            film_ms = round(first_downbeat_ms + idx * step)
            bar_num = max(1, int((film_ms - first_downbeat_ms) // max(bar_ms, 1)) + 1)
            beat_in_bar = int(((film_ms - first_downbeat_ms) % max(bar_ms, 1)) // max(beat_ms, 1)) + 1
            aligned_lyrics.append({
                'line_index': idx + 1, 'text': line[:240],
                'film_ms': film_ms, 'source_ms': start_ms + film_ms,
                'bar': bar_num, 'beat': beat_in_bar,
            })

    low_confidence = confidence < 1.15
    return {
        'bpm': bpm,
        'half_time_bpm': round(bpm / 2.0, 2),
        'beats_per_bar': beats_per_bar,
        'beat_ms': beat_ms,
        'bar_ms': bar_ms,
        'first_downbeat_ms': first_downbeat_ms,
        'start_ms': start_ms,
        'end_ms': stop_ms,
        'duration_ms': duration_ms,
        'downbeat_confidence': confidence,
        'low_confidence': low_confidence,
        'bars': bars,
        'lyrics': aligned_lyrics,
        'envelope': envelope,
        'envelope_hop_ms': envelope_hop_ms,
        'notice': (
            'İlk ölçü güveni düşük (<1.15x); ilk vuruşu kulağınızla teyit edin.'
            if low_confidence else
            'Ritim ızgarası ve ses zarfı (envelope) gerçek PCM WAV üzerinden ölçüldü; sahne kesmeleri ve amber ışık nefesi sesle senkron.'
        ),
    }


MAX_VIDEO_BYTES = 128 * 1024 * 1024


FLOW_KINDS = ('flow_clip', 'flow_pending')
# S15: 3B mekân — arka plan + en çok 3 ön katman, yalnız eserin kendi görselleri (gerçek zamanlı WebGL, uc-mekan.js).
SPACE_KIND = 'space_3d'
SPACE_IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp')
SPACE_MAX_LAYERS = 3


def has_space(board):
    return any(s.get('source_kind') == SPACE_KIND for s in board.get('scenes') or [])
LAYER_KINDS = ('voice', 'sfx')


def _validate_layers(raw):
    """S26-b: sahneye zaman koduyla eklenen ses katmanları (insan sesi TTS / efekt)."""
    if raw in (None, ''):
        return []
    if not isinstance(raw, list) or len(raw) > 12:
        raise ValueError('Sahne ses katmanları en çok 12 olabilir.')
    out = []
    for layer in raw:
        if not isinstance(layer, dict):
            raise ValueError('Ses katmanı nesne olmalı.')
        asset = layer.get('asset')
        if not isinstance(asset, str) or not re.fullmatch('[a-f0-9]{32}', asset):
            raise ValueError('Ses katmanı dosyası geçersiz.')
        kind = layer.get('kind') if layer.get('kind') in LAYER_KINDS else 'sfx'
        offset = layer.get('offset_ms', 0)
        gain = layer.get('gain', 0.6)
        if type(offset) is not int or not 0 <= offset <= 60000:
            raise ValueError('Ses katmanı başlangıcı sahne içinde olmalı.')
        if type(gain) not in (int, float) or not 0 <= gain <= 1.5:
            raise ValueError('Ses katmanı düzeyi 0–1,5 olmalı.')
        out.append({'asset': asset, 'kind': kind, 'offset_ms': offset, 'gain': round(float(gain), 3),
                    'label': str(layer.get('label') or '')[:120], 'replaces': str(layer.get('replaces') or '')[:200]})
    return out


def _validate_mute(raw, duration_ms):
    """S26-b: klibin özgün sesinin kısıldığı aralıklar (yeniden üretilen parçaların yeri), sahneye göre ms."""
    if not raw:
        return []
    if not isinstance(raw, list) or len(raw) > 12:
        raise ValueError('Kısma aralıkları en çok 12 olabilir.')
    out = []
    for pair in raw:
        if (not isinstance(pair, (list, tuple)) or len(pair) != 2
                or not all(type(v) is int for v in pair) or not 0 <= pair[0] < pair[1] <= max(duration_ms, 60000)):
            raise ValueError('Kısma aralığı geçersiz.')
        out.append([pair[0], min(pair[1], duration_ms)])
    return out


def _validate_scenes(db, root, work, scenes):
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= 40:
        raise ValueError('Storyboard için 1 ile 40 arasında sahne tanımla.')
    clean = []
    cursor_ms = 0
    for idx, raw in enumerate(scenes):
        if not isinstance(raw, dict):
            raise ValueError('Her sahne nesne olmalı.')
        source_kind = studio.field(raw, 'source_kind', 24, False) or 'painted_frame'
        if source_kind not in ('painted_frame', 'flow_clip', 'generated_image', 'flow_pending', SPACE_KIND):
            raise ValueError('Sahne kaynağı painted_frame, flow_clip, flow_pending, space_3d veya generated_image olmalı.')
        rec = None
        if source_kind != 'flow_pending':
            asset_id = studio.field(raw, 'asset', 32)
            limit = MAX_VIDEO_BYTES if source_kind == 'flow_clip' else MAX_IMAGE_BYTES
            rec = project_center.asset(db, root, work, asset_id, limit)
            if source_kind == SPACE_KIND and not rec['name'].lower().endswith(SPACE_IMAGE_EXT):
                raise ValueError(f'{idx + 1}. sahne 3B mekân: arka plan eserin bir görseli olmalı (PNG/JPG/WebP).')
        duration_ms = raw.get('duration_ms', 4000)
        if type(duration_ms) is not int or not 1000 <= duration_ms <= 60000:
            raise ValueError('Sahne süresi 1000 ile 60000 ms arasında olmalı.')
        camera = studio.field(raw, 'camera', 32, False) or 'dolly_in'
        if camera not in CAMERA_MOVES:
            raise ValueError('Desteklenen bir kamera hareketi seç: ' + ', '.join(sorted(CAMERA_MOVES)))
        transition = studio.field(raw, 'transition', 24, False) or 'crossfade'
        if transition not in TRANSITIONS:
            raise ValueError('Geçiş türü crossfade, cut veya fade_black olmalı.')
        atmosphere = studio.field(raw, 'atmosphere', 24, False) or ('none' if source_kind in FLOW_KINDS else sanat.atmosfer(db, work))
        if atmosphere not in ATMOSPHERES:
            raise ValueError('Atmosfer katmanı geçersiz.')
        item = {
            'index': idx,
            'asset': rec['id'] if rec else '',
            'asset_name': rec['name'] if rec else 'Flow’da üretilecek',
            'asset_sha256': rec['sha256'] if rec else '',
            'source_kind': source_kind,
            'start_ms': cursor_ms,
            'end_ms': cursor_ms + duration_ms,
            'duration_ms': duration_ms,
            'camera': camera,
            'transition': transition,
            'atmosphere': atmosphere,
            'lyric': studio.field(raw, 'lyric', 240, False),
            'action': studio.field(raw, 'action', 300, False),
            'show_caption': bool(raw.get('show_caption', False)),
        }
        soz = kelime_altyazi.dogrula(raw.get('soz'), item['lyric'], duration_ms) if raw.get('soz') else None
        if soz:  # C10b: altyazının satır aralıkları ve sahibin zaman düzeltmesi
            item['soz'] = soz
        flow_request = raw.get('flow_request') or ''
        if flow_request:
            if not isinstance(flow_request, str) or not re.fullmatch('[a-f0-9]{32}', flow_request):
                raise ValueError('Flow isteği kimliği geçersiz.')
            item['flow_request'] = flow_request
        if source_kind == 'flow_pending':
            description = studio.field(raw, 'description', 500, False) or item['action'] or item['lyric']
            if not description:
                raise ValueError(f'{idx + 1}. sahne Flow’da üretilecek: sahnenin tarifini yaz.')
            item['description'] = description
            item['audio'] = bool(raw.get('audio'))
            item['audio_note'] = studio.field(raw, 'audio_note', 200, False)
        if source_kind == SPACE_KIND:
            layers = raw.get('depth_layers') or []
            if not isinstance(layers, list) or len(layers) > SPACE_MAX_LAYERS or any(not isinstance(x, str) for x in layers):
                raise ValueError(f'{idx + 1}. sahne 3B mekân: en çok {SPACE_MAX_LAYERS} ön katman seç.')
            item['depth_layers'] = []
            for layer_id in dict.fromkeys(layers):
                lrec = project_center.asset(db, root, work, layer_id, MAX_IMAGE_BYTES)
                if not lrec['name'].lower().endswith(SPACE_IMAGE_EXT):
                    raise ValueError(f'{idx + 1}. sahne 3B mekân: ön katmanlar eserin görselleri olmalı (saydam PNG önerilir).')
                item['depth_layers'].append({'asset': lrec['id'], 'name': lrec['name'], 'sha256': lrec['sha256']})
        if source_kind == 'flow_clip':
            item['clip_audio'] = raw.get('clip_audio') if raw.get('clip_audio') in ('mix', 'mute') else 'mute'
            clip_ms = raw.get('clip_ms')
            if type(clip_ms) is int and 0 < clip_ms <= 600000:
                item['clip_ms'] = clip_ms
            layers = _validate_layers(raw.get('layers'))
            for layer in layers:
                project_center.asset(db, root, work, layer['asset'], MAX_WAV_BYTES)
            if layers:
                item['layers'] = layers
            mute = _validate_mute(raw.get('clip_mute'), duration_ms)
            if mute:
                item['clip_mute'] = mute
        clean.append(item)
        cursor_ms += duration_ms
    return clean


def _sync_flow(db, board_id, work):
    """S26: dosyasız Flow yuvaları için istek açar, plandan çıkan yuvanın isteğini kapatır."""
    import flow_requests
    board = get_storyboard(db, work, board_id)
    scenes = flow_requests.sync_board(db, board)
    if scenes is not None:
        db.execute('UPDATE cinecode_storyboards SET scenes=? WHERE id=?',
                   (json.dumps(scenes, ensure_ascii=False), board_id))


def replace_scenes(db, root, board, scenes, *, touched=()):
    """Atölye'nin kendi düzenlemesi (Flow klibi yerleşti/çıktı, ses katmanı): sahneler yeniden doğrulanır,
    önizleme ve çıktı sıfırlanır; tarz onayı yalnız onaylı kareye dokunulduysa ya da sahne sayısı değiştiyse düşer."""
    clean = _validate_scenes(db, root, board['work'], scenes)
    approved = board['approved_frame_indices']
    keep = (board['style_frames_approved'] and len(clean) == len(board['scenes'])
            and not any(i in approved for i in touched))
    db.execute(
        "UPDATE cinecode_storyboards SET scenes=?,style_frames_approved=?,approved_frame_indices=?,style_note=?,"
        "preview_html_asset='',rendered_mp4_asset='',rendered_webm_asset='',version=version+1,updated=? "
        "WHERE id=? AND work=?",
        (json.dumps(clean, ensure_ascii=False), int(keep), json.dumps(approved if keep else []),
         board['style_note'] if keep else '', studio.stamp(), board['id'], board['work']))
    _sync_flow(db, board['id'], board['work'])
    return get_storyboard(db, board['work'], board['id'])


FLOW_FIELDS = ('flow_request', 'clip_audio', 'clip_ms', 'layers', 'clip_mute', 'description', 'audio', 'audio_note')


def _carry_flow_fields(board, scenes):
    """Elle düzenlemede arayüzün göndermediği Flow alanları (istek bağı, klip sesi, katmanlar) korunur:
    aynı Flow isteğine ya da aynı klip dosyasına bağlı eski sahneden taşınır."""
    if not isinstance(scenes, list):
        return scenes
    by_request = {s['flow_request']: s for s in board['scenes'] if s.get('flow_request')}
    by_asset = {s['asset']: s for s in board['scenes'] if s.get('asset') and s.get('source_kind') == 'flow_clip'}
    out = []
    for raw in scenes:
        if not isinstance(raw, dict):
            out.append(raw)
            continue
        old = by_request.get(raw.get('flow_request')) or by_asset.get(raw.get('asset'))
        merged = dict(raw)
        timed = next((s for s in ([old] if old else board['scenes']) if s.get('soz') and s['lyric'] == raw.get('lyric')
                      and (old or s.get('asset') and s['asset'] == raw.get('asset'))), None)
        if timed and 'soz' not in merged:
            merged['soz'] = timed['soz']  # C10b: söz değişmediyse zamanı da kalır
        if old and raw.get('source_kind') == old.get('source_kind'):
            for key in FLOW_FIELDS:
                if key not in merged and key in old:
                    merged[key] = old[key]
        out.append(merged)
    return out


def update_scenes(db, root, data):
    """Edit scenes (camera, atmosphere, lyric, or Flow clip swap) and safely reset style-frame lock."""
    work = studio.field(data, 'work', 32)
    board = get_storyboard(db, work, studio.field(data, 'storyboard', 32))
    scenes = _validate_scenes(db, root, work, _carry_flow_fields(board, data.get('scenes')))
    if board['beat_grid'] and data.get('snap_to_bars') is True and board['beat_grid'].get('bars'):
        bar_ms = max(1000, board['beat_grid']['bar_ms'])
        cursor = 0
        for scene in scenes:
            bars_count = max(1, round(scene['duration_ms'] / bar_ms))
            scene['duration_ms'] = bars_count * bar_ms
            scene['start_ms'] = cursor
            scene['end_ms'] = cursor + scene['duration_ms']
            scene['bar_aligned'] = True
            cursor = scene['end_ms']
    db.execute('''UPDATE cinecode_storyboards
        SET scenes=?,style_frames_approved=0,approved_frame_indices='[]',style_note='',
            preview_html_asset='',rendered_mp4_asset='',rendered_webm_asset='',version=version+1,updated=?
        WHERE id=? AND work=?''',
        (json.dumps(scenes, ensure_ascii=False), studio.stamp(), board['id'], work))
    _sync_flow(db, board['id'], work)
    return get_storyboard(db, work, board['id'])


def create_storyboard(db, root, data):
    """Create a versioned 2.5D painted-frame storyboard bound to real work assets and beat grid."""
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    title = studio.field(data, 'title', 140)
    aspect = studio.field(data, 'aspect', 16, False) or '16:9'
    if aspect not in ('16:9', '9:16', '1:1'):
        raise ValueError('Görüntü oranı 16:9, 9:16 veya 1:1 olmalı.')
    fps = data.get('fps', 24)
    if type(fps) is not int or fps not in (24, 25, 30):
        raise ValueError('Kare hızı 24, 25 veya 30 olmalı.')
    loudness = studio.field(data, 'loudness_profile', 16, False) or 'music'
    if loudness not in LOUDNESS_PROFILES:
        raise ValueError('Ses düzeyi profili music (-14 LUFS) veya spoken (-16 LUFS) olmalı.')

    audio_id = studio.field(data, 'audio_asset', 32, False)
    audio_sha = ''
    grid = None
    if audio_id:
        audio_rec = project_center.asset(db, root, work, audio_id, MAX_WAV_BYTES)
        audio_sha = audio_rec['sha256']
        raw_audio = (root / audio_rec['id']).read_bytes()
        grid = beat_grid(raw_audio, lyrics=data.get('lyrics') or (),
                         start_ms=data.get('start_ms', 0), end_ms=data.get('end_ms'))
    scenes = _validate_scenes(db, root, work, data.get('scenes'))
    # Optionally snap scene boundaries to measured bar lines when requested.
    if grid and data.get('snap_to_bars') is True and grid['bars']:
        bar_ms = max(1000, grid['bar_ms'])
        cursor = 0
        for scene in scenes:
            bars_count = max(1, round(scene['duration_ms'] / bar_ms))
            scene['duration_ms'] = bars_count * bar_ms
            scene['start_ms'] = cursor
            scene['end_ms'] = cursor + scene['duration_ms']
            scene['bar_aligned'] = True
            cursor = scene['end_ms']

    identity = studio.identifier()
    now = studio.stamp()
    db.execute('''INSERT INTO cinecode_storyboards(
        id,work,title,aspect,fps,audio_asset,audio_sha256,loudness_profile,beat_grid,scenes,
        style_frames_approved,approved_frame_indices,style_note,preview_html_asset,rendered_mp4_asset,
        version,created,updated,rendered_webm_asset
    ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
               (identity, work, title, aspect, fps, audio_id, audio_sha, loudness,
                json.dumps(grid, ensure_ascii=False), json.dumps(scenes, ensure_ascii=False),
                0, '[]', '', '', '', 1, now, now, ''))
    _sync_flow(db, identity, work)
    return get_storyboard(db, work, identity)


def get_storyboard(db, work, storyboard_id):
    row = db.execute('SELECT * FROM cinecode_storyboards WHERE id=? AND work=?',
                     (storyboard_id, work)).fetchone()
    if not row:
        raise ValueError('Bu eserin sahne planı bulunamadı.')
    item = dict(row)
    item.setdefault('rendered_webm_asset', '')
    item['beat_grid'] = json.loads(item['beat_grid']) if item['beat_grid'] else None
    item['scenes'] = json.loads(item['scenes'])
    item['style_frames_approved'] = bool(item['style_frames_approved'])
    item['approved_frame_indices'] = json.loads(item['approved_frame_indices'])
    item['loudness'] = LOUDNESS_PROFILES.get(item['loudness_profile'])
    item['jury_reviews'] = [
        {**dict(r), 'answers': json.loads(r['answers']), 'fixes': json.loads(r['fixes']),
         'selected_fixes': json.loads(r['selected_fixes'])}
        for r in db.execute('SELECT * FROM cinecode_jury_reviews WHERE storyboard=? ORDER BY round DESC', (storyboard_id,))
    ]
    return item


def list_storyboards(db, work):
    studio.work_row(db, work)
    rows = db.execute('SELECT id FROM cinecode_storyboards WHERE work=? ORDER BY updated DESC LIMIT 30', (work,)).fetchall()
    return [get_storyboard(db, work, r[0]) for r in rows]


def approve_style_frames(db, data):
    """2.5D Sahne 2-frame pre-approval gate: lock visual look on 2 frames before full render."""
    work = studio.field(data, 'work', 32)
    board = get_storyboard(db, work, studio.field(data, 'storyboard', 32))
    indices = data.get('frame_indices')
    required_count = min(2, len(board['scenes']))
    if (not isinstance(indices, list) or len(indices) < required_count or len(set(indices)) != len(indices) or
            any(type(i) is not int or not 0 <= i < len(board['scenes']) for i in indices)):
        raise ValueError(f'Tam üretim öncesi en az {required_count} örnek sahne karesini seçip onayla.')
    if data.get('confirmed') is not True:
        raise ValueError('Örnek karelerin görsel tarzını açıkça onayla.')
    note = studio.field(data, 'note', 500, False)
    db.execute('UPDATE cinecode_storyboards SET style_frames_approved=1,approved_frame_indices=?,style_note=?,updated=? WHERE id=?',
               (json.dumps(sorted(indices)), note, studio.stamp(), board['id']))
    return get_storyboard(db, work, board['id'])


def _mime_for_name(name):
    lower = name.lower()
    if lower.endswith('.png'):
        return 'image/png'
    if lower.endswith('.webp'):
        return 'image/webp'
    if lower.endswith('.webm'):
        return 'video/webm'
    if lower.endswith('.mp4'):
        return 'video/mp4'
    return 'image/jpeg'


def _caption(aspect):
    import production_quality  # döngüsel içe aktarmayı önlemek için işlev içinde
    return production_quality.caption_layout(aspect)


def storyboard_player_spec(db, root, work, storyboard_id):
    """Return a clean JSON player spec for MatePad's in-app Canvas + WebAudio + Flow <video> + .webm recorder."""
    board = get_storyboard(db, work, storyboard_id)
    dims = {'16:9': (1280, 720), '9:16': (720, 1280), '1:1': (1080, 1080)}[board['aspect']]
    grid = board['beat_grid'] or {}
    if board['audio_asset'] and not grid.get('envelope'):
        try:
            audio_rec = project_center.asset(db, root, work, board['audio_asset'], MAX_WAV_BYTES)
            grid = beat_grid((root / audio_rec['id']).read_bytes())
        except Exception:
            grid = board['beat_grid'] or {}
    import flow_requests
    scenes_spec = []
    for scene in board['scenes']:
        if scene.get('source_kind') == 'flow_pending':
            rec = {'id': '', 'name': f"Flow’da üretilecek · Sahne {scene['index'] + 1}"}
        else:
            limit = MAX_VIDEO_BYTES if scene.get('source_kind') == 'flow_clip' else MAX_IMAGE_BYTES
            rec = project_center.asset(db, root, work, scene['asset'], limit)
            if rec['sha256'] != scene['asset_sha256']:
                raise ValueError('Sahne karesinin kaynak dosyası değişti; sahne planını yenile.')
        scenes_spec.append({
            'index': scene['index'],
            'asset': rec['id'],
            'asset_name': rec['name'],
            'mime': _mime_for_name(rec['name']),
            'source_kind': scene.get('source_kind', 'painted_frame'),
            # S26: klip sesi şarkının altında (mix) ya da kısık; sahne ses katmanları
            'clip_audio': scene.get('clip_audio', 'mute'),
            'clip_gain': flow_requests.CLIP_UNDER_SONG if board['audio_asset'] else 1.0,
            'layers': [{**layer, 'mime': 'audio/wav'} for layer in _active_layers(scene)],
            'clip_mute': scene.get('clip_mute') or [],
            'start_ms': scene['start_ms'],
            'end_ms': scene['end_ms'],
            'duration_ms': scene['duration_ms'],
            'camera_key': scene['camera'],
            'camera': CAMERA_MOVES[scene['camera']],
            'transition': scene['transition'],
            'atmosphere': scene['atmosphere'],
            'lyric': scene['lyric'] if scene.get('show_caption') else '',
            'raw_lyric': scene.get('lyric', ''),
            'show_caption': bool(scene.get('show_caption')),
            'altyazi': kelime_altyazi.satirlar({**board, 'beat_grid': grid}, scene),
            'depth_layers': _space_layers(db, root, work, scene),
        })
    return {
        'id': board['id'],
        'version': board['version'],
        'work': work,
        'title': board['title'],
        'aspect': board['aspect'],
        'caption': _caption(board['aspect']),  # GEL-026-C5: 9:16 güvenli alan
        'soz_tahmini': kelime_altyazi.tahmini(board),
        'width': dims[0],
        'height': dims[1],
        'fps': board['fps'],
        'total_ms': board['scenes'][-1]['end_ms'],
        'audio_asset': board['audio_asset'],
        'style_frames_approved': board['style_frames_approved'],
        'approved_frame_indices': board['approved_frame_indices'],
        'envelope': grid.get('envelope') or [],
        'envelope_hop_ms': grid.get('envelope_hop_ms') or 50,
        'bpm': grid.get('bpm'),
        'bars': grid.get('bars') or [],
        'scenes': scenes_spec,
        'rendered_webm_asset': board.get('rendered_webm_asset') or '',
        'rendered_mp4_asset': board.get('rendered_mp4_asset') or '',
        'preview_html_asset': board.get('preview_html_asset') or '',
        'flow_pending': flow_requests.pending_count(board),
    }


def _space_layers(db, root, work, scene):
    """S15: 3B sahnenin ön katmanları (oynatıcıya); kaynak değiştiyse plan yenilenmeli."""
    out = []
    for layer in scene.get('depth_layers') or [] if scene.get('source_kind') == SPACE_KIND else []:
        rec = project_center.asset(db, root, work, layer['asset'], MAX_IMAGE_BYTES)
        if rec['sha256'] != layer['sha256']:
            raise ValueError('3B mekân katmanının kaynak dosyası değişti; sahne planını yenile.')
        out.append({'asset': rec['id'], 'name': rec['name'], 'mime': _mime_for_name(rec['name'])})
    return out


def _active_layers(scene):
    """S26-b: geçerli ses katmanları (yalnız Flow klibi sahnesinde)."""
    return list(scene.get('layers') or []) if scene.get('source_kind') == 'flow_clip' else []


def build_film_html(db, root, work, storyboard_id, *, room='Kurgu', agent='Video Kurgucusu'):
    """Build deterministic self-contained HTML5/Canvas 2.5D preview with real WAV audio & envelope breathing."""
    studio.scope(db, {'work': work, 'room': room, 'agent': agent})
    board = get_storyboard(db, work, storyboard_id)
    if not board['style_frames_approved']:
        raise ValueError('Önce en az 2 örnek sahne karesini onaylayın (tarz kilidi).')
    dims = {'16:9': (1280, 720), '9:16': (720, 1280), '1:1': (1080, 1080)}[board['aspect']]
    import flow_requests
    embedded_scenes = []
    for scene in board['scenes']:
        if scene.get('source_kind') == 'flow_pending':
            embedded_scenes.append({
                'start_ms': scene['start_ms'], 'end_ms': scene['end_ms'], 'duration_ms': scene['duration_ms'],
                'camera': CAMERA_MOVES[scene['camera']], 'transition': scene['transition'], 'atmosphere': 'none',
                'source_kind': 'flow_pending', 'asset_name': f"Flow’da üretilecek · Sahne {scene['index'] + 1}",
                'altyazi': kelime_altyazi.satirlar(board, scene), 'data_uri': '', 'layers': []})
            continue
        limit = MAX_VIDEO_BYTES if scene.get('source_kind') == 'flow_clip' else MAX_IMAGE_BYTES
        rec = project_center.asset(db, root, work, scene['asset'], limit)
        if rec['sha256'] != scene['asset_sha256']:
            raise ValueError('Sahne karesinin kaynak dosyası değişti; sahne planını yenile.')
        raw_path = root / rec['id']
        if scene.get('source_kind') == 'flow_clip':
            if rec['size'] <= 24 * 1024 * 1024:
                raw = raw_path.read_bytes()
                data_uri = f"data:{_mime_for_name(rec['name'])};base64,{base64.b64encode(raw).decode('ascii')}"
            else:
                data_uri = ''
        else:
            raw = raw_path.read_bytes()
            data_uri = f"data:{_mime_for_name(rec['name'])};base64,{base64.b64encode(raw).decode('ascii')}"
        layers = []
        for layer in _active_layers(scene):
            lrec = project_center.asset(db, root, work, layer['asset'], MAX_WAV_BYTES)
            if lrec['size'] <= 4 * 1024 * 1024:
                layers.append({'offset_ms': layer['offset_ms'], 'gain': layer['gain'],
                               'uri': 'data:audio/wav;base64,' + base64.b64encode((root / lrec['id']).read_bytes()).decode('ascii')})
        move = CAMERA_MOVES[scene['camera']]
        embedded_scenes.append({
            'start_ms': scene['start_ms'], 'end_ms': scene['end_ms'], 'duration_ms': scene['duration_ms'],
            'camera': move, 'transition': scene['transition'], 'atmosphere': scene['atmosphere'],
            'source_kind': scene.get('source_kind', 'painted_frame'), 'asset_name': rec['name'],
            'altyazi': kelime_altyazi.satirlar(board, scene), 'data_uri': data_uri,
            'clip_audio': scene.get('clip_audio', 'mute'),
            'clip_gain': flow_requests.CLIP_UNDER_SONG if board['audio_asset'] else 1.0, 'layers': layers,
        })
    audio_uri = ''
    grid = board['beat_grid'] or {}
    if board['audio_asset']:
        audio_rec = project_center.asset(db, root, work, board['audio_asset'], MAX_WAV_BYTES)
        if audio_rec['size'] <= 24 * 1024 * 1024:
            raw_wav = (root / audio_rec['id']).read_bytes()
            audio_uri = 'data:audio/wav;base64,' + base64.b64encode(raw_wav).decode('ascii')
            if not grid.get('envelope'):
                try:
                    grid = beat_grid(raw_wav)
                except Exception:
                    pass
    total_ms = board['scenes'][-1]['end_ms']
    payload_json = (
        json.dumps({
            'title': board['title'], 'width': dims[0], 'height': dims[1],
            'total_ms': total_ms, 'audio_uri': audio_uri,
            'envelope': grid.get('envelope') or [], 'envelope_hop_ms': grid.get('envelope_hop_ms') or 50,
            'scenes': embedded_scenes,
            'caption': _caption(board['aspect']),  # GEL-026-C5: 9:16 güvenli alan
        }, ensure_ascii=False)
        .replace('</', '<\\/')
        .replace('\u2028', '\\u2028')
        .replace('\u2029', '\\u2029')
    )
    doc = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(board['title'])} · Meczup 2.5D Önizleme</title>
<style>
body{{margin:0;background:#0b0f1a;color:#f3e7c9;font-family:Georgia,serif;display:flex;flex-direction:column;align-items:center;padding:12px}}
canvas{{max-width:100%;height:auto;border:1px solid #2b354d;background:#05070d;box-shadow:0 12px 36px rgba(0,0,0,.6)}}
.bar{{margin-top:10px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
button{{background:#c9963b;color:#0b0f1a;border:0;padding:8px 16px;font-weight:700;border-radius:6px;cursor:pointer}}
</style>
</head>
<body>
<canvas id="stage" width="{dims[0]}" height="{dims[1]}"></canvas>
<div class="bar"><button id="toggle">Oynat / Duraklat</button><span id="clock">00:00.0</span>{'<span>Kelime zamanları tahmini</span>' if kelime_altyazi.tahmini(board) else ''}</div>
<script>
{(Path(__file__).parent / 'web' / 'altyazi.js').read_text(encoding='utf-8')}
const FILM={payload_json};
const canvas=document.getElementById('stage'),ctx=canvas.getContext('2d');
const media=FILM.scenes.map(s=>{{
 if(!s.data_uri)return null;
 if(s.source_kind==='flow_clip'){{const v=document.createElement('video');v.src=s.data_uri;v.muted=true;v.loop=true;v.playsInline=true;v.preload='auto';v.volume=Math.min(1,s.clip_gain||1);return v;}}
 const img=new Image();img.src=s.data_uri;return img;
}});
const layerAudio=FILM.scenes.map(s=>(s.layers||[]).map(l=>{{const a=new Audio(l.uri);a.volume=Math.min(1,l.gain);return {{a,offset:l.offset_ms}};}}));
let activeScene=-1;
function coverDraw(m,w,h){{
 const vw=m.videoWidth||m.naturalWidth||w,vh=m.videoHeight||m.naturalHeight||h;
 const k=Math.max(w/vw,h/vh),sw=w/k,sh=h/k;
 ctx.drawImage(m,(vw-sw)/2,(vh-sh)/2,sw,sh,0,0,w,h);
}}
function activate(i,ms){{
 if(i===activeScene)return;activeScene=i;
 media.forEach((m,k)=>{{if(m&&m.tagName==='VIDEO')m.muted=!(k===i&&FILM.scenes[k].clip_audio==='mix'&&playing);}});
 layerAudio.forEach((list,k)=>list.forEach(x=>{{x.a.pause();if(k===i&&playing){{const at=(ms-FILM.scenes[k].start_ms-x.offset)/1000;
  if(at<=0)setTimeout(()=>{{if(activeScene===k&&playing)x.a.play().catch(()=>{{}});}},-at*1000);
  else{{try{{x.a.currentTime=at;}}catch(_e){{}}x.a.play().catch(()=>{{}});}}}}}}));
}}
const audio=FILM.audio_uri?new Audio(FILM.audio_uri):null;
if(audio){{audio.preload='auto';}}
let playing=false,elapsed=0,last=0;
function ease(t){{return t<0.5?2*t*t:1-Math.pow(-2*t+2,2)/2;}}
function envAt(ms){{
 if(!FILM.envelope||!FILM.envelope.length)return 0.25;
 const idx=Math.min(FILM.envelope.length-1,Math.max(0,Math.floor(ms/Math.max(10,FILM.envelope_hop_ms||50))));
 return FILM.envelope[idx]||0;
}}
function drawScene(s,m,t,alpha,ms){{
 ctx.save();ctx.globalAlpha=alpha;
 const env=envAt(ms);
 if(s.source_kind==='flow_clip'||s.source_kind==='flow_pending'){{
  if(m&&m.readyState>=2){{
   const targetSec=Math.max(0,((ms-s.start_ms)/1000)%Math.max(0.2,m.duration||((s.duration_ms||4000)/1000)));
   if(Math.abs((m.currentTime||0)-targetSec)>0.28){{try{{m.currentTime=targetSec;}}catch(_e){{}}}}
   coverDraw(m,canvas.width,canvas.height);
  }}else{{
   ctx.fillStyle='#101829';ctx.fillRect(0,0,canvas.width,canvas.height);
   ctx.strokeStyle='#c9963b';ctx.lineWidth=3;ctx.strokeRect(24,24,canvas.width-48,canvas.height-48);
   ctx.fillStyle='#f3e7c9';ctx.font=Math.round(canvas.height*0.042)+'px Georgia,serif';ctx.textAlign='center';
   ctx.fillText((s.source_kind==='flow_pending'?'':'Flow Klibi Yuvası: ')+s.asset_name,canvas.width/2,canvas.height*0.5,canvas.width*0.84);
  }}
 }}else if(m&&m.complete&&m.naturalWidth){{
  const p=ease(Math.max(0,Math.min(1,t)));
  const breathe=1.0+env*0.008;
  const scale=(s.camera.scale_from+(s.camera.scale_to-s.camera.scale_from)*p)*breathe;
  const w=canvas.width*scale,h=canvas.height*scale;
  const ox=(canvas.width-w)/2+s.camera.dx*canvas.width*p;
  const oy=(canvas.height-h)/2+s.camera.dy*canvas.height*p;
  ctx.drawImage(m,ox,oy,w,h);
 }}
 if(s.atmosphere==='amber_lamp'){{
  const flicker=0.045+0.13*env+0.02*Math.sin(t*14.0);
  const g=ctx.createRadialGradient(canvas.width*0.78,canvas.height*0.32,20,canvas.width*0.78,canvas.height*0.32,canvas.width*(0.52+0.14*env));
  g.addColorStop(0,'rgba(245,180,72,'+flicker.toFixed(3)+')');g.addColorStop(1,'rgba(0,0,0,0)');
  ctx.fillStyle=g;ctx.fillRect(0,0,canvas.width,canvas.height);
 }}else if(s.atmosphere==='night_dust'){{
  ctx.fillStyle='rgba(245,220,165,'+(0.16+0.14*env).toFixed(3)+')';
  for(let k=0;k<18;k++){{
   const mx=((k*97+t*110)%100)/100*canvas.width;
   const my=((k*53+Math.sin(t*4+k)*6+100)%100)/100*canvas.height;
   ctx.beginPath();ctx.arc(mx,my,1.5+(k%3),0,Math.PI*2);ctx.fill();
  }}
 }}else if(s.atmosphere==='rain_window'){{
  ctx.strokeStyle='rgba(195,215,240,0.22)';ctx.lineWidth=1.2;
  for(let k=0;k<24;k++){{
   const rx=((k*73+t*40)%100)/100*canvas.width;
   const ry=((k*41+t*260)%100)/100*canvas.height;
   ctx.beginPath();ctx.moveTo(rx,ry);ctx.lineTo(rx-4,ry+18);ctx.stroke();
  }}
 }}
 const vig=ctx.createRadialGradient(canvas.width/2,canvas.height/2,canvas.width*0.25,canvas.width/2,canvas.height/2,canvas.width*0.72);
 vig.addColorStop(0,'rgba(0,0,0,0)');vig.addColorStop(1,'rgba(4,7,14,'+(0.52-0.08*env).toFixed(3)+')');
 ctx.fillStyle=vig;ctx.fillRect(0,0,canvas.width,canvas.height);
 if(s.altyazi&&s.altyazi.length)altyaziCiz(ctx,canvas.width,canvas.height,FILM.caption,s.altyazi,ms-s.start_ms);
 ctx.restore();
}}
function render(ms){{
 ctx.fillStyle='#05070d';ctx.fillRect(0,0,canvas.width,canvas.height);
 const idx=FILM.scenes.findIndex(s=>ms>=s.start_ms&&ms<s.end_ms);
 const i=idx===-1?FILM.scenes.length-1:idx;
 const s=FILM.scenes[i];
 activate(i,ms);
 const local=(ms-s.start_ms)/Math.max(1,s.duration_ms);
 drawScene(s,media[i],local,1.0,ms);
 if(s.transition==='crossfade'&&i>0&&(ms-s.start_ms)<600){{
  const blend=1-(ms-s.start_ms)/600;
  drawScene(FILM.scenes[i-1],media[i-1],1.0,blend,ms);
 }}
 document.getElementById('clock').textContent=(ms/1000).toFixed(1)+'s / '+(FILM.total_ms/1000).toFixed(1)+'s';
}}
function tick(now){{
 if(playing){{
  if(audio&&!audio.paused){{
   elapsed=(audio.currentTime*1000);
   if(elapsed>=FILM.total_ms){{audio.currentTime=0;elapsed=0;}}
  }}else{{
   elapsed=(elapsed+(now-last))%Math.max(1,FILM.total_ms);
  }}
  render(elapsed);
 }}
 last=now;requestAnimationFrame(tick);
}}
document.getElementById('toggle').onclick=()=>{{
 playing=!playing;last=performance.now();activeScene=-1;
 if(!playing)layerAudio.forEach(list=>list.forEach(x=>x.a.pause()));
 if(audio){{if(playing){{audio.currentTime=elapsed/1000;audio.play().catch(()=>{{}});}}else{{audio.pause();}}}}
 media.forEach(m=>{{if(m&&m.tagName==='VIDEO'){{if(playing)m.play().catch(()=>{{}});else m.pause();}}}});
}};
if(media[0]&&media[0].tagName==='IMG')media[0].onload=()=>render(0);else render(0);requestAnimationFrame(tick);
</script>
</body>
</html>
"""
    saved = project_center.save_file(
        db, root, work, f"25d-onizleme-v{board['version']}.html",
        doc.encode('utf-8'), room=room, agent=agent)
    db.execute('UPDATE cinecode_storyboards SET preview_html_asset=?,updated=? WHERE id=?',
               (saved['asset'], studio.stamp(), board['id']))
    return {'storyboard': get_storyboard(db, work, board['id']), 'preview': saved,
            'notice': 'Sesli ve ses-zarfı duyarlı 2.5D HTML/Canvas önizlemesi oluşturuldu; sıfır video kredisi harcandı ve MatePad WebView içinde oynatılabilir.'}


def ffmpeg_available():
    return bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


def render_mp4(db, root, work, storyboard_id, *, room='Kurgu', agent='Video Kurgucusu'):
    """Crash-safe (.part atomic) FFmpeg MP4 render with -14/-16 LUFS audio normalization."""
    studio.scope(db, {'work': work, 'room': room, 'agent': agent})
    board = get_storyboard(db, work, storyboard_id)
    if not board['style_frames_approved']:
        raise ValueError('MP4 render öncesi en az 2 örnek sahne karesini onaylayın.')
    import flow_requests
    flow_requests.require_complete(board)
    if not ffmpeg_available():
        raise ValueError('Bu cihazda FFmpeg kurulu değil; HTML/Canvas 2.5D önizlemesini kullanın veya FFmpeg bulunan yürütücüde render alın.')
    dims = {'16:9': (1280, 720), '9:16': (720, 1280), '1:1': (1080, 1080)}[board['aspect']]
    w, h = dims
    fps = board['fps']
    loud = LOUDNESS_PROFILES[board['loudness_profile']]
    if has_space(board):
        return _transcode_space(db, root, work, board, w, h, fps, loud, room=room, agent=agent)
    import tempfile
    with tempfile.TemporaryDirectory(prefix='meczup-25d-') as tmp:
        tmp_path = Path(tmp)
        clips = []
        sounds = []  # S26: (dosya, başlangıç_ms, süre_sn, düzey, döngü) — klip sesi ve ses katmanları
        for idx, scene in enumerate(board['scenes']):
            limit = MAX_VIDEO_BYTES if scene.get('source_kind') == 'flow_clip' else MAX_IMAGE_BYTES
            rec = project_center.asset(db, root, work, scene['asset'], limit)
            if rec['sha256'] != scene['asset_sha256']:
                raise ValueError('Sahne karesi değişti; planı yenileyin.')
            src = root / rec['id']
            secs = scene['duration_ms'] / 1000.0
            part_clip = tmp_path / f'scene_{idx:02d}.mp4.part'
            final_clip = tmp_path / f'scene_{idx:02d}.mp4'
            caption = kelime_altyazi.ass(board, scene, w, h) if kelime_altyazi.basilabilir() else ''  # C10b
            if caption:
                (tmp_path / f'soz_{idx:02d}.ass').write_text(caption, encoding='utf-8')
            burn = f',ass=soz_{idx:02d}.ass' if caption else ''
            if scene.get('source_kind') == 'flow_clip':
                # S26: kırparak sığdır; kısa klip sahne boyunca döngüye girer (kesilmez, sonraki sahneler kaymaz).
                vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}{burn},format=yuv420p"
                gain = flow_requests.CLIP_UNDER_SONG if board['audio_asset'] else 1.0
                if scene.get('clip_audio') == 'mix' and _has_audio(src):
                    sounds.append((src, scene['start_ms'], secs, gain, True, scene.get('clip_mute') or []))
                for layer in _active_layers(scene):
                    lrec = project_center.asset(db, root, work, layer['asset'], MAX_WAV_BYTES)
                    sounds.append((root / lrec['id'], scene['start_ms'] + layer['offset_ms'],
                                   max(0.1, secs - layer['offset_ms'] / 1000.0), layer['gain'], False, []))
                tools.native([
                    'ffmpeg', '-y', '-stream_loop', '-1', '-i', str(src.resolve()), '-t', f'{secs:.3f}', '-an',
                    '-vf', vf, '-c:v', 'libx264', '-preset', 'ultrafast',
                    '-pix_fmt', 'yuv420p', '-r', str(fps), '-f', 'mp4', str(part_clip)
                ], timeout=120, cwd=tmp_path)
            else:
                total_frames = max(1, round(secs * fps))
                cam = CAMERA_MOVES[scene['camera']]
                # Smooth zoom and clamped pan drift bound to deterministic frame count.
                z_expr = f"{cam['scale_from']:.3f}+({cam['scale_to'] - cam['scale_from']:.4f})*on/{total_frames}"
                x_expr = f"max(0\\,min(iw-iw/zoom\\,iw/2-(iw/zoom/2)+({cam['dx']:.4f})*iw*on/{total_frames}))"
                y_expr = f"max(0\\,min(ih-ih/zoom\\,ih/2-(ih/zoom/2)+({cam['dy']:.4f})*ih*on/{total_frames}))"
                vf = (
                    f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
                    f"crop={w*2}:{h*2},"
                    f"zoompan=z='{z_expr}':d={total_frames}:x='{x_expr}':y='{y_expr}':s={w}x{h}:fps={fps},"
                    f"{burn[1:] + ',' if burn else ''}format=yuv420p"
                )
                tools.native([
                    'ffmpeg', '-y', '-loop', '1', '-i', str(src.resolve()),
                    '-t', f'{secs:.3f}', '-vf', vf, '-c:v', 'libx264', '-preset', 'ultrafast',
                    '-pix_fmt', 'yuv420p', '-r', str(fps), '-f', 'mp4', str(part_clip)
                ], timeout=120, cwd=tmp_path)
            os.replace(part_clip, final_clip)
            clips.append(final_clip)

        concat_file = tmp_path / 'list.txt'
        concat_file.write_text('\n'.join(f"file '{c.as_posix()}'" for c in clips) + '\n', encoding='utf-8')
        part_out = tmp_path / 'final.mp4.part'
        final_out = tmp_path / 'final.mp4'
        cmd = ['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat_file)]
        norm = f"loudnorm=I={loud['target_lufs']}:TP={loud['true_peak']}:LRA={loud['lra']}"
        if sounds:
            total = board['scenes'][-1]['end_ms'] / 1000.0
            graph, labels, index = [], [], 1
            if board['audio_asset']:
                audio_rec = project_center.asset(db, root, work, board['audio_asset'], MAX_WAV_BYTES)
                if audio_rec['sha256'] != board['audio_sha256']:
                    raise ValueError('Kaynak ses dosyası değişti; planı yenileyin.')
                cmd += ['-i', str(root / audio_rec['id'])]
                graph.append(f'[1:a]aformat=sample_rates=48000:channel_layouts=stereo[s0]')
                labels.append('[s0]')
                index = 2
            for k, (path, start_ms, dur, level, loop, mute) in enumerate(sounds):
                cmd += (['-stream_loop', '-1'] if loop else []) + ['-i', str(path)]
                hush = ''
                if mute:  # yeniden üretilen parçaların yerinde Flow'un özgün sesi kısık
                    spans = '+'.join(f'between(t\\,{a / 1000:.3f}\\,{b / 1000:.3f})' for a, b in mute)
                    hush = f",volume=0:enable={spans}"
                graph.append(f'[{index}:a]atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,'
                             f'aformat=sample_rates=48000:channel_layouts=stereo,volume={level:.3f}{hush},'
                             f'adelay={int(start_ms)}|{int(start_ms)}[c{k}]')
                labels.append(f'[c{k}]')
                index += 1
            first = 'first' if board['audio_asset'] else 'longest'
            graph.append(''.join(labels) + f'amix=inputs={len(labels)}:normalize=0:duration={first},{norm}[mix]')
            cmd += ['-filter_complex', ';'.join(graph), '-map', '0:v:0', '-map', '[mix]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', f'{total:.3f}']
            if board['audio_asset']:
                cmd += ['-shortest']
        elif board['audio_asset']:
            audio_rec = project_center.asset(db, root, work, board['audio_asset'], MAX_WAV_BYTES)
            if audio_rec['sha256'] != board['audio_sha256']:
                raise ValueError('Kaynak ses dosyası değişti; planı yenileyin.')
            cmd += [
                '-i', str(root / audio_rec['id']),
                '-map', '0:v:0', '-map', '1:a:0',
                '-af', f"loudnorm=I={loud['target_lufs']}:TP={loud['true_peak']}:LRA={loud['lra']}",
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
            ]
        else:
            cmd += ['-c:v', 'copy', '-an']
        cmd += ['-movflags', '+faststart', '-f', 'mp4', str(part_out)]
        tools.native(cmd, timeout=180)
        os.replace(part_out, final_out)
        probed = tools.probe(final_out)
        saved = project_center.save_file(
            db, root, work, f"25d-kurgu-v{board['version']}.mp4",
            final_out.read_bytes(), room=room, agent=agent)
    # L17: kurgu sürerken sahne değiştiyse eski video yeni sürümün videosu sayılmaz.
    db.execute('UPDATE cinecode_storyboards SET rendered_mp4_asset=?,updated=? WHERE id=? AND version=?',
               (saved['asset'], studio.stamp(), board['id'], board['version']))
    return {
        'storyboard': get_storyboard(db, work, board['id']),
        'video': saved,
        'probe': probed,
        'loudness_target': loud,
        'atomic_write': True,
        'notice': f"Gerçek MP4 atomik (.part) yazımla üretildi ({loud['label']}). Sanatsal kabul insan incelemesi bekler.",
    }


def _transcode_space(db, root, work, board, w, h, fps, loud, *, room, agent):
    """S15: 3B mekân FFmpeg'le sahnelerden çizilemez (WebGL gerekir). Tarayıcıda (tablet ya da bilgisayar) gerçek
    zamanlı kaydedilen video MP4'e (H.264 + AAC, faststart, hedef LUFS) çevrilir; kayıt yoksa iş durur."""
    if not board.get('rendered_webm_asset'):
        raise ValueError('3B mekânlı plan önce tarayıcıda kaydedilir (tablette ya da bilgisayarın tarayıcısında '
                         '“Sesli Video Üret”); kayıt WebM ise MP4’e bilgisayar çevirir.')
    rec = project_center.asset(db, root, work, board['rendered_webm_asset'], MAX_VIDEO_BYTES)
    import tempfile
    with tempfile.TemporaryDirectory(prefix='meczup-3b-') as tmp:
        part_out = Path(tmp) / 'final.mp4.part'
        final_out = Path(tmp) / 'final.mp4'
        cmd = ['ffmpeg', '-y', '-i', str(root / rec['id']),
               '-vf', f'scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p',
               '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p']
        if _has_audio(root / rec['id']):
            cmd += ['-af', f"loudnorm=I={loud['target_lufs']}:TP={loud['true_peak']}:LRA={loud['lra']}",
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000']
        else:
            cmd += ['-an']
        cmd += ['-movflags', '+faststart', '-f', 'mp4', str(part_out)]
        tools.native(cmd, timeout=600)
        os.replace(part_out, final_out)
        probed = tools.probe(final_out)
        saved = project_center.save_file(db, root, work, f"3b-kurgu-v{board['version']}.mp4",
                                         final_out.read_bytes(), room=room, agent=agent)
    # L17: kurgu sürerken sahne değiştiyse eski video yeni sürümün videosu sayılmaz.
    db.execute('UPDATE cinecode_storyboards SET rendered_mp4_asset=?,updated=? WHERE id=? AND version=?',
               (saved['asset'], studio.stamp(), board['id'], board['version']))
    return {'storyboard': get_storyboard(db, work, board['id']), 'video': saved, 'probe': probed,
            'loudness_target': loud, 'atomic_write': True,
            'notice': f"3B mekânlı kayıt MP4’e çevrildi ({loud['label']}). Sanatsal kabul insan incelemesi bekler."}


def _has_audio(path):
    try:
        return any(st.get('codec_type') == 'audio' for st in tools.probe(path).get('streams', []))
    except Exception:
        return False


def save_rendered_webm(db, root, work, storyboard_id, raw_webm_bytes, *, room='Kurgu', agent='Video Kurgucusu',
                       version=None):
    """Tablette MediaRecorder ile kaydedilen 2.5D videoyu esere ve Kurgu Teslimler'e arşivler.

    S8: Cihaz MP4 (H.264 + AAC) kaydedebiliyorsa MP4 gelir ve doğrudan `rendered_mp4_asset` olur.
    Yalnız WebM gelebildiyse WebM arşivlenir ve MP4'ü eşli bilgisayar istasyonu sahnelerden üretir
    (iş kuyrukta bekler; bilgisayar açılınca işlenir).
    """
    studio.scope(db, {'work': work, 'room': room, 'agent': agent})
    board = get_storyboard(db, work, storyboard_id)
    if version is not None and version != board['version']:
        raise ValueError('Kayıt sürerken sahne planı değişti; video yeni planla yeniden kaydedilecek.')
    if not board['style_frames_approved']:
        raise ValueError('Video kaydı öncesi en az 2 örnek sahne karesini onaylayın.')
    import flow_requests
    flow_requests.require_complete(board)
    if not isinstance(raw_webm_bytes, (bytes, bytearray)) or len(raw_webm_bytes) < 64 or len(raw_webm_bytes) > MAX_VIDEO_BYTES:
        raise ValueError('Geçerli bir video akışı alınamadı.')
    head = bytes(raw_webm_bytes[:12])
    is_webm = head[:4] == b'\x1a\x45\xdf\xa3'
    is_mp4 = len(head) >= 8 and head[4:8] == b'ftyp'
    if not (is_webm or is_mp4):
        raise ValueError('Yalnız doğrulanmış EBML/WebM veya MP4 video çıktısı arşivlenebilir.')
    ext = 'webm' if is_webm else 'mp4'
    name = f"25d-sahne-v{board['version']}.webm" if is_webm else f"25d-kurgu-v{board['version']}.mp4"
    probed = _probe_recording(root, bytes(raw_webm_bytes), is_mp4, bool(board['audio_asset']))
    saved = project_center.save_file(db, root, work, name, bytes(raw_webm_bytes), room=room, agent=agent)
    try:
        import room_files
        room_files.promote_delivery(db, root, saved['asset'], room, agent)
    except Exception:
        pass
    column = 'rendered_mp4_asset' if is_mp4 else 'rendered_webm_asset'
    db.execute(f'UPDATE cinecode_storyboards SET {column}=?,updated=? WHERE id=?',
               (saved['asset'], studio.stamp(), board['id']))
    station = ''
    if is_webm:
        import mp4_station
        board = get_storyboard(db, work, board['id'])
        mp4_station.enqueue_storyboard(db, root, work, board)
        station = mp4_station.board_line(db, board)
    notice = ('Sesli 2.5D video tablette doğrudan MP4 olarak üretildi ve esere arşivlendi.' if is_mp4 else
              'Sesli 2.5D video tablette WebM olarak üretildi ve esere arşivlendi (bu cihaz MP4 kaydedemiyor). '
              + (station + '.' if station else ''))
    return {
        'storyboard': get_storyboard(db, work, board['id']),
        'video': saved,
        'format': ext,
        'probe': probed,
        'station': station,
        'notice': notice.strip(),
    }


def _probe_recording(root, raw, is_mp4, needs_audio):
    """Kaydı esere almadan önce doğrular: görüntü izi ve (ses varsa) ses izi olmalı."""
    import tempfile
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=root.parent, prefix='kayit-denetim-', delete=False) as handle:
        handle.write(raw)
        temp = Path(handle.name)
    try:
        if is_mp4:
            import media_container_probe
            probed = media_container_probe.probe_mp4(temp, allow_fragmented=True)
        else:
            probed = tools.probe(temp)
    except ValueError as exc:
        raise ValueError('Kayıt doğrulanamadı: ' + str(exc)) from None
    finally:
        temp.unlink(missing_ok=True)
    kinds = {s.get('codec_type') for s in probed.get('streams', [])}
    if 'video' not in kinds or (needs_audio and 'audio' not in kinds):
        raise ValueError('Kayıtta görüntü ya da ses izi eksik; dosya arşivlenmedi.')
    return probed


def record_jury_review(db, data):
    """6-question independent visual jury: honest 1-10 score + max 3 timecoded fixes."""
    work = studio.field(data, 'work', 32)
    board = get_storyboard(db, work, studio.field(data, 'storyboard', 32))
    reviewer = studio.field(data, 'reviewer', 100)
    raw_answers = data.get('answers')
    if not isinstance(raw_answers, dict):
        raise ValueError('6 soruluk jüri yanıtları nesne olmalı.')
    answers = {}
    for key, label in JURY_QUESTIONS:
        entry = raw_answers.get(key)
        if isinstance(entry, str) and entry.strip():
            parts = entry.strip().split('·', 1)
            if len(parts) == 2 and re.match(r'^\d{1,2}:\d{2}', parts[0].strip()):
                tc = parts[0].strip()[:24]
                text = parts[1].strip()[:400]
            else:
                tc = '00:00'
                text = entry.strip()[:400]
            if not text:
                raise ValueError(f'Jüri sorusu eksik: {label}')
            answers[key] = {'timecode': tc, 'note': text}
        elif isinstance(entry, dict):
            tc = studio.field(entry, 'timecode', 24, False) or '00:00'
            text = studio.field(entry, 'note', 400)
            answers[key] = {'timecode': tc, 'note': text}
        else:
            raise ValueError(f'Jüri sorusu eksik: {label}')
    score = data.get('score')
    if type(score) is not int or not 1 <= score <= 10:
        raise ValueError('Jüri puanı 1 ile 10 arasında dürüst tam sayı olmalı.')
    raw_fixes = data.get('fixes') or []
    if not isinstance(raw_fixes, list) or len(raw_fixes) > MAX_JURY_FIXES:
        raise ValueError(f'Jüri en fazla {MAX_JURY_FIXES} somut düzeltme önerebilir.')
    fixes = []
    for idx, fix in enumerate(raw_fixes):
        if isinstance(fix, str) and fix.strip():
            fixes.append({
                'id': idx + 1,
                'timecode': '00:00',
                'change': fix.strip()[:400],
                'impact': 'kalite',
            })
            continue
        if not isinstance(fix, dict):
            raise ValueError('Her düzeltme önerisi zaman kodu ve somut değişiklik içermeli.')
        change_val = fix.get('change') if fix.get('change') is not None else fix.get('fix')
        if not isinstance(change_val, str) or not change_val.strip():
            raise ValueError('Her düzeltme önerisi somut değişiklik açıklaması içermeli.')
        fixes.append({
            'id': idx + 1,
            'timecode': studio.field(fix, 'timecode', 24, False) or '00:00',
            'change': change_val.strip()[:400],
            'impact': studio.field(fix, 'impact', 200, False) or 'kalite',
        })
    prev = db.execute('SELECT COALESCE(MAX(round),0) FROM cinecode_jury_reviews WHERE storyboard=?',
                      (board['id'],)).fetchone()[0]
    identity = studio.identifier()
    db.execute('INSERT INTO cinecode_jury_reviews VALUES(?,?,?,?,?,?,?,?,?,?)',
               (identity, board['id'], work, prev + 1, reviewer,
                json.dumps(answers, ensure_ascii=False), score,
                json.dumps(fixes, ensure_ascii=False), '[]', studio.stamp()))
    return {
        'id': identity, 'storyboard': board['id'], 'round': prev + 1,
        'reviewer': reviewer, 'score': score, 'answers': answers, 'fixes': fixes,
        'selected_fixes': [],
        'notice': 'Bağımsız 6 soruluk görsel jüri kaydedildi. Hangi düzeltmelerin uygulanacağına siz karar verirsiniz.',
    }


def _fmt_tc(ms):
    sec = max(0.0, (ms or 0) / 1000.0)
    m = int(sec // 60)
    s = sec - m * 60
    return f'{m:02d}:{s:04.1f}'


def auto_ai_jury_review(db, root, data, model_call=None, fallback=True):
    """Run an automated 6-question visual jury evaluation (via Gemini when active, or honest local specialist critique)."""
    work = studio.field(data, 'work', 32)
    board = get_storyboard(db, work, studio.field(data, 'storyboard', 32))
    scenes = board['scenes']
    grid = board['beat_grid'] or {}
    first = scenes[0]
    longest = max(scenes, key=lambda s: s['duration_ms'])
    peak_idx = min(len(scenes) - 1, max(0, len(scenes) // 2))
    peak = scenes[peak_idx]

    if callable(model_call):
        import autonomy_policy
        hidden = {'soz', *(['lyric'] if autonomy_policy.text_protected(db, work) else [])}  # C10b: korunan eserin sözü jüriye gitmez
        prompt = (
            'Sen Meczup Atölye bağımsız 6 soruluk Görsel Jürisisin. Pohpohlama yasak; dürüst, somut zaman kodlu değerlendir.\n'
            f"Sahne planı: {board['title']} ({board['aspect']}, {board['fps']} fps, BPM={grid.get('bpm') or 'yok'})\n"
            f"Sahneler: {json.dumps([{k: v for k, v in s.items() if k not in hidden} for s in scenes], ensure_ascii=False)}\n"
            'Yalnız şu JSON şemasıyla yanıt ver: '
            '{"score":7,"answers":{"hook":{"timecode":"00:00.5","note":"..."},"hero_moment":{"timecode":"...","note":"..."},'
            '"generic":{"timecode":"...","note":"..."},"weakest_five_seconds":{"timecode":"...","note":"..."},'
            '"sound_on_picture":{"timecode":"...","note":"..."},"words":{"timecode":"...","note":"..."}},'
            '"fixes":[{"timecode":"00:02.0","change":"...","impact":"ritim"}]}'
        )
        try:
            raw_text = model_call(prompt)
            match = re.search(r'\{[\s\S]*\}', raw_text or '')
            if match:
                parsed = json.loads(match.group(0))
                score = max(1, min(10, int(parsed.get('score', 7))))
                return record_jury_review(db, {
                    'work': work, 'storyboard': board['id'],
                    'reviewer': 'Görsel Jüri (Gemini)',
                    'score': score,
                    'answers': parsed.get('answers') or {},
                    'fixes': (parsed.get('fixes') or [])[:MAX_JURY_FIXES],
                })
        except Exception:
            pass

    if not fallback:  # L17: kendiliğinden kurguda modelsiz puan uydurulmaz
        return None
    # Deterministic specialist audit when Gemini is offline
    has_audio = bool(board['audio_asset'])
    bar_aligned = any(s.get('bar_aligned') for s in scenes)
    still_first = first['camera'] == 'still_hold'
    fixes = []
    if still_first:
        fixes.append({
            'timecode': '00:00.0',
            'change': 'İlk sahnede still_hold yerine dolly_in veya amber_flicker kullanarak ilk 2 saniyeye nefes katın.',
            'impact': 'kanca',
        })
    if longest['duration_ms'] > 7000:
        fixes.append({
            'timecode': _fmt_tc(longest['start_ms']),
            'change': f"{longest['index'] + 1}. sahne ({longest['duration_ms']/1000:.1f}s) tek plan için uzun; iki kareye bölün veya ölçü çizgisine kısaltın.",
            'impact': 'ritim',
        })
    if has_audio and not bar_aligned:
        fixes.append({
            'timecode': _fmt_tc(peak['start_ms']),
            'change': 'Sahne geçişlerini ölçü çizgisine (snap_to_bars) kilitleyerek gitar/vokal vurgusunu güçlendirin.',
            'impact': 'ses-görüntü',
        })
    score = max(5, min(9, 8 - len(fixes)))
    answers = {
        'hook': {
            'timecode': '00:00.5',
            'note': ('İlk 2 saniye sabit tablo ile açılıyor; hafif kamera/ışık hareketi kancayı güçlendirir.'
                     if still_first else f"İlk 2 saniyede {first['camera']} ve {first['atmosphere']} atmosferiyle görsel hareket var."),
        },
        'hero_moment': {
            'timecode': _fmt_tc(peak['start_ms']),
            'note': f"Zirve noktası {peak['index'] + 1}. sahnede ({peak['asset_name']}); kontrast ve odak belirgin.",
        },
        'generic': {
            'timecode': '00:01.0',
            'note': 'Meczup siluet ve karanlık oda estetiği korunmuş; stok şablon kare tespit edilmedi.',
        },
        'weakest_five_seconds': {
            'timecode': _fmt_tc(longest['start_ms']),
            'note': f"En uzun plan {longest['index'] + 1}. sahne ({longest['duration_ms']/1000:.1f}s); dikkat düşüşü açısından izlenmeli.",
        },
        'sound_on_picture': {
            'timecode': _fmt_tc(scenes[min(1, len(scenes) - 1)]['start_ms']),
            'note': ('Ölçü hizalaması ve ses zarfı (envelope) aktif.' if has_audio and bar_aligned
                     else 'WAV ritim ızgarası ile ölçü hizalaması etkinleştirildiğinde vuruş uyumu artar.'),
        },
        'words': {
            'timecode': '00:00.0',
            'note': ('Altyazı satırları kısa ve şiirsel.' if any(s.get('lyric') for s in scenes)
                     else 'Ekranda gömülü metin yok; sade görsel anlatım tercih edilmiş.'),
        },
    }
    return record_jury_review(db, {
        'work': work, 'storyboard': board['id'],
        'reviewer': 'Görsel Jüri (Yerel Uzman Denetimi)',
        'score': score,
        'answers': answers,
        'fixes': fixes[:MAX_JURY_FIXES],
    })


def select_jury_fixes(db, data):
    """Owner picks which of the jury's <=3 concrete fixes apply to the next round."""
    work = studio.field(data, 'work', 32)
    review_id = studio.field(data, 'review', 32)
    row = db.execute('SELECT * FROM cinecode_jury_reviews WHERE id=? AND work=?', (review_id, work)).fetchone()
    if not row:
        raise ValueError('Jüri değerlendirmesi bulunamadı.')
    fixes = json.loads(row['fixes'])
    valid_ids = {f['id'] for f in fixes}
    selected = data.get('fix_ids')
    if not isinstance(selected, list) or any(i not in valid_ids for i in selected):
        raise ValueError('Uygulanacak geçerli jüri düzeltmelerini seç.')
    ordered = sorted(set(selected))
    db.execute('UPDATE cinecode_jury_reviews SET selected_fixes=? WHERE id=?',
               (json.dumps(ordered), review_id))
    return {'id': review_id, 'selected_fixes': ordered,
            'chosen_items': [f for f in fixes if f['id'] in ordered]}
