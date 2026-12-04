#!/usr/bin/env python3
"""Run one scoped Atölye media operation on this PC; no owner credentials needed."""
import argparse
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import threading
import urllib.request
from urllib.parse import urlsplit

sys.path.insert(0,str(Path(__file__).parent/'sunucu'))
import local_studio_tools
import project_center
import room_files
import workspace_tools


def prepare_db(db,work,room,creative=None,title='Seçili uzak çalışma',kind='Araç'):
    """Bilgisayardaki geçici çalışma veritabanı: yalnız bu işin eseri ve odası."""
    workspace_tools.init(db);project_center.initialize(db);room_files.initialize(db)
    db.execute('INSERT INTO works VALUES(?,?,?,?,?)',(work,title,kind,json.dumps([room]),workspace_tools.stamp()))
    if creative is not None:
        version=creative.get('version')
        if type(version) is not int or not 0<=version<=2147483647:raise ValueError('Eser tercih sürümü geçersiz.')
        preferences=workspace_tools.field(creative,'preferences',2000,False)
        db.execute('INSERT INTO project_profiles VALUES(?,NULL,?,?,?)',(work,'','',preferences))
        if version:
            snapshot=json.dumps(dict(db.execute('SELECT * FROM project_profiles WHERE work=?',(work,)).fetchone()),ensure_ascii=False,sort_keys=True)
            db.execute('INSERT INTO project_profile_versions VALUES(?,?,?,?)',(work,version,snapshot,workspace_tools.stamp()))
        project_center.require_preferences(db,work,creative)


def download(db,root,work,files,read):
    """Kaynakları parça parça indirir, SHA-256 ile doğrular ve geçici veritabanına kaydeder."""
    for source in files:
        target=root/source['id'];digest=hashlib.sha256();offset=0
        with target.open('xb') as stream:
            os.chmod(target,0o600)
            while offset<source['size']:
                local_studio_tools.check_control()
                result=read(source['id'],offset)
                chunk=base64.b64decode(result['data'],validate=True)
                if result['offset']!=offset or not chunk or offset+len(chunk)>source['size']:raise ValueError('Kaynak aktarımı eksik veya sırasız.')
                stream.write(chunk);digest.update(chunk);offset+=len(chunk)
        if digest.hexdigest()!=source['sha256']:raise ValueError('Uzak kaynak SHA özeti eşleşmedi.')
        db.execute('INSERT INTO assets VALUES(?,?,?,?,NULL,?)',(source['id'],work,source['name'],source['size'],workspace_tools.stamp()))


def upload(root,outputs,start,chunk_fn,size=64*1024):
    """Çıktıları sırayla yükler; her parçanın alındığını doğrular. Yükleme kimliklerini döndürür."""
    uploads=[]
    for output in outputs:
        identity=start(output);offset=0
        with (root/output['asset']).open('rb') as stream:
            while True:
                local_studio_tools.check_control();chunk=stream.read(size)
                if not chunk:break
                received=chunk_fn(identity,offset,chunk)
                offset+=len(chunk)
                if received['received']!=offset:raise ValueError('Çıktı parçası alınmadı.')
        uploads.append(identity)
    return uploads


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


def execute(url,token,*,requester=None):
    parsed=urlsplit(url)
    if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('Atölye’nin HTTPS adresini veya aynı bilgisayarda localhost adresini kullan.')
    if parsed.scheme=='http' and parsed.hostname not in ('127.0.0.1','localhost','::1'):
        raise ValueError('Uzak dosyalar ve anahtar için HTTPS gereklidir. Telefon uzak bağlantı adresini kullan.')
    endpoint=url.rstrip('/')+'/api/uzak-arac';opener=urllib.request.build_opener(NoRedirect())
    def request(data):
        if requester:return requester(data)
        req=urllib.request.Request(endpoint,json.dumps(data).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+token})
        with opener.open(req,timeout=60) as response:
            raw=response.read(150001)
            if len(raw)>150000:raise ValueError('Uzak araç yanıtı fazla büyük.')
            return json.loads(raw)
    packet=request({'action':'claim'})
    if packet.get('completed'):return packet
    claim=packet['claim'];stop=threading.Event();errors=[]
    def beat():
        while not stop.wait(20):
            try:request({'action':'heartbeat','claim':claim})
            except Exception as exc:errors.append(str(exc));return
    thread=threading.Thread(target=beat,daemon=True);thread.start()
    control=local_studio_tools.CONTROL.set(lambda:not errors)
    try:
        with tempfile.TemporaryDirectory(prefix='meczup-uzak-arac-') as temp:
            root=Path(temp)/'eser-dosyalari';root.mkdir()
            with sqlite3.connect(Path(temp)/'worker.sqlite3') as db:
                db.row_factory=sqlite3.Row
                prepare_db(db,packet['work'],packet['room'],packet['args'].get('_creative_preferences'))
                download(db,root,packet['work'],packet['files'],lambda asset,offset:request({'action':'read','claim':claim,'asset':asset,'offset':offset}))
                db.commit()
                result=local_studio_tools.execute(db,root,packet['work'],packet['tool'],packet['args'],room=packet['room'],agent=packet['agent']);db.commit()
                uploads=upload(root,result['outputs'],
                    lambda output:request({'action':'upload_start','claim':claim,'name':output['name'],'size':output['bytes'],'sha256':output['sha256']})['upload'],
                    lambda identity,offset,chunk:request({'action':'upload_chunk','claim':claim,'upload':identity,'offset':offset,'data':base64.b64encode(chunk).decode()}))
                return request({'action':'finish','claim':claim,'uploads':uploads})
    finally:
        local_studio_tools.CONTROL.reset(control);stop.set();thread.join(timeout=60)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('url',help='Atölye HTTPS kök adresi');args=parser.parse_args()
    token=getpass.getpass('Bu çalışma için süreli uzak araç anahtarı: ')
    try:
        result=execute(args.url,token)
        print('Çıktılar Atölye’ye alındı; insan incelemesi bekliyor.' if result.get('completed') else 'Çalışma sonucu kaydedildi.')
    except Exception as exc:
        print('Araç durdu: '+str(exc),file=sys.stderr);sys.exit(1)
