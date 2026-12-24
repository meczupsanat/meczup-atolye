"""S23 single decision concept + S24 series links — automatic by default.

Owner rule (3 Dec 2026): everything runs automatically; the owner is asked only
when a step is genuinely ambiguous or cannot be undone. Every automatic step
here keeps an owner-approved meaning and is reversible with one tap.

S23 — Before S5 a room chat could save a work-memory note of kind "Karar".
The owner saved those as decisions, so each one is moved automatically into a
scoped decision with the *same reach* (the single work, keyed by its id; the
title and "avoid" phrases are derived locally, 0 tokens). The old note is not
deleted; it is marked as moved and no longer fed to prompts, so the decision
and its scope win. Only a note whose scope cannot be derived (no work, no
room, no topic) waits for the owner. "Karar olarak kaydet" in a room chat
saves a scoped decision in one tap (``save_from_chat``); it can be edited or
revoked afterwards.

S24 — A series decision reaches a work only through the work's profile link.
An unlinked work named in an active (owner-approved) series decision — e.g.
#6 lists Eşik, Tecrit … for Ses ve Yankı — is linked automatically when the
match is unambiguous (one series, a specific title). Ambiguous matches become
a suggestion; an automatic link can be undone and is then never re-applied.
Unlinked works are listed with a warning so decisions never silently miss them.
"""
import re

import memory_layers
import project_center
import work_context
import workspace_tools as studio

LEGACY_KIND = 'Karar'
LEGACY_PROPOSER = 'Eski karar notu (otomatik taşındı)'
CHAT_PROPOSER = 'Sahip · oda sohbeti'
# Words too generic to identify a work by title alone (no automatic link).
GENERIC_TITLES = {
    'final', 'giris', 'bolum', 'beste', 'gufte', 'kayit', 'duzenleme', 'film', 'shorts', 'pilot', 'sahne',
    'video', 'sarki', 'siir', 'deneme', 'taslak', 'kapanis', 'acilis', 'fragman', 'tanitim', 'yeni eser'}
NEGATIONS = r'(?:yok|olmasin|olmayacak|olmaz|kullanilmaz|kullanilmayacak|kullanma|istemiyorum|kacinilir)'
FILLERS = {'hic', 'asla', 'kesinlikle', 'baska', 'de', 'da', 'ise', 'bu', 'su', 'o', 'her', 'kesin', 'artik'}


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='memory_legacy_reviews'").fetchone())


def _folded(text):
    return work_context.folded(text).strip()


def _phrase_in(phrase, text):
    return bool(phrase) and bool(re.search(r'(?<![a-z0-9])' + re.escape(phrase) + r'(?![a-z0-9])', text))


# ----------------------------------------------------- local derivation (0 token)

def auto_title(note):
    first = re.split(r'(?<=[.!?…])\s|\n', str(note).strip(), maxsplit=1)[0].strip()
    if not first:
        return 'Karar'
    return first if len(first) <= 80 else first[:77].rstrip() + '…'


def auto_forbids(note):
    """'fısıltı, pürüz ve tizleşme yok' -> phrases the pre-job check warns about.

    Matching runs on the folded text; the original spelling is returned when the
    folding kept the length (always for ordinary Turkish text)."""
    original = str(note)
    folded = work_context.folded(original)
    source = original if len(folded) == len(original) else folded
    # Connectives become commas of the same length so offsets stay valid.
    split = re.sub(r'\s(?:ve|veya|ya da|ile)\s', lambda m: ',' + ' ' * (len(m.group()) - 1), folded)
    found = []
    for match in re.finditer(r'([^.!?;:\n]{1,90}?)\s+' + NEGATIONS + r'\b', split):
        for part in re.finditer(r'[^,]+', match.group(1)):
            base = match.start(1) + part.start()
            words = [(w.group(), base + w.start(), base + w.end()) for w in re.finditer(r'[a-z0-9]+', part.group())]
            words = [w for w in words if w[0] not in FILLERS]
            if not words:
                continue
            # A compound head ("gündüz sahnesi") keeps its modifier.
            first = words[-2] if len(words) >= 2 and re.search(r's[iu]$', words[-1][0]) else words[-1]
            phrase = source[first[1]:words[-1][2]].strip()
            if len(phrase) >= 3 and phrase.casefold() not in [f.casefold() for f in found]:
                found.append(phrase)
    return found[:12]


