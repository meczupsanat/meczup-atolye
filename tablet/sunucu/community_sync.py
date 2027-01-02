"""GEL-025 (K9 + K4 + K10) + S1/5a: Live Platform Comment Sync & Rule-Based Meczup Replies.

Pulls real audience comments from connected YouTube, X, Instagram and Threads accounts
(multi-account aware via `social_accounts`) and classifies each comment
(kullanıcı kararı, 3 Aralık — SON_HAL 5a):
- `routine`: only short comments matching the routine cue list (thanks, praise, emoji,
  greetings) or the owner's own pattern list -> replied under Meczup + Sosyal Medya
  koordinatörü audit (no owner approval) unless S2 flags the reply; a negative reaction to
  such a reply sends that platform back to owner approval (S1 revoke).
- `question`, `other` (unknown/complex/claims): owner approval, unless the owner has opened
  trust for that type × platform (S1).
- `sensitive`, `business`, `negative`: always owner approval.
"""
from datetime import datetime, timedelta, timezone
import json
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

import autonomy_policy
from oauth_refresh import NoRedirect
import social_accounts
import trust_system
import workspace_tools as studio

ROUTINE_CUES = (
    'harika', 'müthiş', 'muhteşem', 'çok güzel', 'cok guzel', 'eline sağlık',
    'eline saglik', 'emeğine sağlık', 'emegine saglik', 'emeğinize sağlık', 'emeginize saglik',
    'ağzına sağlık', 'agzina saglik', 'teşekkür', 'tesekkur', 'sağ ol', 'sag ol', 'sağol',
    'tebrik', 'bravo', 'sevdim', 'bayıldım', 'selam', 'merhaba', 'başarılar',
    'basarilar', 'yüreğine sağlık', 'kalemine sağlık', 'efsane', 'güzel olmuş', 'mükemmel',
    'beautiful', 'amazing', 'love this', 'great', 'awesome', 'thank you',
    # L21 (Ö44): yaygın Türkçe kalıplar (eskiden "diğer" sayılıp onaya düşüyordu).
    'süper', 'super', 'allah razı olsun', 'allah razi olsun', 'maşallah', 'masallah', 'helal olsun',
    'ellerine sağlık', 'ellerine saglik', 'sesine sağlık', 'sesine saglik', 'gönlüne sağlık', 'gonlune saglik',
    'yüreğinize sağlık', 'harikasın', 'harikasınız', 'çok iyi', 'cok iyi', 'tebrikler', 'ne güzel', 'ne guzel',
    '👏', '❤️', '❤', '🔥', '👍', '😍', '🙏', '💯', '🌹', '👌', '💐', '✨',
)
# Contains a reservation, criticism or claim -> not routine even if it also praises.
CRITIQUE_CUES = (
    ' ama ', 'fakat', 'ancak', 'yanlış', 'yanlis', 'hatalı', 'hata ', 'katılmıyorum', 'katilmiyorum',
    'aslında', 'aslinda', 'gerçekte', 'iddia', 'doğru değil', 'dogru degil', 'kaynak', 'http',
)
NEGATIVE_CUES = (
    'berbat', 'rezalet', 'saçma', 'sacma', 'kötü', 'kotu', 'yalan', 'utan', 'ayıp', 'ayip', 'yazık',
    'yazik', 'beğenmedim', 'begenmedim', 'iğrenç', 'igrenc', 'yakışmadı', 'yakismadi', 'sil bunu',
    'unfollow', 'takipten çık', 'takipten cik', 'hakaret', 'küfür', 'kufur', '👎', '😡', '🤮', '💩',
)
BUSINESS_CUES = (
    'sponsor', 'iş birliği', 'is birligi', 'işbirliği', 'isbirligi', 'teklif', 'reklam', 'ajans',
    'menajer', 'e-posta', 'eposta', 'mail', ' dm', 'dm ', 'iletişim', 'iletisim', 'fiyat', 'ücret',
    'ucret', 'konser', 'davet', 'collab', 'business',
)
# L10 (K16): siyasi ad ya da gerçek kişi adı geçen yorum kalıp sayılmaz (sahip: girift yorum onaylı, tartışmalı gündem
# Meczup denetiminde). "çok güzel, Erdoğan da böyle demişti" eskiden kalıp sayılıp kanal hesabından kendiliğinden
# teşekkür alıyordu: ``detect_sensitivity`` yalnız "siyaset / seçim" gibi kelimeleri yakalar, adları yakalamaz.
POLITICAL_RE = re.compile(
    r'\b(erdo[gğ]an|k[ıi]l[ıi][çc]daro[gğ]lu|[iİı]mamo[gğ]lu|bah[çc]eli|[öo]zg[üu]r [öo]zel|mansur yava[şs]|'
    r'ak[şs]ener|demirta[şs]|davuto[gğ]lu|babacan|soylu|akp|ak parti|chp|mhp|hdp|dem parti|iyi parti|'
    r'cumhur [iı]ttifak\w*|millet [iı]ttifak\w*|reis\w*|cumhurba[şs]kan\w*|ba[şs]bakan\w*|bakan\w*|'
    r'milletvekil\w*|vekil\w*|belediye ba[şs]kan\w*|trump|putin|biden|netanyahu|zelensk\w*)\b')
