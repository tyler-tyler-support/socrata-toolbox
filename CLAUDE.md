# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Socrata Toolbox is a **local-only** web portal that fronts the collection of scripts, workflows, automations and tools for the Socrata dev API endpoints (configurations, domain management, users/roles, datasets, revisions/metadata, stories, Gateway). It is never deployed: no GitHub Pages, no hosting, no release artifacts. The portal runs on `localhost` and shells out to / wraps the scripts under `scripts/`.

## Relationship to `../code/api/`

The scripts and docs were migrated from the original toolkit at `../code/api/` (flat Python scripts, no portal). That directory is the source for anything not yet moved. Only what the portal needs was copied: scripts, shared auth helpers, reference docs. **Deliberately left behind:** data exports and CSVs (incl. a 50GB `nc67-uf89.csv`), HAR captures, run logs, `__pycache__`, pre-reorg duplicate dirs, and stale status docs (`*_SUMMARY.md`, `START_HERE.md`, `DELIVERY_CHECKLIST.txt`).

The two `configurations/*-cookie-auth.py` scripts had live session cookies hardcoded in the original; they were stripped here. Do not reintroduce them.

## Layout

- `scripts/requests/` — single API calls by area: `configurations/`, `data-management/`, `user-management/`, `story-management/`
- `scripts/workflows/` — multi-step operations (domain-creation, user-provisioning, data-import; mostly READMEs so far)
- `scripts/utilities/` — `4x4-swap/`, `shared/` (auth helpers)
- `scripts/socrata-api-runner.py` — parameterized CLI for common calls (`get-configs`, `create-config`, `update-property`, `get-users`, `update-approval`, `get-agents`)
- `scripts/console-automation.js` — browser-console automation
- `docs/reference/` — endpoint references, `SCRIPTS_INVENTORY.md`, HTML guide
- `portal/` — Flask backend (`app.py` routes, `catalog.py` script discovery, `runner.py` subprocess runner); serves the built UI from `dist/`. Tests in `tests/` (pytest).
- `src/portal/` — the UI: React 18 + Redux Toolkit + TypeScript (`App.tsx`, `components/`, `store/`, `api.ts`). Built by webpack to `dist/`.
- `src/popup/`, `src/shared/utils/cn.ts`, `src/lib/utils.ts` — **shared UI library synced from `../nacho-request-refactor`** (see UI Library).

Some migrated docs still reference old `/Users/tyler.cooper/code/api/` paths; fix them when you touch that doc.

## Workflow

Work is issue-driven: log a GitHub issue (templates in `.github/ISSUE_TEMPLATE`), branch as `<type>/<issue#>-<desc>`, and open **one PR per issue** with `Closes #N` (squash merge). Do not commit straight to `main` or bundle unrelated fixes into a PR. Full details: `CONTRIBUTING.md`.

- **Commit identity:** author and push with the GitHub noreply address, never the work email in the machine's git config: `git -c user.name=tyler-tyler-support -c user.email=199683003+tyler-tyler-support@users.noreply.github.com commit …`. Check `git log --format='%ae'` after merging.
- **`main` moved under an open PR:** rebase the PR branch onto `main`, re-run tests, push **that branch only** with `git push --force-with-lease origin <branch>`, then merge. Never force-push `main`.
- No Pages build or release workflow: local only (CI runs pytest on PRs).

## Security (repo is PUBLIC)

- Never commit cookies, CSRF tokens, API keys/secrets, HAR files, customer/user CSVs or real domain data. `.gitignore` blocks `*.csv`, `*.har`, `.env`; still check `git diff --cached` before every commit.
- Credentials come from env vars (`SOCRATA_COOKIE`, `API_KEY`, `API_SECRET`, `SOCRATA_USERNAME`, `SOCRATA_PASSWORD`) or `browser_cookie3`, never constants in source.
- The portal must bind to `127.0.0.1` only and must not log or persist cookies/tokens.

## Script Safety Conventions

Follow the `remove-users-from-roles.py` pattern for anything that writes or deletes: dry-run by default, validate inputs first, explicit `CONFIRM` prompt for destructive ops, continue on per-item failure, print a success/failure summary. The portal must preserve this: destructive actions default to dry-run and require an explicit confirmation step in the UI.

Rate limits: page 1000-5000 rows, add delays on throttling. Stream large files; never load them whole.

## Common Socrata Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/catalog/v1/users` | GET | User lookup |
| `/api/roles/{id}/users/{userid}` | DELETE | Remove user from role |
| `/api/views/{4x4}` | GET | Dataset metadata |
| `/resource/{4x4}.csv` | GET | Dataset export |
| `/api/publishing/v1/revision/{id}` | GET | Revision info |

