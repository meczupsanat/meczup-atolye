"""L19 (Ö41, Ö42, Ö58): bütün bağlantılar tek pencerede, durumu Atölye kendisi bilir.

- Tek yol: her platform için tek "Bağla" (OAuth). Google'ın "Bağla"sı L3'te ``dis_servisler.google_connect``;
  burada yalnız ona yönlendirilir. Öteki platformlarda aynı kalıp: geliştirici uygulamasının istemci kimliği
  bir kez sorulur, kasada hatırlanır, sonrası tek dokunuş. Odaya ikinci hesap da aynı "Bağla" ile (oda seçilir).
- Ham belirteç formları, OAuth istemci formu ve MCP adres/OAuth formları ekranda "elle yap"ın arkasında kalır.
- Durum elle doldurulmaz: bağlantı kasada mı, hesap hangisi, son çağrı ne zaman ve nasıl bitti — kayıtlardan okunur.
  (Eski "Sağlayıcı durumları" formu bu yüzden kalktı; ``provider_checks`` tablosuna artık yazılmaz.)
"""
import re
from urllib.error import HTTPError

import secret_store
import social_accounts

CLIENTS = 'platform_oauth_clients'  # {provider: {client_id, client_secret}} · kasada, yedeğe girmez
PLATFORMS = ('x', 'instagram', 'tiktok', 'threads')  # YouTube = Google (L3)
NAMES = {'youtube': 'YouTube', 'x': 'X', 'instagram': 'Instagram', 'tiktok': 'TikTok', 'threads': 'Threads'}
CONSOLE = {
    'x': 'X geliştirici portalındaki (developer.x.com) uygulamanın OAuth 2.0 istemci kimliği',
    'instagram': 'Meta geliştirici uygulamanın (developers.facebook.com) uygulama kimliği ve sırrı',
    'tiktok': 'TikTok geliştirici uygulamanın (developers.tiktok.com) istemci anahtarı ve sırrı',
}
# Atölye'nin kendisinin gönderdiği yayınların sonuçlanmış durumları (bekleyen/elle olanlar çağrı sayılmaz).
NOT_CALLED = ('Onay bekliyor', 'Planlandı', 'Elle yayın bekliyor', 'Elle yayımlandı', 'Elle teyit edildi',
              'İptal edildi', 'Düzenlendi', 'Onay süresi doldu', 'Bağlantı bekliyor', 'Yeniden sırada',
              'Yayın saati geçti', 'Kaynak bekliyor', 'Gönderiliyor')


def need_client_line(provider):
    return (f'{NAMES[provider]}’i ilk kez bağlamak için {CONSOLE[provider]} bir kez gerekiyor; '
            'sonra “Bağla” tek dokunuş.')

# 23 (açık not 97): Threads izin ekranı yalnız https adrese döner, tabletteki Atölye'ye dönemez; belirteç Meta'nın kendi sayfasından alınır.
THREADS_LINE = ('Threads’in izin sayfası bu tablete geri dönemiyor; onun yerine belirteç gerekiyor. developers.facebook.com’da '
                'uygulamanı aç → Kullanım alanları → Threads → Ayarlar → Kullanıcı Belirteci Oluşturucu’dan aldığın belirteci '
                'buraya yapıştır, “Bağla”ya yeniden bas. Hesabını kendim bulurum, belirteci de süresi dolmadan yenilerim.')


def _threads(db, folder, token, room):
    token = str(token or '').strip()
    if not token:
        return {'need_token': True, 'line': THREADS_LINE}
    try:
        found = social_accounts._fetch_profile('threads', token[:2000])
    except (OSError, ValueError, KeyError) as exc:
        if isinstance(exc, OSError) and not isinstance(exc, HTTPError):
            raise ValueError('Threads’e ulaşılamadı. İnternet bağlantısını kontrol edip yeniden dene.') from None
        raise ValueError('Threads bu belirteci kabul etmedi. Belirteci yeniden oluşturup olduğu gibi yapıştır.') from None
    return {'connected': True, 'account': social_accounts.save_account(
        db, folder, provider='threads', account_id=found['account_id'], label=found['label'], handle=found['handle'],
        room=room, is_primary=False if room else None, access_token=token[:2000], remember=True)}


def _clients(folder):
    saved = secret_store.get_secret(folder, CLIENTS) or {}
    return saved if isinstance(saved, dict) else {}


def remembered_client(db, folder, provider):
    """Bir kez girilen istemci; yoksa o platformun daha önce bağlanmış hesabının kasadaki istemcisi."""
    if provider == 'youtube':
        import dis_servisler
        return dis_servisler._remembered_client(db, folder)
    saved = _clients(folder).get(provider) or {}
    if saved.get('client_id'):
        return saved
    for (account,) in db.execute('SELECT account_id FROM social_accounts WHERE provider=? ORDER BY updated DESC',
                                 (provider,)):
        sec = secret_store.get_secret(folder, social_accounts.SECRET_NAMESPACE,
                                      key=social_accounts._secret_key(provider, account)) or {}
        if sec.get('client_id'):
            return {'client_id': sec['client_id'], 'client_secret': sec.get('client_secret', '')}
    return {}


