"""0.86-test.2 → güncel: tabletteki sürümün **kendi koduyla** yazılan veri bu sürümle yerinde açılır.

Aynı ad iki ayrı kod taşıdı (D7) ve tabletteki paketin hangisi olduğu kesin değil; ikisi de sınanır.
Tohum: sahne planı, yerleşmiş ve bekleyen klip, bekleyen Flow isteği, eşleşmeyen klip, onay bekleyen iş, karar ve
sohbet. Denetlenen: (1) eski satırlar aynı değerle duruyor (dokunulmamış varsayılanlar dışında), (2) şema temiz kurulumla aynı (C10'un üç
sütunu ve tablosu dahil), (3) dosyalar bayt bayt aynı, (4) iş sürüyor: ikinci klip yerine oturuyor, kişi tarifi
bekleyen isteme giriyor, onay bekleyen iş onaylanıyor; ikinci açılış hiçbir şeyi ikilemiyor.
"""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from migrate_083 import FRESH, TABLET, execute, rows_preserved, schema, snapshot

BASELINES = {
    '1f2f6e93b788cf5cc7c43dbde178b6d2bb8994f7': '0.86-test.2 (10 Aralık, ilk kod)',
    'bce5ef41e760725965b9099ca7e75fff4c283c6e': '0.86-test.2 (main)',
}

# Koddan gelen, sahibin dokunmadığı varsayılanlar: yalnız eski varsayılanla aynıysa yenilenir (L11, L21).
# Sahibin değiştirdiği ayarın durduğu VERIFY'da ayrıca sınanır.
VARSAYILAN = {
    'acceptance_meta': 'açılış sayacı',
    'character_agenda_feeds': 'gömülü gündem kaynakları',
    'character_room_research': 'odaların eski tarama sözleri',
    'tasari_radar_state': 'radarın eski tarama sözleri',
}

SEED = '''
import hashlib,json,sys
from pathlib import Path
import atolye, cinecode_studio, company_ops, delivery_review, flow_requests, project_center, workspace_tools as studio
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
atolye.initialize()
clip = Path(sys.argv[2]).read_bytes()
root = atolye.asset_root()
FLOW = ("FLOW → Sahne 1 · 4 sn · yatay · ses: yok · istem: Nuri walks along the harbour at dawn\\n"
        "FLOW → Sahne 2 · 4 sn · yatay · ses: martı · istem: Nuri opens the workshop door\\n"
        "FLOW → Sahne 3 · 6 sn · yatay · ses: yok · istem: Empty table, morning light")
with atolye.database() as db:
    work = studio.project(db, {'title':'Liman tanıtımı','kind':'Video','rooms':['Kurgu','Redaktör']})
    other = studio.project(db, {'title':'Kahve yazıları','kind':'Diğer','rooms':['Redaktör']})
    reqs = flow_requests.from_stage(db, root, work, 'a'*32, FLOW)
    assert len(reqs)==3, reqs
    placed = project_center.save_file(db, root, work, 'sahne-1.mp4', clip)['asset']
    out = flow_requests.attach(db, root, reqs[0]['id'], placed, force=True)
    assert out['placed'], out
    loose = project_center.save_file(db, root, work, 'belirsiz.mp4', clip + b'\\0\\0\\0\\x08free')['asset']
    db.execute("INSERT OR REPLACE INTO flow_unmatched(asset,work,candidates,created) VALUES(?,?,?,?)",
               (loose, work, json.dumps([reqs[1]['id'],reqs[2]['id']]), studio.stamp()))
    asset = project_center.save_file(db, root, other, 'teslim.txt', 'Kahve üzerine kısa yazı — ğüşıöç.'.encode())['asset']
    job = company_ops.make_job(db, {'work':other,'room':'Redaktör','agent':'Editör','title':'Kahve yazısı',
        'brief':'Kısa yazı.','review_criteria':'Kısa olmalı.'})
    company_ops.delivery_action(db, {'job':job,'version':0,'action':'deliver','asset':asset,'note':'Onay bekliyor.'}, root)
    delivery_review.review(db, {'job':job,'version':1,'reviewer':'Bağımsız denetçi','verdict':'Geçti','note':'Tamam.'})
    note = studio.save_memory(db, {'work':other,'room':'Redaktör','kind':'Karar','note':'Kısa cümle.'})
    task = atolye.new_task(db,'Eski görev','Üretim geçmişi','demo',work=other,assigned_role='Redaktör')
    db.execute("UPDATE character_room_research SET queries='benim sözüm' WHERE room='Kurgu'")
    db.execute("INSERT INTO character_agenda_feeds(id,name,url,domain,enabled,created) VALUES('benim','Benim','https://ornek.test/rss','genel_gundem',1,?)",
               (studio.stamp(),))
    board = db.execute('SELECT id FROM cinecode_storyboards WHERE work=?',(work,)).fetchone()[0]
    scenes = cinecode_studio.get_storyboard(db, work, board)['scenes']
files = {item.name:hashlib.sha256(item.read_bytes()).hexdigest() for item in root.iterdir() if item.is_file()}
print(json.dumps({'work':work,'other':other,'job':job,'asset':asset,'placed':placed,'loose':loose,'board':board,
                  'reqs':[r['id'] for r in reqs],'scenes':len(scenes),'files':files}))
'''

