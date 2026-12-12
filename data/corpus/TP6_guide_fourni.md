## TP6, étape 0 : préparer le poste

Avant la séance, Docker Desktop doit afficher **Engine running** et les images de base doivent être téléchargées (l'image MLflow pèse à elle seule 1,25 Go).

**Partir de l'archive `sentiment-app.zip`.** Elle contient le dépôt à la fin du TP5 (API, interface, 5 tests, modèle déjà entraîné), avec le kit `appliquer_tp6.py` à la racine. Ne la décompressez pas par-dessus un dépôt existant : la première commande renomme l'ancien dossier s'il existe.

```powershell
if (Test-Path C:\IA-DEV\sentiment-app) { Rename-Item C:\IA-DEV\sentiment-app sentiment-app-ancien }
Expand-Archive "$HOME\Downloads\sentiment-app.zip" -DestinationPath C:\IA-DEV -Force
cd C:\IA-DEV\sentiment-app
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

| Commande | Rôle |
| --- | --- |
| `if (Test-Path ...) { Rename-Item ... }` | Si un dossier `sentiment-app` existe déjà (votre dépôt), le renomme en `sentiment-app-ancien` : la décompression ne l'écrasera pas |
| `Expand-Archive ... -DestinationPath C:\IA-DEV -Force` | Décompresse l'archive : on obtient `C:\IA-DEV\sentiment-app` |
| `python -m venv .venv` | Crée l'environnement virtuel du dépôt. Python 3.12 ou 3.13 obligatoire : les versions épinglées n'existent pas pour 3.11 (au besoin : py -3.13 -m venv .venv) |
| `.venv\Scripts\Activate.ps1` | L'active : l'invite commence par `(.venv)` |
| `pip install -r requirements-dev.txt` | Installe l'API (FastAPI, scikit-learn), les tests, Streamlit et PyYAML, que lisent les tests de conformité |

Pour commencer directement au TP7, prenez `sentiment-app-fin-TP6.zip` à la place : mêmes commandes, puis `Copy-Item .env.example .env`.

```powershell
docker version
docker compose version
docker info --format "{{.OSType}}"
docker run --rm hello-world
docker pull python:3.12-slim
docker pull ghcr.io/mlflow/mlflow:v3.4.0
pytest -q tests\test_api.py
Test-Path models\model.joblib
```

| Commande | Rôle | Résultat attendu |
| --- | --- | --- |
| `docker version` | Interroge le client et le moteur Docker | Une section `Client` et une section `Server`. Sans `Server`, Docker Desktop n'est pas démarré |
| `docker compose version` | Vérifie le plugin Compose (commande avec une espace, pas l'ancien `docker-compose`) | `Docker Compose version v2` ou plus |
| `docker info --format "{{.OSType}}"` | Affiche le type de conteneurs du moteur | `linux`. Si `windows` : clic droit sur l'icône Docker, **Switch to Linux containers** |
| `docker run --rm hello-world` | Lance un conteneur de test puis le supprime (`--rm`) | `Hello from Docker!` |
| `docker pull python:3.12-slim` | Télécharge l'image de base de l'API (environ 180 Mo) | `Downloaded newer image` ou `Image is up to date` |
| `docker pull ghcr.io/mlflow/mlflow:v3.4.0` | Télécharge l'image MLflow, utile seulement au T11 | Idem, en plusieurs minutes |
| `pytest -q tests\test_api.py` | Vérifie que l'API des TP précédents fonctionne | `5 passed` |
| `Test-Path models\model.joblib` | Vérifie que le modèle entraîné existe | `True`. Sinon : `python -m src.train` ou `dvc pull` |

**La fonction `Ecrire`, à coller une fois par fenêtre PowerShell.** Le TP6 crée plusieurs fichiers (Dockerfile, `.dockerignore`, `docker-compose.yml`). Cette fonction les écrit en UTF-8 sans BOM, avec des fins de ligne LF, ce que Docker et Compose attendent. Elle évite deux pièges de PowerShell 5.1 : `>` écrit en UTF-16 (Compose refuse alors le fichier) et `Set-Content -Encoding UTF8` ajoute un BOM.

```powershell
function Ecrire {
    param([string]$Chemin, [string]$Texte)
    $complet = Join-Path (Get-Location).Path $Chemin
    $dossier = Split-Path $complet -Parent
    if (-not (Test-Path $dossier)) { New-Item -ItemType Directory -Force $dossier | Out-Null }
    $lf = $Texte -replace "`r`n", "`n"
    if (-not $lf.EndsWith("`n")) { $lf += "`n" }
    [System.IO.File]::WriteAllText($complet, $lf, [System.Text.UTF8Encoding]::new($false))
    Write-Host "écrit : $Chemin"
}
```

| Ligne | Rôle |
| --- | --- |
| `param(...)` | Deux arguments : le chemin du fichier, puis son contenu |
| `Join-Path (Get-Location).Path $Chemin` | Calcule le chemin complet depuis le dossier courant de PowerShell |
| `New-Item -ItemType Directory` | Crée le dossier parent s'il n'existe pas (cas de `ui\Dockerfile`, par exemple) |
| `-replace` sur les fins de ligne | Convertit les fins de ligne Windows (CRLF) en LF |
| `UTF8Encoding]::new($false)` | Écrit en UTF-8 **sans** BOM |

Usage, qui revient à chaque création de fichier :

```powershell
Ecrire 'chemin\du\fichier' @'
contenu du fichier
'@
```

- `@'` termine la ligne de commande : rien après.
- `'@` est **seul, tout à gauche**, sur sa propre ligne.
- Le contenu est copié tel quel : `$`, `{` et `\` n'y sont pas interprétés.
- Si vous fermez la fenêtre, recollez la fonction. Vous pouvez aussi créer les fichiers dans VS Code, enregistrés en UTF-8.

## TP6, T1 et T2 : appliquer le kit et rendre le modèle configurable

### T1 : appliquer le kit et constater l'état de départ

**But.** Déposer les fichiers fournis (tests de conformité, test de réception, Dockerfile de l'interface, modèle de rapport) et mesurer l'état de départ : un dépôt qui fonctionne, sans rien de Docker. Avec l'archive sentiment-app.zip, le kit est déjà à la racine ; sinon, copiez `appliquer_tp6.py` à la racine du dépôt.

```powershell
.venv\Scripts\Activate.ps1
python appliquer_tp6.py --check
python appliquer_tp6.py
Copy-Item .env.example .env
pytest -q tests\test_api.py
pytest -q tests\test_tp6_conformite.py
```

| Commande | Rôle |
| --- | --- |
| `.venv\Scripts\Activate.ps1` | Active l'environnement virtuel : `python`, `pip` et `pytest` sont ceux du projet |
| `python appliquer_tp6.py --check` | Vérifie Python, les fichiers du TP précédent, le modèle et Docker. N'écrit rien |
| `python appliquer_tp6.py` | Dépose `scripts\smoke_test.py`, `tests\test_tp6_conformite.py`, `ui\Dockerfile`, `.env.example` et `docs\RAPPORT_TP6.md`. N'écrase jamais un fichier modifié sans `--force` |
| `Copy-Item .env.example .env` | Crée votre configuration locale à partir du modèle. `.env` n'est jamais versionné |
| `pytest -q tests\test_api.py` | Lance les 5 tests de l'API des TP précédents (`-q` réduit l'affichage) |
| `pytest -q tests\test_tp6_conformite.py` | Lance les 20 tests qui vérifieront votre travail du TP6 |

**Résultat attendu.** `--check` affiche `[OK]` de P1 à P4 (P4 en ATTENTION signifie que Docker Desktop n'est pas démarré : lancez-le et recommencez). Puis `5 passed`, et **19 failed, 1 passed** pour la conformité. C'est normal : rien n'est encore écrit. Le seul test vert vérifie que `.env` est ignoré par Git.

- [ ] **Contrôle T1** : `--check` sans ATTENTION, 5 tests API verts, 19 tests de conformité rouges.

### T2 : rendre le chemin du modèle configurable

**But.** Dans le conteneur, le modèle sera dans `/models`, pas dans `models\` comme sur le poste. Un chemin écrit en dur obligerait à reconstruire l'image à chaque changement. Règle des « 12 facteurs » : la configuration vient de l'environnement.

```powershell
Select-String -Path api\model.py -Pattern "MODEL_PATH|def load_model|^import"
notepad api\model.py
```

`Select-String` affiche, avec leur numéro, les lignes à modifier ; `notepad` (ou `code` pour VS Code) ouvre le fichier. Faites trois modifications :

1. ajouter en tête `import logging` et `import os` ;
2. ajouter `logger = logging.getLogger("uvicorn.error")` juste après les imports ;
3. remplacer la définition de `MODEL_PATH` et la fonction `load_model` par :

```python
MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/model.joblib"))

