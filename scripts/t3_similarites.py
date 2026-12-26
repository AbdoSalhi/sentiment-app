import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.retrieve import embedding_model

PHRASES = ["Comment démarrer le serveur MLflow ?", "Lancer l'interface de suivi des expériences",
           "Construire l'image Docker de l'API", "docker compose up --build", "Recette de la tarte aux pommes"]
PERSONNELLES = ["Comment créer une image Docker ?", "Construire une image avec docker build",
               "Indexer les documents du cours", "Créer les vecteurs des passages du cours",
               "La météo de Casablanca"]
if __name__ == "__main__":
    model = embedding_model()
    for phrases in [PHRASES, PERSONNELLES]:
        vectors = model.encode(phrases, normalize_embeddings=True)
        print("dimension :", vectors.shape[1])
        print((vectors @ vectors.T).round(2))
        print(*enumerate(phrases), sep="\n")
