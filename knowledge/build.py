"""Build the offline reader and the catalogue from reviewed local notes."""
import argparse
import csv
from html import escape
import io
import json
import re
import sys

sys.dont_write_bytecode = True
from kb import LINK, ROOT, STOP, build_cards, normalize
from provenance import describe

INLINE = re.compile(LINK.pattern + r"|\*\*([^*\n]+)\*\*|\x60([^\x60\n]+)\x60")
LIST = re.compile(r"^(-|\d+\.) (.*)")


def inline(raw, filename, targets):
    """Only links validated in kb.build_cards, bold text and code are enabled."""
    result = []
    pos = 0
    for m in INLINE.finditer(raw):
        result.append(escape(raw[pos:m.start()]))
        if m[1]:
            url = m[2]
            if url.startswith("https://"):
                href = escape(url, quote=True)
                attrs = ' target="_blank" rel="noopener noreferrer"'
            else:
                key = (ROOT / filename).parent.joinpath(url).resolve().relative_to(ROOT)
                href = "#" + targets[key.as_posix()]
                attrs = ""
            result.append(f'<a href="{href}"{attrs}>{escape(m[1])}</a>')
        elif m[3]:
            result.append(f"<strong>{escape(m[3])}</strong>")
        else:
            result.append(f"<code>{escape(m[4])}</code>")
        pos = m.end()
    result.append(escape(raw[pos:]))
    return "".join(result)


def render(card, targets):
    def markup(s):
        return inline(s, card["file"], targets)
    out = []
    lines = card["body"].splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("**Поиск.** "):
            out.append('<details><summary>Другие названия и термины для поиска</summary><p>'
                       + markup(line[len("**Поиск.** "):]) + '</p></details>')
            i += 1
        elif line.startswith("### "):
            out.append("<h3>" + markup(line[4:]) + "</h3>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([s.strip() for s in lines[i].strip("|").split("|")])
                i += 1
            if (len(rows) < 3 or len({len(row) for row in rows}) != 1
                    or any(not re.fullmatch(r":?-+:?", s) for s in rows[1])):
                raise ValueError(f"{card['file']} {card['title']}: ошибка таблицы")
            out.append("<table><thead><tr>")
            out.extend('<th scope="col">' + markup(s) + "</th>" for s in rows[0])
            out.append("</tr></thead><tbody>")
            for row in rows[2:]:
                out.append("<tr>" + "".join("<td>" + markup(s) + "</td>" for s in row) + "</tr>")
            out.append("</tbody></table>")
        elif LIST.match(line):
            numbered = line[0].isdigit()
            tag = "ol" if numbered else "ul"
            out.append("<" + tag + ">")
            while i < len(lines) and (m := LIST.match(lines[i])) and m[1][0].isdigit() == numbered:
                out.append("<li>" + markup(m[2]) + "</li>")
                i += 1
            out.append("</" + tag + ">")
        else:
            out.append("<p>" + markup(line) + "</p>")
            i += 1
    return "".join(out)


def reader(cards):
    targets = {}
    for c in cards:
        targets.setdefault(c["file"], c["id"])
    payload = []
    for c in cards:
        row = {k: c[k] for k in ("id", "section", "country", "file", "line", "title", "text", "urls")}
        row.update(intro=inline(c["preface"], c["file"], targets), html=render(c, targets),
                   head=normalize(c["title"]), doc=normalize(c["document"]), alias=normalize(c["aliases"]))
        row["roles"] = list(dict.fromkeys((describe(u)["role"], describe(u)["limit"]) for u in c["urls"]))
        payload.append(row)
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (ROOT / "reader.html.in").read_text(encoding="utf-8")
    assert page.count("__CARDS_JSON__") == page.count("__STOP_JSON__") == 1
    return page.replace("__STOP_JSON__", json.dumps(sorted(STOP), ensure_ascii=False)).replace("__CARDS_JSON__", data)


def sources(cards):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(["URL", "Подпись", "Страна", "Раздел", "Карточка", "Файл", "Строка", "ID",
                     "Домен", "Роль источника", "Предел применения"])
    for c in cards:
        refs = LINK.findall(c["preface"] + "\n" + c["body"])
        for label, url in dict.fromkeys(refs):
            if url.startswith("https://"):
                info = describe(url)
                writer.writerow([url, label, c["country"], c["section"], c["title"],
                                 c["file"], c["line"], c["id"], info["host"], info["role"], info["limit"]])
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description="Собрать справочник для чтения без интернета")
    parser.add_argument("--check", action="store_true", help="проверить актуальность сборки без записи")
    args = parser.parse_args()
    cards = build_cards()
    stale = []
    for name, result in [("index.html", reader(cards)), ("sources.tsv", sources(cards))]:
        dest = ROOT / name
        raw = result.encode("utf-8")
        if args.check:
            if not dest.is_file() or dest.read_bytes() != raw:
                stale.append(name)
        else:
            dest.write_bytes(raw)
    if stale:
        sys.exit("Обновить через python3 knowledge/build.py — " + ", ".join(stale))
    print(f"Готово. Карточек — {len(cards)}. Файлы index.html и sources.tsv соответствуют исходникам.")


if __name__ == "__main__":
    main()
