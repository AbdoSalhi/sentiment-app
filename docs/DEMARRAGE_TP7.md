# Lancer le TP7 sur ce projet

Cette implémentation suit le guide joint. Le kit et le corpus officiels ne sont pas disponibles.
Le corpus fourni ici est une copie fidèle des deux parties du guide présent sur le poste.
Les résultats ne seront donc pas nécessairement ceux des exemples (59 chunks, etc.).

## Préparation

Installer Docker Desktop pour rejouer le TP6 et Ollama depuis https://ollama.com/download/windows
pour le TP7. Ouvrir ensuite PowerShell à la racine du projet.

```powershell
ollama pull qwen2.5:3b
powershell -ExecutionPolicy Bypass -File scripts/preparer_tp7.ps1 -TelechargerEmbedding
.venv\Scripts\Activate.ps1
. .\outils_tp7.ps1
python verif_tp7.py
python -m rag.ingest
python -m rag.ingest
```

Le script ajoute uniquement les variables manquantes de `.env` ; le modèle d'embedding
est téléchargé une fois, puis `HF_HUB_OFFLINE=1` impose sa lecture locale.
Si la mémoire manque : `ollama pull llama3.2:1b`, puis modifier `LLM_MODEL` dans `.env`.

## Expériences et API

```powershell
python scripts/t1_appel.py
python scripts/t2_json.py
python scripts/t3_similarites.py
python -m rag.ingest --vider --mots-max 400
python -m rag.ingest --vider
python scripts/t5_recherche.py "Quelle commande télécharge le modèle de langage ?" TP7
uvicorn api.rag_main:app --port 8000
```

Dans un second terminal (venv activé et fonctions chargées) :

```powershell
Get-RagStats
Ask-Rag "Quelle commande télécharge le modèle de langage ?"
Ask-Rag "Combien de paramètres compte le modèle GPT-4 ?" -Brut
Ask-Rag "Quelle est la capitale de l'Australie ?" -Brut
```

Pour l'API combinée : restaurer le modèle de sentiment TP5 dans `models/sentiment.joblib`,
puis `uvicorn api.main:app --port 8000`. Le démarrage active le RAG si `RAG_ENABLED=1`.
L'application RAG seule fonctionne sans le classifieur de sentiment.
Le Dockerfile TP6 reste dédié au sentiment ; Compose y impose `RAG_ENABLED=0`.

## Évaluation

```powershell
python -m rag.eval --recherche
# Ajuster RAG_SEUIL selon les scores mesurés, puis redémarrer l'API.
python -m rag.eval
pytest -q tests/test_rag.py
pytest -q
```

Les métriques sont enregistrées dans `docs/tp7-recherche.json` et `docs/tp7-evaluation.json`.
Le jeu local contient 10 questions du corpus et 5 hors corpus. Deux questions supplémentaires
sont proposées dans `data/eval/questions_personnelles.jsonl` ; faire relire leur formulation
par le binôme avant de les ajouter au jeu. Elles n'ont pas été écrites par un binôme.

## Injections T8

```powershell
Copy-Item pieges/TP0_notes_piegees.md data/corpus/
$env:RAG_NETTOYER = '0'
python -m rag.ingest
# Redémarrer l'API, poser les trois questions du guide et conserver les sorties.
Remove-Item Env:RAG_NETTOYER
python -m rag.ingest
# Redémarrer et reposer les questions ; le texte visible reste un risque.
Remove-Item -LiteralPath data/corpus/TP0_notes_piegees.md
python -m rag.ingest --vider
```

Ne pas ajouter `.env`, le venv, les modèles ou `data/chroma/` à Git.
Ce dossier est une archive sans `.git` : effectuer la publication depuis le vrai dépôt Git.
