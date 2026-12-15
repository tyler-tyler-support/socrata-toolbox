# Contributing

Every change starts as a GitHub issue and lands through a pull request scoped to that one issue. Repo: https://github.com/tyler-tyler-support/socrata-toolbox. This project is local-only: there is no deploy or release step.

## 1. Log an issue
Pick a template (blank issues are off): **Bug report** (`bug`), **Task / feature** (`task`), **Needs validation** (`validation`). Search first to avoid duplicates. Never paste cookies, CSRF tokens, API keys or customer data.

Priority labels: `priority: high` (blocks use or loses data), `priority: medium`, `priority: low`. Area labels: `area: portal`, `area: scripts`, `area: docs`.

## 2. Branch
Branch from an up-to-date `main`, one branch per issue:

```
<type>/<issue-number>-<short-description>
feat/3-portal-shell
fix/9-runner-csrf-parse
chore/12-sanitize-docs-paths
```
Types: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`.

## 3. Develop (test first)
1. Write the failing test, then make it pass (`npm test`, `npm run test:py`); `npm run type-check` and `npm run lint` must pass.
2. Mock all HTTP. Tests never call a real Socrata domain.
3. UI uses the shared Forge wrapper library (see CLAUDE.md "UI Library"); change shared files upstream in nacho, then `npm run ui:pull`.
4. Destructive script/portal actions default to dry-run and need explicit confirmation.
5. For UI changes, look at it in the browser and attach before/after screenshots (no real data).
6. Keep the diff to the issue; log unrelated finds as new issues.

## 4. Open a pull request
- Fill in the PR template; write `Closes #<issue>`.
- One PR per task or bug, small enough to review in one sitting.
- Check `git diff --cached` for secrets, local paths and data files before committing.

## 5. Merge
Squash and merge (PR title becomes the commit); delete the branch. If `main` moved, rebase your branch, re-run tests, `git push --force-with-lease origin <branch>` (never force-push `main`).

## Validation issues
A `validation` issue is closed by checking the thing and commenting what you did and saw. If it fails, open a bug, link it, and keep the validation issue open until fixed.
