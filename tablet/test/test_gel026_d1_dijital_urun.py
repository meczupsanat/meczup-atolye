"""GEL-026-D1 (a) · Dijital ürün / rehber hattı (0 token).

* Satılabilir ürün işinde Tasarı istemine uzun kuyruk niş kuralı, Yazı istemine tam metin + ürün adı, Pazarlama
  istemine mağaza satırları girer; "bu PDF'i özetle" ürün işi değildir.
* Sonuç toplanırken satırlar sahibe giden metinden ayrılır; Yazı teslimi gömülü yazı tipli PDF olur (Türkçe harfler
  metin olarak okunur), PDF + mağaza metni + niş notu tek ZIP; sonucun altına tek satır.
* Eserde JPEG/PNG varsa PDF kapağı o görsel olur; niş/mağaza satırı eksikse Meczup'un okumasına yerel ipucu.
* "Paylaş" cevabına "yükleme sende" tek cümlesi eklenir.
"""
import io
import json
import struct
import unittest
import zipfile
import zlib
from unittest.mock import patch

import pypdf

import atelier_hierarchy
import atolye
import dijital_urun
import pdf_yazici
from deneme_duzeni import PLATFORM_METNI, _platformlar
from test_m26_is_sonuc import Fixture

GOAL = 'plak bakımı üzerine satılabilir bir PDF rehber hazırla'
TEXT = '\n'.join([
    'ÜRÜN ADI: Plak Bakım Rehberi | İkinci el plakları yıllarca dinlemek için',
    'NİŞ: ikinci el plak temizliği evde | talep: orta | rekabet: düşük | dayanak: tahmin',
    'NİŞ: plak iğnesi ne zaman değişir | talep: orta | rekabet: düşük | dayanak: tahmin',
    '**NİŞ:** plak saklama nem | talep: düşük | rekabet: düşük | dayanak: tahmin',
    'SEÇİLEN NİŞ: ikinci el plak temizliği evde — somut ve az karşılanmış',
    'MAĞAZA BAŞLIK: İkinci El Plak Temizliği Rehberi (PDF)',
    'MAĞAZA ETİKET: plak, vinil, temizlik, pikap',
    'MAĞAZA AÇIKLAMA: Evde, pahalı makine olmadan plak temizlemenin adımları.',
    '# Giriş',
    'Plak, ışığı değil sesi saklayan bir yüzeydir; tozu, yağı ve nemi de saklar. Bu rehber ikinci el plağı '
    'evdeki malzemeyle güvenle temizlemeyi, iğneyi korumayı ve doğru saklamayı adım adım anlatır.',
    '## Gerekenler',
    '- Mikrofiber bez ve yumuşak fırça',
    '- Saf su, birkaç damla bulaşık deterjanı',
    '1. Plağı kenarından tut.',
    '2. Fırçayla oluk yönünde tozu al.',
    'Şimdi ılık suyla, ağır ağır; ğüşiöç İĞŞÜÖÇ harfleri doğru görünmeli.',
])


def _png_rgb(w=4, h=6):
    raw = b''.join(b'\x00' + b'\x40\x80\xc0' * w for _ in range(h))
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


