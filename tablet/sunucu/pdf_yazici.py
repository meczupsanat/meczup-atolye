"""GEL-026-D1 (a): Bağımlılıksız PDF yazıcı (0 token, saf Python).

Dijital ürün / rehber hattının "temiz PDF" çıktısı. Cihazda (Chaquopy) yalnız ``pypdf`` (okuma) var; Pillow ve
reportlab yok. Bu modül metni gömülü TrueType yazı tipiyle (Type0 / CIDFontType2, Identity-H) yazar: Türkçe harfler
(ğ ş ı İ ö ü ç) doğru çıkar, metin seçilir ve aranır (ToUnicode). Kapak sayfası eserin JPEG'i (DCTDecode, çözmeden)
ya da 8 bit RGB/gri PNG'si (Flate + PNG öngörücüsü, çözmeden) olabilir; yoksa yazı kapağı.

Biçim (yazarın teslimi, Markdown'ın sade alt kümesi): ``# `` başlık, ``## `` ara başlık, ``- `` / ``* `` madde,
``1. `` sıralı madde, boş satır paragraf; ``**kalın**`` ve ``*eğik*`` işaretleri metinden ayıklanır.
"""
import re
import struct
import zlib
from pathlib import Path

A5 = (419.53, 595.28)
MARGIN = 52.0
BODY, H1, H2, SMALL = 10.8, 18.0, 13.2, 8.4
LEADING = 1.42
FONT_CANDIDATES = (
    '/system/fonts/NotoSerif-Regular.ttf', '/system/fonts/Roboto-Regular.ttf', '/system/fonts/NotoSans-Regular.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
    str(Path(__file__).resolve().parent / 'web' / 'cormorant.ttf'),
)
TURKISH = 'ğĞşŞıİöÖüÜçÇ'


class Font:
    """TrueType (glyf) yazı tipi: karakter → glif, glif genişliği. Okunamayan/uygunsuz dosyada ValueError."""

    def __init__(self, path):
        data = Path(path).read_bytes()
        if data[:4] not in (b'\x00\x01\x00\x00', b'true'):
            raise ValueError('TrueType değil')
        tables = {}
        for i in range(struct.unpack('>H', data[4:6])[0]):
            tag, _, off, ln = struct.unpack('>4sIII', data[12 + 16 * i:28 + 16 * i])
            tables[tag] = (off, ln)
        for need in (b'cmap', b'glyf', b'head', b'hhea', b'hmtx', b'maxp'):
            if need not in tables:
                raise ValueError('eksik tablo')
        self.data, self.path = data, str(path)
        head = tables[b'head'][0]
        self.upem = struct.unpack('>H', data[head + 18:head + 20])[0] or 1000
        self.bbox = struct.unpack('>hhhh', data[head + 36:head + 44])
        hhea = tables[b'hhea'][0]
        self.ascent, self.descent = struct.unpack('>hh', data[hhea + 4:hhea + 8])
        n_metrics = struct.unpack('>H', data[hhea + 34:hhea + 36])[0]
        maxp = tables[b'maxp'][0]
        self.glyphs = struct.unpack('>H', data[maxp + 4:maxp + 6])[0]
        hmtx = tables[b'hmtx'][0]
        adv = [struct.unpack('>H', data[hmtx + 4 * i:hmtx + 4 * i + 2])[0] for i in range(n_metrics)]
        self.advance = adv + [adv[-1]] * max(0, self.glyphs - n_metrics)
        self.cmap = self._cmap(data, tables[b'cmap'][0])
        if not self.cmap:
            raise ValueError('cmap yok')
        name = re.sub(r'[^A-Za-z0-9-]', '', Path(path).stem)[:40] or 'Yazi'
        self.name = name

    @staticmethod
    def _cmap(data, base):
        best = {}
        for i in range(struct.unpack('>H', data[base + 2:base + 4])[0]):
            pid, eid, sub = struct.unpack('>HHI', data[base + 4 + 8 * i:base + 12 + 8 * i])
            if (pid, eid) not in ((3, 1), (3, 10), (0, 3), (0, 4), (0, 6)):
                continue
            st = base + sub
            fmt = struct.unpack('>H', data[st:st + 2])[0]
            found = {}
            if fmt == 4:
                seg = struct.unpack('>H', data[st + 6:st + 8])[0] // 2
                ends = struct.unpack('>%dH' % seg, data[st + 14:st + 14 + 2 * seg])
                starts = struct.unpack('>%dH' % seg, data[st + 16 + 2 * seg:st + 16 + 4 * seg])
                deltas = struct.unpack('>%dh' % seg, data[st + 16 + 4 * seg:st + 16 + 6 * seg])
                ro_at = st + 16 + 6 * seg
                ranges = struct.unpack('>%dH' % seg, data[ro_at:ro_at + 2 * seg])
                for k in range(seg):
                    if starts[k] == 0xFFFF:
                        continue
                    for c in range(starts[k], ends[k] + 1):
                        if ranges[k] == 0:
                            g = (c + deltas[k]) & 0xFFFF
                        else:
                            at = ro_at + 2 * k + ranges[k] + 2 * (c - starts[k])
                            g = struct.unpack('>H', data[at:at + 2])[0]
                            g = (g + deltas[k]) & 0xFFFF if g else 0
                        if g:
                            found[c] = g
            elif fmt == 12:
                for g in range(struct.unpack('>I', data[st + 12:st + 16])[0]):
                    s, e, gid = struct.unpack('>III', data[st + 16 + 12 * g:st + 28 + 12 * g])
                    for c in range(s, min(e, s + 0x3000) + 1):
                        found[c] = gid + (c - s)
            if len(found) > len(best):
                best = found
        return best

    def covers(self, text):
        return all(ord(c) in self.cmap for c in str(text) if not c.isspace())

    def gid(self, ch):
        return self.cmap.get(ord(ch), 0)

    def width(self, text, size):
        units = sum(self.advance[min(self.gid(c), self.glyphs - 1)] for c in str(text))
        return units * size / self.upem


