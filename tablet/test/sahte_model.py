"""L4 (K1): üretimde model yokken şablon teslim yazılmaz, aşama bekler. Zincir mekaniğini (devir, onay,
klasörler, son okuma) sınayan eski testler modelsiz yürüyordu; onlar bu sahte modelle yürür.

Kullanım (modül başında):  from sahte_model import setUpModule, tearDownModule
"""
import atelier_hierarchy

_before = []


def setUpModule():
    _before.append(atelier_hierarchy.TEST_STAND_IN)
    atelier_hierarchy.TEST_STAND_IN = True


def tearDownModule():
    atelier_hierarchy.TEST_STAND_IN = _before.pop() if _before else False
