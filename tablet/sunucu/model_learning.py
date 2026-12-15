"""M2c (sahip, 5 Aralık 2026): odalar çalıştıkça öğrenir, yapay zekâ ihtiyacı zamanla azalır.

"Ajanlar çalıştıkça gelişmeyecek mi? Yapay zekâ modelleriyle yapılan işlerden de öğrenmeli ve yapay
zekâ ihtiyacını zamanla sürekli azaltmalı."

Öğrenme = hafıza + kural + araç; model eğitimi değil. Meczup zincirindeki her model adımı (oda × ajan ×
iş türü) başına kaydedilir: hangi model, hangi basamak, sonucu (onaylandı / düzeltildi). Sonuç sahibin
son paket kararından ve odanın denetiminden gelir; 0 token.

İniş basamakları (her anahtar için ayrı):
  0 — olağan model (Meczup'un ya da oda kuralının seçtiği).
  1 — daha küçük model: Pro ile yapılan oda işi ücretsiz modele (Hydrogen; yoksa Flash) iner.
  2 — yerel kalıp (0 token): yalnız yerel karşılığı olan iş türleri. Şimdilik oda denetimi → kural
      denetimi (oda "geçti" deyip sahip de onaylamışsa denetimin modele ihtiyacı yok).
  Kod aracı: mekanik ve tekrarlı işin (altyazı, başlık/açıklama, özet, bütçe sınıflaması) inecek
  yerel basamağı yoksa "Sonraki tur" kutusuna tek satırlık kod aracı önerisi yazılır; kodlama sahibin
  onayıyla sonraki turda.

Kurallar: iniş kendiliğinden uygulanır (İ1), Bugün'de tek satır + "Geri al"; Geri al eski basamağa döner
ve aynı iniş 10 onay daha birikmeden önerilmez. İnilen basamakta son 4 teslimin 2'si düzeltilirse bir
basamak kendiliğinden geri çıkılır (tek satır). Yaratıcı iş türleri yalnız 1. basamağa iner (yaratıcı
yargı modelde kalır); Meczup'un kendi işleri (plan, son paket okuması) bu tabloya hiç girmez.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

DESCEND_AFTER = 5        # aynı basamakta en az bu kadar sonuçlanmış adım, sonuncuların hepsi onaylı
DESCEND_RATE = 0.9       # basamaktaki onay oranı en az
STEP_BACK_WINDOW = 4     # inilen basamakta son 4 sonuçtan…
STEP_BACK_CORRECTED = 2  # …en az 2'si düzeltildiyse bir basamak geri
CODE_AFTER = 8           # mekanik işte kod aracı önerisi için düzeltmesiz onay sayısı
UNDO_HOLD = 10           # Geri al'dan sonra aynı iniş için gereken ek onay
TR = timezone(timedelta(hours=3))  # Türkiye saati (yaz saati yok)

REVIEW = 'denetim'
# (anahtar, etiket, mekanik mi, desen) — sıra önemli: ilk eşleşen kazanır; talimat metninde aranır.
KINDS = (
    ('altyazi', 'altyazı', True, r'altyazi|\bsrt\b|transkript|dokum'),
    ('baslik', 'başlık ve açıklama', True, r'baslik|aciklama|etiket|hashtag|\bseo\b|kunye'),
    ('ozet', 'özet', True, r'ozet|kisalt'),
    ('ceviri', 'çeviri', False, r'cevir|ceviri|dublaj'),
    ('kapak', 'kapak ve görsel', False, r'kapak|gorsel|kucuk resim|sahne plan'),
    ('paylasim', 'paylaşım metni', False, r'paylasim|gonderi|\bpost\b|tweet|reels|yayin takvim'),
    ('muzik', 'müzik', False, r'muzik|beste|aranj|vokal|suno|sarki|gufte'),
    ('arastirma', 'araştırma', False, r'arastir|trend|gundem|firsat|yarisma'),
    ('bolum', 'bölüm üretimi', False, r'bolum'),
)
LOCAL = {REVIEW}  # 2. basamağı (yerel kalıp) olan iş türleri
_FOLD = str.maketrans('çğıöşüÇĞİÖŞÜâîû', 'cgiosucgiosuaiu')


def _fold(text):
    return str(text or '').translate(_FOLD).casefold()


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS learning_calls(
          id TEXT PRIMARY KEY, created TEXT NOT NULL, run TEXT NOT NULL, position INTEGER NOT NULL,
          ordinal INTEGER NOT NULL, work TEXT NOT NULL, room TEXT NOT NULL, agent TEXT NOT NULL,
          kind TEXT NOT NULL, step TEXT NOT NULL, model TEXT NOT NULL, tier TEXT NOT NULL,
          level INTEGER NOT NULL, outcome TEXT NOT NULL, decided TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS learning_calls_key ON learning_calls(room, agent, kind, level, decided);
        CREATE INDEX IF NOT EXISTS learning_calls_run ON learning_calls(run, position, outcome);
        CREATE TABLE IF NOT EXISTS learning_levels(
          room TEXT NOT NULL, agent TEXT NOT NULL, kind TEXT NOT NULL, level INTEGER NOT NULL,
          previous INTEGER NOT NULL, hold_until INTEGER NOT NULL, code_proposed INTEGER NOT NULL,
          changed TEXT NOT NULL, PRIMARY KEY(room, agent, kind));
        CREATE TABLE IF NOT EXISTS learning_notices(
          id TEXT PRIMARY KEY, room TEXT NOT NULL, agent TEXT NOT NULL, kind TEXT NOT NULL,
          change TEXT NOT NULL, from_level INTEGER NOT NULL, to_level INTEGER NOT NULL,
          text TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL);
    """)


