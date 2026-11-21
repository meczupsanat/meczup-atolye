"""Short-lived authenticated downloads; never register a backup inside itself."""
import atexit
import shutil
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import workspace_tools as studio

_temp=None
_files={}
_lock=threading.Lock()


def put(content,name):
    global _temp
    with _lock:
        if _temp is None:_temp=TemporaryDirectory(prefix='meczup-private-export-')
        for identity,(path,expires) in list(_files.items()):
            if expires<time.monotonic():path.unlink(missing_ok=True);del _files[identity]
        identity=studio.identifier();path=Path(_temp.name)/identity;path.write_bytes(content);_files[identity]=(path,time.monotonic()+600)
        return {'asset':identity,'name':name,'expires_seconds':600,'bytes':len(content)}


def get(identity):
    with _lock:
        entry=_files.get(identity)
        if not entry:return None
        if entry[1]<time.monotonic():entry[0].unlink(missing_ok=True);del _files[identity];return None
        return entry[0]


def put_file(source,name):
    """Stage a large private export without copying it through Python memory."""
    global _temp
    with _lock:
        if _temp is None:_temp=TemporaryDirectory(prefix='meczup-private-export-')
        for identity,(path,expires) in list(_files.items()):
            if expires<time.monotonic():path.unlink(missing_ok=True);del _files[identity]
        identity=studio.identifier();path=Path(_temp.name)/identity
        shutil.copyfile(source,path);path.chmod(0o600)
        _files[identity]=(path,time.monotonic()+600)
        return {'asset':identity,'name':name,'expires_seconds':600,'bytes':path.stat().st_size}