# ------------------------------------------------------------------ S23

def _suggest(row):
    """Scope that keeps the legacy note's reach: it was visible across its work."""
    if row['work_title'] and row['work']:
        scope = {'scope_kind': 'work', 'scope_key': row['work'], 'scope_title': row['work_title'], 'topics': []}
    elif row['room'] in studio.ROOMS:
        scope = {'scope_kind': 'room', 'scope_key': row['room'], 'scope_title': row['room'], 'topics': []}
    else:
        topics = sorted(memory_layers._topics_in(row['note']))
        scope = {'scope_kind': 'channel', 'scope_key': '', 'scope_title': '', 'topics': topics}
    return {**scope, 'title': auto_title(row['note']), 'note': row['note'][:2000], 'forbids': auto_forbids(row['note'])}


def legacy_pending(db):
    """Current (not superseded) "Karar" notes that were never reviewed."""
    if not _ready(db):
        return []
    rows = db.execute(
        "SELECT m.id, m.work, m.room, m.note, m.created, w.title AS work_title FROM memory m "
        "LEFT JOIN works w ON w.id=m.work WHERE m.kind=? "
        "AND NOT EXISTS(SELECT 1 FROM memory n WHERE n.supersedes=m.id) "
        "AND NOT EXISTS(SELECT 1 FROM memory_legacy_reviews r WHERE r.memory=m.id) "
        "ORDER BY m.created, m.id", (LEGACY_KIND,)).fetchall()
    return [{'memory': r['id'], 'work': r['work'], 'work_title': r['work_title'] or '', 'room': r['room'],
             'note': r['note'], 'created': r['created'], 'suggestion': _suggest(r)} for r in rows]


def _pending_row(db, memory):
    item = next((r for r in legacy_pending(db) if r['memory'] == memory), None)
    if not item:
        raise ValueError('Bu eski karar notu bulunamadı ya da zaten sonuçlandı.')
    return item


def _move(db, item, proposal, note):
    identity = memory_layers._insert_decision(db, proposal, state='active', origin='legacy', proposer=LEGACY_PROPOSER)
    memory_layers._event(db, identity, 'approved', note + ' Kaynak not: ' + item['memory'])
    db.execute('INSERT INTO memory_legacy_reviews VALUES(?,?,?,?)',
               (item['memory'], 'moved', identity, memory_layers.stamp()))
    return identity


def migrate_legacy(db):
    """Automatic: every legacy note with a derivable scope becomes a scoped decision."""
    moved = []
    for item in legacy_pending(db):
        try:
            moved.append(_move(db, item, item['suggestion'],
                               'Sahibin "Karar" notu aynı erişimle (' + item['suggestion']['scope_kind'] +
                               ') kapsamlı karara otomatik taşındı.'))
        except ValueError:
            continue  # scope cannot be derived: the owner picks it (legacy_move)
    return moved


def mark_trial(db):
    """S31 (5 Aralık 2026): 0.86 öncesinden gelen "Karar" notları deneme verisidir; kapsamlı karara taşınmaz.

    Yükseltmede bir kez çağrılır. Notlar oda hafızasında düz not olarak kalır; S23'ün ileriye dönük kısmı
    (yeni "Karar" notları, "Karar olarak kaydet") aynen sürer."""
    if not _ready(db):
        return 0
    rows = legacy_pending(db)
    for item in rows:
        db.execute('INSERT INTO memory_legacy_reviews VALUES(?,?,?,?)',
                   (item['memory'], 'trial', '', memory_layers.stamp()))
    return len(rows)


