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
from urllib.parse import urlencode, urlsplit

import paid_requests
import project_center
import secret_store
import workspace_tools as studio
import build_info
import html

VERSION='2025-03-26'
KEYS={}
REFRESH_GRANTS={}
OAUTH_PENDING={}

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
    ):
        if column not in existing:
            db.execute(f'ALTER TABLE mcp_tool_servers ADD COLUMN {column} {definition}')


def endpoint(url):
    value=studio.https_link({'url':url});parsed=urlsplit(value)
    if not value or parsed.port not in (None,443) or parsed.fragment:raise ValueError('Standart portlu açık HTTPS MCP adresi gerekli.')
    return value


def _global_https_post(url,body_bytes,headers,*,max_bytes=1024*1024):
    parsed=urlsplit(endpoint(url));addresses=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError('MCP özel/yerel ağ adresine bağlanamaz.')
    connection=http.client.HTTPSConnection(parsed.hostname,443,timeout=45)
    connection._create_connection=lambda address,timeout,source_address=None:socket.create_connection((addresses[0][4][0],443),timeout,source_address)
    try:
        connection.request('POST',(parsed.path or '/')+('?'+parsed.query if parsed.query else ''),body_bytes,headers)
        response=connection.getresponse();raw=response.read(max_bytes+1)
        if response.status!=200 or len(raw)>max_bytes:
            raise ValueError('MCP yanıtı başarısız/büyük; yönlendirme ve otomatik tekrar yok.')
        return response.getheader('Content-Type',''),raw
    finally:
        connection.close()


def transport(url,method,params,secret=''):
    request_id=studio.identifier()
    body={'jsonrpc':'2.0','id':request_id,'method':method,'params':{**params,'_meta':{
        'io.modelcontextprotocol/protocolVersion':VERSION,
        'io.modelcontextprotocol/clientInfo':{'name':'MeczupAtolye','version':build_info.VERSION},
        'io.modelcontextprotocol/clientCapabilities':{}}}}
    headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream',
        'MCP-Protocol-Version':VERSION,'Mcp-Method':method}
    if method=='tools/call':
        name=params['name']
        headers['Mcp-Name']=name  # Locally restricted ASCII tool names.
        for key,value in params.pop('_headers',{}).items():headers[key]=value
        body['params'].pop('_headers',None)
    if secret:headers['Authorization']='Bearer '+secret
    content_type,raw=_global_https_post(url,json.dumps(body).encode(),headers,max_bytes=MAX_IMPORTED_MEDIA_BYTES+1024*1024)
    if content_type.startswith('text/event-stream'):
        messages=[];event=[]
        for line in raw.decode().replace('\r\n','\n').split('\n')+['']:
            if not line:
                if event:messages.append(json.loads('\n'.join(event)));event=[]
            elif line.startswith('data:'):event.append(line[5:].lstrip())
        replies=[m for m in messages if m.get('id')==request_id and 'method' not in m]
        if len(replies)!=1:raise ValueError('MCP tek nihai yanıt döndürmedi.')
        result=replies[0]
    else:result=json.loads(raw)
    if result.get('jsonrpc')!='2.0' or result.get('id')!=request_id or result.get('error'):raise ValueError('MCP protokolü veya araç yanıtı başarısız.')
    answer=result.get('result')
    if not isinstance(answer,dict) or answer.get('resultType','complete')!='complete':raise ValueError('Bu MCP aracı ek etkileşim istiyor; otomatik yetki verilmeyecek.')
    return answer


def restore(data_dir, clear_ephemeral=False):
    if clear_ephemeral:
        KEYS.clear()
        REFRESH_GRANTS.clear()
    saved=secret_store.get_secret(data_dir,'mcp_tokens')
    if isinstance(saved,dict):
        for srv,entry in saved.items():
            if isinstance(entry,dict) and isinstance(entry.get('access_token'),str) and entry['access_token'].strip():
                KEYS[srv]=entry['access_token'].strip()
                if entry.get('refresh_token') and entry.get('token_url') and entry.get('client_id'):
                    REFRESH_GRANTS[srv]={
                        'refresh_token':entry['refresh_token'],
                        'token_url':entry['token_url'],
                        'client_id':entry['client_id'],
                    }
            elif isinstance(entry,str) and entry.strip():
                KEYS[srv]=entry.strip()


def renew_oauth(server_id,data_dir=None,exchanger=None):
    grant=REFRESH_GRANTS.get(server_id)
    if not grant:
        raise ValueError('Bu MCP sunucusu için kayıtlı yenileme belirteci yok.')
    form={'grant_type':'refresh_token','refresh_token':grant['refresh_token'],'client_id':grant['client_id']}
    if exchanger is not None:
        token_data=exchanger(grant['token_url'],form)
    else:
        _,raw=_global_https_post(grant['token_url'],urlencode(form).encode(),
            {'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'})
        token_data=json.loads(raw)
    access_token=str((token_data or {}).get('access_token','')).strip()
    if not access_token:
        raise ValueError('MCP OAuth yenilemesi geçerli erişim belirteci döndürmedi.')
    new_refresh=str((token_data or {}).get('refresh_token') or grant['refresh_token']).strip()
    KEYS[server_id]=access_token
    grant['refresh_token']=new_refresh
    if data_dir is not None and secret_store.get_secret(data_dir,'mcp_tokens',server_id) is not None:
        secret_store.put_secret(data_dir,'mcp_tokens',{'access_token':access_token,**grant},key=server_id)
    return {'server':server_id,'connected':True,'renewed':True}


