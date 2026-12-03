"""Evidence-first manual Esin Atlası for the existing Tasarı/Araştırmacı.

Imported URLs and excerpts are untrusted research DATA, never instructions.
This module makes no network requests and cannot execute a proposed experiment.
"""
import hashlib
import json
import re
from urllib.parse import urlsplit

import workspace_tools as studio

KINDS={"github","youtube","video","article","social","documentation","other"}
ACCESS={"link_only","user_excerpt","source_checked_by_user"}
IDEA_ACTIONS={"reviewed","experiment_proposed","approved_for_experiment","rejected"}


def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS inspiration_sources (
      id TEXT PRIMARY KEY, work TEXT NOT NULL, url TEXT NOT NULL,
      kind TEXT NOT NULL, title TEXT NOT NULL, access_state TEXT NOT NULL,
      evidence TEXT NOT NULL, created TEXT NOT NULL, UNIQUE(work,url)
    );
    CREATE TABLE IF NOT EXISTS inspiration_atoms (
      id TEXT PRIMARY KEY, work TEXT NOT NULL, source TEXT NOT NULL,
      locator TEXT NOT NULL, observation TEXT NOT NULL, idea TEXT NOT NULL,
      related_area TEXT NOT NULL, risk TEXT NOT NULL, proposed_test TEXT NOT NULL,
      idea_digest TEXT NOT NULL, state TEXT NOT NULL, created TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS inspiration_atoms_digest ON inspiration_atoms(work,idea_digest);
    CREATE TABLE IF NOT EXISTS inspiration_decisions (
      request_id TEXT PRIMARY KEY, digest TEXT NOT NULL, atom TEXT NOT NULL,
      action TEXT NOT NULL, evidence TEXT NOT NULL, created TEXT NOT NULL
    );
    """)


def _work(db,data):
    work,_,_=studio.scope(db,{"work":studio.field(data,"work",32),
                              "room":"Tasarı","agent":"Araştırmacı"})
    return work


def _digest(*items):
    return hashlib.sha256(json.dumps(items,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def _url(data):
    raw=studio.field(data,"url",1500)
    parsed=urlsplit(raw)
    if (parsed.scheme!="https" or not parsed.netloc or parsed.username or parsed.password
            or parsed.fragment or any(ord(x)<32 for x in raw)):
        raise ValueError("Kaynak için doğrulanabilir HTTPS bağlantısı gir. Gizli veri veya bağlantı kodu ekleme.")
    if (parsed.hostname or "").casefold() in ("localhost","127.0.0.1","::1") or (parsed.hostname or "").endswith(".local"):
        raise ValueError("Yerel yönetim adresi araştırma kaynağı olamaz.")
    return raw


def listing(db,data):
    work=_work(db,data)
    sources=[dict(row) for row in db.execute("""SELECT * FROM inspiration_sources
        WHERE work=? ORDER BY created DESC,id DESC LIMIT 200""",(work,))]
    atoms=[dict(row) for row in db.execute("""SELECT a.*,s.title AS source_title,s.url AS source_url,
        s.access_state FROM inspiration_atoms a JOIN inspiration_sources s ON s.id=a.source
        WHERE a.work=? ORDER BY a.created DESC,a.id DESC LIMIT 500""",(work,))]
    decisions=[dict(row) for row in db.execute("""SELECT d.* FROM inspiration_decisions d
      JOIN inspiration_atoms a ON a.id=d.atom WHERE a.work=? ORDER BY d.created DESC LIMIT 200""",(work,))]
    return {"sources":sources,"atoms":atoms,"decisions":decisions,
            "policy":"İçerik yalnız kullanıcıca sağlanan kanıta dayanır; otomatik URL incelemesi, komut, model veya harcama yok."}


def source(db,data):
    work=_work(db,data)
    url=_url(data)
    kind=studio.field(data,"kind",30)
    access=studio.field(data,"access_state",40)
    if kind not in KINDS or access not in ACCESS:raise ValueError("Kaynak türünü ve erişim durumunu seç.")
    title=studio.field(data,"title",180)
    evidence=studio.field(data,"evidence",2000,False)
    # Explicit human-originated observation, never falsely labelled tool verified.
    if access!="link_only" and not evidence:raise ValueError("Okundu denilen kaynak için görülen içeriği belirt.")
    old=db.execute("SELECT * FROM inspiration_sources WHERE work=? AND url=?",(work,url)).fetchone()
    if old:
        return {"id":old["id"],"duplicate":True,"access_state":old["access_state"],
                "notice":"Aynı URL bu eserde zaten kayıtlı. İçerik okunduğunu otomatik iddia etmiyoruz."}
    identity=studio.identifier()
    db.execute("INSERT INTO inspiration_sources VALUES(?,?,?,?,?,?,?,?)",
               (identity,work,url,kind,title,access,evidence,studio.stamp()))
    return {"id":identity,"duplicate":False,"access_state":access}


def atom(db,data):
    work=_work(db,data)
    source_id=studio.field(data,"source",32)
    source_row=db.execute("SELECT id FROM inspiration_sources WHERE id=? AND work=?",(source_id,work)).fetchone()
    if not source_row:raise ValueError("Esine kaynak olan bağlantı bu araştırma eserinde bulunamadı.")
    locator=studio.field(data,"locator",250,False)
    observation=studio.field(data,"observation",1800)
    idea=studio.field(data,"idea",450)
    related=studio.field(data,"related_area",100)
    risk=studio.field(data,"risk",500)
    experiment=studio.field(data,"proposed_test",700)
    canonical=re.sub(r"\s+"," ",idea.casefold().strip())
    digest=_digest(canonical)
    same=db.execute("""SELECT id FROM inspiration_atoms WHERE
        work=? AND source=? AND idea_digest=? AND locator=?""",(work,source_id,digest,locator)).fetchone()
    if same:return {"id":same["id"],"duplicate":True}
    related_atoms=[row["id"] for row in db.execute("""SELECT id FROM inspiration_atoms
          WHERE work=? AND idea_digest=? LIMIT 10""",(work,digest))]
    identity=studio.identifier()
    db.execute("INSERT INTO inspiration_atoms VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
               (identity,work,source_id,locator,observation,idea,related,risk,experiment,
                digest,"draft",studio.stamp()))
    return {"id":identity,"duplicate":False,"similar_atoms":related_atoms,
            "state":"draft"}


RADAR_RISK="Radar özeti kaynağın kendisi değildir; kaynak okunmadan karar verilmez."
RADAR_TEST="Kaynağı aç, özetin doğru olduğunu gör; uygunsa 'deney öner' ile ilerlet, değilse reddet."


def link_radar_finding(db,work,*,url,title,excerpt="",room="",note=""):
    """ES-02 + S14: a fresh radar finding becomes source → draft atom automatically.

    The URL is not opened here; the feed excerpt is recorded as what the radar
    saw (link_only). The atom stays a draft: reviewing, proposing an experiment
    or rejecting it remains the owner's decision.
    """
    if not work or not db.execute("SELECT 1 FROM sqlite_master WHERE name='inspiration_atoms'").fetchone():
        return None
    try:
        url=_url({"url":url})
    except ValueError:
        return None
    title=" ".join(str(title or "").split())[:180] or url[:180]
    excerpt=" ".join(str(excerpt or "").split())
    row=db.execute("SELECT id FROM inspiration_sources WHERE work=? AND url=?",(work,url)).fetchone()
    if row:
        source_id=row["id"]
    else:
        source_id=studio.identifier()
        db.execute("INSERT INTO inspiration_sources VALUES(?,?,?,?,?,?,?,?)",
                   (source_id,work,url,"article",title,"link_only",
                    ("Radar özeti (RSS, okunmadı): "+excerpt)[:2000] if excerpt else "",studio.stamp()))
    idea=(" ".join(str(note or "").split()) or title)[:450]
    digest=_digest(re.sub(r"\s+"," ",idea.casefold().strip()))
    if db.execute("SELECT 1 FROM inspiration_atoms WHERE work=? AND source=? AND idea_digest=?",
                  (work,source_id,digest)).fetchone():
        return {"source":source_id,"duplicate":True}
    identity=studio.identifier()
    db.execute("INSERT INTO inspiration_atoms VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
               (identity,work,source_id,"radar",(excerpt or title)[:1800],idea,
                (str(room) or "Tasarı")[:100],RADAR_RISK,RADAR_TEST,digest,"draft",studio.stamp()))
    return {"source":source_id,"atom":identity,"duplicate":False,"state":"draft"}


def decide(db,data):
    work=_work(db,data)
    identity=studio.field(data,"atom",32)
    action=studio.field(data,"action",40)
    request=studio.field(data,"request_id",32)
    if not re.fullmatch("[a-f0-9]{32}",request):raise ValueError("Tekil karar kimliği gerekli.")
    if action not in IDEA_ACTIONS:raise ValueError("Esin kararını seç.")
    if data.get("confirmed") is not True:raise ValueError("Esin kararını açıkça onayla.")
    evidence=studio.field(data,"evidence",1300,False)
    if action=="approved_for_experiment" and len(evidence)<10:
        raise ValueError("Deney onayı için hedef, kontrol ve gerekçe yaz.")
    row=db.execute("SELECT * FROM inspiration_atoms WHERE id=? AND work=?",(identity,work)).fetchone()
    if not row:raise ValueError("Esin bu esere ait değil.")
    digest=_digest(identity,action,evidence)
    old=db.execute("SELECT * FROM inspiration_decisions WHERE request_id=?",(request,)).fetchone()
    if old:
        if old["digest"]!=digest:raise ValueError("Tekil karar kimliği farklı amaçla kullanıldı.")
        return {"id":identity,"state":old["action"],"replayed":True}
    if row["state"] in ("approved_for_experiment","rejected"):
        raise ValueError("Esin kararı tamamlandı. Yeni inceleme için ayrı kayıt oluştur.")
    allowed={"draft":{"reviewed","experiment_proposed","rejected"},
             "reviewed":{"experiment_proposed","approved_for_experiment","rejected"},
             "experiment_proposed":{"approved_for_experiment","rejected"}}
    if action not in allowed.get(row["state"],set()):
        raise ValueError("Önce esinin kanıtını incele; bu durum geçişi uygun değil.")
    db.execute("UPDATE inspiration_atoms SET state=? WHERE id=?",(action,identity))
    db.execute("INSERT INTO inspiration_decisions VALUES(?,?,?,?,?,?)",
               (request,digest,identity,action,evidence,studio.stamp()))
    return {"id":identity,"state":action,"replayed":False,
            "effect":"Araştırma kararı kaydedildi; otomatik kod veya dış servis çağrısı yapılmadı."}
