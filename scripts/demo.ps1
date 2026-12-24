# Launch from an Administrator PowerShell. Never change elevation or execution policy here.
param([switch]$Automatic, [int]$RestartDemo = 0)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    $python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
    if (!(Test-Path $python)) { throw 'Create .venv with Python 3.15 and install requirements.txt first.' }
    & $python -c "import sys; sys.exit(sys.version_info[:2] != (3,15))"
    if ($LASTEXITCODE) { throw 'Use a Python 3.15 virtual environment.' }
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = [Security.Principal.WindowsPrincipal]::new($identity)
    if (!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        throw 'Start this script from Administrator PowerShell for live capture and dumps.'
    }
    if (!(Test-Path 'dashboard\node_modules\vite\bin\vite.js')) { throw 'Run npm install in dashboard first.' }
    Get-Command node.exe -ErrorAction Stop | Out-Null
    $options = @()
    if ($Automatic) { $options += '--automatic' }
    if ($RestartDemo) { $options += @('--restart-demo', $RestartDemo) }
    & $python -m scripts.demo @options
    if ($LASTEXITCODE) { throw 'Demo failed. Check the private log folder under snapshots.' }
} finally {
    Pop-Location
}
