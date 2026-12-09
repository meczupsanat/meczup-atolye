"""Transparent per-artifact checks. Passing these never approves art or publication."""
import re
import kurgu_subtitles


def check_srt(raw,duration_ms):
    if not isinstance(raw,bytes) or not 0<len(raw)<=256*1024:raise ValueError('Altyazı boyutu geçersiz.')
    try:value=raw.decode('utf-8-sig').replace('\r\n','\n').strip()
    except UnicodeDecodeError:raise ValueError('UTF-8 altyazı gerekli.') from None
    from kurgu_captions import clock,FORBIDDEN,TIMING
    cues=[];previous=0
    for index,block in enumerate(re.split(r'\n\s*\n',value),1):
        lines=block.splitlines()
        if len(lines)<3 or lines[0]!=str(index) or not TIMING.fullmatch(lines[1]):raise ValueError('Altyazı sıra/biçim hatası.')
        a,b=[clock(s) for s in lines[1].split(' --> ')]
        if not previous<=a<b<=duration_ms+1:raise ValueError('Altyazı zamanları kaynak süresinde, sıralı ve çakışmasız olmalı.')
        if len(lines[2:])>2 or any(not line or len(line)>42 or FORBIDDEN.search(line) for line in lines[2:]):raise ValueError('Altyazı metni en çok iki okunur satır olmalı.')
        cues.append({'start_ms':a,'end_ms':b,'text':'\n'.join(lines[2:])});previous=b
    if not 1<=len(cues)<=2000:raise ValueError('Altyazı sayısı sınır dışında.')
    return {'cues':cues,'checks':['sequence','range','overlap','line_length'],'semantic_alignment':'human_review_required'}


def text(content,kind='draft',*,required=()):
    findings=[]
    if not isinstance(content,str) or len(content.strip())<40:findings.append('Anlamlı çalışma metni eksik.')
    for phrase in required:
        if phrase not in content:findings.append('Eksik zorunlu öğe: '+phrase)
    if kind=='research' and not re.search(r'https://\S+',content):findings.append('Doğrulanabilir kaynak bağlantısı eksik.')
    if kind=='scene_plan' and not re.search(r'\d{1,2}:\d{2}|\d+\s*[–-]\s*\d+',content):findings.append('Sahne zaman aralığı eksik.')
    return {'passed':not findings,'findings':findings,'kind':kind,'artistic_acceptance':'pending'}


# ------------------------------------------------------------------ GEL-026-C5: 0-token yayın öncesi teknik kontrol
# Sahip kararı (GEL-026 §4 C5): dikey 9:16 güvenli alan metin çakışması, kırık Türkçe harf / font, vurgu kelimesi
# karesi, sayısal kontrast ve hareketsiz kare eşiği. Model yok; bulgular Meczup'un son okumasına yerel ipucu olarak
# girer (``meczup_final_read``), sanatsal kabul yine sahibindir.

# Platform arayüzünün (Shorts / Reels / TikTok: başlık, açıklama, düğme sütunu) kapattığı kenarlar, kare oranıyla.
SAFE_ZONES = {'9:16': {'top': 0.13, 'bottom': 0.20, 'left': 0.05, 'right': 0.12}}
# Sahne altyazısının yeri (tek kaynak: önizleme HTML'i ve oynatıcı bunu çizer). 9:16'da arayüzün üstünde kalır.
CAPTIONS = {
    'default': {'box': (0.08, 0.84, 0.92, 0.94), 'baseline': 0.905, 'max_width': 0.80, 'size': 0.038},
    '9:16': {'box': (0.08, 0.62, 0.86, 0.72), 'baseline': 0.685, 'max_width': 0.74, 'size': 0.030},
}
CAPTION_TEXT = (0xf7, 0xeb, 0xd2)
CAPTION_BACK = (8, 12, 22, 0.62)
MIN_CONTRAST = 4.5   # WCAG AA, olağan metin
STATIC_MS = 5000     # hareketsiz kare eşiği
STATIC_MOTION = 0.02  # ölçek + kayma toplamı bunun altındaysa kare durağan sayılır
EMPHASIS_MIN_MS = 800
TURKISH = 'ğĞşŞıİöÖüÜçÇ'
EMPHASIS_RULE = ("Dikey kesitte ya da altyazıda öne çıkacak kelime varsa teslimine ayrı satır yaz: "
                 "'VURGU: <kelime> @ <dd:ss>' (kelime o anda ekrandaki altyazıda geçmeli). Gerek yoksa yazma.")
READ_RULE = ("(9) 'yerel_teknik_izler'deki 'Teknik kontrol' satırları ölçümdür (güvenli alan, kırık Türkçe harf, "
             "vurgu kelimesi karesi, kontrast, hareketsiz kare): gerçek bir yayın kusuruysa KARAR: DÜZELT ve tek "
             "maddede hangi odanın neyi düzelteceğini söyle. ")
