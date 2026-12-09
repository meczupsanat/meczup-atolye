"""M22 · Kampanya sonucunu ve çıkarımını Meczup yazar, sahip yalnız onaylar (sahip, 9 Aralık 2026; 0 token).

"Ben bir iş verdiğimde sadece sonucu görmek istiyorum." Fırsattan açılan kampanyada Sosyal Medya teslimi onaylanınca:

* Kampanya videosu YouTube'da yayımlandıysa (``company_publications`` → ``publication`` 'Yayımlandı'), brifteki
  dönem (``target`` içinde "7 gün", "2 hafta"…; yoksa 7 gün) dolunca raporlama işçisi bağlı kanaldan ölçümü kendisi
  çeker (yalnız okuma), esere ölçüm olarak yazar ve sonucu + çıkarımı kendisi kurar: hedef sayıyla verildiyse
  gerçekleşenle karşılaştırır (tuttu / kısmen / tutmadı), ölçüt bu rapordan çıkmıyorsa (tutunma gibi) hipotezi
  doğrulanmış saymaz. Video YouTube'da değilse ya da ölçüm üç denemede alınamazsa "veri alınamadı" sonucu yazılır.
* Meczup bunu sohbete tek satır sorar; aynı satır Bugün'e ve telefon Onay'a düşer (``meczup_ihtiyac`` kaydı,
  kind='campaign_result'). Sahibin doğal cevabı: "evet / tamam / teşekkürler" → sonuç esere bağlanır, kampanya
  kapanır · kendi cümlesi → çıkarım onun cümlesiyle bağlanır · "hayır" → bağlanmaz · cevapta tutar varsa
  ("reklama 150 TL harcadım") önce harcama (ya da "gelir") kaydı düşer. Reklam önerisi olan kampanyada soru,
  API'siz harcama tutarını da ister (bilgiyi yalnız sahip bilir).
* Kampanya harcaması/geliri sohbette de söylenebilir (M17-d2 ``kampanya`` türü): ``record_amount``.
Hiçbir yerde model çağrısı, harcama ya da yayın yok.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime, timedelta, timezone

import workspace_tools as studio

DEFAULT_DAYS = 7
MAX_DAYS = 28
MAX_FAILURES = 3
RETRY_HOURS = 6
NO_VIDEO_GRACE_DAYS = 7
NO_ROW_NOTE = 'İzleyicinin geçişe kadar kalma (tutunma) verisi YouTube raporundan alınmıyor.'
_FOLD = str.maketrans('İIıÇçĞğŞşÖöÜüÂâÎîÛû', 'iiiccggssoouuaaiiuu')


def fold(text):
    return ' '.join(str(text or '').translate(_FOLD).lower().split())


def _has(db, table):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS campaign_result_drafts(
        campaign TEXT PRIMARY KEY, need TEXT NOT NULL DEFAULT '', content TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL, failures INTEGER NOT NULL DEFAULT 0, error TEXT NOT NULL DEFAULT '',
        next_check TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL)""")


# ------------------------------------------------------------------ brif okuma (yerel kurallar)

def period_days(target):
    """"İlk 7 günde %60" → 7 · "2 hafta" → 14 · "1 ay" → 28 (rapor penceresi) · yoksa 7."""
    m = re.search(r'(\d{1,3})\s*(gun|hafta|ay)', fold(target))
    if not m:
        return DEFAULT_DAYS
    days = int(m.group(1)) * {'gun': 1, 'hafta': 7, 'ay': 30}[m.group(2)]
    return max(1, min(MAX_DAYS, days))


def target_number(target):
    """Hedefteki sayı (dönem ve yüzde hariç): "7 günde 1.000 izlenme" → 1000 · "%60" → None · "2 bin" → 2000."""
    text = fold(target)
    for m in re.finditer(r'(%\s*)?(\d{1,3}(?:[.\s]\d{3})+|\d+)(?:[,.]\d+)?\s*(bin|k\b)?\s*(%)?\s*(\w*)', text):
        if m.group(1) or m.group(4) or m.group(5).startswith(('gun', 'hafta', 'ay', 'yil', 'saniye')):
            continue
        value = int(re.sub(r'[.\s]', '', m.group(2)))
        if m.group(3):
            value *= 1000
        if value > 0:
            return value
    return None


