"""Constrained English to SQL. Only identified fields can enter a query."""

from contextlib import closing
import csv, io, math, re, sqlite3, zipfile
from openpyxl import load_workbook


def read_rows(name, raw):
    if name.lower().endswith(".csv"):
        yield from csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    else:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(x.file_size for x in z.infolist()) > 25_000_000:
                raise ValueError("Workbook expands beyond 25 MB.")
        book = load_workbook(
            io.BytesIO(raw), read_only=True, data_only=True, keep_links=False
        )
        try:
            sheet = book.worksheets[0]
            if (sheet.max_column or 0) > 30 or (sheet.max_row or 0) > 10001:
                raise ValueError("Use a sheet with up to 30 columns and 10,000 rows.")
            yield from sheet.iter_rows(values_only=True)
        finally:
            book.close()


def numeric(v):
    try:
        n = float(v)
        return math.isfinite(n) and abs(n) < 1e15
    except (TypeError, ValueError):
        return False


def parse_table(name, raw):
    try:
        it = read_rows(name, raw)
        cols = [str(x or "").strip() for x in next(it)]
        if (
            not 1 <= len(cols) <= 30
            or any(not re.fullmatch(r"[\w][\w .()%-]{0,49}", h) for h in cols)
            or len(set(h.casefold() for h in cols)) != len(cols)
        ):
            raise ValueError(
                "Use 1–30 unique headers starting with a letter or number. Avoid symbols other than _ . ( ) % and -."
            )
        rows = []
        for index, row in enumerate(it, 2):
            if index > 10001:
                raise ValueError("Maximum 10,000 rows per file.")
            if all(x is None or not str(x).strip() for x in row):
                continue
            if len(row) != len(cols):
                raise ValueError(
                    f"Row {index} has a different number of cells from the header."
                )
            values = [
                str(x).strip() if x is not None and str(x).strip() else None
                for x in row
            ]
            if any(s and len(s) > 500 for s in values):
                raise ValueError("Keep each cell under 501 characters.")
            rows.append(values)
    except (UnicodeError, csv.Error, StopIteration, zipfile.BadZipFile):
        raise ValueError("Check the file. Use UTF-8 CSV or an unprotected XLSX file.")
    if not rows:
        raise ValueError("Include a header and data rows.")
    measures = []
    for i, h in enumerate(cols):
        values = [r[i] for r in rows if r[i] is not None]
        if values and all(numeric(x) for x in values):
            measures.append(h)
            for row in rows:
                if row[i] is not None:
                    row[i] = float(row[i])
    return dict(columns=cols, measures=measures, rows=rows)


def norm(s):
    return re.sub(r"[^\w]+", " ", s.lower().replace("_", " ")).strip()


def has(text, phrase):
    return bool(phrase) and f" {phrase} " in f" {text} "


def fields(t):
    return [c for c in t["columns"] if c not in t["measures"]]


def plan(t, question):
    q = norm(question)
    dims = fields(t)
    measures = sorted(
        [c for c in t["measures"] if has(q, norm(c))], key=len, reverse=True
    )
    if any(
        has(q, w)
        for w in [
            "median",
            "forecast",
            "excluding",
            "except",
            "before",
            "after",
            "greater than",
            "less than",
            "above",
            "below",
            "between",
            "percentage of",
            "not",
        ]
    ) or re.search(r"[<>=]", question):
        raise ValueError(
            "Try a single sum, average, minimum, maximum or row count with an optional grouping."
        )
    count = any(
        has(q, x)
        for x in ["count", "how many rows", "number of rows", "how many records"]
    )
    if len(measures) > 1:
        raise ValueError("Ask about one numeric column at a time.")
    if not measures and not count:
        raise ValueError(
            "Mention a numeric column or ask for a row count. Available measures include "
            + (", ".join(t["measures"]) or "row count only")
            + "."
        )
    op = "COUNT" if count else "SUM"
    if not count:
        for word, fn in [
            ("average", "AVG"),
            ("mean", "AVG"),
            ("avg", "AVG"),
            ("minimum", "MIN"),
            ("min", "MIN"),
            ("maximum", "MAX"),
            ("max", "MAX"),
        ]:
            if has(q, word):
                op = fn
                break
    group = None
    for c in sorted(dims, key=len, reverse=True):
        word = norm(c)
        if any(
            has(q, x)
            for x in [
                "by " + word,
                "each " + word,
                "per " + word,
                "which " + word,
                "across " + word + "s",
                word + "ly",
            ]
        ) or (word == "month" and has(q, "monthly")):
            group = c
            break
    filters = []
    for c in dims:
        options = {
            str(row[t["columns"].index(c)])
            for row in t["rows"]
            if row[t["columns"].index(c)] != None
        }
        matches = sorted(
            x
            for x in options
            if len(norm(x)) >= 2 and has(q, norm(x)) and norm(x) != norm(c)
        )
        if len(matches) > 12:
            raise ValueError("Too many categories matched. Try a shorter question.")
        if len(matches) > 1 and not group:
            group = c
        if matches:
            filters.append((c, matches))
    if not group:
        for c in dims:
            if has(q, norm(c)) or has(q, norm(c) + "s"):
                group = c
                break
    requested = re.findall(r"\bq[1-4]\b", q)
    if any(
        x not in [norm(v) for _, values in filters for v in values] for x in requested
    ):
        raise ValueError("That quarter does not appear in the text columns.")
    if not filters and re.search(r"\b(for|in|where|during)\s+", q):
        raise ValueError(
            "I could not match the filter. Use an exact category from the table."
        )
    if not group and re.search(r"\b(by|per|each)\s+", q):
        raise ValueError("Name an existing text column after “by”.")
    return dict(
        op=op, measure=measures[0] if measures else None, group=group, filters=filters
    )


