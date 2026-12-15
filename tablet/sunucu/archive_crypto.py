"""Authenticated private backups: AES-256-GCM and PBKDF2, standard providers."""
import hashlib
import os

MAGIC=b'MECZUP-AESGCM-1\n'
ROUNDS=310000


def password_key(password,salt):
    if not isinstance(password,str) or not 10<=len(password)<=256:
        raise ValueError('Yedek parolası 10–256 karakter olmalı.')
    return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,ROUNDS,32)


def java_bytes(array):
    """Chaquopy `byte[]` → Python `bytes` tek kopyada (SON_HAL 8c D6).

    Chaquopy'nin ilkel dizileri tampon protokolünü destekler; `bytes(dizi)` işaretli Java baytlarını
    ham haliyle kopyalar. Bayt bayt Python döngüsü 1 MB parçada saniyeler sürüyordu (ilk tam gece
    yedeği saatler). Tampon desteklemeyen eski köprüde döngüye düşer."""
    try:
        return bytes(array)
    except (TypeError, ValueError):
        return bytes(int(value)&255 for value in array)


def crypt(key,nonce,content,decrypt=False):
    try:
        from java import jclass
    except ImportError:
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError:raise ValueError('Şifreli yedek için masaüstünde cryptography paketi gerekli.') from None
        cipher=AESGCM(key)
        return cipher.decrypt(nonce,content,MAGIC) if decrypt else cipher.encrypt(nonce,content,MAGIC)
    cipher=jclass('javax.crypto.Cipher').getInstance('AES/GCM/NoPadding')
    spec=jclass('javax.crypto.spec.SecretKeySpec')(key,'AES')
    params=jclass('javax.crypto.spec.GCMParameterSpec')(128,nonce)
    cipher.init(2 if decrypt else 1,spec,params);cipher.updateAAD(MAGIC)
    return java_bytes(cipher.doFinal(content))


def encrypt(content,password):
    if len(content)>128*1024*1024:raise ValueError('Şifreli yedek sınırı 128 MB; daha büyük yedeği masaüstünde parçala.')
    salt,nonce=os.urandom(16),os.urandom(12)
    return MAGIC+salt+nonce+crypt(password_key(password,salt),nonce,content)


def decrypt(content,password):
    if not content.startswith(MAGIC) or len(content)<len(MAGIC)+44:raise ValueError('Şifreli yedek başlığı geçersiz.')
    if len(content)>128*1024*1024+128:raise ValueError('Şifreli yedek çok büyük.')
    at=len(MAGIC);salt,nonce=content[at:at+16],content[at+16:at+28]
    try:return crypt(password_key(password,salt),nonce,content[at+28:],True)
    except Exception:raise ValueError('Parola yanlış veya şifreli yedek bozuk; veri açılmadı.') from None