def connect(db, folder, provider, *, client_id='', client_secret='', room='', redirect_uri='', token=''):
    """Platformun tek "Bağla"sı. İstemci yoksa ``{'need_client': True, 'line': …}``; varsa izin ekranı adresi."""
    provider = str(provider or '').strip().lower()
    if provider not in NAMES:
        raise ValueError('Bağlanacak platformu seç.')
    room = str(room or '').strip()
    if provider == 'threads':
        return _threads(db, folder, token, room)
    if provider == 'youtube' and not room:
        import dis_servisler  # L3'ün tek "Bağla"sı; burada yeniden yazılmaz
        return dis_servisler.google_connect(db, folder, client_id, client_secret, redirect_uri)
    client_id = str(client_id or '').strip()
    if client_id:
        if not re.fullmatch(r'[A-Za-z0-9._-]{6,200}', client_id):
            raise ValueError('İstemci kimliği geçersiz görünüyor.')
        client = {'client_id': client_id, 'client_secret': str(client_secret or '').strip()[:300]}
        if provider == 'youtube':
            import dis_servisler
            secret_store.put_secret(folder, dis_servisler.GOOGLE_CLIENT, client)
        else:
            clients = _clients(folder)
            clients[provider] = client
            secret_store.put_secret(folder, CLIENTS, clients)
    else:
        client = remembered_client(db, folder, provider)
    if not client.get('client_id'):
        line = need_client_line(provider) if provider != 'youtube' else __import__('dis_servisler').NEED_CLIENT
        return {'need_client': True, 'line': line}
    data = {'provider': provider, 'client_id': client['client_id'], 'client_secret': client.get('client_secret', ''),
            'remember': True, 'room': room}
    if room:
        data['is_primary'] = False
    if redirect_uri:
        data['redirect_uri'] = redirect_uri
    return social_accounts.oauth_start_platform(data)


def _table(db, name):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def _last_publication(db, platform):
    if not _table(db, 'publication'):
        return None
    marks = ','.join('?' * len(NOT_CALLED))
    row = db.execute(f"SELECT status,due FROM publication WHERE platform=? AND mode!='manual' "
                     f"AND status NOT IN ({marks}) ORDER BY due DESC LIMIT 1", (platform, *NOT_CALLED)).fetchone()
    return {'at': row[1], 'note': row[0]} if row else None


def _accounts(db, provider):
    return [{'id': r['id'], 'label': r['label'], 'handle': r['handle'], 'room': r['room'],
             'primary': bool(r['is_primary']), 'error': r['last_error']}
            for r in db.execute('SELECT * FROM social_accounts WHERE provider=? AND connected=1 '
                                'ORDER BY is_primary DESC, updated DESC', (provider,))]


def _row(key, name, state, line='', **extra):
    return {'key': key, 'name': name, 'state': state, 'line': line, **extra}


def _gemini(db, gemini, gemini_paid, gateways):
    last = None
    if _table(db, 'model_usage'):
        r = db.execute("SELECT state,created,purpose FROM model_usage WHERE model LIKE 'gemini%' "
                       "ORDER BY created DESC LIMIT 1").fetchone()
        if r:
            last = {'at': r[1], 'note': ('işlenmedi' if r[0] == 'İşlenmedi' else
                                         'belirsiz' if r[0] == 'Belirsiz' else 'tamam')}
    parts = []
    if gemini:
        parts.append('ücretsiz anahtar')
    if gemini_paid:
        parts.append('ücretli anahtar')
    others = [g for g in gateways if g.get('connected')]
    names = {'local_openai': 'yerel model', 'anthropic': 'Claude', 'openai': 'OpenAI'}
    parts += [names.get(g['provider'], g['provider']) for g in others]
    state = 'bagli' if gemini or gemini_paid or others else 'bagli_degil'
    return _row('model', 'Model · Gemini', state, ' · '.join(parts) if parts else 'anahtar bekliyor',
                last=last, gemini=bool(gemini), gemini_paid=bool(gemini_paid))


def _google(db, folder):
    import dis_servisler
    google = dis_servisler.status(db, folder)
    accounts = _accounts(db, 'youtube')
    if not google['google']:
        state, line = 'bagli_degil', 'YouTube, Drive yedeği, Gmail ve takvim tek onayla bağlanır'
    elif google['google_extend']:
        state, line = 'izin', google['google'] + ' · eksik izin var (bir kez genişlet)'
    else:
        state, line = 'bagli', google['google']
    errors = [a['error'] for a in accounts if a['error']]
    if errors:
        state, line = 'hata', (google['google'] or 'Google') + ' · ' + errors[0]
    if accounts:  # L21 (soru 5): YouTube ajanının getirdiği gündem
        import platform_gundem
        agenda = platform_gundem.status_line(db, 'YouTube')
        line += (' · ' + agenda) if agenda else ''
    last = _last_publication(db, 'YouTube')
    cal = google.get('calendar') or {}
    if cal.get('last') and (not last or cal['last'] > last['at']):
        last = {'at': cal['last'], 'note': 'takvim eşitlendi'}
    return _row('google', 'Google · YouTube, Drive, Gmail, Takvim', state, line, last=last, provider='youtube',
                accounts=accounts, connect=google['google_connect'], extend=google['google_extend'])