_MOJIBAKE = re.compile('Ä[±°Ÿž\x9f\x9e]|Å[Ÿž\x9f\x9e]|Ã[¶–¼œ§‡\x96\x9c\x87]|�|i̇')
_EMPH = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*VURGU\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.+?)\s*@\s*(\d{1,2}):(\d{2})'
                   r'(?:[.,](\d{1,3}))?\s*(?:\*\*)?\s*$', re.IGNORECASE)


def caption_layout(aspect):
    return CAPTIONS.get(aspect) or CAPTIONS['default']


def safe_zone(aspect, boxes):
    """Kutular (x0, y0, x1, y1; 0–1) platform arayüzünün altında mı → [bulgu]."""
    zone = SAFE_ZONES.get(aspect)
    if not zone:
        return []
    out = []
    for label, (x0, y0, x1, y1) in boxes:
        hits = []
        if y0 < zone['top']:
            hits.append(f"üstten %{round((zone['top'] - y0) * 100)}")
        if y1 > 1 - zone['bottom']:
            hits.append(f"alttan %{round((y1 - (1 - zone['bottom'])) * 100)}")
        if x0 < zone['left']:
            hits.append(f"soldan %{round((zone['left'] - x0) * 100)}")
        if x1 > 1 - zone['right']:
            hits.append(f"sağdan %{round((x1 - (1 - zone['right'])) * 100)}")
        if hits:
            out.append(f"{label} {aspect} güvenli alanın dışında ({', '.join(hits)}; platform yazıları üstüne biner)")
    return out


