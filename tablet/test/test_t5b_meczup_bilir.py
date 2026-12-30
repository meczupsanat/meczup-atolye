"""Tur 5b (sahip, 30 Aralık 2026: "Meczup Atölye'nin yöneticisi; ondan habersiz kuş uçmamalı").

Bugün'de sahibi bekleyen her şey Meczup'un önünde durur: ne olduğu, kartta ne yazdığı ve neden getirdiği. Nasıl sorulursa sorulsun
yabancı gibi konuşmaz, bunu internette aramaz. Atölye'nin aksayan işlerini de hata kaydından sade Türkçe söyler, tekrarlayanı kendisi
haber verir. Kitabın metni ve paylaşıma kapalı ortak bağlam bu yoldan çıkmaz."""
import json
import unittest
from unittest.mock import patch

import atolye
import atolye_bilgisi
import build_info
import cevap_sirasi
import deneme_duzeni
import error_log
import kitap_metni
import meczup_dialogue
import owner_waiting
import test_workflow_operations as fixtures
import test_yer_secimi as yer
from deneme_duzeni import Atolye
from test_gel025_persistent_and_multiaccount import _reset_atolye_globals

SORULAR = (
    'Bugün’de bekleyen neler var?', 'bugünde bekleyenleri görüyor musun', 'Bugün bölümünde bekleyen şeyleri görebiliyor musun?',
    'Bugün bölümünde onayımı bekleyen şeyler var, onları görebiliyor musun?', 'Şu bekleyen paylaşım kartları hakkında ne düşünüyorsun?',
    'Onayıma gönderdiğin şeyler neydi?', 'Onaya düşen paylaşımları sen mi hazırladın?', 'Masada beni bekleyen ne var?',
    'Bana hangi kartları getirdin?', 'Bugün ekranındaki her şey senin denetiminden geçip bana geliyor, haberin var mı onlardan?',
    'Onaylamam gereken bir şey var mı?', 'Kaç onay bekliyor?', 'Neden bu paylaşımları seçtin?')
SORUN = ('Atölyede bir sorun var mı?', 'bir sorun var mı', 'Atölye’de her şey yolunda mı?', 'Hata kaydında ne var?', 'Sistemde hata var mı?',
         'Çalışmayan bir şey var mı?', 'Atölyede son günlerde ne aksadı?')
BASKA = ('Bugün hava nasıl?', 'Bugün ne pişirsem?', 'Bu yazıda bir hata var mı?', 'Arabamda bir sorun var', 'Noter onayı nedir?', 'Kredi kartı nedir?',
         'Annemle bir sorun yaşıyoruz', 'Dünyanın en büyük sorunu ne?')


class Sohbetten(unittest.TestCase):
    maxDiff = None

    def test_nasil_sorulursa_sorulsun_bekleyenleri_bilir(self):
        self.addCleanup(deneme_duzeni.HABERLER.clear)
        with Atolye(ag=True, sosyal=True) as a:
            yer.bagla(a, yer.SOZLER)
            yer.tara(a, yer.TEK, yer.BIRKAC)
            self.assertEqual(len(yer.kartlar(a)), 2)
            a.ver('Kuş evleri üzerine kısa bir yazı yaz')
            kusur = {}
            for soz in SORULAR:
                once = len(a.gemini.calls)
                cevap = a.soyle(soz)['reply']
                istem = next((c['prompt'] for c in a.gemini.calls[once:] if '"yeni_mesaj"' in c['prompt']), '')
                # İstem bekleyenleri kendi bölümünde taşır (eski sohbetten kalan söz sayılmaz) ya da cevap kayıttan gelir.
                if istem:
                    blok = json.loads(istem[istem.index('{"atölye'):].split('\n\nBU SORU')[0].split('\n\nBu soru')[0])['atölye_ve_ben'].get('bugünde_bekleyenler') or {}
                    gorulen = json.dumps(blok, ensure_ascii=False)
                    olmali = (yer.TEK, yer.BIRKAC, 'Kilidin de ömrü var', 'çay ocağı', 'Kuş evleri', 'Gündemde konuşuluyor')
                else:
                    gorulen, olmali = cevap, (yer.TEK, yer.BIRKAC, 'Kuş evleri')
                yok = [x for x in olmali if x not in gorulen]
                if yok or cevap_sirasi.kaynaksiz_mi(cevap):
                    kusur[soz] = yok or cevap
            self.assertEqual(kusur, {})
            self.assertIn('Kilidin de ömrü var', a.soyle('Şifreleme kartında ne yazdın?')['reply'])
            # Kararı verilen düşer: Meczup kapanmış kartı bekliyor sanmaz.
            kart = yer.acik(a, yer.TEK)
            a.api('/api/karakter-akisi', {'action': 'decide', 'id': kart['id'], 'decision': 'reject'})
            cevap = a.soyle('Kaç onay bekliyor?')['reply']
            self.assertNotIn(yer.TEK, cevap)
            self.assertIn(yer.BIRKAC, cevap)


