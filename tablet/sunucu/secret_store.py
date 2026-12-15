"""Hardware-backed (AndroidKeyStore) or OS-private (0o600 AES-256-GCM) local secret vault.

Secrets stored here:
- Never enter SQLite (`atolye.sqlite3`), backups (`yedekle.py` / `backup_archive.py`), or GitHub.
- Survive app/service restarts when the owner explicitly selects `remember=True`.
- Use Android hardware Keystore (`AES/GCM/NoPadding`, 256-bit) inside Chaquopy on MatePad,
  falling back to a `0o600` local key + AES-256-GCM (or HMAC+SHA256 stream if `cryptography`
  is absent) on desktop environments.
"""
import hashlib
import hmac
import json
import os
import stat
import threading
from pathlib import Path
from tempfile import NamedTemporaryFile

VAULT_MAGIC = b'MECZUP-KASA-AK1\n'
LOCAL_MAGIC = b'MECZUP-KASA-LC1\n'
STREAM_MAGIC = b'MECZUP-KASA-HM1\n'
KEYSTORE_ALIAS = 'meczup_atolye_kasa_v1'
_LOCK = threading.RLock()


def _private_dir(data_dir):
    directory = Path(data_dir).resolve() / 'gizli-kasa'
    if os.name == 'posix':
        parent = directory.parent
        parent.mkdir(parents=True, exist_ok=True)
        pstat = parent.stat()
        if pstat.st_uid != os.geteuid() or (pstat.st_mode & 0o022):
            raise ValueError('Atölye veri dizinine yalnızca Atölye kullanıcısı yazabilmeli.')
        directory.mkdir(mode=0o700, exist_ok=True)
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or (info.st_mode & 0o077):
            os.chmod(directory, 0o700)
            info = directory.lstat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or (info.st_mode & 0o077):
                raise ValueError('Gizli kasa dizini yalnızca Atölye kullanıcısına açık olmalı.')
    else:
        directory.mkdir(parents=True, exist_ok=True)
    return directory


def _atomic_write_bytes(directory, target, payload):
    staging = None
    try:
        with NamedTemporaryFile(mode='wb', dir=directory, delete=False) as handle:
            staging = Path(handle.name)
            if os.name == 'posix':
                os.fchmod(handle.fileno(), 0o600)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staging, target)
        staging = None
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


def _android_keystore_cipher():
    try:
        from java import jclass
        KeyStore = jclass('java.security.KeyStore')
        KeyGenerator = jclass('javax.crypto.KeyGenerator')
        Builder = jclass('android.security.keystore.KeyGenParameterSpec$Builder')
        Cipher = jclass('javax.crypto.Cipher')
        GCMParameterSpec = jclass('javax.crypto.spec.GCMParameterSpec')
    except Exception:
        return None
    try:
        ks = KeyStore.getInstance('AndroidKeyStore')
        ks.load(None)
        if not ks.containsAlias(KEYSTORE_ALIAS):
            # PURPOSE_ENCRYPT (1) | PURPOSE_DECRYPT (2) == 3
            spec = (Builder(KEYSTORE_ALIAS, 3)
                    .setBlockModes(['GCM'])
                    .setEncryptionPaddings(['NoPadding'])
                    .setKeySize(256)
                    .build())
            kg = KeyGenerator.getInstance('AES', 'AndroidKeyStore')
            kg.init(spec)
            kg.generateKey()
        secret_key = ks.getKey(KEYSTORE_ALIAS, None)
        return Cipher, GCMParameterSpec, secret_key
    except Exception:
        return None


def _local_master_key(directory):
    key_path = directory / '.anahtar'
    if key_path.is_file():
        if os.name == 'posix':
            info = key_path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or (info.st_mode & 0o077):
                raise ValueError('Gizli kasa anahtar dosyası izinleri geçersiz.')
        raw = key_path.read_bytes()
        if len(raw) == 32:
            return raw
    key = os.urandom(32)
    _atomic_write_bytes(directory, key_path, key)
    return key


def _stream_xor(key, nonce, data):
    out = bytearray(len(data))
    offset = 0
    counter = 0
    while offset < len(data):
        block = hmac.new(key, nonce + counter.to_bytes(8, 'big'), hashlib.sha256).digest()
        take = min(32, len(data) - offset)
        for idx in range(take):
            out[offset + idx] = data[offset + idx] ^ block[idx]
        offset += take
        counter += 1
    return bytes(out)


