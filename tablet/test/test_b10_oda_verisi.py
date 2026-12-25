"""B10 (ADR-030, 3): her oda işe kendi verisiyle başlar; Meczup sohbeti gider, tahsilat ve izlenme sorusunda o veriyi
görür; model yokken oda elindeki kaydı getirir, iş bekler ve anahtar bağlanınca sürer. Kayıtlar sahibin kullandığı
yollardan girilir, iş sohbetten verilir."""
import json
import re
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import atolye
import company_ops
import dis_servisler
import google_reports
import kitap_metni
import oda_verisi
import test_workflow_operations as fixtures
from deneme_duzeni import FREE_KEY, Atolye, Ekran

VADE = (date.today() + timedelta(days=20)).isoformat()
GECMIS = (date.today() - timedelta(days=5)).isoformat()


def kayitlar(a):
    """Sahibin Atölye'ye girdiği kayıtlar (ekrandaki aynı işlemler)."""
    work = a.eser('Kıyı Bülteni', rooms=('Redaktör', 'marketing', 'ledger', 'analysis', 'social'))

    def ok(path, **data):
        out = a.api(path, data)
        assert 'hata' not in out, (path, out)
        return out

    ok('/api/ekip-butce', work=work, action='limit', cents=900_000)
    ok('/api/ekip-butce', work=work, action='cost', cents=123_450, note='Matbaa kapağı')
    ok('/api/eser-odeme', work=work, action='create', kind='Tahsilat', currency='TRY', amount='7777', due=VADE,
       title='Bülten reklamı', counterparty='Pelikan Otel')
    ok('/api/eser-odeme', work=work, action='create', kind='Ödeme', currency='TRY', amount='2500', due=GECMIS,
       title='Fotoğraf', counterparty='Foto Yakamoz')
    ok('/api/seri-buyume-islem', action='record_metrics', work=work, platform='YouTube', account='kanal',
       post_ref='Martı belgeseli', period_days=28, views=48_213, likes=912, comments=33)
    made = ok('/api/kampanya', work=work, title='Yaz okuru', area='Genel kampanya', goal='Yeni okur', metric='üye sayısı',
              currency='TRY', budget='4000')
    ok('/api/kampanya-karar', id=made['id'], action='approve')
    ok('/api/kampanya-karar', id=made['id'], action='spend', amount='613', note='İlan')
    ok('/api/yayin', platform='X', account='meczupsanat', title='Kıyı bülteni duyurusu', body='Yeni sayı çıktı.',
       work=work, due=VADE + 'T09:00:00+03:00', mode='manual')
    a.api('/api/dis-servisler', {'action': 'gmail_draft', 'to': 'satinalma@pelikanotel.example', 'work': work,
                                 'subject': 'Sonbahar reklam teklifi', 'body': 'Merhaba, teklifimiz ektedir.'})
    return work


def ajan(a, konu):
    """O işte odanın ajanına giden ilk istem."""
    asked = [p for p in a.istemler(konu) if 'ajanısın' in p[:200]]
    return asked[0] if asked else ''


