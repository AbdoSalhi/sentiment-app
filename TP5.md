# TP5 — MLflow et DVC

Le sujet fourni a été adapté au projet TP2 existant, qui produit **deux classes**
(`positive`, `negative`). Les scores mesurés et les identifiants réels figurent dans
`docs/tp5/TP5_sujet_et_compte_rendu.tex`, son PDF et `docs/tp5/results.json`.
Les sorties complètes des commandes sont dans `docs/tp5/logs/`.

## Installation et reproduction (PowerShell)

Python utilisé : 3.11.3. Le lanceur `py -3.13` présent sur le poste référence un
exécutable absent. Le fichier `requirements-tp5.txt` contient les dépendances du TP;
`requirements.txt` conserve également les dépendances des anciens travaux.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-tp5.lock.txt
$env:MLFLOW_TRACKING_URI = "sqlite:///mlflow.db"
# Les données sont déjà suivies et présentes sur le poste.
dvc pull --remote monstockage
dvc repro
dvc exp show --only-changed
python src/promote.py
python src/predict.py "Service impeccable"
python src/predict.py --registre "Service impeccable"
pytest -q tests/test_tp5.py tests/test_model.py
mlflow run . -e train -P ngram_max=3 --experiment-name sentiment-app --env-manager local
# MLflow Projects écrit directement le modèle : rétablir ensuite la référence DVC.
dvc repro --force train
mlflow ui --backend-store-uri $env:MLFLOW_TRACKING_URI
```

L'interface est disponible sur http://127.0.0.1:5000. Arrêter avec Ctrl+C.
Les commandes utilisent les API de [DVC](https://dvc.org/doc/command-reference/exp/run)
et les [alias du registre MLflow](https://mlflow.org/docs/latest/ml/model-registry/workflow/).

## Fichiers et comportement

- `src/prepare.py` nettoie les espaces, élimine les avis vides et découpe en 217/73 avis.
- `src/train.py` lit YAML, valide les paramètres et enregistre modèle et métriques dans MLflow.
- `src/train_tp2.py` conserve l'ancien entraînement, notamment l'option Allociné.
- `src/promote.py` choisit le meilleur run terminé puis applique le seuil 0.80.
  Un refus retourne 1 et conserve le registre. Répéter une promotion du même run
  réutilise sa version, puis affecte l'alias `champion`.
- `src/predict.py --registre` charge `models:/sentiment@champion`; la fonction
  `predict(texte)` conserve le contrat binaire utilisé par l'API existante.
- `dvc.yaml` et `dvc.lock` décrivent le pipeline et fixent ses dépendances.
- `MLproject` et `python_env.yaml` déclarent le point d'entrée d'entraînement.

Le cache distant DVC est **local**, dans `.dvc-remote/`, et ignoré par Git. Il n'y a
aucun envoi vers un cloud. Ce dossier doit être copié ou remplacé par un stockage
partagé pour qu'un autre ordinateur puisse utiliser `dvc pull`.

`mlflow.db` conserve les métadonnées; `mlruns/` conserve les artefacts modèles.
Ces fichiers restent locaux. Les doublons du générateur de démonstration peuvent
apparaître dans les deux sous-ensembles : ce TP illustre l'outillage et ne remplace
pas une évaluation sur des avis indépendants.

## Avant remise

Compléter l'identité, le groupe, le lien GitHub et la photo dans le compte rendu.
Aucun dépôt distant n'a été publié automatiquement.

### Vérifications complémentaires

La suite complète compte 161 réussites, un module de paquet ignoré avant installation,
et trois erreurs de prédiction explicitement attendues dans le jeu indépendant.
La nouvelle erreur de batterie reste étiquetée NEGATIVE dans la vérité terrain;
elle est documentée comme limite du modèle, sans modifier les données d'entraînement.
Les tests de confiance vérifient le contrat et le format, plutôt que des probabilités
figées pour un ancien découpage. Le seuil vient de `params.yaml`.
Le contrôle des auteurs utilise `TP_TEAM_SIZE` (1 pour ce TP individuel, 2 pour un binôme).
Le fichier `requirements-tp5.lock.txt` capture l'environnement Windows réellement testé.
La CI Linux utilise `requirements-ci.txt`, qui inclut les dépendances TP5.