# L21 (Ö43): TikTok'un geliştirici API'si içerik üreticisine yorum okuma izni vermiyor (yalnız araştırma ve
# işletme API'leri); TikTok yorumları bu yüzden Atölye'ye gelmez, Bağlantılar satırı bunu söyler.
TIKTOK_NO_COMMENTS = 'TikTok yorumları okunamıyor: TikTok bu izni yalnız işletme hesabının API’sine veriyor'
QUESTION_RE = re.compile(r'\?|\b(ne zaman|nasil|nerede|hangi|neden|niye|kim|kac|mi|mı|mu|mü|when|how|where|what|why|which)\b')
ROUTINE_MAX_CHARS = 180


def initialize(db):
    db.executescript('''
      CREATE TABLE IF NOT EXISTS live_comments(
        id TEXT PRIMARY KEY,
        platform TEXT NOT NULL,
        account_id TEXT NOT NULL,
        remote_comment_id TEXT NOT NULL,
        parent_post_id TEXT NOT NULL DEFAULT '',
        author TEXT NOT NULL DEFAULT '',
        body TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'routine',
        sensitivity TEXT NOT NULL DEFAULT 'normal',
        draft_reply TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL DEFAULT 'pending_approval',
        approved_by TEXT NOT NULL DEFAULT '',
        remote_reply_id TEXT NOT NULL DEFAULT '',
        error TEXT NOT NULL DEFAULT '',
        created TEXT NOT NULL,
        updated TEXT NOT NULL,
        UNIQUE(platform, account_id, remote_comment_id)
      );
      CREATE TABLE IF NOT EXISTS yorum_okuma(
        platform TEXT NOT NULL, account_id TEXT NOT NULL, checked TEXT NOT NULL, ok INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '',
        ust_uste INTEGER NOT NULL DEFAULT 0, soylendi TEXT NOT NULL DEFAULT '', PRIMARY KEY(platform, account_id)
      );
      CREATE INDEX IF NOT EXISTS live_comments_state ON live_comments(state, updated DESC);
    ''')
    trust_system.initialize(db)  # S1: trust_unit / owner_reason / auto_by_trust columns


def named_people(text, known=()):
    """L10 (K16): yorumda gerçek kişi adı (@hesap ya da cümle ortasında büyük harfle başlayan, bilinen sözcük
    olmayan ad) — 0 token sezgi. Cümle başındaki büyük harf ad sayılmaz; şüphede onaya gider (güvenli yön)."""
    text = text or ''
    hits = [m.group(0) for m in trust_system._MENTION.finditer(text)]
    allowed = set(trust_system.COMMON_CAPS) | trust_system.NAME_BREAKERS
    allowed |= {trust_system._bare(w) for cue in ROUTINE_CUES for w in cue.split()}
    for value in known:
        allowed.update(trust_system._bare(w) for w in re.findall(r"[^\s.,;:!?()\"“”«»·—–-]+", str(value)))
    for sentence in re.split(r'[.!?…\n]+', text):
        lead = len(sentence) - len(sentence.lstrip(' \t,;:-–—"“«'))
        for match in trust_system._NAME_WORD.finditer(sentence):
            if match.start() <= lead:
                continue
            before = sentence[match.start() - 1] if match.start() else ' '
            if before.isalpha():  # sözcüğün ortası
                continue
            if trust_system._bare(match.group(0)) not in allowed and len(match.group(0)) >= 3:
                hits.append(match.group(0))
    return list(dict.fromkeys(hits))[:4]


def classify_comment(body, patterns=(), known=()):
    """SON_HAL 5a: routine only for cue/pattern matches; anything unclassifiable goes to the owner."""
    text = (body or '').strip()
    sens, hits = autonomy_policy.detect_sensitivity(text)
    low = ' ' + text.lower().replace('i\u0307', 'i') + ' '
    if any(c in low for c in BUSINESS_CUES):
        return 'business', sens, hits
    political = POLITICAL_RE.search(low)
    if political:  # L10 (K16): siyasi ad ya da makam — Meczup denetiminde, sahibin onayıyla
        return 'sensitive', 'sensitive', [*hits, 'siyasi: ' + political.group(0)][:5]
    if sens == 'sensitive':
        return 'sensitive', 'sensitive', hits
    if any(c in low for c in NEGATIVE_CUES):
        return 'negative', 'normal', []
    if QUESTION_RE.search(low):
        return 'question', 'normal', []
    if any(c in low for c in CRITIQUE_CUES):
        return 'other', 'normal', []
    people = named_people(text, known)
    if people:  # L10 (K16): gerçek kişi adı geçen yorum kalıp sayılmaz (öğrenilmiş kalıp da)
        return 'other', 'normal', ['kişi adı: ' + ', '.join(people)]
    if len(text) <= ROUTINE_MAX_CHARS:
        if any(p and p.lower() in low for p in patterns):
            return 'routine', 'normal', ['kalıp']
        if any(c in low for c in ROUTINE_CUES):
            return 'routine', 'normal', []
    return 'other', 'normal', []


