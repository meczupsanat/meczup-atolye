"""L7 (K9): ajana verilen iş ajan kartında görünür.

Ajan kartı eskiden yalnız eski görev listesini (``tasks``) okuyordu; sohbetten ya da Meczup zincirinden
verilen iş ise ekip işi (``company_jobs``) olarak yürüyor. Kart bu listeyi okur: iş, durumu ve sonucun
döndüğü sohbet (işe dokununca o sohbet açılır).
"""
import sqlite3

ACTIVE_JOB = ('Açık', 'Çalışıyor', 'Düzeltme istendi', 'Onay bekliyor')
CHAIN_LABEL = {'awaiting_owner_approval': 'Onay bekliyor', 'awaiting_owner': 'Onay bekliyor',
               'running': 'Çalışıyor', 'product': 'Üretimde'}


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def listing(db, limit=200):
    """Ajanların ekip işleri, en yenisi önce: {id, agent, room, work, title, state, active, created, chat}."""
    if not _has(db, 'company_jobs'):
        return []
    chained = _has(db, 'autonomous_goal_steps') and _has(db, 'hierarchy_chains')
    sql = ("SELECT j.id,j.agent,j.room,j.work,j.title,j.state,j.created"
           + (",c.run,c.state AS chain_state FROM company_jobs j "
              "LEFT JOIN autonomous_goal_steps s ON s.job=j.id LEFT JOIN hierarchy_chains c ON c.goal=s.goal "
              if chained else ",NULL AS run,NULL AS chain_state FROM company_jobs j ")
           + "WHERE j.agent!='' ORDER BY j.created DESC LIMIT ?")
    try:
        rows = db.execute(sql, (limit,)).fetchall()
    except sqlite3.Error:
        return []
    import chain_keeper
    stopped = _has(db, 'personal_runs')
    out = []
    for row in rows:
        chain_state = row['chain_state'] or ''
        duran = chain_state == 'running' and stopped and db.execute("SELECT 1 FROM personal_runs WHERE id=? AND state='blocked'", (row['run'],)).fetchone()
        if chain_state in CHAIN_LABEL:
            state, active = 'Durdu' if duran else CHAIN_LABEL[chain_state], True  # ADR-068: duran iş "Çalışıyor" görünmez
        elif chain_state in ('approved',):
            state, active = 'Onaylandı', False
        else:
            state, active = row['state'], row['state'] in ACTIVE_JOB
        chat = chain_keeper.conversation_of(db, row['run']) if row['run'] else ''
        out.append({'id': row['id'], 'agent': row['agent'], 'room': row['room'], 'work': row['work'],
                    'title': row['title'], 'state': state, 'active': active, 'created': row['created'],
                    'run': row['run'] or '', 'chat': chat if chat and chat != 'meczup' else ''})
    return out
