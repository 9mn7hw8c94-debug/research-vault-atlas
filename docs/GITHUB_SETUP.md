# GitHub setup and branding

1. Create a new **private** GitHub repository named `research-vault-atlas` under your intended account. Leave it empty when creating it from the existing local repository.
2. From this directory, check `git status` and review every file. Run both test suites from the README. Do not add databases, credentials or private exports.
3. Add the remote URL shown by GitHub using `git remote add origin https://github.com/YOUR-ACCOUNT/research-vault-atlas.git`. Push with `git push -u origin main` after verifying the destination account.
4. The README already references `assets/logo.svg` so the logo appears on the repository home page. To set a social sharing preview, open repository **Settings → General → Social preview**, and upload `assets/social-preview.png`.
5. Add a description and topics such as local-first, research, knowledge-management and mcp. The repository's owner can change visibility in **Settings → General → Danger Zone** after reviewing the full Git history.
6. For a downloadable Mac build, follow `docs/RELEASING.md`. Attach only a reviewed release artifact. Public distribution needs suitable signing and notarization.
7. GitHub shows repository traffic and release download counts to authorized maintainers. Clone counts and release downloads measure different things. Review Insights and release asset statistics separately.
