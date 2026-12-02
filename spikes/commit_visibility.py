"""Verify synthetic commit visibility while a child holds its response."""

from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing


def write_fixture(database: Path) -> None:
    if sys.stdin.readline() != "start\n":
        raise RuntimeError("missing start signal")
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("PRAGMA synchronous=FULL")
        with connection:
            connection.execute("CREATE TABLE receipt (key TEXT PRIMARY KEY)")
            connection.execute("INSERT INTO receipt VALUES (?)", ("synthetic-1",))
    if sys.stdin.readline() != "release\n":
        raise RuntimeError("missing release signal")
    print("ack", flush=True)


def observe_receipt(database: Path) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if database.is_file():
            try:
                uri = database.as_uri() + "?mode=ro"
                with closing(sqlite3.connect(uri, uri=True, timeout=0.1)) as observer:
                    row = observer.execute("SELECT key FROM receipt").fetchone()
                if row == ("synthetic-1",):
                    return
            except sqlite3.OperationalError as error:
                if str(error) not in {"no such table: receipt", "database is locked"}:
                    raise
        time.sleep(0.02)
    raise TimeoutError("committed receipt was not visible")


def run() -> None:
    workspace = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="commit-spike-", dir=workspace) as directory:
        database = Path(directory) / "fixture.db"
        with subprocess.Popen(
            [sys.executable, __file__, "--child", str(database)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as child:
            assert child.stdin is not None
            try:
                child.stdin.write("start\n")
                child.stdin.flush()
                observe_receipt(database)
                assert child.poll() is None
                output, _ = child.communicate("release\n", timeout=5)
                assert child.returncode == 0 and output.strip() == "ack"
                observe_receipt(database)
            finally:
                if child.poll() is None:
                    child.stdin.close()
                    child.wait(timeout=5)
    print(json.dumps({"commit_visible_before_ack": True, "commit_persisted_after_exit": True,
                      "worker_exit": "cooperative"}))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        write_fixture(Path(sys.argv[2]))
    else:
        run()
