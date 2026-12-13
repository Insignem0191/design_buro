"""Install the local IPC variant of Blender Lab MCP 1.0.3 from a clean source snapshot."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1] / ".buro"
SRC = ROOT / "lab"
ADDON = ROOT / "extensions/user_default/mcp"
CLIENT = ROOT / "client/blmcp"
NOTICE = "# Design-buro, 2026-12-13: isolate local sessions with a private Unix socket.\n"
PRIVATE = '''
import os as _os
import stat as _stat
from pathlib import Path as _Path


def _private_socket_path():
    root = _Path.home() / ".design-buro"
    root.mkdir(mode=0o700, exist_ok=True)
    st = root.lstat()
    if not _stat.S_ISDIR(st.st_mode) or st.st_uid != _os.getuid() or st.st_mode & 0o077:
        raise PermissionError("Use a private directory owned by this user: " + str(root))
    return str(root / "blender.sock")


'''
LISTEN = '''
    import fcntl
    path = _private_socket_path()
    lock = open(path + ".lock", "a")
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        raise RuntimeError("Another Blender AI session is already running for this user")
    if _os.path.lexists(path):
        st = _os.lstat(path)
        if not _stat.S_ISSOCK(st.st_mode) or st.st_uid != _os.getuid():
            lock.close()
            raise PermissionError("Unexpected socket path " + path)
        _os.unlink(path)
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        sock.setblocking(False)
        sock.bind(path)
        _os.chmod(path, 0o600)
        sock.listen(_LISTEN_BACKLOG)
    except OSError:
        sock.close()
        lock.close()
        raise
    _state.socket_lock = lock
    _state.sock = sock
'''


def change(path, patches):
    text = path.read_text()
    for before, after in patches:
        if text.count(before) != 1:
            raise RuntimeError(f"Unexpected Blender Lab version in {path.name}")
        text = text.replace(before, after)
    compile(text, str(path), "exec")
    path.write_text(NOTICE + text)


def install():
    if ADDON.exists() or CLIENT.exists():
        raise FileExistsError("Already installed. Do not patch a live installation.")
    shutil.copytree(SRC / "addon/blender_mcp_addon", ADDON)
    shutil.copytree(SRC / "mcp/blmcp", CLIENT)
    server = ADDON / "mcp_to_blender_server.py"
    initial = server.read_text()
    tcp = initial[initial.index("    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)"):
                  initial.index("    _state.sock = sock\n") + len("    _state.sock = sock\n")]
    change(server, [
        ('        "sock",\n', '        "sock", "socket_lock",\n'),
        ("import socket\n", "import socket\n" + PRIVATE),
        (tcp, LISTEN),
        ("        _close_conn(sock)\n", """        _close_conn(sock)
        _state.socket_lock.close()
        _state.socket_lock = None
"""),
    ])
    change(ADDON / "__init__.py", [
        ('        layout.prop(self, "host")\n        layout.prop(self, "port")',
         '        layout.label(text="Design-buro / private Unix socket")'),
        ('"MCP server started on {:s}:{:d}".format(prefs.host, prefs.port)', '"MCP started for this macOS account"'),
    ])
    change(ADDON / "cli.py", [
        ('"MCP server started on {:s}:{:d}, press Ctrl+C to exit.".format(args.host, args.port)',
         '"Design-buro MCP ready (private Unix socket)"'),
    ])
    change(CLIENT / "tools_helpers/connection.py", [
        ("import socket\n", "import socket\n" + PRIVATE),
        ("socket.socket(socket.AF_INET, socket.SOCK_STREAM)", "socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)"),
        ("sock.connect((host, port))", "sock.connect(_private_socket_path())"),
        ('    return host, port\n', '    return "Design-buro IPC", 0\n'),
    ])


if __name__ == "__main__":
    install()
