"""Real local production tools. No shell strings, network or external publishing.

The same registry is used by explicit tool actions and the bounded worker.
Missing native tools are reported as blocked, never replaced by fake outputs.
"""
import hashlib
import html
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave
from contextvars import ContextVar
from zipfile import ZipFile, ZIP_DEFLATED

import project_center
import workspace_tools as studio

NAMES = {
    'inventory':'Dosya ve kaynak denetimi', 'audio_analysis':'Ses teknik analizi',
    'audio_convert':'PCM WAV türevi', 'render_video':'Sahne ve altyazıdan video',
    'book_layout':'Kitap mizanpajı', 'ocr':'Taranmış belge metni',
    'handoff':'Taşınabilir iş devri', 'publication_package':'Yayın hazırlık paketi',
    'read_source':'Seçili açık kaynağı incele','model_draft':'İzinli modelle çalışma taslağı',
    'agent_plan':'Meczup hedefi değerlendirsin ve araçları çalıştırsın',
    'local_transcription':'Yerel Türkçe konuşma dökümü',
    'episode_draft':'Bölümün dil metni ve altyazı taslağı',
    'promotion_assemble':'Tanıtım dillerini ve gerçek kesitleri birleştir',
    'translation_assemble':'Doğrulanmış çeviri parçalarını birleştir',
    'episode_package':'Onaylı çok dilli bölüm paketini dışa aktar',
    'music_process':'Müzik odası: kesme, geçiş, denge, sıkıştırma, EQ, katman karışımı, konuşma altına kısma, LUFS'}
CONTROL=ContextVar('meczup_local_control',default=None)


def check_control():
    check=CONTROL.get()
    if check is not None and not check():raise ValueError('İş durduruldu, iptal edildi veya süre doldu.')


def capabilities():
    ff=bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
    return [{'id':key,'name':name,'available':
             (ff if key in ('audio_convert','render_video','music_process') else
              bool(shutil.which('tesseract')) if key=='ocr' else
              bool(ff and shutil.which('whisper-cli') and Path(os.getenv('MECZUP_WHISPER_MODEL','')).is_file()) if key=='local_transcription' else True),
             'execution':'provider' if key in ('model_draft','agent_plan') else 'public_network_read' if key=='read_source' else 'local',
             'external_effect':key in ('model_draft','agent_plan','read_source')}
            for key,name in NAMES.items()]


def native(command, *, timeout=90, cwd=None):
    executable=shutil.which(command[0])
    if not executable:raise ValueError(command[0]+' bu yürütücüde kurulu değil.')
    try:
        import time
        with subprocess.Popen([executable,*command[1:]],cwd=cwd,stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,stderr=subprocess.PIPE) as process:
            start=time.monotonic()
            try:
                while True:
                    check_control()
                    if time.monotonic()-start>timeout:raise subprocess.TimeoutExpired(command,timeout)
                    try:
                        stdout,stderr=process.communicate(timeout=0.25)
                        break
                    except subprocess.TimeoutExpired:continue
            except BaseException:
                process.kill();process.communicate();raise
            result=subprocess.CompletedProcess(command,process.returncode,stdout,stderr)
    except subprocess.TimeoutExpired:
        raise ValueError('Yerel işlem süre sınırında durduruldu.') from None
    if result.returncode:
        raise ValueError('Yerel araç işlemi tamamlamadı: '+result.stderr.decode(errors='replace')[-700:])
    return result.stdout


def input_file(db, root, work, identity, expected=None, limit=256*1024*1024):
    record=project_center.asset(db,root,work,identity,limit)
    if expected and record['sha256']!=expected:raise ValueError('Kaynak dosya sürümü değişti.')
    return record, root/record['id']


def save(db,root,work,name,content,room,agent):
    return project_center.save_file(db,root,work,name,content,room=room,agent=agent)


