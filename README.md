# railway-sentinel

Public-data polling sentinel for the Railway trial (one-time $5 / 30 days,
2026-12-12 to ~2027-01-11). Polls public JSON endpoints with no
credentials, detects changes by content hash, serves a JSON status page.

- Python stdlib only, no dependencies.
- Memory target < 64MB RSS; service memory cap set to 256MB on Railway.
- Targets are public endpoints only; no keys or account data on the box.
- Wrap-up: pull status/logs before 2027-01-09, stop service, let the
  trial expire. No card, no upgrade.
