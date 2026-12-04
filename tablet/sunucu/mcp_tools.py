"""Explicit, pinned MCP client over Streamable HTTP supporting both read-only
and explicitly owner-approved production tools (Bearer or OAuth PKCE).

Supports official platforms like Suno MCP (https://api.suno.com/mcp) as well as
any future media/video/research MCP server (e.g. Higgsfield) scoped to a room
and agent. Credentials remain in process memory only and are never written to
SQLite, backups, or GitHub.
"""
import base64
import hashlib
import hmac
import http.client
import ipaddress
import json
import re
import secrets
import socket
import threading
from urllib.parse import urlencode, urlsplit, urlunsplit, quote

import paid_requests
import project_center
import secret_store
import workspace_tools as studio
import build_info
import html

# S26-Suno (6v): MCP 2026-07-28 durumsuz çekirdek (her istekte _meta + başlıklar, oturum yok). Eski sunucular
# (2025-11-25 ve öncesi) için ikili dönem: modern istek 400/404/405 ve modern hata gövdesi olmadan dönerse
# initialize el sıkışması + notifications/initialized + Mcp-Session-Id ile sürdürülür (spec "Backward
# Compatibility"). Dönem bilgisi uç nokta başına bellekte tutulur, oturum düşerse (404) bir kez yenilenir.
MODERN_VERSION='2026-07-28'
LEGACY_VERSIONS=('2025-11-25','2025-06-18','2025-03-26')
VERSION=MODERN_VERSION
KEYS={}
REFRESH_GRANTS={}
OAUTH_PENDING={}
ERA={}
ERA_LOCK=threading.Lock()
DATA_DIR=None  # atolye açılışta verir (belirteç yenileme kasaya yazılır)
OAUTH_PENDING_SECONDS=15*60

PRESETS={
    'suno_official':{
        'name':'Suno Resmî MCP (Beta)',
        'endpoint':'https://api.suno.com/mcp',
        'auth_mode':'oauth',
        'room':'Müzisyen',
        'agent':'Müzisyen',
        'allow_production':True,
        'rights_note':'Suno Pro/Premier planda üretilen şarkıların ticari hakkı kullanıcıdadır; ücretsiz planda üretilenler sonradan hak kazanmaz. Krediler mevcut Suno hesabınızdan düşer.',
    },
    'generic_media_mcp':{
        'name':'Genel Görsel / Video MCP (örn. Higgsfield)',
        'endpoint':'',
        'auth_mode':'oauth',
        'room':'Kurgu',
        'agent':'Görsel Yönetmen',
        'allow_production':True,
        'rights_note':'Üretim aracı her çağrıdan önce maliyet/kredi önizlemesi ve açık onay ister; dönen medya eserin sürümlü dosyalarına kaydedilir.',
    },
}

ALLOWED_MEDIA_MIMES={
    'audio/mpeg':'.mp3','audio/mp3':'.mp3','audio/wav':'.wav','audio/x-wav':'.wav',
    'image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp',
    'video/mp4':'.mp4','video/webm':'.webm','text/plain':'.txt','application/x-subrip':'.srt',
}
MAX_IMPORTED_MEDIA_BYTES=25*1024*1024
MAX_METADATA_BYTES=256*1024


