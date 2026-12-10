"""GEL-026-D4: bilgisayar istasyonunda çalışan üç araç (tablette FFmpeg/ComfyUI yok; tablet yalnız kuyruğa koyar).

* ``dikey_kesit`` — eserin yatay videosundan D2'nin ``KESİT`` kayıtları kadar 9:16 kısa video: orta kırpma
  (1080×1920); eserde altyazı (SRT) varsa kesitin dilimi C5'in 9:16 altyazı kutusuna (``production_quality``
  ``caption_layout``: platform arayüzünün üstünde) yakılır.
* ``bosluk_sikilastir`` — İz ve Gölge: sahibin kayıtları sırasıyla birleşir, aralarına hedef boşluk konur. Kaydın
  İÇİNE dokunulmaz (C4); kayıt içi uzun sessizlikler ``silencedetect`` ile yalnız bulgu olur. Sahip "evet" derse ikinci
  iş onaylı aralıkları (``cuts``) kısaltır — bu yol yalnız açık onayla açılır.
* ``comfyui_gorsel`` — istasyonda yerel ComfyUI (``127.0.0.1:8188``) açıksa metinden tek kare; ağ yalnız yerel.

Çıktılar insan incelemesi bekleyen teslimdir (``mp4_station._finish``)."""
import json
import shutil
import tempfile
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

NAMES = {'dikey_kesit': '9:16 dikey kısa kesitler',
         'bosluk_sikilastir': 'Kayıtlar arası ölü boşluğu sıkılaştır',
         'comfyui_gorsel': 'Yerel ComfyUI ile görsel'}
VIDEO = ('.mp4', '.mov', '.webm', '.mkv')
MAX_CLIPS = 6
CLIP_MIN_MS, CLIP_MAX_MS = 1000, 180000
WIDTH, HEIGHT = 1080, 1920
GAP_MS = 700               # kayıtlar arası hedef boşluk
INNER_MS = 2500            # kayıt içinde bundan uzun sessizlik bulgu olur
NOISE_DB = -45
KEEP_MS = 600              # onaylı kısaltmada sessizliğin kalan payı
COMFY = 'http://127.0.0.1:8188'
COMFY_WAIT = 900
_LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # yerel ComfyUI vekil sunucudan geçmez


def _tools():
    import local_studio_tools
    return local_studio_tools


