"""Checks that the archived 2021 site is served under /2021 by a running Next server.

Usage: python3 test_scripts/test_archive_2021.py [base_url]
The base URL defaults to http://localhost:3000.
"""
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:3000"
ARCHIVE = Path(__file__).resolve().parent.parent / "web" / "public" / "2021"
REF = re.compile(r"""(?:href|src)=["']([^"'#]+)["']|url\(([^)]+)\)|\.load\(["']([^"']+)["']\)|\.open\(`([^`]+)`""")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def status(url):
    try:
        return urllib.request.urlopen(url, timeout=20).status
    except urllib.error.HTTPError as err:
        return err.code


def main():
    failures = []

    # The bare /2021 route must redirect to the real index.html so relative paths resolve.
    opener = urllib.request.build_opener(NoRedirect)
    try:
        opener.open(BASE + "/2021", timeout=20)
        failures.append("/2021 did not redirect")
    except urllib.error.HTTPError as err:
        location = err.headers.get("Location", "")
        if err.code not in (307, 308) or not location.endswith("/2021/index.html"):
            failures.append(f"/2021 gave {err.code} -> {location!r}")

    # Every archived file must be served, and every local reference inside it must resolve within /2021.
    checked = set()
    for path in sorted(ARCHIVE.rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        rel = path.relative_to(ARCHIVE).as_posix()
        page_url = f"{BASE}/2021/{rel}"
        if status(page_url) != 200:
            failures.append(f"{rel} not served")
        if path.suffix not in (".html", ".css", ".js"):
            continue
        # Scripts run in the context of the page that includes them, so their references resolve from the archive root.
        ref_base = f"{BASE}/2021/" if path.suffix == ".js" else page_url
        for match in REF.finditer(path.read_text(errors="replace")):
            ref = next(g for g in match.groups() if g).strip().strip("'\"")
            if re.match(r"^(https?:|//|mailto:|data:)", ref):
                continue
            target = urljoin(ref_base, ref)
            if target in checked:
                continue
            checked.add(target)
            if not target.startswith(f"{BASE}/2021/"):
                failures.append(f"{rel}: {ref} escapes /2021 ({target})")
            elif status(target) != 200:
                failures.append(f"{rel}: {ref} is broken ({target})")

    # The modern site must be unaffected.
    if status(BASE + "/") != 200:
        failures.append("modern home page not served")

    if failures:
        print("FAIL")
        for failure in failures:
            print("  " + failure)
        sys.exit(1)
    print(f"OK: archive served, {len(checked)} local references resolve")


if __name__ == "__main__":
    main()
