"""Ask Disha every question in questions.csv and score the answers.

    python Evaluation/evaluate.py                  run and save results
    python Evaluation/evaluate.py --summary FILE   re-print a saved run, with human ratings

Every number comes from a real answer. For human evaluation, have people fill
in the human_rating column (1 to 5) of the results file, then use --summary.
"""

import argparse
import csv
import re
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = [
    "id", "language", "question", "answer", "retrieved", "retrieval_hit",
    "answerable", "declined", "correct", "seconds", "error", "human_rating",
]


def normalise(text):
    """Lowercase, use ASCII digits, and drop separators: "₹1,98,000" -> "₹198000"."""
    text = "".join(str(int(c)) if c.isdigit() and c.isdecimal() else c for c in text)
    return re.sub(r"(?<=\d),(?=\d)", "", text).lower()


def contains(answer, fact):
    """True if fact is in answer. A number must match whole: "5" is not in "15"."""
    pattern = re.escape(normalise(fact))
    return re.search(rf"(?<![\d.]){pattern}(?!\d|\.\d)" if fact[0].isdigit() else pattern,
                     normalise(answer)) is not None


def has_key_facts(answer, key_facts):
    """key_facts: ";" separates facts that are all needed, "|" separates accepted spellings."""
    return all(any(contains(answer, f) for f in fact.split("|")) for fact in key_facts.split(";"))


def score(row, result):
    answerable = bool(row["key_facts"])
    expected = set(row["expected_sources"].split("|"))
    if answerable:
        correct = result.answered and has_key_facts(result.text, row["key_facts"])
        hit = int(bool(expected & set(result.retrieved)))
    else:
        correct, hit = not result.answered, ""
    return {
        "answer": result.text,
        "retrieved": " | ".join(result.retrieved),
        "retrieval_hit": hit,
        "answerable": int(answerable),
        "declined": int(not result.answered),
        "correct": int(correct),
    }


def ask(rag, row):
    history = []
    if row["previous_question"]:
        history = [
            {"role": "user", "content": row["previous_question"]},
            {"role": "assistant", "content": rag.answer(row["previous_question"]).text},
        ]
    start = time.perf_counter()
    result = rag.answer(row["question"], history)
    return {**score(row, result), "seconds": round(time.perf_counter() - start, 2)}


def summarise(rows):
    done = [r for r in rows if not r["error"]]
    answerable = [r for r in done if int(r["answerable"])]
    unanswerable = [r for r in done if not int(r["answerable"])]

    def rate(label, group, column):
        if group:
            hits = sum(int(r[column]) for r in group)
            print(f"{label:<34}{hits}/{len(group)}  ({hits / len(group):.0%})")

    rate("Found the right entry", answerable, "retrieval_hit")
    rate("Correct answer", answerable, "correct")
    for language in sorted({r["language"] for r in answerable}):
        rate(f"  {language}", [r for r in answerable if r["language"] == language], "correct")
    rate("Declined when it should", unanswerable, "correct")
    if done:
        seconds = sorted(float(r["seconds"]) for r in done)
        print(f"{'Median response time':<34}{seconds[len(seconds) // 2]:.1f}s")
    ratings = [float(r["human_rating"]) for r in rows if r["human_rating"]]
    if ratings:
        mean = sum(ratings) / len(ratings)
        print(f"{'Human rating (1-5)':<34}{mean:.2f}  ({len(ratings)} rated)")
    else:
        print(f"{'Human rating (1-5)':<34}not collected")
    if len(done) < len(rows):
        print(f"\n{len(rows) - len(done)} question(s) FAILED and are not in the scores above.")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--summary", type=Path, metavar="FILE")
    parser.add_argument("--limit", type=int, help="only ask the first N questions")
    args = parser.parse_args()
    if args.summary:
        summarise(read_csv(args.summary))
        return 0

    sys.path.insert(0, str(HERE.parent / "RAG"))
    import rag

    questions = read_csv(HERE / "questions.csv")[: args.limit]
    path = HERE / "results" / f"{datetime.now():%Y-%m-%d_%H%M%S}.csv"
    path.parent.mkdir(exist_ok=True)
    rows = []
    # utf-8-sig so that Excel shows the Hindi correctly to human raters
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        for i, question in enumerate(questions, 1):
            row = dict.fromkeys(FIELDS, "")
            row.update({k: question[k] for k in ("id", "language", "question")})
            try:
                row.update(ask(rag, question))
            except Exception as error:
                row["error"] = f"{type(error).__name__}: {error}"
            rows.append(row)
            writer.writerow(row)
            f.flush()
            status = "FAILED" if row["error"] else ("ok" if row["correct"] else "wrong")
            print(f"[{i}/{len(questions)}] {status:<7}{row['question']}")
    print(f"\nSaved to {path}\n")
    summarise(rows)
    return int(any(r["error"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())
