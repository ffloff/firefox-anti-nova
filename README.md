# <project name>

One line: what this repo holds.

## Setup (per clone)

1. Install lefthook and gitleaks, then run `lefthook install`.
2. Commits run gitleaks and shellcheck first.

## Rules

- `main` is protected: changes go through a pull request.
- Only krosch can push or merge to `main`.
- No secrets in git. Keep them in a local `.env` (git-ignored).
