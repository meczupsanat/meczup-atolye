"""Local YouTube refresh grant storage."""

import re

from oauth_refresh import RefreshGrant
from platform_credentials import PlatformCredentialFile


class YouTubeSession(PlatformCredentialFile):
    def __init__(self, data_dir):
        super().__init__(data_dir, 'youtube')

    def read(self):
        record = super().read()
        if record is None:
            return None
        account = record['account']
        if not re.fullmatch(r'UC[A-Za-z0-9_-]{22}', account['id']):
            raise ValueError('Kayıtlı YouTube kanal kimliği geçersiz.')
        account = {key: account[key] for key in ('id', 'title', 'handle')}
        client, secret, token = (record[key] for key in ('client', 'secret', 'token'))
        if not all(isinstance(value, str) for value in (*account.values(), client, secret, token)) or not client or not token:
            raise ValueError('Kayıtlı YouTube oturumu geçersiz.')
        return account, RefreshGrant('youtube', client, secret, token)

    def save(self, account, grant):
        super().save({'account': account, 'client': grant.client, 'secret': grant.secret,
                      'token': grant.token})