def account_identity(db, platform, account_id):
    """L21 (Ö44): yorumun geldiği hesabın kimliği (GEL-026-D1 `hesap_kimligi`); tanımlı değilse oda hesabının
    odası, o da yoksa Meczup'un kendi sesi."""
    row = db.execute('SELECT id, room FROM social_accounts WHERE platform=? AND account_id=?',
                     (platform, account_id)).fetchone() if db.execute(
        "SELECT 1 FROM sqlite_master WHERE name='social_accounts'").fetchone() else None
    if not row:
        return ''
    import hesap_kimligi
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='hesap_kimlikleri'").fetchone():
        hesap_kimligi.initialize(db)  # tablo varken çağrılmaz (açık işlemi kaydetmesin)
    kimlik = db.execute('SELECT kimlik FROM hesap_kimlikleri WHERE account=?', (row['id'],)).fetchone()
    if kimlik and kimlik['kimlik'].strip():
        return kimlik['kimlik'].strip()
    if row['room']:
        import room_files
        return f"{room_files.ROOM_NAMES.get(row['room'], row['room'])} odasının hesabı"
    return ''


WAITING = 'waiting_model'  # A16: model cevap vermedi; hazır cümle yazılmaz, yanıt bekler
WAIT_RETRY = timedelta(minutes=10)
WAIT_DAYS = timedelta(days=14)  # model geç bağlanırsa haftalar önceki yoruma birden dönülmez; o yorum listede sahibe kalır
SENDING = 'Gönderim yarıda kaldı; yanıtın çıkıp çıkmadığını platformda kontrol et.'


def draft_meczup_reply(platform, author, body, category, *, model_call=None, identity=''):
    """Yanıtı model yazar; cevap vermediyse ya da hiç bağlı değilse '' (A16, C11): hazır cümle yazılmaz, yorum bekler."""
    if model_call is None:
        return ''
    import karakter
    who = identity or "Meczup'un kendi sesi. " + karakter.SES  # C9
    prompt = (
        f"Bu hesaptan yazıyorsun; hesabın kimliği: {who}. Bu kimliğin sesiyle bir yoruma kısa, "
        "yapmacık olmayan, insanca ve 1–2 cümlelik bir yanıt yaz.\n"
        f"Platform: {platform} · Yorumcu: {author or 'Takipçi'} · Tür: {category}\n"
        f"Yorum: {body[:600]}\n"
        "Yalnız yanıt metnini döndür (tırnak ya da açıklama ekleme)."
    )
    try:
        return (model_call(prompt) or '').strip()[:600]
    except Exception:
        return ''


def _api_json(url, token, method='GET', body=None, form=False):
    headers = {'Authorization': 'Bearer ' + token, 'User-Agent': 'MeczupAtolye/0.85', 'Accept': 'application/json'}
    data = None
    if body is not None:
        if form:
            headers['Content-Type'] = 'application/x-www-form-urlencoded'
            data = urlencode(body).encode('utf-8')
        else:
            headers['Content-Type'] = 'application/json'
            data = json.dumps(body).encode('utf-8')
    req = Request(url, data=data, headers=headers, method=method)
    with build_opener(NoRedirect()).open(req, timeout=25) as resp:
        return json.loads(resp.read(1024 * 1024).decode('utf-8'))


