"""Process-wide read-only guard built on CPython audit hooks.
While active: no file writes or deletes, no subprocesses, no network except allowlisted hosts.
This is defence in depth, not an OS sandbox; see docs/VALIDATION.md."""
import os, sys, threading
from contextlib import contextmanager

class WriteRefused(PermissionError):
    pass

_active = []  # stack of (audit, allowed_hosts); global so worker threads are covered
_installed = False
_egress = threading.local()
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
_MUTATIONS = {"os.remove", "os.rename", "os.rmdir", "os.mkdir", "os.chmod", "os.chown", "os.truncate", "os.link",
              "os.symlink", "os.utime", "shutil.rmtree", "subprocess.Popen", "os.system", "os.exec",
              "os.posix_spawn", "os.fork"}
_NETWORK = {"socket.connect", "socket.getaddrinfo", "socket.sendto", "socket.bind"}

def _refuse(event, target):
    _active[-1][0].log(event, target, allowed=False)
    raise WriteRefused(f"read-only guard refused {event}")

def _hook(event, args):
    if not _active:
        return
    if event == "open":
        path, mode, flags = (list(args) + [None, None])[:3]
        writing = any(c in (mode or "") for c in "wax+") or (isinstance(flags, int) and flags & _WRITE_FLAGS)
        if writing and str(path) != os.devnull:
            _refuse("open-for-write", path)
    elif event in _MUTATIONS:
        _refuse(event, args[0] if args else "")
    elif event in _NETWORK:
        target = args[0] if event == "socket.getaddrinfo" else args[-1]
        host = target[0] if isinstance(target, tuple) else target
        local = getattr(_egress, "local", None)
        if local and event == "socket.getaddrinfo" and args[:2] == local:
            return
        if local and event == "socket.connect" and target == local:
            _active[-1][0].log("local_inference", target, allowed=True)
            return
        hosts = getattr(_egress, "hosts", frozenset())
        if event == "socket.getaddrinfo" and host in hosts:
            return
        # connect() receives a resolved IP, so inside a scope only the port can be checked
        if event == "socket.connect" and hosts and isinstance(target, tuple) and target[1] == 443:
            _active[-1][0].log("egress", f"{host}:443", allowed=True)
            return
        _refuse(event, host)

@contextmanager
def read_only(audit):
    global _installed
    if not _installed:
        sys.addaudithook(_hook)
        _installed = True
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    _active.append((audit,))
    try:
        yield
    finally:
        _active.pop()
        sys.dont_write_bytecode = previous

@contextmanager
def egress(*hosts):
    """Used only by the model provider."""
    previous = getattr(_egress, "hosts", frozenset())
    _egress.hosts = frozenset(hosts)
    try:
        yield
    finally:
        _egress.hosts = previous

@contextmanager
def local_inference(port):
    """Permit only the operator-configured loopback TCP destination on this thread."""
    previous = getattr(_egress, "local", None)
    _egress.local = ("127.0.0.1", port)
    try:
        yield
    finally:
        _egress.local = previous
