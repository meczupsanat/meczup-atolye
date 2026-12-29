"""C1 ve C2: sanat dışı işe sanat yöntemi, kanalın kimliği ve kömür-amber rengi gitmez; kendi serisinde eksiksiz gider. Günlük
notun konusu sabit değildir. İşler sohbetten verilir, ajanlara giden istemlere bakılır."""
import json
import re
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import atolye
import sahte_model
import character_engine
import memory_layers
import sanat
import test_workflow_operations as fixtures
import workspace_tools as studio
from deneme_duzeni import Atolye

SANAT = re.compile(r'siluet|amber|yağlı ?boya|kömür|lacivert|\bK01|\bD01|mühürlü|asıl nüsha|boğaz pürüzü|İlk harften|Kimseye Etmem|kıta boşluk|çalma liste|'
                   r'müzik liste|16-bit PCM|Kredi bloğu|kredi bloğu', re.I)
DISI = ('Zeytinyağı markası için sulu boya kapak tasarla', 'Kahve dükkânı için sulu boya afiş tasarla', 'Spor salonu için klip hazırla',
        'Komşu otele iş birliği teklifi yaz', 'Fırın için indirim kampanyası hazırla', 'Kiracıya ihtarname taslağı yaz',
        'Çay ocağı için paylaşım takvimi hazırla')


class Istemler(unittest.TestCase):
    def test_sanat_disi_isler(self):
        with Atolye() as a:
            for said in DISI:
                self.assertTrue(a.ver(said)[2], said)
                a.soyle('teşekkürler')
            leaked = {}
            for p in a.istemler('ajanısın'):
                who = re.search(r"odasındaki (.+?) ajanısın", p[:200])
                goal = re.search(r'"kullanici_ana_hedefi": "(.*?)"', p)
                found = sorted({m.group(0).lower() for m in SANAT.finditer(p)})
                print(f"  {goal.group(1) if goal else '?'} · {who.group(1) if who else '?'} → {found or 'temiz'}")
                if found:
                    leaked[(goal and goal.group(1), who and who.group(1))] = found
            self.assertEqual(leaked, {})
            self.assertGreaterEqual(len(a.istemler('ajanısın')), len(DISI))
            for p in a.istemler('KARAR: HAZIR'):  # Meczup'un son okuması da siluet istemez
                self.assertFalse(re.search(r'gölge siluet|kredi bloğu', p), p[:200])

    def test_kendi_serisinde_eksiksiz(self):
        with Atolye() as a:
            a.ucretli_anahtar()
            a.eser('Eşik', 'Video', ('Kurgu', 'Müzisyen'))
            self.assertTrue(a.ver('Eşik için kapak görseli tasarla')[2])
            asked = ' '.join(p for p in a.istemler('ajanısın') if 'Görsel ve Kurgu' in p[:200])
            for word in ('siluet', 'amber', 'K01', 'Görsel dünya', 'Meczup kimliği'):
                self.assertTrue(word in asked, word)


class AltyaziKarari(unittest.TestCase):
    def test_videodan_soz_edilen_her_iste_gecerli(self):
        """Karar her videoda geçerlidir: türü video olmayan eserde video ya da altyazı istenince de ajana gider; kanalın
        öbür kararları yine gitmez."""
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        work = fx.api('/api/eser', {'title': 'Kahve fuarı', 'kind': 'Diğer', 'rooms': ['Kurgu', 'Redaktör']})['id']

        def giden(said):
            with atolye.database() as db:
                return {d['seed_no'] for d in memory_layers.recall(db, work=work, room='Kurgu', query=said, limit=16)['decisions']}
        for said in ('altyazı çıkar', 'videoya altyazı çıkar', 'videolara İngilizce altyazı ekle', 'Fuar için klip hazırla', 'dublajı kapat',
                     'fuar VİDEOSU hazırla', 'altyazıları düzelt'):
            self.assertEqual(giden(said), {2}, said)
        for said in ('Fuar için afiş tasarla', 'fuar davetini paylaş', 'görsel hazırla', 'yayın takvimi yaz', 'kapak yap'):
            self.assertEqual(giden(said), set(), said)


