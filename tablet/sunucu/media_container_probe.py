"""Pure-Python media container duration & stream inspector for MatePad / Chaquopy.

When `ffprobe` is not bundled on Android, Meczup Atölye still needs honest,
deterministic duration (`duration_ms`) and stream presence (`audio` / `video`)
checks for MP4 (`ISO BMFF`), WebM/Matroska (`EBML`), WAV (`RIFF`), and MP3
(`MPEG-1/2 Layer III` with optional `ID3v2` and `Xing`/`Info` headers).

No external dependencies; reads bounded headers/boxes without loading multi-hundred-MB
video payloads into RAM.
"""
import os
from pathlib import Path
import struct
import wave


# MP4 / ISO-BMFF container box types that hold nested child boxes
_MP4_CONTAINERS = {b'moov', b'trak', b'mdia', b'minf', b'stbl', b'edts', b'udta'}

# MPEG Audio Layer III bitrates (kbps) for (version_id, bitrate_index)
# version_id: 3 = MPEG-1, 2 = MPEG-2, 0 = MPEG-2.5
_MP3_BITRATES_V1 = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
_MP3_BITRATES_V2 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
_MP3_SAMPLERATES = {
    3: (44100, 48000, 32000, 0),  # MPEG-1
    2: (22050, 24000, 16000, 0),  # MPEG-2
    0: (11025, 12000, 8000, 0),   # MPEG-2.5
}


def probe_wav(path):
    with wave.open(str(path), 'rb') as w:
        rate = w.getframerate()
        frames = w.getnframes()
        channels = w.getnchannels()
        if rate <= 0 or frames <= 0:
            raise ValueError('WAV süresi okunamadı.')
        dur = frames / float(rate)
        return {
            'streams': [{'codec_type': 'audio', 'codec_name': 'pcm', 'sample_rate': str(rate), 'channels': channels}],
            'format': {'format_name': 'wav', 'duration': f'{dur:.6f}'},
            'duration_ms': round(dur * 1000),
            'probe_engine': 'pure_python_wav',
        }


def _iter_mp4_boxes(fh, start, end):
    pos = start
    while pos + 8 <= end:
        fh.seek(pos)
        hdr = fh.read(8)
        if len(hdr) < 8:
            break
        size, box_type = struct.unpack('>I4s', hdr)
        header_len = 8
        if size == 1:
            ext = fh.read(8)
            if len(ext) < 8:
                break
            size = struct.unpack('>Q', ext)[0]
            header_len = 16
        elif size == 0:
            size = end - pos
        if size < header_len or pos + size > end:
            break
        yield box_type, pos + header_len, pos + size
        pos += size


