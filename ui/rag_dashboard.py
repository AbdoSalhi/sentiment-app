"""Local document dashboard backed by the supplied TP7 student kit."""
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from rag.library import DocumentLibrary

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
os.environ.setdefault("CHROMA_DIR", "data/chroma-dashboard")
COURSE = ROOT / "data/corpus/tp7_kit"

st.set_page_config(page_title="Bibliothèque RAG", page_icon="📚", layout="wide")
st.markdown("""<style>
.block-container {max-width:1200px;padding-top:2rem;}
[data-testid="stMetric"] {border:1px solid #dfe5ee;border-radius:12px;padding:16px;}
[data-testid="stSidebar"] {border-right:1px solid #dfe5ee;}
</style>""", unsafe_allow_html=True)


@st.cache_resource
def library() -> DocumentLibrary:
    return DocumentLibrary(ROOT / "data/rag_documents", {p.name for p in COURSE.glob("*.md")})


@st.cache_data(ttl=15)
def local_models() -> list[str]:
    response = httpx.get("http://127.0.0.1:11434/api/tags", timeout=5, trust_env=False)
    response.raise_for_status()
    return sorted(m["name"] for m in response.json()["models"]
                  if m.get("size", 0) > 0 and ":cloud" not in m["name"])


@st.cache_resource
def backend(model: str):
    from kit_tp7.llm.client import LLMClient, LLMConfig
    from kit_tp7.rag.generate import RagPipeline
    from kit_tp7.rag.index import encoder
    from kit_tp7.rag.ingest import ingerer
    from kit_tp7.rag.retrieve import Retriever

    retriever = Retriever()
    if retriever.col.count() == 0:
        ingerer(col=retriever.col, verbeux=False)
    config = LLMConfig(base_url="http://127.0.0.1:11434/v1", api_key="ollama", model=model)
    return RagPipeline(retriever=retriever, client=LLMClient(config)), encoder


def render_answer(result: dict) -> None:
    answer = result["answer"]
    st.write(answer["reponse"])
    if answer["hors_corpus"]:
        st.info("Les documents retrouvés ne suffisent pas à étayer une réponse.")
    if answer["citations"]:
        st.caption("Sources citées")
        for citation in answer["citations"]:
            with st.expander(f"{citation['source']} · {citation['section']}"):
                st.write(citation["extrait"])
    st.caption(f"{result['latence_s']:.1f} s · {len(result['sources'])} passages retrouvés")


st.title("Bibliothèque documentaire")
st.caption("Ajoutez vos documents, puis interrogez-les avec l'assistant RAG du TP7.")
with st.sidebar:
    st.subheader("Assistant local")
    try:
        models = local_models()
    except (httpx.HTTPError, ValueError, KeyError):
        models = []
    preferred = os.getenv("LLM_MODEL", "qwen2.5:3b")
    if preferred not in models:
        preferred = "qwen2.5-coder:3b" if "qwen2.5-coder:3b" in models else (models[0] if models else "")
    selected_model = st.selectbox("Modèle Ollama", models or ["Aucun modèle local disponible"],
                                 index=models.index(preferred) if models else 0, disabled=not models)
    st.caption("Documents conservés sur ce poste. Réponses produites par Ollama en local.")
    with st.expander("Réglages de recherche"):
        count = st.slider("Passages à rechercher", 1, 10, 4)
        threshold = st.slider("Seuil de pertinence", 0.0, 1.0, 0.6, 0.05)
    if st.button("Actualiser la connexion", use_container_width=True):
        local_models.clear()
        backend.clear()
        st.rerun()

pipeline, encode = None, None
if models:
    try:
        with st.spinner("Chargement de l'index documentaire…"):
            pipeline, encode = backend(selected_model)
    except Exception:
        logging.getLogger(__name__).exception("Dashboard RAG initialization failed")
        st.error("L'index documentaire n'est pas disponible. Vérifiez les dépendances et le modèle d'embedding.")
        with st.expander("Installation du tableau de bord"):
            st.code("python -m pip install -r requirements-dashboard.txt\n"
                    "python scripts/prepare_dashboard.py", language="powershell")
else:
    st.warning("Démarrez Ollama et installez un modèle local pour activer les réponses et l'indexation.")

store = pipeline.retriever.col if pipeline is not None else None
documents = library().documents()
indexed = sum(doc["indexed_sha256"] == doc["sha256"] for doc in documents)
columns = st.columns(3)
columns[0].metric("Vos documents", len(documents))
columns[1].metric("Documents indexés", indexed)
columns[2].metric("Passages dans l'index", store.count() if store is not None else "—")
document_tab, chat_tab = st.tabs(["Documents", "Assistant"])

