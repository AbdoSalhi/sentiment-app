# Kit étudiant TP7

Source : `TP7_kit_etudiant.zip` fourni par l'utilisateur. Les modules du kit
sont intégrés sous `kit_tp7` pour préserver l'API et les tests des séances
précédentes. Les imports internes et les chemins racine sont adaptés à cet
emplacement ; le découpage, le modèle d'embedding, Chroma, le prompt, la sortie
structurée et la vérification des citations proviennent du kit.

Les quatre documents sont dans `data/corpus/tp7_kit/` ; les questions dans
`data/eval/questions_kit_tp7.jsonl`. `tests/test_official_tp7.py` reprend les
tests du kit avec les imports adaptés. Ils nécessitent les dépendances du kit
et le modèle Granite en cache ; le modèle de langage y est simulé, comme dans
le kit d'origine. Les valeurs de référence du kit ne constituent pas des
résultats d'une exécution de ce dépôt.

L'environnement dédié utilise les versions de `requirements-rag-kit.txt`.
Le tableau de bord appelle directement le pipeline du kit et indexe les
documents personnels dans la même collection, avec un identifiant de document
distinct pour permettre la réindexation et la suppression ciblées.

Le modèle Ollama est choisi parmi les modèles locaux installés. Le tableau
de bord fixe l'adresse du client à `127.0.0.1:11434` et n'offre pas de serveur
de génération distant. L'index du tableau de bord utilise par défaut
`data/chroma-dashboard/`, distinct des anciens essais TP7.
