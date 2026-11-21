"""Transparent per-artifact checks. Passing these never approves art or publication."""
import re
import kurgu_subtitles


def check_srt(raw,duration_ms):
    if not isinstance(raw,bytes) or not 0<len(raw)<=256*1024:raise ValueError('Altyazı boyutu geçersiz.')
    try:value=raw.decode('utf-8-sig').replace('\r\n','\n').strip()
    except UnicodeDecodeError:raise ValueError('UTF-8 altyazı gerekli.') from None
    from kurgu_captions import clock,FORBIDDEN,TIMING
    cues=[];previous=0
    for index,block in enumerate(re.split(r'\n\s*\n',value),1):
        lines=block.splitlines()
        if len(lines)<3 or lines[0]!=str(index) or not TIMING.fullmatch(lines[1]):raise ValueError('Altyazı sıra/biçim hatası.')
        a,b=[clock(s) for s in lines[1].split(' --> ')]
        if not previous<=a<b<=duration_ms+1:raise ValueError('Altyazı zamanları kaynak süresinde, sıralı ve çakışmasız olmalı.')
        if len(lines[2:])>2 or any(not line or len(line)>42 or FORBIDDEN.search(line) for line in lines[2:]):raise ValueError('Altyazı metni en çok iki okunur satır olmalı.')
        cues.append({'start_ms':a,'end_ms':b,'text':'\n'.join(lines[2:])});previous=b
    if not 1<=len(cues)<=2000:raise ValueError('Altyazı sayısı sınır dışında.')
    return {'cues':cues,'checks':['sequence','range','overlap','line_length'],'semantic_alignment':'human_review_required'}


def text(content,kind='draft',*,required=()):
    findings=[]
    if not isinstance(content,str) or len(content.strip())<40:findings.append('Anlamlı çalışma metni eksik.')
    for phrase in required:
        if phrase not in content:findings.append('Eksik zorunlu öğe: '+phrase)
    if kind=='research' and not re.search(r'https://\S+',content):findings.append('Doğrulanabilir kaynak bağlantısı eksik.')
    if kind=='scene_plan' and not re.search(r'\d{1,2}:\d{2}|\d+\s*[–-]\s*\d+',content):findings.append('Sahne zaman aralığı eksik.')
    return {'passed':not findings,'findings':findings,'kind':kind,'artistic_acceptance':'pending'}
