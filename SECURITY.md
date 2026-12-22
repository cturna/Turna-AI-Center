# Security policy

Turna AI Center is experimental software. Do not expose its loopback telemetry or inference interfaces directly to a public network. Local processes on the same host may be able to access loopback services; configure host access appropriately.

The public edition deliberately excludes the original deployment archive, private project files, credential vaults, private network configs, raw operational logs, research receipts and third-party skill bundles. Configure Ollama for local-only operation yourself. Never place tokens, credentials or sensitive prompts in repository files or public issues.

Report suspected vulnerabilities privately through GitHub private vulnerability reporting if enabled or contact the maintainer via the repository profile to arrange a private disclosure. Do not publish exploit details, raw secrets or unredacted logs in public issues. Security fixes are reviewed with reproducible synthetic inputs and rollback considerations.
