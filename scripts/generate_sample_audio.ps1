param(
    [string]$OutDir = "fixtures/audio",
    [string]$TextDir = "fixtures/texts"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Speech

function New-SampleAudio {
    param(
        [Parameter(Mandatory = $true)][string]$VoiceName,
        [Parameter(Mandatory = $true)][string]$Text,
        [Parameter(Mandatory = $true)][string]$WavePath
    )

    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    try {
        $synth.SelectVoice($VoiceName)
        $synth.Rate = 0
        $synth.Volume = 100
        $synth.SetOutputToWaveFile($WavePath)
        $synth.Speak($Text)
    }
    finally {
        $synth.Dispose()
    }
}

$samples = @("sample_normal", "sample_issue")

$preferredVoices = @(
    "Microsoft Haruka Desktop",
    "Microsoft Zira Desktop"
)

$installedVoiceNames = (New-Object System.Speech.Synthesis.SpeechSynthesizer).GetInstalledVoices() |
    ForEach-Object { $_.VoiceInfo.Name }
$voiceName = $preferredVoices | Where-Object { $installedVoiceNames -contains $_ } | Select-Object -First 1

if (-not $voiceName) {
    throw "No usable voice was found."
}

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

foreach ($sample in $samples) {
    $sourceTextPath = Join-Path $TextDir "${sample}.txt"
    $wavePath = Join-Path $OutDir "${sample}.wav"
    $textPath = Join-Path $OutDir "${sample}.txt"

    if (-not (Test-Path $sourceTextPath)) {
        throw "Text file was not found: $sourceTextPath"
    }

    $text = Get-Content -Path $sourceTextPath -Raw -Encoding UTF8

    New-SampleAudio -VoiceName $voiceName -Text $text -WavePath $wavePath
    Set-Content -Path $textPath -Value $text -Encoding UTF8
    Write-Host "created: $wavePath"
}

Write-Host "voice: $voiceName"