def probe_mp4(path, allow_fragmented=False):
    """allow_fragmented: tarayıcı MediaRecorder MP4'ü (parçalı, mvhd süresi 0) için izler yeterli."""
    total_size = os.path.getsize(path)
    if total_size < 16:
        raise ValueError('MP4 başlığı çok kısa.')
    duration_sec = 0.0
    streams = []
    saw_ftyp_or_moov = False

    def walk(fh, start, end, depth=0):
        nonlocal duration_sec, saw_ftyp_or_moov
        if depth > 8:
            return
        for box_type, body_start, box_end in _iter_mp4_boxes(fh, start, end):
            if box_type in (b'ftyp', b'moov'):
                saw_ftyp_or_moov = True
            if box_type == b'mvhd':
                fh.seek(body_start)
                data = fh.read(min(32, box_end - body_start))
                if len(data) >= 20:
                    version = data[0]
                    if version == 1 and len(data) >= 32:
                        timescale = struct.unpack('>I', data[20:24])[0]
                        dur_units = struct.unpack('>Q', data[24:32])[0]
                    else:
                        timescale = struct.unpack('>I', data[12:16])[0]
                        dur_units = struct.unpack('>I', data[16:20])[0]
                    if timescale > 0 and dur_units > 0 and dur_units != 0xFFFFFFFF:
                        duration_sec = max(duration_sec, dur_units / float(timescale))
            elif box_type == b'mdhd':
                fh.seek(body_start)
                data = fh.read(min(32, box_end - body_start))
                if len(data) >= 20:
                    version = data[0]
                    if version == 1 and len(data) >= 32:
                        timescale = struct.unpack('>I', data[20:24])[0]
                        dur_units = struct.unpack('>Q', data[24:32])[0]
                    else:
                        timescale = struct.unpack('>I', data[12:16])[0]
                        dur_units = struct.unpack('>I', data[16:20])[0]
                    if timescale > 0 and dur_units > 0 and dur_units != 0xFFFFFFFF:
                        duration_sec = max(duration_sec, dur_units / float(timescale))
            elif box_type == b'hdlr':
                fh.seek(body_start)
                data = fh.read(min(16, box_end - body_start))
                if len(data) >= 12:
                    handler = data[8:12]
                    if handler == b'vide':
                        streams.append({'codec_type': 'video', 'codec_name': 'mp4_video'})
                    elif handler == b'soun':
                        streams.append({'codec_type': 'audio', 'codec_name': 'mp4_audio'})
            elif box_type in _MP4_CONTAINERS:
                walk(fh, body_start, box_end, depth + 1)

    with open(path, 'rb') as fh:
        walk(fh, 0, total_size)

    if allow_fragmented and saw_ftyp_or_moov and streams and duration_sec <= 0:
        return {'streams': streams, 'format': {'format_name': 'mov,mp4,m4a', 'duration': ''},
                'duration_ms': None, 'fragmented': True, 'probe_engine': 'pure_python_mp4'}
    if not saw_ftyp_or_moov or not streams or duration_sec <= 0:
        raise ValueError('MP4 konteynerinde doğrulanmış akış ve süre bulunamadı.')
    return {
        'streams': streams,
        'format': {'format_name': 'mov,mp4,m4a', 'duration': f'{duration_sec:.6f}'},
        'duration_ms': round(duration_sec * 1000),
        'probe_engine': 'pure_python_mp4',
    }


def _read_vint(buf, offset, mask_length=True):
    """Read an EBML variable-length integer from `buf` at `offset`."""
    if offset >= len(buf):
        return None, offset
    first = buf[offset]
    if first == 0:
        return None, offset
    length = 1
    mask = 0x80
    while length <= 8 and not (first & mask):
        length += 1
        mask >>= 1
    if length > 8 or offset + length > len(buf):
        return None, offset
    val = (first & (mask - 1)) if mask_length else first
    for i in range(1, length):
        val = (val << 8) | buf[offset + i]
    return val, offset + length


def _ebml_uint(data):
    val = 0
    for b in data:
        val = (val << 8) | b
    return val


def _ebml_float(data):
    if len(data) == 4:
        return struct.unpack('>f', data)[0]
    if len(data) == 8:
        return struct.unpack('>d', data)[0]
    return 0.0


