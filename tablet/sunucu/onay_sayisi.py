"""L7 (K3): tek iş, tek onay, tek sayı.

Meczup zincirinin her aşaması bir ekip işi açar. Zincir sürerken ya da son onayı beklerken o ekip işinin
kendi onayı ayrı bir karar değildir: zincirin onayı onu da kapatır (``decide_owner_package``). Bu yüzden
zincire bağlı ekip işi Bugün'de, telefonda ve sayaçta ayrıca sayılmaz.

Üst çubuk, Bugün ve telefon aynı sayıyı buradan alır: Bugün'ün "Onay bekliyor" kartları + sahibin elini
bekleyen oda kartları (Flow, Suno, miksaj). Piyasa özeti bilgi kartıdır, onay sayılmaz; duran iş "durdu"
olarak ayrıca söylenir.
"""

ACTIVE_CHAIN = ('awaiting_owner_approval', 'awaiting_owner', 'running')


def chain_bound(job_column):
    """SQL koşulu: bu ekip işi sürmekte olan ya da onay bekleyen bir Meczup zincirinin aşaması."""
    states = ','.join(f"'{s}'" for s in ACTIVE_CHAIN)
    return (f"EXISTS (SELECT 1 FROM autonomous_goal_steps chain_step JOIN hierarchy_chains chain_row "
            f"ON chain_row.goal=chain_step.goal WHERE chain_step.job={job_column} AND chain_row.state IN ({states}))")


def ready(db):
    return all(db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (name,)).fetchone()
               for name in ('autonomous_goal_steps', 'hierarchy_chains'))


def room_cards(db, brief=None):
    """Sahibin elini bekleyen oda kartları (Bugün özetindeki Flow/Suno/miksaj kartları)."""
    if brief is not None:
        flow = brief.get('flow') or {}
        suno = brief.get('suno') or []
        music = brief.get('music') or []
    else:
        try:
            import flow_requests
            import flow_sound
            flow = flow_requests.brief(db)
            flow.update(flow_sound.brief(db))
        except Exception:
            flow = {}
        try:
            import suno_music
            suno = suno_music.brief(db)
        except Exception:
            suno = []
        try:
            import music_room
            music = music_room.brief(db)
        except Exception:
            music = []
    return (len(flow.get('requests') or []) + len(flow.get('unmatched') or []) + len(flow.get('sound') or [])
            + (1 if flow.get('offer') else 0) + (1 if flow.get('brake') else 0) + len(suno) + len(music))


def total(items, cards):
    """Bugün kartlarından (``today_queue`` öğeleri) ve oda kartlarından tek onay sayısı."""
    return sum(1 for item in items if item.get('lane') == 'approval') + int(cards or 0)