with document_tab:
    st.subheader("Ajouter des documents")
    with st.form("upload-documents", clear_on_submit=True):
        uploads = st.file_uploader("PDF, Markdown ou texte UTF-8", type=["pdf", "md", "txt"],
                                   accept_multiple_files=True,
                                   help="10 Mo et 200 pages maximum par fichier. Les PDF doivent contenir du texte.")
        replace = st.checkbox("Remplacer les documents qui portent déjà le même nom")
        submitted = st.form_submit_button("Ajouter et indexer" if store is not None else "Enregistrer les documents",
                                          type="primary")
    if submitted:
        notices = []
        for upload in uploads or []:
            try:
                document = library().add(upload.name, upload.getvalue(), replace=replace)
                if store is not None and encode is not None:
                    with st.spinner(f"Indexation de {upload.name}…"):
                        chunks = library().index(document["id"], store, encode)
                    notices.append(("success", f"{upload.name} : {chunks} passages indexés."))
                else:
                    notices.append(("warning", f"{upload.name} enregistré ; indexation en attente."))
            except Exception as exc:
                message = str(exc) if isinstance(exc, ValueError) else "Indexation interrompue. Le fichier reste disponible pour réessayer."
                notices.append(("error", f"{upload.name} : {message}"))
        if not uploads:
            notices.append(("warning", "Choisissez au moins un document."))
        st.session_state["upload_notices"] = notices
        st.rerun()
    for kind, message in st.session_state.pop("upload_notices", []):
        getattr(st, kind)(message)

    st.subheader("Vos documents")
    if not documents:
        st.info("Votre bibliothèque est vide. Ajoutez un premier document ci-dessus.")
    else:
        rows = [{"Document": d["name"], "Taille (Ko)": round(d["bytes"] / 1024, 1),
                 "Passages": d["chunks"],
                 "État": "Indexé" if d["indexed_sha256"] == d["sha256"] else "À indexer"}
                for d in documents]
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        selected_id = st.selectbox("Gérer un document", [d["id"] for d in documents],
                                   format_func=lambda ident: next(d["name"] for d in documents if d["id"] == ident))
        chosen = library().get(selected_id)
        download_col, index_col = st.columns(2)
        download_col.download_button("Télécharger l'original", library().original(selected_id),
                                     file_name=chosen["name"], use_container_width=True)
        if index_col.button("Réindexer ce document", disabled=store is None, use_container_width=True):
            try:
                with st.spinner("Mise à jour de l'index…"):
                    library().index(selected_id, store, encode)
                st.rerun()
            except Exception:
                st.error("Réindexation impossible. Vérifiez l'index et réessayez.")
        with st.expander("Aperçu du texte"):
            st.text(chosen["text"][:8000])
        with st.expander("Supprimer ce document"):
            confirm = st.checkbox(f"Supprimer {chosen['name']} et ses passages", key=f"delete-{selected_id}")
            if st.button("Confirmer la suppression", disabled=not confirm):
                try:
                    library().delete(selected_id, store)
                    st.session_state.pop("rag_chat", None)
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    with st.expander("Corpus du cours · kit TP7"):
        st.write("\n".join(f"• {p.name}" for p in sorted(COURSE.glob("*.md"))))
        if st.button("Réindexer le corpus du cours", disabled=store is None):
            from kit_tp7.rag.ingest import ingerer

            with st.spinner("Indexation du corpus du cours…"):
                ingerer(col=store, verbeux=False)
            st.rerun()

with chat_tab:
    st.subheader("Poser une question à vos documents")
    st.caption("L'assistant recherche dans le corpus du cours et dans les documents que vous avez indexés.")
    if st.button("Nouvelle conversation"):
        st.session_state["rag_chat"] = []
    history = st.session_state.setdefault("rag_chat", [])
    for turn in history:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            render_answer(turn["result"])
    question = st.chat_input("Ex. : Comment démarrer les services Docker ?", disabled=pipeline is None,
                             max_chars=1000)
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Recherche des passages et rédaction de la réponse…"):
                    from kit_tp7.rag.generate import RagPipeline

                    request_pipeline = RagPipeline(pipeline.retriever, pipeline.client, seuil=threshold)
                    result = request_pipeline.ask(question, k=count).model_dump()
                render_answer(result)
                history.append({"question": question, "result": result})
            except Exception:
                st.error("Réponse indisponible. Vérifiez que le modèle Ollama est démarré et réessayez.")
