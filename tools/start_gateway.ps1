param(
    [string]$Repo = (Join-Path (Split-Path $PSScriptRoot -Parent) 'muse-gateway'),
    [int]$Port = 18081,
    [string]$LogDir = (Join-Path $env:LOCALAPPDATA 'muse-gateway')
)
$ErrorActionPreference = 'Stop'

$python = Join-Path $Repo '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "venv not found: $python" -ForegroundColor Red
    Write-Host "Run once in the repo folder:"
    Write-Host "  python -m venv .venv"
    Write-Host "  .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
    exit 1
}

$existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    Write-Host "port $Port is already in use (PID $($existing[0].OwningProcess)) - gateway is probably already running."
    exit 0
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$out = Join-Path $LogDir 'gateway.out.log'
$err = Join-Path $LogDir 'gateway.err.log'

$proc = Start-Process -FilePath $python -ArgumentList 'server.py', '--port', "$Port" `
    -WorkingDirectory $Repo -WindowStyle Hidden `
    -RedirectStandardOutput $out -RedirectStandardError $err -PassThru

Start-Sleep -Seconds 4
if ($proc.HasExited) {
    Write-Host "gateway exited with code $($proc.ExitCode)"
    Get-Content -LiteralPath $err -Tail 25 -ErrorAction SilentlyContinue
    exit 1
}

Write-Host "gateway started: PID $($proc.Id) -> http://127.0.0.1:$Port"
Write-Host "logs: $out | $err"
Write-Host "API key: $(Join-Path $Repo 'gateway-api-key.txt')"
Write-Host "next: run tools\verify.py to smoke-test it"
