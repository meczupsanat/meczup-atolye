"""Authenticated streaming backup envelopes, compatible with Android AES-GCM.

Each ordered chunk authenticates its index. A final authenticated size/hash
record is mandatory, so truncation, reordering and appended data are rejected.
"""
import hashlib
import json
import os
from pathlib import Path
import struct

import archive_crypto

MAGIC=b'MECZUP-STREAM-GCM-2\n'
CHUNK=256*1024
LIMIT=8*1024*1024*1024


def nonce(prefix,index):return prefix+struct.pack('>I',index)


def encrypt_file(source,target,password):
    source=Path(source);target=Path(target)
    if source.stat().st_size>LIMIT:raise ValueError('Yedek 8 GB sınırını aştı.')
    salt=os.urandom(16);prefix=os.urandom(8);key=archive_crypto.password_key(password,salt)
    created=False
    try:
        with source.open('rb') as src,target.open('xb') as dst:
            created=True
            os.chmod(target,0o600);dst.write(MAGIC+salt+prefix)
            digest=hashlib.sha256();total=0;index=0
            while True:
                block=src.read(CHUNK)
                if not block:break
                total+=len(block)
                if total>LIMIT:raise ValueError('Yedek boyutu işlem sırasında sınırı aştı.')
                digest.update(block)
                encrypted=archive_crypto.crypt(key,nonce(prefix,index),b'D'+struct.pack('>I',index)+block)
                dst.write(struct.pack('>I',len(encrypted))+encrypted);index+=1
            final=json.dumps({'bytes':total,'sha256':digest.hexdigest(),'chunks':index},sort_keys=True).encode()
            encrypted=archive_crypto.crypt(key,nonce(prefix,index),b'F'+final)
            dst.write(struct.pack('>I',len(encrypted))+encrypted);dst.flush();os.fsync(dst.fileno())
    except Exception:
        if created:target.unlink(missing_ok=True)
        raise
    return {'bytes':total,'sha256':digest.hexdigest(),'chunks':index,'format':2}


def decrypt_file(source,target,password):
    source=Path(source);target=Path(target)
    created=False
    try:
        with source.open('rb') as src,target.open('xb') as dst:
            created=True
            os.chmod(target,0o600)
            if src.read(len(MAGIC))!=MAGIC:raise ValueError('Şifreli akış başlığı geçersiz.')
            salt=src.read(16);prefix=src.read(8)
            if len(salt)!=16 or len(prefix)!=8:raise ValueError('Şifreli yedek eksik.')
            key=archive_crypto.password_key(password,salt);digest=hashlib.sha256();total=0;index=0
            while True:
                size=src.read(4)
                if len(size)!=4:raise ValueError('Şifreli yedeğin doğrulanmış son kaydı eksik.')
                count=struct.unpack('>I',size)[0]
                if not 17<=count<=CHUNK+128:raise ValueError('Şifreli blok boyutu geçersiz.')
                raw=src.read(count)
                if len(raw)!=count:raise ValueError('Şifreli yedek kesilmiş.')
                clear=archive_crypto.crypt(key,nonce(prefix,index),raw,True)
                if clear.startswith(b'F'):
                    final=json.loads(clear[1:])
                    if final!={'bytes':total,'sha256':digest.hexdigest(),'chunks':index} or src.read(1):
                        raise ValueError('Şifreli yedeğin son doğrulaması uyuşmuyor.')
                    break
                if not clear.startswith(b'D'+struct.pack('>I',index)) or not 5<len(clear)<=CHUNK+5:
                    raise ValueError('Şifreli blok sırası geçersiz.')
                block=clear[5:];total+=len(block)
                if total>LIMIT:raise ValueError('Açılan yedek 8 GB sınırını aştı.')
                dst.write(block);digest.update(block);index+=1
            dst.flush();os.fsync(dst.fileno())
    except Exception:
        if created:target.unlink(missing_ok=True)
        raise ValueError('Parola yanlış, yedek bozuk veya akış eksik. Mevcut veri değiştirilmedi.') from None
    return {'bytes':total,'sha256':digest.hexdigest()}