def legacy_move(db, data):
    """Owner picks the scope for a note whose scope could not be derived."""
    if data.get('confirmed') is not True:
        raise ValueError('Eski notu karara taşımak için açık onay gerekli.')
    memory = studio.field(data, 'memory', 32)
    item = _pending_row(db, memory)
    proposal = {**item['suggestion'], **{k: data[k] for k in
                                         ('scope_kind', 'scope_key', 'topics', 'title', 'note', 'forbids')
                                         if k in data and data[k] not in (None, '')}}
    if proposal['scope_kind'] != item['suggestion']['scope_kind'] and not data.get('scope_key'):
        proposal['scope_key'] = ''  # a new scope never inherits the suggested work/room key
    identity = _move(db, item, proposal, 'Sahip eski "Karar" notunu kapsamlı karara taşıdı.')
    return memory_layers.get_decision(db, identity)


def legacy_keep(db, data):
    memory = studio.field(data, 'memory', 32)
    _pending_row(db, memory)
    db.execute('INSERT INTO memory_legacy_reviews VALUES(?,?,?,?)', (memory, 'kept', '', memory_layers.stamp()))
    return {'memory': memory, 'state': 'kept'}


def moved_notes(db):
    """{memory id: decision id} for legacy notes now carried by a scoped decision."""
    if not _ready(db):
        return {}
    return {r[0]: r[1] for r in db.execute("SELECT memory, decision FROM memory_legacy_reviews WHERE state='moved'")}


def save_from_chat(db, data):
    """'Karar olarak kaydet' in a room chat: the owner's tap is the approval.

    Scope = this work (or this room without a work); title and avoid-phrases
    are derived locally. Editable afterwards (supersede) or revocable."""
    work = studio.field(data, 'work', 32, False)
    room = studio.field(data, 'room', 32, False)
    note = studio.field(data, 'note', 2000)
    if work:
        studio.work_row(db, work)
        scope = {'scope_kind': 'work', 'scope_key': work}
    elif room in studio.ROOMS:
        scope = {'scope_kind': 'room', 'scope_key': room}
    else:
        raise ValueError('Kararın kapsamı için bir eser ya da oda seç.')
    title = studio.field(data, 'title', 140, False) or auto_title(note)
    identity = memory_layers._insert_decision(db, {**scope, 'title': title, 'note': note, 'forbids': auto_forbids(note)},
                                              state='active', origin='chat', proposer=CHAT_PROPOSER)
    memory_layers._event(db, identity, 'approved', 'Sahip oda sohbetinden tek dokunuşla kaydetti.')
    return memory_layers.get_decision(db, identity)


def save_series(db, series, note):
    """C14: sahibin sohbette söylediği seri kararı ("Kıyı serisinde müzik hep piyano olsun"); seri yoksa bu kararla açılır."""
    note = studio.field({'note': note}, 'note', 2000)
    identity = memory_layers._insert_decision(db, {'scope_kind': 'series', 'scope_key': series, 'title': auto_title(note), 'note': note,
                                                   'forbids': auto_forbids(note)}, state='active', origin='chat', proposer=CHAT_PROPOSER)
    memory_layers._event(db, identity, 'approved', 'Sahip sohbette seri için söyledi.')
    return memory_layers.get_decision(db, identity)


# ------------------------------------------------------------------ S24

def _series_decisions(db):
    if not memory_layers._ready(db):
        return []
    return [memory_layers._decision_row(r, db) for r in db.execute(
        "SELECT * FROM memory_decisions WHERE state='active' AND scope_kind='series' ORDER BY created")]


def series_names(db):
    """Seri kararı olan seriler (eser oluştururken seçilecek liste)."""
    names = []
    for d in _series_decisions(db):
        if d['scope_key'] not in names:
            names.append(d['scope_key'])
    return names


def unlinked_works(db):
    """Works that no series decision can reach (no parent, no series in the profile)."""
    keys = {_folded(d['scope_key']) for d in _series_decisions(db)}
    has_profiles = db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone()
    out = []
    for work in db.execute('SELECT id, title, kind FROM works ORDER BY created, id'):
        profile = db.execute('SELECT parent, series FROM project_profiles WHERE work=?',
                             (work['id'],)).fetchone() if has_profiles else None
        if profile and (profile['parent'] or (profile['series'] or '').strip()):
            continue
        if _folded(work['title']) in keys:
            continue  # the series' own root work already answers to its name
        out.append({'work': work['id'], 'title': work['title'], 'kind': work['kind']})
    return out


