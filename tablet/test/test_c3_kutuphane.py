"""C3: üretilmiş dosyaya bakmak yalnız Müzik ve Görsel'in işi değildir. On odanın onunda da ajan, işe başlarken eserinin (serisinin,
iş sınıfının) kütüphanesinde işe uyan dosyayı görür; başka eserin dosyası ve Atölye'nin iç kayıtları görünmez."""
import json
import re
import unittest

import workspace_tools as studio
from deneme_duzeni import Atolye

ISLER = {'Müzisyen': 'Fuar için kısa bir tema müziği tarif et, yaz', 'Redaktör': 'Fuar davetini yeniden yaz', 'Kurgu': 'Fuar için yağlı boya afiş tasarla',
         'Tasarı': 'Fuar için iş planı hazırla', 'analysis': 'Fuar için ziyaretçi değerlendirme yazısı yaz', 'finance': 'Fuar için kur notu hazırla',
         'social': 'Fuar için Instagram paylaşımı hazırla', 'marketing': 'Fuar için kampanya planı hazırla',
         'mail': 'Fuar için iş birliği mektubu yaz', 'ledger': 'Fuar için bütçe açıklaması yaz'}


class Kutuphane(unittest.TestCase):
    def kart(self, a, said):
        asked = [p for p in a.istemler(said) if 'ajanısın' in p[:200]]
        found = re.search(r'"kutuphane": (\{.*?\n \})', asked[0], re.S) if asked else None
        return json.loads(found.group(1)) if found else {}

    def test_on_odada_da_bakilir(self):
        with Atolye() as a:
            work = a.eser('Kahve fuarı', rooms=tuple(studio.ROOMS))
            other = a.eser('Balık pazarı', rooms=('Kurgu',))
            for name in ('fuar-afisi-son.png', 'fuar-davet-metni.txt', 'fuar-katilimci-listesi.csv', 'fuar-anons.mp3'):
                a.yukle(work, name, 'Fuar 3 gün sürecek.')
            a.yukle(other, 'fuar-gorseli-baska.png', 'x')
            seen = {}
            for room, said in ISLER.items():
                before = a.sonuc_sayisi()
                a.odaya(work, room, '', said)
                a.bekle(lambda: a.sonuc_sayisi() > before or a.istemler(said), 60)
                self.assertTrue(a.bekle(lambda: [p for p in a.istemler(said) if 'ajanısın' in p[:200]], 60), room)
                seen[room] = [x.split(' · ')[0] for x in self.kart(a, said).get('once_ara', [])]
                print(f'  {room}: {seen[room]}')
            for room, names in seen.items():
                self.assertTrue(any(n.startswith('fuar-') for n in names), room)
                self.assertNotIn('fuar-gorseli-baska.png', names)
                self.assertFalse([n for n in names if re.match(r'meczup-calisma|oda-denetimi|ajan-\d', n)], room)
            self.assertIn('fuar-afisi-son.png', seen['social'])
            self.assertIn('fuar-davet-metni.txt', seen['mail'])
            self.assertEqual(seen['Müzisyen'][0], 'fuar-anons.mp3')
            self.assertEqual(seen['Kurgu'][0], 'fuar-afisi-son.png')


if __name__ == '__main__':
    unittest.main()