def _ms(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(name + ' geçersiz.')
    return value


# ------------------------------------------------------------------ (1) 9:16 dikey kesit

def _srt_time(ms):
    ms = max(0, int(ms))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def _srt_ms(text):
    hh, mm, rest = text.strip().split(':')
    ss, ms = rest.replace('.', ',').split(',')
    return ((int(hh) * 60 + int(mm)) * 60 + int(ss)) * 1000 + int(ms.ljust(3, '0')[:3])


def srt_slice(raw, start_ms, end_ms):
    """SRT'nin [start, end) dilimi, kesit başına göre kaydırılmış. Bozuk blok atlanır."""
    text = raw.decode('utf-8-sig', errors='replace').replace('\r\n', '\n')
    out = []
    for block in text.split('\n\n'):
        lines = [l for l in block.strip().split('\n') if l.strip()]
        timing = next((i for i, l in enumerate(lines) if '-->' in l), None)
        if timing is None:
            continue
        try:
            a, b = (_srt_ms(x) for x in lines[timing].split('-->'))
        except (ValueError, IndexError):
            continue
        if b <= start_ms or a >= end_ms:
            continue
        a, b = max(a, start_ms) - start_ms, min(b, end_ms) - start_ms
        body = lines[timing + 1:]
        if body and b > a:
            out.append(f'{len(out) + 1}\n{_srt_time(a)} --> {_srt_time(b)}\n' + '\n'.join(body))
    return ('\n\n'.join(out) + '\n').encode() if out else b''


def caption_style():
    """C5 9:16 altyazı kutusu → libass stili (SRT'nin varsayılan 288 satırlık ölçeğinde)."""
    from production_quality import caption_layout  # modül düzeyinde içe aktarma döngü yaratır
    layout = caption_layout('9:16')
    x0, _y0, x1, y1 = layout['box']
    scale = 288
    return ('Alignment=2,BorderStyle=3,Outline=1,Shadow=0,BackColour=&H60160C08,PrimaryColour=&H00D2EBF7,'
            f"Fontsize={max(8, round(layout['size'] * scale))},MarginV={round((1 - y1) * scale)},"
            f'MarginL={round(x0 * scale * 9 / 16)},MarginR={round((1 - x1) * scale * 9 / 16)}')


def dikey(db, root, work, args, room, agent):
    tools = _tools()
    record, path = tools.input_file(db, root, work, args.get('asset'), args.get('sha256'))
    if not record['name'].lower().endswith(VIDEO):
        raise ValueError('Dikey kesit için eserin yatay videosu gerekli.')
    info = tools.probe(path)
    stream = next((s for s in info.get('streams', []) if s.get('codec_type') == 'video'), None)
    if not stream:
        raise ValueError('Kaynakta görüntü izi yok.')
    width, height = int(stream.get('width') or 0), int(stream.get('height') or 0)
    if not width > height > 0:
        raise ValueError('Kaynak video yatay değil; dikey kesit yatay videodan çıkar.')
    duration = float(info.get('format', {}).get('duration') or 0) * 1000
    has_audio = any(s.get('codec_type') == 'audio' for s in info.get('streams', []))
    clips = args.get('clips')
    if not isinstance(clips, list) or not 1 <= len(clips) <= MAX_CLIPS:
        raise ValueError(f'1–{MAX_CLIPS} kesit gerekli.')
    srt = b''
    if args.get('srt'):
        _rec, srt_path = tools.input_file(db, root, work, args['srt'], args.get('srt_sha256'), 512 * 1024)
        srt = srt_path.read_bytes()
    outputs, report = [], []
    with tempfile.TemporaryDirectory(prefix='meczup-dikey-') as tmp:
        tmp = Path(tmp)
        for clip in clips:
            tools.check_control()
            no = clip.get('no')
            start, end = _ms(clip.get('start_ms'), 'Kesit başı'), _ms(clip.get('end_ms'), 'Kesit sonu')
            if type(no) is not int or not 1 <= no <= 99 or not CLIP_MIN_MS <= end - start <= CLIP_MAX_MS:
                raise ValueError('Kesit 1–180 saniye olmalı.')
            if duration and end > duration + 250:
                raise ValueError(f'Kesit {no} videonun süresini aşıyor.')
            vf = f'crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale={WIDTH}:{HEIGHT},setsar=1'
            piece = srt_slice(srt, start, end) if srt else b''
            if piece:
                (tmp / f'k{no}.srt').write_bytes(piece)
                vf += f",subtitles=k{no}.srt:force_style='{caption_style()}'"
            target = tmp / f'dikey-kesit-{no}.mp4'
            command = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-protocol_whitelist', 'file,pipe',
                       '-ss', f'{start / 1000:.3f}', '-t', f'{(end - start) / 1000:.3f}', '-i', str(path),
                       '-vf', vf, '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p']
            command += ['-c:a', 'aac', '-b:a', '160k'] if has_audio else ['-an']
            command += ['-movflags', '+faststart', target.name]
            tools.native(command, timeout=600, cwd=tmp)
            got = tools.probe(target)
            video = next((s for s in got['streams'] if s['codec_type'] == 'video'), {})
            if (int(video.get('width') or 0), int(video.get('height') or 0)) != (WIDTH, HEIGHT):
                raise ValueError('Dikey kesit 1080×1920 doğrulanamadı.')
            if target.stat().st_size > 256 * 1024 * 1024:
                raise ValueError('Kesit 256 MB sınırını aştı.')
            outputs.append(tools.save(db, root, work, target.name, target.read_bytes(), room, agent))
            report.append({'no': no, 'start_ms': start, 'end_ms': end, 'file': target.name,
                           'captions': bool(piece), 'duration_ms': round(float(got['format']['duration']) * 1000)})
    proof = {'source': {'name': record['name'], 'sha256': record['sha256'], 'width': width, 'height': height},
             'crop': 'orta 9:16', 'safe_area': 'C5 9:16 altyazı kutusu' if srt else 'altyazı yok', 'clips': report}
    outputs.append(tools.save(db, root, work, 'dikey-kesitler.json',
                              json.dumps(proof, ensure_ascii=False, indent=2).encode(), room, agent))
    return {'outputs': outputs, 'clips': report,
            'notice': f'{len(report)} dikey kesit (9:16) bilgisayarda kesildi. Sanatsal kabul insan incelemesi bekler.'}


