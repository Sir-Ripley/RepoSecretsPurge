# Repo Secrets Purge

Find leaked secrets in a git repo's **full history** and remove them
completely — scan, revoke, gitignore, purge, verify.

Deleting a secret from the latest commit does not remove it. It stays in
history, cloneable by anyone, until history is rewritten. Most scanners
stop at finding it. This does the whole job in the only safe order.

## Quick scan

```bash
python3 scripts/scan_history.py /path/to/repo
python3 scripts/scan_history.py /path/to/repo --json
```

Walks every blob ever committed, matches provider key formats (AWS,
GitHub, OpenAI, Anthropic, Google, Slack, Stripe, Supabase, private-key
blocks, JWTs, generic assignments), flags secret-shaped files committed
at any point, and audits `.gitignore` gaps. Output is redacted by design:
pattern, file, preview — never the value. Exit 1 = findings, 0 = clean.

## The full workflow

See [SKILL.md](SKILL.md) — written as an agent skill (Claude Code, Codex,
Cursor, Muse) and readable as a human runbook:

1. **Scan** full history (read-only)
2. **Revoke at the source first** — a committed secret is exposed;
   rewriting history does not un-leak it
3. **Stop the bleeding** — untrack, gitignore, verify HEAD clean
4. **Purge history** with git-filter-repo (explicit approval; destructive)
5. **Verify** — fresh clone, rescan clean, old values dead

## License

Mozilla Public License 2.0. See [LICENSE](LICENSE).
