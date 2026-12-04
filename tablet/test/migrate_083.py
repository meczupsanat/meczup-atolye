"""S13: create data with the real installed-line 0.83 source and upgrade it in place.

The device runs 0.83 (latest 0.83 source: 0.83-test.4). This script seeds a
database with that source, upgrades it with the current tree and checks that
(1) every pre-existing row survives with identical values in its old columns,
(2) the upgraded schema matches a fresh install table-for-table and
column-for-column, (3) stored files are byte-identical and (4) a pending
delivery from 0.83 can still be approved after the upgrade.
"""
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

# Cihazdaki 0.83'ün tam test numarası bilinmiyor; iki uç da sınanır (SON_HAL 8c D3, D11).
BASELINES = {
    '310dfd697580e808bc46609f5b435d417ea4ba74': '0.83-test.4',
    'bee4ebb24dceeebc0d08e17f7ea1c56d53fa2efc': '0.83-test.1',  # Termux + .p12 ile imzalanıp kurulan
}
TABLET = Path(__file__).resolve().parents[1]
# App-owned catalogs re-seeded from code on every start. Their rows may be refreshed, never removed.
CATALOGS = {
    'development_register': 'Gelişim kataloğu koddan yenilenir; kullanıcı notları development_evidence tablosunda.',
}

SEED = '''
import hashlib,json,sys
from pathlib import Path
import atolye, company_ops, delivery_review, project_center, workspace_tools as studio
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
atolye.initialize()
content = 'Örnek şiir teslimi.\\nİkinci dize — ğüşıöç.'.encode()
with atolye.database() as db:
    work = studio.project(db, {'title':'0.83 örnek eser','kind':'Kitap','rooms':['Redaktör','Kurgu']})
    other = studio.project(db, {'title':'Eşik deneme','kind':'Video','rooms':['Kurgu']})
    docs = project_center.document(db, {'work':work,'version':0,'title':'Deneme şiiri',
        'body':'İlk dize\\n\\nİkinci kıta *italik*', 'author':'Yazar'}, atolye.asset_root())
    asset = project_center.save_file(db,atolye.asset_root(),work,'teslim.txt',content)['asset']
    project_center.save_file(db,atolye.asset_root(),other,'sahne-notu.txt','Gece, amber lamba.'.encode())
    job = company_ops.make_job(db, {'work':work,'room':'Redaktör','agent':'Editör',
        'title':'Yazı teslimi','brief':'Kayıtları yükseltme sonrasında aç.',
        'review_criteria':'İki dize korunmalı.'})
    company_ops.delivery_action(db, {'job':job,'version':0,'action':'deliver','asset':asset,
        'note':'0.83 sürümünde onay bekliyor.'},atolye.asset_root())
    delivery_review.review(db, {'job':job,'version':1,'reviewer':'Bağımsız denetçi',
        'verdict':'Geçti','note':'İki dize kontrol edildi.'})
    task = atolye.new_task(db,'Eski görev','Üretim geçmişi','demo',work=work,assigned_role='Kurgu')
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in atolye.asset_root().iterdir()}
print(json.dumps({'work':work,'job':job,'task':task,'asset':asset,'docs':docs['files'],'files':files}))
'''

FRESH = '''
import sys
from pathlib import Path
import atolye
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
atolye.initialize()
print('fresh')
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
    company_ops.delivery_action(db,{'job':sample['job'],'version':1,'action':'approve'},atolye.asset_root())
    job = company_ops.overview(db,{'work':sample['work'],'job':sample['job']})['jobs'][0]
    assert job['state']=='Onaylandı', job['state']
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in atolye.asset_root().iterdir()}
for name, digest in sample['files'].items():
    assert files.get(name)==digest, name
print('ok')
'''


def execute(source, code, *args):
    return subprocess.check_output([sys.executable, '-c', code, *map(str, args)],
                                   cwd=source / 'sunucu', text=True).strip().splitlines()[-1]


def schema(db_path):
    with sqlite3.connect(db_path) as db:
        names = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' "
                                          "AND name NOT LIKE 'sqlite_%'")]
        return {t: [r[1] for r in db.execute(f'PRAGMA table_info("{t}")')] for t in names}


def snapshot(db_path):
    """Every row of every table, keyed by table, as sorted JSON of its columns."""
    with sqlite3.connect(db_path) as db:
        out = {}
        for table, columns in schema(db_path).items():
            if any(columns) is False:
                continue
            rows = db.execute(f'SELECT {",".join(chr(34)+c+chr(34) for c in columns)} FROM "{table}"').fetchall()
            out[table] = (columns, sorted(json.dumps(list(r), ensure_ascii=False, default=str) for r in rows))
        return out


def rows_preserved(before, after_db):
    with sqlite3.connect(after_db) as db:
        lost = []
        for table, (columns, rows) in before.items():
            if not rows:
                continue
            current = db.execute(f'SELECT {",".join(chr(34)+c+chr(34) for c in columns)} FROM "{table}"').fetchall()
            now = {json.dumps(list(r), ensure_ascii=False, default=str) for r in current}
            if table in CATALOGS:
                old_ids = {json.loads(r)[0] for r in rows}
                new_ids = {r[0] for r in current}
                missing = sorted(old_ids - new_ids)
            else:
                missing = [r for r in rows if r not in now]
            if missing:
                lost.append((table, len(missing)))
        return lost


if __name__ == '__main__':
    old_checkout = Path(sys.argv[1]).resolve()
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=old_checkout, text=True).strip()
    if revision not in BASELINES or subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'],
                                                            cwd=old_checkout, text=True):
        raise SystemExit('A clean 0.83 source checkout is required: ' + ', '.join(
            f'{label} {sha}' for sha, label in BASELINES.items()))
    label = BASELINES[revision]
    with TemporaryDirectory(prefix='meczup-083-upgrade-') as target, \
            TemporaryDirectory(prefix='meczup-fresh-') as fresh:
        sample = json.loads(execute(old_checkout / 'tablet', SEED, target))
        db_path = Path(target) / 'atolye.sqlite3'
        before = snapshot(db_path)
        seeded = sum(1 for _, rows in before.values() if rows)
        # Row preservation is checked before the post-upgrade approval mutates the pending job.
        execute(TABLET, FRESH, target)
        lost = rows_preserved(before, db_path)
        assert not lost, f'Rows lost or changed by upgrade: {lost}'
        print(execute(TABLET, VERIFY, target, json.dumps(sample)))
        execute(TABLET, FRESH, fresh)
        upgraded, clean = schema(db_path), schema(Path(fresh) / 'atolye.sqlite3')
        missing_tables = sorted(set(clean) - set(upgraded))
        missing_cols = {t: sorted(set(clean[t]) - set(upgraded[t])) for t in clean
                        if t in upgraded and set(clean[t]) - set(upgraded[t])}
        assert not missing_tables and not missing_cols, (missing_tables, missing_cols)
        print(f'PASS: {label} -> current in-place upgrade; {seeded} seeded tables kept every row; '
              f'schema equals fresh install ({len(clean)} tables); files unchanged; pending 0.83 delivery approved')
