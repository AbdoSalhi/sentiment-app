"""Page Streamlit : python -m streamlit run ui/app.py."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from ui import client

st.set_page_config(page_title="Analyse de sentiment", page_icon="💬", layout="centered")
st.title("Analyse de sentiment des avis")
st.write("Analysez un avis client ou importez un fichier pour traiter plusieurs avis.")
st.sidebar.link_button("Bibliothèque et assistant RAG",
                       os.getenv("RAG_DASHBOARD_URL", "http://localhost:8502"),
                       use_container_width=True)

with client.creer_session() as session:
    etat = client.sante(session)
    if etat.ok:
        st.caption(f"API prête : {etat.message}")
    else:
        st.error(etat.message)

    onglet_avis, onglet_lot = st.tabs(["Un avis", "Un fichier d'avis"])

    with onglet_avis:
        texte = st.text_area("Avis client", placeholder="Décrivez votre expérience…", height=140)
        if st.button("Analyser", type="primary"):
            with st.spinner("Analyse en cours…"):
                reponse = client.predire(session, texte)
            if reponse.ok and reponse.label is not None and reponse.score is not None:
                st.metric(client.VERDICTS[reponse.label], f"{reponse.score:.0%}")
                if reponse.label == "INDETERMINE":
                    st.info("La confiance est sous le seuil d'abstention : un humain doit trancher.")
            elif reponse.message == client.REFUS:
                st.warning(reponse.message)
            else:
                st.error(reponse.message)

    with onglet_lot:
        st.caption("Importez un fichier CSV UTF-8 avec une colonne text, un avis par ligne.")
        fichier = st.file_uploader("Fichier CSV avec une colonne text", type="csv")
        if fichier is not None:
            try:
                avis = pd.read_csv(fichier, dtype=str, keep_default_na=False, encoding="utf-8-sig")
            except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, ValueError):
                st.error("Fichier CSV illisible : vérifiez le format CSV et l'encodage UTF-8.")
            else:
                if "text" not in avis.columns:
                    st.error("Colonne text absente du fichier.")
                elif avis.empty:
                    st.warning("Le fichier ne contient aucun avis.")
                else:
                    with st.spinner("Analyse du fichier en cours…"):
                        reponses = client.predire_lot(session, avis["text"].tolist())
                    avis["verdict"] = [
                        client.VERDICTS[r.label] if r.ok and r.label else r.message
                        for r in reponses
                    ]
                    avis["confiance"] = [r.score for r in reponses]
                    st.dataframe(avis, use_container_width=True, hide_index=True)
                    st.write(client.resumer(reponses))
                    st.subheader("Répartition des verdicts")
                    st.bar_chart(avis["verdict"].value_counts())
                    st.subheader("Distribution de la confiance")
                    tranches = pd.cut(
                        avis["confiance"], bins=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
                        labels=["0,5 à 0,6", "0,6 à 0,7", "0,7 à 0,8", "0,8 à 0,9", "0,9 à 1"],
                        include_lowest=True,
                    )
                    st.bar_chart(tranches.value_counts().sort_index())
                    st.caption("Sous 0,6 : avis renvoyés à un humain. Erreurs exclues des confiances.")
                    st.download_button(
                        "Télécharger les résultats", avis.to_csv(index=False).encode("utf-8-sig"),
                        file_name="resultats.csv", mime="text/csv",
                    )
