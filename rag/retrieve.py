import os
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

@lru_cache(maxsize=1)
def embedding_model():
    load_dotenv()
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(os.getenv("EMB_MODEL", "ibm-granite/granite-embedding-107m-multilingual"),
                               local_files_only=os.getenv("HF_HUB_OFFLINE", "1") == "1")

def collection(directory=None):
    load_dotenv()
    import chromadb
    from chromadb.config import Settings
    path = Path(directory or os.getenv("CHROMA_DIR", "data/chroma"))
    if not path.is_absolute():
        path = ROOT / path
    client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
    return client.get_or_create_collection("cours", metadata={"hnsw:space": "cosine"}, embedding_function=None)

@dataclass
class Hit:
    source: str
    section: str
    tp: str
    text: str
    score: float

    def to_dict(self):
        return asdict(self)

class Retriever:
    def __init__(self, directory=None, model=None):
        self.model = model if model is not None else embedding_model()
        self.collection = collection(directory)

    def search(self, question, k=4, tp=None):
        if not self.collection.count():
            return []
        result = self.collection.query(query_embeddings=self.model.encode([question], normalize_embeddings=True).tolist(),
                n_results=min(k, self.collection.count()), where={"tp": tp} if tp else None,
                include=["documents", "metadatas", "distances"])
        return [Hit(meta["source"], meta["section"], meta["tp"], doc, 1-float(dist))
                for meta, doc, dist in zip(result["metadatas"][0], result["documents"][0], result["distances"][0])]
