"""Ask a question; answer only from the ingested documents, with sources.

Usage: python ask.py "How do I handle alarm E-102?"
"""
import sys
from pathlib import Path
from typing import List, Tuple

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

from rag_config import (COLLECTION, DB_DIR, TOP_K, default_embeddings, default_llm,
                        require_api_key)

PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are a factory floor assistant. Answer ONLY from the context below. "
     "If the context does not contain the answer, say you could not find it in the documents. "
     "Keep steps and numbers exactly as written. Answer in the same language as the question.\n\n"
     "Context:\n{context}"),
    ("human", "{question}"),
])


def format_context(docs: List[Document]) -> str:
    return "\n\n".join(
        f"[{i}] ({d.metadata['source']} / {d.metadata['section']})\n{d.page_content}"
        for i, d in enumerate(docs, 1)
    )


def sources(docs: List[Document]) -> List[str]:
    """Unique 'file § section' list, in retrieval order."""
    seen = []
    for d in docs:
        label = f"{d.metadata['source']} § {d.metadata['section']}"
        if label not in seen:
            seen.append(label)
    return seen


def ask(question: str, embeddings=None, llm=None, db_dir: Path = DB_DIR) -> Tuple[str, List[str]]:
    if not Path(db_dir).exists():
        raise SystemExit("No vector store yet. Run: python ingest.py")
    if embeddings is None or llm is None:
        require_api_key()
    embeddings = embeddings or default_embeddings()
    llm = llm or default_llm()

    store = Chroma(collection_name=COLLECTION, embedding_function=embeddings,
                   persist_directory=str(db_dir))
    docs = store.similarity_search(question, k=TOP_K)
    if not docs:
        return "No documents found. Run: python ingest.py", []

    answer = (PROMPT | llm).invoke({"context": format_context(docs), "question": question})
    return answer.content, sources(docs)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python ask.py "your question"')
    text, refs = ask(" ".join(sys.argv[1:]))
    print(text)
    print("\nSources:")
    for r in refs:
        print(f"  - {r}")
