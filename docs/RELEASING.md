# Release guide

## macOS releases

1. Run the test suites and review the Git diff for private data.
2. Build with ./scripts/build_macos_app.sh on macOS with Xcode command line tools.
3. Verify the app with codesign --verify --deep --strict "$HOME/Applications/Research Vault.app".
4. Package with ditto -c -k --keepParent "$HOME/Applications/Research Vault.app" "Research-Vault-macOS.zip".
5. For public distribution, use your own Developer ID signing and Apple notarization workflow before attaching the ZIP to a GitHub Release. The default local build is ad hoc signed.
6. Test the downloaded release on a clean Mac with Python 3 and SQLite FTS5 available.

Do not include the local database, private exports or credentials in release assets. Build artifacts are ignored by Git.

## Windows releases

The Windows desktop workflow builds and smoke-tests x64 executables on a
Windows runner. A push to main publishes a new versioned release only when
that version does not already exist. Review the version, code, dependency
notices and private-data exclusions before merging. The workflow publishes
unsigned binaries and a SHA-256 checksum. Existing releases are left intact.
Use a trusted Windows desktop with WebView2 for visual acceptance testing.
Signing requires a separately obtained certificate and signing workflow.
