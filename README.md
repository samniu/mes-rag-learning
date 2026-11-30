# mes-rag-learning

A small RAG assistant for factory documents: SOPs, equipment manuals, fault-code tables.
Ask a question, get an answer grounded in the documents, with a citation
(file name + section).

RAG = Retrieval-Augmented Generation: first find the relevant parts of your
documents, then let the model answer using only those parts.

**Tech:** Python 3.11, LangChain, ChromaDB, OpenAI embeddings / chat

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # then put your OpenAI key in .env
python ingest.py
python ask.py "How do I handle alarm E-102?"
```

Example output (wording varies):

```
1. Stop the machine and tag it "Under maintenance".
2. Check cooling water inlet temperature is 20-25 °C ...
3. Set point is 80 °C; if deviation is more than 5 °C, notify maintenance ...

Sources:
  - sop-e102.md § 2. Immediate action: stop the machine
  - sop-e102.md § 3. Check the cooling water
  - sop-e102.md § 4. Check the temperature controller
```

Questions can be in Chinese too: `python ask.py "注塑机 E-102 报警怎么处理？"`

## Where the API key goes

Put `OPENAI_API_KEY` in `.env` (copied from `.env.example`). `.env` is in
`.gitignore` and must never be committed.

## How it works

```
docs/*.md  --ingest.py-->  split by heading  -->  OpenAI embeddings  -->  ChromaDB (chroma_db/)
question   --ask.py----->  top 3 similar chunks  -->  chat model (answer only from them)  -->  answer + sources
```

- `ingest.py` rebuilds the store each run, so re-running does not create duplicates.
- Each chunk keeps `source` (file name) and `section` (markdown heading) for citations.
- If the documents do not contain the answer, the model is told to say so.

## Files

| File | Purpose |
|---|---|
| `ingest.py` | Read `docs/`, split by section, store in ChromaDB |
| `ask.py` | Retrieve chunks, ask the model, print answer + sources |
| `rag_config.py` | Paths, model names, loads `.env` |
| `docs/sop-e102.md` | Sample SOP: injection molding machine alarm E-102 |
| `tests/test_pipeline.py` | Offline test with fake embeddings (no key needed): `pytest -q` |

## Roadmap

1. ✅ Runnable skeleton
2. ✅ Ingest into ChromaDB, ask with citations
3. Add 2-3 more documents (fault-code table, maintenance manual), compare answers
4. Polish: small web UI, evaluation questions, pinned repo
