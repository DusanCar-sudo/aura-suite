# Aura Dictation for Windows — Self-contained STT + Clipboard/Type + TTS
# Uses bundled ffmpeg.exe (DirectShow) and user's own keys from %USERPROFILE%\.aura\.env
[CmdletBinding()]
param(
    [int]$MaxSeconds = 60,
    [string]$Language = '',
    [switch]$Paste,
    [switch]$ListMics,
    [string]$Device = '',
    [string]$Speak = ''
)

$ErrorActionPreference = 'Stop'

# Load user .env (never bundled, per-user only)
$EnvFile = Join-Path $env:USERPROFILE '.aura\.env'
if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match '^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$') {
            $k = $matches[1]
            $v = $matches[2].Trim('"').Trim("'")
            if (-not [Environment]::GetEnvironmentVariable($k, 'Process')) {
                [Environment]::SetEnvironmentVariable($k, $v, 'Process')
            }
        }
    }
}

# Offline TTS mode via Windows SAPI
if ($Speak) {
    Add-Type -AssemblyName System.Speech
    $synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $synth.Speak($Speak)
    exit 0
}

# Locate bundled ffmpeg.exe or system ffmpeg
$SuiteRoot = Split-Path -Parent $PSScriptRoot
$Ffmpeg = Join-Path $SuiteRoot 'bin\ffmpeg.exe'
if (-not (Test-Path $Ffmpeg)) {
    $cmd = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if ($cmd) { $Ffmpeg = $cmd.Source } else {
        throw "ffmpeg.exe not found in $SuiteRoot\bin or PATH. Re-run Aura Suite setup with Voice & Dictation enabled."
    }
}

function Get-AudioInputs {
    $out = & $Ffmpeg -hide_banner -list_devices true -f dshow -i dummy 2>&1 | Out-String
    $devices = @()
    foreach ($line in ($out -split "`r?`n")) {
        if ($line -match '"([^"]+)"\s*\(audio\)') {
            $devices += $matches[1]
        }
    }
    return $devices
}

if ($ListMics) {
    $mics = Get-AudioInputs
    if ($mics.Count -eq 0) {
        Write-Host "No DirectShow audio input devices found."
    } else {
        Write-Host "Available microphones:"
        foreach ($m in $mics) { Write-Host "  - $m" }
    }
    exit 0
}

if (-not $Device) {
    $mics = Get-AudioInputs
    if ($mics.Count -eq 0) {
        throw "No microphone found. Run 'aura-dictate -ListMics' to inspect audio devices."
    }
    $Device = $mics[0]
}

$wav = Join-Path $env:TEMP ("aura-dic-" + [guid]::NewGuid().ToString('N') + ".wav")
Write-Host ""
Write-Host "[Aura Dictation] Recording from: $Device" -ForegroundColor Cyan
Write-Host "Press ENTER to stop (max ${MaxSeconds}s)..." -ForegroundColor DarkGray

$ffArgs = @(
    '-hide_banner', '-loglevel', 'error',
    '-f', 'dshow', '-i', "audio=$Device",
    '-ac', '1', '-ar', '16000', '-t', "$MaxSeconds",
    '-y', $wav
)
$proc = Start-Process -FilePath $Ffmpeg -ArgumentList $ffArgs -NoNewWindow -PassThru
$null = Read-Host
if (-not $proc.HasExited) {
    try { $proc.CloseMainWindow() | Out-Null } catch {}
    Start-Sleep -Milliseconds 300
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
}

if (-not (Test-Path $wav) -or (Get-Item $wav).Length -lt 1000) {
    Write-Host "[Aura Dictation] No audio captured." -ForegroundColor Yellow
    if (Test-Path $wav) { Remove-Item $wav -Force -ErrorAction SilentlyContinue }
    exit 1
}

function Invoke-WhisperMultipart {
    param([string]$Url, [string]$ApiKey, [string]$Model, [string]$FilePath, [string]$FieldName = 'file', [hashtable]$Headers = @{})
    $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
    if (-not $curl) { throw "curl.exe not found (included with Windows 10/11)." }
    $args = @('-sS', '-X', 'POST', $Url)
    foreach ($hk in $Headers.Keys) { $args += @('-H', "${hk}: $($Headers[$hk])") }
    if ($ApiKey) { $args += @('-H', "Authorization: Bearer $ApiKey") }
    $args += @('-F', "${FieldName}=@${FilePath}")
    if ($Model) { $args += @('-F', "model=$Model") }
    if ($Language) { $args += @('-F', "language=$Language") }
    $resp = & $curl.Source @args
    return ($resp | ConvertFrom-Json)
}

try {
    $text = ''
    if ($env:GROQ_API_KEY) {
        Write-Host "[Aura Dictation] Transcribing with Groq whisper-large-v3-turbo..." -ForegroundColor DarkGray
        $json = Invoke-WhisperMultipart -Url 'https://api.groq.com/openai/v1/audio/transcriptions' -ApiKey $env:GROQ_API_KEY -Model 'whisper-large-v3-turbo' -FilePath $wav
        $text = $json.text
    } elseif ($env:OPENAI_API_KEY) {
        Write-Host "[Aura Dictation] Transcribing with OpenAI whisper-1..." -ForegroundColor DarkGray
        $json = Invoke-WhisperMultipart -Url 'https://api.openai.com/v1/audio/transcriptions' -ApiKey $env:OPENAI_API_KEY -Model 'whisper-1' -FilePath $wav
        $text = $json.text
    } elseif ($env:ELEVENLABS_API_KEY) {
        Write-Host "[Aura Dictation] Transcribing with ElevenLabs scribe_v1..." -ForegroundColor DarkGray
        $json = Invoke-WhisperMultipart -Url 'https://api.elevenlabs.io/v1/speech-to-text' -ApiKey '' -Model 'scribe_v1' -FilePath $wav -FieldName 'file' -Headers @{ 'xi-api-key' = $env:ELEVENLABS_API_KEY }
        $text = $json.text
    } else {
        throw "No STT API key configured. Run 'aura-setup' and add GROQ_API_KEY, OPENAI_API_KEY, or ELEVENLABS_API_KEY."
    }

    if ([string]::IsNullOrWhiteSpace($text)) {
        Write-Host "[Aura Dictation] Empty transcript." -ForegroundColor Yellow
        exit 0
    }

    $text = $text.Trim()
    Set-Clipboard -Value $text
    Write-Host ""
    Write-Host $text -ForegroundColor Green
    Write-Host ""
    Write-Host "[Copied to clipboard]" -ForegroundColor DarkGray

    if ($Paste) {
        Add-Type -AssemblyName System.Windows.Forms
        Start-Sleep -Milliseconds 150
        [System.Windows.Forms.SendKeys]::SendWait('^v')
    }
} finally {
    Remove-Item $wav -Force -ErrorAction SilentlyContinue
}
