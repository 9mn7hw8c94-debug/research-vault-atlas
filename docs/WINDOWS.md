# Windows desktop guide

## Install

1. Open the repository's [Releases](https://github.com/9mn7hw8c94-debug/research-vault-atlas/releases).
2. If a Windows release is available, download `Research-Vault-Atlas-Windows-x64.zip` and its `.sha256` file.
   If the assets are absent, build from source on Windows as described below.
3. Verify the hash in PowerShell with `Get-FileHash .\Research-Vault-Atlas-Windows-x64.zip -Algorithm SHA256`.
   Compare it with the published checksum. A matching hash checks integrity, not publisher identity.
4. Extract the entire ZIP to a folder you own. Keep both executables together.
5. Open `ResearchVaultAtlas.exe`. If WebView2 is missing, install the
   [Microsoft Edge WebView2 Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/).

The build target is x64 Windows. The executables are unsigned unless a
release explicitly states otherwise. Windows may warn about unknown publishers.
Verify the source and publisher before deciding whether to run a file.

## Local data and agent access

The default database is `%USERPROFILE%\.research-vault\vault-v1.sqlite3`.
Set the `VAULT_DB` environment variable before starting the app to use another
path. Closing the desktop window stops its local server. The separate
`ResearchVaultAgent.exe` serves MCP over standard input and output. In **Agent
access**, copy the displayed Codex TOML or MCP JSON into your trusted local
client's configuration. The two executables must remain in the same folder.

Back up the database using the app and keep independent copies. The database
is not encrypted by the application. Do not put live databases in Git or
share them without reviewing their contents.

## Build from source

On Windows x64, install Python 3.12 and create a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r windows/requirements-build.txt
$env:Path = "$(Resolve-Path .\.venv\Scripts);$env:Path"
.\scripts\build_windows.ps1
```

The build outputs a ZIP and checksum under `dist`. PyInstaller builds must run
on Windows. The source-only browser interface still requires no extra packages.
The build includes dependency notices. Review all notices before redistribution.

## Verification and limitations

The Windows workflow runs the test suite, builds both executables and checks the
packaged interface, local API and MCP process using a temporary database. It
does not replace a visual test on a Windows desktop with WebView2 installed.
No code signing certificate is included. See [Security](../SECURITY.md).
