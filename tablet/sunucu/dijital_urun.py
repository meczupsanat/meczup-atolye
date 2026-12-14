"""GEL-026-D1 (a): Dijital ürün / rehber hattı (0 token; GEL-026 §4 D1-1, §3 #13).

Sahip "plak bakımı üzerine satılabilir bir PDF rehber hazırla" der; süreci Meczup kurar (Tasarı + Yazı + Pazarlama,
gerekirse Görsel ve Kurgu). Bu modül hattın eksik halkalarını tamamlar; ayrı ekran, form, komut yok:

* **Niş** — Tasarı Odası istemine uzun kuyruk niş kuralı: en az 3 satır ``NİŞ: <arama ifadesi> | talep: … |
  rekabet: … | dayanak: …`` ve ``SEÇİLEN NİŞ: …``. Uydurma sayı yasak; dayanak yoksa "tahmin".
* **Metin** — Yazı Atölyesi ürünün tam metnini sade biçimle yazar (``# `` / ``## `` / ``- ``); ilk satır
  ``ÜRÜN ADI: <başlık> | <alt başlık>``.
* **Mağaza** — Pazarlama ``MAĞAZA BAŞLIK / ETİKET / AÇIKLAMA / FİYAT`` satırlarını yazar.
* **Paket** — sonuç toplanırken (``chain_keeper.capture``) satırlar sahibe giden metinden ayrılır; Yazı teslimi
  bağımlılıksız PDF'e döner (``pdf_yazici``; Türkçe harfler gömülü yazı tipiyle), kapak eserin son JPEG/PNG'si ya
  da yazı kapağı; PDF + kapak + mağaza metni + niş notu tek ZIP olur. Sonucun altına tek satır gelir.
* **Okuma** — niş ya da mağaza satırı eksikse Meczup'un son okumasına yerel ipucu (``traces``).

Mağazaya yükleme sahipte kalır (S30 #7 kararı: dağıtım paketi Atölye'de, yükleme sahipte; herkese açık mağaza API'si
bağlı değil). "Paylaş" cevabına bu yüzden tek cümle eklenir (``share_note``)."""
import io
import json
import re
import zipfile

import workspace_tools as studio

STRONG = ('dijital ürün', 'dijital urun', 'e-kitap', 'ekitap', 'e kitap', 'planlayıcı', 'planlayici', 'çalışma kitabı',
          'calisma kitabi', 'şablon paketi', 'sablon paketi')
# Yol haritası 38: satış/mağaza sözü tek başına PDF ürünü demek değildir ("şarkıyı satılabilir yap", "Etsy'de
# baskı sat"); ancak işin kendisi belge türü bir ürünse (rehber, PDF, kontrol listesi...) ürün kuralları açılır.
SALE = ('satılabilir', 'satilabilir', 'satılık', 'satilik', 'mağazada sat', 'magazada sat', 'gumroad', 'etsy', 'shopier')
WEAK = ('rehber', 'kılavuz', 'kilavuz', 'pdf', 'kontrol listesi')
MAKE = re.compile(r'\b(?:hazırla|hazirla|yaz|üret|uret|oluştur|olustur|tasarla|çıkar|cikar)')
READ = re.compile(r'\b(?:oku|özetle|ozetle|incele|aktar|çevir|cevir|ekle|yükle|yukle)')
NICHE_RULE = ("Bu iş satılabilir bir dijital ürün (PDF rehber / planlayıcı). Önce uzun kuyruk niş ara: aranan ama az "
              "karşılanan, dar ve somut ifadeler. Teslimine en az 3 satır yaz: 'NİŞ: <arama ifadesi> | talep: "
              "yüksek/orta/düşük | rekabet: düşük/orta/yüksek | dayanak: <kaynak ya da gözlem>'. Sayı uydurma; "
              "dayanağın yoksa 'dayanak: tahmin' yaz. Sonra tek satır 'SEÇİLEN NİŞ: <ifade> — <neden>'.")
TEXT_RULE = ("Bu iş satılabilir bir PDF ürün. Ürünün TAM metnini yaz (özet değil): ilk satır 'ÜRÜN ADI: <başlık> | "
             "<tek satır alt başlık>'; bölümler '# ', ara başlıklar '## ', maddeler '- ' ya da '1. ' ile; tablo, "
             "görsel, bağlantı listesi ve kod bloğu yok. Okur bir şey yapabilsin: adım, kontrol listesi, örnek. "
             "Seçilen niş varsa ona yaz.")
