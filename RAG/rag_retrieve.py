"""Show what the retriever finds for a question: python RAG/rag_retrieve.py "HoD of CSE" """

import argparse

import rag

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Show what the retriever finds for a question")
    parser.add_argument("question")
    parser.add_argument("-k", type=int, default=rag.TOP_K, help="number of entries to show")
    args = parser.parse_args()
    for i, document in enumerate(rag.retrieve(args.question, args.k), 1):
        print(f"{i}. {document['name']} (score {document['score']:.3f})")
        print(document["details"][:500])
        print("-" * 50)
