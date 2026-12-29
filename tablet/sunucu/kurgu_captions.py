"""KURGU-07: final-mix human SRT validation; never transcribe, translate or infer speech.

The independent review must happen before text is applied. Imported KURGU-02
SRT from ONE SOURCE is not automatically timed to KURGU-03 MIX; reject
cross-timeline timestamps but only a human can verify actual word alignment.
"""
import hashlib
import re

MAX_BYTES=16384
MAX_CUES=100
STAMP=re.compile(r'^(\d{2}):([0-5]\d):([0-5]\d),(\d{3})$')
TIMING=re.compile(r'^(\d{2}:[0-5]\d:[0-5]\d,\d{3}) --> (\d{2}:[0-5]\d:[0-5]\d,\d{3})$')
FORBIDDEN=re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069<>]')


def clock(value):
    match=STAMP.fullmatch(value)
    if match is None:raise ValueError('SRT zamanları HH:MM:SS,mmm olmalı.')
    h,m,s,ms=map(int,match.groups())
    return ((h*60+m)*60+s)*1000+ms


def parse_srt(raw,duration_ms):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES:
        raise ValueError('Zamanlı altyazı dosyası en çok 16 KB olmalı.')
    if type(duration_ms) not in (int,float) or not 0<duration_ms<=120000:
        raise ValueError('Kaba kurgunun sesli zaman çizelgesi doğrulanamadı.')
    try:
        value=raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise ValueError('Altyazı UTF-8 olarak okunmalı.') from None
    value=value.replace('\r\n','\n').replace('\r','\n').strip()
    groups=re.split(r'\n\s*\n',value)
    if not 1<=len(groups)<=MAX_CUES:
        raise ValueError('SRT 1–100 konuşma aralığı içermeli.')
    previous=0
    rows=[]
    for index,group in enumerate(groups,1):
        lines=group.split('\n')
        if len(lines) not in (3,4) or lines[0]!=str(index):
            raise ValueError('SRT sıra numaraları 1’den başlamalı; altyazı 1–2 satır olmalı.')
        timing=TIMING.fullmatch(lines[1])
        if not timing:raise ValueError('SRT zaman okları/biçimi geçersiz.')
        start,end=(clock(timing.group(i)) for i in (1,2))
        if start<previous or not start<end<=duration_ms+1:
            raise ValueError('SRT zamanları sıralı, çakışmasız ve sesin gerçek süresinde olmalı.')
        text=lines[2:]
        if any(not 1<=len(line)<=42 or FORBIDDEN.search(line) for line in text):
            raise ValueError('Altyazı satırı 1–42 görünür düz metin karakteri olmalı.')
        rows.append({'start_ms':start,'end_ms':end,'text':'\n'.join(text)})
        previous=end
    return {'cues':rows,'count':len(rows),
            'first_ms':rows[0]['start_ms'],'last_ms':rows[-1]['end_ms'],
            'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
            'timeline_verified':'Aralık biçimi doğrulandı, gerçek sesle kelime eşleşmesi insan denetimidir.'}