def quote(c):
    return '"' + c.replace('"', '""') + '"'


def fmt(v):
    return (
        f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, (int, float)) else str(v)
    )


def run(t, p):
    cols = t["columns"]
    group = p["group"]
    measure = p["measure"]
    op = p["op"]
    if (
        op not in ("SUM", "COUNT", "MIN", "MAX", "AVG")
        or (measure not in t["measures"] and not (measure is None and op == "COUNT"))
        or (group and group not in fields(t))
    ):
        raise ValueError("Select a valid measure and grouping.")
    metric = op + "(" + (quote(measure) if measure else "*") + ")"
    sql = (
        "SELECT "
        + (quote(group) + ", " if group else "")
        + metric
        + ' AS "result" FROM records'
    )
    args = []
    where = []
    for col, values in p["filters"]:
        if col not in fields(t):
            raise ValueError("Invalid filter.")
        where.append(quote(col) + " IN (" + ", ".join("?" for _ in values) + ")")
        args.extend(values)
    if where:
        sql += " WHERE " + " AND ".join(where)
    if group:
        sql += " GROUP BY 1 ORDER BY 1"
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(
            "CREATE TABLE records ("
            + ", ".join(
                quote(c) + (" REAL" if c in t["measures"] else " TEXT") for c in cols
            )
            + ")"
        )
        db.executemany(
            "INSERT INTO records VALUES (" + ",".join("?" * len(cols)) + ")", t["rows"]
        )
        db.execute("PRAGMA query_only = ON")
        results = db.execute(sql, args).fetchall()
    if len(results) > 100:
        raise ValueError("More than 100 groups. Choose a smaller category.")
    points = [
        dict(
            label=str(r[0] if r[0] is not None else "(blank)") if group else "All rows",
            value=round(r[-1], 6),
        )
        for r in results
        if r[-1] is not None
    ]
    if not points:
        raise ValueError("No numeric results for this selection.")
    title = (
        {
            "SUM": "Total",
            "COUNT": "Count of",
            "AVG": "Average",
            "MAX": "Maximum",
            "MIN": "Minimum",
        }[op]
        + " "
        + (measure or "rows")
        + (" by " + group if group else "")
    )
    summary = (
        title
        + " — "
        + ", ".join(f"{v['label']}: {fmt(v['value'])}" for v in points[:6])
    )
    if len(points) > 6:
        summary += f" (first 6 of {len(points)})"
    if len(points) > 1:
        best = max(points, key=lambda x: x["value"])
        summary += f". Highest: {best['label']} ({fmt(best['value'])})."
        if norm(group) in ["quarter", "month", "year", "date"]:
            first, last = points[0], points[-1]
            delta = last["value"] - first["value"]
            pct = f" ({delta/abs(first['value']):+.2%})" if first["value"] else ""
            summary += (
                f" Change from {first['label']} to {last['label']}: {fmt(delta)}{pct}."
            )
    if args:
        summary += " Filters: " + ", ".join(args) + "."
    return dict(title=title, points=points, summary=summary, sql=sql, params=args)


def breakdown(t, plan_used, chart):
    """Find the largest absolute regional movement across two matching periods."""
    group = plan_used["group"]
    region = next((c for c in fields(t) if norm(c) == "region"), None)
    if (
        not region
        or plan_used["op"] != "SUM"
        or norm(group or "") not in ("quarter", "month", "year")
        or len(chart["points"]) != 2
    ):
        return None
    if any(c == region for c, _ in plan_used["filters"]):
        return None
    split = []
    for period in chart["points"]:
        # Only a real label can become a SQL parameter.
        if period["label"] == "(blank)":
            return None
        filters = [(c, vals) for c, vals in plan_used["filters"] if c != group]
        filters.append((group, [period["label"]]))
        try:
            split.append(run(t, dict(plan_used, group=region, filters=filters)))
        except ValueError:
            return None
    first, second = [
        {v["label"]: v["value"] for v in result["points"]} for result in split
    ]
    if set(first) != set(second) or len(first) < 2 or "(blank)" in first:
        return None
    key = max(first, key=lambda x: abs(second[x] - first[x]))
    diff = second[key] - first[key]
    if not diff:
        return None
    direction = "rose" if diff > 0 else "fell"
    summary = f"The largest absolute regional change was in {key}. {plan_used['measure']} {direction} from {fmt(first[key])} to {fmt(second[key])}, a change of {fmt(diff)}."
    chart["summary"] += "\n" + summary
    chart["audit"] = [
        dict(sql=c["sql"], params=c["params"], points=c["points"]) for c in split
    ]
    return key
