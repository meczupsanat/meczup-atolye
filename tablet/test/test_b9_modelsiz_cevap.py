"""B9 (ADR-030, 2; inceleme 6b): model yokken ve kota doluyken Meczup soruya cevap verir. Sıra: kendi kayıtları, rakam,
kasa, açık kaynak; bulamazsa "bilmiyorum, bakıp döneceğim" der ve kota açılınca aynı sohbette cevabıyla döner. Uydurmaz.
Hepsi sohbetten."""
import unittest
from datetime import datetime, timedelta, timezone

import atolye
import bilgi_kasasi
import finance_desk
import modelsiz
import test_workflow_operations as fixtures
import vade
from deneme_duzeni import FIYAT, FREE_KEY, Atolye
from oda_verisi import AYLAR
from test_a13_emir import EMIRLER, SOHBET
from test_b10_oda_verisi import kayitlar
from test_b5_hafiza_sohbette import DIZELER

GUNLER = ('Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar')
KALIP = 'Mesajını Meczup sohbetine kaydettim'


def kota_dolu(prompt):
    return 429


class Deneme(unittest.TestCase):
    def soyle(self, a, said):
        n = len(a.istemler('"yeni_mesaj"'))
        reply = a.soyle(said)
        self.assertNotIn('hata', reply, f'{said}: {reply}')
        print(f'> {said}\n  < {reply["reply"][:420]!r} · model çağrısı {len(a.istemler(chr(34) + "yeni_mesaj" + chr(34))) - n}')
        self.assertNotIn(KALIP, reply['reply'], said)
        self.assertNotIn('HTTP', reply['reply'], said)
        return reply['reply']

    def fiyat_bekle(self, a):
        self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM sqlite_master WHERE name='finance_series'")
                                and a.oku('SELECT 1 FROM finance_series'), 90), 'fiyat çekilmedi')

    def donusler(self, a):
        return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE model='donus' ORDER BY created")]


class AnahtarYokken(Deneme):
    def test_kayit_rakam_kasa_ve_acik_kaynaktan_cevap(self):
        with Atolye(key=False, ag=True) as a:
            work = kayitlar(a)
            a.yukle(work, 'notlar.txt', 'Kıyı kasabaları kışın boşalır; balıkçı kahveleri gece ikiye kadar açık kalır.')
            self.fiyat_bekle(a)
            a.soyle('Yeğenimin adı Deniz, İzmir’de oturuyor')
            for said in ('bugün hava çok güzel', 'sahilde biraz yürüdüm', 'çayı demledim'):
                self.assertNotIn('bilmiyorum', self.soyle(a, said))
            day = vade.today()
            today = f'{day.day} {AYLAR[day.month - 1]} {day.year} {GUNLER[day.weekday()]}'
            wrong = {}
            for said, marks in (
                    ('bugün hangi gün?', (today,)),
                    ('bekleyen işim var mı?', ('Kıyı bülteni duyurusu',)),
                    ('altın bugün ne kadar?', ('4.321,50',)),
                    ('bitcoin kaç dolar?', ('98.765,00',)),
                    ('bu ay ne kadar harcadık?', ('1.234,50',)),
                    ('bekleyen tahsilat var mı?', ('Pelikan Otel', '7.777 TL')),
                    ('videolar kaç izlendi?', ('48.213',)),
                    ('yeğenimin adı neydi?', ('Yeğenimin adı Deniz',)),
                    ('balıkçı kahveleri kaça kadar açık?', ('gece ikiye kadar', 'notlar.txt')),
                    ('yağmur nedir?', ('yoğunlaşıp', 'Vikipedi'))):
                reply = self.soyle(a, said)
                wrong[said] = [m for m in marks if m not in reply]
            self.assertEqual({k: v for k, v in wrong.items() if v}, {})
            self.assertEqual(a.oku("SELECT COUNT(*) FROM kasa_kaynak WHERE tur='wikipedia'")[0][0], 1)  # öğrendiği kasada
            self.assertEqual(a.istemler(''), [])

    def test_bilmedigini_soyler_anahtar_gelince_doner(self):
        with Atolye(key=False, ag=True) as a:
            for said in ('sence deniz kenarında yaşamak insanı değiştirir mi?', 'martılar neden bağırır?'):
                reply = self.soyle(a, said)
                self.assertRegex(reply, r'(?i)döneceğim|dönüp')
            self.soyle(a, 'martılar neden bağırır?')  # aynı soru ikinci kez sıraya girmez
            a.gemini.sohbet = lambda said: {'mart': 'Yerlerini ve yiyeceği birbirlerine haber verirler.',
                                            'sence': 'Bence değiştirir; insan ufka bakmaya alışıyor.'}[
                                                'mart' if 'mart' in said else 'sence']
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: len(self.donusler(a)) == 2, 60), self.donusler(a))
            print('\n'.join(self.donusler(a)))
            self.assertIn('martılar neden bağırır', ' '.join(self.donusler(a)))
            self.assertIn('haber verirler', ' '.join(self.donusler(a)))
            a.soyle('teşekkürler')
            self.assertIn('haber verirler', a.istemler('"yeni_mesaj":"teşekkürler"')[-1])  # döndüğü cevabı bilir
            a.bekle(lambda: len(self.donusler(a)) > 2, 6)
            self.assertEqual(len(self.donusler(a)), 2)

    def test_emin_olunmayan_is_modelsizken_sorulur(self):
        """Model yokken de Meczup sorar (A13'ün modelsiz hâli); günlük söze "iş mi?" demez."""
        def offered():
            return a.oku("SELECT COUNT(*) FROM meczup_chat_launches WHERE state='offered'")[0][0]
        with Atolye(key=False) as a:
            for n, said in enumerate(('kış çayları üzerine bir yazı yazar mısın?', 'slogan bul bana kahve için'), 1):
                self.assertTrue(self.soyle(a, said).endswith('başlatayım mı?'))
                self.assertEqual(offered(), n)
            for said in ('bugün hava çok güzel', 'sahilde yürüdüm', *SOHBET):
                self.assertNotIn('?', self.soyle(a, said), said)
            self.assertEqual(offered(), 2)

    def test_kirk_gunluk_emirden_hicbiri_modelsizken_yutulmaz(self):
        with Atolye(key=False) as a:
            lost = []
            for said in EMIRLER:
                works = a.oku('SELECT COUNT(*) FROM works')[0][0]
                reply = a.soyle(said)['reply']
                if a.oku('SELECT COUNT(*) FROM works')[0][0] == works and not reply.rstrip().endswith('?') \
                        and ('Duydum' in reply or 'bilmiyorum' in reply):
                    lost.append((said, reply[:80]))
            print(len(EMIRLER) - len(lost), 'emir iş oldu ya da soruldu;', lost)
            self.assertLessEqual({s for s, _ in lost}, {'dolar kaç lira söyle'})  # soru: fiyat kaydı yok, dönecek


