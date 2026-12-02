"""GEL-025 (K9 + K4 + K10): Live Platform Comment Sync & Rule-Based Meczup Replies.

Pulls real audience comments from connected YouTube, X, and Instagram accounts
(multi-account aware via `social_accounts`), classifies each comment:
- `routine`: greetings, thanks, warm compliments -> drafted in Meczup's voice;
  if K4 `auto_reply_routine_comments` is enabled, approved & sent by Meczup!
- `question`: audience questions -> drafted and queued for owner approval.
- `sensitive`: political, criticism, copyright, business/collab inquiries ->
  NEVER auto-sent; always queued for owner approval (on tablet or phone).
"""
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

import autonomy_policy
from oauth_refresh import NoRedirect
import social_accounts
import workspace_tools as studio

ROUTINE_CUES = (
    'harika', 'müthiş', 'muhteşem', 'çok güzel', 'cok guzel', 'eline sağlık',
    'eline saglik', 'ağzına sağlık', 'agzina saglik', 'teşekkür', 'tesekkur',
    'tebrik', 'bravo', 'sevdim', 'bayıldım', 'selam', 'merhaba', 'başarılar',
    'basarilar', 'yüreğine sağlık', 'kalemine sağlık', 'efsane', 'güzel olmuş',
    'beautiful', 'amazing', 'love this', 'great', 'awesome', 'thank you', '👏', '❤️', '🔥',
)

