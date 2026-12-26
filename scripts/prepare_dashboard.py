"""Download the kit embedding model once, then seed its course corpus."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ["HF_HUB_OFFLINE"] = "0"
os.environ.setdefault("CHROMA_DIR", "data/chroma-dashboard")
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")


def main() -> None:
    from kit_tp7.rag.index import modele_embedding
    from kit_tp7.rag.ingest import ingerer

    print("Preparing the TP7 embedding model...", flush=True)
    modele_embedding()
    print("Indexing the supplied course documents...", flush=True)
    count = ingerer()
    print(f"Dashboard ready: {count} indexed course passages.", flush=True)


if __name__ == "__main__":
    main()
