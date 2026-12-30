"""B13: Meczup'un yürüttüğü işte öğrenme ve kayıt, ajanın yazdığı gerçek metinden beslenir. Dört yer: düzeltmeden çıkan
kuralın örneği, ödeme vadesi, "Sonraki tur önerisi", durum kartı. Hepsi sohbetten iş vererek."""
import re
import unittest

import test_m29_vade
import atolye
import learning_loop
import vade
from deneme_duzeni import Atolye, _goal

SABIT = 'Yerel çalışma tamamlandı'
KONU = {  # konu → (ilk yazı, düzeltilmiş yazı)
    'bakırcı': ('Çarşının alt ucunda üç bakırcı kaldı; sabahları çekiç sesi hâlâ sokağa taşar. Ustalar kazanları '
                'kalaylarken eski müşterilerin adını sayar. Çıraklar başka mesleklere gitti, tezgâhların yarısı boş. '
                'Yine de her bayram öncesi kapıda sıra olur ve kazanlar yeniden parlar.',
                'Çarşıda üç bakırcı kaldı. Bayram öncesi kapıda yine sıra olur.'),
    'değirmen': ('Dere boyundaki değirmenlerin çoğu yıkıldı, taşları evlerin eşiğine gömüldü. Su hâlâ aynı oluktan '
                 'akıyor ama döndürecek çark yok. Köylüler buğdayı kasabaya götürüyor. Ayakta kalan tek değirmende '
                 'pazar günleri mısır öğütülüyor, un kokusu yamaca yayılıyor.',
                 'Derede tek değirmen ayakta. Pazar günleri mısır öğütüyor.'),
    'kilim': ('Kilim tezgâhı evin en aydınlık köşesine kurulur, ipler kökboyayla renklenir. Motiflerin her biri bir '
              'dileği anlatır; koçboynuzu gücü, elibelinde bereketi. Dokuyan kadınlar desenleri kâğıda çizmez, '
              'ezberden sayar. Bir kilim bazen bütün kışı alır ve baharda sandığa kalkar.',
              'Kilim ezberden dokunur. Her motif bir dilek taşır.'),
}


def konu(prompt):
    goal = _goal(prompt).lower()
    return next((k for k in KONU if k in goal), '')


def yazar(prompt):
    if not konu(prompt):
        return ''
    return KONU[konu(prompt)]['"kullanici_duzeltme_talimati"' in prompt]


