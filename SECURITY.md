# Security and privacy

This is a prototype for synthetic data. Do not use company information, customer data, credentials, mail, personal chat exports or real reports.

- The desktop launcher writes plaintext SQLite next to the checkout in `Muddassir-Public-Demo/lab/private.sqlite3`. Check the parent directory for sync services. Checkouts sharing a parent can share this demo database.
- Snapshot copies remain after scheduling is disabled. Clearing snapshots does not erase the original notes, backup files or exports.
- Text screening uses patterns and can miss sensitive material. Review everything you save or export.
- The optional extension reads recognized message blocks on explicit request. Preview tags first. Sending posts tags, provider, inferred intent and event IDs to the optional listener at `127.0.0.1:47651`. Browser session storage can retain an expired pairing value. Clear browser data and desktop tags separately. A browser profile can contain multiple accounts.
- The launcher disables model inference. Experimental model code can contact port 11434 if separately enabled outside the launcher. Local software may have its own network behavior. That risk is unresolved. Keep model calls disabled.
- The optional MCP adapter can release topic counts to a client. Counts can reveal interests. Do not connect hosted clients.
- Do not submit real data in bug reports. Use fictional reproductions. For a sensitive issue, use GitHub private vulnerability reporting if available. Otherwise request a private contact channel without posting details.

## Before a push

Inspect `git status --short`, `git diff --cached --stat` and the full staged diff. The ignore rules only reduce accidental staging. Never force-add private material.
