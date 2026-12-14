"""Verify the project stack and compare local fingerprints without sharing account settings."""
from hashlib import sha256
from importlib.metadata import distributions
from pathlib import Path
import json
import os
import runpy
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents/skills"
LOCAL = ROOT / ".buro"


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def verify():
    os.chdir(ROOT)
    from PIL import Image
    import cv2, numpy, yaml, mcp
    print("Проверяю общую сборку Design-buro…", flush=True)
    spec = json.loads((ROOT / "Bureau/stack.json").read_text())
    validate = runpy.run_path(str(SKILLS / "anthropic-skill-creator/scripts/quick_validate.py"))["validate"]
    names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
    check(set(spec["skills"]) <= names, "Отсутствуют навыки " + str(set(spec["skills"]) - names))
    for name in sorted(names):
        validate(SKILLS / name)
    check(sys.version.split()[0] == spec["python"], "Версия Python отличается от сборки")
    deps = sorted(d.name + "==" + d.version for d in distributions())
    check(deps == (ROOT / "Bureau/python.lock").read_text().splitlines(), "Изменились зависимости Python")
    spatial = sorted(d.name + "==" + d.version for d in distributions(path=[str(LOCAL / "spatial")]))
    check(spatial == (ROOT / "Bureau/spatial.lock").read_text().splitlines(),
          "Сверьте .buro/spatial по инструкции Bureau/space/README.md")
    subprocess.run([sys.executable, "-IB", "Bureau/space/test_geometry.py"], check=True, timeout=60)
    subprocess.run([sys.executable, "-IB", "Bureau/space/product_page.py", "--self-test"], check=True, timeout=30)
    print(f"Навыки Codex — {len(names)}. Проверены Python, OpenCV, Pillow, NumPy, YAML, MCP.", flush=True)
    plugins = LOCAL / "examples/openai-plugins/plugins"
    examples = sorted(plugins.glob("*/skills/*/SKILL.md"))
    check(len(examples) == 515 and len(list(plugins.glob("*/.codex-plugin/plugin.json"))) == 64,
          "Изменился каталог OpenAI Plugins")
    print(f"OpenAI Plugins — 64 примера плагинов, {len(examples)} примеров навыков.")
    commands = tomllib.loads((ROOT / ".codex/config.toml").read_text())["mcp_servers"]["buro_blender"]
    check(Path(commands["command"]).samefile(sys.executable), "MCP ссылается на другой интерпретатор")
    for addon, expected in spec["extensions"].items():
        info = LOCAL / f"extensions/user_default/{addon}/blender_manifest.toml"
        check(tomllib.loads(info.read_text())["version"] == expected, "Обновлена версия " + addon)
    node = "/opt/homebrew/bin/node"
    packages = LOCAL / "viewer/node_modules"
    for package, version in spec["viewer"].items():
        check(json.loads((packages / package / "package.json").read_text())["version"] == version, package)
    check(os.access(node, os.X_OK), "Node.js недоступен")
    node_version = subprocess.check_output([node, "--version"], text=True).strip()
    print("Three.js и Vite доступны, Node.js", node_version)
    codex = Path("/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex")
    trusted = False
    if codex.is_file():
        probe = subprocess.run([str(codex), "mcp", "get", "buro_blender"], capture_output=True, text=True, timeout=30)
        trusted = probe.returncode == 0 and "enabled: true" in probe.stdout and commands["command"] in probe.stdout
    print("Codex видит проектный MCP." if trusted else
          "Проверьте доверие к папке Design-buro в Codex. Подключение профиля не подтверждено.")
    files = [p for p in SKILLS.rglob("*") if p.is_file() and "__pycache__" not in p.parts
             and p.name != ".DS_Store" and p.suffix != ".pyc"]
    files.extend([ROOT / item for item in ["AGENTS.md", ".codex/config.toml", "Bureau/stack.json",
                  "Bureau/blender", "Bureau/start.py", "Bureau/launch.py", "Bureau/mcp.py",
                  "Bureau/python.lock", ".buro/viewer/package-lock.json",
                  ".buro/client/blmcp/tools_helpers/connection.py",
                  ".buro/extensions/user_default/mcp/mcp_to_blender_server.py",
                  ".buro/Blender.app/Contents/MacOS/Blender", "knowledge/index.html"]])
    files.extend([ROOT / "Bureau/spatial.lock", ROOT / "Bureau/doctor.py"])
    files.extend(p for p in (ROOT / "Bureau/space").iterdir()
                 if p.is_file() and p.suffix in {".py", ".md", ".json", ".html", ".in"})
    fingerprint = sha256(node_version.encode())
    for p in sorted(files):
        fingerprint.update(p.relative_to(ROOT).as_posix().encode() + b"\0")
        with p.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                fingerprint.update(chunk)
    code = fingerprint.hexdigest()[:16]
    print("Код сборки", code, flush=True)
    print("Проверяю Blender и временный проект IFC4…", flush=True)
    subprocess.run([str(ROOT / "Bureau/blender"), "-b", "-P", "Bureau/check_ifc.py"], check=True, timeout=120)
    if "--full" in sys.argv:
        subprocess.run([sys.executable, "-IB", "Bureau/check_mcp.py"], check=True, timeout=180)
    reports = LOCAL / "health"
    reports.mkdir(exist_ok=True)
    report = {"build": code, "codex_mcp": trusted, "ifc": True}
    dest = reports / f"{os.getuid()}.json"
    dest.write_text(json.dumps(report, indent=2) + "\n")
    others = [json.loads(p.read_text()) for p in reports.glob("*.json") if p != dest]
    if not others:
        print("Проверка второго пользователя ещё не зафиксирована.")
    elif all(row == report for row in others) and trusted:
        print("У проверенных пользователей совпадают сборка, IFC и подключение Codex.")
    else:
        print("Результаты профилей различаются или подключение не подтверждено. Повторите проверку в обоих профилях.")
    check(trusted, "Откройте папку в Codex и проверьте доступность buro_blender в новом чате.")
    print("Готово. Текущий профиль прошёл проверку.")


if __name__ == "__main__":
    try:
        verify()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print("Проверка не завершена.", error, file=sys.stderr)
        sys.exit(1)
