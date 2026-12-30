# Release checklist

- [ ] Review the sanitized snapshot and confirm synthetic data may be shared.
- [ ] Confirm the export checksum and isolated restore results.
- [ ] Approve hosting cost and deployment separately.
- [ ] Provision a separate database and verify its pinned identity.
- [ ] Configure TLS, private networking, secrets and edge rate limits.
- [ ] Run migrations on the new demo database only.
- [ ] Restore once and remove the viewer password from runtime configuration.
- [ ] Confirm paid inference is disabled and workers are paused.
- [ ] Verify viewer login, denied mutations, previews and report downloads.
- [ ] Check mobile navigation, Hindi rendering and research limitations.
- [ ] Verify backups and the rollback procedure.
- [ ] Obtain release approval before any deployment.