def metric_kind(metric):
    """Brifteki ölçütün YouTube raporundaki karşılığı ya da None (tutunma, oran, tıklama gibi rapor dışı)."""
    text = fold(metric)
    if any(w in text for w in ('tutun', 'oran', 'yuzde', 'tikla', 'donusum', 'ctr')):
        return None
    if 'abone' in text:
        return 'subscribers'
    if any(w in text for w in ('sure', 'dakika', 'saat')):
        return 'minutes'
    if any(w in text for w in ('izlen', 'goruntulen', 'erisim', 'gosterim')):
        return 'views'
    return None


LABELS = {'views': 'izlenme', 'minutes': 'izlenme süresi (dk)', 'subscribers': 'net abone'}


def _num(value):
    return f'{int(value):,}'.replace(',', '.')


def _measure(metrics, kind):
    if kind == 'views':
        return metrics.get('views', 0)
    if kind == 'minutes':
        return metrics.get('estimatedMinutesWatched', 0)
    return metrics.get('subscribersGained', 0) - metrics.get('subscribersLost', 0)


def _short(text, limit=80):
    text = ' '.join(str(text or '').split())
    return text[:limit].rstrip() + ('…' if len(text) > limit else '')


def compose(brief, *, metrics=None, video_url='', end='', reason=''):
    """Ölçümden sonuç + çıkarım (yerel, 0 token). ``metrics`` yoksa veri alınamadı sonucu; ``reason`` nedenidir."""
    observed = datetime.now(timezone(timedelta(hours=3))).date().isoformat()
    hypothesis = _short(brief.get('hypothesis'), 90)
    opening = _short(brief.get('opening'), 70)
    if metrics is None:
        limitation = (reason or 'Ölçüm alınamadı.')[:500]
        lesson = (f'Ölçüm alınamadığı için “{hypothesis}” hipotezi doğrulanmış sayılmaz. Sonraki denemede video '
                  'YouTube’a da çıkarsa sonucu kendim ölçerim.')
        return {'available': False, 'value': '', 'url': '', 'observed': observed,
                'limitation': limitation[:700], 'lesson': lesson[:1000]}
    gained, lost = metrics.get('subscribersGained', 0), metrics.get('subscribersLost', 0)
    value = (f"{_num(metrics.get('views', 0))} izlenme · {_num(metrics.get('estimatedMinutesWatched', 0))} dk izlenme "
             f"süresi · +{_num(gained)}/−{_num(lost)} abone" + (f' ({end} tarihine kadar)' if end else ''))[:180]
    kind = metric_kind(brief.get('metric'))
    target = target_number(brief.get('target'))
    if kind and target:
        actual = _measure(metrics, kind)
        pct = round(actual * 100 / target)
        label = LABELS[kind]
        if pct >= 100:
            lesson = (f'Hipotez tuttu: {label} hedefin %{pct}’i ({_num(actual)}/{_num(target)}). '
                      f'“{opening}” açılışı sonraki denemede korunsun, kitle genişletilebilir.')
        elif pct >= 50:
            lesson = (f'Kısmen tuttu: {label} hedefin %{pct}’i ({_num(actual)}/{_num(target)}). Sonraki denemede '
                      'aynı hipotez kitle ya da açılış değiştirilerek yeniden sınansın.')
        else:
            lesson = (f'Tutmadı: {label} hedefin yalnız %{pct}’i ({_num(actual)}/{_num(target)}). '
                      f'“{opening}” açılışı tekrarlanmasın; farklı bir açılış ve kitle denensin.')
    else:
        lesson = (f'Hedef ölçüt (“{_short(brief.get("metric"), 60)}”) bu YouTube raporundan sayıyla çıkmıyor; '
                  f'“{hypothesis}” hipotezi doğrulanmış sayılmaz. Bu sonuç sonraki kampanyanın taban değeri olsun.')
    return {'available': True, 'value': value, 'url': video_url, 'observed': observed,
            'limitation': NO_ROW_NOTE, 'lesson': lesson[:1000]}


# ------------------------------------------------------------------ adaylar

def _final_job(db, campaign):
    return db.execute("""SELECT j.id,j.state,j.work FROM company_jobs j JOIN company_job_steps s ON s.job=j.id
        JOIN opportunity_campaigns o ON o.workflow=s.plan WHERE o.campaign=? AND s.step=3""", (campaign,)).fetchone()


