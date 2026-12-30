"""CI: Python takımının bir parçası. ``python3 test/parca.py 2/3`` → üç parçanın ikincisi (``tablet/`` içinden, PYTHONPATH=sunucu:test).

Takım tek işte 49 dakika sürüyordu (sınır 50; 29 Aralık 2026). Keşif ``unittest discover -s test`` ile aynıdır; dosyalar
bölünmez, ağırlığına göre (deneme sayısı ve açtığı gerçek sunucu) parçalara dağılır. Her deneme tam bir parçadadır
(``test_ci_parcalari``); yerelde ``discover`` eskisi gibi bütün takımı koşar.
"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))  # `python3 -m unittest` çalışılan klasörü de ekler; istasyon denemeleri `uzak_arac`ı oradan alır
SUNUCU = 10  # gerçek sunucu açan bir deneme, sunucusuz on deneme kadar sürer


def denemeler(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from denemeler(item)
        else:
            yield item


def _agirlik(suite):
    names = {type(t).__module__ for t in denemeler(suite)}
    sources = (HERE / f'{n}.py' for n in names)
    return suite.countTestCases() + SUNUCU * sum(p.read_text(encoding='utf-8').count('Atolye(') for p in sources if p.is_file())


def bol(kac):
    """Bütün takım, ``kac`` parçaya: [[dosyanın takımı, …], …]. Aynı dosyalarla hep aynı sonuç."""
    out, load = [[] for _ in range(kac)], [0] * kac
    modules = [s for s in unittest.TestLoader().discover(str(HERE)) if s.countTestCases()]
    for weight, _, suite in sorted(((_agirlik(s), n, s) for n, s in enumerate(modules)), key=lambda x: (-x[0], x[1])):
        k = load.index(min(load))
        out[k].append(suite)
        load[k] += weight
    return out


def main(argument):
    no, kac = (int(x) for x in argument.split('/'))
    if not 1 <= no <= kac:
        raise SystemExit('Parça 1/N ile N/N arasında olmalı.')
    suite = unittest.TestSuite(bol(kac)[no - 1])
    print(f'Parça {no}/{kac}: {suite.countTestCases()} deneme', flush=True)
    return not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1]))
