"""Prérequis locaux : aucun téléchargement automatique."""
import importlib.util
import shutil
import sys
from pathlib import Path

from llm.client import LLMClient, LLMConfig


def main():
    results = []
    def check(label, fn):
        try:
            detail = fn()
            if detail is False:
                raise RuntimeError("prérequis absent")
            print(f"OK {label}: {detail}")
            results.append(True)
        except Exception as exc:
            print(f"ECHEC {label}: {type(exc).__name__}: {exc}")
            results.append(False)
    check("P1 Python", lambda: sys.version_info >= (3, 11))
    def packages():
        missing = [m for m in ['openai','dotenv','pydantic','sentence_transformers','chromadb','httpx'] if importlib.util.find_spec(m) is None]
        if missing:
            raise RuntimeError('Installer requirements-rag.txt : ' + ', '.join(missing))
        return True
    check("P2 bibliothèques", packages)
    def models():
        import httpx
        response = httpx.get(LLMConfig.from_env().base_url+'/models', timeout=5, trust_env=False)
        response.raise_for_status()
        return response.json()
    check("P3 Ollama", models)
    check("P4 modèle LLM", lambda: any(m['id'].split(':')[0] == LLMConfig.from_env().model.split(':')[0] for m in models()['data']))
    check("P5 génération JSON", lambda: bool(LLMClient().chat([{'role':'user','content':'Réponds en JSON : {"ok":true}'}], json_mode=True)['text']))
    def embedding():
        from rag.retrieve import embedding_model
        return embedding_model().encode(['test']).shape[1]
    check("P6 embedding en cache", embedding)
    check("P7 disque", lambda: shutil.disk_usage(Path.cwd()).free > 1024**3)
    print(f"Résultat : {sum(results)}/7 vérifications réussies")
    return 0 if all(results) else 1

if __name__ == '__main__':
    raise SystemExit(main())
