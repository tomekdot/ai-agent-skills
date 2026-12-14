# Cloudflare Worker + D1 backend for a plugin

Use when an Openplanet plugin syncs through a Cloudflare Worker backed by D1/SQLite.

## Schema evolution
- Run an idempotent migration at the start of `fetch()`: `CREATE TABLE IF NOT
  EXISTS` with the new columns, `PRAGMA table_info(<table>)`, then
  `ALTER TABLE <table> ADD COLUMN ...` when the column is missing. A console-only
migration leaves deployed databases on the old shape, and the next POST fails.
- Normalize legacy stored row shapes in code (e.g. a numeric best becomes
  `{ cp: 0, ms: oldValue }`) before comparisons. Do not assume old JSON already
  matches the new format.
- Keep shared constants in the plugin and worker in sync (day count, goal value,
  rest days). Drift is a silent scoring bug, not a compile error.

## Local integration test without deploying
Node 24 has `node:sqlite` (`DatabaseSync`). To exercise worker logic:
1. Copy `worker.js` into a scratch `.mjs` and dynamic-import it.
2. Wrap a `DatabaseSync(':memory:')` in a D1 stub: `prepare(sql)` returns an
   object with `bind(...)`, `all()`, `run()`, `first()`.
3. Call `worker.fetch(new Request(url, options), env)` for GET and POST flows;
   assert status, points, bounty holder and DB rows.
This proves scoring, idempotency and migration offline; deployment and Discord
webhooks remain untested and must be reported as such.
