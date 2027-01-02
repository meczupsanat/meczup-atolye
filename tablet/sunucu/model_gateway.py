"""Explicitly approved alternate text providers with the common usage ledger.

Models/rates are user-registered evidence, not guessed current provider prices.
Responses API and Messages API are called directly, with no automatic fallback.
"""
import json
import os
import re
import urllib.request
import urllib.error
from datetime import datetime,timezone,timedelta

import model_usage
import paid_requests
import secret_store
import workspace_tools as studio

KEYS={}
BEKLE=300  # saniye: cevap tek parça gelir; evdeki bilgisayar uzun yazıyı 60 saniyede bitiremez
ENDPOINTS={'openai':'https://api.openai.com/v1/responses',
           'anthropic':'https://api.anthropic.com/v1/messages',
           'local_openai':'http://127.0.0.1:11434/v1/chat/completions'}
KESIK='Model cevabı yarıda kesti (çıktı sınırı doldu).'
DOCS={'openai':'https://developers.openai.com/api/reference/resources/responses/methods/create',
      'anthropic':'https://platform.claude.com/docs/en/api/messages/create',
      'local_openai':'https://github.com/ollama/ollama/blob/main/docs/openai.md'}


def initialize(db):
    db.execute('''CREATE TABLE IF NOT EXISTS text_provider_configs(
      id TEXT PRIMARY KEY,provider TEXT NOT NULL,model TEXT NOT NULL,version INTEGER NOT NULL,
      input_rate INTEGER NOT NULL,output_rate INTEGER NOT NULL,max_tokens INTEGER NOT NULL,
      price_source TEXT NOT NULL,checked TEXT NOT NULL,enabled INTEGER NOT NULL,
      UNIQUE(provider,model))''')
    cols={row[1] for row in db.execute('PRAGMA table_info(text_provider_configs)')}
    if 'endpoint_url' not in cols:
        db.execute("ALTER TABLE text_provider_configs ADD COLUMN endpoint_url TEXT NOT NULL DEFAULT ''")


def key(provider):
    if provider=='local_openai':
        return KEYS.get(provider) or os.getenv('MECZUP_LOCAL_MODEL_KEY','local-open-source').strip() or 'local-open-source'
    return KEYS.get(provider) or os.getenv({'openai':'MECZUP_OPENAI_KEY','anthropic':'MECZUP_ANTHROPIC_KEY'}[provider],'').strip()


def restore(data_dir, clear_ephemeral=False):
    if clear_ephemeral:
        KEYS.clear()
    saved=secret_store.get_secret(data_dir,'model_gateway')
    if isinstance(saved,dict):
        for provider,val in saved.items():
            if provider in ENDPOINTS and isinstance(val,str) and val.strip():
                KEYS[provider]=val.strip()


