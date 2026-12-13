"""Run with python3 -B knowledge/test_kb.py from the repository root."""
import csv
from html.parser import HTMLParser
import io
import json
import re
import sys
import unittest

sys.dont_write_bytecode = True
import build
import kb


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.urls.append(dict(attrs)["href"])


class TestLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = kb.build_cards()

    def first(self, q, section=None, country=None):
        rows = kb.select(self.cards, q, section, country)
        self.assertTrue(rows, q)
        return rows[0]

    def test_inventory(self):
        report = kb.report(self.cards)
        self.assertGreaterEqual(report["urls_without_fragments"], 250)
        for group, n in {"styles/ALL": 20, "ergonomics/ALL": 16, "practice/ALL": 8,
                         "norms/RU": 32, "norms/BY": 26, "series/RU": 30, "series/BY": 19}.items():
            self.assertGreaterEqual(report["groups"][group], n)

    def test_source_positions(self):
        for c in self.cards:
            src = (kb.ROOT / c["file"]).read_text(encoding="utf-8").splitlines()
            self.assertEqual(src[c["line"]-1], "## " + c["title"])
            if c["section"] != "practice":
                self.assertTrue(c["urls"])

    def test_aliases_from_series_titles(self):
        for c in kb.select(self.cards, section="series"):
            name, sep, aliases = c["title"].partition(" (")
            terms = [name] + (aliases.rstrip(")").split(", ") if sep else [])
            for q in terms:
                with self.subTest(q=q, country=c["country"]):
                    self.assertEqual(self.first(q, "series", c["country"])["id"], c["id"])

    def test_series(self):
        for q, expected in [("P‑44T", "П-44Т "), ("П 44 К", "П-44К "), ("П44", "П-44 "),
                            ("М464 У1", "М-464-У1 "), ("M-464BK", "М-464БК "),
                            ("М-464 однокомнатная", "М-464 "), ("1-464A", "1-464А ")]:
            self.assertTrue(self.first(q, "series")["title"].startswith(expected), q)
        self.assertIn("не подтверждены", self.first("М464БК", "series")["text"])
        self.assertIn("57,8", self.first("П44", "series")["text"])
        self.assertIn("34,2", self.first("М464", "series")["text"])

    def test_region(self):
        for section in ("norms", "series"):
            for country in ("RU", "BY"):
                rows = kb.select(self.cards, "", section, country)
                self.assertEqual({c["country"] for c in rows}, {country})
        for q, section, country in [("СП 256", "norms", "BY"), ("СТБ 2255", "norms", "RU"),
                                    ("П44", "series", "BY"), ("М464", "series", "RU")]:
            self.assertFalse(kb.select(self.cards, q, section, country))
        self.assertEqual(self.first("MCM", "styles", "BY")["country"], "ALL")

    def test_drawing_and_services(self):
        for q, country, expected in [("СПДС штамп", "RU", "ГОСТ Р 21.101"),
                                     ("СТБ 2255 штамп", "BY", "рамка"),
                                     ("СН 3.02.01 редакция", "BY", "Жилые здания"),
                                     ("розетки в ванной", "BY", "Электрика в ванной"),
                                     ("электрика", "RU", "СП 256"),
                                     ("сантехника", "RU", "СП 30"),
                                     ("теплый пол", "BY", "СН 4.02.03")]:
            self.assertIn(expected, self.first(q, "norms", country)["title"], q)
        self.assertIn("2027", self.first("СН 3.02.01 редакция", "norms", "BY")["text"])

    def test_brief(self):
        for q in ("mid century", "Мид-сенчури", "midcentury", "MCM"):
            c = self.first(q, "styles")
            self.assertIn("Mid-century modern", c["title"])
            self.assertIn("Орех и вишня", c["text"])
            self.assertTrue(any("moma.org/" in url for url in c["urls"]))
        self.assertIn("Scandinavian", self.first("скандинавский стиль")["title"])
        self.assertIn("Спальня", self.first("проход между кроватью и шкафом")["title"])
        self.assertIn("рабочий проход", self.first("кухня проход", "ergonomics")["title"])
        self.assertEqual(self.first("альбом")["section"], "practice")
        self.assertIn("Выпуск PDF", self.first("печать", "practice")["title"])
        self.assertIn("Гостиная", self.first("разложенный диван", "ergonomics")["title"])

    def test_reader(self):
        html = build.reader(self.cards)
        self.assertNotIn("__CARDS_JSON__", html)
        self.assertNotIn("__STOP_JSON__", html)
        payload = json.loads(re.search(r"^const cards = (.*);$", html, re.M)[1])
        ids = {c["id"] for c in self.cards}
        self.assertEqual(ids, {c["id"] for c in payload})
        for c in payload:
            parser = Links()
            parser.feed(c["intro"] + c["html"])
            for href in parser.urls:
                self.assertTrue(href.startswith("https://") or
                                (href.startswith("#") and href[1:] in ids), href)
            self.assertEqual(set(c["urls"]), {u for u in parser.urls if not u.startswith("#")})
        self.assertNotIn("<script>", build.inline("<script>", "", {}))

    def test_register(self):
        rows = csv.DictReader(io.StringIO(build.sources(self.cards)), delimiter="\t")
        self.assertEqual({(r["ID"], r["URL"]) for r in rows},
                         {(c["id"], u) for c in self.cards for u in c["urls"]})

    def test_source_roles(self):
        for c in self.cards:
            for u in c["urls"]:
                info = kb.describe(u)
                self.assertTrue(info["role"] and info["limit"] and info["host"])
        self.assertIn("Копия", kb.describe("https://ru.scribd.com/")["role"])
        self.assertIn("Музей", kb.describe("https://www.moma.org/")["role"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
