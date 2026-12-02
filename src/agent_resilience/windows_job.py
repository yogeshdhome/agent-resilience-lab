"""Supervise gated, experiment-owned Windows subprocesses."""

import ctypes
from ctypes import wintypes as w
import subprocess
import sys
from time import monotonic, sleep
from types import TracebackType

CRASH_EXIT = 83
JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION = 1
PROCESS_ASSIGN_ACCESS = 0x1101  # SET_QUOTA | QUERY_LIMITED_INFORMATION | TERMINATE
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000


class Accounting(ctypes.Structure):
    _fields_ = [
        ("total_user", ctypes.c_longlong), ("total_kernel", ctypes.c_longlong),
        ("period_user", ctypes.c_longlong), ("period_kernel", ctypes.c_longlong),
        ("page_faults", w.DWORD), ("total_processes", w.DWORD),
        ("active_processes", w.DWORD), ("terminated_processes", w.DWORD),
    ]


class BasicLimits(ctypes.Structure):
    _fields_ = [
        ("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
        ("flags", w.DWORD), ("min_working_set", ctypes.c_size_t),
        ("max_working_set", ctypes.c_size_t), ("active_process_limit", w.DWORD),
        ("affinity", ctypes.c_size_t), ("priority_class", w.DWORD),
        ("scheduling_class", w.DWORD),
    ]


class ExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("basic", BasicLimits), ("io_counters", ctypes.c_ulonglong * 6),
        ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
        ("peak_process_memory", ctypes.c_size_t), ("peak_job_memory", ctypes.c_size_t),
    ]


class OwnedProcess:
    def __init__(self, command: list[str]) -> None:
        if sys.platform != "win32":
            raise OSError("crash experiments require a Windows Job Object backend")
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.close = kernel.CloseHandle
        self.close.argtypes, self.close.restype = [w.HANDLE], w.BOOL
        create = kernel.CreateJobObjectW
        create.argtypes, create.restype = [ctypes.c_void_p, w.LPCWSTR], w.HANDLE
        open_process = kernel.OpenProcess
        open_process.argtypes, open_process.restype = [w.DWORD, w.BOOL, w.DWORD], w.HANDLE
        assign = kernel.AssignProcessToJobObject
        assign.argtypes, assign.restype = [w.HANDLE, w.HANDLE], w.BOOL
        membership = kernel.IsProcessInJob
        membership.argtypes = [w.HANDLE, w.HANDLE, ctypes.POINTER(w.BOOL)]
        membership.restype = w.BOOL
        self.terminate = kernel.TerminateJobObject
        self.terminate.argtypes, self.terminate.restype = [w.HANDLE, w.UINT], w.BOOL
        self.query = kernel.QueryInformationJobObject
        self.query.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
        self.query.restype = w.BOOL
        set_info = kernel.SetInformationJobObject
        set_info.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        set_info.restype = w.BOOL

        self.job = create(None, None)
        if not self.job:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            limits = ExtendedLimits()
            limits.basic.flags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not set_info(
                self.job, JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(limits), ctypes.sizeof(limits),
            ):
                raise ctypes.WinError(ctypes.get_last_error())
            self.child = subprocess.Popen(command, stdin=subprocess.PIPE, close_fds=True)
            try:
                # Popen retains a handle to the gated child while we open our own handle.
                if self.child.poll() is not None:
                    raise OSError("child exited before job assignment")
                process = open_process(PROCESS_ASSIGN_ACCESS, False, self.child.pid)
                if not process:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    if self.child.poll() is not None:
                        raise OSError("child exited while opening process handle")
                    present = w.BOOL()
                    if not assign(self.job, process) or not membership(
                        process, self.job, ctypes.byref(present)
                    ):
                        raise ctypes.WinError(ctypes.get_last_error())
                    if not present.value:
                        raise OSError("could not verify private job membership")
                finally:
                    self.close(process)
            except BaseException:
                assert self.child.stdin is not None
                self.child.stdin.close()
                self.child.wait(timeout=5)
                raise
        except BaseException:
            self.close(self.job)
            raise

    def __enter__(self) -> "OwnedProcess":
        return self

    def release(self) -> None:
        assert self.child.stdin is not None
        with self.child.stdin as gate:
            gate.write(b"start\n")

    def active(self) -> int:
        data = Accounting()
        if not self.query(
            self.job, JOB_OBJECT_BASIC_ACCOUNTING_INFORMATION,
            ctypes.byref(data), ctypes.sizeof(data), None,
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        return int(data.active_processes)

    def stop(self) -> int:
        if self.active() and not self.terminate(self.job, CRASH_EXIT):
            raise ctypes.WinError(ctypes.get_last_error())
        code = self.child.wait(timeout=5)
        deadline = monotonic() + 5
        while self.active():
            if monotonic() >= deadline:
                raise TimeoutError("private job still contains live processes")
            sleep(0.01)
        return code

    def __exit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            if self.child.stdin is not None:
                self.child.stdin.close()
            self.stop()
        finally:
            self.close(self.job)
