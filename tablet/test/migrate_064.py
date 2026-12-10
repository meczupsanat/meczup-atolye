"""Produce a synthetic database with the actual 0.64 code and exercise an in-place upgrade."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

BASELINE = '0ceb0d018fae18cf555b9bcf6f79beab583ce8c6'
TABLET = Path(__file__).resolve().parents[1]

SEED = '''
import hashlib,json,sys
from pathlib import Path
import atolye, company_ops, delivery_review, project_center, workspace_tools as studio
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
atolye.initialize()
content = 'Örnek şiir teslimi.\\nİkinci dize.'.encode()
with atolye.database() as db:
    work = studio.project(db, {'title':'0.64 örnek eser','kind':'Kitap','rooms':['Redaktör','Kurgu']})
    docs = project_center.document(db, {'work':work,'version':0,'title':'Deneme şiiri',
        'body':'İlk dize\\nİkinci dize', 'author':'Yazar'}, atolye.asset_root())
    asset = project_center.save_file(db,atolye.asset_root(),work,'teslim.txt',content)['asset']
    job = company_ops.make_job(db, {'work':work,'room':'Redaktör','agent':'Editör',
        'title':'Yazı teslimi','brief':'Kayıtları yükseltme sonrasında aç.',
        'review_criteria':'İki dize korunmalı.'})
    company_ops.delivery_action(db, {'job':job,'version':0,'action':'deliver','asset':asset,
        'note':'Eski sürümde onay bekliyor.'},atolye.asset_root())
    delivery_review.review(db, {'job':job,'version':1,'reviewer':'Bağımsız denetçi',
        'verdict':'Geçti','note':'İki dize kontrol edildi.'})
    task = atolye.new_task(db,'Eski görev','Üretim geçmişi','demo',work=work,assigned_role='Kurgu')
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in atolye.asset_root().iterdir()}
print(json.dumps({'work':work,'job':job,'task':task,'asset':asset,'docs':docs['files'],'files':files}))
'''

VERIFY = '''
import hashlib,json,sys
from pathlib import Path
import atolye, company_ops, project_center
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
sample = json.loads(sys.argv[2])
for _ in range(2):
    atolye.initialize()
with atolye.database() as db:
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert db.execute('SELECT title FROM tasks WHERE id=?',(sample['task'],)).fetchone()[0]=='Eski görev'
    work = project_center.hub(db,sample['work'],atolye.asset_root())
    assert work['documents'][0]['files']==sample['docs']
    job = company_ops.overview(db,{'work':sample['work'],'job':sample['job']})['jobs'][0]
    assert job['state']=='Onay bekliyor' and job['versions'][0]['asset']==sample['asset']
    assert job['chain']==[]
    company_ops.delivery_action(db,{'job':sample['job'],'version':1,'action':'approve'},atolye.asset_root())
    job = company_ops.overview(db,{'work':sample['work'],'job':sample['job']})['jobs'][0]
    assert job['state']=='Onaylandı'
    assert job['chain'][0]['kind']=='legacy_assignment'
    assert job['chain'][-1]['version']==1 and job['chain'][-1]['recipient']=='Kullanıcı'
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in atolye.asset_root().iterdir()}
assert sample['files']==files
print('PASS: 0.64 SQLite in-place upgrade, two startups, old task and DOCX/HTML/files unchanged, pending v1 approved after upgrade')
'''


def execute(source, code, *args):
    return subprocess.check_output([sys.executable, '-c', code, *map(str, args)],
                                   cwd=source / 'sunucu', text=True).strip()


if __name__ == '__main__':
    old_checkout = Path(sys.argv[1]).resolve()
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=old_checkout, text=True).strip()
    if revision != BASELINE or subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'],
                                                      cwd=old_checkout, text=True):
        raise SystemExit('A clean 0.64 source checkout at ' + BASELINE + ' is required.')
    with TemporaryDirectory(prefix='meczup-064-upgrade-') as target:
        sample = json.loads(execute(old_checkout / 'tablet', SEED, target))
        print(execute(TABLET, VERIFY, target, json.dumps(sample)))