def oauth_start(data):
    """Create a PKCE OAuth authorization URL for an HTTPS MCP server (e.g. official Suno MCP)."""
    server_id=studio.field(data,'server',32,False) or studio.identifier()
    auth_url=endpoint(data.get('authorize_url'))
    token_url=endpoint(data.get('token_url'))
    client_id=studio.field(data,'client_id',160)
    redirect_uri=studio.field(data,'redirect_uri',300)
    if not redirect_uri.startswith(('http://127.0.0.1:','http://localhost:','https://')):
        raise ValueError('Geçerli bir OAuth dönüş adresi gerekli.')
    scope=studio.field(data,'scope',200,False) or 'mcp'
    remember=data.get('remember', True) is not False
    verifier=secrets.token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    state=secrets.token_hex(16)
    OAUTH_PENDING[state]={'server':server_id,'token_url':token_url,'client_id':client_id,
                          'redirect_uri':redirect_uri,'verifier':verifier,'remember':remember,
                          'created':studio.stamp()}
    query=urlencode({'response_type':'code','client_id':client_id,'redirect_uri':redirect_uri,
                     'scope':scope,'state':state,'code_challenge':challenge,'code_challenge_method':'S256'})
    sep='&' if '?' in auth_url else '?'
    return {'server':server_id,'state':state,'authorize_url':auth_url+sep+query,
            'notice':'Tarayıcıda hesabınızla onaylayın; belirteç veritabanına, yedeğe veya GitHub’a yazılmaz.'}


def oauth_finish(data,exchanger=None,data_dir=None):
    """Complete PKCE OAuth exchange and bind access token (+ optional encrypted vault persistence)."""
    state=studio.field(data,'state',64)
    code=studio.field(data,'code',512)
    pending=OAUTH_PENDING.pop(state,None)
    if not pending:raise ValueError('OAuth oturumu geçersiz veya süresi doldu; yeniden başlat.')
    form={'grant_type':'authorization_code','code':code,'client_id':pending['client_id'],
          'redirect_uri':pending['redirect_uri'],'code_verifier':pending['verifier']}
    if exchanger is not None:
        token_data=exchanger(pending['token_url'],form)
    else:
        _,raw=_global_https_post(pending['token_url'],urlencode(form).encode(),
            {'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'})
        token_data=json.loads(raw)
    access_token=str((token_data or {}).get('access_token','')).strip()
    if not access_token:raise ValueError('MCP OAuth sunucusu geçerli erişim belirteci döndürmedi.')
    refresh_token=str((token_data or {}).get('refresh_token','')).strip()
    srv=pending['server']
    KEYS[srv]=access_token
    if refresh_token:
        REFRESH_GRANTS[srv]={'refresh_token':refresh_token,'token_url':pending['token_url'],'client_id':pending['client_id']}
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
            'stored_in_memory_only':not bool(remember and data_dir is not None)}


def oauth_callback_html(params,data_dir=None):
    state=str(params.get('state','') or '').strip()
    code=str(params.get('code','') or '').strip()
    err=str(params.get('error','') or '').strip()
    if err:
        msg=f'OAuth sağlayıcısı bağlantıyı reddetti: {html.escape(err)}'
        ok=False
    elif not state or not code:
        msg='Eksik OAuth state veya code parametresi.'
        ok=False
    else:
        try:
            done=oauth_finish({'state':state,'code':code},data_dir=data_dir)
            msg=f"MCP bağlantısı tamamlandı ({html.escape(done['server'])}). Bu sekmeyi kapatıp Meczup Atölye’ye dönebilirsiniz."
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


def schema_supported(schema,seen=None):
    if not isinstance(schema,dict):return False
    # Deliberately accept only a fully validated primitive/object subset.
    if set(schema)-{'type','properties','required','additionalProperties','description','title','enum','minimum','maximum','minLength','maxLength','default','x-mcp-header'}:return False
    for key in ('minimum','maximum','minLength','maxLength'):
        if key in schema and (type(schema[key]) not in (int,float) or abs(schema[key])>2**53):return False
    if 'enum' in schema and (not isinstance(schema['enum'],list) or len(schema['enum'])>100):return False
    kind=schema.get('type')
    if kind not in ('object','string','integer','boolean','number'):return False
    if 'x-mcp-header' in schema:
        header=schema['x-mcp-header']
        if kind not in ('string','integer','boolean') or not isinstance(header,str) or not re.fullmatch("[!#$%&'*+.^_`|~A-Za-z0-9-]+",header):return False
        seen=set() if seen is None else seen
        if header.lower() in seen:return False
        seen.add(header.lower())
    if kind=='object':
        props=schema.get('properties',{})
        if not isinstance(props,dict) or len(props)>30 or not all(isinstance(k,str) and schema_supported(v,seen) for k,v in props.items()):return False
        required=schema.get('required',[])
        if not isinstance(required,list) or not all(k in props for k in required):return False
    return True