# ------------------------------------------------------------------ iş türü ve basamak

def kind_of(room, goal_text, *, review=False):
    """(anahtar, etiket, mekanik) — 0 token. Oda denetimi kendi türüdür."""
    if review:
        return REVIEW, 'denetim', True
    low = _fold(goal_text)
    for key, label, mechanical, pattern in KINDS:
        if re.search(pattern, low):
            return key, label, mechanical
    if room == 'ledger':
        return 'butce', 'bütçe sınıflaması', True
    return 'genel', 'oda işi', False


def _label(kind):
    if kind == REVIEW:
        return 'denetim'
    return next((label for key, label, _, _ in KINDS if key == kind),
                {'butce': 'bütçe sınıflaması'}.get(kind, 'oda işi'))


def _mechanical(kind):
    if kind in (REVIEW, 'butce'):
        return True
    return next((m for key, _, m, _ in KINDS if key == kind), False)


def level(db, room, agent, kind):
    if not _has(db, 'learning_levels'):
        return 0
    row = db.execute('SELECT level FROM learning_levels WHERE room=? AND agent=? AND kind=?',
                     (room, agent, kind)).fetchone()
    return int(row[0]) if row else 0


def stage_plan(db, stage, goal_text, agents, tier):
    """Aşamanın öğrenme kararı (0 token): her ajan için tür/basamak, küçük modele/yerel şablona inilecek mi;
    oda denetimi yerel mi. ``tier``: Meczup/oda kuralının seçtiği kademe (strong/standard/cheap/manual/…)."""
    room = stage.get('room', '')
    key, label, mechanical = kind_of(room, goal_text)
    manual = tier == 'manual'
    is_mech_agent = mechanical and key != REVIEW
    out = {'agents': {}, 'review_local': (not manual) and level(db, room, '', REVIEW) >= 2}
    for agent in agents:
        lvl = level(db, room, agent, key)
        out['agents'][agent] = {
            'kind': key, 'label': label, 'mechanical': mechanical, 'level': lvl,
            'smaller': (not manual) and is_mech_agent and lvl == 1 and tier in ('strong', 'standard'),
            'local_template': (not manual) and is_mech_agent and lvl >= 2,
        }
    return out


# ------------------------------------------------------------------ kayıt

def _insert(db, *, run, position, ordinal, work, room, agent, kind, step, model, tier, lvl, outcome='pending'):
    db.execute('INSERT OR IGNORE INTO learning_calls VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), studio.stamp(), run, int(position), int(ordinal), work, room, agent, kind,
                step, model, tier, int(lvl), outcome, studio.stamp() if outcome != 'pending' else ''))


