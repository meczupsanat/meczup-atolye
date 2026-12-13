"""Yol haritası 20: aynı olay tek kartta.

Bugün listesinde aynı olayın birden çok satırı olabiliyor: ekip işi ve o işi yürüten ajan görevi,
aynı işin yeniden denemeleri, aynı eserde aynı başlıkla gelen bilgi satırları. Bunlar tek kartta
toplanır; kartın altında "aynı olay" satırları kalır, hiçbiri silinmez.

İki karar bekleyen satır hiçbir zaman birleşmez: her biri ayrı bir karar ister.
"""
import re

LANE_ORDER = {'approval': 0, 'blocked': 1, 'next': 2, 'running': 3}
KIND_ORDER = {'team': 0, 'hierarchy': 1, 'publication': 2, 'production': 3, 'agent': 4}


def _norm(text):
    return re.sub(r'\s+', ' ', re.sub(r'[^\w\s]', ' ', str(text or '').casefold())).strip()


def _links(db, task_ids):
    if not task_ids or not db.execute("SELECT 1 FROM sqlite_master WHERE name='company_task_links'").fetchone():
        return {}, {}
    marks = ','.join('?' * len(task_ids))
    jobs = {}
    for row in db.execute(f'SELECT task, job FROM company_task_links WHERE task IN ({marks})', task_ids):
        jobs.setdefault(row[0], []).append(row[1])
    parents = {row[0]: row[1] for row in db.execute(f'SELECT id, parent FROM tasks WHERE id IN ({marks})', task_ids)
               if row[1]}
    return jobs, parents


def group(db, items):
    """Aynı olaya ait satırları tek kartta toplar; sıra korunur (kart ilk satırın yerinde kalır)."""
    if len(items) < 2:
        return items
    task_ids = [i['id'] for i in items if i.get('kind') == 'agent']
    jobs, parents = _links(db, task_ids)
    team_ids = {i['id'] for i in items if i.get('kind') == 'team'}
    keys = []
    for item in items:
        k = []
        if item.get('kind') == 'team':
            k.append(('job', item['id']))
        elif item.get('kind') == 'agent':
            k += [('job', job) for job in jobs.get(item['id'], []) if job in team_ids]
            if item['id'] in parents:
                k.append(('parent', parents[item['id']]))
        title = _norm(item.get('title'))
        if title and item.get('lane') != 'approval':
            k.append(('title', item.get('work') or '', title, item.get('lane')))
        keys.append(k)
    # Birleşik kümeler (aynı anahtarı paylaşan satırlar aynı olay).
    parent = list(range(len(items)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    seen = {}
    for index, item_keys in enumerate(keys):
        for key in item_keys:
            if key in seen:
                a, b = find(seen[key]), find(index)
                if a == b:
                    continue
                # İki karar satırı birleşmez.
                approvals = [g for g in (a, b) if any(items[m].get('lane') == 'approval'
                                                      for m in range(len(items)) if find(m) == g)]
                if len(approvals) == 2:
                    continue
                parent[max(a, b)] = min(a, b)
            else:
                seen[key] = index
    clusters = {}
    for index in range(len(items)):
        clusters.setdefault(find(index), []).append(index)
    out = []
    for index, item in enumerate(items):
        members = clusters.get(find(index))
        if members is None or members[0] != index:
            continue
        if len(members) == 1:
            out.append(item)
            continue
        rows = [items[m] for m in members]
        lead = min(rows, key=lambda r: (LANE_ORDER.get(r.get('lane'), 9), KIND_ORDER.get(r.get('kind'), 5)))
        card = dict(lead)
        card['lane'] = min((r.get('lane') for r in rows), key=lambda lane: LANE_ORDER.get(lane, 9))
        blocked = next((r for r in rows if r.get('lane') == 'blocked' and r is not lead and r.get('detail')), None)
        if blocked and lead.get('lane') != 'blocked':
            card['detail'] = blocked['detail']
        card['also'] = [{'kind': r.get('kind'), 'id': r.get('id'), 'title': r.get('title'),
                         'status': r.get('status'), 'lane': r.get('lane')} for r in rows if r is not lead]
        out.append(card)
    return out
