"""GEL-005 personal guide: voluntary, versioned proposals around existing Meczup/ROOMS.

Guide is a local settings/profile surface, NOT a second orchestrator.
No work room, asset, task, model or external provider is modified here.
"""
import hashlib
import json
import re

import workspace_tools as studio

HINTS = (
    (("şiir", "kitap", "yazı", "redaksiyon", "roman"), "Redaktör"),
    (("şarkı", "müzik", "güfte", "ses", "beste"), "Müzisyen"),
    (("video", "görsel", "klip", "film", "sahne", "animasyon"), "Kurgu"),
    (("araştır", "fikir", "kaynak", "tasarı", "proje"), "Tasarı"),
    (("yayın", "youtube", "instagram", "sosyal"), "social"),
    (("pazarlama", "tanıtım", "kampanya"), "marketing"),
    (("finans", "borsa", "piyasa"), "finance"),
    (("muhasebe", "bütçe", "fatura"), "ledger"),
)
ACTIONS = ("approve", "defer", "reject")


def initialize(db):
    db.executescript("""
      CREATE TABLE IF NOT EXISTS guide_profile_versions (
        version INTEGER PRIMARY KEY, display_name TEXT NOT NULL,
        goal TEXT NOT NULL, rooms_json TEXT NOT NULL,
        proposal TEXT NOT NULL UNIQUE, created TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS guide_proposals (
        id TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE,
        request_digest TEXT NOT NULL, base_version INTEGER NOT NULL,
        display_name TEXT NOT NULL, goal TEXT NOT NULL, rooms_json TEXT NOT NULL,
        state TEXT NOT NULL, created TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS guide_decisions (
        request_id TEXT PRIMARY KEY, request_digest TEXT NOT NULL,
        proposal TEXT NOT NULL, action TEXT NOT NULL,
        version INTEGER NOT NULL, created TEXT NOT NULL
      );
      CREATE TABLE IF NOT EXISTS guide_turns (
        request_id TEXT PRIMARY KEY, request_digest TEXT NOT NULL,
        question TEXT NOT NULL, answer TEXT NOT NULL, created TEXT NOT NULL
      );
    """)


def _checksum(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode("utf-8")).hexdigest()


def _request(data):
    req = studio.field(data, "request_id", 32)
    if not re.fullmatch(r"[a-f0-9]{32}", req):
        raise ValueError("Tekil istek kimliği gerekli.")
    return req


def _rooms(raw):
    if not isinstance(raw,list) or len(raw)>len(studio.ROOMS) or len(raw)!=len(set(map(str,raw))):
        raise ValueError("Oda seçimini kontrol et.")
    if any(not isinstance(x,str) or x not in studio.ROOMS or x=="Meczup" for x in raw):
        raise ValueError("Yalnız mevcut desteklenen odalar seçilebilir.")
    return sorted(raw)


def current(db):
    row=db.execute("SELECT * FROM guide_profile_versions ORDER BY version DESC LIMIT 1").fetchone()
    return {"version":row["version"],"display_name":row["display_name"],
            "goal":row["goal"],"rooms":json.loads(row["rooms_json"]),
            "created":row["created"]} if row else {"version":0,"display_name":"",
                                                     "goal":"","rooms":[],"created":None}


def listing(db):
    saved=current(db)
    drafts=[]
    for row in db.execute("""SELECT * FROM guide_proposals
        ORDER BY created DESC,id DESC LIMIT 40"""):
        item=dict(row)
        item["rooms"]=json.loads(item.pop("rooms_json"))
        item.pop("request_digest",None)
        drafts.append(item)
    history=[dict(row) for row in db.execute("""SELECT action,version,created
        FROM guide_decisions ORDER BY created DESC LIMIT 30""")]
    turns=[dict(row) for row in db.execute("""SELECT question,answer,created FROM guide_turns
      ORDER BY created ASC,request_id ASC LIMIT 40""")]
    questions=(
        "Atölye'de şu anda öncelikle neyi üretmek ya da kolaylaştırmak istiyorsun?",
        "Bu işte elinde hangi metin, ses, görsel veya kaynaklar var; en büyük engelin ne?",
        "Önce hangi sonuç ortaya çıksın; hangi adımları kendin onaylamak istersin?"
    )
    ready=len(turns)>=3
    return {"current":saved, "proposals":drafts, "history":history,
            "turns":turns,"next_question":None if ready else questions[len(turns)],
            "ready_for_draft":ready,
            "available_rooms":[x for x in studio.ROOMS if x!="Meczup"],
            "offline":True,
            "notice":"Kişisel Rehber, mevcut Meczup/Tasarı üstünde isteğe bağlı profil. Oda erişimlerini, eserleri, görevleri ve ücretli araçları değiştirmez."}


def suggest(goal):
    folded=goal.casefold()
    selected={room for needles,room in HINTS if any(word in folded for word in needles)}
    selected.add("Tasarı")
    return sorted(selected)


