# Vérification TP6 — 12 décembre 2026

## État constaté

| Élément | Résultat |
| --- | --- |
| Dockerfile | Multi-stage Python 3.12, dépendances avant code, utilisateur non root, HEALTHCHECK |
| Modèle | Chemin configurable dans src/predict.py ; volume en lecture seule |
| Compose | API, UI, réseau backend, attente service_healthy, profil tracking et volume MLflow |
| Secrets | .env exclu de Git et Docker ; clés locales générées sans affichage |
| Tests de conformité locaux | 8 réussis ; ce sont des adaptations, pas les tests officiels |
| Modèle TP5 dans l'archive initiale | Absent ; un modèle de démonstration a été entraîné sur 290 avis synthétiques |
| Docker / réception 9 contrôles | Non rejoués : Docker absent |
| HTTP API | Tests empêchés par les restrictions sockets du poste (WinError 10013 / socketpair bloqué) |
| Suite complète | Arrêt pendant la collecte : hypothesis absent |
| Git / push / tag | Dossier sans .git ; aucun envoi effectué |

## Adaptation pour le TP7

Le Dockerfile copie les seuls fichiers légers `rag/__init__.py` et `rag/schemas.py`
nécessaires au routeur ajouté. Compose impose `RAG_ENABLED=0` dans le conteneur TP6.
Les bibliothèques Chroma, OpenAI et PyTorch restent réservées à l'exécution TP7 sur le poste.

## Vérifications encore nécessaires

Installer Docker Desktop et récupérer le modèle TP5 réel si disponible. Depuis un PowerShell normal :

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q tests/test_tp6_conformite.py tests/test_api.py
python scripts/smoke_test.py
docker compose --profile tracking up -d mlflow
```

Vérifier MLflow sur le port 5000 puis arrêter la pile avec
`docker compose --profile tracking down` (conserve le volume).
Les mesures de comparaison v1/v2/finale, l'expérience de cache, les pannes provoquées,
les questions exactes de l'énoncé et les informations du binôme restent à compléter.
Le rapport historique est conservé avec un avertissement de portée en tête.