def probe_webm(path):
    """Inspect WebM / Matroska EBML header, Segment Info Duration, Tracks, or last Cluster timestamp."""
    file_size = os.path.getsize(path)
    if file_size < 16:
        raise ValueError('WebM/MKV dosyası çok kısa.')
    with open(path, 'rb') as fh:
        head = fh.read(min(file_size, 512 * 1024))
        tail = b''
        if file_size > 512 * 1024:
            fh.seek(max(0, file_size - 256 * 1024))
            tail = fh.read(256 * 1024)

    if not head.startswith(b'\x1a\x45\xdf\xa3'):
        raise ValueError('Geçerli EBML/WebM başlığı bulunamadı.')

    timecode_scale_ns = 1_000_000  # default 1ms per tick
    duration_ticks = 0.0
    streams = []
    max_cluster_tc = 0

    # Master elements to descend into:
    # Segment=0x18538067, Info=0x1549A966, Tracks=0x1654AE6B, TrackEntry=0xAE, Cluster=0x1F43B675
    masters = {0x18538067, 0x1549A966, 0x1654AE6B, 0xAE, 0x1F43B675}
    unknown_sizes = {(1 << (7 * n)) - 1 for n in range(1, 9)}

    def parse_buf(buf, start, end, depth=0):
        nonlocal timecode_scale_ns, duration_ticks, max_cluster_tc
        if depth > 6:
            return
        pos = start
        while pos < end:
            elem_id, next_pos = _read_vint(buf, pos, mask_length=False)
            if elem_id is None:
                break
            size, body_pos = _read_vint(buf, next_pos, mask_length=True)
            if size is None:
                break
            # Streaming MediaRecorder WebM files often write unknown-size Segment/Cluster
            if size in unknown_sizes or body_pos + size > end:
                elem_end = end
            else:
                elem_end = body_pos + size

            if elem_id in masters:
                parse_buf(buf, body_pos, elem_end, depth + 1)
                if size in unknown_sizes:
                    break
            elif elem_id == 0x2AD7B1 and elem_end <= len(buf):  # TimecodeScale
                tc = _ebml_uint(buf[body_pos:elem_end])
                if tc > 0:
                    timecode_scale_ns = tc
            elif elem_id == 0x4489 and elem_end <= len(buf):  # Duration (float)
                duration_ticks = max(duration_ticks, _ebml_float(buf[body_pos:elem_end]))
            elif elem_id == 0x83 and elem_end <= len(buf):  # TrackType (1=video, 2=audio)
                ttype = _ebml_uint(buf[body_pos:elem_end])
                if ttype == 1 and not any(s['codec_type'] == 'video' for s in streams):
                    streams.append({'codec_type': 'video', 'codec_name': 'webm_video'})
                elif ttype == 2 and not any(s['codec_type'] == 'audio' for s in streams):
                    streams.append({'codec_type': 'audio', 'codec_name': 'webm_audio'})
            elif elem_id == 0xE7 and elem_end <= len(buf):  # Cluster Timecode
                max_cluster_tc = max(max_cluster_tc, _ebml_uint(buf[body_pos:elem_end]))
            elif elem_id == 0xA3 and elem_end <= len(buf):  # SimpleBlock (track vint + int16 rel_timecode)
                _, sb_pos = _read_vint(buf, body_pos, mask_length=True)
                if sb_pos and sb_pos + 2 <= elem_end:
                    rel_tc = struct.unpack('>h', buf[sb_pos:sb_pos + 2])[0]
                    if rel_tc > 0:
                        max_cluster_tc = max(max_cluster_tc, max_cluster_tc + 0)  # cluster base tracked below
            pos = elem_end

    # Also track cluster+simpleblock timestamps accurately for MediaRecorder WebM streams
    # (MediaRecorder often omits Segment.Info.Duration because stream length wasn't known at header write time!)
    def scan_max_timestamp_ms(buf):
        best_ticks = 0
        idx = 0
        limit = len(buf)
        while idx < limit - 6:
            # Look for Cluster ID 0x1F43B675
            c_idx = buf.find(b'\x1f\x43\xb6\x75', idx)
            if c_idx == -1:
                break
            _, after_id = _read_vint(buf, c_idx, mask_length=False)
            c_size, c_body = _read_vint(buf, after_id, mask_length=True)
            if c_size is None:
                idx = c_idx + 4
                continue
            next_c = buf.find(b'\x1f\x43\xb6\x75', c_body)
            c_end = next_c if next_c != -1 else limit
            if c_size not in unknown_sizes and c_body + c_size < c_end:
                c_end = c_body + c_size
            # Parse immediate children of Cluster for Timecode (0xE7) and SimpleBlock (0xA3)
            p = c_body
            cluster_tc = 0
            last_rel = 0
            while p < c_end:
                eid, np = _read_vint(buf, p, mask_length=False)
                if eid is None:
                    break
                esize, ebody = _read_vint(buf, np, mask_length=True)
                if esize is None or ebody + esize > c_end:
                    break
                if eid == 0xE7:
                    cluster_tc = _ebml_uint(buf[ebody:ebody + esize])
                elif eid == 0xA3:
                    _, sbp = _read_vint(buf, ebody, mask_length=True)
                    if sbp and sbp + 2 <= ebody + esize:
                        rel = struct.unpack('>h', buf[sbp:sbp + 2])[0]
                        if rel > last_rel:
                            last_rel = rel
                p = ebody + esize
            # Add ~40ms nominal last-block duration when estimating from SimpleBlock
            best_ticks = max(best_ticks, cluster_tc + max(0, last_rel) + 40)
            idx = max(c_idx + 4, c_end)
        return best_ticks

    parse_buf(head, 0, len(head))
    if duration_ticks <= 0:
        ticks = max(scan_max_timestamp_ms(head), scan_max_timestamp_ms(tail) if tail else 0)
        duration_ticks = float(ticks)

    duration_sec = (duration_ticks * timecode_scale_ns) / 1_000_000_000.0
    if not streams or duration_sec <= 0:
        raise ValueError('WebM konteynerinde doğrulanmış akış ve süre bulunamadı.')
    return {
        'streams': streams,
        'format': {'format_name': 'matroska,webm', 'duration': f'{duration_sec:.6f}'},
        'duration_ms': round(duration_sec * 1000),
        'probe_engine': 'pure_python_webm',
    }