def note_call(db, *, run, position, ordinal, args, result):
    """Zincirdeki bir model adımı bitti (personal_runtime). Denetimse kararı da işlenir."""
    info = args.get('_learning')
    if not isinstance(info, dict) or not _has(db, 'learning_calls'):
        return
    meta = args.get('_stage_meta') or {}
    room = meta.get('room') or info.get('room') or ''
    work = run['work']
    run_id = run['id']
    if args.get('_room_review'):
        verdict = ((result or {}).get('room_review') or {}).get('verdict', '')
        _insert(db, run=run_id, position=position, ordinal=ordinal, work=work, room=room, agent='', kind=REVIEW,
                step='review', model=str(args.get('model') or ''), tier=str(info.get('tier') or ''),
                lvl=int(info.get('level') or 0), outcome='corrected' if verdict == 'DUZELT' else 'pending')
        if verdict == 'DUZELT':
            # Denetim sorun buldu: aynı aşamanın önceki ajan teslimleri düzeltildi sayılır.
            db.execute("UPDATE learning_calls SET outcome='corrected',decided=? WHERE run=? AND position=? "
                       "AND ordinal<? AND outcome='pending' AND kind!=?", (studio.stamp(), run_id, position, ordinal, REVIEW))
            evaluate(db, _keys(db, run_id, position))
        return
    if args.get('_room_question'):
        return  # odalar arası soru öğrenme konusu değil (aşama başına tek hak)
    agent = (args.get('_agent_step') or {}).get('agent') or meta.get('agent') or ''
    step = (args.get('_agent_step') or {}).get('role') or 'solo'
    _insert(db, run=run_id, position=position, ordinal=ordinal, work=work, room=room, agent=agent,
            kind=str(info.get('kind') or 'genel'), step=step, model=str(args.get('model') or ''),
            tier=str(info.get('tier') or ''), lvl=int(info.get('level') or 0))
    if info.get('review_local'):
        # Oda denetimi bu aşamada modelsiz (2. basamak): kural denetimi. Sonucu sahibin kararından.
        _insert(db, run=run_id, position=position, ordinal=ordinal + 1000, work=work, room=room, agent='',
                kind=REVIEW, step='review', model='', tier='local', lvl=2)


def note_local_stage(db, *, run, position, ordinal, args, info):
    """Öğrenilmiş yerel şablon / 0-token yerel araç aşamasını deftere işler (4 işte 2 düzeltmede geri çıkabilsin)."""
    if not isinstance(info, dict) or not _has(db, 'learning_calls'):
        return
    meta = args.get('_stage_meta') or {}
    room = meta.get('room') or info.get('room') or ''
    kind = str(info.get('kind') or '')
    if not room or not kind or not _mechanical(kind) or kind == REVIEW:
        return
    agents = list(info.get('agents') or []) or [meta.get('agent') or '']
    count = len(agents)
    for k, ag in enumerate(agents):
        if not ag:
            continue
        role = 'solo' if count == 1 else ('draft' if k == 0 else 'critique')
        _insert(db, run=run['id'], position=position, ordinal=ordinal + k, work=run['work'], room=room,
                agent=ag, kind=kind, step=role, model='', tier='local', lvl=max(2, level(db, room, ag, kind)))


def _keys(db, run_id, position=None):
    sql = 'SELECT DISTINCT room,agent,kind FROM learning_calls WHERE run=?'
    params = [run_id]
    if position is not None:
        sql += ' AND position=?'
        params.append(position)
    return [tuple(r) for r in db.execute(sql, params)]


def owner_decided(db, run_id, *, approved, corrected=(), superseded=()):
    """Sahibin son paket kararı: onay → bekleyen adımlar onaylandı; düzeltme → o aşama düzeltildi,
    yeniden koşacak bağlı aşamaların eski adımları sayılmaz."""
    if not _has(db, 'learning_calls'):
        return []
    now = studio.stamp()
    if approved:
        db.execute("UPDATE learning_calls SET outcome='approved',decided=? WHERE run=? AND outcome='pending'",
                   (now, run_id))
    else:
        for pos in corrected:
            db.execute("UPDATE learning_calls SET outcome='corrected',decided=? WHERE run=? AND position=? "
                       "AND outcome='pending'", (now, run_id, int(pos)))
        for pos in superseded:
            db.execute("UPDATE learning_calls SET outcome='superseded',decided=? WHERE run=? AND position=? "
                       "AND outcome='pending'", (now, run_id, int(pos)))
    return evaluate(db, _keys(db, run_id))


# ------------------------------------------------------------------ değerlendirme

def _outcomes(db, room, agent, kind, lvl=None):
    sql = ("SELECT outcome,tier FROM learning_calls WHERE room=? AND agent=? AND kind=? "
           "AND outcome IN ('approved','corrected')")
    params = [room, agent, kind]
    if lvl is not None:
        sql += ' AND level=?'
        params.append(lvl)
    return [dict(r) for r in db.execute(sql + ' ORDER BY decided DESC, rowid DESC', params)]