class GercekMetin(unittest.TestCase):
    def test_kuralin_ornegi_yazinin_oncesi_ve_sonrasi(self):
        with Atolye() as a:
            a.gemini.metin = yazar
            for name in ('Bakırcılar', 'Su değirmenleri', 'Kilim motifleri'):
                self.assertTrue(a.ver(f'{name} üzerine kısa bir yazı yaz')[2], name)
                self.assertTrue(a.ver('düzelt, daha kısa yaz')[2], name)
                a.soyle('teşekkürler')
            for before, after in a.oku('SELECT before,after FROM edit_diffs ORDER BY created'):
                self.assertIn((before, after), KONU.values())
            rules = a.oku("SELECT id,proposed_instructions FROM skill_growth_candidates WHERE lesson_id LIKE 'diff:%'")
            self.assertEqual(len(rules), 1, 'aynı yönde üç düzeltme kural olmadı')
            print('--- kural önerisi\n' + rules[0][1])
            self.assertNotIn(SABIT, rules[0][1])
            self.assertIn('Önce: Kilim tezgâhı evin', rules[0][1])
            self.assertIn('Sonra: ' + KONU['kilim'][1], rules[0][1])
            self.assertNotIn('Şunları kullanma', rules[0][1])  # kısalan yazının kelimeleri yasak kelime değildir
            done = a.api('/api/telefon-karar', {'kind': 'skill_growth', 'id': rules[0][0], 'decision': 'approved'})
            self.assertTrue(done.get('activated'), done)
            self.assertTrue(a.ver('Deniz fenerleri üzerine kısa bir yazı yaz')[2])
            asked = [p for p in a.istemler('Deniz fenerleri üzerine') if 'Yazar ajanısın' in p[:200]][-1]
            self.assertIn('Önce: Kilim tezgâhı evin', asked)   # başka eserde de, öncesi ve sonrasıyla birlikte
            self.assertIn('Sonra: ' + KONU['kilim'][1], asked)

    def test_vade_kaydolur_ham_satir_gorunmez(self):
        def teklif(prompt):
            if '⟦vade|' not in prompt:
                return ''  # kuralı istemde görmeyen model satırı yazmaz
            price = '6.000' if '"kullanici_duzeltme_talimati"' in prompt else '5.000'
            return ('Sayın Kuzey Otel yetkilisi, lobiniz için üç aylık müzik seçkisi hazırlamayı öneriyoruz. Bedel '
                    f'{price} TL, ödeme 20 Ocak 2027.\n⟦vade|Tahsilat|Kuzey Otel|{price} TL|2027-01-20|Müzik seçkisi⟧')

        with Atolye() as a:
            a.gemini.metin = teklif
            kayit = 'SELECT p.kind,p.counterparty,p.amount,p.due,s.name FROM work_payments p LEFT JOIN assets s ON s.id=p.document'
            self.assertTrue(a.ver('Kuzey Otel’e 5.000 TL’lik, 20 Ocak vadeli bir teklif mektubu yaz')[2])
            found = a.oku(kayit)
            print('--- vade', found)
            self.assertEqual([r[:4] for r in found], [('Tahsilat', 'Kuzey Otel', 500000, '2027-01-20')])
            self.assertFalse(str(found[0][4]).endswith('.json'), 'belge diye iç rapor bağlandı')
            self.assertTrue(a.ver('düzelt, bedel 6.000 TL olsun')[2])
            self.assertEqual([r[:4] for r in a.oku(kayit)], [('Tahsilat', 'Kuzey Otel', 600000, '2027-01-20')])
            self.assertIn('eski hâline döndü', a.soyle('geri al')['reply'])  # sonuç satırdan sonra düşse de
            self.assertEqual(a.oku(kayit)[0][2], 500000)
            a.soyle('sil')
            self.assertTrue(a.oku('SELECT cancelled FROM work_payments')[0][0], 'silinen işin vadesi hatırlatılırdı')
            a.soyle('geri al')
            self.assertFalse(a.oku('SELECT cancelled FROM work_payments')[0][0])
            seen = [r[0] for r in a.oku('SELECT text FROM chain_results UNION ALL SELECT content FROM chain_results')]
            seen += [r[0] for r in a.oku('SELECT answer FROM meczup_conversation')]
            print('--- sahibin gördüğü', seen[0])
            self.assertTrue(any('Sayın Kuzey Otel' in t for t in seen))
            self.assertFalse([t for t in seen if '⟦' in t or 'vade|' in t])

    def test_sonraki_tur_kutuya_duser_yaziya_karismaz(self):
        idea = 'Atölye uygulamasına yazıları sesli okuyan bir düğme eklensin.'
        body = ('Hatırlatma uygulamaları günü böler. Bu uygulamaya sessiz saat özelliği eklenebilir, ekranı da '
                'sadeleştirilebilir. Yine de asıl iş alışkanlıktadır.')
        with Atolye() as a:
            a.gemini.metin = lambda p: body + '\n\nSonraki tur önerisi: ' + idea if 'Sonraki tur önerisi:' in p else body
            self.assertTrue(a.ver('Hatırlatma alışkanlığı üzerine kısa bir yazı yaz')[2])
            box = a.oku('SELECT text,source FROM next_round_ideas')
            print('--- kutu', box)
            self.assertEqual(box, [(idea, 'Oda teslimi')])  # yazının konusu olan uygulama önerisi kutuya düşmez
            text, content = a.oku('SELECT text,content FROM chain_results')[0]
            self.assertIn('asıl iş alışkanlıktadır', text)
            self.assertNotIn('Sonraki tur', text + content)

    def test_durum_karti_son_teslimin_kendisini_gosterir(self):
        with Atolye() as a:
            a.gemini.metin = yazar
            self.assertTrue(a.ver('Bakırcılar üzerine kısa bir yazı yaz')[2])
            a.soyle('teşekkürler')
            self.assertTrue(a.ver('bakırcılar yazısını İngilizceye çevir')[2])
            asked = [p for p in a.istemler('durum_karti') if 'İngilizceye çevir' in p][-1]
            card = re.search(r'## Son teslim(.{0,300})', asked).group(1)
            print('--- durum kartı', card[:200])
            self.assertIn('Çarşının alt ucunda üç bakırcı kaldı', card)
            self.assertFalse(a.istemler(SABIT))

    def test_kitabin_dizesi_kurala_ve_baska_eserin_istemine_girmez(self):
        from test_a9_kitap_korumasi import KITAP, SIIR, Deneme as Kitap
        yazilar = [' '.join(f'{n}. bölümde {w} üzerine düz bir açıklama cümlesi duruyor.' for n in range(1, 7))
                   for w in ('sunuş', 'tanıtım', 'duyuru')]

        def kapak(prompt):
            if KITAP not in prompt[:9000]:
                return ''
            at = next((i for i, w in enumerate(('sunuş', 'tanıtım', 'duyuru')) if w in _goal(prompt).lower()), 0)
            short = '"kullanici_duzeltme_talimati"' in prompt
            return ' / '.join(SIIR[at * 3:at * 3 + 3]) + '\n\n' + (yazilar[at][:70] if short else yazilar[at])

        with Atolye() as a:
            Kitap.kitap(self, a)
            a.ucretli_anahtar()
            a.gemini.metin = kapak
            for name in ('sunuş', 'tanıtım', 'duyuru'):
                self.assertTrue(a.ver(f'{KITAP} eseri için {name} yazısı yaz')[2], name)
                self.assertTrue(a.ver('düzelt, daha kısa yaz')[2], name)
                a.soyle('teşekkürler')
            stored = a.oku('SELECT before,after,note FROM edit_diffs')
            self.assertEqual(len(stored), 3)
            rules = a.oku("SELECT id,proposed_instructions FROM skill_growth_candidates WHERE lesson_id LIKE 'diff:%'")
            print('--- kitap işinden çıkan kural\n' + rules[0][1])
            self.assertFalse([d for d in SIIR if d in str(stored) + str(rules)])
            a.api('/api/telefon-karar', {'kind': 'skill_growth', 'id': rules[0][0], 'decision': 'approved'})
            before = len(a.gemini.calls)
            self.assertTrue(a.ver('Deniz fenerleri üzerine kısa bir yazı yaz')[2], 'başka eserin işi takıldı')
            free = [c['prompt'] for c in a.gemini.calls if c['ucretsiz']]
            self.assertTrue(any(c['ucretsiz'] for c in a.gemini.calls[before:]))
            self.assertFalse([p for p in free if any(d in p for d in SIIR)])


