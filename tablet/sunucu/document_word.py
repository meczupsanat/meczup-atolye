"""The Word features supported by the editable text workspace."""
from difflib import SequenceMatcher
from html import escape
from io import BytesIO
from itertools import groupby
import re
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W = '{' + NS + '}'
ITALIC = 1
LINE_BREAK = 2
TEXT_LIMIT = 100000
XML_LIMIT = 8 * 1024 * 1024
TOKENS = re.compile(r'\n|[^\S\n]+|[^\s]+')


def _xml(archive, path):
    if archive.getinfo(path).file_size > XML_LIMIT:
        raise ValueError('Belge XML alanı çok büyük.')
    return ET.fromstring(archive.read(path))


def _italic(properties):
    if properties is not None:
        flag = properties.find(W + 'i')
        if flag is not None:
            return flag.get(W + 'val', '1').lower() not in ('0', 'false', 'off')
    return None


def _named_italics(styles):
    if styles is None:
        return {}
    definitions = {s.get(W + 'styleId'): s for s in styles.findall(W + 'style') if s.get(W + 'styleId')}
    resolved = {}
    for name in definitions:
        cursor = name
        visited = set()
        flag = None
        while cursor in definitions and cursor not in visited and cursor not in resolved:
            visited.add(cursor)
            node = definitions[cursor]
            flag = _italic(node.find(W + 'rPr'))
            if flag is not None:
                break
            parent = node.find(W + 'basedOn')
            cursor = parent.get(W + 'val') if parent is not None else None
        if flag is None:
            flag = resolved.get(cursor)
        resolved.update(dict.fromkeys(visited, flag))
    return {name: flag for name, flag in resolved.items() if flag is not None}


def read(path):
    try:
        with ZipFile(path) as archive:
            xml = _xml(archive, 'word/document.xml')
            definitions = _xml(archive, 'word/styles.xml') if 'word/styles.xml' in archive.namelist() else None
    except (BadZipFile, ET.ParseError, KeyError):
        raise ValueError('Geçerli bir DOCX belgesi seç.') from None

    named = _named_italics(definitions)
    parts = []
    flags = bytearray()

    def append(text, flag=0):
        text = text[:TEXT_LIMIT + 1 - len(flags)]
        parts.append(text)
        flags.extend(bytes([flag]) * len(text))

    for index, paragraph in enumerate(xml.iter(W + 'p')):
        if index:
            append('\n')
        if len(flags) > TEXT_LIMIT:
            break
        paragraph_style = paragraph.find(f'{W}pPr/{W}pStyle')
        paragraph_italic = named.get(paragraph_style.get(W + 'val'), False) if paragraph_style is not None else False
        for run in paragraph.iter(W + 'r'):
            properties = run.find(W + 'rPr')
            italic = _italic(properties)
            if italic is None:
                fallback = properties.find(W + 'rStyle') if properties is not None else None
                italic = named.get(fallback.get(W + 'val'), paragraph_italic) if fallback is not None else paragraph_italic
            for child in run:
                flag = ITALIC if italic else 0
                if child.tag == W + 't':
                    append(child.text or '', flag)
                elif child.tag == W + 'tab':
                    append('\t', flag)
                elif child.tag in (W + 'br', W + 'cr'):
                    append('\n', flag | LINE_BREAK)
                if len(flags) > TEXT_LIMIT:
                    return ''.join(parts)[:TEXT_LIMIT], bytes(flags[:TEXT_LIMIT]), True
    return ''.join(parts)[:TEXT_LIMIT], bytes(flags[:TEXT_LIMIT]) if any(flags[:TEXT_LIMIT]) else b'', len(flags) > TEXT_LIMIT


def revised_styles(before, old_flags, after):
    if not old_flags or len(old_flags) != len(before):
        return b''
    if before == after:
        return old_flags
    old = list(TOKENS.finditer(before))
    new = list(TOKENS.finditer(after))
    revised = bytearray(len(after))
    matcher = SequenceMatcher(None, [m[0] for m in old], [m[0] for m in new])
    for operation, old_start, old_end, new_start, new_end in matcher.get_opcodes():
        if new_start == new_end:
            continue
        start, stop = new[new_start].start(), new[new_end - 1].end()
        if operation == 'equal':
            revised[start:stop] = old_flags[old[old_start].start():old[old_end - 1].end()]
        elif operation == 'replace':
            flag = old_flags[old[old_start].start()] & ITALIC
            revised[start:stop] = bytes([flag]) * (stop - start)
        elif 0 < old_start < len(old):
            left = old_flags[old[old_start - 1].end() - 1]
            right = old_flags[old[old_start].start()]
            revised[start:stop] = bytes([left & right & ITALIC]) * (stop - start)
    return bytes(revised) if any(revised) else b''


def _run(text, italic):
    pieces = []
    for value in re.split(r'([\n\t])', text):
        if value == '\n':
            pieces.append('<w:br/>')
        elif value == '\t':
            pieces.append('<w:tab/>')
        elif value:
            pieces.append('<w:t xml:space="preserve">' + escape(value) + '</w:t>')
    properties = '<w:rPr><w:i/></w:rPr>' if italic else ''
    return '<w:r>' + properties + ''.join(pieces) + '</w:r>'


def export(text, flags):
    flags = flags or bytes(len(text))
    paragraphs = []
    start = 0
    boundaries = [i for i, (char, flag) in enumerate(zip(text, flags)) if char == '\n' and not flag & LINE_BREAK]
    for end in [*boundaries, len(text)]:
        runs = (
            _run(''.join(char for char, _ in run), italic)
            for italic, run in groupby(zip(text[start:end], flags[start:end]), key=lambda pair: pair[1] & ITALIC)
        )
        paragraphs.append('<w:p>' + ''.join(runs) + '</w:p>')
        start = end + 1

    output = BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as archive:
        archive.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        archive.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        archive.writestr('word/document.xml', '<w:document xmlns:w="' + NS + '"><w:body>' + ''.join(paragraphs) + '</w:body></w:document>')
    return output.getvalue()


def preview(text, flags):
    if not flags:
        return escape(text)
    parts = []
    for italic, run in groupby(zip(text, flags), key=lambda pair: pair[1] & ITALIC):
        value = escape(''.join(char for char, _ in run))
        parts.append('<i>' + value + '</i>' if italic else value)
    return ''.join(parts)
