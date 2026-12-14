"""On-demand TLS checks for a user-configured endpoint and decoy list."""
import copy
import ssl
import threading
import time

from .log import start_clock
from .tls import client_hello


def verify_route(route, method, hostname):
    # No application data or account information is sent by this check.
    start_clock()
    a = copy.copy(route)
    ctx = ssl.create_default_context()
    ctx.set_alpn_protocols(['h2', 'http/1.1'])
    tls, incoming, outgoing, hello = client_hello(ctx, hostname)
    with method.connect(a.ip, a.port, a) as sock:
        deadline = time.monotonic() + 6
        method.show_connected(sock, a.ip, a.port, a, 0)
        method.send_first(sock, hello, a)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('TLS check timed out')
            sock.settimeout(remaining)
            data = sock.recv(16384)
            if not data:
                raise ConnectionError('closed before TLS verification')
            incoming.write(data)
            try:
                tls.do_handshake()
            except ssl.SSLWantReadError:
                if outgoing.pending:
                    sock.sendall(outgoing.read())
            else:
                if outgoing.pending:
                    sock.sendall(outgoing.read())
                return


class HealthyList:
    """One instance per destination. Serialize probes, never the active relays."""
    def __init__(self, section, now=time.monotonic):
        self.names = list(dict.fromkeys(section['values']))
        if not section['enabled']:
            self.names = self.names[:1]
        self.cache = {}
        self.lock = threading.Lock()
        self.now = now
        self.slot = None
        self.index = 0

    def choose(self, slot, probe):
        with self.lock:
            if self.slot is None:
                self.index = slot % len(self.names)
            elif slot > self.slot:
                self.index = (self.index + slot - self.slot) % len(self.names)
            self.slot = max(slot, self.slot or 0)
            for offset in range(len(self.names)):
                index = (self.index + offset) % len(self.names)
                name = self.names[index]
                ok, expiry = self.cache.get(name, (False, 0))
                if self.now() >= expiry:
                    ok = probe(name)
                    self.cache[name] = (ok, self.now() + (60 if ok else 30))
                if ok:
                    self.index = index
                    return name
            return None

    def invalidate(self, name):
        with self.lock:
            self.cache.pop(name, None)
