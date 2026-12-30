# Aura Suite — Modular Add-on Bundle Installer
# Installs additional Aura bundle .zip or .exe packages into %LOCALAPPDATA%\Programs\AuraSuite\addons
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PackagePath,
    [string]$Name = ''
)

$ErrorActionPreference = 'Stop'
$SuiteRoot = Split-Path -Parent $PSScriptRoot
$AddonsDir = Join-Path $SuiteRoot 'addons'
$ManifestPath = Join-Path $AddonsDir 'manifest.json'

if (-not (Test-Path $PackagePath)) {
    throw "Package not found: $PackagePath"
}

if (-not (Test-Path $AddonsDir)) {
    New-Item -ItemType Directory -Path $AddonsDir -Force | Out-Null
}

$ext = [System.IO.Path]::GetExtension($PackagePath).ToLowerInvariant()
if (-not $Name) {
    $Name = [System.IO.Path]::GetFileNameWithoutExtension($PackagePath)
}

if ($ext -eq '.exe') {
    Write-Host "==> Running add-on installer: $PackagePath" -ForegroundColor Cyan
    $proc = Start-Process -FilePath $PackagePath -Wait -PassThru
    if ($proc.ExitCode -ne 0) {
        throw "Installer exited with code $($proc.ExitCode)"
    }
    $installDest = "(managed by installer)"
} elseif ($ext -eq '.zip') {
    $installDest = Join-Path $AddonsDir $Name
    if (Test-Path $installDest) {
        Remove-Item $installDest -Recurse -Force
    }
    Write-Host "==> Extracting add-on '$Name' to $installDest" -ForegroundColor Cyan
    Expand-Archive -Path $PackagePath -DestinationPath $installDest -Force
} else {
    throw "Unsupported add-on format '$ext'. Use .zip or .exe."
}

$manifest = @()
if (Test-Path $ManifestPath) {
    $raw = Get-Content $ManifestPath -Raw
    if (-not [string]::IsNullOrWhiteSpace($raw)) {
        $manifest = @($raw | ConvertFrom-Json)
    }
}
$manifest = @($manifest | Where-Object { $_.name -ne $Name })
$manifest += [pscustomobject]@{
    name = $Name
    source = (Split-Path -Leaf $PackagePath)
    path = $installDest
    installedAt = (Get-Date).ToUniversalTime().ToString('o')
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content -Path $ManifestPath -Encoding UTF8

Write-Host "==> Installed add-on '$Name' successfully." -ForegroundColor Green