STORE_RULE = ("Bu iş satılabilir bir dijital ürün. Mağaza metnini ayrı satırlarla yaz: 'MAĞAZA BAŞLIK: <en çok 80 "
              "karakter, aranan ifadeyle>', 'MAĞAZA ETİKET: <virgülle en çok 13 kısa etiket>', 'MAĞAZA AÇIKLAMA: "
              "<tek paragraf: kime, ne kazandırır, içinde ne var>', isteğe bağlı 'MAĞAZA FİYAT: <öneri ve kısa "
              "gerekçe>'. Satış vaadi abartma; içerikte olmayanı vaat etme.")
READ_RULE = ("'yerel_teknik_izler'de dijital ürün izi varsa (niş ya da mağaza satırı eksik) bunu ürünün satılabilirliği "
             "açısından değerlendir. ")
ROOM_RULES = {'Tasarı': ('dijital_urun_nis', NICHE_RULE), 'Redaktör': ('dijital_urun_metni', TEXT_RULE),
              'marketing': ('dijital_urun_magaza', STORE_RULE)}
COVER_LIMIT = 8 * 1024 * 1024

_KEYS = (('urun', r'(?:ÜRÜN|URUN)\s*ADI'), ('secilen', r'SEÇİLEN\s*NİŞ|SECILEN\s*NIS'), ('nis', r'NİŞ|NIS'),
         ('baslik', r'MAĞAZA\s*BAŞLIK|MAGAZA\s*BASLIK'), ('etiket', r'MAĞAZA\s*ETİKET\w*|MAGAZA\s*ETIKET\w*'),
         ('aciklama', r'MAĞAZA\s*AÇIKLAMA|MAGAZA\s*ACIKLAMA'), ('fiyat', r'MAĞAZA\s*FİYAT\w*|MAGAZA\s*FIYAT\w*'))
_LINE = re.compile(r'^\s*(?:[-*•]\s*)?(?:\*\*)?\s*(' + '|'.join(f'(?P<{k}>{p})' for k, p in _KEYS)
                   + r')\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(?P<value>.+?)\s*(?:\*\*)?\s*$', re.IGNORECASE)


def _fold(text):
    return ' '.join(str(text or '').replace('İ', 'i').replace('I', 'ı').lower().split())


def is_product(goal):
    """Satılabilir dijital ürün işi mi (0 token): güçlü söz yeter; satış sözü ancak belge türü bir ürünle; "rehber / PDF" gibi zayıf söz ancak üretme fiiliyle
    ve okuma/özetleme işi değilse ("bu PDF'i özetle" ürün değil)."""
    low = _fold(goal)
    def has(words):
        return any(re.search(r'(?<!\w)' + re.escape(w), low) for w in words)
    if has(STRONG):
        return True
    if not has(WEAK):
        return False
    if has(SALE):
        return bool(MAKE.search(low) or not READ.search(low))
    return bool(MAKE.search(low) and not READ.search(low))


def prompt_part(goal, room):
    if room not in ROOM_RULES or not is_product(goal):
        return {}
    key, rule = ROOM_RULES[room]
    return {key: rule}


def split(text):
    """Teslimden ürün satırları → (satırsız metin, {alan: [değer]})."""
    found, keep = {}, []
    for line in str(text or '').split('\n'):
        hit = _LINE.match(line)
        if hit:
            kind = next(k for k, _ in _KEYS if hit.group(k))
            values = found.setdefault(kind, [])
            if len(values) < 12:
                values.append(' '.join(hit.group('value').split()).strip(' *'))
            continue
        keep.append(line)
    return '\n'.join(keep).strip(), found


def strip(text):
    return split(text)[0]


def traces(goal, deliveries):
    """Meczup'un son okumasına yerel ipucu: niş ya da mağaza satırı eksik."""
    if not is_product(goal):
        return []
    rooms = {d.get('oda') for d in deliveries}
    joined = {}
    for d in deliveries:
        for k, v in split(d.get('teslim', ''))[1].items():
            joined.setdefault(k, []).extend(v)
    out = []
    if 'Tasarı' in rooms and len(joined.get('nis', [])) < 3:
        out.append('Dijital ürün: niş analizi eksik (3 NİŞ satırı yok)')
    if 'marketing' in rooms and not (joined.get('baslik') and joined.get('etiket') and joined.get('aciklama')):
        out.append('Dijital ürün: mağaza başlığı / etiketi / açıklaması eksik')
    if 'Redaktör' not in rooms:
        out.append('Dijital ürün: ürünün metnini yazan Yazı Atölyesi teslimi yok')
    return out


# ------------------------------------------------------------------ paket

def _slug(text):
    tr = str(text).translate(str.maketrans('çğıöşüÇĞİÖŞÜâîû', 'cgiosuCGIOSUaiu'))
    return (re.sub(r'[^A-Za-z0-9]+', '-', tr).strip('-').lower() or 'urun')[:60]