def probe_mp3(path):
    file_size = os.path.getsize(path)
    if file_size < 32:
        raise ValueError('MP3 dosyası çok kısa.')
    with open(path, 'rb') as fh:
        buf = fh.read(min(file_size, 128 * 1024))

    offset = 0
    if buf[:3] == b'ID3' and len(buf) >= 10:
        # Synchsafe 28-bit integer
        tag_size = ((buf[6] & 0x7F) << 21) | ((buf[7] & 0x7F) << 14) | ((buf[8] & 0x7F) << 7) | (buf[9] & 0x7F)
        offset = 10 + tag_size
        if offset >= len(buf):
            with open(path, 'rb') as fh:
                fh.seek(offset)
                buf = fh.read(min(file_size - offset, 64 * 1024))
            audio_bytes = max(0, file_size - offset)
            offset = 0
        else:
            audio_bytes = max(0, file_size - offset)
    else:
        audio_bytes = file_size

    # Find first valid MPEG Layer III frame sync (11 set bits)
    pos = offset
    while pos + 4 <= len(buf):
        b0, b1, b2, b3 = buf[pos], buf[pos + 1], buf[pos + 2], buf[pos + 3]
        if b0 == 0xFF and (b1 & 0xE0) == 0xE0:
            version_id = (b1 >> 3) & 0x03
            layer_id = (b1 >> 1) & 0x03  # Layer III == 1
            bitrate_idx = (b2 >> 4) & 0x0F
            sr_idx = (b2 >> 2) & 0x03
            channel_mode = (b3 >> 6) & 0x03
            if version_id != 1 and layer_id == 1 and 0 < bitrate_idx < 15 and sr_idx < 3:
                sr = _MP3_SAMPLERATES[version_id][sr_idx]
                kbps = (_MP3_BITRATES_V1 if version_id == 3 else _MP3_BITRATES_V2)[bitrate_idx]
                samples_per_frame = 1152 if version_id == 3 else 576
                # Check Xing / Info VBR frame count header
                side_info = (17 if channel_mode == 3 else 32) if version_id == 3 else (9 if channel_mode == 3 else 17)
                xing_pos = pos + 4 + side_info
                if xing_pos + 12 <= len(buf) and buf[xing_pos:xing_pos + 4] in (b'Xing', b'Info'):
                    flags = struct.unpack('>I', buf[xing_pos + 4:xing_pos + 8])[0]
                    if flags & 0x01 and xing_pos + 12 <= len(buf):
                        total_frames = struct.unpack('>I', buf[xing_pos + 8:xing_pos + 12])[0]
                        if total_frames > 0 and sr > 0:
                            dur = (total_frames * samples_per_frame) / float(sr)
                            return {
                                'streams': [{'codec_type': 'audio', 'codec_name': 'mp3', 'sample_rate': str(sr)}],
                                'format': {'format_name': 'mp3', 'duration': f'{dur:.6f}'},
                                'duration_ms': round(dur * 1000),
                                'probe_engine': 'pure_python_mp3_xing',
                            }
                if kbps > 0:
                    dur = (audio_bytes * 8.0) / (kbps * 1000.0)
                    if dur > 0:
                        return {
                            'streams': [{'codec_type': 'audio', 'codec_name': 'mp3', 'sample_rate': str(sr)}],
                            'format': {'format_name': 'mp3', 'duration': f'{dur:.6f}'},
                            'duration_ms': round(dur * 1000),
                            'probe_engine': 'pure_python_mp3_cbr',
                        }
        pos += 1
    raise ValueError('MP3 ses akışı doğrulanamadı.')