class AuthRequired(ValueError):
    """MCP sunucusu 401/403 döndürdü; ``challenge`` WWW-Authenticate parametrelerini taşır."""
    def __init__(self,status,challenge):
        super().__init__('MCP sunucusu yetki istiyor; bağlantıyı (yeniden) kur.' if status==401 else
                         'MCP belirtecinin izni bu işe yetmiyor; bağlantıyı yeniden kur.')
        self.status=status
        self.challenge=challenge


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS mcp_tool_servers(
      id TEXT PRIMARY KEY,name TEXT NOT NULL,endpoint TEXT NOT NULL,version INTEGER NOT NULL,
      tools TEXT NOT NULL,enabled INTEGER NOT NULL,created TEXT NOT NULL)''')
    existing={row[1] for row in db.execute('PRAGMA table_info(mcp_tool_servers)')}
    for column,definition in (
        ('auth_mode',"TEXT NOT NULL DEFAULT 'bearer'"),
        ('allow_production','INTEGER NOT NULL DEFAULT 0'),
        ('room',"TEXT NOT NULL DEFAULT ''"),
        ('agent',"TEXT NOT NULL DEFAULT ''"),
        ('rights_note',"TEXT NOT NULL DEFAULT ''"),
        ('preset',"TEXT NOT NULL DEFAULT ''"),
        ('skipped',"TEXT NOT NULL DEFAULT '[]'"),
    ):
        if column not in existing:
            db.execute(f'ALTER TABLE mcp_tool_servers ADD COLUMN {column} {definition}')


def endpoint(url):
    value=studio.https_link({'url':url});parsed=urlsplit(value)
    if not value or parsed.port not in (None,443) or parsed.fragment:raise ValueError('Standart portlu açık HTTPS MCP adresi gerekli.')
    return value


def canonical(url):
    """RFC 8707 / MCP: küçük harf şema ve ana makine, parça yok, sondaki / yok (yol varsa korunur)."""
    parsed=urlsplit(endpoint(url))
    path=parsed.path.rstrip('/') if parsed.path not in ('','/') else ''
    return urlunsplit(('https',parsed.hostname.lower(),path,parsed.query,''))


def _addresses(host):
    found=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not found or any(not ipaddress.ip_address(a[4][0]).is_global for a in found):
        raise ValueError('MCP özel/yerel ağ adresine bağlanamaz.')
    return found


def https_request(method,url,body=b'',headers=None,*,max_bytes=1024*1024,timeout=45):
    """Tek HTTPS isteği: yalnız 443, yalnız genel IP (çözülen adrese sabitlenir), yönlendirme izlenmez.
    Döner: (durum, küçük harfli başlıklar, gövde). Gövde sınırı aşılırsa hata."""
    parsed=urlsplit(endpoint(url));addresses=_addresses(parsed.hostname)
    connection=http.client.HTTPSConnection(parsed.hostname,443,timeout=timeout)
    connection._create_connection=lambda address,timeout,source_address=None:socket.create_connection((addresses[0][4][0],443),timeout,source_address)
    try:
        connection.request(method,(parsed.path or '/')+('?'+parsed.query if parsed.query else ''),body or None,headers or {})
        response=connection.getresponse();raw=response.read(max_bytes+1)
        if len(raw)>max_bytes:raise ValueError('MCP yanıtı izin verilen boyuttan büyük.')
        return response.status,{k.lower():v for k,v in response.getheaders()},raw
    finally:
        connection.close()


HTTP=https_request  # testler sahte sunucu verir


def _global_https_post(url,body_bytes,headers,*,max_bytes=1024*1024):
    status,hdrs,raw=HTTP('POST',url,body_bytes,headers,max_bytes=max_bytes)
    if status not in (200,201):
        detail=''
        try:detail=str(json.loads(raw).get('error_description') or json.loads(raw).get('error') or '')[:160]
        except Exception:pass
        raise ValueError('Uzak sunucu isteği reddetti (HTTP %s)%s; yönlendirme ve otomatik tekrar yok.'%(status,': '+detail if detail else ''))
    return hdrs.get('content-type',''),raw


def _get_json(url,*,max_bytes=MAX_METADATA_BYTES):
    status,hdrs,raw=HTTP('GET',url,b'',{'Accept':'application/json'},max_bytes=max_bytes)
    if status!=200:return None
    try:
        value=json.loads(raw)
    except ValueError:
        return None
    return value if isinstance(value,dict) else None


def _header_value(raw):
    raw=str(raw)
    if not raw.isascii() or any(ord(c)<32 or ord(c)==127 for c in raw) or raw.strip()!=raw or (raw.startswith('=?base64?') and raw.endswith('?=')):
        return '=?base64?'+base64.b64encode(raw.encode()).decode()+'?='
    return raw


def _client_info():
    return {'name':'MeczupAtolye','version':build_info.VERSION}


def _parse_reply(hdrs,raw,request_id):
    """JSON ya da SSE gövdesinden bu isteğin nihai yanıtını çıkarır; yoksa None."""
    if not raw:return None
    content_type=hdrs.get('content-type','')
    try:
        if content_type.startswith('text/event-stream'):
            messages=[];event=[]
            for line in raw.decode('utf-8','replace').replace('\r\n','\n').split('\n')+['']:
                if not line:
                    if event:
                        try:messages.append(json.loads('\n'.join(event)))
                        except ValueError:pass
                        event=[]
                elif line.startswith('data:'):event.append(line[5:].lstrip())
            replies=[m for m in messages if isinstance(m,dict) and m.get('id')==request_id and 'method' not in m]
            if len(replies)>1:raise ValueError('MCP tek nihai yanıt döndürmedi.')
            return replies[0] if replies else None
        value=json.loads(raw)
    except (ValueError,UnicodeDecodeError) as exc:
        if 'tek nihai' in str(exc):raise
        return None
    return value if isinstance(value,dict) else None


def parse_challenge(value):
    """WWW-Authenticate: Bearer resource_metadata="…", scope="…", error="…" → sözlük."""
    out={}
    for key,quoted,token in re.findall(r'([A-Za-z_][A-Za-z0-9_-]*)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|([^\s,]+))',str(value or '')):
        out[key.lower()]=(quoted.replace('\\"','"') if quoted or not token else token)
    return out


def _modern_error(message,status):
    """Modern sunucunun tanınan hata gövdesi mi? (-32020…-32099 protokol hataları, 404 + -32601)."""
    error=message.get('error') if isinstance(message,dict) else None
    if not isinstance(error,dict) or type(error.get('code')) is not int:return None
    code=error['code']
    if -32099<=code<=-32020 or (status==404 and code==-32601):return error
    return None


def _result(message,request_id):
    if not isinstance(message,dict) or message.get('jsonrpc')!='2.0' or message.get('id')!=request_id or message.get('error'):
        raise ValueError('MCP protokolü veya araç yanıtı başarısız.')
    answer=message.get('result')
    if not isinstance(answer,dict) or answer.get('resultType','complete')!='complete':raise ValueError('Bu MCP aracı ek etkileşim istiyor; otomatik yetki verilmeyecek.')
    return answer


def _auth_check(status,hdrs):
    if status in (401,403):
        raise AuthRequired(status,parse_challenge(hdrs.get('www-authenticate','')))


def _modern(url,method,params,secret,extra,version):
    request_id=studio.identifier()
    body={'jsonrpc':'2.0','id':request_id,'method':method,'params':{**params,'_meta':{
        'io.modelcontextprotocol/protocolVersion':version,
        'io.modelcontextprotocol/clientInfo':_client_info(),
        'io.modelcontextprotocol/clientCapabilities':{}}}}
    headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream',
             'MCP-Protocol-Version':version,'Mcp-Method':method}
    if 'name' in params and method in ('tools/call','prompts/get'):headers['Mcp-Name']=_header_value(params['name'])
    if 'uri' in params and method=='resources/read':headers['Mcp-Name']=_header_value(params['uri'])
    headers.update(extra)
    if secret:headers['Authorization']='Bearer '+secret
    status,hdrs,raw=HTTP('POST',url,json.dumps(body).encode(),headers,max_bytes=MAX_IMPORTED_MEDIA_BYTES+1024*1024)
    _auth_check(status,hdrs)
    return status,hdrs,_parse_reply(hdrs,raw,request_id),request_id


def _initialize(url,secret,preferred=None):
    """Eski (2025-11-25 ve öncesi) sunucu: initialize → notifications/initialized; oturum kimliği saklanır."""
    request_id=studio.identifier()
    wanted=preferred if preferred in LEGACY_VERSIONS else LEGACY_VERSIONS[0]
    body={'jsonrpc':'2.0','id':request_id,'method':'initialize','params':{
        'protocolVersion':wanted,'capabilities':{},'clientInfo':_client_info()}}
    headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
    if secret:headers['Authorization']='Bearer '+secret
    status,hdrs,raw=HTTP('POST',url,json.dumps(body).encode(),headers)
    _auth_check(status,hdrs)
    if status!=200:raise ValueError('MCP sunucusu el sıkışmasını reddetti (HTTP %s).'%status)
    answer=_result(_parse_reply(hdrs,raw,request_id),request_id)
    version=str(answer.get('protocolVersion',''))
    if version not in LEGACY_VERSIONS:raise ValueError('MCP sunucusu desteklenmeyen protokol sürümü önerdi: %s.'%version[:20])
    session=hdrs.get('mcp-session-id','')
    if session and (len(session)>256 or not re.fullmatch(r'[\x21-\x7e]+',session)):
        raise ValueError('MCP oturum kimliği geçersiz.')
    note={'Content-Type':'application/json','Accept':'application/json, text/event-stream','MCP-Protocol-Version':version}
    if session:note['Mcp-Session-Id']=session
    if secret:note['Authorization']='Bearer '+secret
    status,hdrs,_=HTTP('POST',url,json.dumps({'jsonrpc':'2.0','method':'notifications/initialized'}).encode(),note)
    _auth_check(status,hdrs)
    if status not in (200,202,204):raise ValueError('MCP sunucusu el sıkışmasını tamamlamadı (HTTP %s).'%status)
    state={'era':'legacy','version':version,'session':session,
           'server':str((answer.get('serverInfo') or {}).get('name',''))[:80]}
    with ERA_LOCK:ERA[url]=state
    return state


def _legacy(url,method,params,secret,extra,preferred=None):
    with ERA_LOCK:state=ERA.get(url)
    if not state or state.get('era')!='legacy':state=_initialize(url,secret,preferred)
    for attempt in range(2):
        request_id=studio.identifier()
        headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream',
                 'MCP-Protocol-Version':state['version'],**extra}
        if state.get('session'):headers['Mcp-Session-Id']=state['session']
        if secret:headers['Authorization']='Bearer '+secret
        status,hdrs,raw=HTTP('POST',url,json.dumps({'jsonrpc':'2.0','id':request_id,'method':method,'params':params}).encode(),
                             headers,max_bytes=MAX_IMPORTED_MEDIA_BYTES+1024*1024)
        _auth_check(status,hdrs)
        if status==404 and state.get('session') and attempt==0:
            state=_initialize(url,secret,state['version']);continue  # oturum düştü: bir kez yenile
        if status!=200:raise ValueError('MCP yanıtı başarısız (HTTP %s); otomatik tekrar yok.'%status)
        return _result(_parse_reply(hdrs,raw,request_id),request_id)
    raise ValueError('MCP oturumu yenilenemedi.')


def transport(url,method,params,secret=''):
    """MCP isteği. Önce modern (2026-07-28, durumsuz); sunucu eski dönemse el sıkışmalı yola düşer."""
    params=dict(params);extra=params.pop('_headers',None) or {}
    with ERA_LOCK:state=dict(ERA.get(url) or {})
    if state.get('era')=='legacy':
        return _legacy(url,method,params,secret,extra)
    version=state.get('version',MODERN_VERSION);tried=set()
    while True:
        tried.add(version)
        status,hdrs,message,request_id=_modern(url,method,params,secret,extra,version)
        if status==200 and message is not None and not message.get('error'):
            with ERA_LOCK:ERA[url]={'era':'modern','version':version}
            return _result(message,request_id)
        error=_modern_error(message,status) if status in (200,400,404,405) else None
        if error and error['code']==-32022:
            supported=[v for v in ((error.get('data') or {}).get('supported') or []) if isinstance(v,str)]
            modern=[v for v in supported if v==MODERN_VERSION and v not in tried]
            if modern:version=modern[0];continue
            legacy=[v for v in LEGACY_VERSIONS if v in supported]
            if legacy:return _legacy(url,method,params,secret,extra,legacy[0])
            raise ValueError('MCP sunucusu bu protokol sürümünü desteklemiyor (%s).'%', '.join(supported[:4]))
        if error:
            raise ValueError('MCP sunucusu isteği reddetti: %s'%str(error.get('message',''))[:160])
        if status==200:
            raise ValueError('MCP protokolü veya araç yanıtı başarısız.')
        if status in (400,404,405):
            return _legacy(url,method,params,secret,extra)
        raise ValueError('MCP yanıtı başarısız (HTTP %s); yönlendirme ve otomatik tekrar yok.'%status)


def era(url):
    with ERA_LOCK:state=dict(ERA.get(url) or {})
    return {'era':state.get('era',''),'version':state.get('version',''),'session':bool(state.get('session'))}


def list_tools(url,secret='',requester=None,pages=5):
    """tools/list; sayfalıysa en çok ``pages`` sayfa izlenir."""
    requester=requester or transport;tools=[];cursor=None
    for _ in range(pages):
        result=requester(url,'tools/list',{'cursor':cursor} if cursor else {},secret)
        tools.extend(t for t in (result.get('tools') or []) if isinstance(t,dict))
        cursor=result.get('nextCursor')
        if not cursor:return tools
        if not isinstance(cursor,str) or len(cursor)>512:break
    raise ValueError('MCP araç listesi çok uzun; dar bir uç nokta seç.')


def restore(data_dir, clear_ephemeral=False):
    global DATA_DIR
    DATA_DIR=data_dir
    if clear_ephemeral:
        KEYS.clear()
        REFRESH_GRANTS.clear()
    saved=secret_store.get_secret(data_dir,'mcp_tokens')
    if isinstance(saved,dict):
        for srv,entry in saved.items():
            if isinstance(entry,dict) and isinstance(entry.get('access_token'),str) and entry['access_token'].strip():
                KEYS[srv]=entry['access_token'].strip()
                if entry.get('refresh_token') and entry.get('token_url') and entry.get('client_id'):
                    REFRESH_GRANTS[srv]={k:entry[k] for k in ('refresh_token','token_url','client_id','client_secret','resource')
                                         if entry.get(k)}
            elif isinstance(entry,str) and entry.strip():
                KEYS[srv]=entry.strip()


def _token_request(token_url,form,exchanger=None):
    if exchanger is not None:
        return exchanger(token_url,form) or {}
    _,raw=_global_https_post(token_url,urlencode(form).encode(),
        {'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'})
    value=json.loads(raw)
    return value if isinstance(value,dict) else {}


def renew_oauth(server_id,data_dir=None,exchanger=None):
    grant=REFRESH_GRANTS.get(server_id)
    if not grant:
        raise ValueError('Bu MCP sunucusu için kayıtlı yenileme belirteci yok.')
    form={'grant_type':'refresh_token','refresh_token':grant['refresh_token'],'client_id':grant['client_id']}
    if grant.get('resource'):form['resource']=grant['resource']
    if grant.get('client_secret'):form['client_secret']=grant['client_secret']
    token_data=_token_request(grant['token_url'],form,exchanger)
    access_token=str((token_data or {}).get('access_token','')).strip()
    if not access_token:
        raise ValueError('MCP OAuth yenilemesi geçerli erişim belirteci döndürmedi.')
    new_refresh=str((token_data or {}).get('refresh_token') or grant['refresh_token']).strip()
    KEYS[server_id]=access_token
    grant['refresh_token']=new_refresh
    data_dir=data_dir if data_dir is not None else DATA_DIR
    if data_dir is not None and secret_store.get_secret(data_dir,'mcp_tokens',server_id) is not None:
        secret_store.put_secret(data_dir,'mcp_tokens',{'access_token':access_token,**grant},key=server_id)
    return {'server':server_id,'connected':True,'renewed':True}


def authorized(server_id,url,method,params,requester=None):
    """Kayıtlı sunucuya istek: belirteç süresi dolduysa (401) yenileme belirteciyle bir kez yenilenir."""
    requester=requester or transport
    try:
        return requester(url,method,params,KEYS.get(server_id,''))
    except AuthRequired as exc:
        if exc.status!=401 or server_id not in REFRESH_GRANTS:raise
    renew_oauth(server_id)
    return requester(url,method,params,KEYS.get(server_id,''))


def _pkce():
    verifier=secrets.token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    return verifier,challenge


def _sweep_pending():
    import time
    now=time.time()
    for state,item in list(OAUTH_PENDING.items()):
        if now-item.get('t',now)>OAUTH_PENDING_SECONDS:OAUTH_PENDING.pop(state,None)


def oauth_start(data):
    """Elle girilen adreslerle PKCE (ön kayıtlı istemci). Keşif yapılabilen sunucularda ``connect_start``."""
    import time
    _sweep_pending()
    server_id=studio.field(data,'server',32,False) or studio.identifier()
    auth_url=endpoint(data.get('authorize_url'))
    token_url=endpoint(data.get('token_url'))
    client_id=studio.field(data,'client_id',160)
    redirect_uri=studio.field(data,'redirect_uri',300)
    if not redirect_uri.startswith(('http://127.0.0.1:','http://localhost:','https://')):
        raise ValueError('Geçerli bir OAuth dönüş adresi gerekli.')
    scope=studio.field(data,'scope',200,False) or 'mcp'
    resource=canonical(data['endpoint']) if data.get('endpoint') else ''
    remember=data.get('remember', True) is not False
    verifier,challenge=_pkce()
    state=secrets.token_hex(16)
    OAUTH_PENDING[state]={'server':server_id,'token_url':token_url,'client_id':client_id,
                          'redirect_uri':redirect_uri,'verifier':verifier,'remember':remember,
                          'resource':resource,'created':studio.stamp(),'t':time.time()}
    query={'response_type':'code','client_id':client_id,'redirect_uri':redirect_uri,
           'scope':scope,'state':state,'code_challenge':challenge,'code_challenge_method':'S256'}
    if resource:query['resource']=resource
    sep='&' if '?' in auth_url else '?'
    return {'server':server_id,'state':state,'authorize_url':auth_url+sep+urlencode(query),
            'notice':'Tarayıcıda hesabınızla onaylayın; belirteç veritabanına, yedeğe veya GitHub’a yazılmaz.'}


# ------------------------------------------------------------------ OAuth keşfi (tek dokunuşla bağlan)

def _well_known(base,suffix):
    """RFC 8414/9728 yol ekleme: https://h/yol → https://h/.well-known/<suffix>/yol"""
    parsed=urlsplit(base);path=parsed.path.rstrip('/')
    return urlunsplit(('https',parsed.netloc,'/.well-known/'+suffix+path,'',''))


def protected_resource_metadata(url,hint=''):
    """Korunan kaynak üst verisi: önce WWW-Authenticate'teki adres, yoksa yol ekli, sonra kök well-known."""
    resource=canonical(url);candidates=[]
    if hint:candidates.append(endpoint(hint))
    candidates.append(_well_known(resource,'oauth-protected-resource'))
    root=urlunsplit(('https',urlsplit(resource).netloc,'/.well-known/oauth-protected-resource','',''))
    if root not in candidates:candidates.append(root)
    for candidate in candidates:
        meta=_get_json(candidate)
        if not meta:continue
        try:
            same=canonical(str(meta.get('resource','')))==resource
        except ValueError:
            same=False
        if not same:
            if candidate==root and str(meta.get('resource','')).rstrip('/')==urlunsplit(('https',urlsplit(resource).netloc,'','','')):
                pass  # kök belge ana makinenin tamamını korur; yol daha dar kaynaktır
            else:
                continue
        servers=[s for s in (meta.get('authorization_servers') or []) if isinstance(s,str) and s.startswith('https://')]
        if servers:
            return {**meta,'authorization_servers':servers,'_source':candidate}
    raise ValueError('Bu MCP sunucusunun yetki bilgisi (korunan kaynak üst verisi) bulunamadı.')


def authorization_server_metadata(issuer):
    """RFC 8414 + OIDC: yol ekli oauth, yol ekli openid, yol sonuna openid (yolsuzda iki aday). issuer birebir aynı olmalı."""
    issuer=endpoint(issuer);parsed=urlsplit(issuer);has_path=parsed.path.strip('/')!=''
    root=urlunsplit(('https',parsed.netloc,'','',''))
    candidates=[_well_known(issuer,'oauth-authorization-server'),_well_known(issuer,'openid-configuration')]
    if has_path:candidates.append(issuer.rstrip('/')+'/.well-known/openid-configuration')
    for candidate in candidates:
        meta=_get_json(candidate)
        if meta and meta.get('issuer')==issuer:
            for key in ('authorization_endpoint','token_endpoint'):
                endpoint(meta.get(key))
            return {**meta,'_source':candidate}
    raise ValueError('Yetki sunucusunun üst verisi bulunamadı ya da kimliği (issuer) tutmuyor.')


def _client_key(issuer):
    return hashlib.sha256(issuer.encode()).hexdigest()[:32]


def register_client(meta,redirect_uri,data_dir=None,scope=''):
    """İstemci kaydı önceliği: kasadaki kayıt (aynı yetki sunucusu + dönüş adresi) → dinamik kayıt (RFC 7591)."""
    data_dir=data_dir if data_dir is not None else DATA_DIR
    issuer=meta['issuer'];key=_client_key(issuer)
    saved=secret_store.get_secret(data_dir,'mcp_clients',key) if data_dir else None
    if isinstance(saved,dict) and saved.get('issuer')==issuer and saved.get('redirect_uri')==redirect_uri and saved.get('client_id'):
        return saved
    registration=meta.get('registration_endpoint')
    if not registration:
        raise ValueError('Yetki sunucusu kendiliğinden istemci kaydını desteklemiyor; istemci kimliğini elle gir.')
    body={'client_name':'Meczup Atölye','redirect_uris':[redirect_uri],'grant_types':['authorization_code','refresh_token'],
          'response_types':['code'],'token_endpoint_auth_method':'none','application_type':'native'}
    if scope:body['scope']=scope
    _,raw=_global_https_post(endpoint(registration),json.dumps(body).encode(),
                             {'Content-Type':'application/json','Accept':'application/json'})
    answer=json.loads(raw)
    client_id=str((answer or {}).get('client_id','')).strip()
    if not client_id or len(client_id)>300:raise ValueError('Yetki sunucusu geçerli istemci kimliği döndürmedi.')
    record={'issuer':issuer,'client_id':client_id,'redirect_uri':redirect_uri,
            'client_secret':str(answer.get('client_secret') or '')[:300]}
    if data_dir:secret_store.put_secret(data_dir,'mcp_clients',record,key=key)
    return record


def connect_start(data,*,redirect_uri,data_dir=None,requester=None):
    """Tek dokunuşla bağlan: yetkisiz yoklama → 401 → korunan kaynak + yetki sunucusu üst verisi →
    istemci kaydı → PKCE + resource + scope ile yetki adresi. Dönen adres tarayıcıda açılır."""
    import time
    _sweep_pending()
    preset_id=studio.field(data,'preset',40,False)
    preset=PRESETS.get(preset_id,{})
    url=endpoint(data.get('endpoint') or preset.get('endpoint'))
    server_id=studio.field(data,'server',32,False) or (preset_id if preset_id in PRESETS else studio.identifier())
    if not redirect_uri.startswith(('http://127.0.0.1:','http://localhost:')):
        raise ValueError('OAuth dönüşü yalnız bu cihaza (127.0.0.1) yapılır.')
    challenge={}
    try:
        (requester or transport)(url,'tools/list',{},'')
        return {'server':server_id,'no_auth':True,'endpoint':url,
                'notice':'Bu MCP sunucusu yetki istemiyor; araçlar doğrudan okunabilir.'}
    except AuthRequired as exc:
        challenge=exc.challenge
    except ValueError:
        pass
    resource_meta=protected_resource_metadata(url,challenge.get('resource_metadata',''))
    issuer=resource_meta['authorization_servers'][0]
    meta=authorization_server_metadata(issuer)
    if 'S256' not in (meta.get('code_challenge_methods_supported') or []):
        raise ValueError('Yetki sunucusu PKCE (S256) desteğini bildirmiyor; güvenli bağlantı kurulmadı.')
    scopes=(challenge.get('scope') or '').split() or [s for s in (resource_meta.get('scopes_supported') or []) if isinstance(s,str)]
    if 'offline_access' in (meta.get('scopes_supported') or []) and 'offline_access' not in scopes:
        scopes.append('offline_access')
    scope=' '.join(dict.fromkeys(scopes))[:1000]
    client=register_client(meta,redirect_uri,data_dir,scope)
    verifier,code_challenge=_pkce()
    state=secrets.token_hex(16)
    resource=canonical(url)
    OAUTH_PENDING[state]={'server':server_id,'token_url':meta['token_endpoint'],'client_id':client['client_id'],
                          'client_secret':client.get('client_secret',''),'redirect_uri':redirect_uri,
                          'verifier':verifier,'remember':data.get('remember',True) is not False,
                          'issuer':meta['issuer'],'iss_required':meta.get('authorization_response_iss_parameter_supported') is True,
                          'resource':resource,'endpoint':url,'preset':preset_id if preset_id in PRESETS else '',
                          'created':studio.stamp(),'t':time.time()}
    query={'response_type':'code','client_id':client['client_id'],'redirect_uri':redirect_uri,'state':state,
           'code_challenge':code_challenge,'code_challenge_method':'S256','resource':resource}
    if scope:query['scope']=scope
    auth_url=meta['authorization_endpoint']
    return {'server':server_id,'state':state,'endpoint':url,'issuer':meta['issuer'],
            'authorize_url':auth_url+('&' if '?' in auth_url else '?')+urlencode(query,quote_via=quote),
            'notice':'Tarayıcıda hesabınla giriş yapıp izin ver; Atölye bağlantıyı kendiliğinden tamamlar.'}


def oauth_finish(data,exchanger=None,data_dir=None):
    """PKCE kod değişimi (+ RFC 9207 iss denetimi, RFC 8707 resource); belirteç kasada şifreli saklanır."""
    state=studio.field(data,'state',64)
    code=studio.field(data,'code',512)
    _sweep_pending()
    pending=OAUTH_PENDING.pop(state,None)
    if not pending:raise ValueError('OAuth oturumu geçersiz veya süresi doldu; yeniden başlat.')
    iss=str(data.get('iss') or '')
    if pending.get('issuer'):
        if iss and iss!=pending['issuer']:raise ValueError('OAuth dönüşü beklenen yetki sunucusundan gelmedi.')
        if not iss and pending.get('iss_required'):raise ValueError('OAuth dönüşünde yetki sunucusu kimliği (iss) yok.')
    form={'grant_type':'authorization_code','code':code,'client_id':pending['client_id'],
          'redirect_uri':pending['redirect_uri'],'code_verifier':pending['verifier']}
    if pending.get('resource'):form['resource']=pending['resource']
    if pending.get('client_secret'):form['client_secret']=pending['client_secret']
    token_data=_token_request(pending['token_url'],form,exchanger)
    access_token=str((token_data or {}).get('access_token','')).strip()
    if not access_token:raise ValueError('MCP OAuth sunucusu geçerli erişim belirteci döndürmedi.')
    refresh_token=str((token_data or {}).get('refresh_token','')).strip()
    srv=pending['server']
    KEYS[srv]=access_token
    if refresh_token:
        REFRESH_GRANTS[srv]={k:v for k,v in {'refresh_token':refresh_token,'token_url':pending['token_url'],
            'client_id':pending['client_id'],'client_secret':pending.get('client_secret',''),
            'resource':pending.get('resource','')}.items() if v}
    remember=bool(data.get('remember') if 'remember' in data else pending.get('remember'))
    if data_dir is not None:
        if remember:
            secret_store.put_secret(data_dir,'mcp_tokens',{
                'access_token':access_token,
                **(REFRESH_GRANTS[srv] if srv in REFRESH_GRANTS else {}),
            },key=srv)
        else:
            secret_store.remove_secret(data_dir,'mcp_tokens',key=srv)
    return {'server':srv,'connected':True,'token_type':str(token_data.get('token_type','Bearer')),
            'has_refresh_token':bool(refresh_token),
            'remembered':bool(remember and data_dir is not None),
            'stored_in_memory_only':not bool(remember and data_dir is not None),
            'endpoint':pending.get('endpoint',''),'preset':pending.get('preset','')}


def forget(db,server_id,data_dir=None):
    """Bağlantıyı kaldır (tek dokunuş): belirteç ve sunucu kaydı silinir; istemci kaydı kalır (yeniden bağlanmak kolay)."""
    data_dir=data_dir if data_dir is not None else DATA_DIR
    KEYS.pop(server_id,None);REFRESH_GRANTS.pop(server_id,None)
    if data_dir is not None:secret_store.remove_secret(data_dir,'mcp_tokens',key=server_id)
    row=db.execute('SELECT endpoint FROM mcp_tool_servers WHERE id=?',(server_id,)).fetchone()
    if row:
        with ERA_LOCK:ERA.pop(row['endpoint'],None)
    db.execute('UPDATE mcp_tool_servers SET enabled=0 WHERE id=?',(server_id,))
    return {'ok':True,'server':server_id}


def oauth_callback_html(params,data_dir=None,on_connected=None):
    state=str(params.get('state','') or '').strip()
    code=str(params.get('code','') or '').strip()
    err=str(params.get('error','') or '').strip()
    pending=OAUTH_PENDING.get(state) if state else None
    iss=str(params.get('iss','') or '')
    if err and pending and pending.get('issuer') and iss and iss!=pending['issuer']:
        err='';code='';msg='OAuth dönüşü beklenen yetki sunucusundan gelmedi.';ok=False  # RFC 9207: hata gösterilmez
    elif err:
        msg=f'OAuth sağlayıcısı bağlantıyı reddetti: {html.escape(err[:80])}'
        ok=False
        OAUTH_PENDING.pop(state,None)
    elif not state or not code:
        msg='Eksik OAuth state veya code parametresi.'
        ok=False
    else:
        try:
            done=oauth_finish({'state':state,'code':code,**({'iss':iss} if iss else {})},data_dir=data_dir)
            extra=''
            if on_connected is not None:
                try:
                    extra=str(on_connected(done) or '')
                except Exception as exc:  # belirteç alındı; araç listesi sonra yeniden okunur
                    extra='Araç listesi şimdi okunamadı (%s); Atölye yeniden dener.'%str(exc)[:120]
            msg=f"MCP bağlantısı tamamlandı ({html.escape(done['server'])}). {html.escape(extra)} Bu sekmeyi kapatıp Meczup Atölye’ye dönebilirsin."
            ok=True
        except Exception as exc:
            msg=html.escape(str(exc))
            ok=False
    color='#c9963b' if ok else '#ff8b7b'
    title='Bağlantı Tamamlandı' if ok else 'Bağlantı Tamamlanamadı'
    return (200 if ok else 400, f"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Meczup Atölye · OAuth</title>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#0e1620;color:#f4efe5;font-family:system-ui,sans-serif;padding:24px}}
.card{{max-width:460px;background:#162230;border:1px solid {color};border-radius:14px;padding:24px;box-shadow:0 18px 42px rgba(0,0,0,.45)}}
h1{{margin:0 0 10px;font-size:1.3rem;color:{color}}}p{{line-height:1.5;margin:0}}</style></head>
<body><main class="card"><h1>{title}</h1><p>{msg}</p></main></body></html>""".encode('utf-8'))


SCHEMA_KEYS={'type','properties','required','additionalProperties','description','title','enum','minimum','maximum',
             'minLength','maxLength','default','x-mcp-header','items','minItems','maxItems','uniqueItems','format',
             'pattern','examples','$schema','$comment','deprecated','readOnly','writeOnly','nullable'}
PRIMITIVES=('string','integer','boolean','number')


def _kind(schema):
    """Tür ve null izni: 'string' ya da ['string','null'] (yalnız tek ilkel + null)."""
    kind=schema.get('type')
    if isinstance(kind,list):
        rest=[k for k in kind if k!='null']
        if len(rest)!=1 or len(kind)!=2 or rest[0] not in PRIMITIVES:return None,False
        return rest[0],True
    return kind,bool(schema.get('nullable') is True)


def schema_supported(schema,seen=None,depth=0,root=True):
    if not isinstance(schema,dict) or depth>4:return False
    # Deliberately accept only a fully validated primitive/object/primitive-array subset.
    if set(schema)-SCHEMA_KEYS:return False
    for key in ('minimum','maximum','minLength','maxLength','minItems','maxItems'):
        if key in schema and (type(schema[key]) not in (int,float) or abs(schema[key])>2**53):return False
    if 'enum' in schema and (not isinstance(schema['enum'],list) or len(schema['enum'])>100):return False
    kind,_=_kind(schema)
    if kind not in ('object','array')+PRIMITIVES:return False
    if 'x-mcp-header' in schema:
        header=schema['x-mcp-header']
        if kind not in ('string','integer','boolean') or not isinstance(header,str) or not re.fullmatch("[!#$%&'*+.^_`|~A-Za-z0-9-]+",header):return False
        seen=set() if seen is None else seen
        if header.lower() in seen:return False
        seen.add(header.lower())
    if kind=='array':
        items=schema.get('items')
        if not isinstance(items,dict) or 'x-mcp-header' in items or _kind(items)[0] not in PRIMITIVES or not schema_supported(items,set(),depth+1,False):
            return False
    if kind=='object':
        props=schema.get('properties',{})
        if not isinstance(props,dict) or len(props)>30 or not all(isinstance(k,str) and schema_supported(v,seen,depth+1,False) for k,v in props.items()):return False
        required=schema.get('required',[])
        if not isinstance(required,list) or not all(k in props for k in required):return False
    return True


def validate(schema,value,headers=None):
    headers={} if headers is None else headers;kind,nullable=_kind(schema)
    if value is None and nullable:
        return headers  # null değer başlığa yansımaz (spec)
    if kind=='object':
        props=schema.get('properties',{})
        if not isinstance(value,dict) or set(value)-set(props) or any(k not in value for k in schema.get('required',[])):raise ValueError('MCP araç alanları eksik veya izin dışı.')
        for key,item in value.items():validate(props[key],item,headers)
    elif kind=='array':
        if not isinstance(value,list) or not schema.get('minItems',0)<=len(value)<=min(schema.get('maxItems',50),50):raise ValueError('MCP liste alanı geçersiz.')
        for item in value:validate(schema['items'],item,{})
    elif kind=='string':
        if not isinstance(value,str) or not schema.get('minLength',0)<=len(value)<=min(schema.get('maxLength',8000),8000):raise ValueError('MCP metin alanı geçersiz.')
    elif kind=='boolean':
        if type(value) is not bool:raise ValueError('MCP evet/hayır alanı geçersiz.')
    elif kind in ('number','integer'):
        import math
        if type(value) not in ((int,) if kind=='integer' else (int,float)) or not math.isfinite(value) or not max(schema.get('minimum',-2**53+1),-2**53+1)<=value<=min(schema.get('maximum',2**53-1),2**53-1):raise ValueError('MCP sayı alanı geçersiz.')
    if 'enum' in schema and value not in schema['enum']:raise ValueError('MCP alanında izinli değeri seç.')
    if 'x-mcp-header' in schema:
        # Protocol sentinel preserves UTF-8 and prevents header injection.
        headers['Mcp-Param-'+schema['x-mcp-header']]=_header_value(str(value).lower() if type(value) is bool else str(value))
    return headers


def sort_tools(raw_tools,allow_production):
    """Araçları izinli ve atlananlar olarak ayırır (şeması desteklenmeyen, adı geçersiz, okuma izni yok)."""
    tools=[];skipped=[]
    for tool in raw_tools[:100]:
        name=str(tool.get('name','')) if isinstance(tool,dict) else ''
        if not re.fullmatch('[A-Za-z0-9_.-]{1,100}',name):
            skipped.append({'name':name[:100],'reason':'ad geçersiz'});continue
        if not schema_supported(tool.get('inputSchema'),set()):
            skipped.append({'name':name,'reason':'şema desteklenmiyor','description':str(tool.get('description',''))[:300]});continue
        readonly=(tool.get('annotations') or {}).get('readOnlyHint') is True
        if readonly or allow_production:
            tools.append({**tool,'_mode':'read_only' if readonly else 'production'})
        else:
            skipped.append({'name':name,'reason':'üretim aracı (izin verilmedi)'})
    return tools,skipped


def discover(data,requester=transport):
    if data.get('confirmed') is not True:raise ValueError('Bu açık MCP sunucusunun araç listesini okumayı onayla.')
    url=endpoint(data.get('endpoint'))
    server_id=studio.field(data,'id',32,False)
    secret=studio.field(data,'api_key',4096,False) or (KEYS.get(server_id,'') if server_id else '')
    allow_production=bool(data.get('allow_production'))
    tools,skipped=sort_tools(list_tools(url,secret,requester),allow_production)
    notice=('Üretim araçları açık; her çağrıda maliyet/kredi önizlemesi ve açık kullanıcı onayı zorunludur.'
            if allow_production else
            'ReadOnlyHint bir sunucu beyanıdır. Yalnız güvendiğin, ücret/yayın/emir çalıştırmayan araçları etkinleştir.')
    return {'endpoint':url,'tools':tools,'skipped':skipped,'protocol':era(url).get('version') or VERSION,
            'allow_production':allow_production,'notice':notice}


def configure(db,data,requester=transport,data_dir=None):
    found=discover(data,requester);selected=data.get('tools')
    if not isinstance(selected,list) or not selected or len(selected)>20:raise ValueError('Etkinleşecek araçları seç.')
    tools=[t for t in found['tools'] if t['name'] in selected]
    if len(tools)!=len(selected):raise ValueError('Araç listesi veya şema değişmiş.')
    name=studio.field(data,'name',100);identity=studio.field(data,'id',32,False) or studio.identifier()
    auth_mode=studio.field(data,'auth_mode',16,False) or 'bearer'
    if auth_mode not in ('bearer','oauth'):raise ValueError('Kimlik doğrulama türü bearer veya oauth olmalı.')
    room=studio.field(data,'room',60,False)
    agent=studio.field(data,'agent',80,False)
    if room and room not in studio.ROOMS:raise ValueError('Geçerli bir Atölye odası seç.')
    rights_note=studio.field(data,'rights_note',400,False)
    _store_server(db,identity,name,found['endpoint'],tools,[],auth_mode,found['allow_production'],room,agent,rights_note,'')
    version=db.execute('SELECT version FROM mcp_tool_servers WHERE id=?',(identity,)).fetchone()[0]
    secret=studio.field(data,'api_key',4096,False)
    remember=data.get('remember', True) is not False
    if secret:
        KEYS[identity]=secret
        if data_dir is not None:
            if remember:secret_store.put_secret(data_dir,'mcp_tokens',{'access_token':secret},key=identity)
            else:secret_store.remove_secret(data_dir,'mcp_tokens',key=identity)
    elif auth_mode=='bearer':
        KEYS.pop(identity,None)
        if data_dir is not None:secret_store.remove_secret(data_dir,'mcp_tokens',key=identity)
    return {'id':identity,'version':version,'auth_mode':auth_mode,'allow_production':found['allow_production'],
            'room':room,'agent':agent,'credential_in_memory':identity in KEYS,
            'remembered':bool(remember and identity in KEYS and data_dir is not None)}


def _store_server(db,identity,name,url,tools,skipped,auth_mode,allow_production,room,agent,rights_note,preset):
    old=db.execute('SELECT version FROM mcp_tool_servers WHERE id=?',(identity,)).fetchone()
    version=old['version']+1 if old else 1
    db.execute('INSERT OR REPLACE INTO mcp_tool_servers(id,name,endpoint,version,tools,enabled,created,auth_mode,'
               'allow_production,room,agent,rights_note,preset,skipped) VALUES(?,?,?,?,?,1,?,?,?,?,?,?,?,?)',
        (identity,name,url,version,json.dumps(tools),studio.stamp(),auth_mode,int(bool(allow_production)),
         room,agent,rights_note,preset,json.dumps(skipped,ensure_ascii=False)))
    return version


def read_tools(server_id,url,preset_id='',requester=None):
    """Bağlantı sonrası araç listesini (belirteçle, gerekirse yenileyerek) okur. Ağ işi: veritabanı dışında çağır."""
    preset=PRESETS.get(preset_id,{})
    raw=list_tools(url,'',lambda u,m,p,_s:authorized(server_id,u,m,p,requester))
    tools,skipped=sort_tools(raw,bool(preset.get('allow_production')))
    return tools,skipped


def save_tools(db,server_id,url,tools,skipped,preset_id=''):
    """Okunan araçları kaydeder (önayar: oda, ajan, hak notu). Elle seçim gerekmez: önayarın bütün araçları."""
    preset=PRESETS.get(preset_id,{})
    old=db.execute('SELECT * FROM mcp_tool_servers WHERE id=?',(server_id,)).fetchone()
    name=preset.get('name') or (old['name'] if old else urlsplit(url).hostname)
    version=_store_server(db,server_id,name,url,tools,skipped,preset.get('auth_mode','oauth'),
                          bool(preset.get('allow_production')),preset.get('room',''),preset.get('agent',''),
                          preset.get('rights_note',''),preset_id)
    return {'id':server_id,'version':version,'tools':len(tools),'skipped':len(skipped)}


def listing(db,data_dir=None):
    saved=secret_store.get_secret(data_dir,'mcp_tokens') if data_dir else {}
    items=[]
    for r in db.execute('SELECT * FROM mcp_tool_servers WHERE enabled=1'):
        row=dict(r)
        row['tools']=json.loads(row['tools'])
        row['allow_production']=bool(row.get('allow_production',0))
        row['credential_in_memory']=row['id'] in KEYS
        row['remembered']=bool(isinstance(saved,dict) and saved.get(row['id']))
        try:row['skipped']=json.loads(row.get('skipped') or '[]')
        except ValueError:row['skipped']=[]
        row['protocol']=era(row['endpoint'])
        items.append(row)
    return items


def presets():
    return [{'id':k,**v} for k,v in PRESETS.items()]


def prepare(db,data):
    work=studio.field(data,'work',32);studio.work_row(db,work)
    request_id=studio.field(data,'request_id',32)
    if not re.fullmatch('[a-f0-9]{32}',request_id):raise ValueError('Tekil MCP çağrı kimliği gerekli.')
    server=db.execute('SELECT * FROM mcp_tool_servers WHERE id=? AND enabled=1',(data.get('server'),)).fetchone()
    if not server:raise ValueError('Etkin MCP sunucusunu seç.')
    server_dict=dict(server)
    room=studio.field(data,'room',60,False) or server_dict.get('room','')
    agent=studio.field(data,'agent',80,False) or server_dict.get('agent','')
    if server_dict.get('room') and room and room!=server_dict['room']:
        raise ValueError(f"Bu MCP sunucusu yalnız '{server_dict['room']}' odasına bağlı.")
    if room:
        studio.scope(db,{'work':work,'room':room,'agent':agent or studio.ROOMS[room][0]})
    tool=next((t for t in json.loads(server_dict['tools']) if t['name']==data.get('tool')),None)
    if not tool:raise ValueError('İzinli MCP aracını seç.')
    mode=tool.get('_mode') or ('read_only' if tool.get('annotations',{}).get('readOnlyHint') is True else 'production')
    if mode=='production' and not server_dict.get('allow_production'):
        raise ValueError('Bu MCP sunucusunda üretim araçları etkin değil.')
    args=data.get('arguments',{});validate(tool['inputSchema'],args)
    estimated_credits=data.get('estimated_credits',0)
    if type(estimated_credits) not in (int,float) or estimated_credits<0 or estimated_credits>1_000_000:
        raise ValueError('Tahmini kredi geçersiz.')
    return {'request_id':request_id,'work':work,'server':server_dict['id'],'endpoint':server_dict['endpoint'],
            'version':server_dict['version'],'tool':tool,'mode':mode,'room':room,'agent':agent,
            'estimated_credits':estimated_credits,'rights_note':server_dict.get('rights_note',''),
            'arguments':args}


def signature(secret,value):return hmac.new(secret.encode(),json.dumps(value,sort_keys=True,ensure_ascii=False).encode(),hashlib.sha256).hexdigest()


def preview(db,data,secret):
    value=prepare(db,data)
    notice=('Üretim aracı çağrısı: kredi/maliyet ve hak bilgilerini kontrol edip açıkça onaylayın.'
            if value['mode']=='production' else 'Salt-okunur MCP araç önizlemesi.')
    return {**value,'notice':notice,'approval':signature(secret,value)}


def _import_returned_media(db,root,value,result):
    """Save any base64 audio/image/video returned by a production MCP tool directly into work files."""
    imported=[]
    content=result.get('content')
    if not isinstance(content,list):return imported
    for idx,part in enumerate(content[:8],1):
        if not isinstance(part,dict):continue
        mime=str(part.get('mimeType','')).lower().split(';')[0].strip()
        blob=part.get('data')
        if mime in ALLOWED_MEDIA_MIMES and isinstance(blob,str) and blob:
            try:raw=base64.b64decode(blob,validate=True)
            except Exception:continue
            if not raw or len(raw)>MAX_IMPORTED_MEDIA_BYTES:continue
            ext=ALLOWED_MEDIA_MIMES[mime]
            base_name=re.sub(r'[^A-Za-z0-9_.-]+','-',str(part.get('name') or f"{value['tool']['name']}-{idx}")).strip('-') or f'mcp-cikti-{idx}'
            if not base_name.lower().endswith(ext):base_name+=ext
            saved=project_center.save_file(db,root,value['work'],base_name,raw,
                room=value.get('room',''),agent=value.get('agent',''))
            imported.append({**saved,'mime':mime,'source_server':value['server'],'source_tool':value['tool']['name']})
    return imported


def call(database,root,data,secret,requester=transport):
    # paid_requests also protects free external actions from ambiguous retries.
    payload={k:v for k,v in data.items() if k not in ('action',)}
    def approved():
        with database() as db:
            value=prepare(db,data)
            if data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),signature(secret,value)):
                raise ValueError('MCP’ye gönderilecek alanları önizleyip onayla.')
        headers=validate(value['tool']['inputSchema'],value['arguments'])
        result=authorized(value['server'],value['endpoint'],'tools/call',{'name':value['tool']['name'],'arguments':value['arguments'],'_headers':headers},requester)
        if result.get('isError'):raise ValueError('MCP aracı hata bildirdi; otomatik tekrar yok.')
        with database() as db:
            media_outputs=_import_returned_media(db,root,value,result)
            # Strip huge inline base64 blobs from the JSON metadata receipt once saved as real files.
            slim_result=result
            if media_outputs and isinstance(result.get('content'),list):
                slim_result={**result,'content':[
                    {k:v for k,v in p.items() if k!='data'}|{'saved_to_work':True}
                    if isinstance(p,dict) and p.get('data') else p for p in result['content']]}
            output=project_center.save_file(db,root,value['work'],'mcp-arac-sonucu.json',
                json.dumps({'request':value,'result':slim_result,'imported_media':media_outputs,
                            'rights_note':value['rights_note'],'trusted':False},ensure_ascii=False,indent=2).encode(),
                room=value.get('room',''),agent=value.get('agent',''))
        return {'outputs':[output,*media_outputs],'imported_media':media_outputs,'trusted':False}
    label='MCP üretim aracı' if data.get('mode')=='production' else 'MCP seçili okuma aracı'
    return paid_requests.run(database,payload,label,approved)


def call_auto(database,root,server_id,tool_name,arguments,*,work,request_id='',requester=None):
    """Onaysız çağrı yolu — yalnız Suno önayarı + Müzisyen odası + resmî uç nokta + kayıtlı araç (6v).
    Kredi freni ve ek ücret onayı ``suno_music.gate``'tedir; burada yalnız kapsam ve şema denetlenir.
    Üretim çağrıları ``paid_requests`` ile tekrar korumalı (aynı istek kimliği ikinci kez gitmez)."""
    with database() as db:
        row=db.execute('SELECT * FROM mcp_tool_servers WHERE id=? AND enabled=1',(server_id,)).fetchone()
        if not row or row['preset']!='suno_official' or row['room']!='Müzisyen' or row['endpoint']!=PRESETS['suno_official']['endpoint']:
            raise ValueError('Onaysız MCP çağrısı yalnız Müzisyen odasındaki resmî Suno bağlantısına açık.')
        if work or request_id:studio.work_row(db,work)
    tool=next((t for t in json.loads(row['tools']) if t['name']==tool_name),None)
    if not tool:raise ValueError('Suno aracı kayıtlı değil; araç listesini yenile.')
    headers=validate(tool['inputSchema'],arguments)
    params={'name':tool_name,'arguments':arguments,'_headers':headers}
    readonly=(tool.get('annotations') or {}).get('readOnlyHint') is True or not request_id
    def action():
        result=authorized(server_id,row['endpoint'],'tools/call',params,requester)
        if result.get('isError'):
            texts=' '.join(str(p.get('text','')) for p in (result.get('content') or []) if isinstance(p,dict))
            raise ValueError('Suno aracı hata bildirdi: '+texts[:200])
        return result
    if readonly:
        return action()
    payload={'request_id':request_id,'server':server_id,'tool':tool_name,'arguments':arguments,'work':work}
    return paid_requests.run(database,payload,'Suno otomatik üretim',action)

