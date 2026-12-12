import os
import time
from pydantic import ValidationError
from llm.client import LLMClient
from rag.prompts import messages
from rag.retrieve import Retriever
from rag.schemas import RagAnswer
from rag.structured import ask_structured

def abstention(message="Le cours ne semble pas traiter cette question."):
    return RagAnswer(reponse=message, citations=[], confiance=0, hors_corpus=True)

def verifier_citations(answer, hits):
    valid = [c for c in answer.citations if any(c.source == h.source and c.section == h.section
              and " ".join(c.extrait.split()) in " ".join(h.text.split()) for h in hits)]
    rejected = len(answer.citations)-len(valid)
    if rejected or (not valid and not answer.hors_corpus):
        return abstention("Je ne peux pas étayer de réponse à partir du cours."), rejected
    return answer, rejected

class RagPipeline:
    def __init__(self, retriever=None, client=None, seuil=None):
        self.retriever = retriever if retriever is not None else Retriever()
        self.client = client if client is not None else LLMClient()
        self.seuil = float(os.getenv("RAG_SEUIL", "0.60")) if seuil is None else seuil

    def ask(self, question, k=4, tp=None):
        start = time.perf_counter()
        hits = self.retriever.search(question, k=k, tp=tp)
        called, rejected, error = False, 0, None
        answer = abstention()
        if hits and hits[0].score >= self.seuil:
            called = True
            try:
                answer = ask_structured(self.client, messages(question, hits))
                answer, rejected = verifier_citations(answer, hits)
            except ValidationError:
                answer = abstention("Réponse non conforme après deux essais.")
                error = "validation_json"
        return {"answer": answer.model_dump(), "sources": [h.to_dict() for h in hits],
                "llm_appele": called, "citations_rejetees": rejected,
                "latence": time.perf_counter()-start, "erreur": error}
