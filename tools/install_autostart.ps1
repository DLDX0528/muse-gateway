param(
    [string]$Repo = (Join-Path (Split-Path $PSScriptRoot -Parent) 'muse-gateway'),
    [int]$Port = 18081
)
$ErrorActionPreference = 'Stop'

$startup = [Environment]::GetFolderPath('Startup')
$script = Join-Path $PSScriptRoot 'start_gateway.ps1'
if (-not (Test-Path -LiteralPath $script)) {
    Write-Host "start_gateway.ps1 not found next to this script" -ForegroundColor Red
    exit 1
}

$ws = New-Object -ComObject WScript.Shell
$lnkPath = Join-Path $startup 'muse-gateway.lnk'
$lnk = $ws.CreateShortcut($lnkPath)
$lnk.TargetPath = 'powershell.exe'
$lnk.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$script`" -Repo `"$Repo`" -Port $Port"
$lnk.WorkingDirectory = $Repo
$lnk.WindowStyle = 7
$lnk.Description = 'muse-gateway autostart'
$lnk.Save()

Write-Host "autostart shortcut created: $lnkPath"
Write-Host "It runs on next logon (starts hidden; logs under %LOCALAPPDATA%\\muse-gateway)."
Write-Host "Remove it to disable: delete that .lnk file."
