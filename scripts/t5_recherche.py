import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.retrieve import Retriever

if len(sys.argv) < 2:
    raise SystemExit('Usage : python scripts/t5_recherche.py "question" [TP7]')
for h in Retriever().search(sys.argv[1], k=4, tp=sys.argv[2] if len(sys.argv)>2 else None):
    print(f"{h.score:.2f}  {h.tp:6s} {h.source} § {h.section}")