def _state(db, room, agent, kind):
    row = db.execute('SELECT * FROM learning_levels WHERE room=? AND agent=? AND kind=?', (room, agent, kind)).fetchone()
    if row:
        return dict(row)
    return {'room': room, 'agent': agent, 'kind': kind, 'level': 0, 'previous': 0, 'hold_until': 0,
            'code_proposed': 0, 'changed': ''}


def _save(db, s):
    db.execute('INSERT INTO learning_levels VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(room,agent,kind) DO UPDATE SET '
               'level=excluded.level,previous=excluded.previous,hold_until=excluded.hold_until,'
               'code_proposed=excluded.code_proposed,changed=excluded.changed',
               (s['room'], s['agent'], s['kind'], s['level'], s['previous'], s['hold_until'],
                s['code_proposed'], studio.stamp()))


def _next_level(kind, current, recent):
    """Bir alt basamak; yoksa None. Yaratıcı işler asla inmez."""
    if kind in LOCAL:
        return 2 if current < 2 else None
    if not _mechanical(kind):
        return None
    if current == 0:
        first5 = recent[:DESCEND_AFTER]
        if len(first5) >= DESCEND_AFTER and any(r['tier'] in ('strong', 'standard') for r in first5):
            return 1
        if len(recent) >= CODE_AFTER and all(r['outcome'] == 'approved' for r in recent[:CODE_AFTER]) \
                and all(r['tier'] == 'cheap' for r in first5):
            return 2
        return None
    if current == 1:
        if len(recent) >= CODE_AFTER and all(r['outcome'] == 'approved' for r in recent[:CODE_AFTER]):
            return 2
        return None
    return None


def _who(room, agent, kind):
    import room_files
    parts = [room_files.ROOM_NAMES.get(room, room)]
    if agent:
        parts.append(agent)
    if kind != REVIEW:
        parts.append(_label(kind))
    return ' · '.join(parts) + (' denetimi' if kind == REVIEW else '')


def _how(kind, lvl):
    if lvl == 0:
        return 'odanın modeliyle' if kind == REVIEW else 'olağan modelle'
    if lvl == 1:
        return 'Flash-Lite ile'
    return 'modelsiz, kural denetimiyle (0 token)' if kind == REVIEW else 'modelsiz yerel şablonla (0 token)'


def _notice(db, s, change, from_level, to_level, text):
    db.execute('INSERT INTO learning_notices VALUES(?,?,?,?,?,?,?,?,?,?)',
               (studio.identifier(), s['room'], s['agent'], s['kind'], change, from_level, to_level, text,
                'open', studio.stamp()))


def evaluate(db, keys):
    """Anahtarların basamağını gözden geçirir: iniş, geri çıkış ya da kod aracı önerisi. Döner: yazılan satırlar."""
    out = []
    for room, agent, kind in dict.fromkeys(keys):
        s = _state(db, room, agent, kind)
        cur = int(s['level'])
        at_level = _outcomes(db, room, agent, kind, cur)
        who = _who(room, agent, kind)
        if cur > 0:
            window = at_level[:STEP_BACK_WINDOW]
            bad = sum(1 for r in window if r['outcome'] == 'corrected')
            if bad >= STEP_BACK_CORRECTED:
                back = 0 if kind in LOCAL else max(0, cur - 1)
                text = (f"Geri döndüm: {who} işinde son {len(window)} teslimin {bad}'si düzeltildi; "
                        f"yeniden {_how(kind, back)} yapılıyor.")
                s.update(level=back, previous=max(0, back - 1),
                         hold_until=sum(1 for r in _outcomes(db, room, agent, kind) if r['outcome'] == 'approved') + UNDO_HOLD)
                _save(db, s)
                _notice(db, s, 'up', cur, back, text)
                out.append(text)
                continue
        if len(at_level) < DESCEND_AFTER:
            continue
        recent = at_level[:DESCEND_AFTER]
        rate = sum(1 for r in at_level if r['outcome'] == 'approved') / len(at_level)
        approved_total = sum(1 for r in _outcomes(db, room, agent, kind) if r['outcome'] == 'approved')
        clean = all(r['outcome'] == 'approved' for r in recent) and rate >= DESCEND_RATE
        if not clean:
            continue
        nxt = _next_level(kind, cur, at_level)
        if nxt is not None and approved_total >= int(s['hold_until']):
            if kind == REVIEW:
                text = (f"Öğrendim: {who} son {DESCEND_AFTER} işte hep \"geçti\" dedi, sen de onayladın; "
                        f"artık {_how(kind, nxt)} yapılıyor.")
            elif nxt == 2:
                text = (f"Öğrendim: {who} işinde son {CODE_AFTER} teslim düzeltmesiz onaylandı; "
                        f"artık {_how(kind, nxt)} yapılıyor.")
                if not s['code_proposed']:
                    s['code_proposed'] = 1
            else:
                text = (f"Öğrendim: {who} işinde son {DESCEND_AFTER} teslim düzeltmesiz onaylandı; "
                        f"artık {_how(kind, nxt)} yapılıyor.")
            s.update(previous=cur, level=nxt)
            _save(db, s)
            _notice(db, s, 'down', cur, nxt, text)
            out.append(text)
            continue
        if nxt is None and _mechanical(kind) and kind not in LOCAL and not s['code_proposed'] and cur == 0:
            good = sum(1 for r in at_level[:CODE_AFTER] if r['outcome'] == 'approved')
            if good >= CODE_AFTER:
                import scope_brake
                idea = (f"Sonraki tur önerisi: {who} işi tekrarlı ve mekanik, son {CODE_AFTER} teslim düzeltmesiz "
                        "onaylandı; bunu yapan bir kod aracı yazılırsa bu işte model çağrısı gerekmez")
                scope_brake.capture(db, idea, source='Öğrenme · ' + who, room=room)
                s['code_proposed'] = 1
                _save(db, s)
                text = f"{who} işi için kod aracı önerisi Sonraki tur kutusuna yazıldı (son {CODE_AFTER} teslim düzeltmesiz)."
                _notice(db, s, 'code', cur, cur, text)
                out.append(text)
    return out


