"""Denemenin istediği araç (ffmpeg, node…) bu bilgisayarda yoksa deneme düşmez, neden atlandığını söyler (27). CI'da araçlar kuruludur:
orada eksik araç atlanmaz, deneme düşer; yoksa bir kurulum hatası denemeleri sessizce susturabilirdi."""
import importlib.util
import os
import shutil
import unittest


def gerek(*adlar):
    """Program adı ya da `modul:ad`. `setUp` içinde ya da denemenin ilk satırında çağrılır."""
    yok = [ad for ad in adlar if not (importlib.util.find_spec(ad[6:]) if ad.startswith('modul:') else shutil.which(ad))]
    if yok and not os.environ.get('GITHUB_ACTIONS'):
        raise unittest.SkipTest('Bu bilgisayarda yok: ' + ', '.join(yok))
