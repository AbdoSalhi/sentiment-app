from fastapi import APIRouter, HTTPException, Request
from rag.schemas import AskRequest

router = APIRouter(prefix="/v1/rag", tags=["RAG local"])

def pipeline(request):
    value = getattr(request.app.state, "rag", None)
    if value is None:
        raise HTTPException(503, "RAG indisponible : installer requirements-rag.txt, préparer le modèle et ingérer le corpus")
    return value

@router.get("/stats")
def stats(request: Request):
    rag = pipeline(request)
    cfg = rag.client.config
    return {"collection": "cours", "chunks": rag.retriever.collection.count(),
            "modele_llm": cfg.model, "local": cfg.local, "seuil": rag.seuil}

@router.post("/ask")
def ask(payload: AskRequest, request: Request):
    try:
        return pipeline(request).ask(payload.question, payload.k, payload.tp)
    except HTTPException:
        raise
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("RAG indisponible (%s)", type(exc).__name__)
        raise HTTPException(503, "Génération locale indisponible : vérifier Ollama et le modèle") from None
