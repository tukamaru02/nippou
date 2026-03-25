param(
    [string]$ApiBase = "http://127.0.0.1:8000",
    [string]$TextPath = "fixtures/texts/sample_normal.txt",
    [string]$OutDir = "fixtures/results"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path $TextPath)) {
    throw "Text file was not found: $TextPath"
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$transcript = Get-Content -Path $TextPath -Raw -Encoding UTF8

$body = @{
    transcript = $transcript
} | ConvertTo-Json

$response = Invoke-RestMethod `
    -Uri "$ApiBase/api/reports/from-text" `
    -Method Post `
    -ContentType "application/json; charset=utf-8" `
    -Body $body

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$outPath = Join-Path $OutDir "report-text-$timestamp.json"
$response | ConvertTo-Json -Depth 10 | Set-Content -Path $outPath -Encoding UTF8

Write-Host "saved: $outPath"
Write-Host ""
Write-Host $response.formatted_report
