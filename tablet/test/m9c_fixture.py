"""M9-c / M9-d tarayıcı testi için deneme verisi: M9 fikstürü + ücretsiz katman taklidi.

Çeviri modeli taklit edilir (ağ yok): İngilizceye "Label <harfler>", Türkçeye "Türkçe çeviri <harfler>" verir.
Başka hiçbir model çağrısı yapılmaz (taklit, çeviri dışındaki istemde hata verir).
"""
import itertools
import json
import string

import atolye
import ceviri
import model_usage
from m9_fixture import seed as m9_seed

CALLS = []


def _letters(n):
    out = ''
    while True:
        out = string.ascii_lowercase[n % 26] + out
        n = n // 26 - 1
        if n < 0:
            return out


_COUNTER = itertools.count()


def fake_once(model, prompt, *a, free_tier=False, **k):
    if 'user-interface strings' not in prompt or not free_tier or model != model_usage.HYDROGEN:
        raise RuntimeError('Test: model yok.')
    texts = json.loads(prompt.split('Input: ', 1)[1])
    to_en = 'into English' in prompt
    CALLS.append(len(texts))
    return json.dumps([('Label' if to_en else 'Türkçe çeviri ') + _letters(next(_COUNTER)) for _ in texts])


def seed(lang='en'):
    info = m9_seed()
    atolye.API_KEY = 'free-key'
    atolye.API_KEY_PAID = ''
    with atolye.GEMINI_CATALOG_LOCK:
        atolye.GEMINI_CATALOG = {model_usage.HYDROGEN}
    atolye._ask_gemini_once = fake_once
    with atolye.database() as db:
        ceviri.set_language(db, lang, atolye.now())
    return info