def pick_font(text='', candidates=FONT_CANDIDATES):
    """Türkçe harfleri ve metnin bütün harflerini kapsayan ilk TrueType yazı tipi (yoksa ilk açılabilen)."""
    need = TURKISH + ''.join(c for c in str(text) if c.isalpha())
    first = None
    for path in candidates:
        try:
            font = Font(path)
        except (OSError, ValueError, struct.error, IndexError):
            continue
        if font.covers(need):
            return font
        first = first or font
    if first is None:
        raise ValueError('PDF için yazı tipi bulunamadı.')
    return first


# ------------------------------------------------------------------ metin → bloklar

_BOLD = re.compile(r'\*\*(.+?)\*\*|__(.+?)__')
_ITAL = re.compile(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])')


def _plain(text):
    text = _BOLD.sub(lambda m: m.group(1) or m.group(2), str(text))
    text = _ITAL.sub(lambda m: m.group(1), text)
    return text.replace('`', '').strip()


def blocks(text):
    """Teslim metni → [(tür, metin)]; tür: h1 · h2 · p · li · ol."""
    out, para = [], []

    def flush():
        if para:
            out.append(('p', _plain(' '.join(para))))
            para.clear()

    for raw in str(text or '').replace('\r\n', '\n').split('\n'):
        line = raw.strip()
        if not line:
            flush()
            continue
        if line.startswith('# '):
            flush()
            out.append(('h1', _plain(line[2:])))
        elif re.match(r'^#{2,6}\s', line):
            flush()
            out.append(('h2', _plain(line.lstrip('#'))))
        elif re.match(r'^[-*•]\s+', line):
            flush()
            out.append(('li', _plain(re.sub(r'^[-*•]\s+', '', line))))
        elif re.match(r'^\d{1,3}[.)]\s+', line):
            flush()
            num = re.match(r'^(\d{1,3})', line).group(1)
            out.append(('ol', num + '. ' + _plain(re.sub(r'^\d{1,3}[.)]\s+', '', line))))
        elif re.fullmatch(r'[-*_]{3,}', line):
            flush()
        else:
            para.append(line)
    flush()
    return [b for b in out if b[1]]