def _platform(db, folder, provider):
    accounts = _accounts(db, provider)
    if accounts:
        primary = accounts[0]
        state = 'hata' if primary['error'] else 'bagli'
        line = primary['label'] + (' · ' + primary['error'] if primary['error'] else '')
        if len(accounts) > 1:
            line += f' · +{len(accounts) - 1} oda hesabı'
    else:
        state, line = 'bagli_degil', ''
    if accounts and provider == 'tiktok':  # L21 (Ö43)
        import community_sync
        line += ' · ' + community_sync.TIKTOK_NO_COMMENTS
    if accounts:  # L21 (soru 5): platform ajanının gündemi okunuyor mu, okunamıyorsa neden
        import platform_gundem
        agenda = platform_gundem.status_line(db, NAMES[provider])
        line += (' · ' + agenda) if agenda else ''
    return _row(provider, NAMES[provider], state, line, last=_last_publication(db, NAMES[provider]),
                provider=provider, accounts=accounts,
                client_known=bool(remembered_client(db, folder, provider).get('client_id')))


def _mcp(db, folder):
    import mcp_tools
    rows = []
    servers = mcp_tools.listing(db, folder) if _table(db, 'mcp_tool_servers') else []
    suno = next((s for s in servers if s.get('preset') == 'suno_official'), None)
    if suno and suno.get('credential_in_memory'):
        rows.append(_row('suno', 'Suno', 'bagli', f"{len(suno['tools'])} araç", preset='suno_official', server=suno['id']))
    else:
        rows.append(_row('suno', 'Suno', 'izin' if suno else 'bagli_degil',
                         'yeniden bağlanmalı' if suno else 'şarkıları Atölye kendisi üretir',
                         preset='suno_official', server=suno['id'] if suno else ''))
    others = [s for s in servers if s.get('preset') != 'suno_official']
    items = [{'id': s['id'], 'name': s['name'], 'ready': bool(s.get('credential_in_memory') or s.get('auth_mode') == 'none'),
              'tools': len(s['tools']), 'room': s.get('room', '')} for s in others]
    rows.append(_row('mcp', 'Dış araçlar (MCP)', 'bagli' if any(i['ready'] for i in items) else 'bagli_degil',
                     (str(len(items)) + ' sunucu') if items else 'görsel ve video araçları (ör. Higgsfield)',
                     servers=items, presets=mcp_tools.presets()))
    return rows


def _elevenlabs(db, folder):
    import elevenlabs
    last = None
    if _table(db, 'flow_sound'):
        r = db.execute("SELECT state,updated FROM flow_sound ORDER BY updated DESC LIMIT 1").fetchone()
        if r:
            last = {'at': r[1], 'note': r[0]}
    connected = bool(elevenlabs.key(folder))
    return _row('elevenlabs', 'ElevenLabs · ses efekti', 'bagli' if connected else 'bagli_degil',
                '' if connected else 'Flow sahnelerindeki insan dışı sesler için (isteğe bağlı)',
                last=last if connected else None)


def _github(folder):
    import github_issues
    s = github_issues.status(folder)
    return _row('github', 'GitHub', 'bagli' if s['connected'] else 'bagli_degil',
                s['repo'] if s['connected'] else 'hata ve öneri taslaklarını iş olarak göndermek, sürüm denetimi',
                repo=s['repo'])


def _evds(db, folder):
    import dis_servisler
    cfg = dis_servisler.evds_config(folder)
    error = ''
    if _table(db, 'finance_meta'):
        r = db.execute("SELECT value FROM finance_meta WHERE key='evds_error'").fetchone()
        error = r[0] if r else ''
    state = 'hata' if cfg and error else 'bagli' if cfg else 'bagli_degil'
    line = (cfg['series'] + (' · ' + error if error else '')) if cfg else 'BIST 100 için TCMB EVDS (ücretsiz anahtar)'
    return _row('evds', 'TCMB EVDS · Finans', state, line)


def status(db, folder, *, gemini=False, gemini_paid=False, gateways=()):
    rows = [_gemini(db, gemini, gemini_paid, list(gateways)), _google(db, folder)]
    rows += [_platform(db, folder, p) for p in PLATFORMS]
    rows += _mcp(db, folder)
    rows += [_elevenlabs(db, folder), _github(folder), _evds(db, folder)]
    return {'items': rows, 'rooms': list(social_accounts.studio.ROOMS)}