VERIFY = '''
import hashlib,json,sys
from pathlib import Path
import atolye, cinecode_studio, company_ops, flow_requests, sahne_kisi
atolye.DB = Path(sys.argv[1]) / 'atolye.sqlite3'
s = json.loads(sys.argv[2])
root = atolye.asset_root()
with atolye.database() as db:
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    history = db.execute('SELECT * FROM upgrade_history').fetchall()
    assert len(history)==1 and history[0]['from_version']=='0.86-test.2' and history[0]['ok']==1, [dict(h) for h in history]
    assert history[0]['legacy_trial']==0, '0.86 verisi deneme sayılmaz'
    assert db.execute("SELECT queries FROM character_room_research WHERE room='Kurgu'").fetchone()[0]=='benim sözüm'
    assert db.execute("SELECT 1 FROM character_agenda_feeds WHERE id='benim' AND enabled=1").fetchone()
    rows = [db.execute('SELECT * FROM flow_requests WHERE id=?',(r,)).fetchone() for r in s['reqs']]
    assert [r['state'] for r in rows]==['yerlesti','bekliyor','bekliyor'], [r['state'] for r in rows]
    assert [(r['kisi'],r['kare'],r['ornek']) for r in rows]==[('[]','','[]')]*3
    assert [u['asset'] for u in flow_requests.unmatched(db, s['work'])]==[s['loose']]
    board = cinecode_studio.get_storyboard(db, s['work'], s['board'])
    assert len(board['scenes'])==s['scenes'] and board['scenes'][0]['asset']==s['placed'], board['scenes']
    # C10: eski sürümde açılan istekler de aynı kişinin tarifini alır.
    sahne_kisi.kaydet(db, s['work'], 'KARAKTER → Nuri · görünüş: a man in his sixties, grey beard, navy wool coat')
    sahne_kisi.tazele(db, s['work'])
    assert len(sahne_kisi.kisiler(db, s['work']))==1
    prompts = [flow_requests.item(flow_requests._row(db, r))['prompt'] for r in s['reqs']]
    assert 'navy wool coat' in prompts[1] and 'navy wool coat' not in prompts[2], prompts
    # Bekleyen klip yeni sürümde de sahnesine oturur.
    out = flow_requests.attach(db, root, s['reqs'][1], s['loose'], force=True)
    assert out['placed'], out
    board = cinecode_studio.get_storyboard(db, s['work'], s['board'])
    assert board['scenes'][1]['asset']==s['loose'] and board['scenes'][0]['asset']==s['placed'], board['scenes']
    assert flow_requests.unmatched(db, s['work'])==[]
    spec = cinecode_studio.storyboard_player_spec(db, root, s['work'], s['board'])
    assert len(spec['scenes'])==s['scenes'], spec
    company_ops.delivery_action(db,{'job':s['job'],'version':1,'action':'approve'},root)
    job = company_ops.overview(db,{'work':s['other'],'job':s['job']})['jobs'][0]
    assert job['state']=='Onaylandı' and job['versions'][0]['asset']==s['asset'], job
for name, digest in s['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest, name
print('ok')
'''


def clip(path):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=navy:s=320x180:d=4:r=12',
                    '-pix_fmt', 'yuv420p', str(path)], check=True)


if __name__ == '__main__':
    old = Path(sys.argv[1]).resolve()
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=old, text=True).strip()
    if revision not in BASELINES or subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=no'],
                                                            cwd=old, text=True):
        raise SystemExit('Temiz bir 0.86-test.2 kaynağı gerekli: ' + ', '.join(BASELINES))
    with TemporaryDirectory(prefix='meczup-086-') as target, TemporaryDirectory(prefix='meczup-fresh-') as fresh:
        film = Path(fresh) / 'klip.mp4'
        clip(film)
        sample = json.loads(execute(old / 'tablet', SEED, target, film))
        db_path = Path(target) / 'atolye.sqlite3'
        before = snapshot(db_path)
        seeded = sum(1 for _, rows in before.values() if rows)
        assert 'kisi' not in schema(db_path)['flow_requests'], 'eski veri eski şemada olmalı'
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
              f'({len(clean)} tablo); sahne planı, klip, Flow isteği ve onay bekleyen iş sürdü')