def _reviews(db):
    if not _ready(db):
        return {}
    return {(r[0], r[1]): r[2] for r in db.execute('SELECT work, series, state FROM memory_series_link_reviews')}


def _candidates(db):
    decisions = _series_decisions(db)
    if not decisions or not _ready(db):
        return []
    reviewed = _reviews(db)
    found = {}
    for work in unlinked_works(db):
        title = _folded(work['title'])
        if len(title) < 3:
            continue
        for decision in decisions:
            series = decision['scope_key']
            key = _folded(series)
            if reviewed.get((work['work'], key)) == 'declined':
                continue
            text = _folded(decision['title'] + ' ' + decision['note'])
            # The decision names the work, or the work's title names the series.
            if _phrase_in(title, text) or _phrase_in(key, title):
                entry = found.setdefault((work['work'], key), {
                    'work': work['work'], 'title': work['title'], 'series': series, 'because': []})
                entry['concept'] = False
                if decision['title'] not in entry['because']:
                    entry['because'].append(decision['title'])
    # GEL-027 §3.1 (sahip, 15 Aralık 2026): adı geçmeyen ama serinin kavramlarıyla örtüşen eser
    # kendiliğinden bağlanmaz, yalnız sorulur ("ses", "gece" gibi tek kelime yetmez).
    for work in unlinked_works(db):
        stems = _concept_stems(db, work['work'], work['title'])
        if len(stems) < CONCEPT_MIN_SHARED:
            continue
        for decision in decisions:
            series = decision['scope_key']
            key = _folded(series)
            if (work['work'], key) in found or reviewed.get((work['work'], key)) == 'declined':
                continue
            shared = stems & _stems_of(decision['title'] + ' ' + decision['note'])
            if len(shared) >= CONCEPT_MIN_SHARED:
                found[(work['work'], key)] = {'work': work['work'], 'title': work['title'], 'series': series,
                                              'because': [decision['title']], 'concept': True}
    return list(found.values())


CONCEPT_MIN_SHARED = 2


def _stems_of(text):
    return {t[:5] for t in work_context.terms(text) if not t.startswith('@') and len(t) >= 5}


def _concept_stems(db, work, title):
    """Eserin kendi sözleri: adı ve profil tercihleri (0 token)."""
    text = title or ''
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='project_profiles'").fetchone():
        row = db.execute('SELECT preferences FROM project_profiles WHERE work=?', (work,)).fetchone()
        if row:
            text += ' ' + (row['preferences'] or '')
    return _stems_of(text)


def name_series(db, work):
    """Seri kararı bu eseri adıyla, tek seriye ve kesin biçimde anıyorsa o seri (bağ henüz yazılmadan)."""
    for item in _unambiguous(_candidates(db)):
        if item['work'] == work:
            return item['series']
    return ''


def _unambiguous(candidates):
    per_work = {}
    for item in candidates:
        if item.get('concept'):
            continue  # kavram benzerliği tek başına bağ kurmaz, sorulur
        per_work.setdefault(item['work'], []).append(item)
    sure = []
    for items in per_work.values():
        title = _folded(items[0]['title'])
        if len(items) == 1 and len(title) >= 4 and title not in GENERIC_TITLES:
            sure.append(items[0])
    return sure


def series_suggestions(db):
    """Only the ambiguous matches wait for the owner; the rest are linked automatically."""
    candidates = _candidates(db)
    sure = {(c['work'], c['series']) for c in _unambiguous(candidates)}
    return [c for c in candidates if (c['work'], c['series']) not in sure]


def _write_series(db, work, series):
    row = db.execute('SELECT parent, kind, preferences FROM project_profiles WHERE work=?', (work,)).fetchone()
    project_center.profile(db, {'work': work, 'parent': (row['parent'] if row else '') or '', 'series': series,
                                'kind': row['kind'] if row else '', 'preferences': row['preferences'] if row else ''})