QUESTION_CUES = ('?', 'ne zaman', 'nasıl', 'nasil', 'nerede', 'hangi', 'neden', 'kim', 'when', 'how', 'where', 'what')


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
      CREATE INDEX IF NOT EXISTS live_comments_state ON live_comments(state, updated DESC);
    ''')


def classify_comment(body):
    text = (body or '').strip()
    sens, hits = autonomy_policy.detect_sensitivity(text)
    if sens == 'sensitive':
        return 'sensitive', 'sensitive', hits
    low = text.lower().replace('i\u0307', 'i')
    if any(q in low for q in QUESTION_CUES):
        return 'question', 'normal', []
    if len(text) <= 180 and any(c in low for c in ROUTINE_CUES):
        return 'routine', 'normal', []
    return ('question' if len(text) > 180 else 'routine'), 'normal', []


def draft_meczup_reply(platform, author, body, category, *, model_call=None):
    if model_call is not None:
        prompt = (
            "Sen Meczup Sanat'ın samimi, sade, içten karakterisin. Bir dinleyici/izleyici yorumuna kısa, "
            "yapmacık olmayan, insanca ve 1–2 cümlelik bir yanıt yaz.\n"
            f"Platform: {platform} · Yorumcu: {author or 'Dinleyici'} · Tür: {category}\n"
            f"Yorum: {body[:600]}\n"
            "Yalnız yanıt metnini döndür (tırnak ya da açıklama ekleme)."
        )
        try:
            ans = (model_call(prompt) or '').strip()
            if ans:
                return ans[:600]
        except Exception:
            pass
    who = f'{author}, ' if author and len(author) <= 32 else ''
    if category == 'routine':
        return f'{who}çok teşekkürler, kulak ve gönül verdiğin için sağ olasın.'
    if category == 'question':
        return f'{who}güzel sorun için teşekkürler — yakında bununla ilgili ayrıntılı bir paylaşım yapacağız.'
    return f'{who}düşünceni paylaştığın için teşekkürler, dikkatle not aldık.'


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
    """Fetch recent comments/mentions from YouTube, X, or Instagram."""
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
    raise ValueError('Bu platform için yorum yanıtı desteklenmiyor.')


def ingest_comments(db, data_dir, *, platform, account_id, items, model_call=None,
                    send_live=False, token='', http_call=None):
    """Store fetched comments, draft Meczup replies, and apply K4 rule-based auto-reply."""
    provider = social_accounts.PROVIDER_BY_PLATFORM.get(platform, platform.lower())
    now_iso = studio.stamp()
    added, auto_replied, pending = [], [], []

    for item in items:
        rcid = str(item.get('remote_comment_id') or item.get('id') or '').strip()[:120]
        body = str(item.get('body') or '').strip()[:1500]
        if not rcid or not body:
            continue
        if db.execute(
            'SELECT 1 FROM live_comments WHERE platform=? AND account_id=? AND remote_comment_id=?',
            (platform, account_id, rcid),
        ).fetchone():
            continue
        author = str(item.get('author') or '').strip()[:100]
        parent_id = str(item.get('parent_post_id') or '').strip()[:120]
        cat, sens, _ = classify_comment(body)
        reply_text = draft_meczup_reply(platform, author, body, cat, model_call=model_call)

        policy_kind = 'routine_comment_reply' if cat == 'routine' else 'sensitive_comment_reply'
        decision = autonomy_policy.classify_action(db, policy_kind, text=body, sensitivity=sens)

        cid = studio.identifier()
        state = 'pending_approval'
        approved_by = ''
        remote_reply_id = ''
        err = ''

        if decision['decision'] == 'meczup_approved':
            approved_by = 'Meczup (K4 kuralı)'
            eff_token = token
            if send_live and not eff_token:
                try:
                    eff_token, _ = social_accounts.get_valid_token(db, data_dir, provider, account_id)
                except (ValueError, RuntimeError):
                    eff_token = ''
            if send_live and eff_token:
                try:
                    remote_reply_id = send_remote_reply(provider, account_id, eff_token, rcid, reply_text, http_call=http_call)
                    state = 'replied'
                    auto_replied.append(cid)
                except Exception as exc:
                    state = 'reply_error'
                    err = str(exc)[:300]
            else:
                state = 'meczup_approved'
                auto_replied.append(cid)
        else:
            pending.append(cid)

        db.execute(
            'INSERT INTO live_comments VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (cid, platform, account_id, rcid, parent_id, author, body, cat, sens,
             reply_text, state, approved_by, remote_reply_id, err, now_iso, now_iso),
        )
        autonomy_policy.log_decision(
            db, 'comment_reply', decision['tier'], decision['decision'],
            detail=f'{platform}/{cat}: {body[:120]}',
        )
        added.append(dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone()))
    return {'added': added, 'auto_replied': auto_replied, 'pending_approval': pending}


def decide_comment(db, data_dir, data, *, send_live=False, http_call=None):
    """Owner approves (+ sends), edits, or dismisses a pending comment reply (tablet or phone)."""
    cid = studio.field(data, 'id', 32)
    decision = studio.field(data, 'decision', 20)
    reply_text = studio.field(data, 'reply', 1000, False) or studio.field(data, 'reply_text', 1000, False)
    row = db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone()
    if not row:
        raise ValueError('Yorum kaydı bulunamadı.')
    now_iso = studio.stamp()
    if decision == 'dismiss':
        db.execute("UPDATE live_comments SET state='dismissed',updated=? WHERE id=?", (now_iso, cid))
        return dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone())
    if decision == 'approve':
        final_reply = reply_text or row['draft_reply']
        if not final_reply.strip():
            raise ValueError('Yanıt metni boş olamaz.')
        state = 'approved'
        remote_id = ''
        err = ''
        if send_live and data_dir is not None:
            provider = social_accounts.PROVIDER_BY_PLATFORM.get(row['platform'], row['platform'].lower())
            try:
                tok, _ = social_accounts.get_valid_token(db, data_dir, provider, row['account_id'])
                remote_id = send_remote_reply(provider, row['account_id'], tok, row['remote_comment_id'], final_reply, http_call=http_call)
                state = 'replied'
            except Exception as exc:
                err = str(exc)[:300]
                state = 'approved'
        db.execute(
            "UPDATE live_comments SET draft_reply=?,state=?,approved_by='Sen',remote_reply_id=?,error=?,updated=? WHERE id=?",
            (final_reply, state, remote_id, err, now_iso, cid),
        )
        return dict(db.execute('SELECT * FROM live_comments WHERE id=?', (cid,)).fetchone())
    raise ValueError('Geçerli karar seç (approve, dismiss).')


def sync_cycle(database, data_dir, *, model_call=None, http_call=None, send_live=True):
    """Background cycle: pulls comments across all connected YouTube/X/Instagram accounts
    AND flushes any queued approved/meczup_approved replies that haven't been delivered yet."""
    summary = {'accounts_checked': 0, 'added': 0, 'auto_replied': 0, 'flushed_approved': 0}
    with database() as db:
        accs = [dict(r) for r in db.execute(
            "SELECT * FROM social_accounts WHERE connected=1 AND provider IN ('youtube','x','instagram')"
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
            fetched = fetch_remote_comments(acc['provider'], acc['account_id'], token, http_call=http_call)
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
        except Exception:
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
