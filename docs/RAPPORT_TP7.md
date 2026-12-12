# TP7 — Assistant RAG local avec citations

Date : 12 décembre 2026. Projet : sentiment-app. Réalisation locale adaptée au guide joint.

## Objectif et architecture

L'assistant répond aux questions sur le corpus en français et cite les passages retrouvés.
La préparation découpe les documents Markdown en fenêtres de 150 mots, avec 20 mots de
recouvrement, puis encode les textes avec `ibm-granite/granite-embedding-107m-multilingual`.
ChromaDB conserve les vecteurs normalisés, le texte, la source, la section et le numéro de TP.
La recherche utilise la distance cosinus, convertie en score par `1 - distance`.
Ollama exécute `qwen2.5:3b` via son interface OpenAI locale. Pydantic valide la sortie JSON.
FastAPI expose `/v1/rag/ask` et `/v1/rag/stats`, dans l'application autonome et l'API existante.

## Sources réellement disponibles

Le kit `tp7-kit.zip`, ses quatre documents officiels, son jeu de questions et ses tests
ne sont pas fournis. Aucun de ces fichiers n'a été reconstitué sous un nom officiel.
Le corpus local contient les parties TP6 et TP7 du guide fourni, copiées sans réécriture
à partir de sa version présente dans Downloads. Il contient donc des exemples et des
résultats attendus : ceux-ci ne sont pas des observations de cette exécution.
Le jeu d'évaluation local comporte 10 questions dans le corpus et 5 hors corpus.
Deux propositions supplémentaires figurent dans un fichier distinct ; leur relecture par
un binôme reste à faire. Les nombres de chunks et scores du guide ne sont pas transposables.

## Réalisation par étape

| Étape | Implémentation | Validation réelle |
| --- | --- | --- |
| T0 | Configuration, script de préparation, vérificateur P1–P7 | Python et disque disponibles ; 2/7 prérequis réussis |
| T1 | Client local, mesures latence/tokens, script de deux questions | Génération non exécutée : Ollama et openai absents |
| T2 | Schéma, cohérence citations/abstention, réparation sur deux essais | Cas valides, invalides et réparation vérifiés avec faux LLM |
| T3 | Matrice des phrases du guide et d'une liste personnelle | Modèle d'embedding requis non présent dans le cache |
| T4 | Découpage, nettoyage HTML, identifiants stables, upsert et suppression des passages obsolètes | Découpage testé ; intégration Chroma non exécutée |
| T5 | Recherche top-k et filtre TP | Script prêt ; mesure réelle bloquée par Chroma/embedding |
| T6 | API autonome et intégration conditionnelle dans l'API de sentiment | Pipeline simulé validé ; tests HTTP empêchés par les sockets Windows |
| T7 | Évaluation recherche et pipeline, export JSON des détails et métriques | Aucune métrique LLM/recherche réelle disponible |
| T8 | Fichier piégé local, nettoyage réversible, vérification des citations | Nettoyage et citations testés ; six réponses avant/après non mesurées |

## Résultats des tests

Commande exécutée :

```powershell
python -m pytest -q tests/test_rag.py tests/test_tp6_conformite.py tests/test_model.py -k 'not routes_validation_et_stats and not api_non_preparee_503'
```

Résultat : **28 passed, 2 skipped, 2 deselected**. Cela correspond à 16 tests TP7
sans dépendance aux modèles réels, 8 contrôles locaux TP6 et 4 tests du classifieur existant
(dont les prédictions sur le modèle de démonstration). Les deux intégrations
ignorées nécessitent ChromaDB ; les deux tests HTTP exclus sont présents dans le fichier
et doivent être rejoués dans un terminal qui autorise les sockets locales.
Un test supplémentaire de rejet des citations constituées uniquement d’espaces a aussi réussi.
La compilation Python des modules ajoutés a réussi. La suite complète s'arrête à
la collecte parce que `hypothesis` manque. Les sorties figurent dans les fichiers texte de docs.

L'installation de `openai` et `chromadb` a été tentée dans `.venv`, mais le réseau
de cet environnement ne résout pas l'index PyPI (`getaddrinfo failed`). Le modèle Granite
requis ne figure pas dans le cache. Ollama et Docker n'ont pas été trouvés sur ce poste.
Aucun résultat de génération, score de recherche, temps ou résultat d'attaque n'est inventé.

## Garanties et limites

1. Le seuil permet une abstention sans appel LLM lorsque le meilleur passage est trop éloigné.
2. Le prompt impose l'abstention lorsque les passages sont insuffisants ; le schéma impose une forme cohérente.
3. Chaque citation est vérifiée sur le triplet source, section, extrait dans un même passage retrouvé.
Une citation invalide provoque l'abstention de toute la réponse.

Une vraie citation peut néanmoins être hors de propos : ce contrôle ne prouve pas que
la réponse découle logiquement du passage. Le seuil doit être calibré sur les scores
réellement obtenus ; on ne peut pas retenir automatiquement les 0,65 du guide.
Le nettoyage retire les commentaires HTML mais laisse les faux correctifs visibles.
Le prompt n'incorpore ni les variables de configuration ni le contenu de `.env`.
Le client refuse les hôtes distants et ignore les proxys d'environnement ; les embeddings
sont chargés depuis le cache par défaut et la télémétrie Chroma est désactivée.
Le test de confidentialité sans réseau porte ici sur le pipeline simulé ; la confidentialité
de bout en bout avec les bibliothèques réelles reste à vérifier après installation.

## Explications conceptuelles

Le guide mentionne Q1 à Q5 sans fournir leurs formulations exactes. Les points suivants
préparent les réponses sans prétendre remplacer ces questions : le RAG sépare ingestion
et réponse ; Pydantic contrôle la forme et non la vérité ; les distributions de scores
peuvent se recouvrir et empêcher un seuil parfait ; un document peut contenir une injection ;
le nettoyage HTML seul ne neutralise pas les instructions visibles.

## Finalisation du rendu

Suivre `DEMARRAGE_TP7.md`, installer les dépendances/modèles, ingérer le corpus, lancer
l'évaluation et consigner les sorties T1–T8. Pour une conformité exacte, ajouter le kit
enseignant et utiliser son corpus, ses tests, ses questions et son modèle de rapport.
Ce dossier n'a pas de `.git` : aucun commit, tag ou push n'a été effectué.
