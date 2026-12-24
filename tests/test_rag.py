from types import SimpleNamespace

import pytest

import rag
import rag_input

DOCS = [{"name": "warden", "details": "Dr. Harsh Goud", "score": 0.9}]


@pytest.fixture
def model(monkeypatch):
    """Replace Gemini and Pinecone, recording what they were asked."""
    calls = SimpleNamespace(prompts=[], searches=[], replies=[])

    def generate(prompt, system=None):
        calls.prompts.append(prompt)
        return calls.replies.pop(0)

    def retrieve(question):
        calls.searches.append(question)
        return DOCS

    monkeypatch.setattr(rag, "generate", generate)
    monkeypatch.setattr(rag, "retrieve", retrieve)
    return calls


def test_answer_uses_context_and_returns_sources(model):
    model.replies = ["Dr. Harsh Goud.\n[SOURCES] warden | made-up entry"]
    result = rag.answer("Who is the boys hostel warden?")
    assert (result.text, result.answered, result.sources) == ("Dr. Harsh Goud.", True, ["warden"])
    assert "### warden\nDr. Harsh Goud" in model.prompts[0]


def test_declined_answer_hides_tag_and_sources(model):
    model.replies = ["[NO_ANSWER] I don't have that information."]
    result = rag.answer("What is the wifi password?")
    assert (result.text, result.answered, result.sources) == (
        "I don't have that information.", False, [],
    )


def test_follow_up_is_searched_as_a_standalone_question(model):
    history = [
        {"role": "user", "content": "Who is the warden?"},
        {"role": "assistant", "content": "Dr. Harsh Goud."},
    ]
    model.replies = ["What is Dr. Harsh Goud's email?", "hgoud@iiitn.ac.in"]
    rag.answer("What is their email?", history)
    assert model.searches == ["What is Dr. Harsh Goud's email?"]
    assert "User: Who is the warden?" in model.prompts[1]


class FakeIndex:
    def __init__(self):
        self.store = {}

    def list(self, namespace):
        yield SimpleNamespace(vectors=[SimpleNamespace(id=key) for key in self.store])

    def upsert(self, vectors, namespace):
        self.store.update({v["id"]: v["metadata"] for v in vectors})

    def delete(self, ids, namespace):
        for key in ids:
            del self.store[key]


def test_indexing_twice_adds_nothing_and_removes_stale_entries(monkeypatch, tmp_path):
    monkeypatch.setattr(rag, "embed", lambda texts: [[0.0]] * len(texts))
    index, path = FakeIndex(), tmp_path / "kb.csv"
    path.write_text("Name,Details\nfees,100\nfees,100\ndean,A\n", encoding="utf-8")
    assert rag_input.sync(rag_input.load_documents(path), index) == (2, 0)
    assert rag_input.sync(rag_input.load_documents(path), index) == (0, 0)
    path.write_text("Name,Details\nfees,200\ndean,A\n", encoding="utf-8")
    assert rag_input.sync(rag_input.load_documents(path), index) == (1, 1)
    assert sorted(d["details"] for d in index.store.values()) == ["200", "A"]


def test_empty_file_never_wipes_the_index():
    with pytest.raises(ValueError):
        rag_input.sync({}, FakeIndex())
