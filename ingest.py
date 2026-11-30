"""Load docs/*.md and docs/*.txt into ChromaDB, one chunk per section.

Usage: python ingest.py
"""
from pathlib import Path
from typing import List

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from rag_config import COLLECTION, DB_DIR, DOCS_DIR, default_embeddings, require_api_key

# Split on markdown headers so every chunk knows its section
HEADER_SPLITTER = MarkdownHeaderTextSplitter(
    headers_to_split_on=[("#", "title"), ("##", "section"), ("###", "subsection")],
    strip_headers=False,
)
# Long sections are cut further, with some overlap
SIZE_SPLITTER = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)


def find_docs(docs_dir: Path = DOCS_DIR) -> List[Path]:
    return sorted(p for p in docs_dir.glob("**/*") if p.suffix.lower() in {".md", ".txt"})


def split_file(path: Path) -> List[Document]:
    """Turn one file into chunks with metadata: source file + section."""
    text = path.read_text(encoding="utf-8")
    print(f"  {path.name}: {len(text)} chars, {len(text.splitlines())} lines")
    if path.suffix.lower() == ".md":
        parts = HEADER_SPLITTER.split_text(text)
    else:
        parts = [Document(page_content=text, metadata={})]

    chunks = []
    for part in SIZE_SPLITTER.split_documents(parts):
        meta = part.metadata
        section = meta.get("subsection") or meta.get("section") or meta.get("title") or "(no heading)"
        chunks.append(Document(
            page_content=part.page_content,
            metadata={"source": path.name, "section": section},
        ))
    return chunks


def ingest(embeddings=None, docs_dir: Path = DOCS_DIR, db_dir: Path = DB_DIR) -> int:
    """Rebuild the vector store from scratch. Returns the number of chunks stored."""
    files = find_docs(docs_dir)
    if not files:
        print(f"No .md/.txt files in {docs_dir}. Add one first, e.g. docs/sop-e102.md")
        return 0

    print(f"Reading {len(files)} file(s):")
    chunks = [c for f in files for c in split_file(f)]

    if embeddings is None:
        require_api_key()
        embeddings = default_embeddings()

    store = Chroma(collection_name=COLLECTION, embedding_function=embeddings,
                   persist_directory=str(db_dir))
    store.reset_collection()  # re-running ingest does not create duplicates
    store.add_documents(chunks)
    print(f"Stored {len(chunks)} chunks in {db_dir}/ (collection '{COLLECTION}')")
    return len(chunks)


if __name__ == "__main__":
    ingest()
