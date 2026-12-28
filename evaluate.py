"""Small repeatable checks on the bundled fictional example, never on private uploads."""

import json, re
from sample_data import ROOT, SALES, NOTES
from reasoning import document, ask
from analytics import parse_table


def benchmark():
    docs = [dict(name=NOTES, payload=document((ROOT / NOTES).read_bytes()))]
    table = dict(name=SALES, payload=parse_table(SALES, (ROOT / SALES).read_bytes()))
    cases = []

    def record(kind, q, expected, actual, ok):
        cases.append(
            dict(kind=kind, question=q, expected=expected, actual=actual, passed=ok)
        )

    for q, expected in [
        ("Total revenue", [1632000]),
        ("Revenue by quarter", [840000, 792000]),
        ("Total revenue for South in Q2", [225000]),
    ]:
        out = ask(mode="auto", question=q, table=table, docs=docs, ai=True)
        values = [p["value"] for p in out["chart"]["points"]]
        record("SQL", q, str(expected), str(values), values == expected)
    for q, expected in [
        ("When must I submit travel receipts?", 3),
        ("How much paid annual leave is available?", 4),
        ("What happened to the South shipments?", 1),
        ("What dental insurance is offered?", None),
    ]:
        out = ask(mode="docs", question=q, table=table, docs=docs, ai=True)
        top = next((r["page"] for r in out["references"]), None)
        record(
            "Top page" if expected else "Abstention",
            q,
            str(expected or "No match"),
            str(top or "No match"),
            top == expected,
        )
        if expected in [3, 4]:
            value = "14" if expected == 3 else "18"
            used = "Extract only" not in out["steps"] and any(
                x.startswith("Llama") for x in out["steps"]
            )
            ok = (
                bool(re.search(r"\b" + value + r"\s+days?\b", out["answer"], re.I))
                if used
                else None
            )
            record(
                "LLM phrase",
                q,
                value + " days",
                out["answer"] if used else "Skipped • no generated answer",
                ok,
            )
    return cases


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