def _published_video(db, job):
    """Kampanyanın Sosyal Medya teslimiyle yayımlanan YouTube videosu: (hesap, video, url, yayım zamanı) ya da None."""
    import youtube_test
    for row in db.execute("""SELECT p.id,p.account,p.result,p.created FROM publication p
            JOIN company_publications cp ON cp.publication=p.id
            WHERE cp.company_job=? AND p.platform='YouTube' AND p.status='Yayımlandı' ORDER BY p.created DESC""", (job,)):
        try:
            video = youtube_test.video_id(row['result'] or '')
        except (ValueError, TypeError):
            continue
        if not video:
            continue
        when = db.execute("SELECT MAX(created) FROM publication_history WHERE publication=? AND status='Yayımlandı'",
                          (row['id'],)).fetchone()[0] or row['created']
        return {'account': row['account'], 'video': video, 'url': row['result'], 'published': when}
    return None


def _approved_at(db, job):
    row = db.execute('SELECT MAX(created) FROM company_events WHERE subject=?', (job,)).fetchone()
    return row[0] if row and row[0] else studio.stamp()


def _parse(stamp):
    value = datetime.fromisoformat(str(stamp))
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def candidates(db, now=None):
    """Sonucu yazılmaya hazır kampanyalar (Sosyal Medya onaylı, sonuç yok, Meczup henüz sormadı, dönem doldu)."""
    if not (_has(db, 'opportunity_campaigns') and _has(db, 'campaign_briefs')):
        return []
    initialize(db)
    now = now or datetime.now(timezone.utc)
    out = []
    for row in db.execute("""SELECT c.id,c.work,c.title,c.status,b.content FROM campaigns c
            JOIN campaign_briefs b ON b.campaign=c.id JOIN opportunity_campaigns o ON o.campaign=c.id
            WHERE c.status IN ('Plan onaylandı','Kapandı')
              AND NOT EXISTS (SELECT 1 FROM campaign_learnings l WHERE l.campaign=c.id)""").fetchall():
        draft = db.execute('SELECT * FROM campaign_result_drafts WHERE campaign=?', (row['id'],)).fetchone()
        if draft and draft['state'] != 'measuring':
            continue
        if draft and draft['next_check'] and _parse(draft['next_check']) > now:
            continue
        final = _final_job(db, row['id'])
        if not final or final['state'] not in ('Onaylandı', 'Devredildi'):
            continue
        if 'marketing' not in json.loads(studio.work_row(db, row['work'])['rooms']):
            continue
        brief = json.loads(row['content'])
        days = period_days(brief.get('target'))
        video = _published_video(db, final['id'])
        start = _parse(video['published']) if video else _parse(_approved_at(db, final['id']))
        ready = start + timedelta(days=days + (1 if video else NO_VIDEO_GRACE_DAYS))
        if now < ready:
            continue
        out.append({'campaign': row['id'], 'work': row['work'], 'title': row['title'], 'brief': brief,
                    'video': video, 'failures': draft['failures'] if draft else 0})
    return out


# ------------------------------------------------------------------ döngü (raporlama işçisi)

def _spent(db, campaign):
    return db.execute("SELECT COALESCE(SUM(amount),0) FROM campaign_events WHERE campaign=? AND kind!='Gelir kaydı'",
                      (campaign,)).fetchone()[0]


def _upsert(db, campaign, **fields):
    now = studio.stamp()
    db.execute("INSERT OR IGNORE INTO campaign_result_drafts(campaign,state,created,updated) VALUES(?,'measuring',?,?)",
               (campaign, now, now))
    if fields:
        sets = ','.join(f'{k}=?' for k in fields)
        db.execute(f'UPDATE campaign_result_drafts SET {sets},updated=? WHERE campaign=?',
                   (*fields.values(), now, campaign))


def _ask(db, item, content):
    import chain_voice
    import meczup_ihtiyac
    meczup_ihtiyac.initialize(db)
    need = studio.identifier()
    title = _short(item['title'].removeprefix('Fırsat · '), 70)
    summary = content['value'] if content['available'] else 'veri alınamadı'
    text = f'“{title}” kampanya sonucu: {summary}'[:300]
    why = '' if content['available'] else f' ({content["limitation"].rstrip(".")})'
    question = (f'“{title}” kampanyasının sonucu: {summary}{why}. Çıkarım: {content["lesson"]} Esere böyle bağlayayım mı?')
    if item['brief'].get('budget') and not _spent(db, item['campaign']):
        question += ' Reklama harcadıysan tutarını da yaz.'
    now = studio.stamp()
    db.execute("INSERT INTO run_needs(id,kind,run,work,room,agent,text,conversation,state,created,updated) "
               "VALUES(?,'campaign_result',?,?,'marketing','Kampanya Stratejisti',?,'meczup','waiting',?,?)",
               (need, item['campaign'], item['work'], text, now, now))
    notice = chain_voice.say(db, 'meczup', f'kampanya-sonuc:{item["campaign"]}', question)
    db.execute('UPDATE run_needs SET notice=? WHERE id=?', (notice, need))
    _upsert(db, item['campaign'], state='asked', need=need, content=json.dumps(content, ensure_ascii=False))
    return need


