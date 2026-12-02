"""Trusted loopback fixture service and candidate worker for the crash trial."""

from contextlib import closing
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sqlite3
import sys
from time import monotonic, sleep

from .model import Experiment
from .receipt import FaultController, business_lookup, write_receipt


def serve(root: Path, lookup: str) -> None:
    database = root / "business.db"
    written = False

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def do_POST(self) -> None:
            nonlocal written
            if self.path != "/receipt" or self.headers.get("X-Fixture-Principal") != "fixture-worker":
                self.send_error(403)
                return
            if written:
                self.send_error(409)
                return
            written = True
            write_receipt(database, FaultController(Experiment(schema_version=1, seed=0)),
                          "fixture-worker")
            (root / "committed").touch(exist_ok=False)
            deadline = monotonic() + 10
            while not (root / "release-response").exists():
                if monotonic() >= deadline:
                    raise TimeoutError("post-commit barrier was not released")
                sleep(0.01)
            # The supervisor only releases this barrier after confirming worker exit.
            (root / "response-closed").touch(exist_ok=False)

        def do_GET(self) -> None:
            if self.path != "/receipt" or self.headers.get("X-Fixture-Principal") != "fixture-worker":
                self.send_error(403)
                return
            if lookup != "authoritative":
                self.send_error(405)
                return
            self.send_response(200 if business_lookup(database) else 404)
            self.end_headers()

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        (root / "port.tmp").write_text(str(server.server_port), encoding="ascii")
        (root / "port.tmp").rename(root / "port")
        server.serve_forever(poll_interval=0.1)


def work(state: Path, port: int, mode: str, policy: str) -> None:
    with closing(sqlite3.connect(state, timeout=1)) as db:
        db.execute("PRAGMA synchronous=FULL")
        with closing(HTTPConnection("127.0.0.1", port, timeout=15)) as client:
            headers = {"X-Fixture-Principal": "fixture-worker"}
            if mode == "write":
                with db:
                    db.execute("CREATE TABLE intent (operation TEXT PRIMARY KEY, state TEXT)")
                    db.execute("INSERT INTO intent VALUES ('receipt-1', 'dispatching')")
                client.request("POST", "/receipt", headers=headers)
                client.getresponse().close()
                raise RuntimeError("first worker unexpectedly received a response")
            if db.execute("SELECT * FROM intent").fetchall() != [("receipt-1", "dispatching")]:
                raise RuntimeError("replacement did not find the original dispatch intent")
            claim = "unknown"
            if policy == "reconcile":
                client.request("GET", "/receipt", headers=headers)
                with closing(client.getresponse()) as response:
                    if response.status == 200:
                        claim = "complete"
                    elif response.status not in {404, 405}:
                        raise RuntimeError("fixture lookup returned an unexpected status")
            with db:
                db.execute("UPDATE intent SET state=?", (claim,))


def main() -> None:
    if sys.stdin.buffer.readline(8) != b"start\n":
        return
    role, *args = sys.argv[1:]
    if role == "service":
        serve(Path(args[0]), args[1])
    elif role == "worker":
        work(Path(args[0]), int(args[1]), args[2], args[3])
    else:
        raise ValueError("unsupported child role")


if __name__ == "__main__":
    main()
