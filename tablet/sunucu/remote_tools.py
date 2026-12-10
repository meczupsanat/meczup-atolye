"""One-operation remote executor. Tokens never grant owner or phone access."""
import base64
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
from datetime import datetime,timedelta,timezone

import company_ops
import project_center
import workspace_tools as studio

ALLOWED={'audio_analysis','audio_convert','render_video','ocr','local_transcription'}
CHUNK=64*1024
LIMIT=256*1024*1024


def initialize(db):
    db.executescript('''CREATE TABLE IF NOT EXISTS remote_tool_grants(
      id TEXT PRIMARY KEY,token_hash TEXT NOT NULL UNIQUE,run TEXT NOT NULL,position INTEGER NOT NULL,
      ordinal INTEGER NOT NULL,files TEXT NOT NULL,expires TEXT NOT NULL,revoked INTEGER NOT NULL,
      state TEXT NOT NULL,claim TEXT NOT NULL,result TEXT NOT NULL,created TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS remote_tool_uploads(
      id TEXT PRIMARY KEY,grant_id TEXT NOT NULL,name TEXT NOT NULL,size INTEGER NOT NULL,
      sha256 TEXT NOT NULL,received INTEGER NOT NULL,asset TEXT NOT NULL);''')


def inputs(args):
    ids={args[k] for k in ('asset','audio','srt') if args.get(k)}
    ids.update(s['asset'] for s in args.get('scenes',[]))
    return ids


def authorize(db,data,root):
    run=db.execute('SELECT * FROM personal_runs WHERE id=?',(studio.field(data,'run',32),)).fetchone()
    if not run:raise ValueError('Çalışma bulunamadı.')
    if data.get('revoke'):
        row=db.execute('SELECT * FROM remote_tool_grants WHERE id=? AND run=?',(data['revoke'],run['id'])).fetchone()
        if not row:raise ValueError('Uzak araç izni bulunamadı.')
        db.execute('UPDATE remote_tool_grants SET revoked=1 WHERE id=?',(row['id'],))
        db.execute("UPDATE personal_runs SET owner='',lease_until='',state='blocked',error='Uzak araç izni iptal edildi.' WHERE id=? AND owner=?",(run['id'],'remote:'+row['id']))
        db.execute("UPDATE personal_tool_operations SET state='blocked',error='Uzak araç izni iptal edildi.' WHERE run=? AND position=? AND ordinal=? AND state='running'",(run['id'],row['position'],row['ordinal']))
        return {'revoked':True}
    if data.get('confirmed_transfer') is not True:raise ValueError('Seçili dosyaların bu yürütücüye aktarımını onayla.')
    if run['owner'] and run['lease_until']>studio.stamp():raise ValueError('Çalışma başka yürütücüde, önce durmasını bekle.')
    op=db.execute("SELECT * FROM personal_tool_operations WHERE run=? AND state IN ('pending','blocked') ORDER BY position,ordinal LIMIT 1",(run['id'],)).fetchone()
    if not op or op['tool'] not in ALLOWED:raise ValueError('Sıradaki adım uzak yerel araca uygun değil.')
    args=json.loads(op['args'])
    if 'asset_from' in args:raise ValueError('Önceki çıktı bağlantısı için önce yerel adımı tamamla.')
    ids=data.get('assets')
    if not isinstance(ids,list) or not 1<=len(ids)<=12 or len(set(ids))!=len(ids) or set(ids)!=inputs(args):
        raise ValueError('Yalnız bu araçta kullanılan tüm kaynak dosyaları seç.')
    files=[{**project_center.asset(db,root,run['work'],i,LIMIT),'mtime_ns':(root/i).stat().st_mtime_ns} for i in ids]
    hours=data.get('hours',1)
    if type(hours) is not int or not 1<=hours<=24:raise ValueError('İzin 1–24 saat olabilir.')
    if db.execute("SELECT 1 FROM remote_tool_grants WHERE run=? AND revoked=0 AND state!='completed' AND expires>?",(run['id'],studio.stamp())).fetchone():
        raise ValueError('Açık uzak araç iznini önce iptal et.')
    identity=studio.identifier();token=secrets.token_urlsafe(32)
    expires=(datetime.now(timezone.utc)+timedelta(hours=hours)).isoformat()
    db.execute("INSERT INTO remote_tool_grants VALUES(?,?,?,?,?,?,?,0,'ready','','',?)",
        (identity,hashlib.sha256(token.encode()).hexdigest(),run['id'],op['position'],op['ordinal'],json.dumps(files),expires,studio.stamp()))
    # Hold this operation for the explicitly selected remote executor.
    db.execute("UPDATE personal_runs SET state='remote_waiting',owner='',lease_until='',error='' WHERE id=?",(run['id'],))
    return {'id':identity,'token':token,'expires':expires,'files':files,'tool':op['tool'],
        'notice':'Bu anahtar yalnız bu araç ve dosyalar içindir; teslimi veya yayını onaylayamaz.'}


