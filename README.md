# Research Vault Atlas

![Research Vault logo](assets/logo.svg)

**Research Vault Atlas** is a local-first workspace for research, original ideas and reusable methods. Keep evidence and revisions together, review them explicitly, and give local AI agents a consistent way to retrieve approved context.

Read the [complete user guide](docs/USER_GUIDE.md) and [GitHub setup guide](docs/GITHUB_SETUP.md).

## What it does

- **Library** searches records by title, content and tags, with version history and linked sources.
- **Review queue** separates unreviewed proposals from approved and rejected versions.
- **Research coverage** shows topic counts and missing metadata, with a product assessment template for demand, costs, rights and validation.
- **Activity** records additions, reviews and observed outcomes.
- **External storage** previews and imports text notes from a selected mounted or locally synced folder. Changed files create new unreviewed versions.
- **Agent access** provides local MCP configurations. Agents can retrieve context, propose records and record outcomes. They cannot approve through MCP.
- **Backups** use SQLite's online backup API and verify the resulting database.

The vault remembers what you save and what outcomes you record. It does not train an AI model, independently verify claims, browse the web in the background, or guarantee product sales. Agents need their own research tools and permission to use them.

## Run from source

Requirements are Python 3.9 or newer with SQLite FTS5 and JSON support. No Python packages are required.

    python3 server.py

Open the loopback URL printed in the terminal. Use Ctrl+C to stop the server. The default database is in your home directory at .research-vault/vault-v1.sqlite3. Set VAULT_DB to use a different path. Existing older starter databases are left untouched.

## Download or build the Mac app

For a published release, download the macOS ZIP from the repository's **Releases** page, extract it and move Research Vault.app to Applications. Release availability depends on the maintainer publishing an artifact. The app requires Python 3 with SQLite FTS5 and JSON support.

To build from source on macOS, install Xcode and [xtool](https://xtool.sh/documentation/xtool/installation-macos/), then run

    ./scripts/build_macos_app.sh

The default output is ~/Applications/Research Vault.app. Set VAULT_APP_OUTPUT to choose another destination. The script refuses to replace an existing app. The local build is ad hoc signed. Public distribution requires the maintainer to arrange appropriate signing and notarization. See docs/RELEASING.md.

On other platforms, use the browser interface above.

## External folders

Open **External storage**, enter a specific folder on a mounted drive or a local cloud-sync folder, then preview and import. The importer reads UTF-8 Markdown and text files up to 100 KB each. It skips hidden files, symlinks and common credential filenames. Review the preview carefully because file contents can contain sensitive data. A preview may cause cloud placeholders to download. Imports never modify the source. Recheck manually to import changes. Deleted source files remain in the vault. Direct Dropbox, Google Drive and OneDrive account APIs are not connected.

## Connect an agent

Open **Agent access** in the app. Choose Codex TOML or MCP JSON and copy the configuration into your local client's configuration. The app displays the actual executable and script paths for this installation.

You can also run the stdio server directly

    python3 mcp_server.py

A local MCP client can invoke vault_search, vault_context, vault_get, vault_propose and vault_feedback. Search defaults to approved records. New proposals and revisions remain unreviewed. A client with filesystem access can also read or modify local data, so use a trusted agent and review its permissions. Hosted chat services cannot access this local process without a separately secured and authorized connector. Do not expose the local web server to the internet.

## Manage data

    python3 vault.py search "character design"
    python3 vault.py get RECORD_UUID --version 1
    python3 vault.py review RECORD_UUID 1 approved
    python3 vault.py backup /path/to/new-backup.sqlite3
    python3 vault.py check

Use a new destination for each backup. To inspect a restore, set VAULT_DB to the backup path and run check. Keep independent offline backups. The database is local and is not encrypted by this project. Use OS disk encryption and account permissions where appropriate. Do not put live databases in Git or shared sync folders.

## Research and design

See [the improvement priorities](docs/RESEARCH_PRIORITIES.md) and [the design research](docs/DESIGN_RESEARCH.md) for the official sources behind the architecture and its limitations. See [security guidance](SECURITY.md) and [contribution guidance](CONTRIBUTING.md) before sharing or changing data.

## Development

    python3 -B -m unittest discover -s . -v
    python3 -B -m unittest discover -s tests -v

Run the synthetic retrieval benchmark with python3 -B scripts/evaluate_retrieval.py. Its small labeled corpus measures top-one retrieval, and cannot establish accuracy on your own topics.

Tests use temporary databases. This repository contains no personal vault data. Examples and tests are synthetic. The MIT license applies to the code and included original SVG artwork.