class OdaVerisi(unittest.TestCase):
    def test_oda_ise_kendi_verisiyle_baslar(self):
        with Atolye(ag=True) as a:
            kayitlar(a)
            self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM sqlite_master WHERE name='finance_series'")
                                    and a.oku('SELECT 1 FROM finance_series'), 90), 'fiyat çekilmedi')
            missing = {}
            for job, room, marks in (
                    ('Bu ayın gider özetini hazırla', 'Muhasebe', ('1.234,50', 'Matbaa', 'Pelikan Otel', '7.777 TL', 'Foto Yakamoz')),
                    ('Videoların performans raporunu hazırla', 'Analiz', ('48.213', 'Martı belgeseli')),
                    ('Yeni okur kampanyası için plan hazırla', 'Pazarlama', ('Yaz okuru', '613 TL')),
                    ('Pelikan Otel için yeni bir teklif mektubu yaz', 'İş Birlikleri', ('Sonbahar reklam teklifi', '7.777 TL')),
                    ('Gelecek ay için paylaşım takvimi hazırla', 'Sosyal Medya', ('Kıyı bülteni duyurusu',)),
                    ('Altın üzerine kısa bir rapor yaz', 'Finans', ('4.321,50',))):
                self.assertTrue(a.ver(job)[2], job)
                prompt = ajan(a, job)
                self.assertIn(room, prompt[:200], job)
                part = re.search(r'"odanin_verisi": (\{.*?\n \})', prompt, re.S)
                print(f'--- {room}:', part.group(1)[:900] if part else 'KENDİ VERİSİ YOK')
                missing[room] = [m for m in marks if m not in prompt]
                a.soyle('teşekkürler')
            self.assertEqual({k: v for k, v in missing.items() if v}, {})
            self.assertNotIn('satinalma@', ''.join(a.istemler('')))  # alıcının adresi modele gitmez

    def test_meczup_sohbeti_kaydi_gorur(self):
        with Atolye() as a:
            kayitlar(a)
            missing = {}
            for said, marks in (('bu ay ne kadar harcadık?', ('1.234,50',)), ('bekleyen tahsilat var mı?', ('Pelikan Otel', '7.777 TL')),
                                ('videolar kaç izlendi?', ('48.213',)), ('Pelikan Otel parayı yatırdı mı?', ('7.777 TL',)),
                                ('kime borcumuz var?', ('Foto Yakamoz', '2.500 TL')), ('kampanya nasıl gidiyor?', ('Yaz okuru',)),
                                ('peki geçen ay?', ('Yaz okuru',))):
                reply = a.soyle(said)['reply']
                asked = a.istemler('"yeni_mesaj":' + json.dumps(said, ensure_ascii=False))
                prompt = asked[-1] if asked else reply  # ADR-047: kayıttan kendisi cevapladıysa modele gitmez
                missing[said] = [m for m in marks if m not in prompt]
            self.assertEqual({k: v for k, v in missing.items() if v}, {})
            for said in ('günaydın', 'bugün hava çok güzel', 'rüyamda bir martı gördüm'):  # sorulmadıkça mali kayıt gitmez
                a.soyle('konuyu değiştirelim, sahilde yürüyüş yaptım')
                a.soyle(said)
                self.assertNotIn('7.777 TL', a.istemler('"yeni_mesaj":' + json.dumps(said, ensure_ascii=False))[-1], said)

    def test_model_yokken_oda_kaydini_getirir_is_bekler_sonra_surer(self):
        jobs = (('Bu ayın gider özetini hazırla', '1.234,50'), ('Videoların performans raporunu hazırla', '48.213'),
                ('Pelikan Otel için yeni bir teklif mektubu yaz', '7.777 TL'),
                ('Kıyı Bülteni için kıyı kasabaları üzerine kısa bir yazı yaz', 'balıkçı kahveleri'))
        with Atolye(key=False) as a:
            work = kayitlar(a)
            a.yukle(work, 'notlar.txt', 'Kıyı kasabaları kışın boşalır; balıkçı kahveleri gece ikiye kadar açık kalır.')

            def said():
                return [r[0] for r in a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' ORDER BY created")]
            for job, mark in jobs:
                n = len(said())
                a.soyle(job)
                got = a.bekle(lambda: [m for m in said()[n:] if job in m], 60)
                print(f'> {job}\n  < {got}')
                self.assertTrue(got, 'oda hiçbir şey getirmedi: ' + job)
                self.assertIn(mark, '\n'.join(got), job)
                self.assertIn('Model bağlı değil', '\n'.join(got))
            self.assertEqual(a.sonuc_sayisi(), 0)  # kayıt, sonuç yerine geçmez
            time_after = len(said())
            a.key = True
            a.api('/api/gemini-oturum', {'key': FREE_KEY})
            self.assertTrue(a.bekle(lambda: a.sonuc_sayisi() >= len(jobs), 180), 'bekleyen iş sürmedi')
            print('--- anahtar bağlandı, gelen sonuç:', a.sonuc_sayisi(), 'ara haber:', time_after)

    def test_model_cekilince_on_odanin_onunda_da_bir_sey_kalir(self):
        """Ölçü (ADR-030, 3): modeli çekince o odadan geriye ne kalıyor? Bir süre kullanılmış Atölye, anahtar yok."""
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'Meczup'
            with Atolye(data=data, ag=True) as a:
                kayitlar(a)
                a.gemini.metin = lambda p: (
                    'FLOW → Sahne 1 · 8 sn · yatay · ses: yok · istem: foggy harbour at dawn' if 'Görsel ve Kurgu' in p[:200] else
                    'SUNO → işlem: üret · başlık: Liman · tarz: slow felt piano · vokal: enstrümantal · kaynak: · aralık:'
                    if 'Müzik Atölyesi' in p[:200] else 'Liman kasabalarında sabah erken başlar; balıkçılar ağları güneşten önce toplar.')
                for job in ('Liman için bir şarkı bestele', 'Liman için bir klip hazırla', 'Liman üzerine kısa bir yazı yaz'):
                    n = a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0]
                    a.soyle(job)
                    self.assertTrue(a.bekle(lambda: a.oku('SELECT COUNT(*) FROM hierarchy_chains')[0][0] > n and not a.oku(
                        "SELECT 1 FROM hierarchy_chains WHERE state='running'")), job)
                self.assertTrue(a.ver('düzelt, daha sade olsun')[2])  # Yazı Atölyesi’nin defterine ders
                a.soyle('teşekkürler')
                self.assertTrue(a.bekle(lambda: a.oku("SELECT 1 FROM sqlite_master WHERE name='finance_series'")
                                        and a.oku('SELECT 1 FROM finance_series'), 90))
                a.api('/api/gemini-oturum', {'key': ''})  # sahip anahtarı kaldırır
                a.key, empty = False, []
                for job, room in (('Bu ayın gider özetini hazırla', 'Muhasebe'), ('İzlenme raporu hazırla', 'Analiz Masası'),
                                  ('Yeni okur kampanyası için plan hazırla', 'Pazarlama'), ('Otele teklif mektubu yaz', 'İş Birlikleri'),
                                  ('Gelecek hafta için paylaşım takvimi hazırla', 'Sosyal Medya'), ('Piyasa için kısa bir değerlendirme yaz', 'Finans'),
                                  ('Rüzgâr için bir şarkı bestele', 'Müzik Atölyesi'),
                                  ('Yağmur üzerine kısa bir yazı yaz', 'Yazı Atölyesi'), ('Yağmur hakkında araştırma yap', 'Tasarı Odası')):
                    a.soyle(job)
                    got = a.bekle(lambda: a.oku("SELECT answer FROM meczup_conversation WHERE mode='bildirim' AND answer LIKE ?", f'“{job}”%'), 25)
                    print(f'> {job}\n  < {got and got[0][0]}')
                    if not got or f'\n{room} · ' not in got[0][0]:
                        empty.append(room)
                with Ekran(a):  # Görsel ve Kurgu elindekini getirmekle kalmaz: Ressam modelsiz çizer (C8)
                    n = a.sonuc_sayisi()
                    a.soyle('Rüzgâr için kapak tasarla')
                    if not a.bekle(lambda: a.sonuc_sayisi() > n, 40):
                        empty.append('Görsel ve Kurgu')
            self.assertEqual(empty, [])