def cycle(database, youtube, stop=None, now=None):
    """Raporlama işçisi turu: hazır kampanyaların ölçümünü çeker (yalnız okuma), sonucu yazar, Meczup sorar."""
    with database() as db:
        items = candidates(db, now)
    asked = 0
    for item in items[:3]:
        if stop is not None and stop.is_set():
            break
        report, reason = None, ''
        video = item['video']
        account = youtube.account() if youtube is not None else None
        if not video:
            reason = 'Kampanya videosu YouTube’da yayımlanmadı; bu mecradan ölçümü henüz kendim çekemiyorum.'
        elif not account or account.get('id') != video['account']:
            reason = 'Videonun YouTube kanalı bağlı değil; ölçüm çekilemedi.'
        else:
            try:
                report = youtube.analytics(video['account'], video['video'])
            except Exception as exc:  # ağ/yetki: yeniden dene, üçüncüde veri yok sonucu
                reason = 'YouTube ölçümü alınamadı: ' + str(exc)[:200]
            else:
                if not report.get('metrics'):
                    report, reason = None, 'YouTube raporunda bu video için henüz satır yok.'
        with database() as db:
            db.execute('BEGIN IMMEDIATE')
            initialize(db)
            still = [c for c in candidates(db, now) if c['campaign'] == item['campaign']]
            if not still:
                continue
            if report is None and video and item['failures'] + 1 < MAX_FAILURES:
                retry = (now or datetime.now(timezone.utc)) + timedelta(hours=RETRY_HOURS)
                _upsert(db, item['campaign'], failures=item['failures'] + 1, error=reason[:300],
                        next_check=retry.isoformat(timespec='microseconds'))
                continue
            if report is not None:
                import work_reporting
                work_reporting.save_measurement(db, item['work'], video['video'], report)
                content = compose(item['brief'], metrics=report['metrics'], video_url=video['url'], end=report['end'])
            else:
                content = compose(item['brief'], reason=reason)
            _ask(db, item, content)
            asked += 1
    return asked


# ------------------------------------------------------------------ sahibin cevabı

def live(db, need):
    """Bekleyen kampanya sorusu hâlâ geçerli mi (taslak soruldu, sonuç henüz bağlanmadı)."""
    if need['state'] != 'waiting' or not _has(db, 'campaign_result_drafts'):
        return False
    draft = db.execute('SELECT state,need FROM campaign_result_drafts WHERE campaign=?', (need['run'],)).fetchone()
    if not draft or draft['state'] != 'asked' or draft['need'] != need['id']:
        return False
    return not db.execute('SELECT 1 FROM campaign_learnings WHERE campaign=?', (need['run'],)).fetchone()


def title(db, campaign):
    row = db.execute('SELECT title FROM campaigns WHERE id=?', (campaign,)).fetchone()
    return _short((row[0] if row else '').removeprefix('Fırsat · '), 70) or 'kampanya'


_AMOUNT = re.compile(r'(\d{1,10}(?:[.,]\d{1,2})?)\s*(tl|lira|₺|try|usd|dolar|\$|eur|euro|avro|€)?')
_CURRENCY = {'tl': 'TRY', 'lira': 'TRY', '₺': 'TRY', 'try': 'TRY', 'usd': 'USD', 'dolar': 'USD', '$': 'USD',
             'eur': 'EUR', 'euro': 'EUR', 'avro': 'EUR', '€': 'EUR'}
_MONEY_WORD = re.compile(r'harca|reklam|odedim|verdim|gelir|kazan|tahsil|sponsor')
_NO_SPEND = re.compile(r'(harca\w*|reklam\w*)\s+(yok|yapmadim|vermedim|olmadi)|harcamadim|reklam vermedim|'
                       r'para (harcamadim|vermedim)')
