> **Nouvelle vérification du 12 décembre 2026 sur cette archive.** Les résultats Docker ci-dessous sont historiques et ne sont pas reproduits sur ce poste : Docker Desktop est absent. Le dossier n'a pas de `.git` ni de modèle au départ. Un modèle de démonstration a été recréé avec les scripts existants. Les 8 contrôles locaux TP6 passent. Les tests HTTP sont bloqués ici par les restrictions sur les sockets Windows ; les expériences Docker, MLflow et la publication restent à valider. Voir `VERIFICATION_TP6.md`.

# TP6 — Conteneurisation et Docker Compose

Date : 12 décembre 2026. Travail réalisé sur Windows/PowerShell.

## Adaptations au projet

Le guide vise une autre base de code : ici le modèle est `models/sentiment.joblib`,
le prédicteur est dans `src/predict.py`, et l'interface utilise les routes `/v1/`
authentifiées. Ces contrats sont conservés. `MODEL_PATH` est configurable et le
chargement journalise le chemin. Le modèle est monté en lecture seule.

Les dépendances d'exécution sont séparées dans `requirements-api.txt` et
`requirements-ui.txt` pour éviter d'embarquer DVC, PyTorch, SHAP et les tests.
Les versions de Dockerfile v1 et v2 sont conservées dans `etapes/` ; la version
finale utilise deux étapes et un utilisateur non root. Les deux services ont
une sonde de santé et l'interface attend une API saine.

La configuration locale `.env` contient des clés aléatoires, exclues de Git
et du contexte Docker. `.env.example` ne contient que des exemples.
Le service MLflow 3.4.0 est facultatif (profil `tracking`) et utilise un volume
nommé persistant. Il est distinct du MLflow 2.22.2 du TP5.

## Reproduction

```powershell
# Si le modèle entraîné du TP5 est disponible, le conserver.
# Sinon, modèle de démonstration uniquement :
.venv\Scripts\python.exe src/make_demo.py
.venv\Scripts\python.exe scripts/train_tp6_demo.py
docker compose config --quiet
docker compose up -d --build --wait
.venv\Scripts\python.exe scripts/smoke_test.py --no-build --keep
docker compose --profile tracking up -d mlflow
# Nettoyage des services, sans supprimer les données MLflow :
docker compose --profile tracking down
```

L'interface est disponible sur http://localhost:8501 et l'API sur
http://localhost:8000/docs (ports configurables dans `.env`).
Le modèle de démonstration est entraîné sur les 290 exemples synthétiques du
projet, sans évaluation indépendante. Les métriques TP5 existantes ne sont
pas recalculées et ne décrivent pas cet artefact de démonstration.

## Mesures et vérifications

- Docker Engine Linux accessible ; Docker Compose 5.5.1.
- Validation `docker compose config --quiet` : réussie.
- Contexte initial du build final : API 12,25 kB ; UI 8,84 kB.
- Construction des deux images : réussie. Taille API : 405 348 936 octets.
- API et UI : état `healthy` ; pile laissée démarrée pour inspection.
- Tests ciblés API/modèle/routes v1/client/conformité TP6 : **66 passed**
  (un avertissement de dépréciation Starlette/AnyIO).
- Réception Docker : **9/9 checks passed**, sortie dans `tp6-smoke-test.txt`.
- Profil MLflow configuré et validé syntaxiquement, pas démarré ni testé.

```text
OK 1: Compose services ready
OK 2: API health
OK 3: Model loaded
OK 4: Prediction
OK 5: Prediction
OK 6: Empty text rejected
OK 7: Streamlit health
OK 8: Non-root API
OK 9: No .env in image
Result: 9/9 checks passed
```

## Limites du rendu

Le kit enseignant `appliquer_tp6.py` n'est pas fourni. Les tests de conformité
et le script de réception ajoutés sont des adaptations locales, pas les
fichiers officiels. Les nombres attendus de tests du guide ne s'appliquent pas.

Les expériences pédagogiques T3–T6 (contexte sans exclusion, mesures v1/v2,
cache après modification et pannes provoquées) ne sont pas toutes rejouées.
Aucune mesure de ces expériences n'est inventée. Les Dockerfiles intermédiaires
permettent de les poursuivre. Conserver `.dockerignore` lors de leur utilisation.

Le dossier fourni ne contenait pas de dépôt `.git`. À la demande de publication,
l'historique de `https://github.com/BdTaha/sentiment-app` a été récupéré et
rattaché aux fichiers locaux, sans remplacer leur contenu. Les changements TP6
sont publiés sur la branche `main` du dépôt existant.
Les cinq questions officielles et l'identité/répartition du binôme ne figurent
pas dans les pièces fournies ; ces éléments restent à compléter pour T14.

## Explications techniques

Copier les dépendances avant le code préserve la couche d'installation si seul
le code change. Une construction en deux étapes permet d'isoler la préparation,
mais n'assure pas une image plus petite : les mêmes bibliothèques restent
nécessaires à l'exécution. `0.0.0.0` rend le serveur accessible via le port
publié ; `127.0.0.1` le limiterait à son propre conteneur.

Dans Compose, `api` est un nom DNS du réseau `backend`. `service_healthy`
contrôle le démarrage initial de l'interface, sans assurer une surveillance
continue de sa dépendance. `down` conserve le volume nommé MLflow ; `down -v`
le supprimerait. Le chemin absent provoque une erreur au démarrage avant que
l'API accepte des prédictions.
