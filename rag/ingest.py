import argparse
import hashlib
import os
import re
from pathlib import Path

from rag.chunking import chunk_document
from rag.retrieve import ROOT, Retriever


def ingest(corpus=None, directory=None, vider=False, mots_max=None, model=None):
    retriever = Retriever(directory, model)
    store = retriever.collection
    corpus = Path(corpus or ROOT / "data/corpus")
    paths = sorted(corpus.glob("*.md"))
    if not paths:
        raise ValueError(f"Corpus vide : {corpus}")
    rows, truncated = [], 0
    for path in paths:
        chunks = chunk_document(path.read_text(encoding="utf-8-sig"), mots_max,
                                nettoyer=os.getenv("RAG_NETTOYER", "1") != "0")
        match = re.search(r"TP\d+", path.name, re.I)
        tp = match.group().upper() if match else "AUTRE"
        count = 0
        for i, chunk in enumerate(chunks):
            if hasattr(retriever.model, "tokenizer"):
                n = len(retriever.model.tokenizer.encode(chunk.text, truncation=False))
                count += int(n > retriever.model.max_seq_length)
            ident = hashlib.sha256(f"{path.name}:{i}:{chunk.text}".encode()).hexdigest()
            rows.append((ident, chunk.text, {"source": path.name, "section": chunk.section, "tp": tp}))
        truncated += count
        print(f"{len(chunks)} chunks dont {count} tronqués : {path.name}")
    vectors = retriever.model.encode([row[1] for row in rows], normalize_embeddings=True).tolist()
    old_ids = store.get(include=[])["ids"]
    if vider and old_ids:
        store.delete(ids=old_ids)
    store.upsert(ids=[r[0] for r in rows], documents=[r[1] for r in rows], metadatas=[r[2] for r in rows], embeddings=vectors)
    stale = sorted(set(old_ids) - {r[0] for r in rows})
    if stale and not vider:
        store.delete(ids=stale)
    print(f"total dans l'index : {store.count()}")
    return {"chunks": store.count(), "tronques": truncated}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--vider", action="store_true")
    parser.add_argument("--mots-max", type=int, default=None)
    args = parser.parse_args()
    ingest(vider=args.vider, mots_max=args.mots_max)
