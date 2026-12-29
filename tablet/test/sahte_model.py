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


def denetim_gecer(test):
    """Tur 2 (ADR-052): Meczup'un yayından önceki okuması bu denemenin konusu değil; taklit model ona cevap vermeyi bilmez, metin geçmiş
    sayılır. 0 token'lık denetim (``meczup_sesi.kusur``) yine çalışır. Okumanın kendisi ``test_t2_ses``'te, son
    metinlerini tekrarlamaması ``test_t3_tekrar``'da sınanır (taklit model her habere aynı cümleyi yazar)."""
    from unittest.mock import patch
    import meczup_sesi
    for seen in (patch.object(meczup_sesi, '_oku', return_value={}), patch.object(meczup_sesi, 'tekrar', return_value='')):
        seen.start()
        test.addCleanup(seen.stop)
