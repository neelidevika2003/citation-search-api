# Citation Search API

![Find the paragraph behind a search result. SOURCE   returns#p2@c3e9e9854b6e](assets/preview.png)

Index a handbook through an HTTP endpoint, then retrieve ranked paragraphs with the exact text and a content fingerprint. The service uses SQLite FTS5 with English stemming and BM25. It runs entirely on your machine.

## Try the example

```bash
python -m pip install -r requirements.txt
python demo.py
python -m uvicorn app:app
```

Open [the interactive API](http://127.0.0.1:8000/docs) to add your own document. Use `PUT /documents/returns` with a JSON object containing `title` and `body`. Separate paragraphs with a blank line. Then call `GET /search?q=refund`.

## What to inspect

[The index and search handlers](app.py) replace a document's paragraphs in one transaction. A citation combines the document ID, paragraph number and a digest of its text. Identical re-indexing preserves the citation. Editing a passage changes the digest. The store retains the latest version only.

The result above comes from [the runnable demo](demo.py). It is a lexical retrieval baseline for a RAG system. It returns evidence only and makes no model calls. Use it locally with sample text.

## Run the tests

Use Python 3.12 from this directory.

```bash
python -m unittest discover -v
```