def encrypt_bytes(data_dir, plaintext):
    ks_bundle = _android_keystore_cipher()
    if ks_bundle is not None:
        Cipher, _, secret_key = ks_bundle
        cipher = Cipher.getInstance('AES/GCM/NoPadding')
        cipher.init(1, secret_key)
        cipher.updateAAD(VAULT_MAGIC)
        import archive_crypto
        iv = archive_crypto.java_bytes(cipher.getIV())
        ct = archive_crypto.java_bytes(cipher.doFinal(plaintext))
        return VAULT_MAGIC + bytes([len(iv)]) + iv + ct

    directory = _private_dir(data_dir)
    key = _local_master_key(directory)
    nonce = os.urandom(12)
    try:
        import archive_crypto
        ct = archive_crypto.crypt(key, nonce, plaintext, decrypt=False)
        return LOCAL_MAGIC + nonce + ct
    except Exception:
        enc_key = hmac.new(key, b'enc', hashlib.sha256).digest()
        mac_key = hmac.new(key, b'mac', hashlib.sha256).digest()
        body = _stream_xor(enc_key, nonce, plaintext)
        tag = hmac.new(mac_key, STREAM_MAGIC + nonce + body, hashlib.sha256).digest()
        return STREAM_MAGIC + nonce + tag + body


def decrypt_bytes(data_dir, blob):
    if blob.startswith(VAULT_MAGIC):
        ks_bundle = _android_keystore_cipher()
        if ks_bundle is None:
            raise ValueError('Android Keystore bu ortamda kullanılamıyor.')
        Cipher, GCMParameterSpec, secret_key = ks_bundle
        pos = len(VAULT_MAGIC)
        iv_len = blob[pos]
        iv = blob[pos + 1:pos + 1 + iv_len]
        ct = blob[pos + 1 + iv_len:]
        cipher = Cipher.getInstance('AES/GCM/NoPadding')
        cipher.init(2, secret_key, GCMParameterSpec(128, iv))
        cipher.updateAAD(VAULT_MAGIC)
        try:
            import archive_crypto
            return archive_crypto.java_bytes(cipher.doFinal(ct))
        except Exception as error:
            raise ValueError('Gizli kasa bütünlük doğrulaması başarısız.') from error

    directory = _private_dir(data_dir)
    key = _local_master_key(directory)
    if blob.startswith(LOCAL_MAGIC):
        pos = len(LOCAL_MAGIC)
        nonce, ct = blob[pos:pos + 12], blob[pos + 12:]
        import archive_crypto
        try:
            return archive_crypto.crypt(key, nonce, ct, decrypt=True)
        except Exception as error:
            raise ValueError('Gizli kasa bütünlük doğrulaması başarısız.') from error
    if blob.startswith(STREAM_MAGIC):
        pos = len(STREAM_MAGIC)
        nonce, tag, body = blob[pos:pos + 12], blob[pos + 12:pos + 44], blob[pos + 44:]
        enc_key = hmac.new(key, b'enc', hashlib.sha256).digest()
        mac_key = hmac.new(key, b'mac', hashlib.sha256).digest()
        expected = hmac.new(mac_key, STREAM_MAGIC + nonce + body, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            raise ValueError('Gizli kasa bütünlük doğrulaması başarısız.')
        return _stream_xor(enc_key, nonce, body)
    raise ValueError('Gizli kasa biçimi tanınmadı.')


def backend_kind():
    return 'android_keystore' if _android_keystore_cipher() is not None else 'local_encrypted_vault'


def _vault_path(data_dir):
    return _private_dir(data_dir) / 'kasa.enc'


def read_all(data_dir):
    if not data_dir:
        return {}
    with _LOCK:
        try:
            vault = _vault_path(data_dir)
            if not vault.is_file():
                return {}
            raw = decrypt_bytes(data_dir, vault.read_bytes())
            parsed = json.loads(raw.decode('utf-8'))
            return parsed if isinstance(parsed, dict) else {}
        except Exception:
            return {}


def get_secret(data_dir, namespace, key=None):
    store = read_all(data_dir)
    bucket = store.get(namespace)
    if key is None:
        return bucket
    return bucket.get(key) if isinstance(bucket, dict) else None


def put_secret(data_dir, namespace, value, key=None):
    if not data_dir:
        return
    with _LOCK:
        directory = _private_dir(data_dir)
        vault = directory / 'kasa.enc'
        store = read_all(data_dir)
        if key is None:
            if value is None or value == '':
                store.pop(namespace, None)
            else:
                store[namespace] = value
        else:
            bucket = dict(store.get(namespace) or {})
            if value is None or value == '':
                bucket.pop(key, None)
            else:
                bucket[key] = value
            if bucket:
                store[namespace] = bucket
            else:
                store.pop(namespace, None)
        if not store:
            vault.unlink(missing_ok=True)
            return
        payload = json.dumps(store, ensure_ascii=False, sort_keys=True).encode('utf-8')
        _atomic_write_bytes(directory, vault, encrypt_bytes(data_dir, payload))


def remove_secret(data_dir, namespace, key=None):
    put_secret(data_dir, namespace, None, key=key)


delete_secret = remove_secret