# ------------------------------------------------------------------ Bugün

def notices(db, limit=3):
    if not _has(db, 'learning_notices'):
        return []
    return [{'kind': 'learning', 'id': r['id'], 'text': r['text'], 'undo': r['change'] == 'down'}
            for r in db.execute("SELECT * FROM learning_notices WHERE state='open' ORDER BY created DESC LIMIT ?",
                                (limit,))]


def owns(db, identity):
    return _has(db, 'learning_notices') and bool(
        db.execute('SELECT 1 FROM learning_notices WHERE id=?', (identity,)).fetchone())


def decide(db, identity, action):
    """Bugün satırı: 'seen' kapatır; 'undo' inişi geri alır (yalnız iniş satırında)."""
    row = db.execute('SELECT * FROM learning_notices WHERE id=?', (identity,)).fetchone()
    if not row:
        raise ValueError('Bu öğrenme satırı bulunamadı.')
    if action == 'undo':
        if row['change'] != 'down' or row['state'] != 'open':
            raise ValueError('Bu satır geri alınamaz.')
        s = _state(db, row['room'], row['agent'], row['kind'])
        approved = sum(1 for r in _outcomes(db, row['room'], row['agent'], row['kind']) if r['outcome'] == 'approved')
        s.update(level=row['from_level'], previous=row['from_level'], hold_until=approved + UNDO_HOLD)
        _save(db, s)
        db.execute("UPDATE learning_notices SET state='undone' WHERE id=?", (identity,))
        return {'ok': True, 'undone': True,
                'text': f"Geri alındı: {_who(row['room'], row['agent'], row['kind'])} yine {_how(row['kind'], row['from_level'])} yapılıyor."}
    db.execute("UPDATE learning_notices SET state='seen' WHERE id=? AND state='open'", (identity,))
    return {'ok': True}


