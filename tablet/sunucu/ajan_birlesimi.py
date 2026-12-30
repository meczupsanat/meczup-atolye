"""ADR-030, madde 6 · Ajan birleştirme (36 → 30): eski kaydın yeni sahibine taşınması (0 token).

Kim kime katıldı ``workspace_tools.BIRLESEN`` tablosundadır. Veritabanı başına bir kez çalışır; işaret veritabanının içinde
durduğu için yedekten dönülen eski kayıt da açılınca taşınır. İşler, dersler, defter, dosyalar, sohbetler, öğrenilenler ve
sürmekte olan işin planı yeni sahibine geçer; geçmişte yazılmış cümleler ("Gündem Editörü'ne iletildi") olduğu gibi durur.

Hiçbir kayıt silinmez. Yeni sahibinde aynı anahtarla bir satır zaten varsa: ajanın yöntem sürümleri tarih sırasına dizilir,
aynı adlı beceri ayrı adla yanında durur, tek satırlık durum (ör. öğrenme kademesi) ``ajan_tasinan`` tablosunda saklanır.
"""
import json
import os

import workspace_tools as studio

# Aynı ajan adı başka sütunda: (tablo, ajan sütunu, oda sütunu)
_BASKA = (('defter', 'bas', ''), ('specialist_suggestions', 'suggested_agent', 'suggested_room'),
          ('tasks', 'assigned_role', ''), ('task_steps', 'role', ''), ('hierarchy_chains', 'entry_target', ''))
# İçinde ajan geçen ve ileride yeniden okunan kayıtlar (özetle mühürlü olanlar burada değildir; onlar geçmiştir).
_JSON = (('personal_runs', 'contract'), ('personal_tool_operations', 'args'), ('company_workflows', 'stages'), ('tasks', 'roles'),
         ('meczup_plan_waits', 'payload'), ('orchestra_lifecycle', 'payload'), ('studio_jobs', 'payload'))
_BECERI = ('agent_skill_versions', 'agent_skill_bindings', 'agent_skill_scopes', 'agent_skill_events', 'agent_skill_proposals')


