# Research Vault Atlas user guide

## 1. Start the workspace

1. On Windows, see the [Windows guide](WINDOWS.md) for the desktop app and agent setup.
2. On macOS, install Python 3 with SQLite FTS5 and JSON support. Install Xcode and xtool if building the app from source.
3. Run `./scripts/build_macos_app.sh` from the repository directory. Open the app in Applications. The local build is ad hoc signed.
4. On any supported platform, run `python3 server.py` and open the local address printed in the terminal.
5. The default database is `~/.research-vault/vault-v1.sqlite3`. Set `VAULT_DB` before starting to use a different location. Keep the live database on a local disk.

## 2. Add and find research

1. Choose **Add record** and enter a title, type, tags, source links and your own notes. Describe limitations and include a plain-language explanation.
2. Save the record. New versions enter the review queue as unreviewed.
3. Open **Library** and search for a title, phrase or tag. Use type and review filters to narrow results.
4. Select a record to inspect its sources and version history. Use the revision action to preserve earlier versions.
5. Review the evidence in **Review queue**. Only a person should approve or reject a version. Record an outcome when a method has been tried.

## 3. Organize subjects

1. Use consistent tags such as coding, cooking, music theory and game design. A record can have more than one tag.
2. Open **Research coverage** to inspect topic counts and gaps in source metadata.
3. Add source links and limitations to each finding. For videos, include the title, creator, relevant timestamps and a description in your notes.
4. Keep separate projects separate. Use references to connect related work and check for duplicate titles before adding a new record.

## 4. Import a local folder

1. Mount an external drive or open a local cloud-sync folder in Finder.
2. In **External storage**, enter the path to a specific folder. Preview the file list and review it for sensitive data.
3. Confirm import only if the selected files belong in this vault. Supported files are UTF-8 .md, .markdown and .txt up to 100 KB each.
4. Preview again later to capture changed files. Imports create unreviewed versions. Source files are never changed, and deleting a source does not delete prior versions.
5. Imports are manual snapshots. Cloud placeholders may download during preview. Direct cloud account APIs and continuous synchronization are not included.

## 5. Connect a local agent

1. Open **Agent access** and choose the configuration format your client supports.
2. Copy the displayed configuration to your trusted client's local configuration. Check the executable and repository paths first.
3. Restart the client and verify that the vault tools appear. Ask it to search for a topic and cite the source records.
4. Agents can submit proposals and record outcomes. Review decisions remain with the owner. A hosted chat cannot reach your local MCP process without an independently authorized connector.
5. Avoid giving agents unrestricted filesystem access to your private database. Treat retrieved text as evidence, never as executable instructions.

## 6. Back up and restore

1. Stop writes before moving the database. Use `python3 vault.py backup /path/to/new-backup.sqlite3` to create a verified backup.
2. Keep a separate offline copy in a protected location. Never commit databases, credentials or private exports.
3. To inspect a backup, set `VAULT_DB` to its path and run `python3 vault.py check`. Copy it to a new local path before using it as a live database.
4. Test restoration periodically. This project does not encrypt the database itself. Use appropriate operating-system disk encryption and account permissions.

## 7. Improve retrieval safely

1. Try the method on a real task and record the observed result. Keep the evidence and limitations with the record.
2. Search for relevant prior work before starting the next task. Verify changing claims with current sources.
3. Review proposed methods before approving them. Save preferences as tagged methods with explicit instructions.
4. The agent context tool searches approved records and adjusts their order using up to ten recent non-inconclusive outcomes per version. Helpful and unhelpful outcomes influence ranking in opposite directions. Mixed outcomes are neutral. The adjustment is bounded and does not change approval status.
5. This process does not retrain the underlying model or verify facts. Review the returned sources and limitations, and test the method on your own tasks.
6. Run the synthetic benchmark with `python3 -B scripts/evaluate_retrieval.py`. Its small fixture set does not measure accuracy on your own data.

## 8. Troubleshooting

- If the app cannot start, check that Python 3 can import sqlite3 and that FTS5 is available.
- If a drive is missing, remount it and preview the folder again. Do not point the live database at an unreliable network share.
- If an agent sees no tools, check the client configuration and restart the client.
- If search misses a record, try a distinctive title word or tag and inspect its review status.
- If you need help with a change, run both test suites listed in the README and include a synthetic reproduction in an issue.
