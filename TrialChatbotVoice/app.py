"""Flask chat widget: python TrialChatbotVoice/app.py"""

import sys
from pathlib import Path

from flask import Flask, jsonify, render_template, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "RAG"))

import rag
from transcribe import transcribe

MAX_MESSAGE_LENGTH = 2000

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


def valid_message(message):
    return (
        isinstance(message, dict)
        and message.get("role") in ("user", "assistant")
        and isinstance(message.get("content"), str)
    )


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/process-message")
def process_message():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Expected a JSON object"), 400
    message, history = data.get("message"), data.get("history", [])
    if not isinstance(message, str) or not message.strip():
        return jsonify(error="Message is empty"), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify(error="Message is too long"), 400
    if not isinstance(history, list) or not all(map(valid_message, history)):
        return jsonify(error="Invalid history"), 400
    try:
        result = rag.answer(message.strip(), history)
    except Exception:
        app.logger.exception("Could not answer")
        return jsonify(error="Something went wrong. Please try again."), 502
    return jsonify(response=result.text, sources=result.sources)


@app.post("/transcribe")
def transcribe_audio():
    if "audio" not in request.files:
        return jsonify(error="No audio file provided"), 400
    try:
        text = transcribe(request.files["audio"].read())
    except Exception:
        app.logger.exception("Could not transcribe")
        return jsonify(error="Could not read that recording"), 400
    return jsonify(text=text)


if __name__ == "__main__":
    app.run(port=5001)  # macOS uses port 5000 for AirPlay