More: `docs/reference/Domain Management API Endpoint Reference.md`.

## UI Library (shared with nacho-request-refactor)

This UI must stay interchangeable with `../nacho-request-refactor` (the portal will later be embedded in it, in whole or in pieces). Same rules as its `src/popup/CLAUDE.md`:

- **Use Tyler Forge (`@tylertech/forge`) via the thin React wrappers in `src/popup/components/ui/`** (`Button`, `IconButton`, `TextField`, `SelectField`, `Switch`, `Card`, `Dialog`, `Tabs`, `Badge`, `Alert`, `Table`, `Disclosure`). Never use raw `<button>`/`<input>`/`<select>` in views. Need a new control? Add a wrapper (test first) **upstream in nacho**, then pull it here.
- Forge elements are registered by side-effect imports in `src/popup/forge.ts` (only import what's used). `@tylertech/forge-react` is deliberately not used; create elements with `React.createElement('forge-…')`, custom events via `useForgeEvent`.
- **Collapsible rows use `Disclosure`**, not a `Button`. **Card padding uses `<Card padding="sm|md|lg">`**, never Tailwind `p-*` on the host. `flex`/`grid` on a `Card` host doesn't lay out children: wrap them in a div.
- **Tailwind v3.x for layout/spacing only** (v4 breaks the PostCSS setup). **Charts: shadcn + Recharts** (`ui/chart.tsx`), never another chart lib.
- **Theming:** shadcn-style CSS variables in `src/popup/globals.css` drive Forge tokens; themes come from `generateTheme()` (`utils/themeColors.ts`). Don't hardcode colors in portal CSS; use the variables (`var(--muted)`, `var(--destructive)`, ...).
- `TextField` `label` prop doesn't render visibly; use a visible `<span>` caption plus `aria-label` on the field (a11y *testing* is out of scope, but queries by label keep working).
- **Synced files are read-only here.** `npm run ui:check` fails if any differs from upstream; `npm run ui:pull` overwrites from upstream (`NACHO_DIR` overrides the path). Edit upstream, pull, commit both repos. Synced list: `tools/ui-sync.js`. Intentionally local: `tailwind.config.js` (content globs), `jest.config.js`, `tsconfig.json`, `webpack.config.js`, `src/setupTests.ts`.
- Portal-specific code lives under `src/portal/` and imports the library via `@popup/components/ui/...` (aliases `@popup`, `@shared`, `@portal`, `@`), so it can be moved into nacho unchanged.
- Package versions track nacho's `package.json` (React 18, Forge 3.x, RTK 2, Recharts 3, Tailwind 3, Jest 29, RTL 14). `overrides` pins `@testing-library/dom` to 9.x: user-event pulls 10.x otherwise and RTL emits mass "not wrapped in act" warnings (nacho has the same duplicate).

## Development Setup

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt browser_cookie3
npm install
npm run portal           # build UI + start Flask at http://127.0.0.1:5173 (PORT env to change)
npm run dev              # webpack --watch (rebuild dist/ while the server runs)
npm test                 # jest (UI)      | npm run test:coverage (floors in jest.config.js; ratchet up only)
npm run type-check       # tsc --noEmit   | npm run lint (0 errors required)
npm run test:py          # pytest (backend)
npm run ui:check         # shared UI library still matches ../nacho-request-refactor
python3 scripts/socrata-api-runner.py get-configs --domain <domain> --format json
```

Portal rules: scripts are only run if discovered under `scripts/` (id = relative path), via `subprocess` with arg list (no shell), stdin closed, timeout, output cap. Scripts matching `remove|delete|destroy|purge|drop` (minus `verify|example|get|list|test` prefixes) are flagged destructive and need `--dry-run` or `confirm=true`. Session creds (`SOCRATA_COOKIE`, `API_KEY`, `API_SECRET`) live in server memory only and are passed to scripts as env vars.

## Testing

**Always TDD**: failing test first, then implementation. UI: Jest + React Testing Library (`*.test.ts(x)` beside the code; assert behavior, not implementation; new wrappers/components get tests). Backend: pytest. 80%+ coverage on new code. Aim for 80%+ coverage on new code. Mock all HTTP; tests must never hit a real Socrata domain.

## Guardrails

- Accessibility is out of scope: don't implement or test it (no axe, no a11y e2e).
- No pixel-baseline visual regression tests. Single-contributor project: skip review-overhead tooling.
- Verify UI with chrome-devtools MCP against the running portal (screenshot/snapshot/console) before and after a fix.
