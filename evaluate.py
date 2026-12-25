"""Score a method against the correct answers.

    python evaluate.py baseline
    python evaluate.py gemini
"""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

from contractiq.llm import ModelError
from contractiq.pdf_text import read_pdf
from contractiq.pipeline import METHODS, check_fields, extract
from contractiq.schema import FIELDS
from contractiq.verify import normalise

ROOT = Path(__file__).parent


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower())) - {"the", "of", "on", "no", "in", "at"}


def is_correct(field: str, got: str | None, expected: str | None) -> bool:
    if not got or not expected:
        return not got and not expected
    if field in ("monthly_rent", "security_deposit"):
        return re.sub(r"\D", "", re.sub(r"\.0+$", "", got)) == expected
    if field == "notice_period":
        return normalise(got).rstrip("s") == expected.rstrip("s")
    if field == "parties":
        names = [words(n) for n in expected.split(";")]
        found = [words(n) for n in got.split(";")]
        return len(found) == 2 and all(n <= f for n, f in zip(names, found))
    if field == "property":  # allow different word order; 80% of the words must match both ways
        a, b = words(got), words(expected)
        return len(a & b) >= 0.8 * max(len(a), len(b))
    return normalise(got) == expected


def main() -> None:
    load_dotenv(ROOT / ".env")
    if len(sys.argv) != 2 or sys.argv[1] not in METHODS:
        sys.exit(f"Usage: python evaluate.py [{' | '.join(METHODS)}]")
    method = sys.argv[1]
    correct = json.loads((ROOT / "data" / "answers.json").read_text(encoding="utf-8"))
    rows, by_field = [], {field: 0 for field in FIELDS}
    documents = {name: read_pdf(ROOT / "data" / "samples" / f"{name}.pdf") for name in correct}
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = dict(zip(documents, pool.map(lambda d: extract(d, method), documents.values())))
    except ModelError as error:
        sys.exit(f"Stopped: {error} Finished contracts are saved, so running this again continues from here.")
    for name, expected in correct.items():
        document = documents[name]
        checked = check_fields(results[name], document)
        for field in FIELDS:
            result = checked[field]
            ok = is_correct(field, result.value, expected[field])
            by_field[field] += ok
            rows.append({"contract": name, "field": field, "expected": expected[field], "got": result.value,
                         "correct": ok, "status": result.status, "held_out": "heldout" in name})

    def share(items, test):
        return f"{sum(map(test, items))}/{len(items)}"

    answered = [r for r in rows if r["got"]]
    missing = [r for r in rows if r["expected"] is None]
    summary = {
        "method": method,
        "correct": share(rows, lambda r: r["correct"]),
        "accuracy": round(sum(r["correct"] for r in rows) / len(rows), 3),
        "held_out_correct": share([r for r in rows if r["held_out"]], lambda r: r["correct"]),
        "answers_with_verified_quote": share(answered, lambda r: r["status"] == "Verified"),
        "wrong_answers_shown": sum(not r["correct"] for r in answered),
        "missing_terms_left_blank": share(missing, lambda r: r["got"] is None),
        "correct_by_field": {field: f"{n}/{len(correct)}" for field, n in by_field.items()},
    }
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / f"{method}.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    for r in rows:
        if not r["correct"] and not r["held_out"]:  # held-out mistakes stay hidden while tuning
            print(f"  wrong  {r['contract']:<26} {r['field']:<17} expected {r['expected']!r}, got {r['got']!r}")


if __name__ == "__main__":
    main()
