function Send-Json {
    param([string]$Uri, [object]$Objet)
    $bytes = [System.Text.Encoding]::UTF8.GetBytes(($Objet | ConvertTo-Json -Depth 12))
    $response = Invoke-WebRequest -Uri $Uri -Method Post -Body $bytes -ContentType 'application/json; charset=utf-8' -UseBasicParsing
    [System.Text.Encoding]::UTF8.GetString($response.RawContentStream.ToArray()) | ConvertFrom-Json
}
function Ask-Rag {
    param([Parameter(Mandatory=$true)][string]$Question, [string]$Tp, [int]$K=4, [switch]$Brut)
    $body = @{question=$Question; k=$K}
    if ($Tp) { $body.tp = $Tp }
    $result = Send-Json 'http://127.0.0.1:8000/v1/rag/ask' $body
    if ($Brut) { $result | ConvertTo-Json -Depth 12; return }
    $result.answer | Format-List
    $result.sources | Select-Object source,section,score | Format-Table
}
function Get-RagStats { Invoke-RestMethod 'http://127.0.0.1:8000/v1/rag/stats' }
function Test-Ollama { Invoke-RestMethod 'http://127.0.0.1:11434/v1/models' }
function Ask-Llm { param([string]$Question) python scripts/t1_appel.py $Question }
Write-Host 'Fonctions TP7 chargees : Ask-Llm, Ask-Rag, Get-RagStats, Test-Ollama, Send-Json'
