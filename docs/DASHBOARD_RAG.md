# Bibliothèque et assistant RAG

Le tableau de bord utilise le code du `TP7_kit_etudiant.zip` fourni : Granite
pour les embeddings, Chroma pour le stockage, Ollama pour la génération, et la
vérification des citations du kit. Les quatre documents du cours sont intégrés
à `data/corpus/tp7_kit/`. Les documents personnels et leurs passages restent
sur le poste, dans `data/rag_documents/` et `data/chroma-dashboard/`, ignorés par Git.

## Installation et démarrage

Depuis la racine, dans PowerShell :

```powershell
python -m venv .venv-rag
.venv-rag/Scripts/python.exe -m pip install -r requirements-dashboard.txt
.venv-rag/Scripts/python.exe scripts/prepare_dashboard.py
.venv-rag/Scripts/python.exe -m streamlit run ui/rag_dashboard.py --server.address=127.0.0.1 --server.port=8502 --browser.gatherUsageStats=false
```

Ouvrir http://localhost:8502. Ollama doit être démarré avec un modèle installé.
Le sélecteur propose les modèles locaux et privilégie `qwen2.5:3b` s'il est
disponible, puis `qwen2.5-coder:3b`. Le client de génération utilise exclusivement
`127.0.0.1:11434`. Le téléchargement de Granite n'est nécessaire qu'une fois.
Après préparation, `HF_HUB_OFFLINE=1` permet le fonctionnement depuis le cache.

## Documents

- Ajouter un ou plusieurs fichiers PDF, Markdown ou texte UTF-8 : 10 Mo maximum
  par fichier, 200 pages maximum pour un PDF.
- Cliquer sur **Ajouter et indexer**. Les passages sont créés par le découpage
  du kit, puis encodés et ajoutés à Chroma.
- Consulter l'état, le nombre de passages et l'aperçu du texte ; télécharger
  l'original ou réindexer le fichier.
- Pour remplacer un fichier de même nom, cocher le remplacement avant l'ajout.
- La suppression demande une confirmation dans l'interface et retire seulement
  les passages du document choisi. Elle conserve le corpus du cours.

Les PDF doivent contenir du texte sélectionnable ; la reconnaissance OCR n'est
pas incluse. Si l'index est indisponible, l'enregistrement reste possible et le
document est marqué comme étant à indexer. Une panne d'embedding conserve la
version précédente dans l'index jusqu'à ce que la réindexation réussisse.

## Assistant

L'onglet **Assistant** permet de poser des questions aux documents indexés.
Les réponses affichent leurs citations avec le fichier, la section et l'extrait.
Le seuil de pertinence et le nombre de passages sont réglables dans la barre
latérale. L'historique sert à afficher les échanges ; chaque question lance une
recherche indépendante, comme dans le pipeline du kit. **Nouvelle conversation**
efface cet affichage.

## Vérification

```powershell
.venv/Scripts/python.exe -m pytest -q tests/test_document_library.py tests/test_rag_dashboard.py
.venv-rag/Scripts/python.exe -m pip install pytest==8.3.5
.venv-rag/Scripts/python.exe -m pytest -q tests/test_official_tp7.py
```

Les tests du kit utilisent de vrais embeddings et un modèle de langage simulé.
Les tests de bibliothèque vérifient la validation des fichiers, l'absence de
doublons, le remplacement, la conservation de l'index en cas d'échec et la
suppression ciblée. Le test Streamlit vérifie aussi l'ajout sans backend prêt.

Résultats vérifiés localement : **11 tests de documents/interface réussis** et
**15 tests du kit réussis**. Le corpus fourni produit **59 passages**. Un test
avec un document synthétique ajouté à l'index a obtenu une réponse du modèle
Ollama `qwen2.5-coder:3b` avec une citation du bon fichier, puis a supprimé le
document de vérification sans modifier les 59 passages du cours.
