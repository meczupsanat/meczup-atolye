"""Read-only local production probes. No original media or provider calls."""
import json
from pathlib import Path
import shutil
import tempfile

import local_studio_tools as tools

MEDIA_TOOLS = {'audio_convert', 'render_video', 'ocr', 'local_transcription'}


def inspect(operations, root, asset_names=None):
    root = Path(root)
    asset_names = asset_names or {}
    checks = []
    seen = set()
    capabilities = {row['id']: row for row in tools.capabilities()}
    for operation in operations:
        kind = operation['tool']
        args = operation.get('args', {})
        language = args.get('language', 'tur+eng') if kind == 'ocr' else ''
        pdf = asset_names.get(args.get('asset'), '').lower().endswith('.pdf')
        key = kind, language, pdf
        if key in seen:
            continue
        seen.add(key)
        capability = capabilities[kind]
        check = {'tool': kind, 'name': tools.NAMES[kind], 'status': 'ready', 'details': []}
        if not capability['available']:
            check.update(status='unavailable', details=['Bu cihazda gerekli araç/model bulunamadı. Bilgisayar yürütücüsü veya kurulum gerekiyor.'])
        elif kind in ('model_draft', 'agent_plan'):
            check.update(status='configured', details=['Model ve bütçe önizlemede doğrulandı. Canlı sağlayıcı çağrısı yapılmadı.'])
        elif kind == 'read_source':
            check.update(status='not_tested', details=['Bağlantı bu kontrolde açılmadı. Kaynak okunurken erişim ayrıca doğrulanır.'])
        elif kind in MEDIA_TOOLS:
            try:
                check['details'] = probe(kind, language=language, pdf=pdf)
            except (OSError, ValueError) as error:
                check.update(status='unavailable', details=[str(error)[:600]])
        else:
            check['details'] = ['Uygulama içi araç. Gerçek çıktı çalışma sırasında denetlenir.']
        checks.append(check)

    reserve = 16 * 1024 * 1024
    if any(operation['tool'] in MEDIA_TOOLS for operation in operations):
        reserve += 256 * 1024 * 1024
    try:
        asset_free = shutil.disk_usage(root).free
        temporary_free = shutil.disk_usage(tempfile.gettempdir()).free
        free = min(asset_free, temporary_free)
        storage = {'status': 'ready' if free >= reserve else 'low',
                   'free_bytes': free, 'suggested_free_bytes': reserve,
                   'asset_free_bytes': asset_free, 'temporary_free_bytes': temporary_free,
                   'details': 'Eser ve geçici dosya alanlarının düşük olanı gösterilir. Başlangıç tahminidir; uzun kurgu daha fazla alan gerektirebilir.'}
    except OSError:
        storage = {'status': 'unknown', 'details': 'Boş alan okunamadı.'}
    return {'schema': 1, 'executor': 'current_device', 'checks': checks, 'storage': storage,
            'local_ready': storage['status'] == 'ready' and all(row['status'] != 'unavailable' for row in checks),
            'notice': 'Bu kontrol özgün dosyayı dışarı göndermez. Kaynak kalitesi, canlı hesap ve bilgisayar bağlantısı ayrıca doğrulanır.'}


def probe(kind, *, language='', pdf=False):
    if kind == 'ocr':
        if pdf and not shutil.which('pdftoppm'):
            raise ValueError('PDF sayfalarını okumak için pdftoppm bulunamadı.')
        installed = set(tools.native(['tesseract', '--list-langs'], timeout=5).decode(errors='replace').splitlines())
        requested = set(language.split('+'))
        missing = requested - installed
        if missing:
            raise ValueError('OCR dil paketi eksik: ' + ', '.join(sorted(missing)))
        return ['Tesseract çalıştı. İstenen dil paketleri mevcut. Gerçek sayfadaki doğruluk henüz ölçülmedi.']
    if kind == 'local_transcription':
        tools.native(['whisper-cli', '--help'], timeout=5)
        return ['Whisper çalıştırıcısı çalıştı. Model yalnız dosya varlığıyla kontrol edildi; yüklenebilirliği, gerçek ses ve zamanlama kabulü açık.']

    with tempfile.TemporaryDirectory(prefix='meczup-arac-prova-') as folder:
        output = Path(folder) / ('probe.mp4' if kind == 'render_video' else 'probe.wav')
        if kind == 'render_video':
            captions = Path(folder) / 'probe.srt'
            captions.write_text('1\n00:00:00,000 --> 00:00:00,200\nTürkçe prova: ışık, eşik, gölge.\n', encoding='utf-8')
            # Fixed probe uses the same codec/subtitle path as the local renderer.
            command = ['ffmpeg', '-nostdin', '-v', 'error', '-y',
                       '-f', 'lavfi', '-i', 'color=c=black:s=128x72:r=10:d=0.2',
                       '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                       '-t', '0.2', '-vf', 'subtitles=probe.srt',
                       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(output)]
        else:
            command = ['ffmpeg', '-nostdin', '-v', 'error', '-y',
                       '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo',
                       '-t', '0.2', '-c:a', 'pcm_s16le', str(output)]
        tools.native(command, timeout=8, cwd=folder)
        report = json.loads(tools.native(
            ['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name',
             '-of', 'json', str(output)], timeout=5))
        codecs = {row['codec_type']: row['codec_name'] for row in report.get('streams', [])}
        expected = {'audio': 'aac', 'video': 'h264'} if kind == 'render_video' else {'audio': 'pcm_s16le'}
        if codecs != expected:
            raise ValueError('Kısa araç provasının ses/görüntü akışları doğrulanamadı.')
        return ['Kısa örnek dosya üretildi ve ffprobe ile doğrulandı. ' +
                ('H.264/AAC ve altyazı filtresi çalıştı. Türkçe gliflerin görsel kabulü açık.' if kind == 'render_video'
                 else '48 kHz stereo PCM dönüşüm yolu çalıştı.')]
