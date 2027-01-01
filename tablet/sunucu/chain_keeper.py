"""M26 · İş → sonuç (sahip, 8 Aralık 2026): verilen iş sonuca kadar yürür, Meczup devrettiği işi sahiplenir.

Cihazda (0.86-test.1, 7 Aralık) "antropoloji üzerine kısa bir yazı yaz" günlerce "Açık" kaldı. Kodda bulunan
kök neden: Meczup zincirinin hedef sözleşmesi (``autonomous_goals``) **1 saatlik** süreyle açılıyordu. Bir saat
içinde bitmeyen iş (model takıldı, kota, ağ, sahip ertesi gün baktı) sessizce ``expired`` oluyordu: koşu
``personal_runs`` "expired", ama zincir ``hierarchy_chains`` "running"/"awaiting_owner_approval" ve oda işi
``company_jobs`` "Açık" kalıyordu. Duran iş taraması yalnız "blocked" koşulara baktığı için haber gelmiyordu;
sahibin "Yeniden dene"si ve kendiliğinden yeniden deneme süresi geçmiş hedefi atlıyordu; son paket ertesi gün
onaylanmak istense "Goal is closed" ile düşüyordu. Burada (0 token):

* **Canlı tutma** (``keep_alive``): sonuçlanmamış her zincirin hedef süresi, iş sürdükçe 24 saat ileri alınır;
  süresi zaten geçmiş (eski cihaz verisi) zincir dirilir. Sahip "sil" diyene ya da iş sonuçlanana kadar iş
  kaybolmaz.
* **Sonuç** (``capture`` / ``result``): son oda teslim edince yazının / dosyanın kendisi saklanır; sohbete
  (işin verildiği sohbete) kayıt ya da "iş açık" satırı değil, sonucun kendisi gider (``chain_voice``).
* **Doğal dille cevap** (``read`` / ``removal``): sonuca "şurayı düzelt" → düzeltme turu, "paylaş" → yayın
  akışı (bu söz yayın onayıdır), "teşekkürler" → iş kapanır, onaylı sayılır, öğrenmeye girer, "sil" → kaldırılır
  ("geri al" ile geri gelir).
* **Meczup'un bağlamı** (``delegated``): devrettiği her işin canlı durumu veritabanından istemine girer.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

import workspace_tools as studio

LIVE = ('running', 'blocked', 'awaiting_owner_approval', 'awaiting_owner')
AWAITING = ('awaiting_owner_approval', 'awaiting_owner')
HORIZON = timedelta(hours=24)   # canlı zincirin hedef süresi her seferinde bu kadar ileri alınır
MARGIN = timedelta(hours=12)    # kalan süre bunun altına inince
RESULT_LIMIT = 6000             # sohbete giden sonuç metni (devamı eserde)
REPLY_DAYS = 7                  # sonuca doğal dille cevap bu kadar gün geçerli
UNDO_DAYS = 3                   # "sil"den sonra "geri al"
DECIDED_DELETE = timedelta(hours=24)  # L10 (K5): karara bağlanmış sonuca "sil" bu kadar süre geçerli


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _iso(dt):
    return dt.isoformat(timespec='microseconds')


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS chain_results(
        run TEXT NOT NULL, round INTEGER NOT NULL, text TEXT NOT NULL, files TEXT NOT NULL,
        created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT '', via TEXT NOT NULL DEFAULT '',
        PRIMARY KEY(run, round))""")
    db.execute("""CREATE TABLE IF NOT EXISTS chain_removals(
        run TEXT PRIMARY KEY, saved TEXT NOT NULL, created TEXT NOT NULL, restored TEXT NOT NULL DEFAULT '')""")
    db.execute("""CREATE TABLE IF NOT EXISTS chain_publications(
        run TEXT NOT NULL, publication TEXT NOT NULL, PRIMARY KEY(run, publication))""")
    if 'content' not in {r[1] for r in db.execute('PRAGMA table_info(chain_results)')}:
        # L10 (K12): yayına giden metin sonucun kendisi (son odanın teslimi), Meczup'un ek satırları değil.
        db.execute("ALTER TABLE chain_results ADD COLUMN content TEXT NOT NULL DEFAULT ''")


# ------------------------------------------------------------------ canlı tutma

def live_goal_filter(db):
    """personal_runtime'ın süre dolumu sorgusu için: canlı zincirlerin hedefleri süresi dolmuş sayılmaz."""
    if not _has(db, 'hierarchy_chains'):
        return '', ()
    marks = ','.join('?' * len(LIVE))
    return f' AND id NOT IN (SELECT goal FROM hierarchy_chains WHERE state IN ({marks}))', LIVE