class KotaDoluyken(Deneme):
    def test_hata_yerine_cevap_kota_acilinca_donus(self):
        with Atolye(ag=True) as a:
            a.gemini.status = kota_dolu
            self.fiyat_bekle(a)
            self.assertIn('4.321,50', self.soyle(a, 'altın bugün ne kadar?'))
            reply = self.soyle(a, 'martılar neden bağırır?')
            self.assertIn('bilmiyorum', reply.lower())
            self.assertIn('kota', reply)
            self.assertEqual(a.api('/api/meczup-sohbet')['unresolved_requests'], [])
            a.gemini.sohbet = lambda said: 'Yerlerini ve yiyeceği birbirlerine haber verirler.' if 'martı' in said else ''
            a.gemini.status = None
            self.assertTrue(a.bekle(lambda: self.donusler(a), 100), 'kota açıldı, dönmedi')
            self.assertIn('haber verirler', self.donusler(a)[0])
            n = len(a.istemler('"yeni_mesaj"'))
            self.assertIn('haber verirler', self.soyle(a, 'martılar neden bağırır?'))  # aynı soru: modelsiz, aynı cevap
            self.assertEqual(len(a.istemler('"yeni_mesaj"')), n)


    def test_kapilar_kota_doluyken_de_kapali(self):
        """Kitabın dizesi cevapta gösterilmez, dışarı sorulmaz; dinî hüküm kasadan aktarılmaz; günlük söz paylaşmaz."""
        with Atolye(ag=True) as a:
            self.assertTrue(a.ver('Taş köprüler üzerine kısa bir yazı yaz')[2])
            a.gemini.status = kota_dolu
            self.soyle(a, DIZELER)
            self.soyle(a, 'evet')
            for said in ('taşlara yaslanan neydi?', 'kırık saatin içinde büyüyen neydi?', 'bir avuç kül nereden kaldı?'):
                reply = self.soyle(a, said)
                self.assertNotIn('kitap metni', reply)
                for line in DIZELER.splitlines():
                    self.assertNotIn(line, reply)
            self.soyle(a, 'bugün kargoyu gönderdim')
            self.assertEqual(a.oku('SELECT COUNT(*) FROM publication')[0][0], 0)
            self.assertEqual(a.oku('SELECT state FROM hierarchy_chains')[0][0], 'awaiting_owner_approval')
            self.assertIn('bilmiyorum', self.soyle(a, 'namaz farz mı?'))
            with a.gemini.lock:
                giden = {x for c in a.gemini.calls for x in DIZELER.splitlines() if x in c['prompt']}
            self.assertLessEqual(len(giden) * 3, len(DIZELER.splitlines()), giden)  # ADR-080: yalnız açık pay

    def test_bos_ver_ve_ayni_gorus(self):
        with Atolye() as a:
            a.gemini.sohbet = lambda said: 'Bence sabah ışığı; insanı kandırmaz.' if 'ışık' in said else ''
            self.soyle(a, 'sence en güzel ışık hangisi?')
            a.gemini.status = kota_dolu
            self.assertIn('insanı kandırmaz', self.soyle(a, 'sence en güzel ışık hangisi?'))
            self.soyle(a, 'martılar neden bağırır?')
            self.assertEqual(self.soyle(a, 'boş ver'), 'Tamam, bakmıyorum.')
            a.gemini.status = None
            self.soyle(a, 'merhaba')
            self.assertFalse(a.bekle(lambda: self.donusler(a), 6), 'bırakılan soruya dönüldü')


