---
name: repo-secrets-purge
description: Find leaked secrets in a git repo's full history and remove them completely - scan, revoke at source, gitignore, history purge, force-push, verify. Use when a key, token, .env, or keystore was ever committed, even if later deleted.
version: 1.0
---

# Repo Secrets Purge

Deleting a secret from the latest commit does not remove it. It stays in
history, cloneable by anyone, forever, until history is rewritten. This
skill does the whole job in the only safe order. Most tools stop at step 1.

## Safety rules (never break these)

- Never print, paste, or log a secret value. Report pattern name, file,
  and a redacted preview only.
- A secret that was committed is exposed. Revocation at the provider comes
  FIRST, before any history rewrite. Rewriting history does not un-leak it.
- History rewrite + force-push is destructive and affects every clone.
  Get the owner's explicit approval for that step, separately, every time.
- Work on a fresh clone or a backup copy. Never rewrite the only copy.

## Step 1 - Scan the full history (read-only)

Run the bundled scanner against the repo:

```bash
python3 scripts/scan_history.py /path/to/repo
python3 scripts/scan_history.py /path/to/repo --json
```

It walks every blob ever committed (not just HEAD), matches provider key
formats (AWS, GitHub, OpenAI, Anthropic, Google, Slack, Stripe, Supabase,
private-key blocks, JWTs, generic assignments), flags secret-shaped files
(.env, .pem, .key, keystores, local.properties) committed at any point,
skips placeholders and .example files, and audits .gitignore gaps.
Exit 1 means findings, 0 means clean. Output is redacted by design.

Report findings as a names-only list: pattern, file, when it entered
history (`git log --all --oneline -- <path>`). Never show values.

## Step 2 - Revoke at the source (owner's hands)

For each finding, the owner revokes/rotates at the provider dashboard:
API keys, tokens, service-role keys, OAuth secrets. The agent never
receives the old or new values. New values go straight into the vault or
the deployment platform's env vars, never chat, never files.

Do not proceed to purge until the owner confirms each revocation. A purge
without revocation is theater: the leaked value still works.

## Step 3 - Stop the bleeding at HEAD

- Remove secret files from tracking: `git rm --cached <file>`.
- Add the scanner's reported .gitignore gaps (at minimum: `.env`,
  `.env.*` with `!.env.example`, `*.pem`, `*.key`, `local.properties`,
  `debug.keystore`, credential JSON).
- Commit and push this first. Verify HEAD is clean with the scanner's
  file check before rewriting anything.

## Step 4 - Purge history (explicit approval required)

Use git-filter-repo (preferred) on a fresh mirror clone:

```bash
git clone --mirror <repo-url> purge-work
cd purge-work
git filter-repo --invert-paths --path .env --path path/to/key.pem
# or replace values everywhere:
git filter-repo --replace-text replacements.txt   # literal==>REDACTED lines
```

Then force-push all refs:

```bash
git push --force --mirror <repo-url>
```

Warn the owner first: every existing clone and fork still holds the old
history and must re-clone; open PRs against old history break; commit
SHAs all change. On GitHub, cached views and forks may retain objects -
contact GitHub Support to purge cached copies of sensitive data if the
repo was public.

## Step 5 - Verify like you mean it

- Fresh clone of the rewritten repo, run the scanner again: must be CLEAN.
- Confirm the revoked values fail at the provider (owner checks; a 401
  on the old key is the proof).
- Confirm the app still runs on the new values from env/vault.
- Note the date, what was revoked, and that history was rewritten, in the
  repo's security notes - names and dates only, never values.

## Common traps

- "We deleted it in a later commit" - still in history. Scan proves it.
- Rotating without purging leaves the old value findable; purging without
  rotating leaves it usable. Both, in that order.
- `.env.example` with real values copied in. The scanner skips the suffix;
  eyeball examples manually.
- Secrets in CI logs, release artifacts, and Docker layers are separate
  copies. Purge those too.
- A scanner-clean HEAD with a dirty history is the normal case, not proof
  of safety.

## Platform compatibility

macOS, Windows, and Linux. The bundled script is Python 3 standard
library only - no pip installs. On Windows use `python` or `py -3`
instead of `python3`, and quote paths with spaces. Git for Windows
provides the `git` command the scanner needs.

## Package completeness

Everything this skill needs is bundled in the package: SKILL.md, the
script under `scripts/`, and a smoke test under `tests/` you can run
before first use (`python3 tests/test_smoke.py`). No code is downloaded
from outside the package. If a bundled file is missing, stop and report
the incomplete package instead of fetching a substitute.

Only scan and rewrite repositories you own or are authorized to administer.

## Agent and device compatibility

- **Agents:** plain Markdown instructions + Python scripts, so any agent
  that can read files and run shell commands can use this skill (Muse,
  Muse Code, Gemini CLI, Antigravity, Codex-style agents, or a human in
  a terminal). No vendor-specific tool calls are required.
- **Devices/OS:** Windows, macOS, Linux. Python 3.9+, standard library
  only, no pip installs, no admin rights. Windows: `py -3` or `python`;
  macOS/Linux: `python3`.
- **Ease of use:** run `python3 tests/test_smoke.py` first to confirm the
  package works on your machine, then follow the workflow top to bottom.
  Scripts print plain-language results and use exit codes (0 = ok) so
  agents can branch on them.

## Best practices

Revoke at the provider before rewriting history; rotate anything that ever touched the repo; force-push only with team coordination; add pre-commit secret scanning after cleanup.