def fetch_remote_comments(provider, account_id, token, *, http_call=None):
    """Fetch recent comments/mentions from YouTube, X, Instagram or Threads (TikTok izin vermiyor)."""
    call = http_call or _api_json
    items = []
    if provider == 'youtube':
        params = urlencode({'part': 'snippet', 'allThreadsRelatedToChannelId': account_id, 'maxResults': 15, 'textFormat': 'plainText'})
        res = call('https://www.googleapis.com/youtube/v3/commentThreads?' + params, token)
        for row in (res or {}).get('items', []):
            sn = (row.get('snippet') or {}).get('topLevelComment', {}).get('snippet', {})
            cid = row.get('id') or (row.get('snippet') or {}).get('topLevelComment', {}).get('id', '')
            if cid and sn.get('textDisplay'):
                items.append({
                    'remote_comment_id': str(cid),
                    'parent_post_id': str((row.get('snippet') or {}).get('videoId', '')),
                    'author': str(sn.get('authorDisplayName', ''))[:100],
                    'body': str(sn.get('textDisplay', ''))[:1500],
                })
    elif provider == 'x':
        res = call(f'https://api.x.com/2/users/{account_id}/mentions?max_results=15&tweet.fields=author_id,conversation_id', token)
        for tw in (res or {}).get('data', []):
            if tw.get('id') and tw.get('text'):
                items.append({
                    'remote_comment_id': str(tw['id']),
                    'parent_post_id': str(tw.get('conversation_id', '')),
                    'author': str(tw.get('author_id', ''))[:100],
                    'body': str(tw.get('text', ''))[:1500],
                })
    elif provider == 'instagram':
        media = call(f'https://graph.facebook.com/v24.0/{account_id}/media?fields=id&limit=5', token)
        for m in (media or {}).get('data', [])[:5]:
            mid = m.get('id')
            if not mid:
                continue
            cm = call(f'https://graph.facebook.com/v24.0/{mid}/comments?fields=id,username,text&limit=10', token)
            for c in (cm or {}).get('data', []):
                if c.get('id') and c.get('text'):
                    items.append({
                        'remote_comment_id': str(c['id']),
                        'parent_post_id': str(mid),
                        'author': str(c.get('username', ''))[:100],
                        'body': str(c.get('text', ''))[:1500],
                    })
    elif provider == 'threads':
        # L21 (Ö43): son paylaşımlara gelen yanıtlar (threads_read_replies izni).
        posts = call(f'https://graph.threads.net/v1.0/{account_id}/threads?fields=id&limit=5', token)
        for m in (posts or {}).get('data', [])[:5]:
            mid = m.get('id')
            if not mid:
                continue
            rep = call(f'https://graph.threads.net/v1.0/{mid}/replies?fields=id,text,username&limit=15', token)
            for c in (rep or {}).get('data', []):
                if c.get('id') and c.get('text'):
                    items.append({
                        'remote_comment_id': str(c['id']),
                        'parent_post_id': str(mid),
                        'author': str(c.get('username', ''))[:100],
                        'body': str(c.get('text', ''))[:1500],
                    })
    elif provider == 'tiktok':
        raise ValueError(TIKTOK_NO_COMMENTS)
    return items


def send_remote_reply(provider, account_id, token, remote_comment_id, reply_text, *, http_call=None):
    call = http_call or _api_json
    if provider == 'youtube':
        res = call(
            'https://www.googleapis.com/youtube/v3/comments?part=snippet',
            token, method='POST',
            body={'snippet': {'parentId': remote_comment_id, 'textOriginal': reply_text[:1000]}},
        )
        return str((res or {}).get('id') or 'yt-sent')
    if provider == 'x':
        res = call(
            'https://api.x.com/2/tweets',
            token, method='POST',
            body={'text': reply_text[:280], 'reply': {'in_reply_to_tweet_id': remote_comment_id}},
        )
        return str(((res or {}).get('data') or {}).get('id') or 'x-sent')
    if provider == 'instagram':
        res = call(
            f'https://graph.facebook.com/v24.0/{remote_comment_id}/replies',
            token, method='POST', body={'message': reply_text[:1000]}, form=True,
        )
        return str((res or {}).get('id') or 'ig-sent')
    if provider == 'threads':
        created = call(f'https://graph.threads.net/v1.0/{account_id}/threads', token, method='POST',
                       body={'media_type': 'TEXT', 'text': reply_text[:500], 'reply_to_id': remote_comment_id},
                       form=True)
        cid = str((created or {}).get('id') or '')
        if not cid:
            raise ValueError('Threads yanıt kaydı açılmadı.')
        res = call(f'https://graph.threads.net/v1.0/{account_id}/threads_publish', token, method='POST',
                   body={'creation_id': cid}, form=True)
        return str((res or {}).get('id') or 'threads-sent')
    raise ValueError('Bu platform için yorum yanıtı desteklenmiyor.')