def _cover(db, root, work):
    for row in db.execute('SELECT id,name,size FROM assets WHERE work=? AND url IS NULL ORDER BY created DESC LIMIT 40',
                          (work,)).fetchall():
        name = str(row['name']).lower()
        if name.endswith(('.jpg', '.jpeg', '.png')) and 0 < int(row['size'] or 0) <= COVER_LIMIT \
                and not name.startswith('kapak-uretilecek'):
            try:
                return row['name'], (root / row['id']).read_bytes()
            except OSError:
                continue
    return '', b''


def _title(fields, goal):
    raw = (fields.get('urun') or [''])[0]
    title, _, sub = raw.partition('|')
    title = title.strip() or (fields.get('baslik') or [''])[0] or ' '.join(str(goal).split()[:8])
    return title.strip()[:120], sub.strip()[:160]


def package(db, root, work, goal, texts):
    """Sonuç toplanırken (0 token): ``texts`` = [(oda, ham teslim)]. Yazı teslimi PDF'e, hepsi tek ZIP'e. Döner:
    {'line', 'files'} ya da None (ürün işi değil ya da Yazı teslimi yok)."""
    import pdf_yazici
    import project_center
    if not is_product(goal):
        return None
    fields, body = {}, ''
    for room, text in texts:
        clean, got = split(text)
        for k, v in got.items():
            fields.setdefault(k, []).extend(v)
        if room == 'Redaktör' and len(clean) > len(body):
            body = clean
    if len(body) < 200:
        return None
    title, subtitle = _title(fields, goal)
    cover_name, cover = _cover(db, root, work)
    try:
        made = pdf_yazici.render(body, title=title, subtitle=subtitle, cover=cover or None)
    except ValueError:
        return None
    slug = _slug(title)
    pdf_name = slug + '.pdf'
    store = '\n'.join(filter(None, [
        'Başlık: ' + ((fields.get('baslik') or [title])[0]),
        'Etiketler: ' + ', '.join(t.strip() for t in fields['etiket'][0].split(',')[:13] if t.strip())
        if fields.get('etiket') else '',
        'Açıklama: ' + (fields.get('aciklama') or [''])[0] if fields.get('aciklama') else '',
        'Fiyat önerisi: ' + (fields.get('fiyat') or [''])[0] if fields.get('fiyat') else '',
        '', f'Dosya: {pdf_name} · {made["pages"]} sayfa · A5',
        'Kapak: ' + (cover_name if made['cover'] == 'görsel' else 'yazı kapağı (eserde uygun görsel yoktu)'),
    ]))
    niche = '\n'.join(['Seçilen niş: ' + v for v in fields.get('secilen', [])]
                      + ['Aday: ' + v for v in fields.get('nis', [])]) or 'Niş analizi teslimde yoktu.'
    meta = {'baslik': title, 'alt_baslik': subtitle, 'sayfa': made['pages'], 'yazi_tipi': made['font'],
            'kapak': made['cover'], 'magaza': {k: fields.get(k, []) for k in ('baslik', 'etiket', 'aciklama', 'fiyat')},
            'nis': fields.get('nis', []), 'secilen_nis': fields.get('secilen', []), 'hazirlandi': studio.stamp()}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(pdf_name, made['pdf'])
        if made['cover'] == 'görsel':
            zf.writestr('kapak' + ('.png' if cover[:4] == b'\x89PNG' else '.jpg'), cover)
        zf.writestr('magaza.txt', store + '\n')
        zf.writestr('nis.txt', niche + '\n')
        zf.writestr('kunye.json', json.dumps(meta, ensure_ascii=False, indent=2))
        zf.writestr('okubeni.txt', 'Mağazaya yükleme: PDF ürün dosyasıdır; kapak görseli ve magaza.txt mağaza '
                                   'sayfası içindir. Fiyat ve yayın kararı senin.\n')
    zip_name = slug + '-magaza-paketi.zip'
    project_center.save_file(db, root, work, pdf_name, made['pdf'], room='Redaktör', agent='Mizanpajcı')
    project_center.save_file(db, root, work, zip_name, buf.getvalue(), room='marketing', agent='Kampanya Stratejisti')
    line = f'Ürün hazır: {pdf_name} ({made["pages"]} sayfa) ve mağaza paketi {zip_name}.'
    if fields.get('secilen'):
        line += ' Seçilen niş: ' + fields['secilen'][0].rstrip('.') + '.'
    return {'line': line, 'files': [pdf_name, zip_name], 'pages': made['pages']}


def share_note(db, work):
    """"Paylaş" cevabına ek: ürün paketi bu eserde varsa yüklemenin sahipte olduğunu tek cümleyle söyler."""
    if not work or not db.execute("SELECT 1 FROM assets WHERE work=? AND name LIKE '%-magaza-paketi.zip'",
                                  (work,)).fetchone():
        return ''
    return ' Mağaza paketi eserde; mağazaya yükleme sende (mağaza bağlantısı yok).'