def probe(path):
    if shutil.which('ffprobe'):
        return json.loads(native(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-show_streams','-show_format','-of','json',str(path)]))
    import media_container_probe
    return media_container_probe.probe_container(path)


def inspect_audio(path):
    try:
        with wave.open(str(path),'rb') as source:
            if source.getsampwidth()!=2 or source.getnchannels() not in (1,2):
                raise ValueError('Analiz için 16-bit mono/stereo PCM WAV gerekli.')
            channels=source.getnchannels();rate=source.getframerate();frames=source.getnframes()
            import array,sys
            total=0;energy=0;peak=0;clipped=0;silent=0
            while True:
                check_control()
                raw=source.readframes(32768)
                if not raw:break
                samples=array.array('h',raw)
                if sys.byteorder!='little':samples.byteswap()
                for value in samples:
                    n=abs(value);energy+=value*value;total+=1;peak=max(peak,n)
                    clipped+=n>=32760;silent+=n<100
            if not total:raise ValueError('Ses kaydı boş.')
            rms=math.sqrt(energy/total)
            return {'duration_ms':round(frames*1000/rate),'sample_rate':rate,'channels':channels,
                    'frames':frames,'peak_dbfs':round(20*math.log10(max(peak,1)/32768),2),
                    'rms_dbfs':round(20*math.log10(max(rms,1)/32768),2),
                    'clipped_fraction':clipped/total,'near_silence_fraction':silent/total,
                    'semantic_listening':False,
                    'limitations':'Teknik ölçüm. Güfte, tını ve sanatsal uygunluk dinleyerek incelenmeli.'}
    except (wave.Error,EOFError):
        raise ValueError('WAV çözümlenemedi. Önce PCM türevini oluştur.') from None


def render(db,root,work,args,room,agent):
    audio,audio_path=input_file(db,root,work,args.get('audio'),args.get('audio_sha256'))
    info=probe(audio_path)
    duration=float(info.get('format',{}).get('duration',0))
    if not 0<duration<=7200:raise ValueError('Ses süresi 0–7200 saniye arasında olmalı.')
    scenes=args.get('scenes')
    if not isinstance(scenes,list) or not 1<=len(scenes)<=120:raise ValueError('1–120 sahne gerekli.')
    expected=0;manifest=[];inputs=[]
    for scene in scenes:
        if not isinstance(scene,dict):raise ValueError('Sahne biçimi geçersiz.')
        start,end=scene.get('start_ms'),scene.get('end_ms')
        if type(start) is not int or type(end) is not int or start!=expected or not start<end<=duration*1000+100:
            raise ValueError('Sahneler sıralı, boşluksuz ve ses süresinde olmalı.')
        asset,path=input_file(db,root,work,scene.get('asset'),scene.get('sha256'),64*1024*1024)
        video=asset['name'].lower().endswith(('.mp4','.webm','.mov','.mkv'))
        if not video and not asset['name'].lower().endswith(('.png','.jpg','.jpeg','.webp')):
            raise ValueError('Her sahne için yerel görsel veya video seç.')
        source_start=scene.get('source_start_ms',0)
        if type(source_start) is not int or source_start<0:raise ValueError('Video kaynak giriş zamanı geçersiz.')
        if video:
            media=probe(path)
            if not any(s.get('codec_type')=='video' for s in media.get('streams',[])) or source_start+end-start>float(media.get('format',{}).get('duration',0))*1000+1:raise ValueError('Video kesiti seçilen sahne süresini karşılamıyor.')
        manifest.append({**scene,'sha256':asset['sha256'],'name':asset['name']})
        inputs.append((path,(end-start)/1000,video,source_start/1000));expected=end
    if abs(expected-duration*1000)>100:raise ValueError('Sahneler sesin sonuna kadar uzanmalı.')
    with tempfile.TemporaryDirectory(prefix='meczup-render-') as tmp:
        tmp=Path(tmp);parts=[]
        for index,(path,seconds,is_video,source_start) in enumerate(inputs):
            target=tmp/f'{index:03d}.mp4'
            source_args=(['-ss',str(source_start)] if is_video else ['-loop','1'])+['-i',str(path)]
            native(['ffmpeg','-nostdin','-v','error','-y','-protocol_whitelist','file,pipe',*source_args,'-t',str(seconds),'-an',
                '-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1',
                '-r','24','-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p',str(target)],timeout=300)
            parts.append("file '"+str(target).replace("'","'\\''")+"'")
        listing=tmp/'parts.txt';listing.write_text('\n'.join(parts))
        output=tmp/'video.mp4'
        command=['ffmpeg','-nostdin','-v','error','-y','-protocol_whitelist','file,pipe','-f','concat','-safe','0','-i',str(listing),'-protocol_whitelist','file,pipe','-i',str(audio_path)]
        caption=None
        if args.get('srt'):
            caption,caption_path=input_file(db,root,work,args['srt'],args.get('srt_sha256'),256*1024)
            if args.get('caption_confirmed') is not True:raise ValueError('Altyazı süre ve metin incelemesini onayla.')
            from production_quality import check_srt
            check_srt(caption_path.read_bytes(),round(duration*1000))
            local=tmp/'captions.srt';shutil.copyfile(caption_path,local)
            command+=['-vf','subtitles=captions.srt','-c:v','libx264','-preset','veryfast']
        else:command+=['-c:v','copy']
        command+=['-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(output)]
        native(command,timeout=600,cwd=tmp)
        result=probe(output)
        if not any(s['codec_type']=='video' for s in result['streams']) or not any(s['codec_type']=='audio' for s in result['streams']):
            raise ValueError('Görüntü ve ses birlikte doğrulanamadı.')
        if abs(float(result['format']['duration'])-duration)>0.25:raise ValueError('Video/ses süresi toleransı aşıldı.')
        if output.stat().st_size>256*1024*1024:raise ValueError('Video 256 MB sınırını aştı.')
        file=save(db,root,work,'sahne-kurgusu.mp4',output.read_bytes(),room,agent)
    evidence={'audio':audio,'scenes':manifest,'caption':caption,'media':result,
              'generated_visuals':False,'artistic_acceptance':'pending'}
    proof=save(db,root,work,'kurgu-kaynaklari.json',json.dumps(evidence,ensure_ascii=False,indent=2).encode(),room,agent)
    return {'outputs':[file,proof],'measurement':{'duration_ms':round(duration*1000)},
            'notice':'Gerçek görseller, ses ve seçilmiş altyazıyla MP4 üretildi. Sanatsal inceleme bekliyor.'}


def book(db,root,work,args,room,agent):
    import document_word
    documents=[dict(r) for r in db.execute('SELECT * FROM document_versions WHERE work=? ORDER BY version DESC',(work,))]
    # The existing schema uses work-level immutable document versions.
    if not documents:raise ValueError('Mizanpaj için kayıtlı bir metin sürümü gerekli.')
    version=args.get('version')
    chosen=next((r for r in documents if r['version']==version),None)
    if not chosen:raise ValueError('Geçerli metin sürümünü seç.')
    text=chosen['body'];title=str(args.get('title') or chosen['title'])[:180]
    flags=bytes(chosen.get('word_styles') or b'')
    output=document_word.export(text,flags)
    with ZipFile(io.BytesIO(output)) as z:
        contents={n:z.read(n) for n in z.namelist()}
    import xml.etree.ElementTree as ET
    W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    document=ET.fromstring(contents['word/document.xml']);body=document.find('{'+W+'}body')
    section=body.find('{'+W+'}sectPr')
    if section is None:section=ET.SubElement(body,'{'+W+'}sectPr')
    ET.SubElement(section,'{'+W+'}pgSz',{'{'+W+'}w':'8391','{'+W+'}h':'11906'})
    ET.SubElement(section,'{'+W+'}pgMar',{('{'+W+'}'+k):v for k,v in {'top':'1134','bottom':'1134','left':'1134','right':'1134'}.items()})
    contents['word/document.xml']=ET.tostring(document,encoding='utf-8',xml_declaration=True)
    out=io.BytesIO()
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        for name,value in contents.items():z.writestr(name,value)
    page='<!doctype html><meta charset="utf-8"><title>'+html.escape(title)+'</title><style>@page{size:A5;margin:20mm}body{font:12pt Georgia,serif;line-height:1.5}pre{font:inherit;white-space:pre-wrap}h1{break-after:avoid}</style><h1>'+html.escape(title)+'</h1><pre>'+document_word.preview(text,flags)+'</pre>'
    return {'outputs':[save(db,root,work,'kitap-mizanpaj.docx',out.getvalue(),room,agent),
                        save(db,root,work,'kitap-basim-prova.html',page.encode(),room,agent)],
            'source_version':version,'notice':'A5 çalışma mizanpajı ve baskı provası. Asıl nüsha değiştirilmedi.'}


def execute(db,root,work,tool,args,*,room='Tasarı',agent='Araştırmacı'):
    studio.scope(db,{'work':work,'room':room,'agent':agent})
    import istasyon_araclari  # GEL-026-D4: yalnız bilgisayar istasyonunun araçları (planlayıcı listesinde yok)
    if tool in istasyon_araclari.NAMES and isinstance(args,dict):
        return istasyon_araclari.execute(db,root,work,tool,args,room,agent)
    if tool not in NAMES or not isinstance(args,dict):raise ValueError('Kayıtlı bir yerel araç seç.')
    project_center.require_preferences(db,work,args.get('_creative_preferences'))
    if '_episode_plan_sha256' in args:
        import episode_package
        episode_package.require_plan(db,work,args['_episode_plan_sha256'])
    if tool in ('episode_draft','episode_package'):
        import episode_package
        if tool=='episode_draft':return episode_package.draft(db,{**args,'work':work},root,room=room,agent=agent)
        return {'outputs':[episode_package.export(db,{**args,'work':work},root)]}
    if tool in ('model_draft','agent_plan'):raise ValueError('Model aracı yalnız onaylı çalışma yürütücüsünden çağrılabilir.')
    if tool=='inventory':
        rows=[dict(r) for r in db.execute('SELECT id,name,size,url FROM assets WHERE work=? ORDER BY created',(work,))]
        for row in rows:
            if row['url']:row['status']='link_only';continue
            try:row.update(project_center.asset(db,root,work,row['id'],256*1024*1024));row['status']='verified'
            except (ValueError,OSError):row['status']='missing_or_changed'
        output={'files':rows,'missing':[r['id'] for r in rows if r['status']=='missing_or_changed'],
                'read_scope':'File bytes hashed; meaning and artistic quality not assessed.'}
        return {'outputs':[save(db,root,work,'dosya-denetimi.json',json.dumps(output,ensure_ascii=False,indent=2).encode(),room,agent)],'report':output}
    if tool=='handoff':
        import work_context
        output=work_context.handoff(db,work,goal=args.get('goal',''),root=root)
        return {'outputs':[save(db,root,work,'meczup-is-devri.json',json.dumps(output,ensure_ascii=False,indent=2).encode(),room,agent)]}
    if tool=='render_video':return render(db,root,work,args,room,agent)
    if tool=='book_layout':return book(db,root,work,args,room,agent)
    if tool=='publication_package':
        for source in args.get('asset_versions',[]):
            if project_center.asset(db,root,work,source['asset'])['sha256']!=source['sha256']:raise ValueError('Paket kaynak sürümü değişti.')
        return {'outputs':[project_center.package(db,{**args,'work':work},root)]}
    if tool=='read_source':
        import source_research
        result=source_research.read_source(db,work,args.get('url'),confirmed=True)
        proposals=source_research.proposals(db,work,result['id'])
        proof={'source':result,'observations':proposals}
        return {'outputs':[save(db,root,work,'kaynak-inceleme.json',json.dumps(proof,ensure_ascii=False,indent=2).encode(),room,agent)],
                'source':result['url'],'sha256':result['sha256'],'observations':len(proposals['items'])}
    record,path=input_file(db,root,work,args.get('asset'),args.get('sha256'))
    if tool=='music_process':
        import music_room
        for layer in [*(args.get('stems') or []),*([args['speech']] if args.get('speech') else [])]:
            input_file(db,root,work,layer.get('asset'),layer.get('sha256'))
        name=studio.field(args,'name',180)
        if Path(name).name!=name or not name.lower().endswith(('.wav','.mp3')):raise ValueError('Müzik çıktısının adı geçersiz.')
        with tempfile.TemporaryDirectory(prefix='meczup-muzik-') as tmp:
            output=music_room.render(root,{**args,'ops':music_room.validate_ops(args.get('ops'))},Path(tmp)/('muzik'+Path(name).suffix.lower()))
            if output.stat().st_size>256*1024*1024:raise ValueError('Müzik çıktısı 256 MB sınırını aştı.')
            report=inspect_audio(output)
            file=save(db,root,work,name,output.read_bytes(),room,agent)
        return {'outputs':[file],'report':report,'source_sha256':record['sha256']}
    if tool=='audio_analysis':
        report=inspect_audio(path);report['source_sha256']=record['sha256']
        return {'outputs':[save(db,root,work,'ses-teknik-analiz.json',json.dumps(report,ensure_ascii=False,indent=2).encode(),room,agent)],'report':report}
    if tool=='audio_convert':
        if float(probe(path).get('format',{}).get('duration',0))>7200:raise ValueError('Kaynak iki saat sınırını aşıyor; açık kesit seç.')
        with tempfile.TemporaryDirectory(prefix='meczup-pcm-') as tmp:
            output=Path(tmp)/'audio.wav'
            native(['ffmpeg','-nostdin','-v','error','-y','-protocol_whitelist','file,pipe','-i',str(path),'-vn','-ar','48000','-ac','2','-c:a','pcm_s16le',str(output)],timeout=300)
            if output.stat().st_size>256*1024*1024:raise ValueError('PCM türevi 256 MB sınırını aştı.')
            report=inspect_audio(output)
            file=save(db,root,work,'ses-48000-stereo.wav',output.read_bytes(),room,agent)
        return {'outputs':[file],'report':report,'source_sha256':record['sha256']}
    if tool=='local_transcription':
        model=Path(os.getenv('MECZUP_WHISPER_MODEL',''))
        if not model.is_file():raise ValueError('Yerel Whisper model dosyası bu yürütücüde tanımlı değil.')
        with tempfile.TemporaryDirectory(prefix='meczup-asr-') as tmp:
            tmp=Path(tmp);audio=tmp/'speech.wav';output=tmp/'transcript'
            native(['ffmpeg','-nostdin','-v','error','-y','-protocol_whitelist','file,pipe','-i',str(path),
                    '-vn','-ar','16000','-ac','1','-c:a','pcm_s16le',str(audio)],timeout=300)
            if audio.stat().st_size>256*1024*1024:raise ValueError('Döküm ses boyutu sınırı aşıldı.')
            language=args.get('language','tr')
            if language not in ('tr','en','auto'):raise ValueError('Döküm dili desteklenmiyor.')
            native(['whisper-cli','-m',str(model),'-f',str(audio),'-l',language,'-osrt','-of',str(output)],timeout=900)
            subtitle=output.with_suffix('.srt')
            if not subtitle.is_file() or not subtitle.read_bytes().strip():raise ValueError('Yerel döküm çıktı üretmedi.')
            report=inspect_audio(audio)
            from production_quality import check_srt
            # Preserve raw ASR even if its line wrapping needs human correction.
            raw=subtitle.read_bytes()
            try:quality=check_srt(raw,report['duration_ms'])
            except ValueError as exc:quality={'passed':False,'findings':[str(exc)]}
            return {'outputs':[save(db,root,work,'yerel-dokum.srt',raw,room,agent)],
                    'source_sha256':record['sha256'],'quality':quality,
                    'human_review':'Türkçe doğruluk ve şarkı güftesiyle uyum dinleyerek kontrol edilmeli.'}
    if tool=='ocr':
        language=args.get('language','tur+eng')
        if language not in ('tur','eng','tur+eng'):raise ValueError('OCR dili desteklenmiyor.')
        with tempfile.TemporaryDirectory(prefix='meczup-ocr-') as tmp:
            tmp=Path(tmp);images=[path]
            if record['name'].lower().endswith('.pdf'):
                first=args.get('first_page',1);last=args.get('last_page',first)
                if type(first) is not int or type(last) is not int or not 1<=first<=last<=first+19:raise ValueError('En çok 20 PDF sayfası seç.')
                native(['pdftoppm','-f',str(first),'-l',str(last),'-scale-to','2400','-png',str(path),str(tmp/'page')],timeout=120)
                images=sorted(tmp.glob('page-*.png'))
            elif not record['name'].lower().endswith(('.png','.jpg','.jpeg','.tif','.tiff','.webp')):
                raise ValueError('OCR için PDF veya yerel tarama görseli seç.')
            if not images:raise ValueError('OCR sayfası çıkarılamadı.')
            sections=[native(['tesseract',str(image),'stdout','-l',language],timeout=90).decode('utf-8') for image in images]
        text='\n\n'.join(sections)
        if not text.strip():raise ValueError('OCR okunabilir metin bulamadı.')
        return {'outputs':[save(db,root,work,'ocr-calisma-metni.txt',text.encode(),room,agent)],
                'source_sha256':record['sha256'],'pages':len(images),'human_review':'required'}
    raise ValueError('Araç uygulanamadı.')
