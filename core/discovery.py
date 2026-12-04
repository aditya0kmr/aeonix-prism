import os
import socket
import threading
from typing import Optional
from zeroconf import IPVersion, ServiceInfo, Zeroconf


class AeonixDiscoveryService:
    def __init__(self, port: int = 8080, name: str = "AeonixCore"):
        self.port = port
        self.name = name
        self.zeroconf: Optional[Zeroconf] = None
        self.info: Optional[ServiceInfo] = None
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    def get_local_ip(self) -> str:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        except Exception:
            ip = "127.0.0.1"
        finally:
            s.close()
        return ip

    def _register_worker(self) -> None:
        try:
            if self._stop_event.is_set():
                return
            local_ip = self.get_local_ip()
            desc = {"version": "2.0", "vendor": "AeonixPrism", "surface": "CoreMind"}
            self.info = ServiceInfo(
                type_="_aeonix._tcp.local.",
                name=f"{self.name}._aeonix._tcp.local.",
                addresses=[socket.inet_aton(local_ip)],
                port=self.port,
                properties=desc,
                server="aeonix-core.local.",
            )
            zc = Zeroconf(ip_version=IPVersion.V4Only)
            if self._stop_event.is_set():
                zc.close()
                return
            zc.register_service(self.info, allow_name_change=True)
            self.zeroconf = zc
        except Exception as e:
            print(f"[Discovery] mDNS skipped/unavailable ({type(e).__name__}): {e}")

    def start(self) -> bool:
        if os.getenv("AEONIX_DISABLE_MDNS", "").strip() in ("1", "true", "TRUE", "yes"):
            return False
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._register_worker, daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop_event.set()
        zc = self.zeroconf
        info = self.info
        self.zeroconf = None
        if zc:
            def _close():
                try:
                    if info:
                        zc.unregister_service(info)
                except Exception:
                    pass
                try:
                    zc.close()
                except Exception:
                    pass

            t = threading.Thread(target=_close, daemon=True)
            t.start()
            t.join(timeout=1.5)
