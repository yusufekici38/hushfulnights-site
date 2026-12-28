"""Static site generator for hushfulnights.com.

    .venv/Scripts/python.exe tools/build.py                 # build dist/ as of now
    .venv/Scripts/python.exe tools/build.py --as-of 2027-01-06T00:00:00+03:00

Content:  content/guides/*.md, content/pages/*.md (YAML front matter + Markdown)
Data:     site.yaml (single config), data/products.yaml, data/videos.yaml, data/images.json
Output:   dist/  (GitHub Pages ready: CNAME, .nojekyll, 404.html, sitemap, feed, robots)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import sys
from email.utils import format_datetime
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

sys.path.insert(0, str(Path(__file__).resolve().parent))
import icons  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"

ERRORS: list[str] = []
WARNINGS: list[str] = []


def err(msg: str) -> None:
    ERRORS.append(msg)


def warn(msg: str) -> None:
    WARNINGS.append(msg)


# ------------------------------------------------------------------ loading
def load_yaml(p: Path):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def parse_md(p: Path) -> tuple[dict, str]:
    t = p.read_text(encoding="utf-8").lstrip("\ufeff")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", t, re.S)
    if not m:
        err(f"{p.name}: missing front matter")
        return {}, t
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def to_date(v) -> dt.date:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    return dt.date.fromisoformat(str(v))


def to_dt(v) -> dt.datetime:
    if isinstance(v, dt.datetime):
        d = v
    else:
        d = dt.datetime.fromisoformat(str(v))
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone(dt.timedelta(hours=3)))
    return d


TRT = dt.timezone(dt.timedelta(hours=3))


def human_date(d: dt.date) -> str:
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def iso_stamp(d: dt.date) -> str:
    """Full ISO 8601 timestamp with time zone (Google and Pinterest prefer it to a bare date).
    Guides carry dates only, so they are stamped 09:00 TRT, the same time the RSS feed uses."""
    return dt.datetime.combine(d, dt.time(9, 0), tzinfo=TRT).isoformat()


def page_title(title: str, brand: str, limit: int = 60) -> str:
    """'<title> | Brand' when it fits in ~60 characters (what Google shows before cutting),
    otherwise the title alone: the keyword part matters more than the brand."""
    full = f"{title} | {brand}"
    return full if len(full) <= limit else title


def premiere_label(d: dt.datetime) -> str:
    utc = d.astimezone(dt.timezone.utc)
    hour = utc.strftime("%I").lstrip("0") or "12"
    mins = utc.strftime("%M")
    t = hour + ("" if mins == "00" else ":" + mins) + " " + utc.strftime("%p")
    return f"{utc.strftime('%b')} {utc.day}, {t} UTC"


# ------------------------------------------------------------------ site model
class Site:
    def __init__(self, as_of: dt.datetime):
        self.now = as_of
        self.cfg = load_yaml(ROOT / "site.yaml")
        self.products = load_yaml(ROOT / "data" / "products.yaml")
        self.videos = load_yaml(ROOT / "data" / "videos.yaml")
        self.images = json.loads((ROOT / "data" / "images.json").read_text())
        self.base = self.cfg["base_url"].rstrip("/")
        self.categories = {c["slug"]: c for c in self.cfg["categories"]}
        for key, p in self.products.items():
            p["key"] = key
            p["url"] = f"{self.cfg['amazon_base']}{p['asin']}?tag={self.cfg['amazon_tag']}"
            if p.get("icon") not in icons.ART:
                err(f"product {key}: unknown icon {p.get('icon')}")
            if not isinstance(p.get("facts"), dict) or not p["facts"]:
                err(f"product {key}: needs a 'facts' mapping (id: text)")
        for key, v in self.videos.items():
            v["key"] = key
            v["publish"] = to_dt(v["publish_at"])
            v["public"] = bool(v.get("id")) and v["publish"] <= self.now
            v["scheduled"] = bool(v.get("id")) and not v["public"]
            v["premiere_iso"] = v["publish"].astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            v["premiere_label"] = premiere_label(v["publish"])
            v["coming_label"] = f"{v['publish'].astimezone(TRT).strftime('%B')} {v['publish'].astimezone(TRT).day}"
            v["watch_url"] = f"https://www.youtube.com/watch?v={v['id']}" if v.get("id") else self.cfg["youtube_url"]
            v["anchor"] = f"/watch/#{key}"
            v["coming_short"] = f"{v['publish'].astimezone(TRT).strftime('%b')} {v['publish'].astimezone(TRT).day}"
            if v.get("poster") not in self.images:
                err(f"video {key}: poster image {v.get('poster')} missing")

    def abs(self, path: str) -> str:
        return self.base + path

    def video_for(self, keys: list[str]):
        keys = [k for k in keys if k]
        for k in keys:
            if k not in self.videos:
                err(f"unknown video key {k}")
        vids = [self.videos[k] for k in keys if k in self.videos]
        for v in vids:
            if v["public"]:
                return v
        for v in vids:
            if v["scheduled"]:
                return v
        return None


# ------------------------------------------------------------------ markdown
DIRECTIVE_BLOCK = re.compile(r"^:::(pull|tip|note)[ \t]*\n(.*?)\n:::[ \t]*$", re.S | re.M)
DIRECTIVE_PRODUCT = re.compile(r"^\[\[product\s+([a-z0-9_-]+)\s*(?:\|\s*(.+?))?\]\][ \t]*$", re.M)
DIRECTIVE_SIMPLE = re.compile(r"^\[\[(shortlist|video)\]\][ \t]*$", re.M)


def slugify(value: str, separator: str = "-") -> str:
    value = re.sub(r"<[^>]+>", "", value)
    value = html.unescape(value).lower()
    value = re.sub(r"[^a-z0-9\s-]", "", value)
    value = re.sub(r"[\s-]+", separator, value).strip(separator)
    return ("h-" + value) if value[:1].isdigit() else value   # ids must start with a letter


def md_to_html(text: str) -> str:
    md = markdown.Markdown(
        extensions=["tables", "toc", "attr_list", "sane_lists", "smarty"],
        extension_configs={"toc": {"slugify": slugify, "toc_depth": "2-3"},
                           "smarty": {"smart_angled_quotes": False}},
        output_format="html",
    )
    return md.convert(text)


def inline_md(text: str) -> str:
    h = md_to_html(text)
    return re.sub(r"^<p>(.*)</p>$", r"\1", h.strip(), flags=re.S)


class Renderer:
    def __init__(self, site: Site, env: Environment):
        self.site = site
        self.env = env
        self.macros = env.get_template("partials.html").module

    def paid_anchor(self, url: str, inner: str, cls: str = "paid-link") -> str:
        return (f'<a class="{cls}" href="{html.escape(url)}" rel="sponsored nofollow noopener" target="_blank">'
                f'{inner} <span class="paid">(paid link)</span>'
                f'<span class="sr-only"> (opens Amazon in a new tab)</span></a>')

    def links(self, h: str, where: str) -> str:
        def amazon(m):
            key, inner = m.group(1), m.group(2)
            p = self.site.products.get(key)
            if not p:
                err(f"{where}: unknown amazon:{key}")
                return inner
            return self.paid_anchor(p["url"], inner)

        def guide(m):
            slug = m.group(1)
            if slug not in self.site_guides:
                err(f"{where}: link to unknown guide {slug}")
            return f'<a href="/guides/{slug}/"'

        def watch(m):
            key = m.group(1)
            if key not in self.site.videos:
                err(f"{where}: link to unknown video {key}")
            return f'<a href="/watch/#{key}"'

        def external(m):
            url, inner = m.group(1), m.group(2)
            if "amazon." in url or "amzn." in url:
                err(f"{where}: raw Amazon URL found; use amazon:KEY links")
            return (f'<a href="{url}" rel="noopener" target="_blank">{inner}'
                    f'<span class="sr-only"> (opens in a new tab)</span></a>')

        h = re.sub(r'<a href="amazon:([a-z0-9_-]+)">(.*?)</a>', amazon, h)
        h = re.sub(r'<a href="guide:([a-z0-9-]+)"', guide, h)
        h = re.sub(r'<a href="watch:([a-z0-9-]+)"', watch, h)
        h = re.sub(r'<a href="(https?://[^"]+)">(.*?)</a>', external, h)
        return h

    def card_ctx(self, g: dict, p: dict, index: int) -> dict:
        """Product + this guide's own card copy (cards.<key> in the guide's front matter)."""
        c = (g.get("cards") or {}).get(p["key"]) or {}
        for f in ("pick", "why", "good_for", "consider"):
            if not c.get(f):
                err(f"{g['slug']}: cards.{p['key']} needs '{f}' written for this guide")
        if not 2 <= len(c.get("good_for") or []) <= 3:
            err(f"{g['slug']}: cards.{p['key']}.good_for needs 2-3 items")
        fact_ids = c.get("facts") or list(p["facts"])[:3]
        if len(fact_ids) > 3:
            err(f"{g['slug']}: cards.{p['key']}.facts: at most 3")
        facts = []
        for fid in fact_ids:
            if fid in p["facts"]:
                facts.append(p["facts"][fid])
            else:
                err(f"{g['slug']}: cards.{p['key']}.facts: unknown fact id {fid}")
        return {**p, "index": index, "compact": bool(g.get("compact")), "pick": c.get("pick", p["type"]),
                "why": Markup(self.links(inline_md(c.get("why", "")), g["slug"])),
                "facts_list": facts, "good_for": c.get("good_for") or [],
                "consider": Markup(self.links(inline_md(c.get("consider", "")), g["slug"])),
                "summary_line": c.get("summary") or c.get("pick", "")}

    def guide_body(self, g: dict) -> str:
        text = g["body_md"]
        blocks: list[tuple[str, str]] = []
        cards: list[tuple[str, str]] = []

        def blk(m):
            blocks.append((m.group(1), m.group(2).strip()))
            return f"\n\n<!--HN-block-{len(blocks) - 1}-->\n\n"

        def prod(m):
            cards.append((m.group(1), (m.group(2) or "").strip()))
            return f"\n\n<!--HN-product-{len(cards) - 1}-->\n\n"

        text = DIRECTIVE_BLOCK.sub(blk, text)
        text = DIRECTIVE_PRODUCT.sub(prod, text)
        text = DIRECTIVE_SIMPLE.sub(lambda m: f"\n\n<!--HN-{m.group(1)}-->\n\n", text)
        h = md_to_html(text)

        used = [k for k, _ in cards]
        if used != list(dict.fromkeys(used)):
            err(f"{g['slug']}: a product card appears twice")
        if set(used) != set(g["products"]):
            err(f"{g['slug']}: cards {used} != front matter products {g['products']}")
        g["card_order"] = used
        for tag in ("shortlist", "video"):
            n = h.count(f"<!--HN-{tag}-->")
            if n != 1:
                err(f"{g['slug']}: [[{tag}]] must appear exactly once (found {n})")
        if sum(1 for k, _ in blocks if k == "pull") != 1:
            warn(f"{g['slug']}: expected exactly one pull quote")

        index = {k: i + 1 for i, k in enumerate(used)}
        ctxs = {}
        for i, (key, note) in enumerate(cards):
            p = self.site.products.get(key)
            if not p:
                err(f"{g['slug']}: unknown product {key}")
                continue
            if note:
                err(f"{g['slug']}: move the inline note for {key} into front matter cards.{key}.why")
            c = self.card_ctx(g, p, index[key])
            # a card that sits under an h3 sub-section (e.g. "The question-asker") gets an h4,
            # so the outline stays h2 > h3 > h4 instead of the product looking like a sibling section
            marker = f"<!--HN-product-{i}-->"
            before = h[:h.find(marker)]
            last = [lv for lv, attrs in re.findall(r"<h([23])([^>]*)>", before) if 'id="p-' not in attrs]
            c["hlevel"] = 4 if last and last[-1] == "3" else 3
            ctxs[key] = c
            h = h.replace(marker, str(self.macros.product_card(c)))
        g["cards_ctx"] = [ctxs[k] for k in used if k in ctxs]
        for i, (kind, inner) in enumerate(blocks):
            inner_html = Markup(self.links(md_to_html(inner), g["slug"]))
            h = h.replace(f"<!--HN-block-{i}-->", str(self.macros.block(kind, inner_html)))
        h = h.replace("<!--HN-shortlist-->", str(self.macros.shortlist(g["cards_ctx"], g["toc_items"])))
        h = h.replace("<!--HN-video-->", str(self.macros.video_figure(g["video"], g.get("video_note", ""), "guide")) if g["video"] else "")
        h = self.links(h, g["slug"])
        h = re.sub(r"<table>", '<div class="table-wrap"><table>', h)
        h = h.replace("</table>", "</table></div>")
        return h


# ------------------------------------------------------------------ helpers for templates
def picture_html(site: Site, key: str, alt: str, sizes: str, cls: str = "", loading: str = "lazy",
                 priority: bool = False, pin: dict | None = None) -> Markup:
    im = site.images.get(key)
    if not im:
        err(f"image {key} missing from data/images.json")
        return Markup("")
    ws = im["widths"]
    big = ws[-1]
    width, height = big, round(big * im["ratio"])
    fb = next((w for w in ws if w >= 800), big)

    def ss(ext):
        return ", ".join(f"/assets/img/{key}-{w}.{ext} {w}w" for w in ws)

    attrs = f' class="{cls}"' if cls else ""
    pr = ' fetchpriority="high"' if priority else ""
    ld = "eager" if priority else loading
    extra_attrs = ""
    if pin:
        extra_attrs = "".join(f' data-pin-{k}="{html.escape(str(v))}"' for k, v in pin.items())
    return Markup(
        f'<picture><source type="image/avif" srcset="{ss("avif")}" sizes="{sizes}">'
        f'<source type="image/webp" srcset="{ss("webp")}" sizes="{sizes}">'
        f'<img{attrs} src="/assets/img/{key}-{fb}.jpg" srcset="{ss("jpg")}" sizes="{sizes}" '
        f'width="{width}" height="{height}" alt="{html.escape(alt)}" loading="{ld}" decoding="async"{pr}{extra_attrs}>'
        f'</picture>'
    )


def words_in(h: str) -> int:
    return len(re.findall(r"[A-Za-z0-9’']+", re.sub(r"<[^>]+>", " ", h)))


def ld_json(obj) -> Markup:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    s = s.replace("</", "<\\/")
    return Markup(f'<script type="application/ld+json">{s}</script>')


def fingerprint(src: Path, dest_dir: Path, minify=None) -> str:
    data = src.read_text(encoding="utf-8")
    if minify:
        data = minify(data)
    h = hashlib.sha1(data.encode()).hexdigest()[:10]
    name = f"{src.stem}.{h}{src.suffix}"
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / name).write_text(data, encoding="utf-8")
    return name


def min_css(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([{};,>])\s*", r"\1", s)
    s = re.sub(r":\s+", ":", s)
    s = s.replace(";}", "}")
    return s.strip()


def min_js(s: str) -> str:
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    lines = [ln.strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln)


# ------------------------------------------------------------------ build
def build(as_of: dt.datetime) -> int:
    site = Site(as_of)
    cfg = site.cfg
    env = Environment(
        loader=FileSystemLoader(str(ROOT / "templates")),
        autoescape=select_autoescape(["html", "xml"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals.update(
        site=cfg, products=site.products, videos=site.videos, categories=site.categories,
        art=lambda n, cls="art-icon": Markup(icons.art(n, cls)),
        ui=lambda n, cls="ui-icon": Markup(icons.ui(n, cls)),
        brand_svg=Markup(icons.brand_svg()),
        picture=lambda *a, **k: picture_html(site, *a, **k),
        images=site.images,
        year=as_of.year,
        human_date=human_date,
        ld=ld_json,
    )
    renderer = Renderer(site, env)

    # ---- guides
    guides: dict[str, dict] = {}
    for p in sorted((CONTENT / "guides").glob("*.md")):
        fm, body = parse_md(p)
        slug = fm.get("slug") or p.stem
        if slug != p.stem:
            err(f"{p.name}: slug '{slug}' must match file name")
        for field in ("title", "short_title", "description", "dek", "category", "hero", "hero_alt",
                      "video", "products", "faq", "related", "date", "pin_title", "pin_description", "pin_cta", "cards", "pins"):
            if field not in fm:
                err(f"{p.name}: missing front matter field '{field}'")
        if fm.get("category") not in site.categories:
            err(f"{p.name}: unknown category {fm.get('category')}")
        g = dict(fm)
        g["slug"] = slug
        g["body_md"] = body
        g["url"] = f"/guides/{slug}/"
        g["date"] = to_date(fm.get("date", as_of.date()))
        g["updated"] = to_date(fm.get("updated", g["date"]))
        g["also_in"] = fm.get("also_in") or []
        g["products"] = fm.get("products") or []
        # 3-7 picks; long gift guides may go up to 12, but only with the compact card layout
        max_products = 12 if fm.get("compact") else 7
        if not 3 <= len(g["products"]) <= max_products:
            err(f"{slug}: needs 3-{max_products} products (has {len(g['products'])})"
                + ("" if fm.get("compact") else "; set 'compact: true' for a longer gift guide"))
        g["video"] = site.video_for([fm.get("video"), fm.get("video_fallback")])
        g["hero_video"] = next((v for v in site.videos.values() if v.get("poster") == fm.get("hero")), None)
        if fm.get("hero") == "train-lamp":
            g["hero_video"] = site.videos.get("train-10h")
        g["cat"] = site.categories.get(fm.get("category"), {"name": "?", "slug": "?"})
        if len(fm.get("description", "")) > 165:
            warn(f"{slug}: description is {len(fm['description'])} chars")
        guides[slug] = g
    renderer.site_guides = guides

    order = cfg.get("featured") or []
    for s in order:
        if s not in guides:
            err(f"site.yaml featured: unknown guide {s}")
    ordered = [guides[s] for s in order if s in guides] + sorted(
        [g for s, g in guides.items() if s not in order], key=lambda g: (g["date"], g["slug"]), reverse=True)

    for g in ordered:
        pre = md_to_html(DIRECTIVE_BLOCK.sub("", g["body_md"]))
        g["toc_items"] = [{"id": i, "text": Markup(t)} for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', pre)]
        g["html"] = renderer.guide_body(g)
        g["toc"] = [{"id": i, "text": Markup(t)} for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', g["html"])]
        if [t["id"] for t in g["toc"]] != [t["id"] for t in g["toc_items"]]:
            err(f"{g['slug']}: table of contents mismatch")
        g["page_words"] = words_in(g["html"])
        prose = re.sub(r"\[\[.*?\]\]|:::\w*|[#*|>_`\[\]()-]", " ", g["body_md"])
        g["words"] = len(re.findall(r"[A-Za-z0-9’']+", prose))            # article prose (wordCount)
        # reading time: prose + a short skim allowance for each product card
        g["minutes"] = max(1, round((g["words"] + 60 * len(g["products"])) / cfg["words_per_minute"]))
        g["faq_html"] = [{"q": f["q"], "a": Markup(inline_md(f["a"]))} for f in g.get("faq", [])]
        rel = []
        for s in g.get("related", []):
            if s in guides and s != g["slug"]:
                rel.append(guides[s])
            else:
                err(f"{g['slug']}: related guide {s} not found")
        g["related_guides"] = rel[:3]
        if not 800 <= g["words"] <= 1500:
            warn(f"{g['slug']}: {g['words']} words of prose (target 800-1,500)")

    # every card's copy must be written for its own guide: no identical text across guides
    seen: dict[tuple, str] = {}
    for g in ordered:
        for c in g["cards_ctx"]:
            for field in ("pick", "why", "consider"):
                k = (c["key"], field, str(c[field]).strip().lower())
                if k in seen and seen[k] != g["slug"]:
                    err(f"{g['slug']}: card {c['key']}.{field} is identical to the one in {seen[k]}")
                seen.setdefault(k, g["slug"])
            k = (c["key"], "good_for", tuple(sorted(x.lower() for x in c["good_for"])))
            if k in seen and seen[k] != g["slug"]:
                err(f"{g['slug']}: card {c['key']}.good_for is identical to the one in {seen[k]}")
            seen.setdefault(k, g["slug"])

    for c in site.categories.values():
        c["url"] = f"/guides/{c['slug']}/"
        c["guides"] = [g for g in ordered if g["category"] == c["slug"] or c["slug"] in g["also_in"]]
        if c["slug"] in guides:
            err(f"category slug {c['slug']} collides with a guide slug")

    # ---- clean + assets
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    css_min = min_css((ASSETS / "css" / "site.css").read_text(encoding="utf-8"))
    css_hash = "'sha256-" + __import__("base64").b64encode(hashlib.sha256(css_min.encode()).digest()).decode() + "'"
    js_name = fingerprint(ASSETS / "js" / "site.js", DIST / "assets" / "js", min_js)
    for sub in ("fonts", "img", "pins", "video"):
        if (ASSETS / sub).exists():
            shutil.copytree(ASSETS / sub, DIST / "assets" / sub)
    for f in (ASSETS / "static").iterdir():
        shutil.copy(f, DIST / f.name)
    # CSS is inlined (removes the only render-blocking request); CSP allows it by hash.
    env.globals.update(css_inline=Markup(css_min), css_hash=css_hash, js_src=f"/assets/js/{js_name}")

    org = {
        "@type": "Organization", "@id": site.abs("/#organization"), "name": cfg["name"], "url": site.abs("/"),
        "description": cfg["description"].strip(),
        "logo": {"@type": "ImageObject", "url": site.abs("/icon-512.png"), "width": 512, "height": 512},
        "sameAs": [cfg["youtube_url"], cfg["pinterest_url"]],
    }
    if cfg.get("founded"):
        org["foundingDate"] = str(cfg["founded"])
    website = {"@type": "WebSite", "@id": site.abs("/#website"), "url": site.abs("/"), "name": cfg["name"],
               "description": cfg["description"].strip(), "inLanguage": cfg["language"],
               "publisher": {"@id": site.abs("/#organization")}}

    def graph(*nodes):
        """Every page carries the Organization and WebSite nodes, so the publisher/isPartOf @id
        references resolve on the page itself (validators do not follow @ids across pages)."""
        return [{"@context": "https://schema.org", "@graph": [org, website] + [n for n in nodes if n]}]

    def crumbs(items):
        return {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": site.abs(u)} for i, (n, u) in enumerate(items)]}

    def video_ld(v):
        if not v or not v["public"]:
            return None
        im = site.images[v["poster"]]
        return {"@type": "VideoObject", "name": v["title"], "description": v["summary"].strip(),
                "thumbnailUrl": [site.abs(f"/assets/img/{v['poster']}-{im['widths'][-1]}.jpg")],
                "uploadDate": v["publish"].isoformat(), "duration": v["duration"],
                "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['id']}",
                "url": v["watch_url"], "publisher": {"@id": site.abs("/#organization")}}

    pages_out: list[tuple[str, dt.date]] = []

    def og_image(key):
        im = site.images[key]
        w = 1200 if 1200 in im["widths"] else im["widths"][-1]
        return {"url": site.abs(f"/assets/img/{key}-{w}.jpg"), "width": w, "height": round(w * im["ratio"])}

    def write(path: str, template: str, lastmod: dt.date | None = None, **ctx):
        ctx.setdefault("canonical", site.abs(path))
        ctx.setdefault("og_type", "website")
        ctx.setdefault("og_image", og_image("train-wide"))
        ctx.setdefault("og_image_alt", "Rain on the window of a night train at dusk, a still from a Hushful Nights video")
        ctx.setdefault("has_affiliate", False)
        ctx.setdefault("section", "")
        ctx.setdefault("jsonld", [])
        ctx.setdefault("article_meta", None)
        ctx.setdefault("robots", "index, follow, max-image-preview:large")
        ctx.setdefault("preload_image", None)
        ctx.setdefault("header_overlay", False)
        out = env.get_template(template).render(path=path, **ctx)
        if not ctx["has_affiliate"] and 'rel="sponsored' in out:
            err(f"{path}: has paid links but no disclosure band")
        dest = DIST / path.lstrip("/")
        if path.endswith("/"):
            dest = dest / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(out, encoding="utf-8")
        if lastmod is not None:
            pages_out.append((path, lastmod))

    latest = max(g["updated"] for g in guides.values())
    # sitemap <lastmod> must only move when a page really changes (Google ignores lastmod that
    # churns on every build). Never use the build day: the workflow rebuilds every 6 hours.
    public_video_days = [v["publish"].astimezone(TRT).date() for v in site.videos.values() if v["public"]]
    latest_video = max(public_video_days, default=latest)
    for g in ordered:
        vday = g["video"]["publish"].astimezone(TRT).date() if g["video"] and g["video"]["public"] else g["updated"]
        g["lastmod"] = max(g["updated"], vday)     # a premiere going live swaps the embedded video
    latest_any = max([latest_video] + [g["lastmod"] for g in ordered])

    def collection(name, url, items):
        return {"@type": "CollectionPage", "@id": site.abs(url) + "#page", "name": name, "url": site.abs(url),
                "isPartOf": {"@id": site.abs("/#website")}, "inLanguage": cfg["language"],
                "mainEntity": {"@type": "ItemList", "numberOfItems": len(items), "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "url": site.abs(x["url"]), "name": x["title"]}
                    for i, x in enumerate(items)]}}

    # home
    home_videos = [site.videos[k] for k in ("train-10h", "fireplace-10h", "cabin-10h", "bus-10h", "flight-10h")]
    write("/", "home.html", latest_any, title=cfg.get("home_title") or f"{cfg['name']}: cozy night ambiences and guides",
          description=cfg["description"].strip(), guides=ordered, scene_videos=home_videos,
          header_overlay=True, preload_image="hero-train", jsonld=graph())

    # guides index + categories
    write("/guides/", "guides.html", max(g["lastmod"] for g in ordered),
          title=page_title("Cozy Night-In Guides: Sleep, Reading, Gifts", cfg["name"]),
          description="Calm, practical guides to cozy nights in: bedroom lighting, sleep sounds, reading nooks, "
                      "night-travel sleep kits and cozy Valentine's gifts.",
          guides=ordered, section="guides",
          jsonld=graph(crumbs([("Home", "/"), ("Guides", "/guides/")]), collection("Guides", "/guides/", ordered)))
    for c in site.categories.values():
        cvids = [site.videos[k] for k in c.get("videos", []) if k in site.videos]
        cdesc = (c.get("meta_description") or c["intro"]).strip()
        if len(cdesc) > 160:
            err(f"category {c['slug']}: meta description is {len(cdesc)} chars (max 160, set meta_description)")
        write(c["url"], "category.html", max([g["lastmod"] for g in c["guides"]] or [latest]),
              title=page_title(c.get("seo_title") or f"{c['name']} Guides", cfg["name"]), description=cdesc,
              cat=c, cat_videos=cvids, section="guides",
              og_image=og_image(c.get("image", "train-wide")),
              jsonld=graph(crumbs([("Home", "/"), ("Guides", "/guides/"), (c["name"], c["url"])]),
                           collection(c["name"], c["url"], c["guides"])))

    # guide pages
    for g in ordered:
        pin_url = site.abs(f"/assets/pins/{g['slug']}.jpg")
        hero = og_image(g["hero"])
        article = {
            "@type": "Article", "@id": site.abs(g["url"] + "#article"), "headline": g["title"][:110],
            "description": g["description"],
            "image": [{"@type": "ImageObject", "url": hero["url"], "width": hero["width"], "height": hero["height"]},
                      {"@type": "ImageObject", "url": pin_url, "width": 1000, "height": 1500}],
            "datePublished": iso_stamp(g["date"]), "dateModified": iso_stamp(g["updated"]),
            "author": {"@type": "Organization", "name": cfg["name"], "url": site.abs("/about/")},
            "publisher": {"@id": site.abs("/#organization")},
            "mainEntityOfPage": {"@type": "WebPage", "@id": site.abs(g["url"])},
            "isPartOf": {"@id": site.abs("/#website")},
            "articleSection": g["cat"]["name"], "keywords": ", ".join(g.get("keywords", [])),
            "wordCount": g["words"], "inLanguage": cfg["language"]}
        nodes = [article,
                 crumbs([("Home", "/"), ("Guides", "/guides/"), (g["cat"]["name"], g["cat"]["url"]), (g["short_title"], g["url"])])]
        # FAQPage: Google stopped showing FAQ rich results (May 2026) but still reads the markup to
        # understand the page, and Bing/AI answer engines use it. The Q&A is visible on the page.
        if g.get("faq"):
            nodes.append({"@type": "FAQPage", "@id": site.abs(g["url"] + "#faq"), "mainEntity": [
                {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in g["faq"]]})
        nodes.append(video_ld(g["video"]))
        # No Product / Review / AggregateRating markup on purpose: we have not tested the products,
        # we show no prices or ratings, and Google forbids self-serving or unverified review markup.
        write(g["url"], "guide.html", g["lastmod"], title=page_title(g.get("seo_title") or g["title"], cfg["name"]),
              og_title=g["title"],
              description=g["description"], g=g, has_affiliate=True, section="guides", og_type="article",
              og_image=hero, og_image_alt=g["hero_alt"], preload_image=None,
              article_meta={"published": iso_stamp(g["date"]), "modified": iso_stamp(g["updated"]),
                            "section": g["cat"]["name"], "tags": g.get("keywords", [])},
              jsonld=graph(*nodes))

    # watch
    wvids = list(site.videos.values())
    wvids.sort(key=lambda v: (not v["public"], v["publish"]))
    for v in wvids:
        v["in_guides"] = [g for g in ordered if g["video"] and g["video"]["key"] == v["key"]]
    write("/watch/", "watch.html", max(latest_video, latest),   # videos going public, or guide pairings changing
          title=page_title("10-Hour Sleep Ambience Videos: Rain, Fire, Train", cfg["name"]),
          description="Ten-hour sleep ambiences with no music or talking: a crackling fireplace, rain on a night "
                      "train window, a snowy log cabin, a rainy night bus and a night flight.",
          watch_videos=wvids, section="watch", og_image=og_image("cabin-wide"),
          jsonld=graph(crumbs([("Home", "/"), ("Watch", "/watch/")]), *(video_ld(v) for v in wvids)))

    # static pages
    for p in sorted((CONTENT / "pages").glob("*.md")):
        fm, body = parse_md(p)
        body = env.from_string(body).render(guides=ordered)
        h = renderer.links(md_to_html(body), p.name)
        h = re.sub(r"<table>", '<div class="table-wrap"><table>', h).replace("</table>", "</table></div>")
        url = fm["url"]
        if "updated" not in fm:
            err(f"{p.name}: add an 'updated' date (sitemap lastmod must not follow the build day)")
        write(url, "page.html", to_date(fm.get("updated", latest)), title=page_title(fm.get("seo_title") or fm["title"], cfg["name"]),
              description=fm["description"], page=fm, body=Markup(h), section=fm.get("section", ""),
              jsonld=graph(crumbs([("Home", "/"), (fm["title"], url)]),
                           {"@type": fm.get("schema_type", "WebPage"), "@id": site.abs(url) + "#page", "name": fm["title"],
                            "url": site.abs(url), "inLanguage": cfg["language"],
                            "isPartOf": {"@id": site.abs("/#website")}, "about": {"@id": site.abs("/#organization")}}))

    # 404 (not in sitemap, no canonical: a canonical on an error page points nowhere useful)
    write("/404.html", "404.html", None, title=f"Page not found | {cfg['name']}",
          description="This page drifted off. Find your way back to the guides or the videos.",
          guides=ordered[:3], robots="noindex, follow", canonical=None)

    # ---- feed, sitemap, robots, manifest, CNAME
    items = []
    for g in sorted(ordered, key=lambda g: (g["date"], g["slug"]), reverse=True):
        pub = dt.datetime.combine(g["date"], dt.time(9, 0), tzinfo=TRT)
        pin_abs = site.abs(f"/assets/pins/{g['slug']}.jpg")
        pin_file = DIST / "assets" / "pins" / f"{g['slug']}.jpg"
        pin_len = pin_file.stat().st_size if pin_file.exists() else 0
        items.append(
            "<item>"
            f"<title>{html.escape(g['title'])}</title>"
            f"<link>{site.abs(g['url'])}</link>"
            f"<guid isPermaLink=\"true\">{site.abs(g['url'])}</guid>"
            f"<pubDate>{format_datetime(pub)}</pubDate>"
            f"<category>{html.escape(g['cat']['name'])}</category>"
            f"<description>{html.escape(g['description'])}</description>"
            # the vertical pin image: lets Pinterest's "auto-publish from RSS" and feed readers show it
            f'<enclosure url="{pin_abs}" length="{pin_len}" type="image/jpeg"/>'
            f'<media:content url="{pin_abs}" medium="image" type="image/jpeg" width="1000" height="1500"/>'
            "</item>")
    feed = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/"><channel>'
        f"<title>{html.escape(cfg['name'])} guides</title><link>{site.abs('/')}</link>"
        f"<description>{html.escape(cfg['description'].strip())}</description>"
        f"<language>{cfg['language'].lower()}</language>"
        f"<lastBuildDate>{format_datetime(as_of.astimezone(dt.timezone.utc))}</lastBuildDate>"
        f'<atom:link href="{site.abs("/feed.xml")}" rel="self" type="application/rss+xml"/>'
        + "".join(items) + "</channel></rss>\n")
    (DIST / "feed.xml").write_text(feed, encoding="utf-8")

    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for path, lm in pages_out:
        img = ""
        if path.startswith("/guides/") and path.strip("/").split("/")[-1] in guides:
            g = guides[path.strip("/").split("/")[-1]]
            img = (f"<image:image><image:loc>{og_image(g['hero'])['url']}</image:loc></image:image>"
                   f"<image:image><image:loc>{site.abs('/assets/pins/' + g['slug'] + '.jpg')}</image:loc></image:image>")
        sm.append(f"<url><loc>{site.abs(path)}</loc><lastmod>{lm.isoformat()}</lastmod>{img}</url>")
    sm.append("</urlset>\n")
    (DIST / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {site.abs('/sitemap.xml')}\n", encoding="utf-8")
    manifest = {
        "name": cfg["name"], "short_name": "Hushful", "description": cfg["description"].strip(),
        "start_url": "/", "scope": "/", "display": "standalone", "background_color": "#0a0f1e",
        "theme_color": "#0a0f1e", "lang": cfg["language"],
        "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    }
    (DIST / "site.webmanifest").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    (DIST / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#0b1124"/>'
        f'<g transform="translate(3.2 4.2) scale(.8)"><path fill="#f2b766" d="{icons.crescent_path()}"/>'
        '<circle cx="26.2" cy="5.6" r="1.6" fill="#f7d9a4"/></g></svg>\n', encoding="utf-8")
    (DIST / "CNAME").write_text(cfg["domain"] + "\n", encoding="utf-8")
    # IndexNow (Bing, Yandex, Seznam, Naver, Yep): the key file must sit at the site root.
    # tools/indexnow.py pings changed URLs after each deploy (see .github/workflows/pages.yml).
    key = str(cfg.get("indexnow_key") or "")
    if key:
        if not re.fullmatch(r"[A-Za-z0-9-]{8,128}", key):
            err("site.yaml indexnow_key: 8-128 characters, a-z A-Z 0-9 and '-' only")
        else:
            (DIST / f"{key}.txt").write_text(key, encoding="utf-8")
    (DIST / ".nojekyll").write_text("", encoding="utf-8")

    # ---- report
    print(f"Built {len(pages_out) + 1} pages, {len(guides)} guides -> {DIST}")
    print(f"as of {as_of.isoformat()} | public videos: {[k for k, v in site.videos.items() if v['public']]}")
    for g in ordered:
        print(f"  {g['slug']:40s} {g['words']:5d} words  {g['minutes']} min  video={g['video']['key'] if g['video'] else None}")
    for w in WARNINGS:
        print("WARNING:", w)
    for e in ERRORS:
        print("ERROR:", e)
    return 1 if ERRORS else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--as-of", help="ISO datetime to build as (for premieres)")
    a = ap.parse_args()
    as_of = to_dt(a.as_of) if a.as_of else dt.datetime.now(dt.timezone.utc)
    sys.exit(build(as_of))


if __name__ == "__main__":
    main()
