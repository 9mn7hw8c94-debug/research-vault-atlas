# Security

The browser server binds to 127.0.0.1 and checks the Host header and a per-process token for API calls. It is intended for a trusted local user. Local malware or another process running as the same user can access local data. Do not expose the server to a network or proxy it to the public internet.

The MCP server uses local stdio. It offers proposals and feedback but no review tool. A client with shell or filesystem permissions can bypass application-level controls. Review the client's permissions before connecting it.

Sources are stored as links and are not fetched automatically. Treat retrieved content as untrusted evidence. The database is not encrypted by this application. Protect backups and use OS-level encryption where appropriate.

Report vulnerabilities privately through the hosting repository's security advisory feature when available. Avoid posting secrets or exploit details in public issues.

## Public repository and optional assistant

Public code can be read and forked under the MIT license. Only accounts with
write access can push to the upstream repository. Suggested changes can be
submitted as pull requests. Repository maintainers should protect the default
branch against force pushes and deletion and review permission changes.

The optional assistant sends chat context to the local Ollama endpoint only
when a model is explicitly selected. Check the model service configuration
before sharing private data. Public Wikipedia search sends only the separately
entered public query. Generated responses and external source text may be
incorrect or malicious. No assistant tool can approve records or execute code.
