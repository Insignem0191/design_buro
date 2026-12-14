"""Start the shared Blender binary with a deterministic project profile."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".buro"
EXEC = RUNTIME / "Blender.app/Contents/MacOS/Blender"
args = sys.argv[1:]
ai = args[:1] == ["--buro-ai"]
if ai:
    args.pop(0)
if args in (["--version"], ["-v"], ["--help"]):
    os.execv(EXEC, [str(EXEC), *args])
# Blender 5.2.4 can crash in Metal detection before startup scripts run.
if os.environ.get("CODEX_SANDBOX") == "seatbelt":
    sys.exit("Blender 5.2.4: Metal может аварийно завершить запуск в песочнице Codex. "
             "Запустите Blender в сеансе macOS или разрешите запуск этой команды вне песочницы.")
pre = args[:args.index("--")] if "--" in args else args
background = "--background" in pre or "-b" in pre
profile = Path.home() / "Library/Application Support/Design-buro/5.2"
profile.mkdir(exist_ok=True, parents=True, mode=0o700)
(profile / "tmp").mkdir(exist_ok=True, mode=0o700)
os.environ.update(
    BLENDER_USER_RESOURCES=str(profile),
    BLENDER_USER_CONFIG=str(profile / "config"),
    BLENDER_USER_SCRIPTS=str(profile / "scripts"),
    BLENDER_USER_DATAFILES=str(profile / "datafiles"),
    BLENDER_USER_EXTENSIONS=str(RUNTIME / "extensions"),
    BURO_AI="1" if ai else "0",
    PYTHONDONTWRITEBYTECODE="1",
    TMPDIR=str(profile / "tmp") + "/",
)
for key in list(os.environ):
    if key.startswith("BLENDER_SYSTEM_") or key in ("PYTHONPATH", "PYTHONHOME"):
        del os.environ[key]
# Keep everything after -- untouched for render scripts.
end = args.index("--") if "--" in args else len(args)
tail = args[end:]
args = [a for a in args[:end] if a not in ("--factory-startup", "-b", "--background")]
cmd = [str(EXEC)]
if background:
    cmd.append("--background")
cmd.extend(["--factory-startup", "--disable-autoexec", "--online-mode" if ai else "--offline-mode",
            "--python-exit-code", "1", "--python", str(ROOT / "Bureau/start.py")])
os.execv(EXEC, cmd + args + tail)