# ------------------------------------------------------------------ (2) ölü boşluk sıkılaştırma

def silences(path, *, min_ms=INNER_MS, noise=NOISE_DB):
    """``silencedetect`` → [(başla_ms, bitir_ms)] (kaydın kendi zamanında)."""
    tools = _tools()
    executable = shutil.which('ffmpeg')
    if not executable:
        raise ValueError('ffmpeg bu yürütücüde kurulu değil.')
    import subprocess
    tools.check_control()
    result = subprocess.run([executable, '-nostdin', '-hide_banner', '-protocol_whitelist', 'file,pipe', '-i', str(path),
                             '-af', f'silencedetect=noise={noise}dB:d={min_ms / 1000:.3f}', '-f', 'null', '-'],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=600)
    if result.returncode:
        raise ValueError('Sessizlik taraması tamamlanmadı.')
    out, start = [], None
    for line in result.stderr.decode(errors='replace').splitlines():
        if 'silence_start:' in line:
            start = float(line.split('silence_start:')[1].split()[0])
        elif 'silence_end:' in line and start is not None:
            end = float(line.split('silence_end:')[1].split()[0])
            out.append((max(0, round(start * 1000)), round(end * 1000)))
            start = None
    if start is not None:  # dosya sessizlikle bitiyor: FFmpeg bitişi yazmaz
        out.append((max(0, round(start * 1000)), None))
    return out


def _pcm(path, target, rate, channels, cuts=()):
    """Biçim birliği (48 kHz PCM). ``cuts`` yalnız sahibin onayladığı kısaltmalardır; yoksa içerik aynen kalır."""
    tools = _tools()
    command = ['ffmpeg', '-nostdin', '-v', 'error', '-y', '-protocol_whitelist', 'file,pipe', '-i', str(path), '-vn']
    if cuts:
        keep = ' + '.join(f'between(t,{a / 1000:.3f},{b / 1000:.3f})' for a, b in cuts)
        command += ['-af', f"aselect='not({keep})',asetpts=N/SR/TB"]
    command += ['-ar', str(rate), '-ac', str(channels), '-c:a', 'pcm_s16le', str(target)]
    tools.native(command, timeout=600)


