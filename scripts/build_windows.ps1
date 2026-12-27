$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

function Invoke-Python {
    param([string[]]$Arguments)
    & python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python command failed with exit code $LASTEXITCODE" }
}

# Build only on Windows. PyInstaller does not cross-compile.
if ($env:OS -ne 'Windows_NT') { throw 'Run this script on Windows.' }
$release = Join-Path (Get-Location) 'dist/windows-release'
New-Item -ItemType Directory -Force $release | Out-Null
$common = @('-m','PyInstaller','--noconfirm','--onefile','--distpath',$release,
    '--workpath','build/windows','--specpath','build/windows','--paths','.')
Invoke-Python ($common + @('--console','--name','ResearchVaultAgent','mcp_server.py'))
Invoke-Python ($common + @('--windowed','--name','ResearchVaultAtlas','--icon','assets/icon.ico',
    '--collect-all','webview','--add-data','index.html;.',
    '--add-data','app.js;.','--add-data','style.css;.',
    '--add-data','assets/icon.svg;assets','--add-data','assets/logo.svg;assets',
    'desktop_windows.py'))

Copy-Item 'windows/README.txt' $release
Copy-Item 'LICENSE' $release
# Include installed dependency license files for redistribution.
Invoke-Python (@('scripts/collect_licenses.py', (Join-Path $release 'THIRD_PARTY_NOTICES')))
$zip = Join-Path (Get-Location) 'dist/Research-Vault-Atlas-Windows-x64.zip'
Compress-Archive -Path (Join-Path $release '*') -DestinationPath $zip -Force
(Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() + '  Research-Vault-Atlas-Windows-x64.zip' |
    Set-Content -Encoding ascii ($zip + '.sha256')
Write-Host "Built $zip"
