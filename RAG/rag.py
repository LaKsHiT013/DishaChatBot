"""Disha's question answering: embed, retrieve from Pinecone, answer with Gemini."""

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pinecone import Pinecone

HERE = Path(__file__).resolve().parent
load_dotenv(HERE.parent / ".env")

CHAT_MODEL = os.getenv("DISHA_CHAT_MODEL", "gemini-3.8-flash")
EMBEDDING_MODEL = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
# A new index: vectors from the old embedding model can't be mixed with these.
INDEX_NAME = os.getenv("PINECONE_INDEX", "iiitn-disha-v2")
NAMESPACE = "knowledge-base"
TOP_K = 5
HISTORY_MESSAGES = 6
NO_ANSWER_TAG = "[NO_ANSWER]"
SOURCES_TAG = "[SOURCES]"
SYSTEM_PROMPT = (HERE / "system_prompt.txt").read_text(encoding="utf-8")


@dataclass
class Answer:
    text: str
    answered: bool
    sources: list[str] = field(default_factory=list)  # entries the answer used
    retrieved: list[str] = field(default_factory=list)  # entries the search found


def require_key(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not set. Copy .env.example to .env and fill it in.")
    return value


@lru_cache(maxsize=1)
def gemini():
    return genai.Client(
        api_key=require_key("GOOGLE_API_KEY"),
        http_options=types.HttpOptions(
            timeout=60_000, retry_options=types.HttpRetryOptions(attempts=5)
        ),
    )


@lru_cache(maxsize=1)
def pinecone_client():
    return Pinecone(api_key=require_key("PINECONE_API_KEY"))


@lru_cache(maxsize=1)
def pinecone_index():
    if not pinecone_client().has_index(INDEX_NAME):
        raise RuntimeError(f"Pinecone index '{INDEX_NAME}' not found. Run: python RAG/rag_input.py")
    return pinecone_client().index(INDEX_NAME)


def embed(texts):
    """Return one vector per text."""
    response = gemini().models.embed_content(
        model=EMBEDDING_MODEL,
        # This model merges a plain list of strings into a single vector, so
        # each text has to be its own Content.
        contents=[types.Content(parts=[types.Part(text=text)]) for text in texts],
        config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION),
    )
    vectors = [embedding.values for embedding in response.embeddings]
    if len(vectors) != len(texts):
        raise RuntimeError(f"Expected {len(texts)} embeddings, got {len(vectors)}")
    return vectors


def generate(prompt, system=None):
    response = gemini().models.generate_content(
        model=CHAT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            thinking_config=types.ThinkingConfig(thinking_level="low"),
        ),
    )
    text = (response.text or "").strip()
    if not text:
        raise RuntimeError("Gemini returned an empty response")
    return text


def retrieve(question, top_k=TOP_K):
    """Return the closest knowledge base entries as {name, details, score}."""
    [vector] = embed([f"task: question answering | query: {question}"])
    matches = pinecone_index().query(
        vector=vector, top_k=top_k, namespace=NAMESPACE, include_metadata=True
    ).matches
    return [
        {"name": m.metadata["name"], "details": m.metadata["details"], "score": m.score}
        for m in matches
    ]


def format_history(history):
    speaker = {"user": "User", "assistant": "Disha"}
    return "\n".join(f"{speaker[m['role']]}: {m['content']}" for m in history)


def standalone_question(question, history):
    """Rewrite a follow-up ("what is their email?") so it can be searched on its own."""
    if not history:
        return question
    return generate(
        "Rewrite the last question so that it makes sense without the conversation. "
        "Keep its language. If it already does, repeat it unchanged. "
        "Return only the question.\n\n"
        f"Conversation:\n{format_history(history)}\n\nLast question: {question}"
    )


def answer(question, history=()):
    """Answer a question. history is a list of {"role": "user"|"assistant", "content": str}."""
    history = list(history)[-HISTORY_MESSAGES:]
    documents = retrieve(standalone_question(question, history))
    context = "\n\n".join(f"### {d['name']}\n{d['details']}" for d in documents)
    text = generate(
        f"CONTEXT\n{context}\n\n"
        f"CONVERSATION SO FAR\n{format_history(history) or '(none)'}\n\n"
        f"QUESTION\n{question}",
        system=SYSTEM_PROMPT,
    )
    answered = NO_ANSWER_TAG not in text
    text, _, cited = text.replace(NO_ANSWER_TAG, "").partition(SOURCES_TAG)
    cited = {name.strip() for name in cited.split("|")}
    return Answer(
        text=text.strip(),
        answered=answered,
        # Only names that were really retrieved, so a made-up source never shows.
        sources=[d["name"] for d in documents if answered and d["name"] in cited],
        retrieved=[d["name"] for d in documents],
    )
