"""Audible, generated test recording; no private work, speech or provider."""
import array
import io
import math
import sys
import wave


def sample_wave(version=2, rate=16000, channels=1):
    values = array.array('h')
    for frame in range(rate * 18):
        at = frame / rate
        amplitude = .04 if at < 6 else .32 if at < 10 else .08 if at < 14 else .4
        tone = sum(math.sin(2 * math.pi * frequency * at) for frequency in (220, 330, 440)) / 3
        value = round(32767 * amplitude * tone * (1 if version == 2 else .5))
        values.extend([value] * channels)
    if sys.byteorder != 'little':
        values.byteswap()
    result = io.BytesIO()
    with wave.open(result, 'wb') as output:
        output.setnchannels(channels)
        output.setsampwidth(2)
        output.setframerate(rate)
        output.writeframes(values.tobytes())
    return result.getvalue()


def approved_sample(fixture):
    job = fixture.api('/api/ekip', {'work':fixture.work, 'room':'Müzisyen', 'agent':'Müzisyen',
        'title':'Eşik · üretilmiş örnek ses kaydı', 'brief':'18 sn enstrümantal PCM denemesi; özel eser veya vokal yok.'})['id']
    first = fixture.asset('esik-ornek-v1.wav', sample_wave(1))
    fixture.api('/api/ekip-teslim', {'job':job, 'version':0, 'action':'deliver', 'asset':first, 'note':'İlk örnek sürüm.'})
    fixture.api('/api/ekip-teslim', {'job':job, 'version':1, 'action':'revise', 'note':'v2 örnek seçilecek.'})
    second = fixture.asset('esik-ornek-v2.wav', sample_wave(2))
    fixture.api('/api/ekip-teslim', {'job':job, 'version':1, 'action':'deliver', 'asset':second, 'note':'Onaylı deneme sesi; 3–15 sn seç.'})
    fixture.approve_delivery(job, 2)
    return {'work':fixture.work, 'source_job':job, 'source_version':2, 'start_ms':3000, 'end_ms':15000,
            'brief':'Eşik kısa klibi: ilk üç saniye karanlık eşik, ölçülen enerji değişimlerinde daha geniş plana geç. İzinli görseller gerekli.',
            'request_id':'c' * 32}, second
