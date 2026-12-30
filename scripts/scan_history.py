#!/usr/bin/env python3
"""Scan a git repo's full history for leaked secrets. Read-only, redacted output.
Usage: scan_history.py <repo-path> [--json]
Never prints secret values: findings show file, commit, pattern name, and a
redacted preview (first 4 chars + length). Exit 1 if findings, 0 if clean."""
import json, re, subprocess, sys
from pathlib import Path

PATTERNS = [
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("openai_key", re.compile(r"\bsk-(proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("stripe_secret", re.compile(r"\b[sr]k_(live|test)_[A-Za-z0-9]{16,}\b")),
    ("supabase_service", re.compile(r"\bsbp_[a-f0-9]{20,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("generic_assignment", re.compile(r"(?i)\b(api[_-]?key|secret|password|passwd|token)\s*[:=]\s*['\"]([^'\"]{12,})['\"]")),
]
PLACEHOLDER = re.compile(r"(?i)(example|placeholder|your[-_]|xxxx|changeme|dummy|sample|test[-_]?key|REPLACE)")
SECRET_FILES = re.compile(r"(^|/)(\.env(\..*)?|.*\.pem|.*\.key|id_rsa.*|credentials.*|.*secret.*|local\.properties|debug\.keystore)$", re.I)
SAFE_SUFFIX = (".example", ".sample", ".template", ".md")

def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace")

def redact(v):
    return v[:4] + "***(" + str(len(v)) + " chars)"

def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    repo = Path(sys.argv[1]).expanduser()
    as_json = "--json" in sys.argv
    if git(repo, "rev-parse", "--git-dir").returncode != 0:
        print(f"not a git repo: {repo}"); return 2
    findings, seen = [], set()
    # every blob ever committed
    out = git(repo, "rev-list", "--objects", "--all").stdout
    blobs = {}
    for line in out.splitlines():
        parts = line.split(" ", 1)
        if len(parts) == 2 and parts[1]:
            blobs.setdefault(parts[0], parts[1])
    for sha, path in blobs.items():
        if SECRET_FILES.search(path) and not path.endswith(SAFE_SUFFIX):
            key = ("secret_file", path)
            if key not in seen:
                seen.add(key)
                findings.append({"type": "secret_file", "path": path, "blob": sha[:10],
                                 "detail": "secret-shaped file was committed at some point in history"})
        if path.endswith(SAFE_SUFFIX):
            continue
        content = git(repo, "cat-file", "-p", sha).stdout
        if not content or len(content) > 2_000_000:
            continue
        for name, rx in PATTERNS:
            for m in rx.finditer(content):
                value = m.group(2) if name == "generic_assignment" and m.lastindex and m.lastindex >= 2 else m.group(0)
                if PLACEHOLDER.search(value):
                    continue
                key = (name, path, value[:8], len(value))
                if key in seen:
                    continue
                seen.add(key)
                findings.append({"type": name, "path": path, "blob": sha[:10],
                                 "preview": redact(value)})
    # .gitignore audit
    gi = repo / ".gitignore"
    gi_text = gi.read_text(errors="ignore") if gi.exists() else ""
    missing = [p for p in [".env", "*.pem", "*.key", "local.properties", "debug.keystore"]
               if p not in gi_text]
    report = {"repo": str(repo), "blobs_scanned": len(blobs),
              "findings": findings, "gitignore_missing": missing}
    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Scanned {len(blobs)} blobs in {repo} history")
        if not findings:
            print("CLEAN: no secret patterns found in history")
        for f in findings:
            print(f"  [{f['type']}] {f['path']} (blob {f['blob']}) {f.get('preview', f.get('detail',''))}")
        if missing:
            print("gitignore gaps:", ", ".join(missing))
    return 1 if findings else 0

if __name__ == "__main__":
    sys.exit(main())
