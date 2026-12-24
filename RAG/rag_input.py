"""Load iiitn.csv into Pinecone. Safe to run again: it updates, it never duplicates."""

import argparse
import csv
import hashlib
from pathlib import Path

from pinecone import ServerlessSpec

import rag

CSV_PATH = Path(__file__).resolve().parent / "iiitn.csv"
BATCH_SIZE = 50


def load_documents(path):
    """Return {id: (name, details)}. Identical rows share an id, so they collapse into one."""
    documents = {}
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            name, details = row["Name"].strip(), row["Details"].strip()
            if name and details:
                key = hashlib.sha256(f"{name}\n{details}".encode()).hexdigest()[:32]
                documents[key] = (name, details)
    return documents


def open_index():
    client = rag.pinecone_client()
    if not client.has_index(rag.INDEX_NAME):
        client.create_index(
            name=rag.INDEX_NAME,
            dimension=rag.EMBEDDING_DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    return client.index(rag.INDEX_NAME)


def sync(documents, index):
    """Make the index hold exactly these documents. Returns (added, removed)."""
    if not documents:
        raise ValueError("No documents to index")
    existing = {item.id for page in index.list(namespace=rag.NAMESPACE) for item in page.vectors}
    new = [key for key in documents if key not in existing]
    for start in range(0, len(new), BATCH_SIZE):
        keys = new[start : start + BATCH_SIZE]
        vectors = rag.embed(
            [f"title: {documents[k][0]} | text: {documents[k][1]}" for k in keys]
        )
        index.upsert(
            vectors=[
                {
                    "id": key,
                    "values": vector,
                    "metadata": {"name": documents[key][0], "details": documents[key][1]},
                }
                for key, vector in zip(keys, vectors)
            ],
            namespace=rag.NAMESPACE,
        )
        print(f"Indexed {start + len(keys)}/{len(new)}")
    stale = sorted(existing - documents.keys())
    for start in range(0, len(stale), 1000):
        index.delete(ids=stale[start : start + 1000], namespace=rag.NAMESPACE)
    return len(new), len(stale)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", nargs="?", default=CSV_PATH, type=Path)
    documents = load_documents(parser.parse_args().csv)
    added, removed = sync(documents, open_index())
    print(f"'{rag.INDEX_NAME}': {len(documents)} entries ({added} added, {removed} removed)")