def configure(db,data,data_dir=None):
    provider=data.get('provider')
    if provider not in ENDPOINTS:raise ValueError('Destekli model sağlayıcısını seç.')
    model=studio.field(data,'model',100)
    if not re.fullmatch('[A-Za-z0-9._:/-]{1,100}',model):raise ValueError('Model kimliği geçersiz.')
    if provider=='local_openai':
        rates=[int(data.get('input_rate',0) or 0),int(data.get('output_rate',0) or 0)]
        endpoint_url=studio.field(data,'endpoint_url',300,False) or ENDPOINTS['local_openai']
        if not endpoint_url.startswith(('http://127.0.0.1:','http://localhost:','https://')):
            raise ValueError('Yerel açık kaynak model adresi 127.0.0.1, localhost veya https:// olmalı.')
        source=studio.field(data,'price_source',300,False) or DOCS['local_openai']
        checked=studio.field(data,'checked',40,False) or studio.stamp()
    else:
        rates=[data.get('input_rate'),data.get('output_rate')]
        if any(type(r) is not int or not 0<=r<=10**12 for r in rates):raise ValueError('Milyon token başına USD mikro birim tarifesini gir.')
        endpoint_url=ENDPOINTS[provider]
        source=studio.https_link({'url':data.get('price_source')})
        checked=studio.field(data,'checked',40)
        date=datetime.fromisoformat(checked)
        if date.tzinfo is None or not datetime.now(timezone.utc)-timedelta(days=30)<=date<=datetime.now(timezone.utc)+timedelta(minutes=5):
            raise ValueError('Tarife son 30 gün içinde kontrol edilmiş ve saat dilimli olmalı.')
    maximum=data.get('max_tokens',model_usage.OUTPUT_LIMIT)  # düşünme dahil; 1600 yazıyı yarıda kesiyordu (30)
    if type(maximum) is not int or not 32<=maximum<=8192:raise ValueError('Çıktı sınırı 32–8192 token olmalı.')
    if data.get('confirmed') is not True:raise ValueError('Model, tarife ve kaynağını onayla.')
    old=db.execute('SELECT id,version FROM text_provider_configs WHERE provider=? AND model=?',(provider,model)).fetchone()
    identity=old['id'] if old else studio.identifier();version=old['version']+1 if old else 1
    db.execute(
        '''INSERT OR REPLACE INTO text_provider_configs
           (id,provider,model,version,input_rate,output_rate,max_tokens,price_source,checked,enabled,endpoint_url)
           VALUES(?,?,?,?,?,?,?,?,?,1,?)''',
        (identity,provider,model,version,*rates,maximum,source,checked,endpoint_url))
    secret=data.get('api_key')
    remember=data.get('remember', True) is not False
    if secret is not None:
        if not isinstance(secret,str) or len(secret)>4096:raise ValueError('Anahtar biçimini kontrol et.')
        cleaned=secret.strip()
        if cleaned:
            KEYS[provider]=cleaned
            if data_dir is not None:
                if remember:secret_store.put_secret(data_dir,'model_gateway',cleaned,key=provider)
                else:secret_store.remove_secret(data_dir,'model_gateway',key=provider)
        else:
            KEYS.pop(provider,None)
            if data_dir is not None:secret_store.remove_secret(data_dir,'model_gateway',key=provider)
    return {'id':identity,'version':version,'remembered':bool(remember and KEYS.get(provider)),
            'credentials_in_memory_only':not bool(remember and data_dir is not None)}


def configuration(db,identity):
    row=db.execute('SELECT * FROM text_provider_configs WHERE id=? AND enabled=1',(identity,)).fetchone()
    if not row:raise ValueError('Etkin model bağlantısını seç.')
    row=dict(row)
    if datetime.now(timezone.utc)-datetime.fromisoformat(row['checked'])>timedelta(days=30):raise ValueError('Model tarifesi bayat; kaynağı yeniden kontrol et.')
    return row


def listing(db,data_dir=None):
    saved=secret_store.get_secret(data_dir,'model_gateway') if data_dir else {}
    return [{**dict(r),'connected':bool(key(r['provider'])),
             'remembered':bool(isinstance(saved,dict) and saved.get(r['provider'])),
             'documentation':DOCS[r['provider']]}
            for r in db.execute('SELECT * FROM text_provider_configs ORDER BY provider,model')]


def bound(config,prompt):
    if not isinstance(prompt,str) or not 1<=len(prompt.encode())<=250000:raise ValueError('Model bağlamı boyut sınırını aştı.')
    # Conservative local reservation; provider usage remains distinct from invoice.
    return ((len(prompt.encode())+512)*config['input_rate']+config['max_tokens']*config['output_rate']+999999)//1000000


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


