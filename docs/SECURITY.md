# Security and privacy

The public release is a read-only demo backed by a separate sanitized database. The backend authenticates JWTs with issuer, audience, expiry and a server secret. The configured viewer can read only allowlisted endpoints and submit a non-persisting experiment preview. Registration and all other mutations are denied. Other accounts cannot sign in while demo mode is active.

The Next.js proxy keeps the bearer token in an HTTP-only, same-site cookie. Production requires an explicit HTTPS origin and secure cookies. POST requests must carry the configured origin. The backend is private and accepts bearer authentication. CORS requires explicit HTTPS origins.

Request bodies are bounded. Login and registration have a bounded per-process throttle. Behind a private proxy this limit is shared by clients. Configure an additional edge per-client rate limit and request limits. Never trust arbitrary forwarded headers. Use TLS and restrict database access.

SQL queries use bound parameters. Report downloads check ownership and render stored snapshots in memory. CSV exports protect spreadsheet formula prefixes. HTML rendering escapes evidence. Local policy paths and account credentials are excluded from the portable snapshot. The export retains synthetic prompts and model replies, which still require review before public release.

Production startup rejects provider credentials and live or mock dispatch flags. Workers remain paused. Do not supply API keys to any demo service. Do not place passwords, JWT secrets, database URLs or provider keys in source control, logs or client-side variables.

The snapshot checksum detects accidental changes and is not a digital signature. Restrict access to the image and export. Use a trusted build process and verify the snapshot before restoration. Production viewer access does not grant independent review or administrative privileges.