def _tables(db):
    return {r[0]: [c[1] for c in db.execute(f'PRAGMA table_info("{r[0]}")')] for r in
            db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'kasa_fts%'")}


def _keys(db, table):
    """Tablonun ajan geçen tekil anahtarları."""
    out = []
    for index in db.execute(f'PRAGMA index_list("{table}")').fetchall():
        names = [r[2] for r in db.execute(f'PRAGMA index_info("{index[1]}")')]
        if index[2] and 'agent' in names:
            out.append(names)
    return out


def _sakla(db, table, old, row):
    db.execute('INSERT INTO ajan_tasinan VALUES(?,?,?,?,?)',
               (studio.identifier(), table, old, json.dumps(dict(row), ensure_ascii=False), studio.stamp()))


def _cevir(value, inside=False):
    """Kayıtlı plandaki ajan adları ve taşınan ajanın odası. Aşama sayısı ve sırası değişmez."""
    if isinstance(value, list):
        return [studio.BIRLESEN[v][2] if inside and isinstance(v, str) and v in studio.BIRLESEN else _cevir(v, inside) for v in value]
    if not isinstance(value, dict):
        return value
    out = {k: _cevir(v, k in ('agents', 'intra_agents', 'roles')) for k, v in value.items()}
    for key in ('agent', 'target_agent', 'assigned_role'):
        old = studio.BIRLESEN.get(value.get(key)) if isinstance(value.get(key), str) else None
        if old:
            out[key] = old[2]
            for room in ('room', 'target_room'):
                if value.get(room) == old[0]:
                    out[room] = old[1]
    stages = out.get('stages')
    if isinstance(stages, list) and stages != value.get('stages'):
        for stage in stages:  # beklenen odanın adı da değişti; sıra (``waits_positions``) aynı
            spots = stage.get('waits_positions') if isinstance(stage, dict) else None
            if spots and stage.get('waits_for'):
                stage['waits_for'] = [stages[p]['room'] for p in spots if type(p) is int and 0 <= p < len(stages)]
    if isinstance(out.get('_learning'), dict) and isinstance(value.get('_stage_meta'), dict):
        if out['_learning'].get('room') == value['_stage_meta'].get('room'):
            out['_learning']['room'] = out['_stage_meta'].get('room')
    return out


def _yontemler(db, old, room, to_room, to):
    """İki ajanın yöntem sürümleri tek sırada (tarihle); sürüme bağlı kayıtlar da yeni numarayı alır."""
    for (work,) in db.execute('SELECT DISTINCT work FROM company_methods WHERE room=? AND agent=?', (room, old)).fetchall():
        rows = [dict(r) for r in db.execute('SELECT * FROM company_methods WHERE work=? AND (room=? AND agent=? OR room=? AND agent=?)',
                                            (work, room, old, to_room, to))]
        if not any(r['agent'] == to for r in rows):
            continue
        # Yürürlükteki yöntem en büyük numaradır: yeni sahibinin kendi yöntemi yürürlükte kalır.
        rows.sort(key=lambda r: (r['agent'] == to, r['created'], r['version']))
        for number, r in enumerate(rows, 1):
            db.execute('UPDATE agent_evaluation_runs SET method_version=? WHERE method_version=? AND case_id IN '
                       '(SELECT id FROM agent_evaluation_cases WHERE work=? AND room=? AND agent=?)', (-number, r['version'], work, r['room'], r['agent']))
        db.execute('UPDATE agent_evaluation_runs SET method_version=-method_version WHERE method_version<0')
        db.execute('DELETE FROM company_methods WHERE work=? AND (room=? AND agent=? OR room=? AND agent=?)',
                   (work, room, old, to_room, to))
        for number, r in enumerate(rows, 1):
            db.execute('INSERT INTO company_methods VALUES(?,?,?,?,?,?,?)',
                       (work, to_room, to, number, r['note'], r['checks'], r['created']))


def _beceriler(db, old, room, to_room, to):
    """Yeni sahibinde aynı adlı başka beceri varsa taşınan, yanına ayrı adla geçer."""
    for work, skill in db.execute('SELECT DISTINCT work,skill FROM agent_skill_versions WHERE room=? AND agent=?', (room, old)).fetchall():
        if not db.execute('SELECT 1 FROM agent_skill_versions WHERE work=? AND room=? AND agent=? AND skill=?',
                          (work, to_room, to, skill)).fetchone():
            continue
        number = 2
        while db.execute('SELECT 1 FROM agent_skill_versions WHERE work=? AND skill=?', (work, f'{skill}-{number}')).fetchone():
            number += 1
        for table in _BECERI:
            db.execute(f'UPDATE {table} SET skill=? WHERE work=? AND room=? AND agent=? AND skill=?',
                       (f'{skill}-{number}', work, room, old, skill))
        db.execute('UPDATE skill_growth_candidates SET skill_id=? WHERE work=? AND room=? AND agent=? AND skill_id=?',
                   (f'{skill}-{number}', work, room, old, skill))


def _defter(db, room, agent):
    """İki defter bir oldu: aynı ders bir kez durur, tersi söylenmişse son söz geçerlidir (ADR-032, 3)."""
    import defterler
    kept = []
    for r in defterler._satirlar(db, "kimin='ajan' AND room=? AND agent=?", room, agent):  # yeniden eskiye
        if any(k['kapsam'] == r['kapsam'] and (k['work'] == r['work'] or r['kapsam'] != 'eser')
               and (defterler.ayni(k['ders'], r['ders']) or defterler.ters(k['ders'], r['ders'])) for k in kept):
            db.execute("UPDATE defter SET durum='kalkti',updated=? WHERE id=?", (studio.stamp(), r['id']))
        else:
            kept.append(r)


def _klasor(root, old, room, to_room, to):
    """Ajanın klasörü: içindekiler yeni sahibinin klasörüne geçer (var olanın üstüne yazılmaz), boşalan klasör kalkar."""
    import room_files
    for base in (room_files.pool_folder(root) / 'Odalar', root.parent / 'Odalar'):
        source, target = (base / room_files.ROOM_NAMES[r] / a for r, a in ((room, old), (to_room, to)))
        if not source.is_dir() or source.is_symlink():
            continue
        for path in sorted(source.rglob('*'), key=lambda p: -len(p.parts)):
            try:
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()  # yalnız boşsa
                elif path.is_symlink() or path.name in ('DEFTER.md', 'DURUM.md', 'YONTEM.md') and path.parent == source:
                    path.unlink()  # bağlantı ve özet: ikisi de açılışta kayıttan yeniden kurulur
                else:
                    place = target / path.relative_to(source)
                    if place.exists():
                        place = place.with_name(f'{old} - {place.name}')
                    if not place.exists():
                        place.parent.mkdir(parents=True, exist_ok=True)
                        os.replace(path, place)
            except OSError:
                continue
        try:
            source.rmdir()
        except OSError:
            pass


def tasi(db, root=None):
    """Döner: {eski ajan: taşınan satır sayısı}."""
    db.execute('''CREATE TABLE IF NOT EXISTS ajan_tasinan(id TEXT PRIMARY KEY, tablo TEXT NOT NULL, eski TEXT NOT NULL,
                  satir TEXT NOT NULL, created TEXT NOT NULL)''')
    if db.execute("SELECT 1 FROM ajan_tasinan WHERE tablo='bitti'").fetchone():
        return {}
    tables, moved = _tables(db), {}
    for old, (room, to_room, to) in studio.BIRLESEN.items():
        count, works = 0, set()
        if 'company_methods' in tables:
            _yontemler(db, old, room, to_room, to)
        if 'agent_skill_versions' in tables:
            _beceriler(db, old, room, to_room, to)
        for table, columns in tables.items():
            if 'agent' not in columns or not db.execute(f'SELECT 1 FROM "{table}" WHERE agent=? LIMIT 1', (old,)).fetchone():
                continue
            if 'work' in columns and 'room' in columns:
                works |= {r[0] for r in db.execute(f'SELECT DISTINCT work FROM "{table}" WHERE agent=? AND room=?', (old, room)) if r[0]}
            for key in _keys(db, table):  # yeni sahibinde aynı satır varsa bu satır saklanır
                same = ' AND '.join(f't."{c}"=s."{c}"' for c in key if c not in ('agent', 'room'))
                clash = db.execute(f'SELECT s.rowid AS _satir,s.* FROM "{table}" s WHERE s.agent=? AND EXISTS(SELECT 1 FROM "{table}" t WHERE t.agent=?'
                                   + (' AND t.room=?' if 'room' in key else '') + (f' AND {same}' if same else '') + ')',
                                   (old, to, *((to_room,) if 'room' in key else ()))).fetchall()
                for row in clash:
                    _sakla(db, table, old, row)
                    db.execute(f'DELETE FROM "{table}" WHERE rowid=?', (row['_satir'],))
            if 'room' in columns and room != to_room:
                count += db.execute(f'UPDATE "{table}" SET room=?,agent=? WHERE agent=? AND room=?', (to_room, to, old, room)).rowcount
            count += db.execute(f'UPDATE "{table}" SET agent=? WHERE agent=?', (to, old)).rowcount
        for table, column, place in _BASKA:
            if column in tables.get(table, ()):
                if place and room != to_room:
                    db.execute(f'UPDATE {table} SET {place}=? WHERE {column}=? AND {place}=?', (to_room, old, room))
                count += db.execute(f'UPDATE {table} SET {column}=? WHERE {column}=?', (to, old)).rowcount
        tail = f':{room}:{old}'
        for table, columns in tables.items():
            for column in {'conversation', 'anchor'} & set(columns):  # sonuç, işin verildiği sohbete döner
                count += db.execute(f'UPDATE "{table}" SET {column}=substr({column},1,length({column})-?)||? WHERE {column} LIKE ? '
                                    f'AND substr({column},-?)=?', (len(tail), f':{to_room}:{to}', 'room:%', len(tail), tail)).rowcount
        if room != to_room:  # ajan başka odaya geçti: eser o odaya da açılır, yoksa işi yarım kalır
            for work in works:
                row = db.execute('SELECT rooms FROM works WHERE id=?', (work,)).fetchone()
                rooms = json.loads(row[0]) if row else [to_room]  # eser silinmişse açılacak yer yok
                if to_room not in rooms:
                    db.execute('UPDATE works SET rooms=? WHERE id=?', (json.dumps([*rooms, to_room]), work))
        if count:
            moved[old] = count
            if 'defter' in tables:
                _defter(db, to_room, to)
        if root is not None:
            _klasor(root, old, room, to_room, to)
    marks = [m for name in studio.BIRLESEN for m in {name, json.dumps(name)[1:-1]}]
    for table, column in _JSON:
        if column not in tables.get(table, ()):
            continue
        for row in db.execute(f'SELECT rowid,{column} FROM {table} WHERE ' + ' OR '.join([f'instr({column},?)'] * len(marks)), marks).fetchall():
            try:
                before = json.loads(row[1])
            except (TypeError, ValueError):
                continue
            after = _cevir(before, table == 'tasks')
            if after != before:
                db.execute(f'UPDATE {table} SET {column}=? WHERE rowid=?', (json.dumps(after, ensure_ascii='\\u' in row[1]), row[0]))
    db.execute("INSERT INTO ajan_tasinan VALUES(?,'bitti','',?,?)", (studio.identifier(), json.dumps(moved, ensure_ascii=False), studio.stamp()))
    return moved