def request(config,prompt):
    provider=config['provider'];secret=key(provider)
    if not secret and provider!='local_openai':raise ValueError('Model hesabı bağlı değil.')
    if provider=='openai':
        headers={'Content-Type':'application/json','Authorization':'Bearer '+secret}
        payload={'model':config['model'],'input':prompt,'max_output_tokens':config['max_tokens'],'store':False}
    elif provider=='local_openai':
        headers={'Content-Type':'application/json'}
        if secret and secret!='local-open-source':
            headers['Authorization']='Bearer '+secret
        payload={'model':config['model'],'messages':[{'role':'user','content':prompt}],
                 'max_tokens':config['max_tokens']}
    else:
        headers={'Content-Type':'application/json','x-api-key':secret,'anthropic-version':'2023-06-01'}
        payload={'model':config['model'],'messages':[{'role':'user','content':prompt}],
                 'max_tokens':config['max_tokens']}
    target_url=(config.get('endpoint_url') or '').strip() or ENDPOINTS[provider]
    if provider=='local_openai' and not target_url.rstrip('/').endswith('/chat/completions'):
        target_url=target_url.rstrip('/')+'/chat/completions'  # ekranın önerdiği adres `…/v1`; tek başına 404 döner
    req=urllib.request.Request(target_url,data=json.dumps(payload).encode(),headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=BEKLE) as response:
            raw=response.read(4*1024*1024+1)
        if len(raw)>4*1024*1024:raise ValueError('Model yanıtı sınırı aştı.')
        return json.loads(raw)
    except (OSError,ValueError):
        raise RuntimeError('Model yanıtı güvenle alınamadı. Aynı istek otomatik yinelenmeyecek.') from None


def call(database,identity,prompt,*,work='',subject='',expected_version=None,requester=None,maximum_approved=None,kesik_olur=False):
    """``kesik_olur``: sohbette sınırda kesilen cevabın eldeki kısmı gösterilir; işte ve paylaşımda bitmiş sayılmaz (30)."""
    tam_mi=lambda answer:answer
    with database() as db:
        config=configuration(db,identity)
        if expected_version is not None and config['version']!=expected_version:raise ValueError('Model ayarı değişti. Yeniden önizle.')
        import autonomy_policy
        if not autonomy_policy.gateway_allows_book_text(config):
            import kitap_metni
            if not kitap_metni.ucretsiz_olur(db,work):raise ValueError(autonomy_policy.BOOK_CHANNEL_MESSAGE)
            prompt,kisa=kitap_metni.kisalt(db,prompt)  # ADR-080: kitaptan yalnız açık pay gider
            if kisa:
                def tam_mi(answer):
                    if not kitap_metni.tam_istedi(answer):return answer
                    if work:raise RuntimeError(kitap_metni.YOK_TAM)
                    return kitap_metni.TAM_SOZ
        cap=model_usage.budget(db,work)
        if config['provider']!='local_openai' and cap==0:raise ValueError('Bu eserin kayıtlı model sınırı sıfır.')
        maximum=0 if config['provider']=='local_openai' else bound(config,prompt)
        if maximum_approved is not None and maximum>maximum_approved:raise ValueError('Model rezervasyonu onaylı çalışma sınırını aşıyor.')
    if config['provider']=='local_openai':
        response=(requester or request)(config,prompt)
        choices=response.get('choices') or []
        answer=str(((choices[0].get('message') or {}).get('content','')) if choices else '')
        if not answer.strip():raise RuntimeError('Yerel model boş metin döndürdü.')
        if not kesik_olur and choices[0].get('finish_reason')=='length':raise RuntimeError(KESIK)
        return answer[:24000]
    with model_usage.reserve(database,work,subject,'Model · '+config['provider'],
            config['provider']+':'+config['model'],maximum,required_cap=cap) as receipt:
        response=(requester or request)(config,prompt)
        if config['provider']=='openai':
            answer=''.join(part.get('text','') for item in response.get('output',[]) if item.get('type')=='message'
                for part in item.get('content',[]) if part.get('type')=='output_text')
        else:answer=''.join(part.get('text','') for part in response.get('content',[]) if part.get('type')=='text')
        usage=response.get('usage') or {};a=usage.get('input_tokens');b=usage.get('output_tokens')
        if type(a) is int and type(b) is int and a>=0 and b>=0:
            charge=(a*config['input_rate']+b*config['output_rate']+999999)//1000000
            model_usage.finish(database,receipt,charge,a,b)
        if not answer.strip():raise RuntimeError('Model boş metin döndürdü; kullanım kaydını kontrol et.')
        if not kesik_olur and (response.get('stop_reason')=='max_tokens' or (response.get('incomplete_details') or {}).get('reason')=='max_output_tokens'):
            raise RuntimeError(KESIK)
        return tam_mi(answer[:24000])
