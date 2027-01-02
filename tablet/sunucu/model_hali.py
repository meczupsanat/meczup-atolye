"""Gemini'nin son dakikalardaki hâli (Tur 1, G2): hangi model en son ne zaman cevap verdi ya da veremedi.

Anahtarın kayıtlı olması "bağlı" demektir, "cevap veriyor" demek değildir. Üst çubuk, Meczup'un kendini tanıması, sohbetin model
sırası ve "model hâlâ cevap vermiyor mu?" sorusu aynı kaydı okur. Kayıt bellektedir: yalnız son dakikalar önemlidir, Atölye yeniden
açılınca boş başlar. İçerik tutulmaz.
"""
from __future__ import annotations

import threading
import time
from contextlib import contextmanager

SURER = 600    # saniye: bundan eski olay "son dakikalar" sayılmaz
YAVAS = 300    # geç kalan modelden sohbet bu kadar süre sonra yeniden başlar
NEDEN = {'sure': 'süresinde cevap vermedi', 'sunucu': 'Google tarafında hata verdi', 'kota': 'ücretsiz kota doldu',
         'ag': 'internete ulaşılamadı', 'anahtar': 'isteği kabul etmedi (anahtar ya da izin)'}
ETIKET = {'sure': 'Gemini cevap vermiyor', 'sunucu': 'Gemini cevap vermiyor', 'kota': 'Gemini · ücretsiz kota dolu',
          'ag': 'Gemini’ye ulaşılamıyor · ağ', 'anahtar': 'Gemini isteği kabul etmiyor'}
_LOCK = threading.Lock()
_SON = {}      # model → (an, neden; '' = cevap verdi)
_DENEYEN = [0]  # şu an yedek sırasını yürüten çağrı sayısı


@contextmanager
def deneme(say=True):
    """Sohbet yedek modelleri sırayla denerken: biri düştü diye "cevap vermiyor" denmez, sıra henüz bitmedi."""
    with _LOCK:
        _DENEYEN[0] += bool(say)
    try:
        yield
    finally:
        with _LOCK:
            _DENEYEN[0] -= bool(say)


def deneniyor():
    with _LOCK:
        return _DENEYEN[0] > 0


def sifirla():
    with _LOCK:
        _SON.clear()


def yaz(model, neden=''):
    with _LOCK:
        _SON.pop(model, None)
        _SON[model] = (time.monotonic(), neden)  # sözlüğün sonu hep en yeni olaydır


def neden(exc):
    """Hata Gemini'nin hâlini mi anlatıyor? Neden anahtarı ya da ''."""
    code = getattr(exc, 'code', None)
    if code == 429:
        return 'kota'
    if isinstance(code, int):
        return 'sunucu' if code >= 500 else 'anahtar' if code in (401, 403) else ''
    text = str(exc)
    if 'zaman aşımı' in text:
        return 'sure'
    return 'ag' if text.startswith(("Gemini'ye ulaşılamadı", 'Gemini bağlantısı')) else ''


def gec_kaldi(model):
    """Bu model az önce geç mi kaldı? Sohbet o sırada yedekten başlar, her mesajda yeniden beklenmez."""
    with _LOCK:
        when, why = _SON.get(model, (0, ''))
    return why in ('sure', 'sunucu') and time.monotonic() - when < YAVAS


def son():
    """En son olay: {'model', 'neden', 'dakika'} ya da None (son dakikalarda çağrı yok)."""
    with _LOCK:
        if not _SON:
            return None
        model, (when, why) = next(reversed(_SON.items()))
    ago = time.monotonic() - when
    return {'model': model, 'neden': why, 'dakika': int(ago // 60)} if ago < SURER else None


def kesinti():
    """Gemini şu an cevap vermiyorsa ``son()``; bir modeli bile cevap veriyorsa None."""
    last = son()
    return last if last and last['neden'] else None


def geciken():
    """Cevabı başka model verdi ama son dakikalarda geç kalan var: {'model', 'neden', 'dakika'} ya da None."""
    with _LOCK:
        rows = [(m, w, n) for m, (w, n) in _SON.items() if n and time.monotonic() - w < SURER]
    return {'model': rows[-1][0], 'neden': rows[-1][2], 'dakika': int((time.monotonic() - rows[-1][1]) // 60)} if rows else None


def cevap_ani(now=None):
    """Son olay başarılı bir cevapsa anı (UTC), değilse None: bekleyen işler model gelince sırasını beklemeden sürer (ADR-069)."""
    from datetime import datetime, timedelta, timezone
    with _LOCK:
        if not _SON:
            return None
        when, why = next(reversed(_SON.values()))
    return None if why else (now or datetime.now(timezone.utc)) - timedelta(seconds=time.monotonic() - when)


def bekleme():
    """İş verildiği anda model kapalıysa sahibe söylenecek tek cümle; açıksa ''."""
    last = kesinti()
    if not last:
        return ''
    return ('Ücretsiz kota şu an dolu; açılınca kendim başlarım.' if last['neden'] == 'kota'
            else 'Model şu an cevap vermiyor; gelince kendim başlarım.')


def _once(minutes):
    return 'az önce' if minutes < 1 else f'{minutes} dakika önce'


def cumle(bagli=True):
    """Sahibe ve Meczup'un istemine: modelin şu anki hâli, tek cümle."""
    import meczup_planner
    if not bagli:
        return 'Şu an bağlı model yok.'
    ad = lambda item: meczup_planner.model_label(item['model'])
    last = son()
    if last and last['neden']:
        return f"Model şu an cevap vermiyor: {ad(last)} {_once(last['dakika'])} {NEDEN[last['neden']]}."
    slow = geciken()
    if last and slow:
        return f"Model cevap veriyor. {ad(slow)} {_once(slow['dakika'])} {NEDEN[slow['neden']]}; yerine {ad(last)} cevapladı."
    if last:
        return f"Model cevap veriyor; son cevabı {_once(last['dakika'])} {ad(last)} verdi."
    return 'Model bağlı; son on dakikada ona bir şey sormadım, şu an cevap verip vermediğini denemeden bilemem.'