def grant(db,token):
    if not isinstance(token,str) or not 32<=len(token)<=128:raise ValueError('Uzak araç anahtarı gerekli.')
    row=db.execute('SELECT * FROM remote_tool_grants WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    if not row or row['revoked'] or row['expires']<=studio.stamp():raise ValueError('Uzak araç izni geçersiz veya süresi doldu.')
    return dict(row)


def active(db,row,claim):
    run=db.execute('SELECT r.*,g.state AS goal_state,g.deadline FROM personal_runs r JOIN autonomous_goals g ON g.id=r.goal WHERE r.id=?',(row['run'],)).fetchone()
    if not run or run['goal_state']!='running' or run['deadline']<=studio.stamp():raise ValueError('Hedef duraklatıldı, iptal edildi veya süresi doldu.')
    job=db.execute('SELECT j.* FROM company_jobs j JOIN autonomous_goal_steps s ON s.job=j.id JOIN personal_runs r ON r.goal=s.goal WHERE r.id=? AND s.position=?',(row['run'],row['position'])).fetchone()
    if not job or job['state'] not in ('Açık','Düzeltme istendi'):raise ValueError('Uzak aracın ekip işi artık açık değil.')
    studio.scope(db,dict(job))
    if row['state']!='claimed' or row['claim']!=claim or run['owner']!='remote:'+row['id'] or run['lease_until']<=studio.stamp():
        raise ValueError('Uzak araç kirası geçersiz; eski yürütücü sonuç yazamaz.')
    return run


def request(db,root,token,data):
    if not db.in_transaction:db.execute('BEGIN IMMEDIATE')
    row=grant(db,token);action=data.get('action')
    op=db.execute('SELECT * FROM personal_tool_operations WHERE run=? AND position=? AND ordinal=?',(row['run'],row['position'],row['ordinal'])).fetchone()
    if not op or op['tool'] not in ALLOWED:raise ValueError('Araç kapsamı değişti.')
    project_center.require_operation_preferences(db,row['run'],row['position'])
    if action=='claim':
        if row['state']=='completed':return {'completed':True,'result':json.loads(row['result'])}
        run=db.execute('SELECT r.*,g.state AS goal_state,g.deadline FROM personal_runs r JOIN autonomous_goals g ON g.id=r.goal WHERE r.id=?',(row['run'],)).fetchone()
        if not run or run['goal_state']!='running' or run['deadline']<=studio.stamp():raise ValueError('Hedef çalışmıyor veya süresi doldu.')
        if run['owner'] and run['lease_until']>studio.stamp():raise ValueError('Araç şu anda başka yürütücüde.')
        claim=secrets.token_hex(16)
        until=min(row['expires'],(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat())
        db.execute("UPDATE remote_tool_grants SET state='claimed',claim=? WHERE id=?",(claim,row['id']))
        db.execute("UPDATE personal_runs SET owner=?,lease_until=?,state='remote_waiting' WHERE id=?",('remote:'+row['id'],until,row['run']))
        db.execute("UPDATE personal_tool_operations SET state='running' WHERE run=? AND position=? AND ordinal=?",(row['run'],row['position'],row['ordinal']))
        job=db.execute('SELECT j.* FROM company_jobs j JOIN autonomous_goal_steps s ON s.job=j.id JOIN personal_runs r ON r.goal=s.goal WHERE r.id=? AND s.position=?',(row['run'],row['position'])).fetchone()
        if not job:raise ValueError('Önce ana Atölye’de hedef adımını ekip işine bağla.')
        return {'claim':claim,'work':job['work'],'room':job['room'],'agent':job['agent'],'tool':op['tool'],
            'args':json.loads(op['args']),'files':json.loads(row['files']),'expires':until}
    if action=='finish' and row['state']=='completed':
        if row['claim']!=data.get('claim'):raise ValueError('Sonuç kimliği değişti.')
        return {'completed':True,'result':json.loads(row['result'])}
    run=active(db,row,data.get('claim'))
    if action=='heartbeat':
        until=min(row['expires'],(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat())
        db.execute('UPDATE personal_runs SET lease_until=?,heartbeat=? WHERE id=?',(until,studio.stamp(),row['run']))
        return {'expires':until}
    if action=='read':
        selected=next((f for f in json.loads(row['files']) if f['id']==data.get('asset')),None)
        if not selected:raise ValueError('Bu dosya paylaşım kapsamında değil.')
        file=root/selected['id'];stat=file.stat()
        if file.is_symlink() or stat.st_size!=selected['size'] or stat.st_mtime_ns!=selected.get('mtime_ns'):raise ValueError('Paylaşılacak kaynak sürümü değişti.')
        offset=data.get('offset',0)
        if type(offset) is not int or not 0<=offset<=selected['size']:raise ValueError('Dosya parça konumu geçersiz.')
        if offset==0 and company_ops.file_digest(file)!=selected['sha256']:raise ValueError('Kaynak dosya özeti değişti.')
        with file.open('rb') as stream:stream.seek(offset);chunk=stream.read(CHUNK)
        return {'offset':offset,'data':base64.b64encode(chunk).decode(),'total':selected['size'],'sha256':selected['sha256']}
    staging=root.parent/'uzak-arac-gecici';staging.mkdir(exist_ok=True)
    if action=='upload_start':
        name=studio.field(data,'name',180);size=data.get('size');digest=studio.field(data,'sha256',64)
        import re
        if Path(name).name!=name or not re.fullmatch('[a-f0-9]{64}',digest) or type(size) is not int or not 0<size<=LIMIT:raise ValueError('Çıktı dosyası boyutu/özeti/adı geçersiz.')
        if db.execute('SELECT COUNT(*) FROM remote_tool_uploads WHERE grant_id=?',(row['id'],)).fetchone()[0]>=8:raise ValueError('En çok sekiz çıktı dosyası alınır.')
        identity=studio.identifier()
        with (staging/identity).open('xb') as stream:os.chmod(stream.name,0o600)
        db.execute("INSERT INTO remote_tool_uploads VALUES(?,?,?,?,?,0,'')",(identity,row['id'],name,size,digest))
        return {'upload':identity}
    if action=='upload_chunk':
        upload=db.execute('SELECT * FROM remote_tool_uploads WHERE id=? AND grant_id=?',(data.get('upload'),row['id'])).fetchone()
        if not upload:raise ValueError('Çıktı aktarımı bulunamadı.')
        chunk=base64.b64decode(studio.field(data,'data',90000),validate=True);offset=data.get('offset')
        if not 0<len(chunk)<=CHUNK or type(offset) is not int or offset<0 or offset+len(chunk)>upload['size']:raise ValueError('Çıktı parçası sınırı aşıldı.')
        file=staging/upload['id']
        if offset<upload['received']:
            with file.open('rb') as stream:stream.seek(offset);old=stream.read(len(chunk))
            if old!=chunk:raise ValueError('Yinelenen dosya parçası farklı.')
            return {'received':upload['received']}
        if offset!=upload['received'] or upload['asset']:raise ValueError('Çıktı parçaları sıralı olmalı.')
        with file.open('r+b') as stream:stream.seek(offset);stream.write(chunk);stream.flush();os.fsync(stream.fileno())
        db.execute('UPDATE remote_tool_uploads SET received=? WHERE id=?',(offset+len(chunk),upload['id']))
        return {'received':offset+len(chunk)}
    if action=='finish':
        chosen=data.get('uploads')
        if not isinstance(chosen,list) or not 1<=len(chosen)<=8 or len(set(chosen))!=len(chosen):raise ValueError('Tekil çıktı listesi gerekli.')
        outputs=[]
        for identity in chosen:
            upload=db.execute('SELECT * FROM remote_tool_uploads WHERE id=? AND grant_id=?',(identity,row['id'])).fetchone()
            if not upload or upload['size']!=upload['received']:raise ValueError('Çıktı dosyası eksik.')
            file=staging/upload['id'];digest=company_ops.file_digest(file)
            if digest!=upload['sha256']:raise ValueError('Çıktı dosyasının SHA özeti eşleşmedi.')
            identity=upload['asset'] or studio.identifier();target=root/identity
            if not upload['asset']:
                with file.open('rb') as src,target.open('xb') as dst:shutil.copyfileobj(src,dst,CHUNK);dst.flush();os.fsync(dst.fileno())
                target.chmod(0o600)
                db.execute('INSERT INTO assets VALUES(?,?,?,?,NULL,?)',(identity,run['work'],upload['name'],upload['size'],studio.stamp()))
                db.execute('UPDATE remote_tool_uploads SET asset=? WHERE id=?',(identity,upload['id']))
            outputs.append({'asset':identity,'name':upload['name'],'sha256':digest,'bytes':upload['size']})
        result={'outputs':outputs,'execution':'remote_untrusted','quality':{'passed':False,'findings':['Uzak yürütücü dosyaları alındı; bağımsız içerik incelemesi gerekli.']},'artistic_acceptance':'pending'}
        result['creative_preferences']=json.loads(op['args']).get('_creative_preferences')
        # The local worker only creates a PENDING delivery. Remote output is never approval.
        db.execute("UPDATE personal_tool_operations SET state='done',result=?,error='' WHERE run=? AND position=? AND ordinal=?",(json.dumps(result,ensure_ascii=False),row['run'],row['position'],row['ordinal']))
        db.execute("UPDATE remote_tool_grants SET state='completed',result=? WHERE id=?",(json.dumps(result,ensure_ascii=False),row['id']))
        db.execute("UPDATE personal_runs SET state='running',owner='',lease_until='',error='' WHERE id=?",(row['run'],))
        return {'completed':True,'result':result}
    raise ValueError('Uzak araç işlemi geçersiz.')


def cleanup(db,root):
    staging=root.parent/'uzak-arac-gecici'
    rows=db.execute("SELECT u.id FROM remote_tool_uploads u JOIN remote_tool_grants g ON g.id=u.grant_id WHERE g.revoked=1 OR g.expires<=? OR g.state='completed' LIMIT 64",(studio.stamp(),)).fetchall()
    for row in rows:
        (staging/row[0]).unlink(missing_ok=True)
        db.execute('DELETE FROM remote_tool_uploads WHERE id=?',(row[0],))