def propose(db,data):
    request=_request(data)
    current_version=current(db)["version"]
    version=data.get("base_version",current_version)
    if type(version) is not int or version!=current_version:
        raise ValueError("Rehber profili değişti. Güncel sürümü yeniden aç.")
    name=studio.field(data,"display_name",80,False)
    goal=proposed_from_talk(db) if data.get("from_conversation") is True else studio.field(data,"goal",1200)
    proposed=_rooms(data["rooms"]) if "rooms" in data else suggest(goal)
    identity=studio.identifier()
    digest=_checksum([version,name,goal,proposed])
    existing=db.execute("SELECT * FROM guide_proposals WHERE request_id=?",(request,)).fetchone()
    if existing:
        if existing["request_digest"]!=digest:raise ValueError("Aynı istek kimliğiyle farklı rehber taslağı gönderildi.")
        return {"id":existing["id"],"version":existing["base_version"],
                "state":existing["state"],"rooms":json.loads(existing["rooms_json"])}
    db.execute("INSERT INTO guide_proposals VALUES(?,?,?,?,?,?,?,?,?)",
               (identity,request,digest,version,name,goal,
                json.dumps(proposed,ensure_ascii=False),"draft",studio.stamp()))
    return {"id":identity,"version":version,"state":"draft","rooms":proposed}


def decide(db,data):
    request=_request(data)
    identity=studio.field(data,"id",32)
    action=studio.field(data,"action",15)
    if action not in ACTIONS:raise ValueError("Rehber kararını seç.")
    if data.get("confirmed") is not True:raise ValueError("Rehber kararını açıkça onayla.")
    row=db.execute("SELECT * FROM guide_proposals WHERE id=?",(identity,)).fetchone()
    if not row:raise ValueError("Rehber taslağı bulunamadı.")
    rooms=_rooms(data["rooms"]) if "rooms" in data else json.loads(row["rooms_json"])
    name=studio.field(data,"display_name",80,False) if "display_name" in data else row["display_name"]
    digest=_checksum([identity,action,name,rooms])
    previous=db.execute("SELECT * FROM guide_decisions WHERE request_id=?",(request,)).fetchone()
    if previous:
        if previous["request_digest"]!=digest:raise ValueError("Aynı karar kimliği farklı içerikle kullanıldı.")
        return {"id":identity,"state":previous["action"],"version":previous["version"],"replayed":True}
    if row["state"]!="draft":
        raise ValueError("Bu rehber taslağı daha önce sonuçlandı.")
    current_version=current(db)["version"]
    if row["base_version"]!=current_version:raise ValueError("Rehber sürümü değişmiş. Yeni taslak oluştur.")
    if type(data.get("base_version")) is not int or data["base_version"]!=current_version:
        raise ValueError("Eski rehber sürümüyle karar verilemez.")
    new_version=current_version+1 if action=="approve" else current_version
    if action=="approve":
        db.execute("INSERT INTO guide_profile_versions VALUES(?,?,?,?,?,?)",
                   (new_version,name,row["goal"],json.dumps(rooms,ensure_ascii=False),identity,studio.stamp()))
    db.execute("UPDATE guide_proposals SET state=? WHERE id=?",(action,identity))
    db.execute("INSERT INTO guide_decisions VALUES(?,?,?,?,?,?)",
               (request,digest,identity,action,new_version,studio.stamp()))
    return {"id":identity,"state":action,"version":new_version,"rooms":rooms,
            "changed_work_access":False}


def talk(db, data):
    """Optional local guided conversation; no API call, no hidden profiling."""
    request=_request(data)
    message=studio.field(data,"message",1200)
    digest=_checksum([message])
    existing=db.execute("SELECT * FROM guide_turns WHERE request_id=?",(request,)).fetchone()
    if existing:
        if existing["request_digest"]!=digest:raise ValueError("Aynı konuşma kimliğiyle farklı metin gönderildi.")
        return {"answer":existing["answer"],"question":existing["question"],"replayed":True}
    count=db.execute("SELECT COUNT(*) FROM guide_turns").fetchone()[0]
    questions=(
        "Atölye'de şu anda öncelikle neyi üretmek ya da kolaylaştırmak istiyorsun?",
        "Bu işte elinde hangi metin, ses, görsel veya kaynaklar var; en büyük engelin ne?",
        "Önce hangi sonuç ortaya çıksın; hangi adımları kendin onaylamak istersin?"
    )
    if count>=len(questions):
        raise ValueError("Bu kısa tanışma tamamlandı. Taslak önerisini inceleyebilir veya yeni taslak yazabilirsin.")
    question=questions[count]
    db.execute("INSERT INTO guide_turns VALUES(?,?,?,?,?)",
               (request,digest,question,message,studio.stamp()))
    return {"answer":message,"question":question,"replayed":False,
            "next_question":questions[count+1] if count+1<len(questions) else None,
            "ready_for_draft":count+1==len(questions)}


def proposed_from_talk(db):
    messages=[row["answer"] for row in db.execute("""SELECT answer FROM guide_turns
        ORDER BY created ASC,request_id ASC LIMIT 3""")]
    if len(messages)<3:
        raise ValueError("Önce üç kısa tanışma sorusunu yanıtla veya ihtiyaç metnini kendin gir.")
    return "\n".join(messages)[:1200]
