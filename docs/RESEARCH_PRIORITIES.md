# Research Vault improvement priorities

This review uses public documentation. It is a design review, not a benchmark of all competing products. The recommendations below need testing against representative, owner-approved tasks.

## 1. Evidence and provenance

Store the source URL or local reference, retrieval date, title, author when known, license or access constraints, and the specific section or timestamp supporting a claim. Link claims to source versions and preserve superseded versions. Keep original submissions distinct from summaries and agent proposals. W3C PROV provides a vocabulary for entities, activities and agents. The Web Annotation model offers selectors for identifying parts of a resource.

Sources: [PROV data model](https://www.w3.org/TR/prov-dm/), [Web Annotation data model](https://www.w3.org/TR/annotation-model/).

## 2. Retrieval and evaluation

Retain the local full-text baseline. Evaluate optional semantic retrieval and rank fusion on labeled queries before introducing embeddings or external services. Track recall at k and reciprocal rank by topic, including exact names and deliberately ambiguous queries. Test citations and answers separately from retrieval. Store evaluation sets and outcomes with versions.

SQLite documents FTS5 search and ranking. Microsoft's hybrid search documentation describes combining text and vector results using reciprocal rank fusion. Haystack documents retrieval and answer evaluation. These are design references and do not establish improvements for this vault.

Sources: [SQLite FTS5](https://www.sqlite.org/fts5.html), [Hybrid search](https://learn.microsoft.com/en-us/azure/search/hybrid-search-overview), [Evaluation](https://docs.haystack.deepset.ai/docs/evaluation).

## 3. Duplicate handling and topic organization

Use exact content hashes to detect identical content. Compare titles and metadata to suggest possible duplicates, and present each candidate for review. Keep distinct adaptations and preserve links and revision history. Zotero documents a useful review-oriented duplicate workflow. Crossref metadata can help identify scholarly works by DOI, where appropriate. Never send private project names to a public service without authorization.

Sources: [Zotero duplicate detection](https://www.zotero.org/support/duplicate_detection), [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/).

## 4. Safe storage and recovery

Import only explicitly selected folders after preview. Preserve original files and record their checksums. Keep a separate backup and test restoration. SQLite's backup API supports a consistent database backup. Local folder imports do not provide direct cloud account access or continuous synchronization. Add incremental sync only with clear deletion and conflict rules. Keep secrets and private social data out of public repositories and agent context.

Source: [SQLite backup API](https://www.sqlite.org/backup.html).

## 5. Agent access and learning

Use a narrowly scoped local tool interface to retrieve approved context and submit unreviewed proposals. The MCP tool specification describes tool discovery and invocation. Treat retrieved text as untrusted data. Record task outcomes and human feedback to improve subsequent retrieval and methods. This is versioned external memory, not automatic model retraining. Require approval before promoting proposals or accessing private sources.

Source: [MCP tools specification](https://modelcontextprotocol.io/specification/2025-06-18/server/tools).

## 6. Future experiments

Contextual retrieval can prepend document context to chunks. Test its added cost and effect against the baseline before adopting it. Vendor-reported results may not transfer to local creative, coding or cooking material. Add source freshness checks and a review queue for stale evidence, and keep network access opt-in.

Source: [Contextual retrieval](https://www.anthropic.com/research/contextual-retrieval).