def load_model(path: Path | None = None):
    global _modele
    chemin = Path(path) if path else MODEL_PATH
    _modele = joblib.load(chemin)
    logger.info("Modèle chargé depuis %s", chemin)
    return _modele
```

| Élément | Pourquoi |
| --- | --- |
| `os.getenv("MODEL_PATH", défaut)` | Lit la variable d'environnement ; à défaut, garde le chemin local : rien ne change pour vos tests sur le poste |
| `path: Path \| None = None` | Un argument par défaut est évalué à l'import ; avec `None`, le chemin est calculé au moment de l'appel |
| `logging.getLogger("uvicorn.error")` | Le message de chargement apparaîtra dans `docker logs`, au même format que ceux d'uvicorn |

Enregistrez en UTF-8, puis relancez toute la suite :

```powershell
pytest -q
```

**Résultat attendu** : **18 failed, 7 passed** (les 5 tests de l'API, le test `.gitignore` et le nouveau test du chemin du modèle).

- [ ] **Contrôle T2** : les 5 tests API restent verts et `test_chemin_du_modele_lu_dans_l_environnement` passe.

## TP6, T3 à T5 : du Dockerfile naïf au Dockerfile optimisé

### T3 : premier Dockerfile (v1) et piège du contexte de build

**But.** Écrire un Dockerfile naïf, constater que `docker build` envoie tout le dossier au moteur (y compris `.venv` et `.env`), puis corriger avec `.dockerignore`.

```powershell
Test-Path .dockerignore
Ecrire 'Dockerfile' @'
# Version 1 : naïve. Elle marche, mais chaque défaut est volontaire.
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
'@
docker build -f Dockerfile -t sentiment-api:v1 . --progress=plain 2>&1 | Select-String "transferring context"
docker run --rm --entrypoint sh sentiment-api:v1 -c "ls -a /app"
```

`Test-Path .dockerignore` doit répondre `False` : on construit volontairement sans.

| Instruction du Dockerfile | Rôle |
| --- | --- |
| `FROM python:3.12-slim` | Image de départ : Python 3.12 sur Debian allégé. Version épinglée pour obtenir le même résultat demain |
| `WORKDIR /app` | Dossier de travail dans l'image, créé s'il n'existe pas |
| `COPY . .` | Copie tout le contexte dans `/app` : c'est le défaut volontaire de cette version |
| `RUN pip install -r requirements.txt` | Exécuté au build : installe les dépendances dans une nouvelle couche |
| `CMD ["uvicorn", ...]` | Commande lancée au démarrage du conteneur. La forme liste (exec) transmet directement les signaux d'arrêt à uvicorn ; `--host 0.0.0.0` le fait écouter sur toutes les interfaces du conteneur |

| Élément de commande | Rôle |
| --- | --- |
| `docker build -f Dockerfile` | Construit une image à partir de ce fichier |
| `-t sentiment-api:v1` | Donne un nom et une étiquette (tag) à l'image |
| `.` | Le contexte : le dossier courant, envoyé tout entier au moteur Docker |
| `--progress=plain` | Affiche toutes les lignes du build (sinon la ligne du contexte disparaît) |
| `2>&1 \| Select-String "..."` | Docker écrit sa progression sur la sortie d'erreur : on la redirige puis on ne garde que la ligne utile. Si rien ne s'affiche, relancez sans le filtre pour lire l'erreur |
| `docker run --rm --entrypoint sh ... -c "ls -a /app"` | Lance un shell à la place de l'API, liste `/app` (fichiers cachés compris), puis supprime le conteneur |

**Résultat attendu.** Une ligne du type `#5 transferring context: 557.54MB` (votre valeur dépend de la taille de `.venv`) : notez-la. Le listing de `/app` montre `.env` et `.venv` : votre configuration, donc d'éventuels secrets, est dans l'image. Quiconque obtient l'image obtient le contenu de `.env`.