def bosluk(db, root, work, args, room, agent):
    tools = _tools()
    items = args.get('recordings')
    if not isinstance(items, list) or not 2 <= len(items) <= 8:
        raise ValueError('Sıkılaştırma için 2–8 sahip kaydı gerekli.')
    gap = args.get('gap_ms', GAP_MS)
    if type(gap) is not int or not 0 <= gap <= 5000:
        raise ValueError('Hedef boşluk 0–5 saniye olmalı.')
    approved = args.get('cuts') or {}
    if not isinstance(approved, dict):
        raise ValueError('Onaylı kısaltmalar geçersiz.')
    sources = []
    for item in items:
        record, path = tools.input_file(db, root, work, item.get('asset'), item.get('sha256'))
        info = tools.probe(path)
        audio = next((s for s in info.get('streams', []) if s.get('codec_type') == 'audio'), None)
        if not audio:
            raise ValueError(record['name'] + ' içinde ses izi yok.')
        sources.append((record, path, min(2, int(audio.get('channels') or 1)),
                        round(float(info.get('format', {}).get('duration') or 0) * 1000)))
    rate, channels = 48000, max(s[2] for s in sources)
    findings, layout, cursor = [], [], 0
    with tempfile.TemporaryDirectory(prefix='meczup-bosluk-') as tmp:
        tmp = Path(tmp)
        parts = []
        for index, (record, path, _ch, length) in enumerate(sources):
            tools.check_control()
            found = silences(path)
            cuts = []
            for a, b in found:
                b = length if b is None else b
                where = 'baş' if a <= 50 else 'son' if length and b >= length - 50 else 'iç'
                findings.append({'asset': record['id'], 'name': record['name'], 'start_ms': a, 'end_ms': b,
                                 'where': where})
            for a, b in approved.get(record['id'], []):  # sahibin onayladığı aralık: payı bırakılarak kısalır
                if type(a) is int and type(b) is int and b - a > KEEP_MS:
                    cuts.append((a + KEEP_MS // 2, b - KEEP_MS // 2))
            target = tmp / f'{index:02d}.wav'
            _pcm(path, target, rate, channels, cuts)
            parts.append(target)
            with wave.open(str(target), 'rb') as w:
                ms = round(w.getnframes() * 1000 / rate)
            layout.append({'asset': record['id'], 'name': record['name'], 'start_ms': cursor, 'end_ms': cursor + ms,
                           'shortened': len(cuts)})
            cursor += ms + (gap if index < len(sources) - 1 else 0)
        output = tmp / 'kayitlar-birlesik.wav'
        silence = b'\0' * (round(rate * gap / 1000) * channels * 2)
        with wave.open(str(output), 'wb') as out:
            out.setnchannels(channels)
            out.setsampwidth(2)
            out.setframerate(rate)
            for index, part in enumerate(parts):
                with wave.open(str(part), 'rb') as src:
                    while True:
                        tools.check_control()
                        block = src.readframes(262144)
                        if not block:
                            break
                        out.writeframes(block)
                if index < len(parts) - 1:
                    out.writeframes(silence)
        if output.stat().st_size > 256 * 1024 * 1024:
            raise ValueError('Birleşik kayıt 256 MB sınırını aştı.')
        name = 'kayitlar-birlesik-onayli.wav' if approved else 'kayitlar-birlesik.wav'
        merged = tools.save(db, root, work, name, output.read_bytes(), room, agent)
    report = {'gap_ms': gap, 'layout': layout, 'inner_silences': findings, 'approved_cuts': bool(approved),
              'rule': 'Kayıtların içine dokunulmadı; yalnız aralarındaki boşluk hedefe getirildi.' if not approved
              else 'Sahibin onayladığı kayıt içi sessizlikler kısaltıldı; geri kalan içerik aynen.'}
    proof = tools.save(db, root, work, 'bosluk-raporu.json', json.dumps(report, ensure_ascii=False, indent=2).encode(),
                       room, agent)
    return {'outputs': [merged, proof], 'report': report,
            'notice': 'Kayıtlar birleşti; aralar sıkılaştırıldı. İnsan incelemesi bekler.'}


# ------------------------------------------------------------------ (3) yerel ComfyUI

def comfyui_ready(timeout=1.0):
    """İstasyon yetenek bildiriminde: yerel ComfyUI açık mı (yalnız 127.0.0.1)."""
    try:
        with _LOCAL.open(COMFY + '/system_stats', timeout=timeout) as resp:
            return resp.status == 200
    except (OSError, ValueError):
        return False


def _comfy(path, data=None, timeout=30):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(COMFY + path, data=body, headers={'Content-Type': 'application/json'} if body else {})
    with _LOCAL.open(req, timeout=timeout) as resp:
        raw = resp.read()
    return raw if path.startswith('/view') else json.loads(raw or b'{}')


def workflow(checkpoint, prompt, width, height, seed):
    """ComfyUI'nin standart metinden görsel grafiği (API biçimi)."""
    return {
        '3': {'class_type': 'KSampler', 'inputs': {'seed': seed, 'steps': 24, 'cfg': 6.5, 'sampler_name': 'euler',
                                                   'scheduler': 'normal', 'denoise': 1, 'model': ['4', 0],
                                                   'positive': ['6', 0], 'negative': ['7', 0], 'latent_image': ['5', 0]}},
        '4': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': checkpoint}},
        '5': {'class_type': 'EmptyLatentImage', 'inputs': {'width': width, 'height': height, 'batch_size': 1}},
        '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': prompt, 'clip': ['4', 1]}},
        '7': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'yazı, filigran, logo, bulanık', 'clip': ['4', 1]}},
        '8': {'class_type': 'VAEDecode', 'inputs': {'samples': ['3', 0], 'vae': ['4', 2]}},
        '9': {'class_type': 'SaveImage', 'inputs': {'filename_prefix': 'meczup', 'images': ['8', 0]}},
    }


