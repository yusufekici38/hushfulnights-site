"""IndexNow pings for hushfulnights.com (Bing, Yandex, Seznam, Naver, Yep; Google does not use IndexNow).

Two steps, run by .github/workflows/pages.yml:

    # before deploy: which URLs are new or changed compared with the live site?
    python tools/indexnow.py diff --out indexnow-urls.txt
    # after deploy: tell the search engines
    python tools/indexnow.py submit --urls-file indexnow-urls.txt

Rules it follows (https://www.indexnow.org/documentation):
  - submit only URLs that were added, changed or removed: "changed" = the sitemap <lastmod> moved
    (guides: front matter `updated`, or a premiere going live) or the URL is new / gone
  - the key lives in site.yaml (indexnow_key); build.py publishes it as /<key>.txt
  - if the live site does not serve the key file yet (first run), every sitemap URL is submitted once
  - `diff --all` submits every URL (manual run from the Actions tab)

Standard library only, so it runs on a bare runner. Exit code is 0 even when an engine refuses,
because a failed ping must never block or fail a deploy.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
ENDPOINT = "https://api.indexnow.org/indexnow"     # shared endpoint, forwarded to all participating engines
UA = "hushfulnights-site-build (IndexNow)"


def config() -> tuple[str, str]:
    """base_url and indexnow_key from site.yaml, read with a regex so PyYAML is not required."""
    text = (ROOT / "site.yaml").read_text(encoding="utf-8")

    def val(key: str) -> str:
        m = re.search(rf"^{key}:\s*\"?([^\"#\s]+)\"?", text, re.M)
        return m.group(1).strip() if m else ""
    return val("base_url").rstrip("/"), val("indexnow_key")


def fetch(url: str, timeout: int = 20) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, TimeoutError, OSError):
        return 0, b""


def sitemap_entries(xml_bytes: bytes) -> dict[str, str]:
    root = ET.fromstring(xml_bytes)
    out = {}
    for u in root.findall("s:url", NS):
        loc = u.findtext("s:loc", default="", namespaces=NS).strip()
        if loc:
            out[loc] = u.findtext("s:lastmod", default="", namespaces=NS).strip()
    return out


def cmd_diff(a) -> int:
    base, key = config()
    new = sitemap_entries((ROOT / "dist" / "sitemap.xml").read_bytes())
    if a.all:
        urls, why = sorted(new), "all URLs requested"
    else:
        key_status, key_body = fetch(f"{base}/{key}.txt") if key else (0, b"")
        status, body = fetch(f"{base}/sitemap.xml")
        if not key:
            urls, why = [], "no indexnow_key in site.yaml"
        elif key_status != 200 or key_body.decode("utf-8", "replace").strip() != key:
            urls, why = sorted(new), "key file not live yet: first IndexNow run, submitting everything"
        elif status != 200 or not body:
            urls, why = [], f"could not read the live sitemap (HTTP {status}); skipping"
        else:
            try:
                old = sitemap_entries(body)
            except ET.ParseError:
                old = {}
            changed = [u for u, lm in new.items() if old.get(u) != lm]
            removed = [u for u in old if u not in new]
            urls, why = sorted(changed + removed), f"{len(changed)} new/changed, {len(removed)} removed"
    Path(a.out).write_text("".join(u + "\n" for u in urls), encoding="utf-8")
    print(f"IndexNow diff: {len(urls)} URL(s) ({why}) -> {a.out}")
    for u in urls:
        print("  ", u)
    return 0


def cmd_submit(a) -> int:
    base, key = config()
    host = re.sub(r"^https?://", "", base).split("/")[0]
    p = Path(a.urls_file)
    urls = [u.strip() for u in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []) if u.strip()]
    urls = [u for u in urls if u.startswith(base + "/")][:10000]
    if not key or not urls:
        print("IndexNow: nothing to submit")
        return 0
    # the key file has to be reachable before the engines check it; Pages can take a minute to switch over
    for _ in range(12):
        st, body = fetch(f"{base}/{key}.txt")
        if st == 200 and body.decode("utf-8", "replace").strip() == key:
            break
        time.sleep(10)
    else:
        print("IndexNow: key file not reachable on the live site; skipping this time")
        return 0
    payload = json.dumps({"host": host, "key": key, "keyLocation": f"{base}/{key}.txt", "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINT, data=payload, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        print(f"IndexNow: request failed: {e}")
        return 0
    meaning = {200: "OK", 202: "accepted (key check pending)", 400: "bad request", 403: "key not valid",
               422: "URLs do not match the host or key", 429: "too many requests"}.get(code, "")
    print(f"IndexNow: submitted {len(urls)} URL(s) -> HTTP {code} {meaning}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("diff", help="compare dist/sitemap.xml with the live sitemap")
    d.add_argument("--out", default="indexnow-urls.txt")
    d.add_argument("--all", action="store_true", help="submit every sitemap URL")
    s = sub.add_parser("submit", help="POST the URL list to IndexNow")
    s.add_argument("--urls-file", default="indexnow-urls.txt")
    a = ap.parse_args()
    sys.exit(cmd_diff(a) if a.cmd == "diff" else cmd_submit(a))


if __name__ == "__main__":
    main()