def keep_alive(db, now=None, run=None):
    """Sonuçlanmamış zincirlerin hedefi 24 saat ileri alınır; süresi geçip ``expired`` olmuş olan dirilir.
    Döner: dirilen koşular."""
    if not (_has(db, 'hierarchy_chains') and _has(db, 'personal_runs') and _has(db, 'autonomous_goals')):
        return []
    now = now or datetime.now(timezone.utc)
    stamp, until, soon = _iso(now), _iso(now + HORIZON), _iso(now + MARGIN)
    marks = ','.join('?' * len(LIVE))
    sql = (f"SELECT c.run,c.state AS chain,r.state AS run_state,r.error,g.id AS goal,g.state AS goal_state,"
           f"g.deadline FROM hierarchy_chains c JOIN personal_runs r ON r.id=c.run "
           f"JOIN autonomous_goals g ON g.id=r.goal WHERE c.state IN ({marks})")
    args = list(LIVE)
    if run:
        sql += ' AND c.run=?'
        args.append(run)
    revived = []
    for row in db.execute(sql, args).fetchall():
        if row['goal_state'] not in ('running', 'expired'):
            continue
        if row['goal_state'] == 'running' and row['deadline'] > soon:
            continue
        db.execute("UPDATE autonomous_goals SET state='running',deadline=? WHERE id=?", (until, row['goal']))
        if row['run_state'] == 'expired':
            if row['chain'] in AWAITING:
                state = 'awaiting_review'
            elif row['error'] or db.execute("SELECT 1 FROM personal_tool_operations WHERE run=? AND state='blocked'",
                                            (row['run'],)).fetchone():
                state = 'blocked'
            else:
                state = 'running'
            db.execute("UPDATE personal_runs SET state=?,owner='',lease_until='',heartbeat=? WHERE id=?",
                       (state, stamp, row['run']))
            revived.append(row['run'])
    return revived


# ------------------------------------------------------------------ sonuç

def _clean(text):
    """Sahibe giden metin (İ2): ham JSON satırı, kimlik ve SHA değeri çıkmaz."""
    lines = []
    for line in str(text or '').replace('\r\n', '\n').split('\n'):
        if line.lstrip().startswith(('{"', '[{', '{\'')):
            continue
        lines.append(re.sub(r'\b[0-9a-f]{24,}\b', '', line))
    import meczup_self  # L8 (Ö32): SUNO →/FLOW → satırları kart açar, sonuç metnine girmez
    return re.sub(r'\n{3,}', '\n\n', meczup_self.hide_production_lines(meczup_self.strip_labels('\n'.join(lines)))).strip()