def _luminance(rgb):
    def channel(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(fg, bg):
    hi, lo = sorted((_luminance(fg), _luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def caption_contrast(text=CAPTION_TEXT, back=CAPTION_BACK):
    """Yarı saydam altyazı kutusunda en kötü durum (kutunun arkası beyaz ya da siyah kare) kontrastı."""
    *rgb, alpha = back
    worst = 21.0
    for under in ((255, 255, 255), (0, 0, 0)):
        mixed = tuple(alpha * c + (1 - alpha) * u for c, u in zip(rgb, under))
        worst = min(worst, contrast(text, mixed))
    return round(worst, 2)


def static_frames(scenes, cameras):
    """Kamera hareketi neredeyse olmayan durağan kare (boyalı/üretilmiş görsel) eşikten uzun mu → [bulgu]."""
    out = []
    for s in scenes:
        if s.get('source_kind', 'painted_frame') not in ('painted_frame', 'generated_image', 'space_3d'):
            continue
        move = cameras.get(s.get('camera')) or {}
        motion = abs(move.get('scale_to', 1) - move.get('scale_from', 1)) + abs(move.get('dx', 0)) + abs(move.get('dy', 0))
        if motion < STATIC_MOTION and int(s.get('duration_ms') or 0) > STATIC_MS:
            out.append(f"Sahne {int(s.get('index', 0)) + 1}: {round(s['duration_ms'] / 1000, 1)} sn hareketsiz kare "
                       f"(eşik {STATIC_MS // 1000} sn)")
    return out


def broken_turkish(text):
    """Kırık Türkçe harf izleri (yanlış kodlanmış ğ/ş/ı/İ/ö/ü/ç, '�', noktalı i) → [örnek]."""
    found = []
    for hit in _MOJIBAKE.finditer(str(text or '')):
        token = hit.group(0)
        if token not in found:
            found.append(token)
    return found[:4]


def font_chars(path):
    """TTF/OTF cmap'inden kapsanan karakterler (biçim 4 ve 12; 0 bağımlılık). Okunamazsa boş küme."""
    import struct
    try:
        with open(path, 'rb') as stream:
            data = stream.read()
        tables = {}
        for i in range(struct.unpack('>H', data[4:6])[0]):
            tag, _, off, ln = struct.unpack('>4sIII', data[12 + 16 * i:28 + 16 * i])
            tables[tag] = off
        base = tables[b'cmap']
        chars = set()
        for i in range(struct.unpack('>H', data[base + 2:base + 4])[0]):
            _, _, sub = struct.unpack('>HHI', data[base + 4 + 8 * i:base + 12 + 8 * i])
            st = base + sub
            fmt = struct.unpack('>H', data[st:st + 2])[0]
            if fmt == 4:
                seg2 = struct.unpack('>H', data[st + 6:st + 8])[0]
                ends = struct.unpack('>%dH' % (seg2 // 2), data[st + 14:st + 14 + seg2])
                starts = struct.unpack('>%dH' % (seg2 // 2), data[st + 16 + seg2:st + 16 + 2 * seg2])
                for s, e in zip(starts, ends):
                    if s != 0xFFFF:
                        chars.update(range(s, e + 1))
            elif fmt == 12:
                for g in range(struct.unpack('>I', data[st + 12:st + 16])[0]):
                    s, e, _ = struct.unpack('>III', data[st + 16 + 12 * g:st + 28 + 12 * g])
                    chars.update(range(s, e + 1))
        return chars
    except (OSError, KeyError, struct.error, ValueError):
        return set()


def missing_glyphs(path, text=TURKISH):
    chars = font_chars(path)
    return [c for c in dict.fromkeys(str(text)) if not c.isspace() and ord(c) not in chars]


def turkish_font(candidates, text=''):
    """Adaylardan Türkçe harfleri (ve metnin bütün harflerini) kapsayan ilk yazı tipi yolu ('' yoksa)."""
    from pathlib import Path
    need = TURKISH + ''.join(c for c in str(text) if c.isalpha())
    for path in candidates:
        if path and Path(path).is_file() and not missing_glyphs(path, need):
            return str(path)
    return ''


def emphasis_marks(text):
    """Teslimdeki 'VURGU: kelime @ dd:ss' satırları → [(kelime, ms)]."""
    out = []
    for line in str(text or '').split('\n'):
        hit = _EMPH.match(line)
        if hit:
            word = ' '.join(hit.group(1).split()).strip('"“”\'*')
            ms = (int(hit.group(2)) * 60 + int(hit.group(3))) * 1000 + int((hit.group(4) or '0').ljust(3, '0')[:3])
            if word:
                out.append((word, ms))
    return out[:12]


def strip_marks(text):
    return '\n'.join(line for line in str(text or '').split('\n') if not _EMPH.match(line)).strip()


def _fold(value):
    return str(value or '').casefold().replace('i̇', 'i')


def emphasis(scenes, marks):
    """Vurgu kelimesi o anda ekrandaki altyazıda mı, yeterince uzun mu → [bulgu]."""
    out = []
    for word, ms in marks:
        scene = next((s for s in scenes if s.get('start_ms', 0) <= ms < s.get('end_ms', 0)), None)
        stamp = f'{ms // 60000:02d}:{ms // 1000 % 60:02d}'
        shown = scene and scene.get('show_caption') and _fold(word) in _fold(scene.get('lyric'))
        if not shown:
            out.append(f"Vurgu “{word}” {stamp}'de ekrandaki altyazıda yok")
        elif int(scene.get('duration_ms') or 0) < EMPHASIS_MIN_MS:
            out.append(f"Vurgu “{word}” {stamp}'de {scene['duration_ms']} ms görünüyor (en az {EMPHASIS_MIN_MS} ms)")
    return out


def _latest_board(db, work):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='cinecode_storyboards'").fetchone():
        return None
    row = db.execute('SELECT id FROM cinecode_storyboards WHERE work=? ORDER BY updated DESC LIMIT 1', (work,)).fetchone()
    if not row:
        return None
    import cinecode_studio
    return cinecode_studio.get_storyboard(db, work, row[0])


def prepublish(db, work, deliveries=()):
    """Yayın öncesi teknik kontrol (0 token): eserin son sahne planı + odaların teslim metinleri.
    Döner: {'passed', 'findings': ['Teknik kontrol: …'], 'checked': [...]}."""
    findings, checked = [], []
    texts = [str(d.get('teslim') or '') for d in deliveries]
    board = _latest_board(db, work)
    if board:
        import cinecode_studio
        scenes = board['scenes']
        captioned = [s for s in scenes if s.get('show_caption') and s.get('lyric')]
        checked.append('hareketsiz kare')
        findings += static_frames(scenes, cinecode_studio.CAMERA_MOVES)
        if captioned:
            checked += ['güvenli alan', 'kontrast']
            layout = caption_layout(board['aspect'])
            findings += safe_zone(board['aspect'], [('Altyazı', layout['box'])])
            ratio = caption_contrast()
            if ratio < MIN_CONTRAST:
                findings.append(f'Altyazı kontrastı {ratio}:1 (en az {MIN_CONTRAST}:1)')
            texts += [s['lyric'] for s in captioned]
        marks = [m for t in texts for m in emphasis_marks(t)]
        if marks:
            checked.append('vurgu karesi')
            findings += emphasis(scenes, marks)
    checked.append('Türkçe harf')
    broken = [tok for t in texts for tok in broken_turkish(t)]
    if broken:
        findings.append('Kırık Türkçe harf: ' + ' '.join(dict.fromkeys(broken)))
    lines = ['Teknik kontrol: ' + f for f in findings][:6]
    return {'passed': not lines, 'findings': lines, 'checked': checked}
