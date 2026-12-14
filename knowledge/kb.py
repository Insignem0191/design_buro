"""Local reference search for Design-buro. Reads only curated Markdown. Python 3.9+."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

if __name__ == "__main__":
    sys.dont_write_bytecode = True
from provenance import describe

ROOT = Path(__file__).resolve().parent
SECTIONS = ("styles", "ergonomics", "series", "norms", "practice")
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
HEAD = re.compile(r"^## (.+)$", re.M)
WORD = re.compile(r"[^\W_]+", re.UNICODE)
DASHES = str.maketrans("‐‑‒–—−ё", "------е")
SUFFIX = str.maketrans("atkmuyb", "аткмууб")
ROOMS = ("одн", "дв", "тр", "четыр")
STOP = set("и для в на с от по из у к между стиль серии серия".split())
# Additional search terms, never included in the normative text.
ALIASES = {
    "Двери и проёмы": "дверь дверной проем ширина",
    "СП 256.1325800.2016.": "электрика электропроводка электричество",
    "СП 30.13330.2020. Вода": "сантехника водоснабжение хвс гвс",
    "СП 30.13330.2020. Водоотведение": "сантехника канализация слив",
    "СП 52.13330.2016": "свет освещенность люксы",
    "Свет и освещённость": "люксы освещение",
    "Электрика, розетки": "электропроводка электричество электроустановки",
    "Состав типового пакета": "альбом листы состав дизайн-проекта",
    "Северный модернизм": "сканди скандинавский стиль",
    "Мидсенчури модерн": "мид сенчури мид сентури midcentury",
    "Гостиная •": "разложенный диван диван-кровать раскладной диван ночью",
    "Выпуск PDF": "печать распечатка отпечаток проверка листов",
}
WARN = {
    "norms": "До выдачи сверить редакцию, область и дату действия. Инженерные решения согласовать со специалистом.",
    "series": "Типовой план не подтверждает геометрию по адресу. Нужны техпаспорт и обмер.",
    "ergonomics": "Отличать справочные ориентиры от местных обязательных требований.",
    "practice": "Рабочий порядок бюро. Назначение выпуска определяется заданием.",
    "styles": "Отделять исторические источники от интерпретации бюро.",
}


def plain(s):
    return LINK.sub(r"\1", s).replace("**", "").replace(chr(96), "")


def build_cards():
    cards = []
    for section in SECTIONS:
        for path in sorted((ROOT / section).glob("*.md")):
            src = path.read_text(encoding="utf-8")
            name = path.relative_to(ROOT).as_posix()
            country = path.stem.split("-")[0].upper() if section in ("norms", "series") else "ALL"
            heads = list(HEAD.finditer(src))
            if country not in ("RU", "BY", "ALL") or not heads or not src.startswith("# "):
                raise ValueError(f"{name}: неверная страна или заголовок")
            intro = src[src.index("\n"):heads[0].start()].strip()
            for i, h in enumerate(heads):
                stop = heads[i+1].start() if i+1 < len(heads) else len(src)
                body = src[h.end():stop].strip()
                title = h[1].strip()
                if not body or not title:
                    raise ValueError(f"{name}: пустой раздел {title}")
                code = hashlib.sha256((name + "/" + title).encode()).hexdigest()[:10]
                urls = []
                for _, url in LINK.findall(intro + "\n" + body):
                    if url.startswith("https://") and urlsplit(url).hostname:
                        if url not in urls:
                            urls.append(url)
                    else:
                        target = (path.parent / url).resolve()
                        if ROOT not in target.parents or target.suffix != ".md" or not target.is_file():
                            raise ValueError(f"{name}: неизвестная ссылка {url}")
                if section != "practice" and not any(u.startswith("https://") for _, u in LINK.findall(body)):
                    raise ValueError(f"{name}: нет источника для {title}")
                cards.append(dict(id=section + "-" + code, section=section, country=country,
                                  file=name, line=src.count("\n", 0, h.start())+1, title=title,
                                  aliases=" ".join(v for k, v in ALIASES.items() if title.startswith(k)),
                                  document=src.splitlines()[0][2:], intro=plain(intro), preface=intro,
                                  text=plain(body), urls=urls, body=body))
    if len({c["id"] for c in cards}) != len(cards):
        raise ValueError("Повтор заголовка в одном файле")
    return cards


def normalize(s):
    s = s.lower().translate(DASHES)
    s = re.sub(r"\bmid[\s-]*century\b", "midcentury", s)
    s = re.sub(r"(?<!\w)мид[ -]*сенчури", "мидсенчури", s)
    s = re.sub(r"\bсканди(?:навск\w*)?\b", "scandinavian", s)
    for n, prefix in enumerate(ROOMS, 1):
        s = re.sub(rf"\b(?:{prefix}[а-я]*комнатн[а-я]*|{prefix}(?:ушка|ешка)|{n}[ -]?комнатн[а-я]*)\b",
                   f"комнат{n}", s)
    s = re.sub(r"(?<!\w)([пмpm])[\s-]*(?=\d)", lambda m: {"p":"п", "m":"м"}.get(m[1], m[1]), s)
    s = re.sub(r"\b(п\d{1,3}|м\d{3}|1-464)[ -]?([ткмtkmaа]|[тt][мm]|[уuy]1[мm]?|[бb][кk])\b",
               lambda m: m[1] + m[2].translate(SUFFIX), s)
    s = re.sub(r"(?<=\d)-(?=(?:19|20)\d{2}\b)", " ", s)
    s = re.sub(r"(?<=\d)-(?=\w)", "", s)
    return " ".join(WORD.findall(s))


def rank(card, query):
    """Match all significant terms, favoring a heading and exact series over body mentions."""
    query = normalize(query)
    if not query:
        return 1
    title = normalize(card["title"])
    aliases = normalize(card["aliases"])
    text = normalize(card["text"])
    document = normalize(card["document"])
    score = 0
    if title.startswith(query + " ") or query == title:
        score += 100
    if query in title:
        score += 30
    if query in aliases:
        score += 40
    for term in query.split():
        if term in STOP:
            continue
        if card["section"] == "series" and re.fullmatch(r"[пм]\d+\w*", term) and term not in title.split():
            return 0
        def weight(haystack):
            if term in haystack.split():
                return 8
            if len(term) >= 5 and term.isalpha():
                stem = re.sub(r"(ами|ого|ому|ыми|ью|ом|ой|ая|ия|ам|ов|ы|а|у|е|и|я)$", "", term)
                if len(stem) >= 4 and any(w.startswith(stem) for w in haystack.split()):
                    return 4
            return 0
        points = max(weight(title) * 4, weight(aliases) * 4, weight(text), weight(document) * 2)
        if not points:
            return 0
        score += points
    return score or 1


def select(cards, query="", section=None, country=None):
    rows = []
    for c in cards:
        if section and c["section"] != section:
            continue
        if country and c["country"] not in (country, "ALL"):
            continue
        score = rank(c, query)
        if score:
            rows.append((score, c))
    return [c for _, c in sorted(rows, key=lambda row: -row[0])]


def report(cards):
    docs = {url.split("#")[0] for c in cards for url in c["urls"]}
    totals = {}
    for c in cards:
        key = c["section"] + "/" + c["country"]
        totals[key] = totals.get(key, 0) + 1
    return dict(cards=len(cards), files=len({c["file"] for c in cards}),
                urls_without_fragments=len(docs), groups=totals)


def main():
    parser = argparse.ArgumentParser(description="Поиск по локальной библиотеке дизайн-бюро")
    parser.add_argument("query", nargs="*", help="слова запроса")
    parser.add_argument("--country", type=str.upper, choices=("BY", "RU"), help="страна и общие разделы")
    parser.add_argument("--section", choices=SECTIONS)
    parser.add_argument("--id", help="открыть по идентификатору")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--full", action="store_true", help="показать текст и источники")
    parser.add_argument("--json", action="store_true", help="полные карточки в JSON")
    parser.add_argument("--stats", action="store_true", help="число карточек и URL")
    parser.add_argument("--sources", action="store_true", help="источники и идентификаторы карточек в JSON")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit должен быть положительным")
    cards = select(build_cards(), " ".join(args.query), args.section, args.country)
    if args.id:
        cards = [c for c in cards if c["id"] == args.id]
    if args.stats:
        print(json.dumps(report(cards), indent=2))
    elif args.sources:
        data = {}
        for c in cards:
            for url in c["urls"]:
                data.setdefault(url, []).append(c["id"])
        print(json.dumps(data, ensure_ascii=False, indent=2))
    elif args.json:
        print(json.dumps([dict(c, caution=WARN[c["section"]], sources=[describe(url) for url in c["urls"]])
                          for c in cards[:args.limit]],
                         ensure_ascii=False, indent=2))
    elif not cards:
        print("Совпадений нет. Уточните слова или индекс. Для норм сохраните выбранную страну.")
    else:
        for c in cards[:args.limit]:
            print(f"{c['country']}  {c['title']}  [{c['id']}]\nknowledge/{c['file']}:{c['line']}")
            if args.full or args.id:
                print(WARN[c["section"]], c["preface"], c["body"], "", sep="\n\n")


if __name__ == "__main__":
    main()
