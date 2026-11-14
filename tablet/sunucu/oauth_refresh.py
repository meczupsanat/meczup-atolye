"""Optional, in-memory OAuth refresh grants for connected accounts."""
from base64 import b64encode
import json
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINTS = {
    'youtube': 'https://oauth2.googleapis.com/token',
    'x': 'https://api.x.com/2/oauth2/token',
    'tiktok': 'https://open.tiktokapis.com/v2/oauth/token/',
}


class ConnectionRequired(ValueError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(provider, fields):
    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    fields = fields.copy()
    if provider == 'x' and fields.get('client_secret'):
        auth = fields.pop('client_id') + ':' + fields.pop('client_secret')
        headers['Authorization'] = 'Basic ' + b64encode(auth.encode()).decode('ascii')
    req = Request(ENDPOINTS[provider], data=urlencode(fields).encode(), headers=headers)
    with build_opener(NoRedirect()).open(req, timeout=20) as response:
        return json.load(response)


class RefreshGrant:
    def __init__(self, provider, client, secret, token):
        self.provider, self.client, self.secret, self.token = provider, client, secret, token

    def renew(self):
        fields = {'grant_type': 'refresh_token', 'refresh_token': self.token}
        fields['client_key' if self.provider == 'tiktok' else 'client_id'] = self.client
        if self.secret:
            fields['client_secret'] = self.secret
        try:
            value = request(self.provider, fields)
            access = value['access_token']
            if not isinstance(access, str) or not access:
                raise ValueError()
            rotated = value.get('refresh_token')
            if isinstance(rotated, str) and rotated:
                self.token = rotated
            return access
        except (OSError, ValueError, TypeError, KeyError):
            raise ConnectionRequired('Erişim yenilenemedi. Onaylanan hesabı yeniden bağla.') from None


def verified_access(token, grant, read_account, *, on_refresh=None):
    """Retry only the account lookup, before a publishing operation starts."""
    if token or not grant:
        try:
            return token, read_account(token)
        except ConnectionRequired:
            if not grant:
                raise
    fresh = grant.renew()
    if on_refresh:
        on_refresh()
    return fresh, read_account(fresh)
