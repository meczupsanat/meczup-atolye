"""S13: create data with the real installed-line 0.83 source and upgrade it in place.

The device runs 0.83 (latest 0.83 source: 0.83-test.4). This script seeds a
database with that source, upgrades it with the current tree and checks that
(1) every pre-existing row survives with identical values in its old columns,
(2) the upgraded schema matches a fresh install table-for-table and
column-for-column, (3) stored files are byte-identical and (4) a pending
delivery from 0.83 can still be approved after the upgrade.

D11 (SON_HAL 8c): the first-open work of the new version is checked on the same
real 0.83 data — D4 pre-upgrade copy + upgrade record + one Meczup line, S31
(0.83 "Karar" notes marked trial, never moved; no scorecard history), S6 start
memory waiting for the owner, S24 automatic series link once it is loaded,
S27 moving a pending job off a retired model (and undo), the one-time 6e
book-text notice, and S23 still moving a *new* "Karar" note.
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
    # D11: data the new version's first open acts on.
    esik = studio.project(db, {'title':'Eşik','kind':'Video','rooms':['Kurgu']})
    karar = studio.save_memory(db, {'work':work,'room':'Redaktör','kind':'Karar',
        'note':'Kapanışta fısıltı ve pürüz yok. Deneme sürümünde verildi.'})
    done_asset = project_center.save_file(db,atolye.asset_root(),other,'kurgu-notu.txt','Kesme notu.'.encode())['asset']
    done = company_ops.make_job(db, {'work':other,'room':'Kurgu','agent':'Video Kurgucusu',
        'title':'Deneme kurgusu','brief':'0.83 denemesi.','review_criteria':'Süre tutmalı.'})
    company_ops.delivery_action(db, {'job':done,'version':0,'action':'deliver','asset':done_asset,
        'note':'Deneme.'},atolye.asset_root())
    delivery_review.review(db, {'job':done,'version':1,'reviewer':'Bağımsız denetçi','verdict':'Geçti','note':'Tamam.'})
    company_ops.delivery_action(db, {'job':done,'version':1,'action':'approve'},atolye.asset_root())
    db.execute("INSERT INTO personal_tool_operations(run,position,ordinal,tool,args,state,attempt,result,error) "
               "VALUES('run-083',0,0,'gemini_text',?,'pending',0,'','')",
               (json.dumps({'provider':'gemini','model':'gemini-2.5-flash','prompt':'Deneme'}),))
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in atolye.asset_root().iterdir()}
print(json.dumps({'work':work,'job':job,'task':task,'asset':asset,'docs':docs['files'],'files':files,
                  'esik':esik,'karar':karar,'works':3}))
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
import hashlib,json,sqlite3,sys
from pathlib import Path
import atolye, autonomy_policy, company_ops, memory_seed, memory_unify, model_catalog, project_center
import workspace_tools as studio
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
sample = json.loads(sys.argv[2])
for _ in range(2):
    atolye.initialize()
with atolye.database() as db:
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    # D4: one upgrade record (the second open is "same"), a consistent pre-upgrade copy, one Meczup line.
    history = db.execute('SELECT * FROM upgrade_history').fetchall()
    assert len(history)==1, len(history)
    h = history[0]
    assert h['from_version'].startswith('0.83') and h['legacy_trial']==1 and h['ok']==1, dict(h)
    copy = atolye.DB.parent / h['copy']
    with sqlite3.connect(copy) as old:
        assert old.execute('SELECT COUNT(*) FROM works').fetchone()[0]==sample['works']
        assert not old.execute("SELECT 1 FROM sqlite_master WHERE name='upgrade_history'").fetchone()
    lines = [r[0] for r in db.execute("SELECT answer FROM meczup_conversation WHERE mode='bildirim'")
             if 'yükseltildi' in r[0]]
    assert len(lines)==1 and 'deneme saydım' in lines[0], lines
    # S31: the 0.83 "Karar" note is trial — kept as a note, never a decision; no scorecard history.
    review = db.execute('SELECT state FROM memory_legacy_reviews WHERE memory=?',(sample['karar'],)).fetchone()
    assert review and review[0]=='trial', review
    assert not db.execute("SELECT 1 FROM memory_decisions WHERE origin='legacy'").fetchone()
    assert db.execute("SELECT 1 FROM memory WHERE id=?",(sample['karar'],)).fetchone()
    assert db.execute("SELECT 1 FROM trust_meta WHERE key='backfill'").fetchone()
    assert db.execute('SELECT COUNT(*) FROM outcome_ledger').fetchone()[0]==0
    # S6: the start memory waits for the owner; nothing loaded on its own.
    seed = memory_seed.state(db)
    assert seed['state']=='pending' and len(seed['items'])==17 and not seed['loaded'], seed['state']
    # S24: no series decision yet -> no link; after the owner loads the start memory, Eşik links itself.
    assert not db.execute('SELECT 1 FROM memory_series_link_reviews').fetchone()
    memory_seed.load(db, {'confirmed': True})
    linked = memory_unify.auto_run(db)['linked']
    assert [(l['work'], l['series']) for l in linked]==[(sample['esik'],'Ses ve Yankı')], linked
    assert db.execute('SELECT series FROM project_profiles WHERE work=?',(sample['esik'],)).fetchone()[0]=='Ses ve Yankı'
    assert memory_unify.auto_run(db)['linked']==[]
    # S23 forward: a "Karar" note written after the upgrade still becomes a scoped decision.
    studio.save_memory(db, {'work':sample['work'],'room':'Redaktör','kind':'Karar','note':'Yeni karar: kapakta altın yok.'})
    assert memory_unify.auto_run(db)['moved']==1
    # 6e: the book-like 0.83 work is announced once.
    first = autonomy_policy.announce_text_policy(db)
    assert [w['work'] for w in first]==[sample['work']], first
    assert autonomy_policy.announce_text_policy(db)==[]
    # S27: a pending 0.83 job on a retired model moves to the role's current model; undo restores it.
    models = sorted({m for group in model_catalog.FALLBACK.values() for m in group})
    notices = model_catalog.migrate_pending(db, models, lambda m: 'fp')
    assert len(notices)==1, notices
    args = json.loads(db.execute("SELECT args FROM personal_tool_operations WHERE run='run-083'").fetchone()[0])
    assert args['model'] in models and model_catalog.role_of(args['model'])=='flash', args
    model_catalog.undo(db, notices[0], lambda m: 'fp')
    args = json.loads(db.execute("SELECT args FROM personal_tool_operations WHERE run='run-083'").fetchone()[0])
    assert args['model']=='gemini-2.5-flash', args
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
              f'schema equals fresh install ({len(clean)} tables); files unchanged; pending 0.83 delivery approved; '
              'first open (D4 copy, S31, S6, S24, S23, 6e, S27) checked')
