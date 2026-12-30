"""0.87-test.2 → güncel: tablette kurulu sürümün **kendi koduyla** yazılan veri bu sürümle yerinde açılır.

Kurulan paketin uygulama kodu `abccace` ile aynıdır (ondan önceki dört commit yalnız belge ve imza betiği değiştirdi).
Tohum: sohbet, karar, ajan defteri, onay bekleyen paylaşım kartı ve iş, bağlı hesaplar (süresi yazılmamış Threads belirteci dahil),
kayıtlı anahtar, yoksayılmış hata kaydı, zamanlı işlerin nabzı. Denetlenen: (1) her eski satır aynı değerle duruyor (koddan gelen,
sahibin dokunmadığı varsayılanlar dışında), (2) şema temiz kurulumla aynı, (3) dosyalar bayt bayt aynı, (4) şifreli kasadaki
bağlantılar okunuyor, (5) iş sürüyor: Meczup eski sözü bulur, bekleyen kartı bilir, kart ve iş karara bağlanır; ikinci açılış
hiçbir şeyi ikilemiyor. Anahtar ve belirteçler uydurmadır, ağa çıkılmaz.
"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from migrate_083 import FRESH, TABLET, execute, rows_preserved, schema, snapshot
from migrate_086 import VARSAYILAN

BASELINES = {'abccace9134584d3e04ab0479704aef15cb51a7b': '0.87-test.2 (tablette kurulu)'}

SEED = '''
import hashlib,json,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
import atolye, company_ops, defterler, delivery_review, error_log, memory_layers, project_center, schedule_watch
import secret_store, social_accounts, workspace_tools as studio
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
atolye.initialize()
home, root = atolye.DB.parent, atolye.asset_root()
old = (datetime.now(timezone.utc)-timedelta(days=5)).isoformat()
with atolye.database() as db:
    work = studio.project(db, {'title':'Kahve yazıları','kind':'Diğer','rooms':['Redaktör']})
    asset = project_center.save_file(db, root, work, 'teslim.txt', 'Kahve üzerine kısa yazı — ğüşıöç.'.encode())['asset']
    job = company_ops.make_job(db, {'work':work,'room':'Redaktör','agent':'Editör','title':'Kahve yazısı',
        'brief':'Kısa yazı.','review_criteria':'Kısa olmalı.'})
    company_ops.delivery_action(db, {'job':job,'version':0,'action':'deliver','asset':asset,'note':'Onay bekliyor.'}, root)
    delivery_review.review(db, {'job':job,'version':1,'reviewer':'Bağımsız denetçi','verdict':'Geçti','note':'Tamam.'})
    db.execute("INSERT INTO meczup_conversation(id,request_id,message,answer,mode,model,shared_context,digest,created) VALUES(?,?,?,?,?,?,0,'',?)",
               ('t'*32,'r'*32,'Yeğenimin adı Deniz, İzmir’de oturuyor','Ne güzel, aklımda.','sohbet','gemini-4-hydrogen',old))
    karar = memory_layers.add_decision(db, {'confirmed':True,'scope_kind':'work','scope_key':work,'title':'Kısa cümle','note':'Cümleler kısa olsun.'})
    defterler.duzeltme(db, work=work, room='Redaktör', agent='Redaktör', note='Süslü söz kullanma', dayanak='deneme')
    ders = db.execute('SELECT COUNT(*) FROM defter').fetchone()[0]
    assert ders, 'defter boş'
    db.execute("INSERT INTO character_posts(id,platform,room,agent,source_kind,format,topic,title,body,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
               ('k'*32,'X','Tasarı','Araştırmacı','gundem','text','Kütüphane saatleri','Kütüphane saatleri','Gece açık kütüphane olsa gider miydiniz?',old,old))
    social_accounts.save_account(db, home, provider='threads', account_id='1001', label='Deneme Threads', access_token='uydurma-threads')
    social_accounts.save_account(db, home, provider='instagram', account_id='1002', label='Deneme Instagram', page_id='77', access_token='uydurma-instagram')
    db.execute('UPDATE social_accounts SET created=?,updated=?,last_refreshed=?', (old,old,old))
    secret_store.put_secret(home, 'gemini', 'uydurma-anahtar', key='deneme')
    hata = error_log.record(db, origin='server', message='Gece yedeği: deneme hatası', location='deneme')
    error_log.decide(db, {'id':hata,'action':'ignore'})
    for hours in (30, 20):
        schedule_watch.beat(db, datetime.now(timezone.utc)-timedelta(hours=hours))
    assert db.execute('SELECT COUNT(*) FROM schedule_gaps').fetchone()[0]==1
    db.execute("UPDATE character_room_research SET queries='benim sözüm' WHERE room='Kurgu'")
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in root.iterdir() if item.is_file()}
print(json.dumps({'work':work,'job':job,'asset':asset,'hata':hata,'ders':ders,'files':files}))
'''

VERIFY = '''
import hashlib,json,sys
from pathlib import Path
import atolye, atolye_bilgisi, character_engine, company_ops, error_log, hatirlama, memory_layers, secret_store, social_accounts
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
s = json.loads(sys.argv[2])
home, root = atolye.DB.parent, atolye.asset_root()
with atolye.database() as db:
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    history = db.execute('SELECT * FROM upgrade_history').fetchall()
    assert len(history)==1 and history[0]['from_version']=='0.87-test.2' and history[0]['ok']==1, [dict(h) for h in history]
    assert db.execute("SELECT queries FROM character_room_research WHERE room='Kurgu'").fetchone()[0]=='benim sözüm'
    # Bağlantılar yerinde; yeni eklenen kural: süresi yazılmamış Threads belirteci kendini yeniler.
    assert secret_store.get_secret(home,'gemini',key='deneme')=='uydurma-anahtar'
    assert social_accounts.get_valid_token(db, home, 'instagram')[0]=='uydurma-instagram'
    asked = []
    def yenile(url, form, headers):
        asked.append(form['access_token'])
        return {'access_token':'yeni-threads','expires_in':5184000}
    assert social_accounts.get_valid_token(db, home, 'threads', requester=yenile)[0]=='yeni-threads' and asked==['uydurma-threads'], asked
    # Hafıza: beş gün önce söylenen söz, karar ve ders.
    assert any('Deniz' in h['tur']['message'] for h in hatirlama.bul(db,'yeğenim nerede oturuyordu?')), 'eski söz bulunamadı'
    assert any(d['note']=='Cümleler kısa olsun.' for d in memory_layers.gecerli(db, work=s['work']))
    assert db.execute('SELECT COUNT(*) FROM defter').fetchone()[0]==s['ders']
    # Eski boşluğun nedeni bilinmez, uydurulmaz; yoksayılan hata yoksayılmış kalır, geri açılabilir.
    assert db.execute('SELECT neden FROM schedule_gaps').fetchone()[0]==''
    row = db.execute('SELECT state,issue_url,told FROM app_errors WHERE id=?',(s['hata'],)).fetchone()
    assert tuple(row)==('ignored','',''), tuple(row)
    error_log.decide(db, {'id':s['hata'],'action':'reopen'})
    # Meczup eski sürümde açılmış kartı bilir; kart ve iş karara bağlanır.
    assert 'Gece açık kütüphane' in json.dumps(atolye_bilgisi.bekleyenler(db, 'Bugün’de ne bekliyor?'), ensure_ascii=False)
    character_engine.decide_post(db, {'id':'k'*32,'decision':'reject','note':'Söyleyişi yapay.'}, root=root)
    assert db.execute("SELECT state FROM character_posts WHERE id=?",('k'*32,)).fetchone()[0]=='rejected'
    company_ops.delivery_action(db,{'job':s['job'],'version':1,'action':'approve'},root)
    job = company_ops.overview(db,{'work':s['work'],'job':s['job']})['jobs'][0]
    assert job['state']=='Onaylandı' and job['versions'][0]['asset']==s['asset'], job
for name, digest in s['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest, name
print('ok')
'''


if __name__ == '__main__':
    old = Path(sys.argv[1]).resolve()
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=old, text=True).strip()
    if revision not in BASELINES or subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'],
                                                            cwd=old, text=True):
        raise SystemExit('Temiz bir 0.87-test.2 kaynağı gerekli: ' + ', '.join(BASELINES))
    with TemporaryDirectory(prefix='meczup-087-') as target, TemporaryDirectory(prefix='meczup-fresh-') as fresh:
        sample = json.loads(execute(old / 'tablet', SEED, target))
        db_path = Path(target) / 'atolye.sqlite3'
        before = snapshot(db_path)
        seeded = sum(1 for _, rows in before.values() if rows)
        assert 'neden' not in schema(db_path)['schedule_gaps'], 'eski veri eski şemada olmalı'
        execute(TABLET, FRESH, target)
        lost = [x for x in rows_preserved(before, db_path) if x[0] not in VARSAYILAN]
        assert not lost, f'Kaybolan ya da değişen satır: {lost}'
        counts = {t: len(r) for t, (_, r) in snapshot(db_path).items()}
        execute(TABLET, FRESH, target)
        again = {t: len(r) for t, (_, r) in snapshot(db_path).items()}
        assert counts == again, {t: (counts.get(t), n) for t, n in again.items() if counts.get(t) != n}
        print(execute(TABLET, VERIFY, target, json.dumps(sample)))
        execute(TABLET, FRESH, fresh)
        upgraded, clean = schema(db_path), schema(Path(fresh) / 'atolye.sqlite3')
        missing = {t: sorted(set(c) - set(upgraded.get(t, ()))) for t, c in clean.items()
                   if t not in upgraded or set(c) - set(upgraded[t])}
        assert not missing, missing
        print(f'PASS: {BASELINES[revision]} -> güncel; {seeded} dolu tablo denetlendi, kayıp satır yok; şema temiz kurulumla aynı '
              f'({len(clean)} tablo); hafıza, bağlantılar, bekleyen kart ve iş sürdü')
