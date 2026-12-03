"""S23 single decision concept + S24 series-link suggestions.

S23 — Before S5, a room chat could save a work-memory note of kind "Karar".
Those notes and the scoped decision layer (``memory_decisions``) lived side by
side. Each such note is now shown to the owner once as a suggestion: moved
into a scoped decision (the note is not deleted, it is marked as moved and no
longer fed to prompts, so the decision's scope wins) or kept as a plain note.
New "Karar olarak kaydet" actions open a scoped decision directly.

S24 — A series decision reaches a work only through the work's profile
(parent / series). When a work has no link and its title is named in an
active series decision (e.g. #6 lists Eşik, Tecrit …), the owner is asked
"Ses ve Yankı'ya bağlansın mı?". Unlinked works are listed with a warning so
series decisions never silently miss them.

Everything here is owner-confirmed; nothing is linked or moved silently.
"""
import re

import memory_layers
import project_center
import work_context
import workspace_tools as studio

LEGACY_KIND = 'Karar'
LEGACY_PROPOSER = 'Eski karar notu'


def _ready(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='memory_legacy_reviews'").fetchone())


def _folded(text):
    return work_context.folded(text).strip()


def _phrase_in(phrase, text):
    return bool(phrase) and bool(re.search(r'(?<![a-z0-9])' + re.escape(phrase) + r'(?![a-z0-9])', text))


# ------------------------------------------------------------------ S23

def _suggest(db, row):
    """Scope that keeps the legacy note's reach: it was visible across its work."""
    work = row['work_title'] and row['work']
    if work:
        scope = {'scope_kind': 'work', 'scope_key': row['work'], 'scope_title': row['work_title'], 'topics': []}
    elif row['room'] in studio.ROOMS:
        scope = {'scope_kind': 'room', 'scope_key': row['room'], 'scope_title': row['room'], 'topics': []}
    else:
        topics = sorted(memory_layers._topics_in(row['note']))
        scope = {'scope_kind': 'channel', 'scope_key': '', 'scope_title': '', 'topics': topics}
    first = re.split(r'(?<=[.!?…])\s|\n', row['note'].strip(), maxsplit=1)[0]
    title = first if len(first) <= 80 else first[:77].rstrip() + '…'
    return {**scope, 'title': title or 'Eski karar notu', 'note': row['note'][:2000], 'forbids': []}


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
             'note': r['note'], 'created': r['created'], 'suggestion': _suggest(db, r)} for r in rows]


def _pending_row(db, memory):
    item = next((r for r in legacy_pending(db) if r['memory'] == memory), None)
    if not item:
        raise ValueError('Bu eski karar notu bulunamadı ya da zaten sonuçlandı.')
    return item


def legacy_move(db, data):
    """Owner moves a legacy note into a scoped, active decision (one tap, confirmed)."""
    if data.get('confirmed') is not True:
        raise ValueError('Eski notu karara taşımak için açık onay gerekli.')
    memory = studio.field(data, 'memory', 32)
    item = _pending_row(db, memory)
    proposal = {**item['suggestion'], **{k: data[k] for k in
                                         ('scope_kind', 'scope_key', 'topics', 'title', 'note', 'forbids')
                                         if k in data and data[k] not in (None, '')}}
    if proposal['scope_kind'] != item['suggestion']['scope_kind'] and not data.get('scope_key'):
        proposal['scope_key'] = ''  # a new scope never inherits the suggested work/room key
    identity = memory_layers._insert_decision(db, proposal, state='active', origin='legacy',
                                              proposer=LEGACY_PROPOSER)
    memory_layers._event(db, identity, 'approved',
                         'Sahip eski eser hafızası "Karar" notunu kapsamlı karara taşıdı: ' + memory)
    db.execute('INSERT INTO memory_legacy_reviews VALUES(?,?,?,?)', (memory, 'moved', identity, memory_layers.stamp()))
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


# ------------------------------------------------------------------ S24

def _series_decisions(db):
    if not memory_layers._ready(db):
        return []
    return [memory_layers._decision_row(r, db) for r in db.execute(
        "SELECT * FROM memory_decisions WHERE state='active' AND scope_kind='series' ORDER BY created")]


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


def _declined(db):
    return {(r[0], r[1]) for r in db.execute("SELECT work, series FROM memory_series_link_reviews WHERE state='declined'")}


def series_suggestions(db):
    decisions = _series_decisions(db)
    if not decisions or not _ready(db):
        return []
    declined = _declined(db)
    found = {}
    for work in unlinked_works(db):
        title = _folded(work['title'])
        if len(title) < 3:
            continue
        for decision in decisions:
            series = decision['scope_key']
            key = _folded(series)
            if (work['work'], key) in declined:
                continue
            text = _folded(decision['title'] + ' ' + decision['note'])
            # The decision names the work, or the work's title names the series.
            if _phrase_in(title, text) or _phrase_in(key, title):
                entry = found.setdefault((work['work'], key), {
                    'work': work['work'], 'title': work['title'], 'series': series, 'because': []})
                if decision['title'] not in entry['because']:
                    entry['because'].append(decision['title'])
    return list(found.values())


def series_overview(db):
    decisions = _series_decisions(db)
    names = []
    for d in decisions:
        if d['scope_key'] not in names:
            names.append(d['scope_key'])
    unlinked = unlinked_works(db) if decisions else []
    return {'series': names, 'suggestions': series_suggestions(db), 'unlinked': unlinked,
            'warning': 'Seri kararları bu esere ulaşmıyor; eser profilinde seri bağı yok.' if unlinked else ''}


def link_series(db, data):
    """Owner-confirmed: set the work profile's series, keeping parent/kind/preferences."""
    if data.get('confirmed') is not True:
        raise ValueError('Seri bağını kurmak için açık onay gerekli.')
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    series = studio.field(data, 'series', 120)
    known = {_folded(d['scope_key']): d['scope_key'] for d in _series_decisions(db)}
    if _folded(series) not in known:
        raise ValueError('Bağ yalnız geçerli bir seri kararının serisine kurulabilir.')
    series = known[_folded(series)]
    row = db.execute('SELECT parent, kind, preferences FROM project_profiles WHERE work=?', (work,)).fetchone()
    project_center.profile(db, {'work': work, 'parent': (row['parent'] if row else '') or '', 'series': series,
                                'kind': row['kind'] if row else '', 'preferences': row['preferences'] if row else ''})
    db.execute('INSERT INTO memory_series_link_reviews VALUES(?,?,?,?) ON CONFLICT(work, series) DO UPDATE '
               'SET state=excluded.state, decided=excluded.decided',
               (work, _folded(series), 'linked', memory_layers.stamp()))
    return {'work': work, 'series': series, 'state': 'linked'}


def decline_series(db, data):
    work = studio.field(data, 'work', 32)
    studio.work_row(db, work)
    series = studio.field(data, 'series', 120)
    db.execute('INSERT INTO memory_series_link_reviews VALUES(?,?,?,?) ON CONFLICT(work, series) DO UPDATE '
               'SET state=excluded.state, decided=excluded.decided',
               (work, _folded(series), 'declined', memory_layers.stamp()))
    return {'work': work, 'series': series, 'state': 'declined'}