def _review(db, work, series, state):
    db.execute('INSERT INTO memory_series_link_reviews VALUES(?,?,?,?) ON CONFLICT(work, series) DO UPDATE '
               'SET state=excluded.state, decided=excluded.decided',
               (work, _folded(series), state, memory_layers.stamp()))


def auto_link(db):
    linked = []
    for item in _unambiguous(_candidates(db)):
        _write_series(db, item['work'], item['series'])
        _review(db, item['work'], item['series'], 'auto_linked')
        linked.append({'work': item['work'], 'title': item['title'], 'series': item['series']})
    return linked


def linked_works(db):
    """Links made here (automatic or by the owner) that are still in place: undoable."""
    if not _ready(db):
        return []
    out = []
    for r in db.execute("SELECT r.work, r.state, w.title, p.series FROM memory_series_link_reviews r "
                        "JOIN works w ON w.id=r.work JOIN project_profiles p ON p.work=r.work "
                        "WHERE r.state IN ('auto_linked','linked') ORDER BY r.decided"):
        if (r['series'] or '').strip():
            out.append({'work': r['work'], 'title': r['title'], 'series': r['series'],
                        'automatic': r['state'] == 'auto_linked'})
    import is_siniflari  # L23: kendiliğinden belirginleşen iş sınıfı da aynı listede, aynı düğmeyle kaldırılır
    return out + is_siniflari.baglar(db)


def series_overview(db):
    decisions = _series_decisions(db)
    names = []
    for d in decisions:
        if d['scope_key'] not in names:
            names.append(d['scope_key'])
    unlinked = unlinked_works(db) if decisions else []
    return {'series': names, 'suggestions': series_suggestions(db), 'unlinked': unlinked,
            'linked': linked_works(db),
            'warning': 'Seri kararları bu esere ulaşmıyor; eser profilinde seri bağı yok.' if unlinked else ''}


def _known_series(db, series):
    known = {_folded(d['scope_key']): d['scope_key'] for d in _series_decisions(db)}
    if _folded(series) not in known:
        raise ValueError('Bağ yalnız geçerli bir seri kararının serisine kurulabilir.')
    return known[_folded(series)]


def link_series(db, data):
    """Owner links an ambiguous or unlinked work; parent/kind/preferences are kept."""
    if data.get('confirmed') is not True:
        raise ValueError('Seri bağını kurmak için açık onay gerekli.')
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    series, new = studio.field(data, 'series', 120), False
    if data.get('yeni') is True:  # sohbette adıyla söylenen seri: henüz yoksa bu bağla açılır
        import karar_yeri
        known = {_folded(n): n for n in karar_yeri.seriler(db)}
        series, new = known.get(_folded(series), series), _folded(series) not in known
    else:
        series = _known_series(db, series)
    _write_series(db, work, series)
    _review(db, work, series, 'linked')
    return {'work': work, 'series': series, 'state': 'linked', 'yeni': new}


def unlink_series(db, data):
    """One-tap undo of a link made here; it is never re-applied automatically."""
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    row = db.execute('SELECT series FROM project_profiles WHERE work=?', (work,)).fetchone()
    series = (row['series'] if row else '') or ''
    if not series:
        import is_siniflari
        left = is_siniflari.cikar(db, work)
        if left:
            return {'work': work, 'series': left, 'state': 'declined'}
    if _reviews(db).get((work, _folded(series))) not in ('auto_linked', 'linked'):
        raise ValueError('Bu eserin seri bağı burada kurulmadı; eser profilinden değiştir.')
    _write_series(db, work, '')
    _review(db, work, series, 'declined')
    return {'work': work, 'series': series, 'state': 'declined'}


def decline_series(db, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    _review(db, work, studio.field(data, 'series', 120), 'declined')
    return {'work': work, 'state': 'declined'}


# ------------------------------------------------------------- automatic pass

def auto_run(db):
    """Runs on start-up, on every memory panel/strip load and after memory writes."""
    if not _ready(db) or not memory_layers._ready(db):
        return {'moved': 0, 'linked': []}
    return {'moved': len(migrate_legacy(db)), 'linked': auto_link(db)}