_YES = re.compile(r'^(evet|olur|tamam|onayla\w*|onay|dogru|uygun|aynen|bagla|kaydet|ekle|tesekkur\w*|sagol\w*|'
                  r'guzel|harika|super|peki|ok|okey|tabii|tabi|elbette)\b')
_DENY = re.compile(r'^(hayir|yok|istemiyorum|bagla?ma|kaydetme|ekleme|vazgec|bos ?ver|olmasin|sil)\b')
_FIX = re.compile(r'^(duzelt\w*|duzeltme|cikarim|ders|sonuc)\s*[:\-–—]?\s*')


def money(text):
    """Cevaptaki tutar: (tür, kuruş, para birimi|None) ya da None. "150 TL harcadım" → ('spend', 15000, 'TRY')."""
    low = fold(text)
    if not _MONEY_WORD.search(low) or _NO_SPEND.search(low):
        return None
    m = _AMOUNT.search(low.replace('₺', ' tl'))
    if not m:
        return None
    from decimal import Decimal
    cents = int(Decimal(m.group(1).replace(',', '.')) * 100)
    if cents <= 0:
        return None
    kind = 'revenue' if re.search(r'gelir|kazan|tahsil|sponsor', low) else 'spend'
    return kind, cents, _CURRENCY.get(m.group(2) or '')


def _event(db, campaign, kind, note, cents):
    """Kampanya harcama/gelir kaydı (sahibin sözü); kimliği döner. Plan aşımı da kaydedilir, para harcanmaz."""
    row = db.execute('SELECT budget FROM campaigns WHERE id=?', (campaign,)).fetchone()
    if kind == 'revenue':
        label = 'Gelir kaydı'
    else:
        label = 'Bütçe aşımı · Harcama kaydı' if _spent(db, campaign) + cents > row['budget'] else 'Harcama kaydı'
    identity = studio.identifier()
    db.execute('INSERT INTO campaign_events VALUES (?,?,?,?,?,?)',
               (identity, campaign, label, note[:1000], cents, studio.stamp()))
    return identity


def _money_line(db, campaign, found, note):
    kind, cents, currency = found
    row = db.execute('SELECT currency FROM campaigns WHERE id=?', (campaign,)).fetchone()
    if currency and currency != row['currency']:
        raise ValueError(f'Bu kampanya {row["currency"]} ile tutuluyor; tutarı {row["currency"]} olarak yazar mısın?')
    _event(db, campaign, kind, note, cents)
    amount = f'{cents / 100:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return f'{"gelir" if kind == "revenue" else "harcama"} {amount} {row["currency"]}'


def approve(database, need_id, *, lesson='', message='', via='sohbet'):
    """Sahibin onayı (ya da düzeltmesi): sonuç esere bağlanır, kampanya kapanır. Döner: tek satır."""
    import meczup_ihtiyac
    import opportunity_campaigns
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        need = db.execute("SELECT * FROM run_needs WHERE id=? AND kind='campaign_result'", (need_id,)).fetchone()
        if not need or not live(db, dict(need)):
            raise ValueError('Bu kampanya sonucu artık onay beklemiyor.')
        need = dict(need)
        campaign = need['run']
        content = json.loads(db.execute('SELECT content FROM campaign_result_drafts WHERE campaign=?',
                                        (campaign,)).fetchone()[0])
        extra = ''
        found = money(message) if message else None
        if found:
            extra = _money_line(db, campaign, found, 'Sahip (' + via + '): ' + ' '.join(message.split())[:300])
        if lesson:
            content['lesson'] = ' '.join(lesson.split())[:1000]
        opportunity_campaigns.save_result(db, {**content, 'campaign': campaign, 'request_id': need_id})
        status = db.execute('SELECT status FROM campaigns WHERE id=?', (campaign,)).fetchone()[0]
        if status == 'Plan onaylandı':
            import marketing
            db.execute("UPDATE campaigns SET status='Kapandı' WHERE id=?", (campaign,))
            marketing.event(db, campaign, 'Kapandı', 'Sonuç esere bağlandı (Meczup yazdı, sahip onayladı).')
        _upsert(db, campaign, state='approved', content=json.dumps(content, ensure_ascii=False))
        meczup_ihtiyac._finish(db, need, 'answered', message or 'onay')
        name = title(db, campaign)
    head = f'“{name}” sonucunu ' + ('senin cümlenle ' if lesson else '') + 'esere bağladım, kampanyayı kapattım'
    return head + (f'; {extra} de kayda geçti.' if extra else '.')


