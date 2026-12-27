#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
command -v xtool >/dev/null || { echo "Install xtool from https://xtool.sh/documentation/xtool/installation-macos/ first." >&2; exit 1; }
command -v iconutil >/dev/null || { echo "iconutil is required." >&2; exit 1; }
app="${VAULT_APP_OUTPUT:-$HOME/Applications/Research Vault.app}"
if [ -e "$app" ]; then
  echo "Move the existing $app before building again." >&2
  exit 1
fi
mkdir -p "$(dirname "$app")"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources/vault/research_vault" "$app/Contents/Resources/vault/assets"
cp server.py mcp_server.py index.html app.js style.css "$app/Contents/Resources/vault/"
cp research_vault/*.py "$app/Contents/Resources/vault/research_vault/"
cp assets/icon.svg assets/logo.svg "$app/Contents/Resources/vault/assets/"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>ResearchVault</string>
<key>CFBundleIdentifier</key><string>org.researchvault.desktop</string>
<key>CFBundleName</key><string>Research Vault Atlas</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>CFBundleIconFile</key><string>ResearchVault</string>
<key>LSMinimumSystemVersion</key><string>12.0</string>
</dict></plist>
PLIST
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/project/macos"
cp Package.swift xtool.yml "$tmp/project/"
cp macos/ResearchVault.swift "$tmp/project/macos/"
arch=$(uname -m)
(cd "$tmp/project" && xtool dev build --triple "$arch-apple-macosx" --configuration release)
cp "$tmp/project/xtool/ResearchVault.app/ResearchVault" "$app/Contents/MacOS/ResearchVault"
swift scripts/render_icon.swift assets/icon.svg "$tmp/ResearchVault.iconset"
iconutil -c icns "$tmp/ResearchVault.iconset" -o "$app/Contents/Resources/ResearchVault.icns"
codesign --force --deep --sign - "$app"
echo "Built $app"