class Kart(unittest.TestCase):
    def setUp(self):
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        self.root = Path(tempfile.mkdtemp())
        no_ffmpeg = patch.object(character_engine.shutil, 'which', return_value=None)
        no_ffmpeg.start()
        self.addCleanup(no_ffmpeg.stop)

    def post(self, topic, **more):
        with atolye.database() as db:
            made = character_engine.generate_post(db, {'topic': topic, 'platforms': ['Instagram'], 'body': 'Kısa bir metin.', **more}, root=self.root)['posts'][0]
            return (self.root / made['media_asset_id']).read_text(encoding='utf-8')

    def test_kartin_rengi_konusundan(self):
        for topic in ('Merkez Bankası faizi sabit tuttu', 'Yeni yapay zekâ modeli çıktı', 'Su tasarrufu'):
            card = self.post(topic)
            self.assertNotIn('MECZUP SANAT', card, topic)
            self.assertNotIn('#e2a452', card, topic)
            self.assertIn('MECZUP · INSTAGRAM', card)
        for topic in ('Yeni bir beste üzerine', 'Şiirde sessizlik'):
            card = self.post(topic)
            self.assertIn('MECZUP SANAT', card, topic)
            self.assertIn('#e2a452', card, topic)

    def test_yontem_ve_beceri_ayni_kuraldan(self):
        for agent in {a for agents in studio.ROOMS.values() for a in agents}:
            self.assertFalse(SANAT.search(sanat.yontem(agent)), agent)
        self.assertIn('siluet', sanat.yontem('Ressam', 'ses_ve_yanki'))
        self.assertIn('siluet', sanat.yontem('Ressam', 'ses_ve_yanki'))
        self.assertIn('Asıl nüsha', sanat.yontem('Mizanpajcı', 'muhurlu_kitap'))


class GunlukNot(unittest.TestCase):
    """C2: konu o gün neyle uğraşıldığından gelir, tekrar etmez, "sanat" diye dayatılmaz."""

    def setUp(self):
        sahte_model.denetim_gecer(self)
        fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        fx.setUp()
        self.addCleanup(fx.doCleanups)
        with atolye.database() as db:
            db.execute("UPDATE works SET created='2020-01-01T00:00:00+00:00'")
            self.hesap(db)

    def hesap(self, db):
        db.execute("INSERT INTO social_accounts(id,provider,platform,mode,account_id,label,created,updated) VALUES('h','x','X','','h1','X','','')")

    def gun(self, day, asked):
        made = character_engine.proactive_cycle(atolye.database, model_call=lambda p: asked.append(p) or json.dumps(
            {'metinler': {'X': {'soz': 'bugünü', 'metin': 'Bugünün notu.'}}}), now=day)
        return [p for p in made if p['source_kind'].startswith(('gunluk', 'gundem'))]

    def test_konu_her_gun_ayni_degil(self):
        start, asked, topics = datetime(2027, 2, 15, 9, tzinfo=timezone.utc), [], []
        with atolye.database() as db:
            work = studio.project(db, {'title': 'Zeytin hasadı günlüğü', 'kind': 'Diğer', 'rooms': ['Redaktör']})
            db.execute("INSERT INTO assets VALUES('zeytin',?,'taslak.md',10,NULL,?)", (work, start.isoformat()))  # içi boş eser konu olmaz (Tur 2)
            db.execute("UPDATE works SET created=? WHERE title='Zeytin hasadı günlüğü'", (start.isoformat(),))
        for n in range(5):
            day = start + timedelta(days=n)
            with atolye.database() as db:
                for k in range(2):  # Araştırmacı'nın bugün bulup Meczup'un beğendiği başlıklar
                    db.execute('INSERT INTO character_radar_log(id,source_kind,source_room,headline,url,meczup_verdict,meczup_note,target_rooms,findings_count,'
                               'lessons_count,created) VALUES(?,?,?,?,?,?,?,?,0,0,?)', (studio.identifier(), 'gundem', 'Tasarı', f'{n}. günün {k}. haberi', '',
                                                                                        'routed', '', '[]', day.isoformat()))
            made = self.gun(day, asked)
            self.assertEqual(len(made), 1, n)
            topics.append((made[0]['source_kind'], made[0]['topic']))
            with atolye.database() as db:  # karar bekleyen kart birikirse yenisi açılmaz (ADR-052); sahip her gün kararını verir, sebepsiz ret türü değiştirmez
                character_engine.decide_post(db, {'id': made[0]['id'], 'decision': 'reject'})
        print('--- beş günün konuları:', *topics, sep='\n    ')
        self.assertEqual(len({t for _, t in topics}), 5)
        self.assertGreaterEqual(len({k for k, _ in topics}), 2)
        for _, topic in topics:
            self.assertFalse(re.search(r'sanat|kültür|edebiyat|müzik', topic, re.I), topic)
        # Gündemden çıkan not gündemin onay kuralına bağlıdır; günlük nota verilen güvenle çıkmaz.
        self.assertTrue(all(k.startswith('gundem') for k, t in topics if 'haberi' in t))

    def test_elde_bir_sey_yokken_konu_dayatilmaz(self):
        with atolye.database() as db:
            db.execute('DELETE FROM works')
        asked = []
        made = self.gun(datetime(2027, 2, 15, 9, tzinfo=timezone.utc), asked)
        self.assertEqual(len(made), 1)
        self.assertFalse(re.search(r'sanat, edebiyat|sanat/kültür', asked[0]), asked[0][:600])


if __name__ == '__main__':
    unittest.main()
