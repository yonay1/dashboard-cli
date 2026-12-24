"""Check reachable Git history for common credentials without printing matching data."""
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args])


secret = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[\w-]{24,}"
                    rb"|(?:AKIA|ASIA)[A-Z0-9]{16}|Bearer\s+[\w.=-]{20,}"
                    rb"|(?:api[_-]?key|password|device_code|token|secret)['\"]?\s*[:=]\s*['\"][\w./+=-]{16,}['\"]", re.I)
failed = False
for line in git("rev-list", "--objects", "--all").splitlines():
    oid = line.split()[0].decode("ascii")
    kind = git("cat-file", "-t", oid).strip()
    if kind not in {b"blob", b"commit", b"tag"}:
        continue
    if secret.search(git("cat-file", "-p", oid)):
        print("Possible credential in Git object", oid, file=sys.stderr)
        failed = True
sys.exit(int(failed))