class Sozler(unittest.TestCase):
    def test_baska_soz_masaya_ve_hata_kaydina_bakmaz(self):
        for soz in BASKA + ('Bugüne kadar aya kaç insan gitti?', 'Beni ne bekliyor bu hayatta?', 'Benden ne bekliyorsun?', 'Tebrik kartına ne yazayım?',
                            'Bu taslağı düzelt', 'Kapağı onaylıyorum', 'Bugün gündemde ne var?'):
            self.assertFalse(atolye_bilgisi.soruyor(soz), soz)


class Kayit(unittest.TestCase):
    def setUp(self):
        _reset_atolye_globals()
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(_reset_atolye_globals)
        self.addCleanup(self.fx.doCleanups)

    def ekle(self, db, table, **values):
        """Tablonun zorunlu alanlarını doldurup tek satır yazar."""
        row = {'id': atolye.studio.identifier(), 'work': self.fx.work, 'created': atolye.studio.stamp(), 'updated': atolye.studio.stamp(), 'title': table}
        for c in db.execute(f'PRAGMA table_info({table})'):
            if c['name'] not in {**row, **values} and c['notnull'] and c['dflt_value'] is None:
                row[c['name']] = 0 if 'INT' in c['type'] else f"{c['name']}-{atolye.studio.identifier()[:6]}"
        names = {c['name'] for c in db.execute(f'PRAGMA table_info({table})')}
        row = {k: v for k, v in {**row, **values}.items() if k in names}
        db.execute(f"INSERT INTO {table}({','.join(row)}) VALUES({','.join('?' * len(row))})", tuple(row.values()))
        return row.get('id')

    def doldur(self, db):
        self.ekle(db, 'tasks', title='Ajan görevi', state='Onay bekliyor', mode='local', roles='[]', models='[]')
        self.ekle(db, 'company_jobs', title='Kapak denemesi', state='Onay bekliyor', room='Kurgu', due=None)
        self.ekle(db, 'production_quotes', title='Ses üretimi', state='Onay bekliyor', kind='ses', options='[]')
        self.ekle(db, 'publication', title='Fener klibi', status='Onay bekliyor', platform='YouTube', due='2099-01-01T10:00:00+00:00', body='Fener bu gece de yandı.')
        self.ekle(db, 'live_comments', state='pending_approval', platform='YouTube', body='Bu şarkı kimin?', draft_reply='Sözü de sesi de bizim.', author='Ayşe K.')
        self.ekle(db, 'trend_project_pitches', state='pending', title='Kuş göçü araştırması', room='Tasarı', agent='Araştırmacı', commentary='Göç yolu değişti; öyküye mekân olur.')
        self.ekle(db, 'skill_growth_candidates', state='pending', skill_name='Kısa açılış', room='Redaktör', agent='Yazar', rationale='Üç işte açılış uzun kaldı.')
        self.ekle(db, 'specialist_suggestions', state='proposed', suggested_agent='Kuş Bilimci', suggested_room='Tasarı', domain='kuslar', count=4)

    def blok(self, message='Merhaba Meczup, bugün biraz sohbet edelim mi seninle?', shared=True):
        with atolye.database() as db:
            prompt = meczup_dialogue.context(db, {'message': message, 'include_shared': shared, 'k4_direct': True})['prompt']
        return json.loads(prompt[prompt.index('{"atölye'):])['atölye_ve_ben'], prompt

    def test_bugunun_her_onayi_meczupta_da_var(self):
        with atolye.database() as db:
            self.doldur(db)
            bugun = {i['id'] for i in atolye.today_queue(db, '', False)['items'] if i['lane'] == 'approval'}
            bilinen = {i['key'].split(':', 1)[1] for i in owner_waiting.decisions(db)}
        self.assertEqual(len(bugun), 8)
        self.assertEqual(bugun - bilinen, set())
        text = json.dumps(self.blok()[0], ensure_ascii=False)
        for x in ('Kapak denemesi', 'Ses üretimi', 'Fener bu gece de yandı.', 'Sözü de sesi de bizim.', 'Göç yolu değişti', 'Üç işte açılış uzun kaldı.', 'Kuş Bilimci'):
            self.assertIn(x, text)
        self.assertNotIn('Ayşe', text)  # yorumu yazanın adı modele gitmez

    def test_ortak_baglam_kapaliysa_ve_kitapsa_metin_gitmez(self):
        with atolye.database() as db:
            self.doldur(db)
        kapali = self.blok(shared=False)[1]
        self.assertIn('Kuş göçü araştırması', kapali)
        self.assertNotIn('Göç yolu değişti', kapali)
        with patch.object(kitap_metni, 'tasiyor', lambda db, text: 'Göç yolu' in str(text)):
            self.assertNotIn('Göç yolu değişti', self.blok()[1])

    def test_korunan_eserin_hicbir_sozu_gitmez(self):
        import autonomy_policy
        with atolye.database() as db:
            self.doldur(db)
            self.ekle(db, 'character_posts', state='pending_approval', title='Fener paylaşımı', body='Işığı saklı bir dize.', platform='X', why='Fenerin sözü')
        acik = self.blok()[1]
        with atolye.database() as db:
            autonomy_policy.set_work_permission(db, self.fx.work, sealed_book_shield=True, allow_full_text_ai=False)
        kapali = self.blok()[1]
        for x in ('Fener bu gece de yandı.', 'Göç yolu değişti', 'Üç işte açılış uzun kaldı.', 'Işığı saklı bir dize.', 'Fenerin sözü'):
            self.assertIn(x, acik)
            self.assertNotIn(x, kapali)
        self.assertIn('Fener paylaşımı', kapali)
        self.assertIn('Bu eserin metni korunuyor', kapali)

    def test_selamda_yalniz_basliklar_gider(self):
        with atolye.database() as db:
            self.doldur(db)
        self.assertNotIn('Göç yolu değişti', self.blok('Merhaba')[1])
        self.assertIn('Kuş göçü araştırması', self.blok('Merhaba')[1])
        self.assertIn('Göç yolu değişti', self.blok('Kuş göçü araştırması iyi mi?')[1])

    def test_kural_yabanci_gibi_konusturmaz_bos_masa_uydurulmaz(self):
        block, _ = self.blok()
        self.assertIn('senin denetiminden geç', ' '.join(block['kurallar']))
        self.assertEqual(block['bugünde_bekleyenler']['sayı'], 0)

    def soyle(self, message):
        return self.fx.api('/api/meczup-sohbet', {'mode': 'local', 'message': message, 'include_shared': False, 'include_plan_status': False,
                                                  'auto_intent': True, 'request_id': atolye.studio.identifier()})['reply']

    def test_sorun_sorulunca_kayittan_sade_soyler(self):
        for soz in SORUN:
            self.assertRegex(self.soyle(soz), 'sorun (yok|görünmüyor)', soz)
        with atolye.database() as db:
            for _ in range(4):
                error_log.record(db, origin='server', message='Gece yedeği: can only concatenate str (not "x") to str', stack='nightly_backup.py:798 cycle')
            error_log.record(db, origin='worker', message='Gündem ve yorum döngüsü: IntegrityError: UNIQUE constraint failed: a.b', stack='x.py:1 f', version='0.80-test.1')
        for soz in SORUN:
            cevap = self.soyle(soz)
            self.assertIn('Gece yedeği', cevap, soz)
            self.assertIn('4 kez', cevap, soz)
            for ham in ('concatenate', 'UNIQUE', 'IntegrityError', 'str'):
                self.assertNotIn(ham, cevap)
        self.assertIn('Gündem ve yorum döngüsü', cevap)  # önceki sürümden kalan: bu sürümde görülmedi
        self.assertIn('bu sürümde görülmedi', cevap)
        self.assertIn('Gece yedeği', json.dumps(self.blok()[0]['aksayanlar'], ensure_ascii=False))
        for soz in BASKA:
            self.assertNotIn('Gece yedeği', self.soyle(soz), soz)

    def test_duran_is_ve_yayin_hatasi_da_sorundur(self):
        with atolye.database() as db:
            self.ekle(db, 'publication', title='Fener klibi', status='Yayın hatası', platform='YouTube', due='2026-01-01T10:00:00+00:00', body='x')
        self.assertIn('Fener klibi', self.soyle('Atölyede bir sorun var mı?'))

    def test_tekrarlayani_kendisi_haber_verir_bir_kez(self):
        def haber():
            with atolye.database() as db:
                db.execute('BEGIN IMMEDIATE')
                error_log.haber_ver(db)
            with atolye.database() as db:
                return [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]
        with atolye.database() as db:
            for _ in range(2):
                error_log.record(db, origin='worker', message='Gece yedeği: TypeError: x', stack='a.py:1 f')
        self.assertEqual(haber(), [])  # iki kez olan daha tekrar sayılmaz
        with atolye.database() as db:
            error_log.record(db, origin='worker', message='Gece yedeği: TypeError: x', stack='a.py:1 f')
        said = haber()
        self.assertEqual(len(said), 1)
        self.assertIn('Gece yedeği', said[0])
        self.assertNotIn('TypeError', said[0])
        self.assertEqual(len(haber()), 1)
        with atolye.database() as db:
            for n in range(3):
                error_log.record(db, origin='web', message='Başka hata', stack='b.js:1')
            db.execute("UPDATE app_errors SET state='ignored' WHERE message='Başka hata'")
        self.assertEqual(len(haber()), 1)  # yoksaydığını hatırlatmaz
        self.assertTrue(build_info.VERSION)


if __name__ == '__main__':
    unittest.main()