def wrap(font, text, size, width):
    lines, cur = [], ''
    for word in str(text).split():
        trial = (cur + ' ' + word) if cur else word
        if font.width(trial, size) <= width or not cur:
            if not cur and font.width(word, size) > width:  # tek uzun kelime: harf harf böl
                piece = ''
                for ch in word:
                    if font.width(piece + ch, size) > width and piece:
                        lines.append(piece)
                        piece = ''
                    piece += ch
                cur = piece
                continue
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ görsel

def jpeg_info(data):
    """JPEG → (genişlik, yükseklik, renk bileşeni) ya da None."""
    if data[:2] != b'\xff\xd8':
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        length = struct.unpack('>H', data[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', data[i + 5:i + 9])
            comps = data[i + 9]
            return (w, h, comps) if comps in (1, 3) else None
        i += 2 + length
    return None


def png_info(data):
    """8 bit, taramasız RGB/gri PNG → (genişlik, yükseklik, bileşen, IDAT verisi) ya da None."""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    i, idat, head = 8, [], None
    while i + 8 <= len(data):
        ln, kind = struct.unpack('>I4s', data[i:i + 8])
        chunk = data[i + 8:i + 8 + ln]
        if kind == b'IHDR':
            head = struct.unpack('>IIBBBBB', chunk)
        elif kind == b'IDAT':
            idat.append(chunk)
        elif kind == b'IEND':
            break
        i += 12 + ln
    if not head or not idat:
        return None
    w, h, depth, color, _, _, interlace = head
    if depth != 8 or interlace or color not in (0, 2):
        return None
    return w, h, 3 if color == 2 else 1, b''.join(idat)


def image_object(data):
    """Görsel → (sözlük satırı, akış verisi, genişlik, yükseklik) ya da None (desteklenmeyen biçim)."""
    info = jpeg_info(data)
    if info:
        w, h, comps = info
        space = '/DeviceRGB' if comps == 3 else '/DeviceGray'
        return (f'/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace {space} /BitsPerComponent 8 '
                f'/Filter /DCTDecode', data, w, h)
    info = png_info(data)
    if info:
        w, h, comps, idat = info
        space = '/DeviceRGB' if comps == 3 else '/DeviceGray'
        return (f'/Type /XObject /Subtype /Image /Width {w} /Height {h} /ColorSpace {space} /BitsPerComponent 8 '
                f'/Filter /FlateDecode /DecodeParms << /Predictor 15 /Colors {comps} /BitsPerComponent 8 '
                f'/Columns {w} >>', idat, w, h)
    return None


# ------------------------------------------------------------------ PDF

def _esc(text):
    return str(text).replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


class _Doc:
    def __init__(self, font, page):
        self.font, (self.pw, self.ph) = font, page
        self.pages = []          # [(içerik komutları, [görsel adı])]
        self.used = {}           # glif → karakter (ToUnicode)
        self.images = {}         # ad → (sözlük, veri)

    def hexs(self, text):
        out = []
        for ch in str(text):
            g = self.font.gid(ch)
            if g:
                self.used.setdefault(g, ch)
            out.append('%04X' % g)
        return '<' + ''.join(out) + '>'

    def text(self, ops, x, y, size, text, gray=0.12):
        ops.append(f'BT {gray:.2f} g /F1 {size:.2f} Tf {x:.2f} {y:.2f} Td {self.hexs(text)} Tj ET')

    def build(self, info):
        objs = []

        def add(body):
            objs.append(body)
            return len(objs)

        catalog = add(None)
        pages_id = add(None)
        font_file = zlib.compress(self.font.data)
        ff = add((f'<< /Length {len(font_file)} /Length1 {len(self.font.data)} /Filter /FlateDecode >>', font_file))
        scale = 1000.0 / self.font.upem
        bbox = ' '.join(str(int(v * scale)) for v in self.font.bbox)
        fd = add(f'<< /Type /FontDescriptor /FontName /{self.font.name} /Flags 32 /FontBBox [{bbox}] /ItalicAngle 0 '
                 f'/Ascent {int(self.font.ascent * scale)} /Descent {int(self.font.descent * scale)} '
                 f'/CapHeight {int(self.font.ascent * scale * 0.7)} /StemV 80 /FontFile2 {ff} 0 R >>')
        widths = ' '.join(f'{g} [{int(self.font.advance[min(g, self.font.glyphs - 1)] * scale)}]'
                          for g in sorted(self.used))
        cid = add(f'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /{self.font.name} /CIDSystemInfo << '
                  f'/Registry (Adobe) /Ordering (Identity) /Supplement 0 >> /FontDescriptor {fd} 0 R /DW 500 '
                  f'/W [{widths}] /CIDToGIDMap /Identity >>')
        cmap_lines = [f'<{g:04X}> <{"".join("%04X" % u for u in _utf16(ch))}>' for g, ch in sorted(self.used.items())]
        chunks = [cmap_lines[i:i + 100] for i in range(0, len(cmap_lines), 100)]
        cmap = ('/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo << /Registry (Adobe) '
                '/Ordering (UCS) /Supplement 0 >> def\n/CMapName /Adobe-Identity-UCS def\n/CMapType 2 def\n'
                '1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n'
                + ''.join(f'{len(c)} beginbfchar\n' + '\n'.join(c) + '\nendbfchar\n' for c in chunks)
                + 'endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend').encode('ascii')
        tu = add((f'<< /Length {len(cmap)} >>', cmap))
        font_id = add(f'<< /Type /Font /Subtype /Type0 /BaseFont /{self.font.name} /Encoding /Identity-H '
                      f'/DescendantFonts [{cid} 0 R] /ToUnicode {tu} 0 R >>')
        image_ids = {}
        for name, (head, data) in self.images.items():
            image_ids[name] = add((f'<< {head} /Length {len(data)} >>', data))
        kids = []
        for ops, imgs in self.pages:
            stream = zlib.compress('\n'.join(ops).encode('latin-1'))
            content = add((f'<< /Length {len(stream)} /Filter /FlateDecode >>', stream))
            xobj = (' /XObject << ' + ' '.join(f'/{n} {image_ids[n]} 0 R' for n in imgs) + ' >>') if imgs else ''
            kids.append(add(f'<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {self.pw:.2f} {self.ph:.2f}] '
                            f'/Resources << /Font << /F1 {font_id} 0 R >>{xobj} >> /Contents {content} 0 R >>'))
        objs[pages_id - 1] = f'<< /Type /Pages /Kids [{" ".join(f"{k} 0 R" for k in kids)}] /Count {len(kids)} >>'
        objs[catalog - 1] = f'<< /Type /Catalog /Pages {pages_id} 0 R >>'
        meta = add('<< ' + ' '.join(f'/{k} <{_utf16_hex(v)}>' for k, v in info.items() if v) + ' >>')
        out = bytearray(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')
        offsets = []
        for n, body in enumerate(objs, 1):
            offsets.append(len(out))
            if isinstance(body, tuple):
                out += f'{n} 0 obj\n{body[0]}\nstream\n'.encode('latin-1') + body[1] + b'\nendstream\nendobj\n'
            else:
                out += f'{n} 0 obj\n{body}\nendobj\n'.encode('latin-1')
        xref = len(out)
        out += f'xref\n0 {len(objs) + 1}\n0000000000 65535 f \n'.encode('ascii')
        out += ''.join(f'{o:010d} 00000 n \n' for o in offsets).encode('ascii')
        out += (f'trailer\n<< /Size {len(objs) + 1} /Root {catalog} 0 R /Info {meta} 0 R >>\nstartxref\n{xref}\n'
                f'%%EOF\n').encode('ascii')
        return bytes(out)


def _utf16(ch):
    raw = ch.encode('utf-16-be')
    return [struct.unpack('>H', raw[i:i + 2])[0] for i in range(0, len(raw), 2)]


def _utf16_hex(text):
    return 'FEFF' + str(text).encode('utf-16-be').hex().upper()


def render(text, *, title, subtitle='', author='Meczup Sanat', cover=None, font=None, page=A5):
    """Teslim metni → PDF baytları. ``cover``: JPEG/PNG baytları (desteklenmiyorsa yazı kapağı). Döner:
    {'pdf': bayt, 'pages': sayfa sayısı, 'font': yazı tipi dosyası, 'cover': 'görsel'|'yazı'}."""
    items = blocks(text)
    font = font or pick_font(' '.join([title, subtitle] + [t for _, t in items]))
    doc = _Doc(font, page)
    pw, ph = page
    width = pw - 2 * MARGIN

    # kapak
    ops, imgs, cover_kind = [], [], 'yazı'
    img = image_object(cover) if cover else None
    if img:
        head, data, iw, ih = img
        doc.images['Im1'] = (head, data)
        scale = max(pw / iw, ph / ih)  # sayfayı doldur, ortala
        dw, dh = iw * scale, ih * scale
        ops.append(f'q {dw:.2f} 0 0 {dh:.2f} {(pw - dw) / 2:.2f} {(ph - dh) / 2:.2f} cm /Im1 Do Q')
        ops.append(f'q 0 0 0 rg 0 0 {pw:.2f} {ph * 0.30:.2f} re f Q')  # alt bant: başlık okunsun
        imgs, cover_kind, ink, y = ['Im1'], 'görsel', 0.97, ph * 0.30 - 40
    else:
        ops.append(f'q 0.09 0.09 0.11 rg 0 0 {pw:.2f} {ph:.2f} re f Q')
        ops.append(f'q 0.89 0.64 0.32 rg {MARGIN:.2f} {ph * 0.62:.2f} 46 3 re f Q')
        ink, y = 0.97, ph * 0.62 - 34
    for line in wrap(font, title, H1 + 6, width)[:4]:
        doc.text(ops, MARGIN, y, H1 + 6, line, gray=ink)
        y -= (H1 + 6) * 1.25
    for line in wrap(font, subtitle, H2, width)[:3]:
        y -= 4
        doc.text(ops, MARGIN, y, H2, line, gray=ink * 0.85)
        y -= H2 * 1.3
    doc.text(ops, MARGIN, 30, SMALL + 1, author, gray=ink * 0.8)
    doc.pages.append((ops, imgs))

    # gövde
    ops, y, number = [], ph - MARGIN, 1

    def new_page():
        nonlocal ops, y, number
        doc.text(ops, pw / 2 - font.width(str(number), SMALL) / 2, 26, SMALL, str(number), gray=0.45)
        doc.pages.append((ops, []))
        ops, y, number = [], ph - MARGIN, number + 1

    for kind, body in items:
        size = {'h1': H1, 'h2': H2}.get(kind, BODY)
        indent = 14 if kind in ('li', 'ol') else 0
        lines = wrap(font, body, size, width - indent)
        before = {'h1': size * 1.1, 'h2': size * 0.9}.get(kind, size * 0.45)
        need = before + size * LEADING * min(2, len(lines))
        if y - need < MARGIN and y < ph - MARGIN:
            new_page()
        elif y < ph - MARGIN:
            y -= before
        for n, line in enumerate(lines):
            if y - size * LEADING < MARGIN - 4:
                new_page()
            y -= size * LEADING
            if kind == 'li' and n == 0:
                doc.text(ops, MARGIN + 2, y, size, '•', gray=0.35)
            doc.text(ops, MARGIN + indent, y, size, line, gray=0.08 if kind.startswith('h') else 0.15)
        if kind == 'h1':
            ops.append(f'q 0.89 0.64 0.32 rg {MARGIN:.2f} {y - 7:.2f} 34 1.6 re f Q')
            y -= 8
    if ops or number == 1:
        new_page()
    pdf = doc.build({'Title': title, 'Author': author, 'Subject': subtitle, 'Producer': 'Meczup Atölye'})
    return {'pdf': pdf, 'pages': len(doc.pages), 'font': Path(font.path).name, 'cover': cover_kind}