def decline(database, need_id, *, via='sohbet'):
    import meczup_ihtiyac
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        initialize(db)
        need = db.execute("SELECT * FROM run_needs WHERE id=? AND kind='campaign_result'", (need_id,)).fetchone()
        if not need or not live(db, dict(need)):
            raise ValueError('Bu kampanya sonucu artık onay beklemiyor.')
        need = dict(need)
        _upsert(db, need['run'], state='declined')
        meczup_ihtiyac._finish(db, need, 'declined')
        name = title(db, need['run'])
    return f'Tamam, “{name}” sonucunu esere bağlamadım.'


def reply(database, need_id, text, *, via='sohbet', youtube=None):
    """Sohbette ya da Bugün'de sahibin doğal cevabı → tek satır (0 token)."""
    raw = ' '.join(str(text or '').split())
    low = fold(raw)
    if not low:
        return approve(database, need_id, via=via)
    if _NO_SPEND.search(low):
        return approve(database, need_id, via=via)
    if _DENY.match(low) and not money(raw) and len(low.split()) <= 8:
        return decline(database, need_id, via=via)
    if _YES.match(low) or money(raw):
        return approve(database, need_id, message=raw if money(raw) else '', via=via)
    fixed = _FIX.sub('', raw, count=1).strip() if _FIX.match(low) else raw
    if len(fixed.split()) < 3:
        return 'Çıkarımı nasıl yazayım? Kendi cümlenle söylemen yeter.'
    return approve(database, need_id, lesson=fixed, via=via)


# ------------------------------------------------------------------ M17-d2: sohbette harcama / gelir

def record_amount(db, work, content):
    """"harcama 150 TL" / "gelir 300" (+ varsa kampanya adı) → (cevap, geri alma). Eserin açık kampanyasına yazılır."""
    found = money(content) or money('harcama ' + content)
    if not found:
        return 'Tutarı anlayamadım; kaç lira olduğunu yazar mısın?', None
    rows = [dict(r) for r in db.execute("SELECT id,title,currency FROM campaigns WHERE work=? AND "
                                        "status='Plan onaylandı' ORDER BY created DESC", (work,))]
    if not rows:
        return 'Bu eserde açık (planı onaylı) bir kampanya yok; tutarı hangi kampanyaya yazayım?', None
    low = fold(content)
    named = [r for r in rows if any(len(w) > 3 and w in low for w in fold(r['title'].removeprefix('Fırsat · ')).split())]
    if len(named) == 1:
        target = named[0]
    elif len(rows) == 1:
        target = rows[0]
    else:
        names = '; '.join(f'{i}) {_short(r["title"].removeprefix("Fırsat · "), 50)}' for i, r in enumerate(rows[:5], 1))
        return f'Birden çok açık kampanya var: {names}. Hangisine yazayım?', None
    kind, cents, currency = found
    if currency and currency != target['currency']:
        return f'Bu kampanya {target["currency"]} ile tutuluyor; tutarı {target["currency"]} olarak yazar mısın?', None
    identity = _event(db, target['id'], kind, 'Sahip (sohbet): ' + ' '.join(str(content).split())[:300], cents)
    amount = f'{cents / 100:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    label = 'gelir' if kind == 'revenue' else 'harcama'
    return (f'“{_short(target["title"].removeprefix("Fırsat · "), 60)}” kampanyasına {label} olarak {amount} '
            f'{target["currency"]} yazdım.', {'kind': 'campaign_event', 'id': identity})


def card_state(db, campaign):
    """Kampanya kartında tek satır (Meczup'un durumu)."""
    if not _has(db, 'campaign_result_drafts'):
        return ''
    draft = db.execute('SELECT state,content,error FROM campaign_result_drafts WHERE campaign=?', (campaign,)).fetchone()
    if not draft:
        return ''
    if draft['state'] == 'asked':
        return 'Meczup sonucu yazdı, onayını bekliyor (Bugün ve sohbette).'
    if draft['state'] == 'measuring' and draft['error']:
        return 'Meczup ölçümü yeniden deneyecek: ' + draft['error'][:160]
    if draft['state'] == 'declined':
        return 'Meczup’un yazdığı sonuç bağlanmadı.'
    return ''