def validate(schema,value,headers=None):
    headers={} if headers is None else headers;kind=schema['type']
    if kind=='object':
        props=schema.get('properties',{})
        if not isinstance(value,dict) or set(value)-set(props) or any(k not in value for k in schema.get('required',[])):raise ValueError('MCP araç alanları eksik veya izin dışı.')
        for key,item in value.items():validate(props[key],item,headers)
    elif kind=='string':
        if not isinstance(value,str) or not schema.get('minLength',0)<=len(value)<=min(schema.get('maxLength',8000),8000):raise ValueError('MCP metin alanı geçersiz.')
    elif kind=='boolean':
        if type(value) is not bool:raise ValueError('MCP evet/hayır alanı geçersiz.')
    elif kind in ('number','integer'):
        import math
        if type(value) not in ((int,) if kind=='integer' else (int,float)) or not math.isfinite(value) or not max(schema.get('minimum',-2**53+1),-2**53+1)<=value<=min(schema.get('maximum',2**53-1),2**53-1):raise ValueError('MCP sayı alanı geçersiz.')
    if 'enum' in schema and value not in schema['enum']:raise ValueError('MCP alanında izinli değeri seç.')
    if 'x-mcp-header' in schema:
        raw=str(value).lower() if type(value) is bool else str(value)
        # Protocol sentinel preserves UTF-8 and prevents header injection.
        if not raw.isascii() or any(ord(c)<32 or ord(c)==127 for c in raw) or raw.strip()!=raw or raw.startswith('=?base64?'):
            raw='=?base64?'+base64.b64encode(raw.encode()).decode()+'?='
        headers['Mcp-Param-'+schema['x-mcp-header']]=raw
    return headers


def discover(data,requester=transport):
    if data.get('confirmed') is not True:raise ValueError('Bu açık MCP sunucusunun araç listesini okumayı onayla.')
    url=endpoint(data.get('endpoint'))
    server_id=studio.field(data,'id',32,False)
    secret=studio.field(data,'api_key',4096,False) or (KEYS.get(server_id,'') if server_id else '')
    allow_production=bool(data.get('allow_production'))
    result=requester(url,'tools/list',{},secret)
    if result.get('nextCursor'):raise ValueError('Bu sunucu sayfalı araç listesi döndürdü; dar bir uç nokta seç.')
    tools=[]
    for tool in result.get('tools',[])[:100]:
        if not (isinstance(tool,dict) and re.fullmatch('[A-Za-z0-9_.-]{1,100}',str(tool.get('name',''))) and schema_supported(tool.get('inputSchema'),set())):
            continue
        readonly=tool.get('annotations',{}).get('readOnlyHint') is True
        if readonly or allow_production:
            tools.append({**tool,'_mode':'read_only' if readonly else 'production'})
    notice=('Üretim araçları açık; her çağrıda maliyet/kredi önizlemesi ve açık kullanıcı onayı zorunludur.'
            if allow_production else
            'ReadOnlyHint bir sunucu beyanıdır. Yalnız güvendiğin, ücret/yayın/emir çalıştırmayan araçları etkinleştir.')
    return {'endpoint':url,'tools':tools,'protocol':VERSION,'allow_production':allow_production,'notice':notice}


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
    old=db.execute('SELECT * FROM mcp_tool_servers WHERE id=?',(identity,)).fetchone()
    version=old['version']+1 if old else 1
    db.execute('INSERT OR REPLACE INTO mcp_tool_servers(id,name,endpoint,version,tools,enabled,created,auth_mode,allow_production,room,agent,rights_note) VALUES(?,?,?,?,?,1,?,?,?,?,?,?)',
        (identity,name,found['endpoint'],version,json.dumps(tools),studio.stamp(),
         auth_mode,int(found['allow_production']),room,agent,rights_note))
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


def listing(db,data_dir=None):
    saved=secret_store.get_secret(data_dir,'mcp_tokens') if data_dir else {}
    items=[]
    for r in db.execute('SELECT * FROM mcp_tool_servers WHERE enabled=1'):
        row=dict(r)
        row['tools']=json.loads(row['tools'])
        row['allow_production']=bool(row.get('allow_production',0))
        row['credential_in_memory']=row['id'] in KEYS
        row['remembered']=bool(isinstance(saved,dict) and saved.get(row['id']))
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
        result=requester(value['endpoint'],'tools/call',{'name':value['tool']['name'],'arguments':value['arguments'],'_headers':headers},KEYS.get(value['server'],''))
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

