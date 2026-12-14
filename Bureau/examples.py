"""Read the example catalogue without loading any plugin, skill or hook."""
import argparse
from pathlib import Path
import re
import yaml

PLUGINS = Path(__file__).resolve().parents[1] / ".buro/examples/openai-plugins/plugins"
parser = argparse.ArgumentParser(description="Поиск по локальной коллекции OpenAI Plugins")
parser.add_argument("query", nargs="*", help="слова для поиска в названиях и описаниях")
parser.add_argument("--list", action="store_true", help="показать только список плагинов")
parser.add_argument("--limit", type=int, default=15)
args = parser.parse_args()
dirs = sorted(p for p in PLUGINS.iterdir() if (p / ".codex-plugin/plugin.json").is_file())
rows = []
for directory in dirs:
    skills = sorted(directory.glob("skills/*/SKILL.md"))
    if args.list:
        print(f"{directory.name}  ·  {len(skills)}")
    for path in skills:
        if not path.resolve().is_relative_to(PLUGINS):
            raise RuntimeError("Unexpected path")
        label = path.relative_to(PLUGINS).as_posix()
        desc = ""
        if not args.list:
            src = path.read_text(encoding="utf-8-sig")
            if src.startswith("---"):
                try:
                    desc = str(yaml.safe_load(src.split("---", 2)[1]).get("description", ""))
                except (yaml.YAMLError, AttributeError):
                    desc = src.split("---", 2)[1]
        desc = " ".join(desc.split())
        key = (label + " " + desc).casefold()
        if all(word.casefold() in key for word in args.query):
            rows.append((sum(t.casefold() in label.casefold() for t in args.query), label, desc))
if not args.list:
    for _, label, desc in sorted(rows, key=lambda x: -x[0])[:max(1,args.limit)]:
        print(re.sub(r"[\x00-\x1f\x7f]", "", f"{label}  {desc[:145]}"))
print(f"Плагинов в каталоге {len(dirs)}. Навыков по запросу {len(rows)}.")