def _cut(text, limit):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    at = cut.rfind('\n')
    return cut[:at if at > limit // 2 else limit].rstrip() + '\n\n… (devamı eserde)'


def _govde(body):
    """Ajanın yazısı → (iç satırları ayrılmış gövde, KAPAK satırları). Ayrılanlar kendi kayıtlarına gider, sahibe
    giden metne değil: teşhis (C2), KLİŞE/YIKIM (C3), KAYNAK DÜNYA ve KAPAK (C4), VURGU (C5), ürün, e-posta ve türev
    satırları (D1, D2)."""
    import dijital_urun, eposta_teslim, kapak, kaynak_dunya, keep_split, production_quality, turev, usta
    return kapak.split(production_quality.strip_marks(turev.strip(eposta_teslim.strip(dijital_urun.strip(
        kaynak_dunya.strip(usta.strip(keep_split.strip_diagnosis(body)[0])))))))


def _kayit_satirlari(body):
    """B13: vade ve "Sonraki tur önerisi" satırları teslim kaydında işlenir; sahibe, yayına ve e-postaya gitmez."""
    import scope_brake
    import vade
    return scope_brake.ayir(vade.strip(body)[0] if vade.TAG.search(body or '') else body)[0]


def sade(db, text, room=''):
    """Ajan tesliminin sahibin gördüğü hâli (0 token)."""
    import bilgi_kasasi
    import toplu_karar
    body = _govde(bilgi_kasasi.iddia_ayir(toplu_karar.split(_kayit_satirlari(text))[0])[0])[0]
    if room == 'finance':
        import finance_desk
        body = finance_desk.plain(body, db)
    return _clean(body)


TESLIM_NOTU = 1500  # teslim kaydında duran kısaltılmış metin (tamamı eserdeki dosyada)


def teslim(db, root, run_id, position, room):
    """B13: aşamanın teslim metni: {'ham', 'yazi', 'not', 'dosya'}; ajan yazı bırakmadıysa None."""
    import personal_runtime
    outs = [o for o in personal_runtime.stage_outputs(db, run_id, position) if o.get('deliverable')]
    raw = personal_runtime.deliverable_part(personal_runtime.stage_text(root, outs, limit=64000))
    text = sade(db, raw, room)
    if not text:
        return None
    return {'ham': raw, 'yazi': text, 'not': _cut(text, TESLIM_NOTU), 'dosya': outs[0]['asset']}


def capture(db, root, run_id, round_no):
    """Son oda teslim edince sonucun kendisi: aşamaların yazı teslimleri + dosya adları (0 token)."""
    import personal_runtime
    import room_files
    initialize(db)
    run = db.execute('SELECT goal,contract,work FROM personal_runs WHERE id=?', (run_id,)).fetchone()
    if not run:
        return None
    try:
        contract = json.loads(run['contract'])
    except ValueError:
        contract = {}
    stages = contract.get('stages') or []
    goal_text = str(contract.get('goal') or '')
    positions = [r[0] for r in db.execute('SELECT position FROM autonomous_goal_steps WHERE goal=? ORDER BY position',
                                          (run['goal'],))] if _has(db, 'autonomous_goal_steps') else []
    import toplu_karar  # GEL-026-C1: ★ ara kararlar gövdeden ayrılır, sonucun altında tek liste olur
    toplu_karar.initialize(db)
    import bilgi_kasasi
    texts, files, choices, covers, raw_texts, claims = [], [], [], [], [], []
    import kapak  # GEL-026-C4: KAPAK satırları sonuçtan ayrılır; Meczup adayları ayrıca sorar
    for pos in positions:
        outs = personal_runtime.stage_outputs(db, run_id, pos)
        room = stages[pos]['room'] if pos < len(stages) else ''
        body, picked = toplu_karar.split(_kayit_satirlari(
            personal_runtime.deliverable_part(personal_runtime.stage_text(root, outs))))
        body, unsourced = bilgi_kasasi.iddia_ayir(body)  # L23: sonucun altında ayrı durur, yayına ve ürüne girmez
        claims.extend(c for c in unsourced if c not in claims)
        raw_texts.append((room, body))
        body, cover_lines = _govde(body)
        if room == 'finance':  # L18 (L8 açık notu): Finans işinin teslimindeki ÖNGÖRÜ/ÖNERİ kayda geçer, sade görünür
            import finance_desk
            finance_desk.capture(db, body, source='zincir', origin=run_id, agent='Makro Analist')
            body = finance_desk.plain(body, db)
        body = _clean(body)
        covers.extend(cover_lines)
        for text in picked:
            if len(choices) < toplu_karar.MAX_TOTAL and text not in [c['text'] for c in choices]:
                choices.append({'room': room, 'room_label': room_files.ROOM_NAMES.get(room, room), 'text': text})
        if body:
            texts.append((room_files.ROOM_NAMES.get(room, room), body))
        for out in outs:
            name = str(out.get('name') or '')
            if name and not name.lower().endswith(('.md', '.txt', '.json')) and name not in files:
                files.append(name)
    import cizim  # K1: çizimin teslim notu yayına giden metin sayılmaz
    import hazir_video
    content = next((body for _, body in reversed(texts) if not cizim.is_notu(body) and not hazir_video.is_notu(body)), '')  # L10 (K12): yayına giden metin (son odanın teslimi)
    if not texts:  # L10 (K12): yalnız dosya teslim eden iş (video, görsel) — metin yok
        text = ''
    elif len(texts) == 1:
        text = _cut(texts[0][1], RESULT_LIMIT)
    else:  # her odanın teslimi görünsün: pay eşit bölünür, fazlası eserde
        share = max(600, RESULT_LIMIT // len(texts))
        text = '\n\n'.join(f'**{label}**\n\n{_cut(body, share)}' for label, body in texts)
    if claims:
        text = (text + '\n\n' if text else '') + bilgi_kasasi.iddia_blogu(claims[:bilgi_kasasi.MAX_CLAIMS])
    import dijital_urun  # GEL-026-D1: Yazı teslimi PDF'e, mağaza paketi ZIP'e (0 token); sonuca tek satır
    product = dijital_urun.package(db, root, run['work'], goal_text, raw_texts)
    if product:
        text = (text + '\n\n' if text else '') + product['line']
        files = [*files, *[f for f in product['files'] if f not in files]]
    import eposta_teslim  # GEL-026-D1: teslim e-postaysa kaydedilir; alıcı yoksa Meczup ayrıca sorar
    mail_line = eposta_teslim.save(db, run_id, round_no, run['work'], goal_text, raw_texts)
    if mail_line:
        text = (text + '\n\n' if text else '') + mail_line
    import turev  # GEL-026-D2: tek bölümden türevler + künye (eserde; sonuca tek satır)
    derived = turev.save(db, root, run_id, round_no, run['work'], goal_text, raw_texts)
    if derived:
        text = (text + '\n\n' if text else '') + derived['line']
        files = [*files, *[f for f in derived['files'] if f not in files]]
        import istasyon_isleri  # GEL-026-D4: kesitlerin 9:16 videosu PC istasyonunda (video varsa hemen kuyruğa)
        clip_line = istasyon_isleri.dikey(db, root, run['work']) if _has(db, 'mp4_station_jobs') else ''
        if clip_line:
            text += ' ' + clip_line
    db.execute('INSERT INTO chain_results(run,round,text,files,created,choices,content) VALUES(?,?,?,?,?,?,?) '
               'ON CONFLICT(run,round) DO UPDATE SET text=excluded.text,files=excluded.files,created=excluded.created,'
               'choices=excluded.choices,content=excluded.content',
               (run_id, int(round_no or 1), text, json.dumps(files, ensure_ascii=False), studio.stamp(),
                json.dumps(choices, ensure_ascii=False), content))
    if covers or kapak.candidates(db, run_id, round_no):
        kapak.save(db, run_id, round_no, run['work'], covers)
    return {'text': text, 'files': files, 'choices': choices}


def result(db, run_id, round_no):
    if not _has(db, 'chain_results'):
        return None
    import toplu_karar
    toplu_karar.initialize(db)
    row = db.execute('SELECT text,files,choices FROM chain_results WHERE run=? AND round=?',
                     (run_id, int(round_no or 1))).fetchone()
    if not row:
        return None
    return {'text': row['text'], 'files': json.loads(row['files'] or '[]'), 'choices': json.loads(row['choices'] or '[]')}


def result_message(found):
    """Sohbete giden sonuç: yazının kendisi; yazı yoksa dosyalar."""
    if not found:
        return ''
    text = found['text']
    if found['files']:
        names = ', '.join(found['files'][:8]) + (f' (+{len(found["files"]) - 8})' if len(found['files']) > 8 else '')
        text = (text + '\n\n' if text else '') + f'Dosyalar eserde: {names}'
    if found.get('choices'):  # GEL-026-C1: Toplu Karar Paketi — yolda seçilenler tek listede
        import toplu_karar
        text = (text + '\n\n' if text else '') + toplu_karar.block(found['choices'])
    return text


def is_adlari(db, turns):
    """Sohbetteki sonuç mesajları hangi işin: {mesaj kimliği: işin adı} (ADR-070)."""
    import hashlib
    import anlama
    wanted = {t for t in turns if str(t or '').startswith('bildirim:')}
    if not wanted or not _has(db, 'chain_results'):
        return {}
    out = {}
    for r in db.execute('SELECT run,round FROM chain_results ORDER BY created DESC LIMIT 120').fetchall():
        marker = 'bildirim:' + hashlib.sha256(f"paket:{r['run']}:{r['round']}".encode()).hexdigest()[:40]
        if marker in wanted:
            out[marker] = anlama.is_adi(db, r['run'])
    return out


def degismedi(db, run_id, round_no):
    """ADR-069: düzeltme turunun yazısı bir önceki turla aynı mı? Yalnız yazıda bakılır; dosyalı ya da seçimli sonuçta içerik değişmiş olabilir."""
    if int(round_no or 1) < 2 or not _has(db, 'chain_results'):
        return False
    rows = db.execute('SELECT content,files,choices FROM chain_results WHERE run=? AND round IN (?,?)', (run_id, int(round_no) - 1, int(round_no))).fetchall()
    plain = [' '.join(r['content'].split()) for r in rows if json.loads(r['files'] or '[]') == json.loads(r['choices'] or '[]') == []]
    return len(plain) == 2 and bool(plain[0]) and plain[0] == plain[1]


def decided_in_chat(db, run_id, round_no):
    """Sahip bu turun sonucuna sohbette cevap verdiyse "onaylandı" haberi ayrıca gelmez."""
    return bool(_has(db, 'chain_results') and db.execute(
        "SELECT 1 FROM chain_results WHERE run=? AND round=? AND via='sohbet'", (run_id, int(round_no or 1))).fetchone())


# ------------------------------------------------------------------ doğal dille cevap

def _fold(text):
    return ' '.join(str(text or '').casefold().replace('İ'.casefold(), 'i').split())


_REVISE = re.compile(r'düzelt|duzelt|değiştir|degistir|kısalt|kisalt|uzat|sadeleştir|sadelestir|yeniden yaz|baştan|bastan|'
                     r'olmamış|olmamis|yerine|ekle|çıkar|cikar|daha (kısa|kisa|uzun|sade|net|akıcı|akici|güçlü|guclu|iyi)|'
                     r'şurayı|surayi|burayı|burayi|\bolsun\b|beğenmedim|begenmedim|tekrar yaz|bir daha yaz')
_SHARE = re.compile(r'\bpaylaş(?!ma)\w*|\bpaylas(?!ma)\w*|\byayınla\w*|\byayinla\w*|\bgönder(?!me)\w*|\bgonder(?!me)\w*')
_DELETE = re.compile(r'^(bunu |onu |şunu |sunu |hepsini |bu işi |bu yazıyı |bu yaziyi )?(sil|silin|siliver|kaldır|kaldir|'
                     r'çöpe at|cope at)(iver|in|elim|ebilirsin)?( lütfen| lutfen)?[.!]*$')
_THANKS = re.compile(r'teşekkür|tesekkur|sağ ?ol|sag ?ol|eline sağlık|eline saglik|ellerine sağlık|ellerine saglik|'
                     r'eyvallah|harika|mükemmel|mukemmel|çok güzel|cok guzel|güzel olmuş|guzel olmus|beğendim|begendim|'
                     r'süper|super|oldu bu|tamamdır|tamamdir|onaylıyorum|onayliyorum|\bonayla(?:yalım|yalim|yabilirsin|sana)?\b|^onay[.!]*$|^tamam[.!]*$|^güzel[.!]*$')
_UNDO = re.compile(r'geri al|geri getir|geri gelsin|silme(yi)? geri|vazgeçtim|vazgectim')
_PLATFORMS = (('youtube', 'YouTube'), ('instagram', 'Instagram'), ('tiktok', 'TikTok'), ('threads', 'Threads'), ('facebook', 'Facebook'),
              (' x ', 'X'), ("x'", 'X'), ('twitter', 'X'))


def read(message):
    """Sonuca verilen cevap: ('revise'|'share'|'delete'|'approve'|'undo', ayrıntı) ya da None (sohbet)."""
    text = _fold(message)
    if not text or text.endswith('?') or len(text) > 600:
        return None
    if _UNDO.search(text) and len(text.split()) <= 6:
        return ('undo', None)
    if _DELETE.match(text):
        return ('delete', None)
    if _SHARE.search(text) and not _REVISE.search(text):
        padded = f' {text} '.replace('’', "'")  # tabletin klavyesi kıvrık kesme yazar: "X’te paylaş"
        plats = [name for key, name in _PLATFORMS if key in padded]
        import platform_metni  # B7: "X'te değil Threads'te paylaş", "X hariç paylaş"
        out = platform_metni.yonler(message)[1] if plats else []
        if out:
            plats = [p for p in plats if p not in out] or [p for p in platform_metni.BICIM if p not in out]
        return ('share', list(dict.fromkeys(plats)))
    if _REVISE.search(text):
        return ('revise', str(message).strip())
    if _THANKS.search(text) and len(text.split()) <= 10:
        return ('approve', None)
    return None


# L10 (K5): açık bir soru (gönderi bağlantısı, oda ihtiyacı, Suno sözü…) beklerken de sahibin sonuca verdiği kesin
# komut önce sonuca gider. Kesin: "sil", kısa emir kipinde "paylaş", açık teşekkür, "düzelt …" ile başlayan cümle.
# "paylaştım" (bağlantı sorusunun cevabı), "tamam / evet" (öneri sorusunun cevabı) burada sayılmaz.
_PAST_SHARE = re.compile(r'\b(paylaş|paylas|yayınla|yayinla|gönder|gonder)\w*(t|d)[ıi](m|k)\b')
_STRICT_THANKS = re.compile(r'teşekkür|tesekkur|sağ ?ol|sag ?ol|eline sağlık|eline saglik|ellerine sağlık|'
                            r'ellerine saglik|eyvallah')
_REVISE_HEAD = re.compile(r'^(düzelt|duzelt|yeniden yaz|baştan yaz|bastan yaz)')


def command(message):
    """Açık sorudan önce sonuca gidecek kesin komut: ``read`` sonucu ya da None."""
    found = read(message)
    if not found:
        return None
    text = _fold(message)
    words = len(text.split())
    kind = found[0]
    if kind == 'delete':
        return found
    if kind == 'share' and words <= 8 and not _PAST_SHARE.search(text):
        return found
    if kind == 'approve' and words <= 5 and _STRICT_THANKS.search(text):
        return found
    if kind == 'revise' and _REVISE_HEAD.match(text):
        return found
    return None


def recent_decided(db, conversation='meczup'):
    """L10 (K5): "paylaş"tan sonra "sil" — sohbetin en yeni sonucu karara bağlanmışsa (onaylı, paylaşıma verilmiş)
    o sonuç. Sohbette ondan yeni bir sonuç varsa ya da iş zaten silindiyse None."""
    if not (_has(db, 'chain_results') and _has(db, 'hierarchy_chains')):
        return None
    since = _iso(datetime.now(timezone.utc) - timedelta(days=REPLY_DAYS))
    recent = _iso(datetime.now(timezone.utc) - DECIDED_DELETE)
    rows = db.execute("""SELECT r.run,r.round,r.decided,c.work,c.goal,c.state FROM chain_results r
        JOIN hierarchy_chains c ON c.run=r.run WHERE r.round=c.revision_round AND r.created>=?
        ORDER BY r.created DESC LIMIT 40""", (since,)).fetchall()
    for row in rows:
        if _conversation_of(db, row['run']) != conversation:
            continue
        if row['state'] == 'approved' and row['decided'] >= recent:
            return {'run': row['run'], 'round': row['round'], 'work': row['work'], 'goal': row['goal']}
        return None
    return None


def link_publications(db, run_id, publications):
    """L10: "paylaş" ile açılan gönderiler işe bağlanır; "sil" onları da iptal eder, "geri al" geri getirir."""
    initialize(db)
    for pub in publications:
        db.execute('INSERT OR IGNORE INTO chain_publications(run,publication) VALUES(?,?)', (run_id, pub))


def pending(db, conversation='meczup'):
    """Sohbete gelmiş, sahibin cevabını bekleyen son sonuç (en yeni)."""
    if not (_has(db, 'chain_results') and _has(db, 'hierarchy_chains')):
        return None
    since = _iso(datetime.now(timezone.utc) - timedelta(days=REPLY_DAYS))
    marks = ','.join('?' * len(AWAITING))
    rows = db.execute(f"""SELECT r.run,r.round,c.work,c.goal FROM chain_results r JOIN hierarchy_chains c ON c.run=r.run
        WHERE c.state IN ({marks}) AND r.round=c.revision_round AND r.created>=? ORDER BY r.created DESC""",
                      (*AWAITING, since)).fetchall()
    for row in rows:
        if _conversation_of(db, row['run']) == conversation:
            return dict(row)
    return None


def _conversation_of(db, run_id):
    if _has(db, 'meczup_chat_launches'):
        row = db.execute('SELECT conversation FROM meczup_chat_launches WHERE run=? ORDER BY updated DESC LIMIT 1',
                         (run_id,)).fetchone()
        if row and row[0]:
            return row[0]
    return 'meczup'


def conversation_of(db, run_id):
    return _conversation_of(db, run_id)


def mark_decided(db, run_id, round_no, via='sohbet'):
    db.execute('UPDATE chain_results SET decided=?,via=? WHERE run=? AND round=?',
               (studio.stamp(), via, run_id, int(round_no or 1)))


def remove(db, run_id):
    """"sil": sonuç ve işi kaldırılır; "geri al" ile her şey yerine döner."""
    import owner_actions
    initialize(db)
    chain = db.execute('SELECT * FROM hierarchy_chains WHERE run=?', (run_id,)).fetchone()
    run = db.execute('SELECT * FROM personal_runs WHERE id=?', (run_id,)).fetchone()
    if not chain or not run:
        raise ValueError('Silinecek iş bulunamadı.')
    goal = db.execute('SELECT state FROM autonomous_goals WHERE id=?', (run['goal'],)).fetchone()
    jobs = [dict(r) for r in db.execute("""SELECT j.id,j.state FROM company_jobs j JOIN autonomous_goal_steps s
        ON s.job=j.id WHERE s.goal=?""", (run['goal'],))]
    saved = {'chain': chain['state'], 'run': run['state'], 'goal': goal[0] if goal else '', 'jobs': jobs, 'work': None}
    now = studio.stamp()
    db.execute("UPDATE hierarchy_chains SET state='removed',updated=? WHERE run=?", (now, run_id))
    db.execute("UPDATE personal_runs SET state='cancelled',owner='',lease_until='' WHERE id=?", (run_id,))
    db.execute("UPDATE autonomous_goals SET state='cancelled' WHERE id=?", (run['goal'],))
    for job in jobs:
        db.execute("UPDATE company_jobs SET state='Geri alındı' WHERE id=?", (job['id'],))
    import vade
    saved['vade'] = vade.job_removed(db, [job['id'] for job in jobs])  # B13
    try:
        contract = json.loads(run['contract'])
    except ValueError:
        contract = {}
    others = db.execute("SELECT COUNT(*) FROM hierarchy_chains WHERE work=? AND run!=? AND state!='removed'",
                        (run['work'], run_id)).fetchone()[0]
    if (contract.get('work_source') or {}).get('source') == 'new' and not others:
        # Bu iş için açılan eser: iş silinince eser de kalkar (eserin kayıtları saklanır, geri alınır).
        saved['work'] = owner_actions.delete_work_reversible(db, run['work'])
    saved['publications'], saved['published'] = _cancel_publications(db, run_id)
    db.execute('INSERT OR REPLACE INTO chain_removals VALUES(?,?,?,?)',
               (run_id, json.dumps(saved, ensure_ascii=False), now, ''))
    return saved


CANCELLABLE = ('Onay bekliyor', 'Planlandı', 'Elle yayın bekliyor', 'Bağlantı bekliyor', 'Yeniden sırada',
               'Kaynak bekliyor')


def _cancel_publications(db, run_id):
    """L10 (K5): silinen işin henüz çıkmamış gönderileri iptal (geri alınır); çıkmış olanlar yalnız sayılır."""
    if not _has(db, 'publication'):
        return [], []
    rows = db.execute('SELECT p.id,p.platform,p.status FROM chain_publications l JOIN publication p '
                      'ON p.id=l.publication WHERE l.run=?', (run_id,)).fetchall()
    cancelled, published = [], []
    for row in rows:
        if row['status'] in CANCELLABLE:
            db.execute("UPDATE publication SET status='İptal edildi' WHERE id=?", (row['id'],))
            cancelled.append({'id': row['id'], 'status': row['status'], 'platform': row['platform']})
        elif row['status'] != 'İptal edildi':
            published.append({'id': row['id'], 'status': row['status'], 'platform': row['platform']})
    return cancelled, published


def last_removal(db, conversation='meczup'):
    if not _has(db, 'chain_removals'):
        return None
    since = _iso(datetime.now(timezone.utc) - timedelta(days=UNDO_DAYS))
    for row in db.execute("SELECT run FROM chain_removals WHERE restored='' AND created>=? ORDER BY created DESC",
                          (since,)).fetchall():
        if _conversation_of(db, row[0]) == conversation:
            return row[0]
    return None


def restore(db, run_id):
    import owner_actions
    row = db.execute("SELECT saved FROM chain_removals WHERE run=? AND restored=''", (run_id,)).fetchone()
    if not row:
        raise ValueError('Geri alınacak silme yok.')
    saved = json.loads(row[0])
    if saved.get('work'):
        owner_actions.restore_deleted_work(db, saved['work'])
    now = studio.stamp()
    db.execute('UPDATE hierarchy_chains SET state=?,updated=? WHERE run=?', (saved['chain'], now, run_id))
    db.execute('UPDATE personal_runs SET state=? WHERE id=?', (saved['run'], run_id))
    goal = db.execute('SELECT goal FROM personal_runs WHERE id=?', (run_id,)).fetchone()
    if goal and saved.get('goal'):
        db.execute('UPDATE autonomous_goals SET state=? WHERE id=?', (saved['goal'], goal[0]))
    for job in saved.get('jobs') or []:
        db.execute('UPDATE company_jobs SET state=? WHERE id=?', (job['state'], job['id']))
    for pub in saved.get('publications') or []:  # L10: iptal edilen gönderiler eski yerine döner
        db.execute("UPDATE publication SET status=? WHERE id=? AND status='İptal edildi'", (pub['status'], pub['id']))
    for identity in saved.get('vade') or []:  # B13: silinen işin vade kayıtları
        db.execute('UPDATE work_payments SET cancelled=NULL WHERE id=?', (identity,))
    db.execute('UPDATE chain_removals SET restored=? WHERE run=?', (now, run_id))
    keep_alive(db, run=run_id)
    return saved


# ------------------------------------------------------------------ Meczup'un bağlamı

def delegated(db, days=14, limit=8):
    """Meczup'un devrettiği işler ve canlı durumları (0 token): istemin ``devrettiğim_işler`` bölümü."""
    import chain_voice
    import meczup_intent
    if not _has(db, 'hierarchy_chains'):
        return []
    since = _iso(datetime.now(timezone.utc) - timedelta(days=days))
    titles = {r['id']: r['title'] for r in db.execute('SELECT id,title FROM works')}
    marks = ','.join('?' * len(LIVE))
    rows = db.execute(f"""SELECT run,work,goal,state,revision_round,updated FROM hierarchy_chains
        WHERE state IN ({marks}) OR updated>=? ORDER BY CASE WHEN state IN ({marks}) THEN 0 ELSE 1 END, updated DESC
        LIMIT ?""", (*LIVE, since, *LIVE, limit)).fetchall()
    out = []
    import meczup_self
    for row in rows:
        goal = chain_voice._goal_text(db, row['goal'])
        state = row['state']
        if state == 'approved':
            where = 'bitti, sahip onayladı'
        elif state == 'product':
            where = 'üretimde; şarkı/klip gelince kartı sahibe gelir'
        elif state == 'removed':
            where = 'sahip sildi'
        elif state == 'cancelled':
            where = 'sahip geri aldı'
        else:
            prog = meczup_intent.progress(db, row['run']) or {}
            where = prog.get('text') or state
            if state in AWAITING and result(db, row['run'], row['revision_round']):
                where = 'sonuç sohbette, sahibin cevabını bekliyor'
        title = titles.get(row['work'], '')
        out.append(f"“{goal}” · {title} · {where} · {meczup_self.tr_time(row['updated'])}")
    return out


# ------------------------------------------------------------------ M27: oda sohbetinde durum (0 token)

_STATUS = re.compile(r'ne durumda|nerede|ne oldu|bitti mi|hazır mı|hazir mi|nasıl gidiyor|nasil gidiyor|durum ne|'
                     r'durumu ne|ne aşamada|ne asamada|ilerledi mi|başladın mı|basladin mi|yazdın mı|yazdin mi')


def room_status(db, work, room, message):
    """Oda/ajan sohbetinde işin durumu sorulursa cevap veritabanından (model yok). Soru değilse ya da odada iş
    yoksa None."""
    import chain_voice
    import meczup_intent
    if not _STATUS.search(_fold(message)) or not (_has(db, 'hierarchy_chains') and _has(db, 'autonomous_goal_steps')):
        return None
    since = _iso(datetime.now(timezone.utc) - timedelta(days=14))
    sql = """SELECT DISTINCT c.run,c.goal,c.state,c.revision_round FROM hierarchy_chains c JOIN personal_runs r ON r.id=c.run
        JOIN autonomous_goal_steps s ON s.goal=r.goal WHERE s.room=? AND (c.updated>=? OR c.state IN ({}))""".format(
        ','.join('?' * len(LIVE)))
    args = [room, since, *LIVE]
    if work:
        sql += ' AND c.work=?'
        args.append(work)
    rows = db.execute(sql + ' ORDER BY c.updated DESC LIMIT 4', args).fetchall()
    if not rows:
        return None
    lines = []
    for row in rows:
        goal = chain_voice._goal_text(db, row['goal'])
        if row['state'] == 'approved':
            where = 'bitti, onayladın'
        elif row['state'] == 'product':
            where = 'üretimde; şarkı/klip gelince kartı Bugün’de'
        elif row['state'] in ('removed', 'cancelled'):
            where = 'kaldırıldı'
        elif row['state'] in AWAITING and result(db, row['run'], row['revision_round']):
            where = 'sonuç Meczup sohbetinde'
        else:
            where = ((meczup_intent.progress(db, row['run']) or {}).get('text') or row['state'])
        lines.append(f'“{goal}”: {where}.')
    return '\n'.join(lines)
