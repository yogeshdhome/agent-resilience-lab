"""Check whether this host allows assigning a gated child to a private job."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
import subprocess
import sys


def main() -> None:
    if sys.platform != "win32":
        raise SystemExit("Windows required")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateJobObjectW
    create.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    assign = kernel.AssignProcessToJobObject
    assign.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    assign.restype = wintypes.BOOL
    membership = kernel.IsProcessInJob
    membership.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
    membership.restype = wintypes.BOOL
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL

    job = create(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        child = subprocess.Popen(
            [sys.executable, "-I", "-S", "-c",
             "import sys; sys.exit(0 if sys.stdin.readline() == 'release\\n' else 1)"],
            stdin=subprocess.PIPE,
            text=True,
        )
        try:
            # CPython's retained Windows process handle identifies the exact child.
            process = int(child._handle)
            if not assign(job, process):
                raise ctypes.WinError(ctypes.get_last_error())
            belongs = wintypes.BOOL()
            if not membership(process, job, ctypes.byref(belongs)):
                raise ctypes.WinError(ctypes.get_last_error())
            if not belongs.value:
                raise RuntimeError("private job membership was not verified")
            child.communicate("release\n", timeout=5)
            if child.returncode != 0:
                raise RuntimeError(f"child exited with {child.returncode}")
        finally:
            if child.poll() is None:
                assert child.stdin is not None
                child.stdin.close()
                child.wait(timeout=5)
    finally:
        if not close(job):
            raise ctypes.WinError(ctypes.get_last_error())
    print(json.dumps({"private_job_membership": True, "worker_exit": "cooperative"}))


if __name__ == "__main__":
    main()
