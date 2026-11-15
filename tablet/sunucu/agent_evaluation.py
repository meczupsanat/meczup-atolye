"""Reusable work-scoped cases and manually assessed method comparisons."""

import json

import workspace_tools as studio
import kurgu_audio
import kurgu_media
import kurgu_subtitles
import kurgu_roughcut


def initialize(db):
    kurgu_audio.initialize(db)
    kurgu_media.initialize(db)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS agent_evaluation_cases (
            id TEXT PRIMARY KEY, work TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
            title TEXT NOT NULL, input TEXT NOT NULL, expected TEXT NOT NULL, created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_evaluation_runs (
            id TEXT PRIMARY KEY, case_id TEXT NOT NULL, method_version INTEGER NOT NULL,
            model TEXT NOT NULL, output TEXT NOT NULL, verdict TEXT NOT NULL, note TEXT NOT NULL,
            created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_evaluation_requests (
            id TEXT PRIMARY KEY, case_id TEXT NOT NULL, status TEXT NOT NULL,
            run_id TEXT, started TEXT NOT NULL, elapsed_ms INTEGER, error TEXT
        );
        CREATE INDEX IF NOT EXISTS evaluation_requests_case ON agent_evaluation_requests(case_id,started);
        CREATE INDEX IF NOT EXISTS evaluation_runs_case ON agent_evaluation_runs(case_id,created);
    """)
    db.execute("""UPDATE agent_evaluation_requests SET status='Kesildi', error=?
                  WHERE status='Çalışıyor'""",
               ('Atölye işlem sırasında kapandı. Yeni bir önizleme ile tekrar çalıştırabilirsin.',))


def create_case(db, data):
    work, room, agent = studio.scope(db, data)
    if not agent:
        raise ValueError('Değerlendirme için bir ajan seç.')
    fields = [studio.field(data, key, limit) for key, limit in (
        ('title', 120), ('input', 2500), ('expected', 1600))]
    identity = studio.identifier()
    db.execute('INSERT INTO agent_evaluation_cases VALUES (?,?,?,?,?,?,?,?)',
               (identity, work, room, agent, *fields, studio.stamp()))
    return {'id': identity}


def selection(db, data):
    identity = studio.field(data, 'case_id', 32)
    case = db.execute('SELECT * FROM agent_evaluation_cases WHERE id=?', (identity,)).fetchone()
    if not case:
        raise ValueError('Değerlendirme örneği bulunamadı.')
    work, room, agent = studio.scope(db, dict(case))
    version = data.get('method_version')
    if type(version) is not int or version < 0:
        raise ValueError('Bu ajana ait bir yöntem sürümü seç.')
    method = None
    if version:
        method = db.execute(
            'SELECT note,checks FROM company_methods WHERE work=? AND room=? AND agent=? AND version=?',
            (work, room, agent, version)).fetchone()
        if not method:
            raise ValueError('Bu ajana ait bir yöntem sürümü seç.')
    return case, version, method


def save_run(db, data):
    case, version, _ = selection(db, data)
    identity = case['id']
    model = studio.field(data, 'model', 120)
    output = studio.field(data, 'output', 4500)
    note = studio.field(data, 'note', 1500)
    verdict = data.get('verdict')
    if verdict not in ('Geçti', 'Kısmen geçti', 'Geçmedi'):
        raise ValueError('Değerlendirme sonucunu seç.')
    run = studio.identifier()
    db.execute('INSERT INTO agent_evaluation_runs VALUES (?,?,?,?,?,?,?,?)',
               (run, identity, version, model, output, verdict, note, studio.stamp()))
    return {'id': run}


def list_cases(db, work):
    cases = studio.rows(db.execute(
        'SELECT * FROM agent_evaluation_cases WHERE work=? ORDER BY created DESC LIMIT 50', (work,)))
    for case in cases:
        case['runs'] = studio.rows(db.execute(
            'SELECT * FROM agent_evaluation_runs WHERE case_id=? ORDER BY created DESC LIMIT 20', (case['id'],)))
        case['requests'] = studio.rows(db.execute(
            'SELECT status, started, error FROM agent_evaluation_requests '
            "WHERE case_id=? AND status!='Tamamlandı' ORDER BY started DESC LIMIT 5", (case['id'],)))
        for run in case['runs']:
            evidence = db.execute('SELECT report FROM agent_audio_evidence WHERE run_id=?', (run['id'],)).fetchone()
            run['audio_evidence'] = json.loads(evidence[0]) if evidence else None
            media = db.execute('SELECT report FROM agent_media_evidence WHERE run_id=?', (run['id'],)).fetchone()
            run['media_evidence'] = json.loads(media[0]) if media else None
            request = db.execute('SELECT elapsed_ms FROM agent_evaluation_requests WHERE run_id=?', (run['id'],)).fetchone()
            run['elapsed_ms'] = request['elapsed_ms'] if request else None
        case['versions'] = studio.rows(db.execute(
            'SELECT version FROM company_methods WHERE work=? AND room=? AND agent=? ORDER BY version DESC',
            (work, case['room'], case['agent'])))
    return cases


def build_prompt(case, method):
    return ('Türkçe yanıt ver. Bu bir çalışma örneği. Girdiye, aşağıdaki çalışma yöntemini '
            'uygulayarak cevap ver. Dosyaya veya dış kaynağa eriştiğini varsayma. '
            'Eksik bilgi varsa açıkça belirt.\n' + json.dumps({
                'ajan': case['agent'],
                'temel_yontem': studio.METHODS.get(case['agent'], ''),
                'secilen_yontem': dict(method) if method else None,
                'girdi': case['input'],
            }, ensure_ascii=False, indent=2))


def reserve(db, request, case):
    known = db.execute('SELECT case_id,status,run_id FROM agent_evaluation_requests WHERE id=?', (request,)).fetchone()
    if known:
        if known['case_id'] == case and known['status'] == 'Tamamlandı':
            return known['run_id']
        raise ValueError('Bu önizleme zaten kullanıldı. Yeni deneme için tekrar önizle.')
    db.execute('INSERT INTO agent_evaluation_requests VALUES (?,?,?,?,?,?,?)',
               (request, case, 'Çalışıyor', None, studio.stamp(), None, None))
    return None


def finish(db, request, case, version, model, answer, elapsed_ms):
    run = studio.identifier()
    db.execute('INSERT INTO agent_evaluation_runs VALUES (?,?,?,?,?,?,?,?)',
               (run, case, version, model, answer, 'Değerlendirme bekliyor', '', studio.stamp()))
    db.execute("UPDATE agent_evaluation_requests SET status='Tamamlandı',run_id=?,elapsed_ms=? WHERE id=?",
               (run, elapsed_ms, request))
    return run


def fail(db, request, message, elapsed_ms):
    db.execute("UPDATE agent_evaluation_requests SET status='Hata',error=?,elapsed_ms=? WHERE id=?",
               (message, elapsed_ms, request))


def grade(db, data):
    run = studio.field(data, 'run_id', 32)
    case = db.execute("""
        SELECT c.* FROM agent_evaluation_cases c
        JOIN agent_evaluation_runs r ON r.case_id=c.id WHERE r.id=?
    """, (run,)).fetchone()
    if not case:
        raise ValueError('Değerlendirme çıktısı bulunamadı.')
    studio.scope(db, dict(case))
    verdict = data.get('verdict')
    if verdict not in ('Geçti', 'Kısmen geçti', 'Geçmedi'):
        raise ValueError('Değerlendirme sonucunu seç.')
    note = studio.field(data, 'note', 1500)
    updated = db.execute("""
        UPDATE agent_evaluation_runs SET verdict=?,note=? WHERE id=? AND verdict='Değerlendirme bekliyor'
    """, (verdict, note, run)).rowcount
    if not updated:
        raise ValueError('Bu çıktı daha önce değerlendirildi.')
    return {'id': run}