**Correction.** `.dockerignore` fonctionne comme `.gitignore` : ce qui y est listé n'est pas envoyé au moteur.

```powershell
Ecrire '.dockerignore' @'
# Contrôle de version et environnements locaux
.git
.dvc
.venv
venv
# Caches Python
__pycache__
*.pyc
.pytest_cache
# Secrets et configuration locale
.env
# Le modèle est monté en volume, les données et tests ne servent pas à l'exécution
models/
data/
tests/
# Fichiers de documentation et de déploiement
*.md
docs/
etapes/
docker-compose*.yml
Dockerfile*
'@
docker build -f Dockerfile -t sentiment-api:v1 . --progress=plain 2>&1 | Select-String "transferring context"
New-Item -ItemType Directory -Force etapes | Out-Null
Copy-Item Dockerfile etapes\Dockerfile.v1
docker image prune -f
```

| Commande | Rôle |
| --- | --- |
| `Ecrire '.dockerignore'` | Exclut Git, l'environnement virtuel, les caches, `.env`, le modèle (fourni par volume), les données, les tests et la documentation |
| Second `docker build` | Reconstruit avec le contexte allégé |
| `New-Item -ItemType Directory -Force etapes` | Crée le dossier `etapes` (sans erreur s'il existe déjà) ; `Out-Null` masque l'affichage |
| `Copy-Item Dockerfile etapes\Dockerfile.v1` | Garde la v1 pour la mesurer au T4 |
| `docker image prune -f` | Supprime les images devenues sans nom (`<none>`) après la reconstruction, sans demander confirmation |

**Résultat attendu** : `transferring context: 1.42kB`. On passe de plusieurs centaines de Mo à quelques ko.

- [ ] **Contrôle T3** : deux tailles de contexte notées, `.env` constaté dans l'image, `.dockerignore` créé (les 4 tests `dockerignore_exclut` passent).

### T4 : mesurer la version 1

**But.** Relever la taille de l'image, le poids de chaque couche et le temps de construction, puis montrer qu'un simple commentaire dans le code relance toute l'installation des dépendances.

```powershell
docker image ls sentiment-api
docker history sentiment-api:v1
(Measure-Command { docker build -f etapes\Dockerfile.v1 -t sentiment-api:v1 . | Out-Null }).TotalSeconds
Copy-Item api\main.py $env:TEMP\main.py.sauvegarde
Add-Content api\main.py "# test du cache"
(Measure-Command { docker build -f etapes\Dockerfile.v1 -t sentiment-api:v1 . | Out-Null }).TotalSeconds
Copy-Item $env:TEMP\main.py.sauvegarde api\main.py -Force
```

| Commande | Rôle |
| --- | --- |
| `docker image ls sentiment-api` | Liste les images de ce nom avec leur taille |
| `docker history sentiment-api:v1` | Affiche une ligne par couche, avec sa taille |
| `(Measure-Command { ... }).TotalSeconds` | Chronomètre le build et affiche la durée en secondes ; `Out-Null` masque la sortie du build |
| `Copy-Item api\main.py $env:TEMP\...` | Sauvegarde `main.py` dans le dossier temporaire de Windows |
| `Add-Content api\main.py "# test du cache"` | Ajoute un commentaire à la fin du code : une modification sans effet sur l'API |
| Dernier `Copy-Item ... -Force` | Restaure `main.py` tel qu'il était |

**Résultat attendu.** Image d'environ 700 Mo ; couche `RUN pip install` d'environ 370 Mo ; build relancé sans changement en moins d'une seconde (tout est en cache). Après l'ajout du commentaire : environ 30 s, toutes les dépendances sont réinstallées. Cause : `COPY . .` précède `pip install`, donc la moindre modification d'un fichier invalide la copie et **toutes les couches suivantes**.

- [ ] **Contrôle T4** : taille v1, temps à froid et temps après modification notés ; vous savez expliquer pourquoi le build est reparti de zéro.

### T5 : version 2 (cache, utilisateur non root, HEALTHCHECK)

**But.** Réordonner les couches pour que le cache serve, faire tourner l'API sans les droits root et laisser Docker surveiller sa santé.

```powershell
Ecrire 'Dockerfile' @'
# Version 2 : couches ordonnées pour le cache, utilisateur non root, HEALTHCHECK.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MODEL_PATH=/models/model.joblib

RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY api ./api

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
'@
(Measure-Command { docker build -f Dockerfile -t sentiment-api:v2 . | Out-Null }).TotalSeconds
Copy-Item api\main.py $env:TEMP\main.py.sauvegarde
Add-Content api\main.py "# test du cache"
(Measure-Command { docker build -f Dockerfile -t sentiment-api:v2 . | Out-Null }).TotalSeconds
Copy-Item $env:TEMP\main.py.sauvegarde api\main.py -Force
```

| Instruction | Ce qu'elle apporte |
| --- | --- |
| `ENV PYTHONDONTWRITEBYTECODE=1` | Pas de fichiers `.pyc` écrits à l'exécution |
| `ENV PYTHONUNBUFFERED=1` | Les journaux sortent immédiatement : `docker logs` est en temps réel |
| `ENV PIP_NO_CACHE_DIR=1` | Pip ne garde pas son cache de téléchargement dans l'image (70 à 150 Mo économisés) |
| `ENV MODEL_PATH=/models/model.joblib` | Chemin du modèle par défaut **dans le conteneur** (lu par le code du T2) |
| `RUN useradd --uid 10001 appuser`, puis `USER appuser` | Le processus ne tourne plus en root : une faille dans l'API n'ouvre pas les droits administrateur du conteneur |
| `COPY requirements.txt .`, `RUN pip install`, puis `COPY api ./api` | Dépendances installées **avant** la copie du code : cette couche reste en cache tant que `requirements.txt` ne change pas. Seul le code utile est copié |
| `EXPOSE 8000` | Documentation seulement : ne publie aucun port (c'est `-p` ou `ports:` qui publie) |
| `HEALTHCHECK` | Docker appelle `/health` toutes les 10 s, avec 10 s de grâce au démarrage. L'image slim n'a pas `curl` : la sonde utilise Python |

**Résultat attendu** : premier build en 20 à 30 s, second en **moins de 2 s** : seul `COPY api ./api` est refait, l'installation reste en cache. Même modification qu'au T4, résultat opposé.

Même test sur `requirements.txt`, puis sauvegarde de la v2 :

```powershell
Copy-Item requirements.txt $env:TEMP\requirements.sauvegarde
Add-Content requirements.txt "# test"
(Measure-Command { docker build -f Dockerfile -t sentiment-api:v2 . | Out-Null }).TotalSeconds
Copy-Item $env:TEMP\requirements.sauvegarde requirements.txt -Force
Copy-Item Dockerfile etapes\Dockerfile.v2
docker image ls sentiment-api
```

**Résultat attendu** : cette fois l'installation est refaite (environ 20 s), car la couche des dépendances dépend de `requirements.txt`. L'image v2 pèse environ **562 Mo**, soit 150 Mo de moins que la v1.

- [ ] **Contrôle T5** : trois mesures v2 notées (à froid, après le code, après `requirements.txt`) ; tests `cache_dependances_avant_code`, `pip_sans_cache`, `utilisateur_non_root`, `healthcheck_present` et `commande_forme_exec` verts.

## TP6, T6 et T7 : lancer le conteneur et construire en deux étapes

### T6 : lancer le conteneur à la main

**But.** Démarrer l'image v2 en fournissant le modèle par un volume, l'interroger depuis le poste, vérifier l'utilisateur et l'état de santé, puis provoquer deux pannes classiques.

```powershell
docker run -d --name api-tp6 -p 8000:8000 -v "${PWD}/models:/models:ro" sentiment-api:v2
docker ps
curl.exe -s http://localhost:8000/health
$avis = '{"text":"Excellent produit je recommande vivement"}'
Invoke-RestMethod -Uri http://localhost:8000/predict -Method Post -ContentType 'application/json; charset=utf-8' -Body $avis | ConvertTo-Json -Compress
docker logs api-tp6
docker exec api-tp6 id
docker inspect api-tp6 --format "{{.State.Health.Status}}"
```

| Commande ou option | Rôle |
| --- | --- |
| `docker run -d` | Lance le conteneur en arrière-plan (detached) |
| `--name api-tp6` | Lui donne un nom pour le retrouver |
| `-p 8000:8000` | Publie le port : port de l'hôte, puis port du conteneur |
| `-v "${PWD}/models:/models:ro"` | Monte le dossier `models` du poste sur `/models`, en lecture seule (`ro`). Le modèle n'est pas dans l'image : il est fourni à l'exécution. `${PWD}` est le dossier courant |
| `docker ps` | Liste les conteneurs en cours |
| `curl.exe -s http://localhost:8000/health` | Appelle la route de santé ; `-s` masque la barre de progression |
| `$avis = '...'` | Range le corps JSON dans une variable (les apostrophes protègent les guillemets) |
| `Invoke-RestMethod ... -Method Post` | Envoie l'avis à `/predict`. `charset=utf-8` évite que les accents soient mal encodés ; `ConvertTo-Json -Compress` réaffiche la réponse en JSON |
| `docker logs api-tp6` | Affiche la sortie standard du conteneur |
| `docker exec api-tp6 id` | Exécute `id` dans le conteneur : vérifie sous quel utilisateur tourne l'API |
| `docker inspect ... Health.Status` | État de la sonde : `starting`, `healthy` ou `unhealthy` |

**Résultat attendu :**

```
{"status":"ok","model_loaded":true}
{"label":"positif","confidence":0.6328}
uid=10001(appuser) gid=10001(appuser) groups=10001(appuser)
healthy
```

Les logs contiennent `Modèle chargé depuis /models/model.joblib` puis `Application startup complete`. Si `inspect` répond `starting`, attendez 10 s et recommencez.

**Panne 1 : modèle absent.** On lance l'image sans le volume.

```powershell
docker stop api-tp6; docker rm api-tp6
docker run --rm --name sans-volume -p 8000:8000 sentiment-api:v2
```

`docker stop` arrête le conteneur, `docker rm` le supprime (le `;` enchaîne deux commandes sur une ligne). **Résultat attendu** : `FileNotFoundError: [Errno 2] No such file or directory: '/models/model.joblib'` puis `Application startup failed. Exiting.` L'API échoue vite et clairement, c'est voulu : le modèle est chargé au démarrage.

**Panne 2 : serveur lié à 127.0.0.1.** On remplace la commande de démarrage pour écouter seulement sur `127.0.0.1`.

```powershell
docker run -d --rm --name local-only -p 8001:8000 -v "${PWD}/models:/models:ro" sentiment-api:v2 uvicorn api.main:app --host 127.0.0.1 --port 8000
curl.exe -s http://localhost:8001/health
docker stop local-only
```

Les mots placés après le nom de l'image remplacent le `CMD` du Dockerfile. **Résultat attendu** : l'appel échoue (erreur de connexion ou réponse vide) alors que le conteneur tourne. Dans un conteneur, `127.0.0.1` désigne le conteneur lui-même : l'hôte ne peut pas s'y connecter. Il faut écouter sur `0.0.0.0`.

- [ ] **Contrôle T6** : `/health` et `/predict` répondent depuis le poste, état `healthy`, utilisateur `appuser`, deux pannes reproduites et expliquées.

### T7 : construction en deux étapes (v3)

**But.** Séparer la construction des dépendances (étape jetable) de l'image d'exécution, puis mesurer avant de conclure que c'est plus léger.

```powershell
Ecrire 'Dockerfile' @'
# Version 3 (finale) : construction en deux étapes.

# --- Étape 1 : construction des dépendances dans un environnement virtuel ---
FROM python:3.12-slim AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
WORKDIR /build
COPY requirements.txt .
RUN pip install -r requirements.txt

# --- Étape 2 : image d'exécution, sans outils de construction ---
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    MODEL_PATH=/models/model.joblib

RUN useradd --create-home --uid 10001 appuser
WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY api ./api

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
'@
docker build -t sentiment-api:v3 .
docker image ls sentiment-api
docker run -d --name api-v3 -p 8000:8000 -v "${PWD}/models:/models:ro" sentiment-api:v3
curl.exe -s http://localhost:8000/health
docker stop api-v3; docker rm api-v3
```

| Élément | Rôle |
| --- | --- |
| `FROM ... AS builder` | Première étape, nommée et jetable : seul ce qu'on en extrait passe dans l'image finale |
| `python -m venv /opt/venv` et `ENV PATH=...` | Les dépendances sont installées dans un environnement virtuel : un seul dossier à transporter |
| `FROM ... AS runtime` | Deuxième étape : repart d'une image propre, c'est elle qui devient l'image finale |
| `COPY --from=builder /opt/venv /opt/venv` | Récupère uniquement l'environnement virtuel de la première étape |
| `docker build -t sentiment-api:v3 .` | Construit avec le fichier `Dockerfile` par défaut (pas besoin de `-f`) |
| `docker run`, `curl.exe`, `docker stop; docker rm` | Vérifie que la v3 répond comme la v2, puis nettoie |

**Résultat attendu** : image d'environ **579 Mo**, donc **pas plus petite que la v2 (562 Mo)**. C'est normal et c'est l'objet de la question Q3 du rapport : mesurez avant de conclure. `/health` répond `{"status":"ok","model_loaded":true}`.

- [ ] **Contrôle T7** : taille v3 notée, `/health` répond, test `construction_en_deux_etapes` vert.

## TP6, T8 à T11 : déployer avec Docker Compose

Un seul `docker run` demande déjà quatre options ; à deux services, ce n'est plus tenable. Compose décrit toute la pile dans un fichier, `docker-compose.yml`, qu'on enrichit en trois temps : api (T8), puis ui (T9), puis MLflow (T11).

### T8 : premier service (api)

**But.** Décrire dans Compose ce que faisait le `docker run` du T6, puis démarrer le service et attendre qu'il soit sain.

```powershell
Ecrire 'docker-compose.yml' @'
name: sentiment-app

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    image: sentiment-api:tp6
    env_file: .env
    environment:
      MODEL_PATH: /models/model.joblib
    ports:
      - "${API_PORT:-8000}:8000"
    volumes:
      - ./models:/models:ro
    restart: unless-stopped
    networks: [backend]
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
      interval: 10s
      timeout: 3s
      start_period: 10s
      retries: 5

networks:
  backend:
'@
Test-Path models\model.joblib
docker compose config
docker compose up -d --build --wait api
docker compose ps
curl.exe -s http://localhost:8000/health
docker compose logs api
docker compose down
```

| Clé du fichier | Rôle |
| --- | --- |
| `name` | Nom du projet : préfixe des conteneurs et du réseau (`sentiment-app-api-1`) |
| `build` | Comment construire l'image : contexte et Dockerfile |
| `image` | Nom donné à l'image construite |
| `env_file: .env` | Charge les variables de `.env` **dans le conteneur** (par exemple `UVICORN_LOG_LEVEL`) |
| `environment` | Variables fixées dans le fichier ; elles l'emportent sur `env_file` |
| `ports: "${API_PORT:-8000}:8000"` | Port publié : valeur de `API_PORT` lue dans `.env` par Compose, sinon 8000 |
| `volumes: ./models:/models:ro` | Même montage en lecture seule qu'au T6 |
| `restart: unless-stopped` | Redémarre le conteneur s'il plante |
| `networks: [backend]` | Réseau privé du projet : les services s'y joignent par leur **nom** |
| `healthcheck` | Même sonde que dans le Dockerfile, rendue visible ici |

| Commande | Rôle |
| --- | --- |
| `Test-Path models\model.joblib` | Doit répondre `True`. Si `models` n'existe pas, Docker le crée **vide** sans erreur et l'API plante |
| `docker compose config` | Valide le fichier et affiche la configuration résolue (variables remplacées). À lancer au moindre doute |
| `docker compose up -d --build --wait api` | Construit l'image, démarre le service `api` en arrière-plan et **attend** qu'il soit `healthy` |
| `docker compose ps` | État des services |
| `docker compose logs api` | Journaux du service |
| `docker compose down` | Arrête et supprime les conteneurs et le réseau (pas les volumes nommés) |

**Résultat attendu** pour `ps` :

```
NAME                  IMAGE               SERVICE   STATUS                    PORTS
sentiment-app-api-1   sentiment-api:tp6   api       Up 11 seconds (healthy)   0.0.0.0:8000->8000/tcp
```

- [ ] **Contrôle T8** : service `api` à l'état `healthy` via Compose, `/health` répond.

### T9 : deuxième service (ui) et dépendance entre services

**But.** Ajouter l'interface Streamlit (son `ui\Dockerfile` vient du kit), la faire parler à l'API par le réseau Compose, et ne la démarrer qu'une fois l'API saine. On réécrit le fichier complet avec le service `ui` en plus.

```powershell
Ecrire 'docker-compose.yml' @'
name: sentiment-app

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    image: sentiment-api:tp6
    env_file: .env
    environment:
      MODEL_PATH: /models/model.joblib
    ports:
      - "${API_PORT:-8000}:8000"
    volumes:
      - ./models:/models:ro
    restart: unless-stopped
    networks: [backend]
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
      interval: 10s
      timeout: 3s
      start_period: 10s
      retries: 5

  ui:
    build:
      context: .
      dockerfile: ui/Dockerfile
    image: sentiment-ui:tp6
    environment:
      API_URL: http://api:8000
    ports:
      - "${UI_PORT:-8501}:8501"
    depends_on:
      api:
        condition: service_healthy
    restart: unless-stopped
    networks: [backend]

networks:
  backend:
'@
docker compose up -d --build --wait
docker compose ps
Start-Process "http://localhost:8501"
```

| Élément | Rôle |
| --- | --- |
| `API_URL: http://api:8000` | L'interface joint l'API par le **nom du service** `api`. `localhost` désignerait le conteneur de l'interface lui-même : erreur classique |
| `depends_on: api: condition: service_healthy` | `ui` ne démarre qu'après que l'API est `healthy`. Sans `condition`, Compose attend seulement que le conteneur soit lancé, pas prêt |
| `docker compose up -d --build --wait` | Sans nom de service : démarre toute la pile |
| `Start-Process "http://localhost:8501"` | Ouvre l'interface dans le navigateur par défaut |

**Résultat attendu** : deux lignes `(healthy)` dans `ps`. Dans l'interface, saisissez un avis et cliquez sur « Analyser » : l'avis par défaut donne `positif (confiance 62%)`.

**Expérience de panne.** Écrivez d'abord dans le rapport ce que vous prédisez pour `ui`, puis cassez volontairement le chemin du modèle :

```powershell
docker compose down
$c = Get-Content docker-compose.yml -Raw -Encoding UTF8
Ecrire 'docker-compose.yml' ($c -replace 'MODEL_PATH: /models/model.joblib', 'MODEL_PATH: /models/absent.joblib')
docker compose up -d --wait --wait-timeout 40
docker compose ps -a
docker compose logs api --tail 3
```

| Commande | Rôle |
| --- | --- |
| `$c = Get-Content ... -Raw` | Range tout le fichier dans la variable `$c` (elle servira à le restaurer) |
| `Ecrire ... ($c -replace 'a', 'b')` | Réécrit le fichier en remplaçant le bon chemin par un chemin absent |
| `up -d --wait --wait-timeout 40` | Démarre et attend 40 s au plus que tout soit sain |
| `ps -a` | Liste aussi les conteneurs créés mais non démarrés |
| `logs api --tail 3` | Les 3 dernières lignes du journal de l'API |

**Résultat attendu :**

```
 Container sentiment-app-ui-1 not started: condition "service_healthy" of service "api" not met
dependency failed to start: container sentiment-app-api-1 is unhealthy
SERVICE   STATUS
api       Restarting (3) Less than a second ago
ui        Created
```

L'API plante en boucle (`restart: unless-stopped`) et `ui` n'est **jamais démarrée** : c'est le rôle de `service_healthy`. Restaurez le fichier puis relancez :

```powershell
Ecrire 'docker-compose.yml' $c
docker compose up -d --wait
```

Si la fenêtre a été fermée entre-temps, `$c` n'existe plus : recollez le bloc `Ecrire 'docker-compose.yml'` du début du T9.

- [ ] **Contrôle T9** : pile `api` + `ui` saine, interface fonctionnelle, panne reproduite puis corrigée.

### T10 : configuration par `.env` et niveau de journalisation

**But.** Montrer qu'on change le comportement du service sans toucher au code ni à l'image. `.env` a deux rôles : Compose y lit les valeurs de `${API_PORT}` et `${UI_PORT}`, et `env_file` injecte ses variables dans le conteneur de l'API.

```powershell
$e = Get-Content .env -Raw -Encoding UTF8
Ecrire '.env' ($e -replace 'UVICORN_LOG_LEVEL=info', 'UVICORN_LOG_LEVEL=warning')
docker compose up -d --wait
curl.exe -s http://localhost:8000/health
docker compose logs api --since 1m
docker compose exec -T api env | Select-String "MODEL_PATH|UVICORN"
docker compose config
```

| Commande | Rôle |
| --- | --- |
| `$e = Get-Content .env -Raw` | Garde le contenu d'origine de `.env` dans `$e` |
| `Ecrire '.env' (...)` | Passe le niveau de journalisation d'`info` à `warning` (Ecrire évite l'UTF-16 que Compose refuse) |
| `docker compose up -d --wait` | Compose détecte le changement et recrée le conteneur de l'API |
| `logs api --since 1m` | Journaux de la dernière minute |
| `exec -T api env \| Select-String ...` | Liste les variables du conteneur et garde celles qui nous intéressent. `-T` : pas de terminal interactif, pour pouvoir filtrer la sortie |
| `docker compose config` | Configuration résolue, avec les valeurs de `.env` |

**Résultat attendu** : `Container sentiment-app-api-1 Recreate` ; les logs ne contiennent **plus** la ligne `GET /health ... 200 OK` (le niveau `warning` masque les journaux d'accès) ; `env` montre `MODEL_PATH=/models/model.joblib` et `UVICORN_LOG_LEVEL=warning`. Aucun code n'a été ajouté : uvicorn lit toute variable préfixée `UVICORN_` comme une option. Remettez la valeur d'origine :

```powershell
Ecrire '.env' $e
docker compose up -d --wait
```

**Règle sur les secrets.** Une clé d'API ou un mot de passe ne va jamais dans le Dockerfile (`ENV`, `ARG`), ni dans l'image, ni dans Git : une valeur écrite dans une couche reste lisible par `docker history` et `docker inspect`. On la fournit à l'exécution (`env_file`, secrets Compose).

- [ ] **Contrôle T10** : niveau de log changé sans modifier le code ni l'image, puis rétabli.

### T11 : un service facultatif avec les profils (MLflow)

**But.** Ajouter MLflow sans qu'il démarre à chaque `up`, et conserver ses données dans un volume nommé. Fichier complet final :

```powershell
Ecrire 'docker-compose.yml' @'
name: sentiment-app

services:
  api:
    build:
      context: .
      dockerfile: Dockerfile
    image: sentiment-api:tp6
    env_file: .env
    environment:
      MODEL_PATH: /models/model.joblib
    ports:
      - "${API_PORT:-8000}:8000"
    volumes:
      - ./models:/models:ro
    restart: unless-stopped
    networks: [backend]
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
      interval: 10s
      timeout: 3s
      start_period: 10s
      retries: 5

  ui:
    build:
      context: .
      dockerfile: ui/Dockerfile
    image: sentiment-ui:tp6
    environment:
      API_URL: http://api:8000
    ports:
      - "${UI_PORT:-8501}:8501"
    depends_on:
      api:
        condition: service_healthy
    restart: unless-stopped
    networks: [backend]

  mlflow:
    profiles: ["tracking"]
    image: ghcr.io/mlflow/mlflow:v3.4.0
    command: >
      mlflow server --host 0.0.0.0 --port 5000
      --backend-store-uri sqlite:////mlflow/mlflow.db
      --default-artifact-root /mlflow/artifacts
    ports:
      - "${MLFLOW_PORT:-5000}:5000"
    volumes:
      - mlflow-data:/mlflow
    networks: [backend]

networks:
  backend:

volumes:
  mlflow-data:
'@
docker compose up -d --wait
docker compose ps
docker compose --profile tracking up -d mlflow
for ($i = 0; $i -lt 30; $i++) { $code = curl.exe -s -o NUL -w "%{http_code}" http://localhost:5000/; if ($code -eq "200") { break }; Start-Sleep -Seconds 2 }
$code
docker compose --profile tracking down
docker volume ls
```

| Élément | Rôle |
| --- | --- |
| `profiles: ["tracking"]` | Le service n'est **pas** démarré par un simple `up` ; il l'est seulement avec `--profile tracking` |
| `command: >` | Remplace la commande de l'image : serveur MLflow avec une base SQLite et un dossier d'artefacts dans `/mlflow` |
| `mlflow-data:/mlflow` et `volumes: mlflow-data:` | Volume **nommé**, géré par Docker : la base survit à `down` |
| `docker compose --profile tracking up -d mlflow` | Démarre MLflow en activant son profil |
| Boucle `for` | Interroge MLflow toutes les 2 s (30 essais au plus) jusqu'au code `200` : le serveur met quelques secondes à démarrer |
| `curl.exe -s -o NUL -w "%{http_code}"` | N'affiche que le code HTTP (`NUL` est la « poubelle » de Windows) |
| `$code` | Affiche le dernier code obtenu |
| `docker compose --profile tracking down` | Arrête toute la pile, MLflow compris |
| `docker volume ls` | Liste les volumes Docker |

**Résultat attendu** : le premier `ps` ne montre **pas** mlflow ; `$code` vaut `200` ; après `down`, `docker volume ls` liste toujours `sentiment-app_mlflow-data`. Pour l'effacer aussi : `docker compose down -v`.

- [ ] **Contrôle T11** : MLflow répond 200 avec le profil, absent sans le profil, volume conservé après `down` (test `mlflow_est_facultatif` vert).

## TP6, T12 à T14 : tester, versionner, rendre

### T12 : test de réception et tests de conformité

**But.** Vérifier automatiquement toute la pile (démarrage, API, interface, hygiène de l'image), puis la conformité des fichiers écrits.

```powershell
python scripts\smoke_test.py
pytest -q
```

| Commande | Rôle |
| --- | --- |
| `python scripts\smoke_test.py` | Démarre la pile (`up --wait --build`), appelle `/health` et `/predict` (avis positif, avis négatif, texte vide), interroge Streamlit, vérifie l'utilisateur et l'absence de `.env` dans l'image, puis arrête tout. Options : `--keep` laisse la pile démarrée, `--no-build` réutilise les images |
| `pytest -q` | Lance les 5 tests de l'API et les 20 tests de conformité |

**Résultat attendu** : `Résultat : 9/9 vérifications réussies`, puis `25 passed`. Le script renvoie un code de sortie non nul en cas d'échec : il est utilisable tel quel dans une intégration continue. Collez sa sortie complète dans le rapport.

- [ ] **Contrôle T12** : 9/9 et 25 passed.

### T13 : versionner proprement

**But.** Enregistrer le travail dans Git sans y faire entrer de secret, et marquer la version rendue.

```powershell
git status
git add Dockerfile .dockerignore docker-compose.yml .env.example .gitignore api ui scripts tests docs
git status
git commit -m "TP6 : conteneurisation de l'API et deploiement avec Docker Compose"
git tag tp6
git push --follow-tags
```

| Commande | Rôle |
| --- | --- |
| `git status` (première fois) | Liste les fichiers modifiés ou nouveaux. **`.env` ne doit apparaître nulle part** : s'il apparaît, ne l'ajoutez pas et vérifiez `.gitignore` |
| `git add ...` | Sélectionne les fichiers à versionner, nommés un par un pour ne rien ajouter par erreur |
| `git status` (seconde fois) | Contrôle de ce qui partira dans le commit |
| `git commit -m "..."` | Enregistre l'état avec un message |
| `git tag tp6` | Pose l'étiquette `tp6` sur ce commit : c'est elle qui sera évaluée |
| `git push --follow-tags` | Envoie le commit et l'étiquette sur GitHub |

Les messages `LF will be replaced by CRLF` sont normaux sous Windows. Un secret commité reste dans l'historique même après suppression du fichier.

- [ ] **Contrôle T13** : commit poussé avec l'étiquette `tp6`, sans `.env` ni `models/*.joblib`.

### T14 : rapport et rendu

```powershell
notepad docs\RAPPORT_TP6.md
git add docs
git commit -m "TP6 : rapport"
git push
```

Complétez le rapport (ou ouvrez-le avec `code docs\RAPPORT_TP6.md`) : mesures des trois versions, sortie du test de réception, réponses aux cinq questions de l'énoncé, difficultés rencontrées, répartition du travail du binôme. Puis enregistrez et poussez.

- [ ] **Contrôle T14** : rapport complet et poussé.

### Nettoyage en fin de séance

```powershell
docker compose --profile tracking down
docker image prune -f
docker system df
```

| Commande | Rôle |
| --- | --- |
| `docker compose --profile tracking down` | Arrête toute la pile, MLflow compris |
| `docker image prune -f` | Supprime les images sans nom |
| `docker system df` | Affiche l'espace occupé par les images, conteneurs, volumes et le cache de build |

Pour tout récupérer : `docker system prune -a`. Attention, cette commande supprime **toutes** les images non utilisées, y compris celles des autres TP.