def comfyui(db, root, work, args, room, agent):
    tools = _tools()
    prompt = ' '.join(str(args.get('prompt') or '').split())[:1200]
    if len(prompt) < 3:
        raise ValueError('Görsel tarifi gerekli.')
    width, height = args.get('width', 1344), args.get('height', 768)
    if type(width) is not int or type(height) is not int or not (256 <= width <= 2048 and 256 <= height <= 2048):
        raise ValueError('Görsel boyutu geçersiz.')
    width, height = width // 64 * 64, height // 64 * 64
    try:
        info = _comfy('/object_info/CheckpointLoaderSimple')
        names = info['CheckpointLoaderSimple']['input']['required']['ckpt_name'][0]
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise ValueError('Yerel ComfyUI açık değil ya da model (checkpoint) yüklü değil.') from None
    if not names:
        raise ValueError('ComfyUI\'de yüklü model (checkpoint) yok.')
    wanted = str(args.get('checkpoint') or '')
    checkpoint = wanted if wanted in names else names[0]
    seed = args.get('seed') if type(args.get('seed')) is int else int(time.time()) % 2 ** 31
    queued = _comfy('/prompt', {'prompt': workflow(checkpoint, prompt, width, height, seed)})
    pid = queued.get('prompt_id')
    if not pid:
        raise ValueError('ComfyUI işi kabul etmedi.')
    start = time.monotonic()
    while True:
        tools.check_control()
        history = _comfy('/history/' + urllib.parse.quote(pid))
        entry = history.get(pid) if isinstance(history, dict) else None
        if entry and entry.get('outputs'):
            break
        if entry and (entry.get('status') or {}).get('status_str') == 'error':
            raise ValueError('ComfyUI görseli üretemedi.')
        if time.monotonic() - start > COMFY_WAIT:
            raise ValueError('ComfyUI süre sınırında bitirmedi.')
        time.sleep(2)
    images = [img for out in entry['outputs'].values() for img in out.get('images', [])]
    if not images:
        raise ValueError('ComfyUI çıktı görseli vermedi.')
    img = images[0]
    raw = _comfy('/view?' + urllib.parse.urlencode({'filename': img['filename'], 'subfolder': img.get('subfolder', ''),
                                                     'type': img.get('type', 'output')}), timeout=60)
    if not raw.startswith(b'\x89PNG') or len(raw) > 32 * 1024 * 1024:
        raise ValueError('ComfyUI çıktısı geçerli bir PNG değil.')
    name = 'comfyui-' + str(args.get('purpose') or 'gorsel')[:20] + '.png'
    file = tools.save(db, root, work, name, raw, room, agent)
    proof = {'prompt': prompt, 'checkpoint': checkpoint, 'seed': seed, 'size': [width, height],
             'generated_visual': True, 'where': 'yerel ComfyUI (bilgisayar istasyonu)'}
    return {'outputs': [file, tools.save(db, root, work, 'comfyui-kaynak.json',
                                         json.dumps(proof, ensure_ascii=False, indent=2).encode(), room, agent)],
            'notice': 'Görsel yerel ComfyUI ile üretildi. Sanatsal kabul insan incelemesi bekler.'}


def execute(db, root, work, tool, args, room, agent):
    if tool == 'dikey_kesit':
        return dikey(db, root, work, args, room, agent)
    if tool == 'bosluk_sikilastir':
        return bosluk(db, root, work, args, room, agent)
    if tool == 'comfyui_gorsel':
        return comfyui(db, root, work, args, room, agent)
    raise ValueError('Araç uygulanamadı.')
