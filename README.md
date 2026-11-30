# mes-rag-learning

**English** | [中文](README.zh-CN.md)

A small RAG assistant for factory documents (SOPs, equipment manuals, fault-code
tables). Ask a question, get an answer based only on the documents, with the
source file and section.
Python 3.11 · LangChain · ChromaDB · OpenAI.

This README is a build log: what I built, step by step, and why.

> **How this was built.** I wrote this project with an AI pair programmer
> (Claude). The AI drafted most of the code; I set the goals, ran it, and wrote
> these notes to understand every part.

---

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env — then put your OpenAI key in .env
python ingest.py
python ask.py "How do I handle alarm E-102?"
```

Expected (wording varies):

```
1. Stop the machine and tag it "Under maintenance".
2. Check the cooling water inlet temperature is 20-25 °C ...
3. Set point is 80 °C; if the deviation is more than 5 °C, notify maintenance ...

Sources:
  - sop-e102.md § 2. Immediate action: stop the machine
  - sop-e102.md § 3. Check the cooling water
  - sop-e102.md § 4. Check the temperature controller
```

Chinese questions work too: `python ask.py "注塑机 E-102 报警怎么处理？"`

---

## The problem

On a factory floor, the answer to "machine E-102 shows an alarm, what do I do?"
is in an SOP somewhere. A general chatbot will happily answer, but it may
**make up** temperatures or steps. In a regulated factory a wrong number is
worse than no answer.

So the rule for this project: **answer only from our documents, and always say
where the answer came from.** That is what RAG does.

## What RAG is, in plain words

RAG = Retrieval-Augmented Generation.

1. **Retrieval**: find the few paragraphs in our documents that are most
   related to the question.
2. **Generation**: give only those paragraphs to the language model and tell it
   "answer from this, nothing else".

Like an open-book exam: the model is not allowed to answer from memory, only
from the pages we hand it.

---

## Step 1: A sample document

`docs/sop-e102.md` is a short SOP for "alarm E-102: mold temperature too high",
in six sections: what the alarm means, stop the machine, check cooling water
(20-25 °C), check the temperature controller (80 °C set point, notify
maintenance if off by more than 5 °C), reset and run 3 dry cycles, and record.

The document uses `##` headings on purpose. Those headings become the
citations later.

## Step 2: Split the document into chunks (`ingest.py`)

Models work better with small, focused pieces than with a whole manual.
I split in two passes:

1. **By heading** (`MarkdownHeaderTextSplitter`): every `##` section becomes
   one chunk, and the chunk remembers its heading.
2. **By size** (`RecursiveCharacterTextSplitter`, 800 characters, 100 overlap):
   only if a section is long. The overlap stops a sentence being cut in half
   between two chunks.

Every chunk is stored with two labels: `source` (file name) and `section`
(heading). The SOP becomes 7 chunks (title + 6 sections).

## Step 3: Turn text into numbers (embeddings)

To find "related" paragraphs, the computer needs to compare meaning, not exact
words. An **embedding** turns a piece of text into a long list of numbers, so
that texts with similar meaning get similar numbers. "Mold too hot" and "mold
temperature too high" land close together even though the words differ.

I use OpenAI's `text-embedding-3-small` model for this.

## Step 4: Store them in a vector database (ChromaDB)

**ChromaDB** stores each chunk with its numbers and labels, in a local folder
`chroma_db/`. Given a question, it quickly returns the closest chunks.

`ingest.py` clears the collection before adding, so running it twice does not
create duplicates. Without that, every re-run would add a second copy of each
chunk, and the same section would show up twice in the sources.

## Step 5: Ask a question (`ask.py`)

1. Turn the question into numbers with the same embedding model.
2. Ask ChromaDB for the 3 closest chunks (`RAG_TOP_K`, default 3).
3. Build a prompt: the 3 chunks, each tagged with file and section, plus strict
   instructions:
   - answer **only** from this context
   - if the answer is not there, say so
   - keep steps and numbers exactly as written
   - reply in the language of the question
4. Send it to the chat model (`gpt-4o-mini` by default) with temperature 0
   (no creativity).
5. Print the answer, then the list of sources.

Asking about something not in the documents (for example "alarm E-305") should
give "not found in the documents" rather than an invented answer.

## Step 6: Keep the key out of Git

The OpenAI key lives in `.env`, which is listed in `.gitignore`.
`.env.example` shows the format with a fake key. `rag_config.py` loads it, and
stops with a clear message if it is missing.

## Step 7: Tests that need no key (`tests/test_pipeline.py`)

Calling OpenAI in tests costs money and needs a network, so the tests swap in
a **fake embedding model** and a **fake chat model** from LangChain. They check:

- the SOP splits into chunks that keep the right file name and section
- ingesting twice gives the same number of chunks (no duplicates)
- asking returns the (fake) answer plus sources that point to `sop-e102.md`

Run `pytest -q` → `2 passed`, no key needed.

---

## Project layout

```
ingest.py        read docs/, split by section, store in ChromaDB
ask.py           retrieve, ask the model, print answer + sources
rag_config.py    paths, model names, loads .env
docs/sop-e102.md sample SOP
tests/           offline tests
.env.example     key template (copy to .env)
```

Settings you can change in `.env`: `OPENAI_EMBED_MODEL`, `OPENAI_CHAT_MODEL`,
`RAG_TOP_K`.

## Limits (honest list)

- Needs an OpenAI API key; usage is billed by OpenAI.
- Only one sample document so far, so retrieval quality is not really tested yet.
- The tests use fake models; real answer quality is checked by hand.
- Command line only, no web page yet.

## Roadmap

1. ✅ Runnable skeleton
2. ✅ Ingest into ChromaDB, ask with citations, offline tests
3. Add a fault-code table and a maintenance manual; a fixed set of test questions
4. Small web page for asking questions; polish
