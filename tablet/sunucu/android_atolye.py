"""Start Atölye inside the Android application's Python process."""

import threading
from pathlib import Path
from time import monotonic

import atolye
import telefon_kapisi

_lock = threading.Lock()
_runtime = None


class TabletHTTPServer(atolye.ThreadingHTTPServer):
    # Let server_close wait for requests that have already reached the application.
    daemon_threads = False


def _start(files_dir, port, phone_port):
    global _runtime
    data_dir = Path(files_dir).resolve() / 'Meczup'
    configuration = (data_dir, int(port), None if phone_port is None else int(phone_port))
    with _lock:
        if _runtime is not None:
            if _runtime[2].is_set():
                raise RuntimeError('Atölye’yi yeni bir işlemde başlat.')
            if configuration != _runtime[0]:
                raise RuntimeError('Atölye bu işlemde farklı bir bağlantı ayarıyla çalışıyor.')
            return _runtime[1].copy()

        _, admin_port, separate_phone_port = configuration
        if separate_phone_port is not None and separate_phone_port == admin_port != 0:
            raise ValueError('Ana ekran ve telefon için farklı portlar seç.')

        # The existing Android bridge used the same LAN port for both views.
        admin_host = '0.0.0.0' if separate_phone_port is None else '127.0.0.1'
        server_type = TabletHTTPServer if separate_phone_port is not None else atolye.ThreadingHTTPServer
        admin = server_type((admin_host, admin_port), atolye.Handler)
        phone = None
        try:
            if separate_phone_port is not None:  # C17: ağa açık kapı yalnız eşli telefon, istasyon ya da eşleştirme varken açılır
                phone = telefon_kapisi.kur(separate_phone_port, lambda address: server_type(address, atolye.PhoneHandler))
            atolye.DB = data_dir / 'atolye.sqlite3'
            atolye.initialize()
            atolye.on_launch()  # M7: yeni sürümde kabul sihirbazı kendisi başlar
            lan_host = atolye.lan_ip()
            lan_port = phone.port if phone else admin.server_port
            atolye.STATION_PORT = lan_port  # S8: bilgisayar istasyonu Tailscale 100.x adresinden bu porta bağlanır
            atolye.PHONE_LAN_URL = (f'http://{lan_host}:{lan_port}/telefon'
                                    if lan_host != 'BILGISAYAR_IP_ADRESI' else '')
        except Exception:
            admin.server_close()
            raise

        stop = threading.Event()
        servers = [admin]
        # L1: iş listesi tek yerde (atolye.background_workers); tablette de finans ve yürütücü sayısı aynı.
        workers = [threading.Thread(target=target, args=(stop,), daemon=True)
                   for target in atolye.background_workers()]
        if phone:
            try:
                telefon_kapisi.tazele()
            except ValueError as exc:  # kapı başka uygulamada: Atölye yine açılır, bekçi yeniden dener
                atolye.background_failure('Telefon kapısı', exc, location='start_tablet')
            threading.Thread(target=telefon_kapisi.bekci, args=(stop,), daemon=True).start()
        for server in servers:
            threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 2}, daemon=True).start()  # istek beklemez; 2 sn yalnız kapanışın payı
        for worker in workers:
            worker.start()

        info = {'admin_url': f'http://127.0.0.1:{admin.server_port}/',
                'phone_url': atolye.PHONE_LAN_URL, 'admin_code': atolye.TOKEN, 'lan_host': lan_host}
        _runtime = (configuration, info, stop, servers, workers)
        return info.copy()


def start(files_dir, port):
    """Preserve the existing Android bridge's return format."""
    info = _start(files_dir, port, None)
    return [info['admin_code'], info['lan_host']]


def start_tablet(files_dir, port=8765, phone_port=8766):
    """Start the loopback admin panel and a separate phone-only LAN listener."""
    return _start(files_dir, port, phone_port)


def stop_tablet(timeout=15):
    """Stop accepting work and allow in-flight operations time to complete."""
    with _lock:
        if _runtime is None:
            return True
        _, _, stop, servers, workers = _runtime
        stop.set()
        atolye.WAKE.set()
        deadline = monotonic() + timeout

        def close(server):
            server.shutdown()
            server.server_close()

        listeners = [threading.Thread(target=close, args=(server,), daemon=True) for server in servers]
        if telefon_kapisi._kapi:
            listeners.append(threading.Thread(target=telefon_kapisi._kapi.kapat, daemon=True))
        for listener in listeners:
            listener.start()
        for thread in workers + listeners:
            thread.join(max(0, deadline - monotonic()))
        return not any(thread.is_alive() for thread in workers + listeners)


def saati_geldi():
    """20b (ADR-054): Android cihazı saati gelen iş için uyandırdı. İşi yapar, sıradaki saati (epoch, ms) döner."""
    return atolye.timed_jobs()


def owner_notice(visible=False):
    """M15: Android servisi 30 sn'de bir çağırır. Döner: JSON metni (bkz. ``owner_waiting.notice``).

    Sunucu çalışmıyorsa ya da okuma düşerse sessiz boş cevap; bildirim hiçbir zaman işi durdurmaz."""
    import json
    import owner_waiting
    with _lock:
        running = _runtime is not None and not _runtime[2].is_set()
    if not running:
        return json.dumps({'show': False, 'clear': False, 'count': 0})
    try:
        with atolye.database() as db:
            db.execute('BEGIN IMMEDIATE')
            result = owner_waiting.notice(db, visible=bool(visible))
    except Exception:
        result = {'show': False, 'clear': False, 'count': 0}
    try:
        result = {**result, 'uyan': atolye.next_wake_ms()}
    except Exception as exc:  # saat bu turda kurulamadı; kurulu olan durur, sonraki turda yeniden bakılır
        atolye.background_failure('Uyandırma saati', exc, location='owner_notice')
    return json.dumps(result, ensure_ascii=False)
