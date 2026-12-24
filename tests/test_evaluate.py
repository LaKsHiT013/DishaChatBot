import csv

import pytest

from conftest import ROOT
from evaluate import has_key_facts, read_csv, score
from rag import Answer


@pytest.mark.parametrize(
    "answer, facts, expected",
    [
        ("It is ₹1,98,000 per year.", "198000", True),
        ("फीस १,९८,००० है", "198000", True),
        ("15 days", "5", False),
        ("0.5 credits", "5", False),
        ("The fine is Rs. 10.", "10", True),
        ("Up to three books for 15 days", "3|three;15", True),
        ("Up to three books", "3|three;15", False),
    ],
)
def test_key_facts(answer, facts, expected):
    assert has_key_facts(answer, facts) is expected


def test_unanswerable_question_is_correct_only_when_declined():
    row = {"key_facts": "", "expected_sources": ""}
    assert score(row, Answer("I don't know", False))["correct"] == 1
    assert score(row, Answer("It is 1234", True))["correct"] == 0


def test_every_expected_fact_is_in_the_knowledge_base():
    with open(ROOT / "RAG" / "iiitn.csv", encoding="utf-8", newline="") as f:
        entries = {row["Name"]: row["Details"] for row in csv.DictReader(f)}
    for row in read_csv(ROOT / "Evaluation" / "questions.csv"):
        if row["key_facts"]:
            sources = row["expected_sources"].split("|")
            assert not set(sources) - entries.keys(), row["question"]
            text = "\n".join(entries[name] for name in sources)
            assert has_key_facts(text, row["key_facts"]), row["question"]
