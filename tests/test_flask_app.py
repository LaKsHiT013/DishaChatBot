import io
import sys
from importlib import util

import pytest

from conftest import ROOT

# Both apps are called app.py, so load this one by path.
spec = util.spec_from_file_location("flask_app", ROOT / "TrialChatbotVoice" / "app.py")
flask_app = util.module_from_spec(spec)
sys.modules["flask_app"] = flask_app
spec.loader.exec_module(flask_app)


@pytest.fixture
def client():
    return flask_app.app.test_client()


def test_message_reaches_rag(client, monkeypatch):
    seen = {}

    def answer(question, history):
        seen.update(question=question, history=history)
        return flask_app.rag.Answer("Hi", True, ["about us"])

    monkeypatch.setattr(flask_app.rag, "answer", answer)
    history = [{"role": "user", "content": "a"}]
    response = client.post("/process-message", json={"message": " hello ", "history": history})
    assert response.json == {"response": "Hi", "sources": ["about us"]}
    assert seen == {"question": "hello", "history": history}


@pytest.mark.parametrize(
    "body",
    [
        {}, [], {"message": "  "}, {"message": 5}, {"message": "x" * 2001},
        {"message": "x", "history": "no"},
        {"message": "x", "history": [{"role": "system", "content": "x"}]},
    ],
)
def test_bad_messages_are_rejected(client, body):
    assert client.post("/process-message", json=body).status_code == 400


def test_failure_does_not_leak_details(client, monkeypatch):
    def fail(*args):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(flask_app.rag, "answer", fail)
    response = client.post("/process-message", json={"message": "x"})
    assert response.status_code == 502
    assert "secret" not in response.text


def test_transcribe(client, monkeypatch):
    monkeypatch.setattr(flask_app, "transcribe", lambda audio: audio.decode())
    data = {"audio": (io.BytesIO(b"namaste"), "a.webm")}
    assert client.post("/transcribe", data=data).json == {"text": "namaste"}
    assert client.post("/transcribe").status_code == 400


def test_page_and_assets_load(client):
    assert b"messageInput" in client.get("/").data
    assert client.get("/static/script.js").status_code == 200
