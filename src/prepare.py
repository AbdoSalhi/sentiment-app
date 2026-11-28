"""Nettoyage et découpage déterministe, sans ajuster le vocabulaire sur le test."""
from pathlib import Path

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

RACINE = Path(__file__).resolve().parents[1]

def preparer():
    params = yaml.safe_load((RACINE / 'params.yaml').read_text(encoding='utf-8'))['prepare']
    df = pd.read_csv(RACINE / 'data/demo_reviews.csv').dropna(subset=['review', 'label'])
    df['review'] = df['review'].str.replace(r'\s+', ' ', regex=True).str.strip()
    df = df[df['review'].ne('')]
    train, test = train_test_split(df, test_size=params['test_size'],
        random_state=params['random_state'], stratify=df['label'])
    dest = RACINE / 'data/prepared'
    dest.mkdir(parents=True, exist_ok=True)
    train.to_parquet(dest / 'train.parquet', index=False)
    test.to_parquet(dest / 'test.parquet', index=False)
    print(f'train : {len(train)} avis, test : {len(test)} avis -> {dest}')
    return train, test

if __name__ == '__main__':
    preparer()
