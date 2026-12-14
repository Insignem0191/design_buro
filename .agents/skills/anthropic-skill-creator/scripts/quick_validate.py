"""Проверка базовых полей SKILL.md. Читает только файл в выбранной папке."""
import argparse
import re
from pathlib import Path

import yaml


def validate(folder: Path) -> None:
    file = folder / "SKILL.md"
    if file.is_symlink() or not file.is_file() or file.stat().st_size > 1_048_576:
        raise ValueError("Нужен обычный SKILL.md размером до 1 МиБ")
    lines = file.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("Отделите YAML строками ---")
    end = lines.index("---", 1)
    if not "".join(lines[end + 1:]).strip():
        raise ValueError("Добавьте инструкции после YAML")
    header = "\n".join(lines[1:end])
    if len(header) > 16_384 or any(isinstance(t, yaml.tokens.AliasToken) for t in yaml.scan(header)):
        raise ValueError("Для этой проверки нужен короткий заголовок без ссылок YAML")
    node = yaml.compose(header, Loader=yaml.SafeLoader)
    if not isinstance(node, yaml.MappingNode):
        raise ValueError("В заголовке ожидаются именованные поля")
    keys = [key.value for key, _ in node.value if isinstance(key, yaml.ScalarNode)]
    if len(set(keys)) != len(node.value):
        raise ValueError("Нужны уникальные простые имена полей YAML")
    data = yaml.safe_load(header)
    name = data.get("name")
    if not isinstance(name, str) or len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name):
        raise ValueError("Проверьте name, используйте строчные латинские буквы, цифры и одиночные дефисы")
    if folder.resolve().name != name:
        raise ValueError("Имя каталога и name расходятся")
    text = data.get("description")
    if not isinstance(text, str) or not text.strip() or len(text) > 1024 or any(c in text for c in "<>"):
        raise ValueError("Заполните description до 1024 символов без угловых скобок")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    try:
        validate(parser.parse_args().folder)
    except (OSError, ValueError, RecursionError, yaml.YAMLError) as exc:
        parser.error(str(exc))
    print("SKILL.md — имя, описание и наличие инструкций проверены.")
