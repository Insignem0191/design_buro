"""Сравнение двух локальных JSON с одинаковыми заданиями и критериями."""
import argparse
import json
from pathlib import Path


def unique_dict(items):
    result = {}
    for key, value in items:
        if not key.strip() or key in result:
            raise ValueError("Пустой или повторяющийся ключ JSON")
        result[key] = value
    return result


def read_scores(path: Path) -> dict[tuple[str, str], bool]:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 8_388_608:
        raise ValueError("Нужен обычный файл JSON размером до 8 МиБ")
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_dict)
    if not isinstance(data, dict) or not data:
        raise ValueError("Нет заданий")
    scores = {}
    for case, criteria in data.items():
        if not isinstance(criteria, dict) or not criteria:
            raise ValueError("У задания нет критериев")
        for key, row in criteria.items():
            if not isinstance(row, dict) or not isinstance(row.get("passed"), bool):
                raise ValueError("В каждом критерии нужно логическое поле passed")
            if not isinstance(row.get("evidence"), str) or not row["evidence"].strip():
                raise ValueError("В каждом критерии укажите текст evidence")
            scores[case, key] = row["passed"]
    return scores


def summary(scores):
    count = len({case for case, _ in scores})
    failed = {case for (case, _), passed in scores.items() if not passed}
    passed = sum(scores.values())
    return {"checks": len(scores), "passed": passed, "rate": round(passed / len(scores), 4),
            "cases": count, "cases_passed": count - len(failed),
            "case_rate": round(1 - len(failed) / count, 4)}


def compare(before, after):
    if before.keys() != after.keys():
        raise ValueError("Состав заданий или критериев различается")
    return {"before": summary(before), "after": summary(after),
            "improved": sorted(k for k in before if not before[k] and after[k]),
            "regressed": sorted(k for k in before if before[k] and not after[k]),
            "still_failed": sorted(k for k in before if not before[k] and not after[k])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = compare(read_scores(args.before), read_scores(args.after))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(1 if result["regressed"] else 0)
