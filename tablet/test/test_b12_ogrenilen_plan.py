"""B12 (M2c): aynı türden üç iş düzeltmesiz onaylanınca dördüncüsünde plan için modele sorulmaz. İşler ve onaylar sohbetten."""
import unittest

from deneme_duzeni import Atolye


def plan_sorusu(a):
    """Meczup'un plan için modele gittiği istemler."""
    return len([p for p in a.istemler('açılmayanlar') if 'ÇIKTI BİÇİMİ (JSON)' in p])


class OgrenilenPlan(unittest.TestCase):
    def ver(self, a, job, *notes, onay='teşekkürler'):
        """İşi verir, düzeltir, onaylar. Döner: plan için kaç kez modele gidildi."""
        before = plan_sorusu(a)
        self.assertTrue(a.ver(job)[2], job)
        for note in notes:
            self.assertTrue(a.ver(note)[2], note)
        a.soyle(onay)
        asked = plan_sorusu(a) - before
        rooms = [r[0] for r in a.oku('SELECT s.room FROM autonomous_goal_steps s JOIN personal_runs p ON p.goal=s.goal '
                                     'JOIN hierarchy_chains c ON c.run=p.id WHERE c.rowid=(SELECT MAX(rowid) FROM hierarchy_chains)')]
        print(f'> {job} | plan için modele: {asked} | odalar: {rooms}')
        return asked, rooms

    def test_uc_temiz_onaydan_sonra_plan_sorulmaz(self):
        with Atolye() as a:
            for topic in ('Kuş evleri', 'Taş ocakları', 'Balık pazarı'):
                self.assertEqual(self.ver(a, f'{topic} üzerine kısa bir yazı yaz')[0], 1)
            self.assertEqual(self.ver(a, 'Kilim motifleri üzerine kısa bir yazı yaz'), (0, ['Redaktör']))
            # Başka tür iş, başka odanın işi: yine Meczup planlar.
            self.assertEqual(self.ver(a, 'Çay bahçesi için yağlı boya afiş tasarla')[0], 1)
            self.assertEqual(self.ver(a, 'Altın fiyatları üzerine kısa bir yazı yaz'), (1, ['finance']))
            self.assertEqual(self.ver(a, 'Kampanya giderleri üzerine kısa bir yazı yaz')[0], 1)

    def test_duzeltilen_is_seriyi_bozar(self):
        with Atolye() as a:
            self.ver(a, 'Kuş evleri üzerine kısa bir yazı yaz')
            self.ver(a, 'Taş ocakları üzerine kısa bir yazı yaz')
            self.ver(a, 'Balık pazarı üzerine kısa bir yazı yaz', 'düzelt, daha sade olsun')
            self.assertEqual(self.ver(a, 'Kilim motifleri üzerine kısa bir yazı yaz')[0], 1)


if __name__ == '__main__':
    unittest.main()