def probe_container(path):
    """Pure-Python fallback media probe for WAV, MP4/M4A/MOV, WebM/MKV, and MP3."""
    p = Path(path)
    if not p.is_file() or p.stat().st_size < 12:
        raise ValueError('Kaynakta doğrulanmış ses veya video akışı bulunamadı.')
    with open(p, 'rb') as fh:
        magic = fh.read(16)
    lower = p.name.lower()
    if magic[:4] == b'RIFF' and magic[8:12] == b'WAVE':
        return probe_wav(p)
    if magic.startswith(b'\x1a\x45\xdf\xa3'):
        return probe_webm(p)
    if magic[4:8] in (b'ftyp', b'moov', b'mdat', b'wide', b'free'):
        return probe_mp4(p)
    if magic[:3] == b'ID3' or (magic[0] == 0xFF and (magic[1] & 0xE0) == 0xE0) or lower.endswith('.mp3'):
        return probe_mp3(p)
    raise ValueError('Kaynakta doğrulanmış ses veya video akışı bulunamadı.')


def mp4_video_size(path):
    """S26: MP4'ün görüntü izinin (genişlik, yükseklik) değeri; `tkhd` 16.16 sabit noktalı.
    90°/270° döndürme matrisi varsa en-boy yer değiştirir (telefon kayıtları). Bulunamazsa None."""
    total = os.path.getsize(path)
    found = []

    def trak(fh, start, end):
        size = None
        handler = None
        rotated = False
        for box_type, body, box_end in _iter_mp4_boxes(fh, start, end):
            if box_type == b'tkhd':
                fh.seek(body)
                data = fh.read(min(96, box_end - body))
                off = 88 if data[:1] == b'\x01' else 76
                if len(data) >= off + 8:
                    w, h = struct.unpack('>II', data[off:off + 8])
                    size = (w >> 16, h >> 16)
                    m = off - 36  # matris (9 × int32) genişlikten hemen önce
                    if m >= 0:
                        a, b = struct.unpack('>ii', data[m:m + 8])
                        rotated = a == 0 and b != 0
            elif box_type == b'mdia':
                for sub, sbody, send in _iter_mp4_boxes(fh, body, box_end):
                    if sub == b'hdlr':
                        fh.seek(sbody)
                        hd = fh.read(min(16, send - sbody))
                        handler = hd[8:12] if len(hd) >= 12 else None
        if handler == b'vide' and size and size[0] and size[1]:
            found.append((size[1], size[0]) if rotated else size)

    with open(path, 'rb') as fh:
        for box_type, body, box_end in _iter_mp4_boxes(fh, 0, total):
            if box_type == b'moov':
                for sub, sbody, send in _iter_mp4_boxes(fh, body, box_end):
                    if sub == b'trak':
                        trak(fh, sbody, send)
    return found[0] if found else None


def webm_video_size(path):
    """S26: WebM/Matroska Video öğesinin PixelWidth/PixelHeight değeri; bulunamazsa None."""
    with open(path, 'rb') as fh:
        buf = fh.read(512 * 1024)
    if not buf.startswith(b'\x1a\x45\xdf\xa3'):
        return None
    masters = {0x18538067, 0x1654AE6B, 0xAE, 0xE0}
    unknown = {(1 << (7 * n)) - 1 for n in range(1, 9)}
    dims = {}

    def walk(start, end, depth=0):
        pos = start
        while pos < end and depth < 6:
            eid, nxt = _read_vint(buf, pos, mask_length=False)
            if eid is None:
                return
            size, body = _read_vint(buf, nxt, mask_length=True)
            if size is None:
                return
            stop = end if size in unknown or body + size > end else body + size
            if eid in masters:
                walk(body, stop, depth + 1)
                if size in unknown:
                    return
            elif eid in (0xB0, 0xBA) and stop <= len(buf):
                dims.setdefault(eid, _ebml_uint(buf[body:stop]))
            if eid == 0x1F43B675:  # ilk Cluster: başlık bitti
                return
            pos = stop

    walk(0, len(buf))
    if dims.get(0xB0) and dims.get(0xBA):
        return dims[0xB0], dims[0xBA]
    return None


def video_size(path):
    with open(path, 'rb') as fh:
        magic = fh.read(12)
    if magic.startswith(b'\x1a\x45\xdf\xa3'):
        return webm_video_size(path)
    if magic[4:8] in (b'ftyp', b'moov', b'mdat', b'wide', b'free'):
        return mp4_video_size(path)
    return None