def ingest_comments(db, data_dir, *, platform, account_id, items, model_call=None,
                    send_live=False, token='', http_call=None):
    """Store fetched comments, draft Meczup replies, and apply K4 rule-based auto-reply.
    A16: yorumlar önce kaydedilir; yanıt yazılırken ve gönderilirken yazma kilidi tutulmaz."""
    now_iso = studio.stamp()
    fresh, revoked = [], []
    patterns = trust_system.comment_patterns(db)
    known = trust_system._titles(db)  # L10 (K16): eser ve seri adları kişi adı sayılmaz

    for item in items:
        rcid = str(item.get('remote_comment_id') or item.get('id') or '').strip()[:120]
        body = str(item.get('body') or '').strip()[:1500]
        if not rcid or not body:
            continue
        author = str(item.get('author') or '').strip()[:100]
        parent_id = str(item.get('parent_post_id') or '').strip()[:120]
        cat, sens, cue_hits = classify_comment(body, patterns, known)
        cid = studio.identifier()
        if not db.execute(
            '''INSERT OR IGNORE INTO live_comments(id,platform,account_id,remote_comment_id,parent_post_id,author,body,
                 category,sensitivity,state,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
            (cid, platform, account_id, rcid, parent_id, author, body, cat, sens, WAITING, now_iso, now_iso),
        ).rowcount:
            continue
        if cat == 'negative' or (cat == 'sensitive' and any(h in ('hakaret', 'küfür', 'şikayet', 'boykot') for h in cue_hits)):
            # S1: olumsuz tepki güvenle giden paylaşıma/yanıta geldiyse o birimde onay geri gelir.
            revoked += trust_system.audience_reaction(db, platform=platform, parent_post_id=parent_id,
                                                      body=body, comment_id=rcid)
        fresh.append(cid)
    return {**_answer_comments(db, data_dir, fresh, model_call=model_call, send_live=send_live, token=token,
                               http_call=http_call), 'trust_revoked': revoked}


def _answer_comments(db, data_dir, ids, *, model_call=None, send_live=False, token='', http_call=None):
    """Kayıtlı yorumlara yanıt yazar, onay kuralını uygular, onaysız gidecek olanı gönderir. Model cevap vermezse o
    yorum ve kalanlar bekler (``WAITING``)."""
    added, auto_replied, pending, waiting = [], [], [], []
    for cid in ids:
        row = dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone())
        if waiting and model_call is not None:  # model bu turda cevap vermiyor: her yorum için ayrıca beklenmez
            db.execute('UPDATE live_comments SET updated=? WHERE id=? AND state=?', (studio.stamp(), cid, WAITING))
            waiting.append(cid)
            added.append(row)
            continue
        # Yorumu bu tur sahiplenir (aynı anda koşan başka bir tur ikinci kez yanıtlamasın).
        if not db.execute('UPDATE live_comments SET updated=? WHERE id=? AND state=? AND updated=?',
                          (studio.stamp(), cid, WAITING, row['updated'])).rowcount:
            continue
        platform, account_id, body, cat = row['platform'], row['account_id'], row['body'], row['category']
        identity = account_identity(db, platform, account_id)
        db.commit()
        reply_text = draft_meczup_reply(platform, row['author'], body, cat, model_call=model_call, identity=identity)
        # C11: hiç model yokken iş teklifi, hassas ve olumsuz yorum modeli beklemez; taslaksız olarak sahibe gelir.
        bos = not reply_text and model_call is None and (cat in ('business', 'sensitive', 'negative') or bool(trust_system.evaluate(
            db, content_type=trust_system.comment_content_type(cat), platform=platform, text=body, room='social', agent='Sosyal Medya Koordinatörü')['reasons']))
        if not reply_text and not bos:
            waiting.append(cid)
            added.append(row)
            continue
        content_type = trust_system.comment_content_type(cat)
        def classify(din):
            return autonomy_policy.classify_action(
                db, 'routine_comment_reply', text=body, reply_text=reply_text, sensitivity=row['sensitivity'],
                platform=platform, content_type=content_type, room='social',
                agent='Sosyal Medya Koordinatörü',
                category='business' if cat == 'business' else ('negative' if cat == 'negative' else ''), din=din)
        decision = classify('')
        if decision.get('din_bekler') and not bos:
            db.commit()
            decision = classify(trust_system.dini_sor(model_call, [reply_text]))
        trust_info = decision.get('trust') or {}
        if cat == 'business' and not any(r['key'] == 'yazisma' for r in trust_info.get('reasons', [])):
            decision = {**decision, 'tier': 3, 'decision': 'owner_required',
                        'reason': 'Her zaman onay: ' + trust_system.ALWAYS_LABELS['yazisma'] + ' (iş teklifi)'}

        if bos:
            decision = {**decision, 'decision': 'owner_required', 'reason': 'Model bağlı değil; yanıtı sen yaz. ' + decision.get('reason', '')}

        state = 'pending_approval'
        approved_by = ''
        remote_reply_id = ''
        err = ''

        by_trust = decision['decision'] == 'meczup_approved'
        owner_reason = '' if by_trust else decision.get('reason', '')
        if by_trust:
            approved_by = ('Meczup + Sosyal Medya Koordinatörü (denetim)' if content_type == 'yorum_rutin'
                           else 'Meczup (güven: ' + trust_info.get('label', '') + ')')
            state, remote_reply_id, err = _send_reply(db, data_dir, row, reply_text, send_live=send_live, token=token,
                                                      http_call=http_call) if send_live else ('meczup_approved', '', '')
            if state != 'reply_error':
                auto_replied.append(cid)
        else:
            pending.append(cid)

        db.execute(
            '''UPDATE live_comments SET draft_reply=?,state=?,approved_by=?,remote_reply_id=?,error=?,updated=?,
                 trust_unit=?,owner_reason=?,auto_by_trust=? WHERE id=?''',
            (reply_text, state, approved_by, remote_reply_id, err, studio.stamp(),
             trust_info.get('unit', ''), owner_reason, 1 if by_trust else 0, cid),
        )
        audit = ' · denetim: her zaman onay listesi temiz, hassasiyet normal' if by_trust else ''
        autonomy_policy.log_decision(
            db, 'comment_reply', decision['tier'], decision['decision'],
            detail=f'{platform}/{cat}: {body[:120]}{audit}',
        )
        if by_trust:
            trust_system.record(db, domain='comment', subject_kind='comment', subject_id=cid, outcome='auto',
                                unit=trust_info.get('unit', ''), room='social', agent='Sosyal Medya Koordinatörü',
                                note=decision.get('reason', ''))
        added.append(dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone()))
    return {'added': added, 'auto_replied': auto_replied, 'pending_approval': pending, 'waiting_model': waiting}


def _send_reply(db, data_dir, row, reply_text, *, send_live=True, token='', http_call=None):
    """Yanıtı kilit tutmadan gönderir. Döner: (durum, uzak kimlik, hata). Önce "yarıda kaldı" yazılır: süreç tam bu
    anda kapanırsa yanıt ikinci kez gönderilmez."""
    leak = autonomy_policy.check_sealed_book_leak(db, '', reply_text)  # A11: yanıt da kamuya çıkar
    if leak['blocked']:
        return 'reply_error', '', leak['reason'][:300]
    provider = social_accounts.PROVIDER_BY_PLATFORM.get(row['platform'], row['platform'].lower())
    db.execute("UPDATE live_comments SET draft_reply=?,state='reply_error',error=?,updated=? WHERE id=?",
               (reply_text, SENDING, studio.stamp(), row['id']))
    db.commit()
    if not token:
        try:
            token, _ = social_accounts.get_valid_token(db, data_dir, provider, row['account_id'])
        except (ValueError, RuntimeError) as exc:
            return 'meczup_approved', '', str(exc)[:300]
        db.commit()
    try:
        return 'replied', send_remote_reply(provider, row['account_id'], token, row['remote_comment_id'], reply_text,
                                            http_call=http_call), ''
    except Exception as exc:
        return 'reply_error', '', str(exc)[:300]


def decide_comment(db, data_dir, data, *, send_live=False, http_call=None):
    """Owner approves (+ sends), edits, or dismisses a pending comment reply (tablet or phone)."""
    cid = studio.field(data, 'id', 32)
    decision = studio.field(data, 'decision', 20)
    reply_text = studio.field(data, 'reply', 1000, False) or studio.field(data, 'reply_text', 1000, False)
    row = db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone()
    if not row:
        raise ValueError('Yorum kaydı bulunamadı.')
    now_iso = studio.stamp()
    row_d = dict(row)

    def _ledger(outcome):
        trust_system.record(
            db, domain='comment', subject_kind='comment', subject_id=cid, outcome=outcome,
            unit=row_d.get('trust_unit', ''), room='social', agent='Sosyal Medya Koordinatörü',
            minutes=trust_system.minutes_between(row_d['created']),
            eligible=trust_system.counts_for_trust(row_d.get('owner_reason', '')))

    if decision == 'undo':
        return undo_comment(db, cid)
    if decision in ('dismiss', 'approve') and row['state'] != 'pending_approval':
        raise ValueError('Bu yorum zaten karara bağlandı.')
    if decision == 'dismiss':
        db.execute("UPDATE live_comments SET state='dismissed',updated=? WHERE id=?", (now_iso, cid))
        _ledger('rejected')
        return dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone())
    if decision == 'approve':
        final_reply = reply_text or row['draft_reply']
        if not final_reply.strip():
            raise ValueError('Yanıt metni boş olamaz.')
        if not db.execute("UPDATE live_comments SET state='approved' WHERE id=? AND state='pending_approval'",
                          (cid,)).rowcount:
            raise ValueError('Bu yorum zaten karara bağlandı.')
        _ledger('edited' if final_reply.strip() != (row['draft_reply'] or '').strip() else 'clean')
        state, remote_id, err = 'approved', '', ''
        if send_live and data_dir is not None:  # A16: gönderirken kilit tutulmaz; gitmezse sonraki turda yeniden denenir
            sent, remote_id, err = _send_reply(db, data_dir, row_d, final_reply, http_call=http_call)
            state = 'replied' if sent == 'replied' else 'approved'
        db.execute(
            "UPDATE live_comments SET draft_reply=?,state=?,approved_by='Sen',remote_reply_id=?,error=?,updated=? WHERE id=?",
            (final_reply, state, remote_id, err, now_iso, cid),
        )
        return dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone())
    raise ValueError('Geçerli karar seç (approve, dismiss, undo).')


def undo_comment(db, cid):
    """S1: Meczup onayıyla giden yanıtı geri alır. Henüz gönderilmediyse onay kutusuna döner;
    gönderildiyse platformdan silmek sahibe kalır. Her durumda bu türde onay sahibe geri gelir."""
    row = db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone()
    if not row:
        raise ValueError('Yorum kaydı bulunamadı.')
    row_d = dict(row)
    auto = row_d['state'] == 'meczup_approved' or (row_d['state'] in ('replied', 'reply_error')
                                                   and row_d['approved_by'] not in ('Sen', ''))
    if not auto:
        raise ValueError('Yalnız Meczup onayıyla giden yanıt geri alınabilir.')
    sent = bool(row_d['remote_reply_id'])
    reason = 'Sahip, Meczup onayıyla giden yorum yanıtını geri aldı.'
    if not sent:
        db.execute("UPDATE live_comments SET state='pending_approval',approved_by='',owner_reason=?,auto_by_trust=0,"
                   "updated=? WHERE id=?", ('Geri alındı: bu türde onay yeniden sende.', studio.stamp(), cid))
    else:
        db.execute("UPDATE live_comments SET auto_by_trust=0,updated=? WHERE id=?", (studio.stamp(), cid))
    trust_system.record(db, domain='comment', subject_kind='comment', subject_id=cid, outcome='undone',
                        unit=row_d.get('trust_unit', ''), room='social', agent='Sosyal Medya Koordinatörü', note=reason)
    revoked = trust_system.negative_signal(db, row_d['trust_unit'], reason=reason, subject_kind='comment',
                                           subject_id=cid) if row_d.get('trust_unit') else None
    result = dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone())
    result['undo'] = {
        'sent': sent,
        'trust_revoked': revoked['label'] if revoked else '',
        'message': ('Yanıt gönderilmişti; platformdan ayrıca silmen gerekir. ' if sent else
                    'Yanıt gönderilmeden durduruldu ve onay kutuna döndü. ') +
                   (f"“{revoked['label']}” için onay yeniden sende." if revoked else ''),
    }
    return result


# ADR-079: okuma her dakika değil. X okumayı gönderi başına ücretlendirir, Meta saatlik sayar.
OKUMA_ARASI = {'x': timedelta(hours=1)}
OKUMA_ARASI_GENEL = timedelta(minutes=15)
SOYLE = 3  # üst üste bu kadar okunamayınca Meczup nedenini bir kez söyler


def okuma_durumu(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='yorum_okuma'").fetchone():
        return []
    return [dict(r) for r in db.execute('SELECT o.* FROM yorum_okuma o JOIN social_accounts a ON a.platform=o.platform AND a.account_id=o.account_id '
                                        'WHERE a.connected=1 ORDER BY o.platform')]


def _okundu_mu(database, acc, now):
    with database() as db:
        row = db.execute('SELECT checked FROM yorum_okuma WHERE platform=? AND account_id=?', (acc['platform'], acc['account_id'])).fetchone()
    return bool(row) and now - datetime.fromisoformat(row[0]) < OKUMA_ARASI.get(acc['provider'], OKUMA_ARASI_GENEL)


def _okuma_yaz(database, acc, now, exc=None):
    """Okuma sonucu; okunamıyorsa nedeni kalır ve süren nedeni Meczup sohbette bir kez söyler (ağ yoksa susar)."""
    import chain_voice
    import error_log
    from oauth_refresh import ConnectionRequired
    text, note, say = str(exc or ''), '', True
    if exc is not None:
        if isinstance(exc, ConnectionRequired) and not getattr(exc, 'gecici', False):
            note = text[:160]
        elif any(code in text for code in ('401', '402', '403')):
            note = 'hesabın API izni ya da planı yorum okumaya yetmiyor'
        elif '429' in text:
            note = 'platformun okuma sınırı doldu, sonra yeniden denenir'
        else:
            note, say = error_log.plain(exc)[:160], False
    with database() as db:
        old = db.execute('SELECT * FROM yorum_okuma WHERE platform=? AND account_id=?', (acc['platform'], acc['account_id'])).fetchone()
        ust = 0 if exc is None else (old['ust_uste'] if old else 0) + 1
        told = old['soylendi'] if old and exc is not None else ''
        if say and ust >= SOYLE and told != note and db.execute("SELECT 1 FROM sqlite_master WHERE name='meczup_conversation'").fetchone():
            chain_voice.post(db, f"yorum-okuma:{acc['platform']}:{now.date()}", f"{acc['platform']} yorumlarını okuyamıyorum: {note}. Oradaki yorumlara şimdilik sen bak.")
            told = note
        db.execute('INSERT INTO yorum_okuma VALUES(?,?,?,?,?,?,?) ON CONFLICT(platform,account_id) DO UPDATE SET checked=excluded.checked,'
                   'ok=excluded.ok,note=excluded.note,ust_uste=excluded.ust_uste,soylendi=excluded.soylendi',
                   (acc['platform'], acc['account_id'], now.isoformat(timespec='seconds'), int(exc is None), note, ust, told))


def sync_cycle(database, data_dir, *, model_call=None, http_call=None, send_live=True, now=None, aralikli=False):
    """Background cycle: pulls comments across all connected YouTube/X/Instagram/Threads accounts (L21 Ö43)
    AND flushes any queued approved/meczup_approved replies that haven't been delivered yet."""
    summary = {'accounts_checked': 0, 'added': 0, 'auto_replied': 0, 'flushed_approved': 0}
    with database() as db:
        accs = [dict(r) for r in db.execute(
            "SELECT * FROM social_accounts WHERE connected=1 AND provider IN ('youtube','x','instagram','threads')"
        )]
    for acc in accs:
        try:
            with database() as db:
                token, _ = social_accounts.get_valid_token(db, data_dir, acc['provider'], acc['account_id'])
            # 1. Flush any approved / meczup_approved queued replies waiting for live delivery
            if send_live and token:
                with database() as db:
                    queued_replies = [dict(r) for r in db.execute(
                        "SELECT * FROM live_comments WHERE platform=? AND account_id=? "
                        "AND state IN ('approved','meczup_approved') AND remote_reply_id='' ORDER BY updated ASC LIMIT 10",
                        (acc['platform'], acc['account_id']),
                    ).fetchall()]
                for qr in queued_replies:
                    if not (qr.get('draft_reply') or '').strip():
                        continue
                    try:
                        rid = send_remote_reply(
                            acc['provider'], acc['account_id'], token,
                            qr['remote_comment_id'], qr['draft_reply'], http_call=http_call,
                        )
                        with database() as db:
                            db.execute(
                                "UPDATE live_comments SET state='replied',remote_reply_id=?,error='',updated=? WHERE id=?",
                                (rid, studio.stamp(), qr['id']),
                            )
                        summary['flushed_approved'] += 1
                    except Exception as exc:
                        with database() as db:
                            db.execute(
                                "UPDATE live_comments SET error=?,updated=? WHERE id=?",
                                (str(exc)[:300], studio.stamp(), qr['id']),
                            )
            # 2. Fetch fresh remote comments
            okuma = now or datetime.now(timezone.utc)
            fetched = []
            if not aralikli or not _okundu_mu(database, acc, okuma):
                fetched = fetch_remote_comments(acc['provider'], acc['account_id'], token, http_call=http_call)
                _okuma_yaz(database, acc, okuma)
                summary['accounts_checked'] += 1
            if fetched:
                with database() as db:
                    res = ingest_comments(
                        db, data_dir, platform=acc['platform'], account_id=acc['account_id'],
                        items=fetched, model_call=model_call, send_live=send_live,
                        token=token, http_call=http_call,
                    )
                summary['added'] += len(res['added'])
                summary['auto_replied'] += len(res['auto_replied'])
                if res['waiting_model']:
                    continue
            # 3. A16: modelin cevap vermediği yorumlar 10 dakika sonra yeniden yazılır
            if model_call is not None:
                ref = now or datetime.now(timezone.utc)
                cutoff, oldest = ((ref - gap).isoformat(timespec='microseconds') for gap in (WAIT_RETRY, WAIT_DAYS))
                with database() as db:
                    ids = [r['id'] for r in db.execute(
                        'SELECT id FROM live_comments WHERE platform=? AND account_id=? AND state=? AND updated<=? '
                        'AND created>=? ORDER BY created LIMIT 10', (acc['platform'], acc['account_id'], WAITING, cutoff, oldest))]
                    res = _answer_comments(db, data_dir, ids, model_call=model_call, send_live=send_live, token=token,
                                           http_call=http_call)
                summary['auto_replied'] += len(res['auto_replied'])
        except Exception as exc:
            ag = isinstance(exc, OSError) and not isinstance(exc, HTTPError) or getattr(exc, 'gecici', False)  # ağ yok: bir sonraki turda yine denenir
            okuma = now or datetime.now(timezone.utc)
            if aralikli and not ag and not _okundu_mu(database, acc, okuma):
                _okuma_yaz(database, acc, okuma, exc)
            continue
    return summary


def listing(db, *, state='', platform=''):
    clauses, args = [], []
    if state:
        clauses.append('state=?')
        args.append(state)
    if platform:
        clauses.append('platform=?')
        args.append(platform)
    where = (' WHERE ' + ' AND '.join(clauses)) if clauses else ''
    rows = [dict(r) for r in db.execute(f'SELECT * FROM live_comments{where} ORDER BY updated DESC LIMIT 80', args)]
    return {
        'comments': rows,
        'pending_count': sum(1 for r in rows if r['state'] == 'pending_approval'),
        'auto_replied_count': sum(1 for r in rows if r['state'] in ('replied', 'meczup_approved')),
    }