class VadeIsi(unittest.TestCase):
    """Düzeltilen teslim aynı işin kaydını günceller; sahibin kararı geri dönmez."""
    setUp, payments, job = (getattr(test_m29_vade.M29VadeTest, n) for n in ("setUp", "payments", "job"))

    def teslim(self, job, *rows):
        text = 'Teklif.\n' + '\n'.join(f'⟦vade|{r}⟧' for r in rows)
        with atolye.database() as db:
            row = db.execute('SELECT * FROM company_jobs WHERE id=?', (job,)).fetchone()
            vade.from_delivery(db, row, text)
        return [(p['counterparty'], p['amount'], bool(p['cancelled'])) for p in self.payments()]

    def test_zor_durumlar(self):
        job = self.job('mail', 'İş Birliği Sorumlusu')
        iki = ('Tahsilat|Kuzey|2.000 TL|2027-01-10|1. taksit', 'Tahsilat|Kuzey|3.000 TL|2027-02-10|2. taksit')
        self.assertEqual(self.teslim(job, *iki), [('Kuzey', 200000, False), ('Kuzey', 300000, False)])
        self.assertEqual(self.teslim(job, *reversed(iki)), [('Kuzey', 200000, False), ('Kuzey', 300000, False)])
        # Tek ödemeye indi: biri güncellenir, öteki iptal olur.
        self.assertEqual(sorted(self.teslim(job, 'Tahsilat|Kuzey|5.000 TL|2027-01-10|tek ödeme')),
                         [('Kuzey', 300000, True), ('Kuzey', 500000, False)])
        # Satır hiç yazılmadıysa kayıt durur.
        self.assertIn(('Kuzey', 500000, False), self.teslim(job))
        # Sahip "geri al" dedi: aynı işin yeni teslimi kaydı geri getirmez.
        with atolye.database() as db:
            db.execute('DELETE FROM work_payments WHERE amount=500000')
        self.assertNotIn(500000, [r[1] for r in self.teslim(job, 'Tahsilat|Kuzey|5.000 TL|2027-01-10|tek ödeme')])
        self.assertNotIn(600000, [r[1] for r in self.teslim(job, 'Tahsilat|Kuzey|6.000 TL|2027-01-10|tek ödeme')])
        # Başka iş kendi kaydını açar.
        self.assertIn(('Güney', 100000, False), self.teslim(self.job('mail', 'İş Birliği Sorumlusu'),
                                                            'Ödeme|Güney|1.000 TL|2027-03-01|baskı'))


class Ornek(unittest.TestCase):
    def test_uzun_yazida_fark_ornegin_icinde(self):
        head = ' '.join(f'{n}. cümle iki yazıda da aynı duruyor.' for n in range(30))
        before, after = learning_loop.ornek(head + ' Sonu çok uzun ve dolambaçlı bitiyor.', head + ' Kısa bitiyor.')
        self.assertIn('dolambaçlı', before)
        self.assertIn('Kısa bitiyor', after)
        self.assertEqual(learning_loop.ornek('Aynı.', 'Aynı.'), ('Aynı.', 'Aynı.'))
        self.assertTrue(learning_loop.ornek('x' * 900, 'x' * 500)[0])

    def test_farkli_yondeki_duzeltmeler_kural_olmaz(self):
        def f(note, before, after):
            return learning_loop._features({'note': note, 'before': before, 'after': after})
        long1, long2 = KONU['bakırcı'][0], KONU['kilim'][0]
        kisa = f('düzelt, daha kısa yaz', long1, KONU['bakırcı'][1])
        self.assertTrue(learning_loop._similar(kisa, f('biraz kısa tut', long2, KONU['kilim'][1])))
        for note in ('tarihi yanlış yazmışsın', 'başlığa eserin adını koy', 'Osmanlıca kelimeleri çıkar'):
            self.assertFalse(learning_loop._similar(kisa, f(note, long2, KONU['kilim'][1])), note)
            self.assertFalse(learning_loop._similar(kisa, f(note, long2, long2 + ' ' + long1)), note)
        # Aynı kelime geçiyor, ikisi de kısalmış, ama istenen başka şey.
        self.assertFalse(learning_loop._similar(f('tarihi yanlış yazmışsın', long1, KONU['bakırcı'][1]),
                                                f('tarihi başa al', long2, KONU['kilim'][1])))


if __name__ == '__main__':
    unittest.main()