class D1aTest(Fixture):
    def setUp(self):
        super().setUp()
        self.failing = False
        self.answer = TEXT

    def assets(self):
        with atolye.database() as db:
            return {r['name']: r['id'] for r in db.execute('SELECT id,name FROM assets WHERE work=?', (self.fx.work,))}

    def test_detection_and_room_rules(self):
        self.assertTrue(dijital_urun.is_product(GOAL))
        self.assertTrue(dijital_urun.is_product('yeni başlayanlar için bir planlayıcı'))
        self.assertFalse(dijital_urun.is_product("bu PDF'i özetle"))
        self.assertFalse(dijital_urun.is_product('antropoloji üzerine kısa bir yazı yaz'))
        # Yol haritası 38: satış sözü tek başına PDF ürün kurallarını açmaz.
        for goal in ('bu şarkıyı satılabilir bir sürüme getir', "Etsy'de satılık baskı için kapak tasarla",
                     'kısa filmi Gumroad üzerinden satılabilir yap', 'mağazada sat diye bir afiş üret'):
            self.assertFalse(dijital_urun.is_product(goal), goal)
            self.assertEqual(dijital_urun.prompt_part(goal, 'Redaktör'), {}, goal)
        for goal in ("Etsy'de satılık bir kontrol listesi", 'Gumroad için e-kitap', 'satılabilir PDF rehber hazırla'):
            self.assertTrue(dijital_urun.is_product(goal), goal)
        self.assertEqual(dijital_urun.prompt_part(GOAL, 'Tasarı'), {'dijital_urun_nis': dijital_urun.NICHE_RULE})
        self.assertEqual(dijital_urun.prompt_part(GOAL, 'Redaktör'), {'dijital_urun_metni': dijital_urun.TEXT_RULE})
        self.assertEqual(dijital_urun.prompt_part(GOAL, 'marketing'), {'dijital_urun_magaza': dijital_urun.STORE_RULE})
        self.assertEqual(dijital_urun.prompt_part(GOAL, 'Kurgu'), {})
        self.assertEqual(dijital_urun.prompt_part('kısa bir yazı yaz', 'Tasarı'), {})
        with atolye.database() as db:
            stage = {'room': 'marketing', 'agent': 'Kampanya Stratejisti', 'title': 'Pazarlama', 'focus': 'mağaza'}
            prompt = atelier_hierarchy._specialist_prompt(db, self.fx.work, stage, GOAL, 0, 1, root=atolye.asset_root())
        self.assertIn('dijital_urun_magaza', prompt)

    def test_result_hides_lines_builds_pdf_and_store_zip(self):
        run = self.launch(data={'goal': GOAL, 'rooms': ['Tasarı', 'Redaktör', 'marketing']})
        self.assertEqual(self.state(run)[0], 'awaiting_owner_approval')
        result = self.notices()[-1]
        for hidden in ('NİŞ:', 'MAĞAZA', 'ÜRÜN ADI'):
            self.assertNotIn(hidden, result)
        self.assertIn('Plak, ışığı değil sesi saklayan', result)
        self.assertIn('Ürün hazır: plak-bakim-rehberi.pdf (', result)
        self.assertIn('mağaza paketi plak-bakim-rehberi-magaza-paketi.zip. Seçilen niş: ikinci el plak temizliği '
                      'evde — somut ve az karşılanmış.', result)
        names = self.assets()
        pdf = (atolye.asset_root() / names['plak-bakim-rehberi.pdf']).read_bytes()
        reader = pypdf.PdfReader(io.BytesIO(pdf))
        self.assertGreaterEqual(len(reader.pages), 2)
        self.assertIn('Plak Bakım Rehberi', reader.pages[0].extract_text())
        body = ''.join(p.extract_text() for p in reader.pages[1:])
        self.assertIn('ğüşiöç İĞŞÜÖÇ', body)  # gömülü yazı tipi + ToUnicode: Türkçe harf metin olarak
        self.assertIn('Mikrofiber bez', body)
        self.assertNotIn('MAĞAZA', body)
        with zipfile.ZipFile(atolye.asset_root() / names['plak-bakim-rehberi-magaza-paketi.zip']) as zf:
            listed = set(zf.namelist())
            store = zf.read('magaza.txt').decode()
            niche = zf.read('nis.txt').decode()
        self.assertEqual(listed, {'plak-bakim-rehberi.pdf', 'magaza.txt', 'nis.txt', 'kunye.json', 'okubeni.txt'})
        self.assertIn('Başlık: İkinci El Plak Temizliği Rehberi (PDF)', store)
        self.assertIn('Etiketler: plak, vinil, temizlik, pikap', store)
        self.assertIn('yazı kapağı', store)
        self.assertIn('Aday: plak saklama nem', niche)
        with patch.object(atolye, 'platform_call', lambda work='': lambda prompt: json.dumps({p: PLATFORM_METNI[p] for p in _platformlar(prompt)})):  # B7: rehberin metni X'e sığmaz
            self.assertIn(PLATFORM_METNI['X'], self.say('Paylaş')['reply'])
        reply = self.say('evet')['reply']
        self.assertIn('Mağaza paketi eserde; mağazaya yükleme sende', reply)

    def test_cover_image_from_work_and_reading_traces(self):
        with atolye.database() as db:
            asset = atolye.studio.identifier()
            png = _png_rgb()
            atolye.asset_root().mkdir(parents=True, exist_ok=True)
            (atolye.asset_root() / asset).write_bytes(png)
            db.execute('INSERT INTO assets VALUES (?,?,?,?,?,?)',
                       (asset, self.fx.work, 'kapak.png', len(png), None, atolye.studio.stamp()))
        self.launch(data={'goal': GOAL, 'rooms': ['Redaktör']})
        names = self.assets()
        with zipfile.ZipFile(atolye.asset_root() / names['plak-bakim-rehberi-magaza-paketi.zip']) as zf:
            self.assertIn('kapak.png', zf.namelist())
            self.assertIn('Kapak: kapak.png', zf.read('magaza.txt').decode())
        self.assertIn('/Im1', (atolye.asset_root() / names['plak-bakim-rehberi.pdf']).read_bytes().decode('latin-1'))
        self.assertEqual(dijital_urun.traces(GOAL, [{'oda': 'Tasarı', 'teslim': 'NİŞ: a | talep: orta'},
                                                     {'oda': 'marketing', 'teslim': 'MAĞAZA BAŞLIK: x'}]),
                         ['Dijital ürün: niş analizi eksik (3 NİŞ satırı yok)',
                          'Dijital ürün: mağaza başlığı / etiketi / açıklaması eksik',
                          'Dijital ürün: ürünün metnini yazan Yazı Atölyesi teslimi yok'])
        self.assertEqual(dijital_urun.traces('kısa yazı yaz', [{'oda': 'Tasarı', 'teslim': ''}]), [])

    def test_ordinary_job_makes_no_product_files(self):
        self.launch()
        self.assertFalse([n for n in self.assets() if n.endswith(('.pdf', '-magaza-paketi.zip'))])


class PdfWriterTest(unittest.TestCase):
    def test_blocks_wrap_and_unsupported_cover_falls_back_to_text_cover(self):
        self.assertEqual(pdf_yazici.blocks('# Baş\n\n**kalın** ve *eğik*\nsürer\n- madde\n2) iki\n---'),
                         [('h1', 'Baş'), ('p', 'kalın ve eğik sürer'), ('li', 'madde'), ('ol', '2. iki')])
        font = pdf_yazici.pick_font('ğüş')
        lines = pdf_yazici.wrap(font, 'kelime ' * 60, 10, 200)
        self.assertTrue(all(font.width(line, 10) <= 200 for line in lines))
        made = pdf_yazici.render('Kısa metin.', title='Başlık', cover=b'GIF89a-desteklenmez')
        self.assertEqual(made['cover'], 'yazı')
        self.assertEqual(len(pypdf.PdfReader(io.BytesIO(made['pdf'])).pages), 2)
        self.assertIsNone(pdf_yazici.png_info(b'\x89PNG\r\n\x1a\n' + b'0' * 40))


if __name__ == '__main__':
    unittest.main()
