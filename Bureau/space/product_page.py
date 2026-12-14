"""Черновики из локального HTML. Читает подмножество schema.org без сети и JavaScript.

python product_page.py page.html --url https://example.org/product --out draft.json
python product_page.py --self-test

Код 0 означает доступный для проверки черновик. Код 2 означает блокировку
или ошибку ввода. Ни один результат автоматически не подтверждает товар.
"""
import argparse
from decimal import Decimal, InvalidOperation
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit


AXES = ("width", "depth", "height")
FACTORS = {
    unit: factor
    for factor, units in (
        (1, "mmt mm мм millimeter millimeters millimetre millimetres миллиметр миллиметра миллиметров"),
        (10, "cmt cm см centimeter centimeters centimetre centimetres сантиметр сантиметра сантиметров"),
        (1000, "mtr m м meter meters metre metres метр метра метров"),
    )
    for unit in units.split()
}
OTHER_SIZE = re.compile(
    r"упаков|коробк|транспортн|спальн\w*\s+мест|матрас|спал[ьн]\w*\s+площ|"
    r"сиден|сидень|посадочн|package|packaging|carton|shipping|sleep|mattress|"
    r"bed[ -]?(size|surface|area)|\bseat\b|\bbox\b", re.I
)


class Scripts(HTMLParser):
    """Only collect literal JSON-LD script data, ignoring JS and external sources."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.blocks = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and "src" not in attrs:
            mime = (attrs.get("type") or "").split(";")[0].strip().lower()
            if mime == "application/ld+json":
                self.current = []

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.current is not None:
            self.blocks.append("".join(self.current).strip().lstrip("\ufeff"))
            self.current = None


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Повтор поля JSON")
        result[key] = value
    return result


def invalid_number(value):
    raise ValueError(f"Недопустимое число {value}")


def many(value):
    return value if isinstance(value, list) else [value]


def text(value):
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        return " ".join(str(value).split()) or None
    return None


def types(node):
    return {re.sub(r"^(?:https?://(?:www\.)?schema\.org/|schema:)", "", name)
            for name in many(node.get("@type")) if isinstance(name, str)}


def web_url(url):
    try:
        parsed = urlsplit(url)
        return bool(parsed.scheme in ("https", "http") and parsed.hostname and
                    parsed.username is None and not re.search(r"[\s\\\x00-\x1f]", url))
    except ValueError:
        return False


def millimetres(q):
    """Only exact, positive, explicitly dimensioned values are candidates."""
    if not isinstance(q, dict) or ("@type" in q and types(q) != {"QuantitativeValue"}):
        raise ValueError("нужно поле QuantitativeValue")
    labels = " ".join(str(q.get(k, "")) for k in
                      ("name", "description", "alternateName", "propertyID", "valueReference", "@id"))
    if OTHER_SIZE.search(labels) or "valueReference" in q:
        raise ValueError("не подтверждён внешний габарит изделия")
    if "minValue" in q or "maxValue" in q:
        raise ValueError("диапазон требует уточнения")
    factors = []
    for key in ("unitCode", "unitText"):
        if key in q:
            unit = (text(q[key]) or "").casefold().rstrip(".")
            if unit not in FACTORS:
                raise ValueError("неизвестная единица")
            factors.append(FACTORS[unit])
    if not factors:
        raise ValueError("нет единицы измерения")
    if len(set(factors)) > 1:
        raise ValueError("единицы противоречат друг другу")
    raw = str(q.get("value", "")).strip()
    if not re.fullmatch(r"[0-9]{1,12}(?:[.,][0-9]{1,9})?", raw):
        raise ValueError("нужно одно числовое значение")
    mm = Decimal(raw.replace(",", ".")) * factors[0]
    if mm <= 0:
        raise ValueError("размер должен быть положительным")
    return mm


def extract(raw, url):
    if not web_url(url):
        raise ValueError("Нужен адрес страницы HTTP(S) без данных входа")
    scripts = Scripts()
    scripts.feed(raw.decode("utf-8-sig"))
    scripts.close()
    issues = ["Незакрытый блок JSON-LD"] if scripts.current is not None else []
    nodes, refs, variants = [], {}, []

    def collect(value, parent=None):
        if isinstance(value, list):
            for element in value:
                collect(element, parent)
        if not isinstance(value, dict):
            return
        ident = text(value.get("@id"))
        if ident and len(value) > 1:
            if ident in refs and refs[ident] != value:
                issues.append(f"Неоднозначная ссылка @id {ident}")
            refs[ident] = value
        if parent is not None:
            variants.append((value, parent))
        if types(value) & {"Product", "ProductModel"}:
            nodes.append(value)
        # Shipping, additionalProperty, offers and related accessories are not products here.
        for field in ("@graph", "mainEntity"):
            collect(value.get(field))
        if types(value) & {"ProductGroup", "Product", "ProductModel"}:
            collect(value.get("hasVariant"), value)

    for number, block in enumerate(scripts.blocks, 1):
        try:
            collect(json.loads(block, object_pairs_hook=unique_keys, parse_float=Decimal,
                               parse_constant=invalid_number))
        except (ValueError, RecursionError, InvalidOperation):
            issues.append(f"Не удалось прочитать блок JSON-LD №{number}")

    def resolve(value):
        if isinstance(value, dict) and set(value) == {"@id"}:
            return refs.get(text(value["@id"]), value)
        return value

    parents = {}
    for child, parent in variants:
        target = resolve(child)
        if not types(target) & {"Product", "ProductModel"}:
            issues.append("Не удалось определить вариант товара")
        elif id(target) in parents and parents[id(target)] is not parent:
            issues.append("Один вариант отнесён к разным группам")
        else:
            parents[id(target)] = parent

    items = []
    for node in nodes:
        if node.get("hasVariant") or "ProductGroup" in types(node):
            continue
        group = parents.get(id(node)) or resolve(node.get("isVariantOf"))
        group = group if isinstance(group, dict) else {}
        brand = resolve(node.get("brand", group.get("brand")))
        sku = text(node.get("sku"))
        name = text(node.get("name")) or text(group.get("name"))
        problems = []
        if not sku:
            problems.append("Нет артикула для проверки варианта")
        if not name:
            problems.append("Нет названия")
        wrong_scope = re.search(
            r"упаковк|packaging|shipping box|коробка для|^(?:размер\w* )?спальн\w* мест|"
            r"^(?:sleeping area|mattress size|package dimensions)", name or "", re.I
        )
        link = text(node.get("url"))
        if link:
            try:
                link = urljoin(url, link)
            except ValueError:
                link = None
            if not link or not web_url(link):
                problems.append("Неподходящий URL варианта")
                link = None
        sizes = []
        for axis in AXES:
            try:
                if wrong_scope:
                    raise ValueError("вместо изделия описан другой объект")
                entries = many(node.get(axis))
                if axis not in node or not entries or entries == [None]:
                    raise ValueError("нет размера изделия")
                values = {millimetres(resolve(entry)) for entry in entries}
                if len(values) != 1:
                    raise ValueError("противоречивые значения")
                mm = values.pop()
                sizes.append(int(mm) if mm == int(mm) else float(mm))
            except ValueError as exc:
                sizes.append(None)
                problems.append(f"{axis} — {exc}")
        items.append({
            "sku": sku, "name": name, "brand": text(brand.get("name") if isinstance(brand, dict) else brand),
            "size_mm": sizes, "source": url, "variant_url": link,
            "group_id": text(group.get("productGroupID")) or text(node.get("inProductGroupWithID")),
            "variant": {k: text(node[k]) for k in ("color", "size", "material") if text(node.get(k))},
            "issues": problems,
        })

    by_sku = {}
    for item in items:
        if item["sku"]:
            by_sku.setdefault(item["sku"], []).append(item)
    for matches in by_sku.values():
        if len(matches) > 1:
            conflicts = [len(set(values)) > 1 for values in zip(*(i["size_mm"] for i in matches))]
            for item in matches:
                item["issues"].append("Несколько записей с одним артикулом, сверить вручную")
                for index, conflict in enumerate(conflicts):
                    if conflict:
                        item["size_mm"][index] = None
    if not items:
        issues.append("Нет доступных Product в JSON-LD")
    digest = hashlib.sha256(raw).hexdigest()
    for item in items:
        item["status"] = "blocked" if issues or item["issues"] else "draft"
        item["requires_confirmation"] = True
        item["sha256"] = digest
    return {
        "status": "blocked" if issues or any(i["issues"] for i in items) else "draft",
        "requires_confirmation": True, "source": url, "sha256": digest,
        "size_order": list(AXES), "items": items, "issues": issues,
    }


def self_test():
    url = "https://example.org/catalog/a"

    def page(data):
        raw = ('<script>throw 1</script><script type="application/ld+json;charset=utf-8">' +
               json.dumps(data, ensure_ascii=False) + '</script>').encode()
        return extract(raw, url)

    def q(value, unit):
        return {"@type": "QuantitativeValue", "value": value, "unitCode": unit}

    base = {"@type": "Product", "sku": "A", "name": "Кресло", "width": q(730, "MMT"),
            "depth": q("82,5", "см"), "height": {"value": 0.9, "unitText": "m"}}
    ok = page(base)
    assert ok["status"] == "draft" and ok["requires_confirmation"]
    assert ok["items"][0]["size_mm"] == [730, 825, 900]
    for wrong in [None, "56 cm", q(23, "in"), q(-1, "m"), q(True, "cm"),
                  dict(q(10, "cm"), unitText="мм"), dict(q(3, "m"), maxValue=4),
                  dict(q(80, "cm"), name="Ширина спального места"),
                  dict(q(91, "cm"), description="Ширина упаковки"), [q(8, "cm"), q(9, "cm")]]:
        test = page(dict(base, width=wrong))
        assert test["status"] == "blocked" and test["items"][0]["size_mm"][0] is None
    missing = dict(base, shippingDetails={"width": q(600, "mm")})
    del missing["width"]
    assert page(missing)["items"][0]["size_mm"][0] is None
    assert page(dict(base, name="Спальное место"))["items"][0]["size_mm"] == [None] * 3
    group = {"@type": "ProductGroup", "brand": {"name": "Бренд"}, "productGroupID": "G",
             "hasVariant": [{"@id": "#a"}, dict(base, sku="B", width=q(750, "mm"), url="/b")]}
    variants = page({"@graph": [group, {**base, "@id": "#a"}]})["items"]
    assert len(variants) == 2 and all(v["brand"] == "Бренд" for v in variants)
    assert {v["sku"]: v["size_mm"][0] for v in variants} == {"A": 730, "B": 750}
    assert next(v for v in variants if v["sku"] == "B")["variant_url"] == "https://example.org/b"
    duplicates = page([base, dict(base, height=q(91, "cm"))])
    assert all(v["size_mm"][2] is None and v["status"] == "blocked" for v in duplicates["items"])
    assert page({"@type": "WebPage"})["status"] == "blocked"
    print("OK — проверены единицы, варианты, недостающие данные и конфликты размеров.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, nargs="?")
    parser.add_argument("--url")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if not (args.html and args.url and args.out):
        parser.error("Нужны локальный файл HTML в UTF-8, --url и --out")
    try:
        if not args.html.is_file() or args.html.stat().st_size > 32 * 1024**2:
            raise ValueError("Нужен обычный HTML-файл до 32 МиБ")
        if args.out.exists() and args.html.samefile(args.out):
            raise ValueError("Нельзя перезаписать исходную страницу")
        result = extract(args.html.read_bytes(), args.url)
        content = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(content, encoding="utf-8")
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(f"{result['status']} — позиций {len(result['items'])}, нужна ручная проверка. {args.out}")
    return 0 if result["status"] == "draft" else 2


if __name__ == "__main__":
    sys.exit(main())