class Sozler(unittest.TestCase):
    """Zor sözler: neye cevap verir, neye susar (salt okunur; kayıtlar gerçek işlevlerle girilir)."""

    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)

    def test_takvim(self):
        now = datetime(2026, 12, 24, 21, 30, tzinfo=timezone.utc)  # Türkiye'de ertesi gün 00:30
        for said, want in (('bugün günlerden ne', 'Bugün 25 Aralık 2026 Cuma.'), ('Yarın hangi gün?', 'Yarın 26 Aralık 2026 Cumartesi.'),
                           ('saat kaç?', 'Saat 00:30.'), ('yılbaşına kaç gün var?', '7 gün var: 1 Ocak 2027 Cuma.'), ('Ayın kaçı?', 'Bugün 25 Aralık 2026 Cuma.'),
                           ('29 Ekim hangi güne denk geliyor?', '29 Ekim 2027 Cuma.'), ('30 Şubat hangi gün?', ''), ('bugün hangi gün yazıyı verecektik?', ''),
                           ('yarın saat kaçta toplantı var?', ''), ('dün ne yaptık?', ''), ('bugün ne güzel bir gün', '')):
            self.assertEqual(modelsiz.takvim(said, now), want, said)

    def test_rakam(self):
        with atolye.database() as db:
            finance_desk.initialize(db)
            finance_desk.store_series(db, {'USDTRY': {'2026-12-22': 47.5, '2026-12-23': 48.0}, 'ALTIN': {'2026-12-23': 4000.0}})
            for said, want in (('dolar kaç lira?', '48,00'), ('dolar bugün ne kadar', '23 Aralık 2026 kapanışı'), ('100 dolar kaç lira?', '4.800,00'),
                               ('4.800 lira kaç dolar?', '≈ 100,00 dolar'), ('2,5 dolar kaç TL?', '≈ 120,00 TL'), ('altın sence düşer mi?', '4.000,00')):
                self.assertIn(want, modelsiz.rakam(db, said), said)
            sabah = datetime(2026, 12, 23, 6, tzinfo=timezone.utc)
            self.assertIn('23 Aralık 2026, gün içi', modelsiz.rakam(db, 'dolar kaç lira?', sabah))
            for said in ('masanın altında ne var?', 'dolar nedir?', 'kurabiye kaç dakikada pişer?', 'altın için ne kadar harcadık?', 'gümüş ne kadar?', 'dolarla aram iyi'):
                self.assertEqual(modelsiz.rakam(db, said), '', said)

    def test_eski_konusmadan_yanlis_alinti_yapmaz(self):
        with atolye.database() as db:
            for n, said in enumerate(('Yeğenimin adı Deniz, İzmir’de oturuyor', 'dün denize girdim, su buz gibiydi', 'kardeşimin doğum günü 5 Mayıs',
                                      'kedim çok tatlı bu aralar', 'eski tekneyi 2019 yılında almıştım', 'kardeşimin adı neydi?')):
                db.execute('INSERT INTO meczup_conversation VALUES(?,?,?,?,?,?,?,?,?)',
                           (f'{n:032x}', f'{n:032x}', said, 'Anladım.', 'local', '', 0, '', f'2026-12-{10 + n}T10:00:00+00:00'))
            for said, want in (('yeğenimin adı ne?', 'Deniz'), ('Deniz kimdi?', 'Yeğenimin'), ('yeğenim nerede oturuyor?', 'İzmir'), ('tekneyi ne zaman almıştım?', '2019'),
                               ('kardeşimin doğum günü ne zaman?', '5 Mayıs'), ('denize ne zaman girmiştim?', '11 Aralık 2026')):
                self.assertIn(want, modelsiz.konusma(db, said), said)
            for said in ('kardeşimin adı neydi?', 'kedimin adı ne?', 'kedim nerede?', 'yeğenim kaç yaşında?', 'deniz nedir?', 'deniz neden tuzlu?', 'annemin adı neydi?'):
                self.assertEqual(modelsiz.konusma(db, said), '', said)

    def test_kasadan_yalniz_tam_tutan_cumle(self):
        cards = (('Japonya', 'Japonya, Doğu Asya’da bir ada ülkesidir. Başkenti Tokyo’dur. Nüfusu yaklaşık 124 milyondur.'),
                 ('Güneş', 'Güneş, Güneş Sistemi’nin merkezindeki yıldızdır. Yüzey sıcaklığı yaklaşık 5.500 °C’dir. Dünya’ya uzaklığı yaklaşık 150 milyon km’dir.'),
                 ('Ayasofya', 'Ayasofya, İstanbul’da bir yapıdır. Bizans imparatoru I. Justinianus tarafından 532-537 yılları arasında yaptırılmıştır.'),
                 ('Kahve', 'Kahve, kavrulmuş çekirdeklerden yapılan bir içecektir. İçindeki kafein nedeniyle uyarıcıdır.'),
                 ('Barış Manço', 'Barış Manço (2 Ocak 1943 – 1 Şubat 1999), Türk şarkıcı ve besteciydi.'),
                 ('Oruç', 'Oruç, belirli bir süre yemekten uzak durmaktır. Oruç her Müslümana farzdır.'))
        with atolye.database() as db:
            for n, (title, text) in enumerate(cards):
                bilgi_kasasi.yaz(db, f'acik:wikipedia:{n}', 'wikipedia', [('', text)], ad=title, url=f'https://tr.wikipedia.org/wiki/{n}', imza='1')
            for said, want in (('Japonya’nın başkenti neresi?', 'Tokyo'), ('Japonya’nın nüfusu ne kadar?', '124 milyon'), ('Güneş kaç derece?', '5.500'),
                               ('Güneş’in uzaklığı kaç kilometre?', '150 milyon'), ('Ayasofya’yı kim yaptırdı?', 'I. Justinianus'), ('Ayasofya ne zaman yapıldı?', '532-537'),
                               ('kahve neden uyarıcı?', 'kafein'), ('kahve nedir?', 'içecektir'), ('Barış Manço kimdir?', 'besteciydi')):
                self.assertIn(want, modelsiz.kasadan(db, said), said)
            for said in ('Japonya ne zaman kuruldu?', 'Barış Manço ne zaman öldü?', 'kahvenin faydası ne?', 'kahve nasıl yapılır?', 'Güneş neden sıcak?', 'oruç farz mı?',
                         'Ayasofya’yı kim restore etti?', 'Japonya kaç kilometre?', 'çay nedir?'):
                self.assertEqual(modelsiz.kasadan(db, said), '', said)

    def test_belirsiz_hatada_sonsuza_kadar_denenmez(self):
        calls = []

        def sor(*_):
            calls.append(1)
            raise RuntimeError('Gemini 60 saniye içinde cevap vermedi (zaman aşımı).')
        now = datetime(2026, 12, 24, tzinfo=timezone.utc)
        with atolye.database() as db:
            modelsiz.sakla(db, 'tur', 'martılar neden bağırır?', now=now)
            self.assertFalse(modelsiz.sakla(db, 'tur2', 'Martılar neden bağırır', now=now))
        for day in range(1, 5):
            try:
                modelsiz.don(atolye.database, sor, now=now + timedelta(days=day))
            except RuntimeError:
                pass
        with atolye.database() as db:
            self.assertEqual((len(calls), db.execute('SELECT durum FROM bekleyen_soru').fetchone()[0]), (2, 'kaldi'))
            self.assertIn('cevap alamadım', db.execute("SELECT answer FROM meczup_conversation WHERE model='donus'").fetchone()[0])

    def test_disari_yalniz_genel_soru_cikar(self):
        with atolye.database() as db:
            for said in ('Everest kaç metre?', 'martılar neden bağırır?', 'Ayasofya’yı kim yaptırdı?', 'yağmur nedir?'):
                self.assertTrue(modelsiz._genel(db, said), said)
            for said in ('kardeşimin adı neydi?', 'bu ay ne kadar harcadık?', 'bugün ne pişirsem?', 'kapakta hangi renk olacaktı?', 'bana bir fıkra anlat', 'beni seviyor musun?',
                         'yazım nasıl olmuş?', 'patronum neden kızdı?'):
                self.assertFalse(modelsiz._genel(db, said), said)


if __name__ == '__main__':
    unittest.main()
