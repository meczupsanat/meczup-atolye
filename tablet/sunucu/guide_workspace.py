"""Personal Meczup context over the existing Atölye; not commercial onboarding.

No questionnaire, generated rooms, new agent, external model, or automatic imports.
Only the owner can confirm preferences; all work/history remains in existing tables.
Legacy GEL-005 draft tables are intentionally left untouched for safe migrations.
"""
import hashlib
import json
import re

import workspace_tools as studio


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS meczup_personal_versions (
          version INTEGER PRIMARY KEY,
          mission TEXT NOT NULL, principles TEXT NOT NULL,
          priorities TEXT NOT NULL, boundaries TEXT NOT NULL,
          created TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS meczup_personal_events (
          request_id TEXT PRIMARY KEY, digest TEXT NOT NULL,
          version INTEGER NOT NULL, created TEXT NOT NULL
        );
    """)


def current(db):
    row = db.execute("""SELECT * FROM meczup_personal_versions
                     ORDER BY version DESC LIMIT 1""").fetchone()
    if not row:
        return {"version": 0, "mission": "", "principles": "",
                "priorities": "", "boundaries": "", "created": None}
    return dict(row)


def _rows(db, query, params=()):
    return [dict(row) for row in db.execute(query, params)]


def listing(db):
    """Owner-only local inventory. No facts imported from ChatGPT or GitHub."""
    profile = current(db)
    works = studio.list_works(db)
    # Short previews; complete records remain in existing Eser/Hafıza/Görev screens.
    memory = _rows(db, """SELECT id,work,room,agent,kind,note,created
        FROM memory WHERE kind IN ('Karar','Yöntem','Ajan notu','Açık soru')
        AND NOT EXISTS(SELECT 1 FROM memory newer WHERE newer.supersedes=memory.id)
        ORDER BY created DESC,id DESC LIMIT 24""")
    for record in memory:
        record["note"] = record["note"][:220]
    jobs = _rows(db, """SELECT id,work,room,agent,title,state
        FROM company_jobs ORDER BY created DESC,id DESC LIMIT 24""")
    pending = _rows(db, """SELECT id,work,title,state,mode
        FROM tasks WHERE state NOT IN ('Onaylandı','İptal edildi','Tamamlandı')
        ORDER BY created DESC,id DESC LIMIT 24""")
    summary = {
        "work_count": len(works),
        "record_count": db.execute("SELECT COUNT(*) FROM memory").fetchone()[0],
        "job_count": db.execute("SELECT COUNT(*) FROM company_jobs").fetchone()[0],
        "task_count": db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
        # Yol haritası 9: onaylı kararlar ayrı tabloda; "0 hafıza kaydı" yanında 17 karar çelişki gibi görünüyordu.
        "decision_count": (db.execute("SELECT COUNT(*) FROM memory_decisions WHERE state='active'").fetchone()[0]
                           if db.execute("SELECT 1 FROM sqlite_master WHERE name='memory_decisions'").fetchone() else 0)
    }
    return {"current": profile, "works": works, "memories": memory,
            "jobs": jobs, "pending_tasks": pending, "summary": summary,
            "provenance": "Yalnız Atölye'nin yerel eser, hafıza ve görev kayıtları; ChatGPT sohbetleri otomatik aktarılmaz.",
            "policy": "Meczup seni yeniden tanıtmaz; mevcut işlerini gösterir. Yalnız senin onayladığın kişisel ilkeleri kaydeder. Hiçbir oda eklemez, silmez veya yeniden düzenlemez."}


def save_profile(db, data):
    if data.get("confirmed") is not True:
        raise ValueError("Kişisel ilkeleri kaydetmek için açık onay gerekli.")
    request = studio.field(data, "request_id", 32)
    if not re.fullmatch(r"[a-f0-9]{32}", request):
        raise ValueError("Tekil kayıt kimliği geçersiz.")
    version = data.get("base_version")
    if type(version) is not int or version < 0:
        raise ValueError("Kişisel profil sürümünü kontrol et.")
    values = {key: studio.field(data, key, limit, False) for key, limit in (
        ("mission", 1200), ("principles", 1600),
        ("priorities", 1200), ("boundaries", 1200))}
    digest = hashlib.sha256(json.dumps([version, values],
        ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    previous = db.execute("SELECT * FROM meczup_personal_events WHERE request_id=?",
                          (request,)).fetchone()
    if previous:
        if previous["digest"] != digest:
            raise ValueError("Aynı kayıt kimliğiyle farklı bilgi yazılamaz.")
        return {"version": previous["version"], "replayed": True}
    current_version = current(db)["version"]
    if current_version != version:
        raise ValueError("Meczup kişisel ilkeleri değişmiş; güncel sürümü yeniden aç.")
    if not any(values.values()):
        raise ValueError("Boş profil yerine mevcut kişisel ilkeleri kullan.")
    next_version = version + 1
    db.execute("""INSERT INTO meczup_personal_versions
        VALUES(?,?,?,?,?,?)""", (next_version, values["mission"],
        values["principles"], values["priorities"], values["boundaries"], studio.stamp()))
    db.execute("INSERT INTO meczup_personal_events VALUES(?,?,?,?)",
               (request, digest, next_version, studio.stamp()))
    return {"version": next_version, "replayed": False,
            "changed_rooms": False, "external_calls": False}


def profile_context(db):
    """Only owner-confirmed words; caller must explicitly opt in to external use."""
    row = current(db)
    if not row["version"]:
        return None
    return {key: row[key] for key in ("version","mission","principles","priorities","boundaries")}
