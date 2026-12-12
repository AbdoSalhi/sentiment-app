param([switch]$TelechargerEmbedding)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path '.venv/Scripts/python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Création du venv impossible' }
}
$pythonTp7 = Join-Path (Get-Location) '.venv/Scripts/python.exe'
& $pythonTp7 -m pip install torch --index-url https://download.pytorch.org/whl/cpu
if ($LASTEXITCODE -ne 0) { throw 'Installation PyTorch impossible' }
& $pythonTp7 -m pip install -r requirements-rag.txt
if ($LASTEXITCODE -ne 0) { throw 'Installation des dépendances impossible' }
& $pythonTp7 scripts/configurer_tp7.py
if ($LASTEXITCODE -ne 0) { throw 'Configuration impossible' }
if ($TelechargerEmbedding) {
    $ancienOffline = $env:HF_HUB_OFFLINE
    try {
        $env:HF_HUB_OFFLINE = '0'
        & $pythonTp7 -c "from sentence_transformers import SentenceTransformer as S; m=S('ibm-granite/granite-embedding-107m-multilingual'); print('dimension',m.encode(['test']).shape[1])"
        if ($LASTEXITCODE -ne 0) { throw 'Téléchargement embedding impossible' }
    } finally { $env:HF_HUB_OFFLINE = $ancienOffline }
}
& $pythonTp7 verif_tp7.py
if ($LASTEXITCODE -ne 0) { throw 'Prérequis incomplets : consulter les lignes ECHEC' }
& $pythonTp7 -m rag.ingest
if ($LASTEXITCODE -ne 0) { throw 'Ingestion impossible' }