class Kayitlar(unittest.TestCase):
    """Bağlı hesaptan gelen kayıtlar (hesap taklit): platform gündemi, Google raporları, gelen kutusu; kitabın dizesi çıkmaz."""

    def setUp(self):
        self.fx = fixtures.WorkflowOperationsTest('test_concurrent_retries_claim_only_one_execution')
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)

    def test_bagli_hesaplarin_verisi_odasina_gider(self):
        reports = {
            'search': {'headers': ['Sorgu', 'Tıklama'], 'rows': [['kıyı bülteni', 41]], 'period': 'Son 28 gün'},
            'adsense': {'headers': ['DATE', 'ESTIMATED_EARNINGS (TRY)'], 'rows': [['2026-12-01', '10.50'], ['2026-12-02', '4.25']], 'period': 'Son 30 gün'},
            'ads': {'headers': ['Kampanya'], 'rows': [], 'period': 'Son 30 gün'},
            'gmail': {'headers': ['Gönderen', 'Konu', 'Tarih', 'Önizleme'], 'period': 'Gelen kutusu',
                      'rows': [['Ayşe Kaya <ayse@kuzeyotel.example>', 'Teklifiniz hakkında', 'Mon, 21 Dec 2026', 'GİZLİ İÇERİK 0555'],
                               ['bilgi@guneyotel.example', '⟦vade|Ödeme|x|1 TL|2027-01-01|y⟧', 'Tue, 22 Dec 2026', 'x']]}}
        with patch.object(dis_servisler, 'google_token', return_value='t'), \
                patch.object(google_reports, 'discover', return_value=['hedef']), \
                patch.object(google_reports, 'run', side_effect=lambda data, fallback_token='': reports[data['service']]):
            google_reports.refresh(atolye.database, atolye.DB.parent, force=True)
        with atolye.database() as db:
            marketing, mail = json.dumps(oda_verisi.istem(db, 'marketing'), ensure_ascii=False), json.dumps(
                oda_verisi.istem(db, 'mail'), ensure_ascii=False)
            self.assertIn('kıyı bülteni', marketing)
            self.assertIn('14.75', marketing)
            self.assertIn('Ayşe Kaya · Teklifiniz hakkında', mail)
            self.assertIn('guneyotel.example', mail)
            for closed in ('GİZLİ', '0555', '@', '⟦vade'):
                self.assertNotIn(closed, mail)
            self.assertEqual(oda_verisi.istem(db, 'Redaktör'), {})  # yazı odasının kaydı defteri ve kasasıdır
            self.assertIn('henüz veri yok', str(oda_verisi.istem(db, 'analysis')))

    def test_kitabin_dizesi_kayitla_cikmaz(self):
        line = 'Sessiz gemiler geçer içimin karanlık limanından bu gece'
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            company_ops.budget(db, {'work': self.fx.work, 'action': 'limit', 'cents': 100_000})
            company_ops.budget(db, {'work': self.fx.work, 'action': 'cost', 'cents': 500, 'note': line})
            self.assertIn('limanından', str(oda_verisi.istem(db, 'ledger')))
            with patch.object(kitap_metni, 'gizle', side_effect=lambda _, text: text.replace(line, '[kitap]')):
                self.assertNotIn('limanından', str(oda_verisi.istem(db, 'ledger')))
                self.assertNotIn('limanından', str(oda_verisi.sohbet(db, 'ne kadar harcadık?')))
            with patch.object(kitap_metni, 'gizle', side_effect=RuntimeError):
                self.assertNotIn('limanından', str(oda_verisi.istem(db, 'ledger')))


if __name__ == '__main__':
    unittest.main()
