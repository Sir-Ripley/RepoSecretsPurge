#!/usr/bin/env python3
"""Smoke test: planted secret in history is found, clean repo passes."""
import subprocess, sys, tempfile, pathlib
def run(cmd, cwd): subprocess.run(cmd, cwd=cwd, shell=True, check=True, capture_output=True)
script = pathlib.Path(__file__).parent.parent / "scripts" / "scan_history.py"
with tempfile.TemporaryDirectory() as d:
    run("git init -q && git config user.email t@t.t && git config user.name t", d)
    pathlib.Path(d, "app.py").write_text('k="sk-proj-abcdefghijklmnopqrstuvwxyz0123456789"\n')
    run("git add -A && git commit -qm init", d)
    pathlib.Path(d, "app.py").write_text("clean\n")
    run("git add -A && git commit -qm clean", d)
    r = subprocess.run([sys.executable, str(script), d], capture_output=True, text=True)
    assert r.returncode == 1 and "openai_key" in r.stdout, r.stdout
    assert "abcdefghijklmnopqrstuvwxyz" not in r.stdout, "secret value leaked!"
print("PASS repo-secrets-purge")
