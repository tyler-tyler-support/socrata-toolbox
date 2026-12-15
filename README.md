# socrata-toolbox

Local-only web portal for the Socrata dev API scripts, workflows, automations and tools. Runs on the developer's machine; nothing is hosted or deployed.

- Scripts and reference docs migrated from the original `code/api` toolkit.
- Run: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && npm install && npm run portal` then open http://127.0.0.1:5173
- Layout and workflow: see [CLAUDE.md](CLAUDE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).
- Script catalog: [docs/reference/SCRIPTS_INVENTORY.md](docs/reference/SCRIPTS_INVENTORY.md). Interactive guide: open `docs/reference/CONFIGURATION_TOOLS_DOCS.html`.

**This repo is public.** Never commit cookies, CSRF tokens, API keys/secrets, HAR files or customer data. Auth is read from env vars (`SOCRATA_COOKIE`, `API_KEY`, `API_SECRET`).

## Login bridge (promptless session cookie)

The Nacho Request Monitor extension (`../nacho-request-refactor`) reads the `Cookie` header on your tab requests and, for requests carrying `_frontend_session`, POSTs it to `http://127.0.0.1:5173/api/session/extension`. The portal keeps it in memory only; the endpoint accepts only `chrome-extension://` origins with `X-Toolbox-Extension: 1`. The header's Credentials button shows how many of the four credentials are set.
