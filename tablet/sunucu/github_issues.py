"""D14(f) — kabul raporu ve hata taslakları GitHub'a elle gitmez: sınırlı belirteçle sahip onayında tek dokunuş.

Belirteç ince ayarlı (fine-grained) olmalı ve yalnız tek depoda "Issues: Read and write" izni taşımalı; depo gizliyse
(L13) yeni sürüm denetimi için "Actions: Read" ve "Contents: Read" de eklenir (``guncelleme``, salt okuma). Atölye
başka hiçbir GitHub işlemi yapmaz (kod, dal, PR yok). Belirteç gizli kasada (``secret_store``) durur, veritabanına
ve yedeğe girmez. "GitHub'a gönder" dokunuşu sahibin onayıdır (S2); sohbette bildirdiği hata ise dokunuşsuz gider
(ADR-072). Gönderilen her taslağın adresi geri döner.
"""
import json
import re
import urllib.error
import urllib.request

import secret_store

NAMESPACE = 'github_issues'
API = 'https://api.github.com'
REPO = re.compile(r'^[A-Za-z0-9_.-]{1,39}/[A-Za-z0-9_.-]{1,100}$')
TOKEN = re.compile(r'^(github_pat_[A-Za-z0-9_]{20,255}|ghp_[A-Za-z0-9]{30,255})$')
LABEL = 'atolye-taslak'


class Belirsiz(ValueError):
    """GitHub'ın cevabı okunamadı: iş açılmış da olabilir; kendiliğinden yeniden gönderilmez."""


def status(data_dir):
    saved = secret_store.get_secret(data_dir, NAMESPACE) or {}
    return {'connected': bool(saved.get('token')), 'repo': saved.get('repo', ''),
            'note': 'Sınırlı belirteç: yalnız bu depoda Issues yazma; depo gizliyse yeni sürüm denetimi için Actions '
                    've Contents okuma da. Atölye kod, dal ya da PR’a dokunmaz.'}


def configure(data_dir, data):
    repo = str(data.get('repo') or '').strip()
    token = str(data.get('token') or '').strip()
    if not REPO.fullmatch(repo):
        raise ValueError('Depoyu sahip/ad biçiminde yaz (ör. meczupsanat/meczup-atolye).')
    if not TOKEN.fullmatch(token):
        raise ValueError('İnce ayarlı GitHub belirteci gerekli (github_pat_…); yalnız bu depoda Issues yazma izniyle '
                         '(depo gizliyse Actions ve Contents okuma da).')
    secret_store.put_secret(data_dir, NAMESPACE, {'repo': repo, 'token': token})
    return status(data_dir)


def forget(data_dir):
    secret_store.remove_secret(data_dir, NAMESPACE)
    return status(data_dir)


def _post(url, token, payload, requester=None):
    if requester:
        return requester(url, token, payload)
    request = urllib.request.Request(url, json.dumps(payload).encode(), method='POST', headers={
        'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28', 'Content-Type': 'application/json', 'User-Agent': 'MeczupAtolye/1'})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read(1_000_000))
    except urllib.error.HTTPError as exc:
        reason = {401: 'belirteç geçersiz ya da süresi doldu', 403: 'belirtecin bu depoda Issues yazma izni yok',
                  404: 'depo bulunamadı ya da belirteç bu depoya kapalı', 410: 'depoda Issues kapalı'}.get(exc.code, f'HTTP {exc.code}')
        raise ValueError('GitHub taslağı gönderilemedi: ' + reason + '.') from None


def send(data_dir, title, body, *, requester=None):
    saved = secret_store.get_secret(data_dir, NAMESPACE) or {}
    if not saved.get('token'):
        raise ValueError('GitHub bağlı değil: Ayarlar → Bağlantılar → GitHub.')
    title = ' '.join(str(title or '').split())[:240] or 'Atölye taslağı'
    body = str(body or '')[:60000]
    data = _post(f"{API}/repos/{saved['repo']}/issues", saved['token'],
                 {'title': title, 'body': body, 'labels': [LABEL]}, requester)
    url = str((data or {}).get('html_url') or '')
    if not url.startswith('https://github.com/'):
        raise Belirsiz('GitHub yanıtı okunamadı; taslak gönderilmemiş olabilir, depoda kontrol et.')
    return {'url': url, 'number': data.get('number'), 'repo': saved['repo']}
