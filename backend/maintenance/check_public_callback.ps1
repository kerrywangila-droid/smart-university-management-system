param([string]$CallbackUrl)

$ErrorActionPreference = "Stop"
$BackendDirectory = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $BackendDirectory ".env"

if (-not $CallbackUrl -and (Test-Path $EnvFile)) {
    $callbackLine = Get-Content $EnvFile |
        Where-Object { $_ -match '^DARAJA_CALLBACK_URL=' } |
        Select-Object -First 1
    if ($callbackLine) {
        $CallbackUrl = $callbackLine.Substring($callbackLine.IndexOf('=') + 1)
    }
}

if (-not $CallbackUrl) {
    throw "DARAJA_CALLBACK_URL or -CallbackUrl is required."
}

$separator = if ($CallbackUrl.Contains('?')) { '&' } else { '?' }
$invalidTokenUrl = "$CallbackUrl${separator}token=invalid-verification-token"
$responseCode = (& curl.exe -s -o NUL -w "%{http_code}" -X POST -H "Content-Type: application/json" --data "{}" $invalidTokenUrl)

if ($LASTEXITCODE -ne 0) {
    throw "Could not reach callback URL."
}
if ([int]$responseCode -ne 403) {
    throw "Callback authorization check returned HTTP $responseCode; expected 403."
}

Write-Output "Public callback is reachable and rejected an invalid callback token (HTTP 403)."
