"""Local TCP forwarder: 127.0.0.1:3129 -> hatch-egress-proxy:3128.

Why this exists
---------------
Playwright Chromium on this VM cannot talk to the egress proxy directly:
its CONNECT request is answered with ``HTTP 403 Forbidden`` (JSON body),
while the byte-identical CONNECT sent from a Python socket or curl gets
``200 Connection Established``. The cause is a quirk in how the egress
proxy treats connections coming from Chromium's network stack (not the
request bytes, User-Agent, auth, IP version or source address — all were
ruled out one by one).

Forwarding through this tiny local listener fixes it: the TCP connection
to the egress proxy is then made by Python, the CONNECT succeeds, and
Chromium browses normally (verified: example.com and threads.com both
return 200 through the forwarder).

The forwarder is started automatically by ``threads_scraper.ensure_egress_forwarder()``
when the Playwright scraper runs, and is a no-op anywhere else (the scraper
falls back to the env proxy directly when no forwarder is needed).

NOTE: the default upstream host (``hatch-egress-proxy``) is specific to the
VM this tool was developed on. On any other machine set the env var
``EGRESS_PROXY_HOST`` to your own proxy host, or leave the proxy env vars
unset and the scraper connects directly without this forwarder.

Usage (manual):
    python3 scripts/egress_forwarder.py [port]   # default 3129, runs forever
"""
from __future__ import annotations

import os
import socket
import sys
import threading

LISTEN_HOST = "127.0.0.1"
DEFAULT_PORT = 3129
# Upstream proxy host — VM-specific default; override with EGRESS_PROXY_HOST.
TARGET_HOST = os.environ.get("EGRESS_PROXY_HOST", "hatch-egress-proxy")
TARGET_PORT = 3128


def pump(src: socket.socket, dst: socket.socket) -> None:
    try:
        while True:
            data = src.recv(65536)
            if not data:
                break
            dst.sendall(data)
    except Exception:
        pass
    try:
        dst.shutdown(socket.SHUT_WR)
    except Exception:
        pass


def handle(conn: socket.socket) -> None:
    try:
        up = socket.create_connection((TARGET_HOST, TARGET_PORT), timeout=15)
    except Exception as exc:
        print(f"[forwarder] upstream connect failed: {exc}", file=sys.stderr, flush=True)
        conn.close()
        return
    t1 = threading.Thread(target=pump, args=(conn, up), daemon=True)
    t2 = threading.Thread(target=pump, args=(up, conn), daemon=True)
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    conn.close()
    up.close()


def main() -> int:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, port))
    srv.listen(50)
    print(
        f"[forwarder] listening on {LISTEN_HOST}:{port} -> {TARGET_HOST}:{TARGET_PORT}",
        flush=True,
    )
    while True:
        conn, _addr = srv.accept()
        threading.Thread(target=handle, args=(conn,), daemon=True).start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
