# -*- coding: utf-8 -*-
"""Run every reproducible check and write UTF-8 logs into docs/checks/.

Usage:
    python scripts/run_checks.py

Runs, in order:
  1. scripts/validate_doc.py  -> docs/checks/01-validate.log
  2. pytest tests             -> docs/checks/02-pytest.log
  3. scripts/check_links.py   -> docs/checks/03-links.log

Each log ends with a line 'EXIT=<code>'. The runner exits 1 if any step fails,
so a non-zero exit here means the delivery is not reproducible.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKS = os.path.join(ROOT, "docs", "checks")

STEPS = [
    ("01-validate.log", [sys.executable, os.path.join(ROOT, "scripts", "validate_doc.py")]),
    ("02-pytest.log", [sys.executable, "-m", "pytest", "tests", "-q"]),
    ("03-links.log", [sys.executable, os.path.join(ROOT, "scripts", "check_links.py")]),
]


def main():
    if not os.path.isdir(CHECKS):
        os.makedirs(CHECKS, exist_ok=True)
    failed = []
    for name, cmd in STEPS:
        env = dict(os.environ)
        env["PYTHONIOENCODING"] = "utf-8"
        proc = subprocess.run(
            cmd, cwd=ROOT, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        body = proc.stdout.decode("utf-8", "replace")
        path = os.path.join(CHECKS, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
            fh.write("\nEXIT=%d\n" % proc.returncode)
        print("%-16s EXIT=%d" % (name, proc.returncode))
        if proc.returncode != 0:
            failed.append(name)
    print("RESULT: %s" % ("PASS" if not failed else "FAIL " + ", ".join(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
