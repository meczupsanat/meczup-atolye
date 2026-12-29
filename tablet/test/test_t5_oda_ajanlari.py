"""Tur 5 (25): odanın ajanları açık listeden okunur. Eskiden odanın tanıtım yazısındaki " Roller: " sözünden ayıklanıyordu; yazı
değişse ya da çevrilse oda boş kalırdı. Liste sunucunun bildiği ajanlarla aynıdır."""
import json
import subprocess
import unittest
from pathlib import Path

import araclar
import workspace_tools

PAGE = (Path(workspace_tools.__file__).parent / 'web' / 'atolye.js').read_text(encoding='utf-8')


class OdaAjanlari(unittest.TestCase):
    def test_tanitim_yazisi_degisince_ajanlar_durur(self):
        araclar.gerek('node')
        code = PAGE[PAGE.index('const rooms = {'):PAGE.index('const legacyTaskRoles')]
        out = subprocess.run(['node', '-e', code + '''
            for (const oda of Object.values(rooms)) oda.description = 'A room of the workshop.';
            console.log(JSON.stringify(Object.fromEntries(Object.keys(rooms).map(ad => [ad, roomAgents(ad)]))));'''],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), {'Meczup': [], **{room: list(agents) for room, agents in workspace_tools.ROOMS.items()}})


if __name__ == '__main__':
    unittest.main()