def _week_start(now):
    local = now.astimezone(TR)
    start = (local - timedelta(days=local.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(timezone.utc)


def weekly(db, now=None):
    """Bu hafta / geçen hafta model çağrısı (Türkiye saatiyle Pazartesi başlar) ve modelsiz yapılan adımlar."""
    now = now or datetime.now(timezone.utc)
    this = _week_start(now)
    last = this - timedelta(days=7)
    out = {'this': 0, 'last': 0, 'local': 0}
    if _has(db, 'model_usage'):
        sql = ("SELECT COUNT(*) FROM model_usage WHERE created>=? AND created<? "
               "AND state NOT IN ('Bütçe bekliyor','cancelled')")
        out['this'] = db.execute(sql, (this.isoformat(), now.isoformat())).fetchone()[0]
        out['last'] = db.execute(sql, (last.isoformat(), this.isoformat())).fetchone()[0]
    if _has(db, 'learning_calls'):
        out['local'] = db.execute("SELECT COUNT(*) FROM learning_calls WHERE model='' AND created>=?",
                                  (this.isoformat(),)).fetchone()[0]
    return out


def weekly_line(db, now=None):
    w = weekly(db, now)
    if not (w['this'] or w['last'] or w['local']):
        return ''
    line = f"Bu hafta model çağrısı {w['this']} (geçen hafta {w['last']})"
    if w['local']:
        line += f" · {w['local']} adım modelsiz yapıldı"
    return line + '.'


def overview(db):
    """Yönetim/karne için: anahtar başına basamak, adım sayısı, onay oranı (iç anahtar yok)."""
    if not _has(db, 'learning_calls'):
        return []
    rows = []
    for r in db.execute("""SELECT room,agent,kind,COUNT(*) AS n,
            SUM(outcome='approved') AS ok, SUM(outcome='corrected') AS bad, SUM(model='') AS local
            FROM learning_calls GROUP BY room,agent,kind ORDER BY n DESC LIMIT 40"""):
        decided = (r['ok'] or 0) + (r['bad'] or 0)
        lvl = level(db, r['room'], r['agent'], r['kind'])
        rows.append({'iş': _who(r['room'], r['agent'], r['kind']), 'adım': r['n'],
                     'onay_oranı': round((r['ok'] or 0) / decided, 2) if decided else None,
                     'modelsiz': r['local'] or 0, 'nasıl': _how(r['kind'], lvl)})
    return rows


def planner_summary(db):
    """Meczup planlayıcısı için aktif öğrenilmiş basamaklar (0 token)."""
    if not _has(db, 'learning_levels'):
        return []
    import room_files
    rows = []
    for r in db.execute('SELECT room,agent,kind,level FROM learning_levels WHERE level>0 ORDER BY changed DESC LIMIT 30'):
        rows.append({
            'oda': room_files.ROOM_NAMES.get(r['room'], r['room']),
            'oda_anahtarı': r['room'],
            'ajan': r['agent'] or 'oda denetimi',
            'iş': _label(r['kind']),
            'basamak': int(r['level']),
            'durum': _how(r['kind'], int(r['level'])),
        })
    return rows


def status_summary(db, now=None):
    """M10 Gelişim ekranı için öğrenme özeti (insan Türkçesi; iç anahtar ve model kimliği yok)."""
    items = []
    seen = set()
    if _has(db, 'learning_calls'):
        for r in db.execute("""SELECT room,agent,kind,COUNT(*) AS n,
                SUM(outcome='approved') AS ok, SUM(outcome='corrected') AS bad, SUM(model='') AS local
                FROM learning_calls GROUP BY room,agent,kind ORDER BY n DESC LIMIT 40"""):
            key = (r['room'], r['agent'], r['kind'])
            seen.add(key)
            decided = (r['ok'] or 0) + (r['bad'] or 0)
            lvl = level(db, r['room'], r['agent'], r['kind'])
            items.append({
                'label': _who(r['room'], r['agent'], r['kind']),
                'how': _how(r['kind'], lvl),
                'level': lvl,
                'calls': int(r['n'] or 0),
                'approval_pct': round((r['ok'] or 0) * 100 / decided) if decided else None,
                'local_calls': int(r['local'] or 0),
            })
    if _has(db, 'learning_levels'):
        for r in db.execute('SELECT room,agent,kind,level FROM learning_levels WHERE level>0 ORDER BY changed DESC LIMIT 30'):
            key = (r['room'], r['agent'], r['kind'])
            if key in seen:
                continue
            lvl = int(r['level'])
            items.append({
                'label': _who(r['room'], r['agent'], r['kind']),
                'how': _how(r['kind'], lvl),
                'level': lvl,
                'calls': 0,
                'approval_pct': None,
                'local_calls': 0,
            })
    recent_notices = []
    if _has(db, 'learning_notices'):
        for r in db.execute("SELECT text,change,state FROM learning_notices WHERE state IN ('open','seen') ORDER BY created DESC LIMIT 10"):
            kind_label = {'down': 'İndi', 'up': 'Geri çıktı', 'code': 'Kod önerisi'}.get(r['change'], 'Bilgi')
            recent_notices.append({'label': kind_label, 'text': r['text']})
    return {
        'weekly_line': weekly_line(db, now) or 'Bu hafta henüz kayıtlı model çağrısı yok.',
        'items': items,
        'notices': recent_notices,
    }


