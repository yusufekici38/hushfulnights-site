"""QA checks for the built site (run after build.py).

    .venv/Scripts/python.exe tools/check.py

Checks every HTML page in dist/ for:
  - broken internal links / images / srcset entries / anchors
  - affiliate links: exact amazon.com/dp/ASIN?tag=<amazon_tag>, rel="sponsored nofollow noopener",
    target=_blank, visible "(paid link)" inside the link, disclosure band above the first link
  - the Amazon Associates sentence in the footer of every page
  - forbidden content (prices, ratings, reviews, best-seller claims, first-person use claims,
    health claims) in visible text
  - <img> width/height/alt, unique ids, heading order, JSON-LD validity, meta basics
Exit code 1 if any error is found.
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote

import yaml

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CFG = yaml.safe_load((ROOT / "site.yaml").read_text(encoding="utf-8"))
TAG = CFG["amazon_tag"]
AMAZON_RE = re.compile(r"^https://www\.amazon\.com/dp/[0-9A-Z]{10}\?tag=" + re.escape(TAG) + r"$")

# phrases that must never appear in visible text (case-insensitive)
FORBIDDEN = [
    r"\$\s?\d", r"\bUSD\b", r"\bprice[ds]?\b", r"\bcheap", r"\bbudget\b", r"\baffordab", r"\bdiscount",
    r"\bon sale\b", r"\bdeals?\b", r"\bunder \$",
    r"\bstars?\b(?! *(?:and|over|above|outside|in the sky|wars))", r"(?<!Reduction )\brating", r"\breviews?\b", r"\bbest[- ]?sell",
    r"#1\b", r"\bnumber one\b", r"\btop[- ]rated\b", r"\bmost popular\b", r"\baward[- ]winning\b",
    r"\bI use\b", r"\bwe use\b", r"\bI tested\b", r"\bwe tested\b", r"\btested\b", r"\bwe tried\b", r"\bI love\b",
    r"\bmy favou?rite\b", r"\bfixed my\b",
    r"\binsomnia\b", r"\banxiety\b", r"\bstress relief\b", r"\bcures?\b", r"\btreat(s|ment|ing)?\b", r"\btherap",
    r"\bmelatonin\b", r"\bcircadian\b", r"\bhormon", r"\bblue light\b", r"\bdeep sleep\b", r"\bheal(s|ing|ed)?\b",
    r"\bdoctor[- ]recommended\b", r"\bstudies show\b", r"\bclinically\b", r"\bsleep quality\b",
]
# policy pages are allowed to *name* the things we never do
POLICY_PAGES = {"about/index.html", "affiliate-disclosure/index.html", "privacy/index.html", "terms/index.html",
                "index.html"}
POLICY_ALLOWED = ("star", "rating", "review", "best", "price", "tested")

errors: list[str] = []
warnings: list[str] = []
indexable: dict[str, tuple[str, str]] = {}      # url -> (title, description) of every indexable page
ISO_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?([+-]\d{2}:\d{2}|Z)$")


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def check_jsonld(where: str, data, page) -> None:
    """Semantic checks on top of 'is it JSON': schema.org context, @id references that resolve
    on the same page, the Article fields Google asks for, no review/rating markup."""
    if data.get("@context") != "https://schema.org":
        errors.append(f"{where}: JSON-LD @context should be https://schema.org")
    nodes = list(walk(data))
    defined = {n["@id"] for n in nodes if "@id" in n and "@type" in n}
    for n in nodes:
        if set(n) == {"@id"} and n["@id"] not in defined:
            errors.append(f"{where}: JSON-LD reference {n['@id']} is not defined on this page")
    types = {}
    for n in nodes:
        t = n.get("@type")
        for t in (t if isinstance(t, list) else [t]):
            if t:
                types.setdefault(t, []).append(n)
    for bad in ("Review", "AggregateRating", "Product", "Offer"):
        if bad in types:
            errors.append(f"{where}: JSON-LD {bad} markup is not allowed (no tested reviews, prices or ratings)")
    for a in types.get("Article", []) + types.get("BlogPosting", []):
        for k in ("headline", "image", "datePublished", "dateModified", "author", "publisher"):
            if not a.get(k):
                errors.append(f"{where}: Article is missing {k}")
        if len(a.get("headline", "")) > 110:
            errors.append(f"{where}: Article headline over 110 chars")
        for k in ("datePublished", "dateModified"):
            if a.get(k) and not ISO_STAMP.match(a[k]):
                errors.append(f"{where}: Article {k} {a[k]!r} needs a time and time zone")
        if page.metas.get("og:type") != "article":
            errors.append(f"{where}: Article markup but og:type is not article")
    for v in types.get("VideoObject", []):
        for k in ("name", "description", "thumbnailUrl", "uploadDate"):
            if not v.get(k):
                errors.append(f"{where}: VideoObject is missing {k}")
    for b in types.get("BreadcrumbList", []):
        pos = [x.get("position") for x in b.get("itemListElement", [])]
        if pos != list(range(1, len(pos) + 1)):
            errors.append(f"{where}: BreadcrumbList positions {pos}")
    if page.metas.get("og:type") == "article" and "Article" not in types:
        errors.append(f"{where}: og:type article but no Article markup")


class Page(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[dict] = []        # <a>
        self.refs: list[str] = []          # src/href/srcset assets
        self.imgs: list[dict] = []
        self.ids: list[str] = []
        self.headings: list[int] = []
        self.text: list[str] = []
        self.stack: list[str] = []
        self.skip = 0                      # inside script/style
        self.cur_a: dict | None = None
        self.metas: dict = {}
        self.title = ""
        self.in_title = False
        self.jsonld: list[str] = []
        self.in_ld = False
        self.pos_band = None
        self.pos_first_paid = None
        self.counter = 0
        self.unbalanced: list[str] = []
        self.canonical: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.counter += 1
        if tag not in self.VOID:
            self.stack.append(tag)
        if "id" in a:
            self.ids.append(a["id"])
        if tag in ("script", "style"):
            self.skip += 1
            if a.get("type") == "application/ld+json":
                self.in_ld = True
                self.jsonld.append("")
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            k = a.get("name") or a.get("property")
            if k:
                self.metas[k] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag == "a":
            self.cur_a = {"href": a.get("href", ""), "rel": a.get("rel", ""), "target": a.get("target", ""),
                          "text": "", "pos": self.counter}
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        if tag == "img":
            self.imgs.append(a)
        if tag == "div" and "disclosure-band" in a.get("class", ""):
            self.pos_band = self.counter
        for attr in ("src", "href", "poster", "data-webm", "data-mp4", "data-pin-media"):
            if attr in a and tag != "a":
                self.refs.append(a[attr])
        if "srcset" in a:
            self.refs += [x.strip().split(" ")[0] for x in a["srcset"].split(",") if x.strip()]
        if "imagesrcset" in a:
            self.refs += [x.strip().split(" ")[0] for x in a["imagesrcset"].split(",") if x.strip()]

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
            self.in_ld = False
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.cur_a is not None:
            self.links.append(self.cur_a)
            if "amazon." in self.cur_a["href"] and self.pos_first_paid is None:
                self.pos_first_paid = self.cur_a["pos"]
            self.cur_a = None
        if tag in self.VOID:
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()
        elif tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.unbalanced.append(self.stack.pop())
            self.stack.pop()
        else:
            self.unbalanced.append("/" + tag)

    def handle_data(self, data):
        if self.in_ld:
            self.jsonld[-1] += data
            return
        if self.skip:
            return
        if self.in_title:
            self.title += data
        self.text.append(data)
        if self.cur_a is not None:
            self.cur_a["text"] += data


def resolve(href: str, page_rel: str) -> Path | None:
    u = urlparse(href)
    if u.scheme or href.startswith("mailto:") or href.startswith("//"):
        return None
    path = unquote(u.path)
    if not path:
        return DIST / page_rel
    if not path.startswith("/"):
        base = "/" + str(Path(page_rel).parent).replace("\\", "/")
        path = base.rstrip("/") + "/" + path
    target = DIST / path.lstrip("/")
    if path.endswith("/"):
        target = target / "index.html"
    return target


VERIFY_FILE = re.compile(r"^google[0-9a-f]{8,}\.html$")


def is_verification_stub(f: Path) -> bool:
    """Search-engine ownership files (Google Search Console HTML file method) are not pages."""
    if f.parent != DIST or not VERIFY_FILE.match(f.name):
        return False
    body = f.read_text(encoding="utf-8", errors="replace").strip()
    return body == f"google-site-verification: {f.name}"


def main() -> int:
    pages = sorted(f for f in DIST.rglob("*.html") if not is_verification_stub(f))
    stubs = [f.name for f in DIST.glob("google*.html") if is_verification_stub(f)]
    if stubs:
        print(f"verification files (skipped as pages): {', '.join(stubs)}")
    parsed: dict[str, Page] = {}
    for f in pages:
        rel = str(f.relative_to(DIST)).replace("\\", "/")
        p = Page()
        p.feed(f.read_text(encoding="utf-8"))
        parsed[rel] = p

    paid_total = 0
    for rel, p in parsed.items():
        where = rel
        # ---- structure
        if p.unbalanced:
            errors.append(f"{where}: unbalanced tags {p.unbalanced[:6]}")
        dup = {i for i in p.ids if p.ids.count(i) > 1}
        if dup:
            errors.append(f"{where}: duplicate ids {sorted(dup)}")
        if p.headings.count(1) != 1:
            errors.append(f"{where}: expected one <h1>, found {p.headings.count(1)}")
        for a, b in zip(p.headings, p.headings[1:]):
            if b > a + 1:
                errors.append(f"{where}: heading level jumps h{a} -> h{b}")
                break
        if not p.title.strip():
            errors.append(f"{where}: empty <title>")
        elif len(p.title) > 70 and rel != "404.html":
            warnings.append(f"{where}: title {len(p.title)} chars")
        d = p.metas.get("description", "")
        if not 50 <= len(d) <= 165:
            warnings.append(f"{where}: meta description {len(d)} chars")
        noindex = "noindex" in p.metas.get("robots", "")
        for k in ("og:title", "og:image", "twitter:card") + (() if noindex else ("og:url",)):
            if k not in p.metas:
                errors.append(f"{where}: missing meta {k}")
        page_url = CFG["base_url"] + "/" + (rel[:-len("index.html")] if rel.endswith("index.html") else rel)
        if not noindex:
            if p.canonical != page_url:
                errors.append(f"{where}: canonical {p.canonical!r} is not the page's own URL {page_url}")
            if p.metas.get("og:url") != page_url:
                errors.append(f"{where}: og:url {p.metas.get('og:url')!r} != {page_url}")
            indexable[page_url] = (p.title.strip(), p.metas.get("description", "").strip())
        if not noindex and len(p.title) > 60:
            warnings.append(f"{where}: <title> is {len(p.title)} chars (Google cuts at ~60)")
        og = p.metas.get("og:image", "")
        if og.startswith(CFG["base_url"]):
            t = DIST / og[len(CFG["base_url"]):].lstrip("/")
            if not t.exists():
                errors.append(f"{where}: og:image file missing {og}")
        for i, blob in enumerate(p.jsonld):
            try:
                data = json.loads(blob)
            except Exception as e:  # noqa: BLE001
                errors.append(f"{where}: JSON-LD #{i} invalid: {e}")
                continue
            check_jsonld(where, data, p)
        # ---- footer disclosure
        visible = " ".join(" ".join(p.text).split())
        if CFG["disclosure_short"].strip() not in visible:
            errors.append(f"{where}: Amazon Associates sentence missing")
        # ---- images
        for im in p.imgs:
            for attr in ("width", "height", "alt"):
                if attr not in im:
                    errors.append(f"{where}: <img {im.get('src')}> missing {attr}")
        # ---- links + assets
        for ref in p.refs:
            t = resolve(ref, rel)
            if t is not None and not t.exists():
                errors.append(f"{where}: missing asset {ref}")
        for ln in p.links:
            href = ln["href"]
            if "amazon." in href or "amzn." in href:
                paid_total += 1
                if not AMAZON_RE.match(href):
                    errors.append(f"{where}: bad Amazon URL {href}")
                rel_set = set(ln["rel"].split())
                if not {"sponsored", "nofollow", "noopener"} <= rel_set:
                    errors.append(f"{where}: Amazon link rel='{ln['rel']}'")
                if ln["target"] != "_blank":
                    errors.append(f"{where}: Amazon link without target=_blank")
                if "(paid link)" not in ln["text"]:
                    errors.append(f"{where}: Amazon link without visible (paid link): {ln['text'][:40]!r}")
                continue
            if href.startswith("#"):
                if href[1:] and href[1:] not in p.ids:
                    errors.append(f"{where}: broken anchor {href}")
                continue
            t = resolve(href, rel)
            if t is None:
                continue
            if not t.exists():
                errors.append(f"{where}: broken link {href}")
                continue
            frag = urlparse(href).fragment
            if frag and t.suffix == ".html":
                tp = parsed.get(str(t.relative_to(DIST)).replace("\\", "/"))
                if tp and frag not in tp.ids:
                    errors.append(f"{where}: broken anchor {href}")
        if p.pos_first_paid is not None:
            if p.pos_band is None or p.pos_band > p.pos_first_paid:
                errors.append(f"{where}: affiliate links but no disclosure band above the first one")
        # ---- forbidden content
        low = visible
        for pat in FORBIDDEN:
            if rel in POLICY_PAGES and any(w in pat for w in POLICY_ALLOWED):
                continue
            for m in re.finditer(pat, low, flags=re.I):
                ctx = low[max(0, m.start() - 50): m.end() + 50]
                errors.append(f"{where}: forbidden phrase /{pat}/ … {ctx} …")

    # ---- sitemap + feed
    try:
        sm = ET.parse(DIST / "sitemap.xml")
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [e.text for e in sm.getroot().findall("s:url/s:loc", ns)]
        for loc in locs:
            t = resolve(loc[len(CFG["base_url"]):], "index.html")
            if not t or not t.exists():
                errors.append(f"sitemap: {loc} has no file")
        print(f"sitemap: {len(locs)} URLs")
        for e in sm.getroot().findall("s:url", ns):
            lm = e.find("s:lastmod", ns)
            if lm is None or not re.match(r"^\d{4}-\d{2}-\d{2}$", lm.text or ""):
                errors.append(f"sitemap: {e.find('s:loc', ns).text} has no valid <lastmod>")
        for url in indexable:
            if url not in locs:
                errors.append(f"sitemap: indexable page {url} is missing")
        for loc in locs:
            if loc not in indexable:
                errors.append(f"sitemap: {loc} is not an indexable page (noindex or not built)")
    except ET.ParseError as e:
        errors.append(f"sitemap.xml invalid XML: {e}")
    for i, label in ((0, "title"), (1, "meta description")):
        seen: dict[str, str] = {}
        for url, vals in indexable.items():
            if vals[i] in seen:
                errors.append(f"duplicate {label} on {url} and {seen[vals[i]]}: {vals[i]!r}")
            seen.setdefault(vals[i], url)
    key = str(CFG.get("indexnow_key") or "")
    if key and (not (DIST / f"{key}.txt").exists() or (DIST / f"{key}.txt").read_text().strip() != key):
        errors.append("IndexNow key file missing or wrong in dist/")
    robots = (DIST / "robots.txt").read_text(encoding="utf-8") if (DIST / "robots.txt").exists() else ""
    if f"Sitemap: {CFG['base_url']}/sitemap.xml" not in robots:
        errors.append("robots.txt does not point to the sitemap")
    if re.search(r"(?im)^disallow:\s*/\s*$", robots):
        errors.append("robots.txt blocks the whole site")
    try:
        feed = ET.parse(DIST / "feed.xml")
        print(f"feed: {len(feed.getroot().findall('channel/item'))} items")
    except ET.ParseError as e:
        errors.append(f"feed.xml invalid XML: {e}")
    for f in ("CNAME", ".nojekyll", "robots.txt", "site.webmanifest", "favicon.ico", "favicon.svg",
              "apple-touch-icon.png", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "404.html"):
        if not (DIST / f).exists():
            errors.append(f"missing {f}")
    if (DIST / "CNAME").exists() and (DIST / "CNAME").read_text().strip() != CFG["domain"]:
        errors.append("CNAME does not match domain")

    print(f"pages: {len(parsed)}, affiliate links: {paid_total}")
    for w in warnings:
        print("WARNING:", w)
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
