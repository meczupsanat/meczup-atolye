"""Explicit, pinned read-only MCP tools over modern Streamable HTTP.

This client supports the 2026-07-28 stateless, complete-result subset only.
No sampling, elicitation, subscriptions, redirects, automatic tools or shell.
"""
import base64
import hashlib
import hmac
import http.client
import ipaddress
import json
import re
import socket
from urllib.parse import urlsplit

import paid_requests
import project_center
import workspace_tools as studio
import build_info

VERSION='2026-07-28'
KEYS={}


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS mcp_tool_servers(
      id TEXT PRIMARY KEY,name TEXT NOT NULL,endpoint TEXT NOT NULL,version INTEGER NOT NULL,
      tools TEXT NOT NULL,enabled INTEGER NOT NULL,created TEXT NOT NULL)''')


def endpoint(url):
    value=studio.https_link({'url':url});parsed=urlsplit(value)
    if not value or parsed.port not in (None,443) or parsed.fragment:raise ValueError('Standart portlu açık HTTPS MCP adresi gerekli.')
    return value


def transport(url,method,params,secret=''):
    parsed=urlsplit(endpoint(url));addresses=socket.getaddrinfo(parsed.hostname,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):raise ValueError('MCP özel/yerel ağ adresine bağlanamaz.')
    connection=http.client.HTTPSConnection(parsed.hostname,443,timeout=45)
    connection._create_connection=lambda address,timeout,source_address=None:socket.create_connection((addresses[0][4][0],443),timeout,source_address)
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
    try:
        connection.request('POST',(parsed.path or '/')+('?' + parsed.query if parsed.query else ''),json.dumps(body).encode(),headers)
        response=connection.getresponse();raw=response.read(1024*1024+1)
        if response.status!=200 or len(raw)>1024*1024:raise ValueError('MCP yanıtı başarısız/büyük; yönlendirme ve otomatik tekrar yok.')
        if response.getheader('Content-Type','').startswith('text/event-stream'):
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
    finally:connection.close()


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
    url=endpoint(data.get('endpoint'));secret=studio.field(data,'api_key',4096,False)
    result=requester(url,'tools/list',{},secret)
    if result.get('nextCursor'):raise ValueError('Bu sunucu sayfalı araç listesi döndürdü; dar bir uç nokta seç.')
    tools=[]
    for tool in result.get('tools',[])[:100]:
        if isinstance(tool,dict) and re.fullmatch('[A-Za-z0-9_.-]{1,100}',str(tool.get('name',''))) and tool.get('annotations',{}).get('readOnlyHint') is True and schema_supported(tool.get('inputSchema'),set()):tools.append(tool)
    return {'endpoint':url,'tools':tools,'protocol':VERSION,'notice':'ReadOnlyHint bir sunucu beyanıdır. Yalnız güvendiğin, ücret/yayın/emir çalıştırmayan araçları etkinleştir.'}


def configure(db,data,requester=transport):
    found=discover(data,requester);selected=data.get('tools')
    if not isinstance(selected,list) or not selected or len(selected)>20:raise ValueError('Etkinleşecek okuma araçlarını seç.')
    tools=[t for t in found['tools'] if t['name'] in selected]
    if len(tools)!=len(selected):raise ValueError('Araç listesi veya şema değişmiş.')
    name=studio.field(data,'name',100);identity=studio.field(data,'id',32,False) or studio.identifier()
    old=db.execute('SELECT * FROM mcp_tool_servers WHERE id=?',(identity,)).fetchone()
    version=old['version']+1 if old else 1
    db.execute('INSERT OR REPLACE INTO mcp_tool_servers VALUES(?,?,?,?,?,1,?)',(identity,name,found['endpoint'],version,json.dumps(tools),studio.stamp()))
    secret=studio.field(data,'api_key',4096,False)
    if secret:KEYS[identity]=secret
    else:KEYS.pop(identity,None)
    return {'id':identity,'version':version}


def listing(db):return [{**dict(r),'tools':json.loads(r['tools']),'credential_in_memory':r['id'] in KEYS} for r in db.execute('SELECT * FROM mcp_tool_servers WHERE enabled=1')]


def prepare(db,data):
    work=studio.field(data,'work',32);studio.work_row(db,work)
    request_id=studio.field(data,'request_id',32)
    if not re.fullmatch('[a-f0-9]{32}',request_id):raise ValueError('Tekil MCP çağrı kimliği gerekli.')
    server=db.execute('SELECT * FROM mcp_tool_servers WHERE id=? AND enabled=1',(data.get('server'),)).fetchone()
    if not server:raise ValueError('Etkin MCP sunucusunu seç.')
    tool=next((t for t in json.loads(server['tools']) if t['name']==data.get('tool')),None)
    if not tool:raise ValueError('İzinli MCP okuma aracını seç.')
    args=data.get('arguments',{});validate(tool['inputSchema'],args)
    return {'request_id':request_id,'work':work,'server':server['id'],'endpoint':server['endpoint'],
            'version':server['version'],'tool':tool,'arguments':args}


def signature(secret,value):return hmac.new(secret.encode(),json.dumps(value,sort_keys=True,ensure_ascii=False).encode(),hashlib.sha256).hexdigest()


def preview(db,data,secret):
    value=prepare(db,data);return {**value,'approval':signature(secret,value)}


def call(database,root,data,secret,requester=transport):
    # paid_requests also protects free external actions from ambiguous retries.
    payload={k:v for k,v in data.items() if k not in ('action',)}
    def approved():
        with database() as db:
            value=prepare(db,data)
            if data.get('confirmed') is not True or not hmac.compare_digest(str(data.get('approval','')),signature(secret,value)):raise ValueError('MCP’ye gönderilecek alanları önizleyip onayla.')
        headers=validate(value['tool']['inputSchema'],value['arguments'])
        result=requester(value['endpoint'],'tools/call',{'name':value['tool']['name'],'arguments':value['arguments'],'_headers':headers},KEYS.get(value['server'],''))
        if result.get('isError'):raise ValueError('MCP aracı hata bildirdi; otomatik tekrar yok.')
        with database() as db:
            output=project_center.save_file(db,root,value['work'],'mcp-arac-sonucu.json',json.dumps({'request':value,'result':result,'trusted':False},ensure_ascii=False,indent=2).encode())
        return {'outputs':[output],'trusted':False}
    return paid_requests.run(database,payload,'MCP seçili okuma aracı',approved)
