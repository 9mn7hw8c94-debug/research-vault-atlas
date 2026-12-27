# Security

The browser server binds to 127.0.0.1 and checks the Host header and a per-process token for API calls. It is intended for a trusted local user. Local malware or another process running as the same user can access local data. Do not expose the server to a network or proxy it to the public internet.

The MCP server uses local stdio. It offers proposals and feedback but no review tool. A client with shell or filesystem permissions can bypass application-level controls. Review the client's permissions before connecting it.

Sources are stored as links and are not fetched automatically. Treat retrieved content as untrusted evidence. The database is not encrypted by this application. Protect backups and use OS-level encryption where appropriate.

Report vulnerabilities privately through the hosting repository's security advisory feature when available. Avoid posting secrets or exploit details in public issues.
