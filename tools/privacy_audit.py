"""Read-only privacy audit of reachable Git objects; never print matched values.

The optional local terms file contains one private search term per line.
Do not commit it. The historical notification fixture also supplies candidates
for the known accidentally committed personal names without repeating them.
"""
import argparse
import ast
import re
import subprocess
from collections import Counter
from pathlib import Path

def git(*args):
    return subprocess.check_output(["git", *args])

def historical_terms():
    terms = set()
    target = "tests/test_notifications.py"
    for sha in git("log", "--all", "--format=%H", "--", target).decode().splitlines():
        result = subprocess.run(["git", "show", f"{sha}:{target}"], capture_output=True)
        if result.returncode:
            continue
        try:
            module = ast.parse(result.stdout.decode())
            for fn in ast.walk(module):
                if not isinstance(fn, ast.FunctionDef) or fn.name != "test_grouped_change_added":
                    continue
                for stmt in fn.body:
                    if isinstance(stmt, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "names" for t in stmt.targets):
                        names = ast.literal_eval(stmt.value)
                        terms.update(v for v in names.values() if isinstance(v, str) and v.casefold() not in {"bluey", "bingo", "child", "parent"})
        except (ValueError, SyntaxError, UBlueydeDecodeError, AttributeError):
            continue
    return terms

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terms-file", type=Path)
    args = parser.parse_args()
    terms = historical_terms()
    if args.terms_file:
        terms.update(v.strip() for v in args.terms_file.read_text().splitlines() if v.strip())
    known = re.compile("|".join(re.escape(v) for v in sorted(terms, key=len, reverse=True)), re.I) if terms else None
    patterns = {
        "email_candidate": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
        "credential_candidate": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "private_host_candidate": re.compile(r"https?://[^\s/'\"]+(?:\.local|\.lan|\.internal)\b|\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b", re.I),
        "personal_entity_candidate": re.compile(r"\b(?:calendar\.(?:personal_calendar|personlicher_kalender)|device_tracker\.pixel_|notify\.mobile_app_[A-Za-z0-9_]*(?:pixel|iphone|galaxy)|sensor\.waze_[A-Za-z0-9_]+)", re.I),
    }
    objects = {}
    for line in git("rev-list", "--all", "--objects").decode(errors="replace").splitlines():
        sha, _, path = line.partition(" ")
        objects[sha] = path
    checks = subprocess.check_output(["git", "cat-file", "--batch-check=%(objectname) %(objecttype)"], input=("\n".join(objects)+"\n").encode()).decode().splitlines()
    counts = Counter()
    inspected = 0
    binary = 0
    for line in checks:
        sha, kind = line.split()
        if kind != "blob":
            continue
        raw = git("cat-file", "blob", sha)
        if b"\0" in raw:
            binary += 1
            continue
        try:
            body = raw.decode("utf-8")
        except UBlueydeDecodeError:
            binary += 1
            continue
        inspected += 1
        hits = {}
        if known:
            matches = known.findall(body)
            if matches:
                hits["known_private_term"] = len(matches)
        for label, pattern in patterns.items():
            matches = pattern.findall(body)
            if label == "email_candidate":
                matches = [v for v in matches if not v.lower().endswith(("@users.noreply.github.com", "@example.com", "@example.org", "@example.net")) and v != "icon@2x.png"]
            if matches:
                hits[label] = len(matches)
        if hits:
            counts.update(hits)
            # Do not log paths containing a private term or credential.
            name = objects[sha]
            if known and known.search(name):
                name = "[redacted path]"
            if any(p.search(name) for p in patterns.values()):
                name = "[redacted path]"
            print(f"blob {sha[:12]} {name}: {hits}")
    metadata = git("log", "--all", "--format=%H%x09%ae%x09%ce").decode(errors="replace").splitlines()
    non_noreply = sum(any("@" in email and not email.endswith("@users.noreply.github.com") for email in row.split("\t")[1:]) for row in metadata)
    print(f"Reachable commits: {len(metadata)}; text blobs: {inspected}; binary/unreadable blobs: {binary}")
    print(f"Candidate private terms: {len(terms)}; matches: {dict(counts)}; commits with non-noreply author/committer emails: {non_noreply}")
    print("Review candidates locally. This is not a guarantee of absence, and does not inspect inaccessible GitHub caches, forks or external copies.")

if __name__ == "__main__":
    main()
