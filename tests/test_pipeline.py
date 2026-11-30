"""Offline test: no OpenAI key needed. Uses fake embeddings and a fake chat model."""
import sys
from pathlib import Path

from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ask  # noqa: E402
import ingest  # noqa: E402


def test_split_keeps_file_and_section():
    chunks = ingest.split_file(ingest.DOCS_DIR / "sop-e102.md")
    sections = {c.metadata["section"] for c in chunks}
    assert all(c.metadata["source"] == "sop-e102.md" for c in chunks)
    assert "3. Check the cooling water" in sections


def test_ingest_then_ask_returns_sources(tmp_path):
    emb = DeterministicFakeEmbedding(size=64)
    n = ingest.ingest(embeddings=emb, db_dir=tmp_path)
    assert n >= 6
    assert ingest.ingest(embeddings=emb, db_dir=tmp_path) == n  # re-run: no duplicates

    llm = FakeListChatModel(responses=["Stop the machine, then check cooling water."])
    answer, refs = ask.ask("E-102 alarm?", embeddings=emb, llm=llm, db_dir=tmp_path)
    assert answer.startswith("Stop the machine")
    assert refs and all(r.startswith("sop-e102.md § ") for r in refs)
