param(
    [string]$ApiBase = "http://127.0.0.1:8000",
    [string]$AudioPath = "fixtures/audio/sample_normal.wav",
    [string]$OutDir = "fixtures/results"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path $AudioPath)) {
    throw "音声ファイルが見つかりません: $AudioPath"
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$audioItem = Get-Item $AudioPath
$contentTypeMap = @{
    ".wav" = "audio/wav"
    ".webm" = "audio/webm"
    ".mp3" = "audio/mpeg"
    ".m4a" = "audio/mp4"
}
$contentType = $contentTypeMap[$audioItem.Extension.ToLowerInvariant()]
if (-not $contentType) {
    $contentType = "application/octet-stream"
}

$multipartBoundary = [System.Guid]::NewGuid().ToString()
$newline = "`r`n"
$prefix = "--$multipartBoundary$newline"
$suffix = "$newline--$multipartBoundary--$newline"
$header = "Content-Disposition: form-data; name=`"audio`"; filename=`"$($audioItem.Name)`"$newline" +
    "Content-Type: $contentType$newline$newline"

$audioBytes = [System.IO.File]::ReadAllBytes($audioItem.FullName)
$prefixBytes = [System.Text.Encoding]::UTF8.GetBytes($prefix + $header)
$suffixBytes = [System.Text.Encoding]::UTF8.GetBytes($suffix)
$bodyBytes = New-Object byte[] ($prefixBytes.Length + $audioBytes.Length + $suffixBytes.Length)

[Array]::Copy($prefixBytes, 0, $bodyBytes, 0, $prefixBytes.Length)
[Array]::Copy($audioBytes, 0, $bodyBytes, $prefixBytes.Length, $audioBytes.Length)
[Array]::Copy($suffixBytes, 0, $bodyBytes, $prefixBytes.Length + $audioBytes.Length, $suffixBytes.Length)

$response = Invoke-RestMethod `
    -Uri "$ApiBase/api/reports" `
    -Method Post `
    -ContentType "multipart/form-data; boundary=$multipartBoundary" `
    -Body $bodyBytes

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$outPath = Join-Path $OutDir "report-$timestamp.json"
$response | ConvertTo-Json -Depth 10 | Set-Content -Path $outPath -Encoding UTF8

Write-Host "saved: $outPath"
Write-Host ""
Write-Host $response.formatted_report
