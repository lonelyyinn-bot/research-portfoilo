"""Post-build validation and SEO audit.

Every check reads the generated files in dist/ (not the in-memory model),
so it verifies what visitors and crawlers actually receive.
"""

import json
import re
from collections import Counter
from html.parser import HTMLParser

from . import seo
from .text import ordinal

HIDING_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?![.\d])|"
                          r"font-size\s*:\s*0(?![.\d])|text-indent\s*:\s*-\d|"
                          r"(?:left|top|right)\s*:\s*-\d{3,}|clip\s*:\s*rect\(\s*0", re.I)


class PageParser(HTMLParser):
    """Collects metadata, visible text, links, ids, tables and JSON-LD."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.meta = {}
        self.canonical = None
        self.jsonld = []
        self.jsonld_errors = []
        self.links = []            # (href, text)
        self.ids = set()
        self.h1 = []
        self.h2 = []
        self.text = []
        self.scripts = []          # (src, type)
        self.hidden = []           # (tag, attrs) that hide content
        self.tables = []           # list of tables: list of rows: list of cells
        self.table_parts = []      # per table: set of "caption", "thead", "tbody"
        self.breadcrumbs = []      # (text, href or None)
        self.nofollow = []         # hrefs of links with rel="nofollow"
        self.head_links = []       # (rel, href) of <link> elements
        self.brand = None          # text of the header brand link
        self._stack = []
        self._capture = None
        self._buf = []
        self._anchor = None
        self._cell = None
        self._in_head = False
        self._skip = 0
        self._crumbs = False
        self._crumb = None

    # -- helpers --------------------------------------------------------
    BLOCKS = {"p", "li", "td", "th", "tr", "h1", "h2", "h3", "div", "section", "article", "header",
              "footer", "nav", "caption", "table", "ul", "ol", "main", "br", "dd", "dt"}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.BLOCKS:
            self.text.append(" ")
        if tag not in ("meta", "link", "br", "img", "input", "hr", "wbr"):
            self._stack.append(tag)
        if "id" in a:
            self.ids.add(a["id"])
        if "hidden" in a or HIDING_STYLE.search(a.get("style", "") or ""):
            self.hidden.append((tag, a))
        if tag == "head":
            self._in_head = True
        elif tag == "title":
            self._capture, self._buf = "title", []
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link":
            self.head_links.append((a.get("rel"), a.get("href")))
            if a.get("rel") == "canonical":
                self.canonical = a.get("href")
        elif tag == "script":
            self.scripts.append((a.get("src"), a.get("type")))
            if a.get("type") == "application/ld+json":
                self._capture, self._buf = "ld", []
            else:
                self._skip += 1
        elif tag == "style":
            self._skip += 1
        elif tag == "h1":
            self.h1.append("")
        elif tag == "h2":
            self.h2.append("")
        elif tag == "a":
            self._anchor = [a.get("href"), []]
            if "nofollow" in (a.get("rel") or "").split():
                self.nofollow.append(a.get("href"))
            if "brand" in (a.get("class") or "").split():
                self._brand = True
        elif tag == "table":
            self.tables.append([])
            self.table_parts.append(set())
        elif tag in ("caption", "thead", "tbody") and self.table_parts:
            self.table_parts[-1].add(tag)
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in ("td", "th") and self.tables and self.tables[-1]:
            self._cell = {"tag": tag, "class": a.get("class", ""), "text": [], "links": []}
            self.tables[-1][-1].append(self._cell)
        elif tag == "nav" and "breadcrumbs" in (a.get("class") or ""):
            self._crumbs = True
        elif tag == "li" and self._crumbs:
            self._crumb = [[], None]
            self.breadcrumbs.append(self._crumb)

    def handle_endtag(self, tag):
        if tag in self.BLOCKS:
            self.text.append(" ")
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
        if tag == "head":
            self._in_head = False
        elif tag == "title" and self._capture == "title":
            self.title = "".join(self._buf)
            self._capture = None
        elif tag == "script":
            if self._capture == "ld":
                raw = "".join(self._buf)
                try:
                    self.jsonld.append(json.loads(raw))
                except ValueError as exc:
                    self.jsonld_errors.append(str(exc))
                self._capture = None
            elif self._skip:
                self._skip -= 1
        elif tag == "style" and self._skip:
            self._skip -= 1
        elif tag == "a" and self._anchor:
            href, parts = self._anchor
            text = " ".join("".join(parts).split())
            self.links.append((href, text))
            if getattr(self, "_brand", False):
                self.brand = text
                self._brand = False
            if self._cell is not None:
                self._cell["links"].append((href, text))
            if self._crumb is not None:
                self._crumb[1] = href
            self._anchor = None
        elif tag in ("td", "th"):
            if self._cell is not None:
                self._cell["text"] = " ".join("".join(self._cell["text"]).split())
            self._cell = None
        elif tag == "li" and self._crumb is not None:
            self._crumb[0] = " ".join("".join(self._crumb[0]).split())
            self._crumb = None
        elif tag == "nav" and self._crumbs:
            self._crumbs = False

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)
            return
        if self._in_head or self._skip:
            return
        self.text.append(data)
        if self._stack and self._stack[-1] == "h1" or "h1" in self._stack:
            self.h1[-1] += data
        if "h2" in self._stack and self.h2:
            self.h2[-1] += data
        if self._anchor:
            self._anchor[1].append(data)
        if self._cell is not None:
            self._cell["text"].append(data)
        if self._crumb is not None:
            self._crumb[0].append(data)

    @property
    def visible_text(self):
        return " ".join("".join(self.text).split())


def parse(path):
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.h1 = [" ".join(h.split()) for h in parser.h1]
    parser.h2 = [" ".join(h.split()) for h in parser.h2]
    return parser


def md(text):
    """Escape text for a Markdown table cell."""
    return str(text or "").replace("|", "\\|").replace("\n", " ")


class Audit:
    def __init__(self):
        self.checks = []   # (name, ok, detail)

    def check(self, name, ok, detail=""):
        self.checks.append((name, bool(ok), detail))
        return ok

    @property
    def failures(self):
        return [c for c in self.checks if not c[1]]




# Phrases that must never appear in visible text: the site shows the results
# only, without disclaimers or notes about the source file.
DISCLAIMER_PHRASES = ["source workbook", "as recorded in the", "not affiliated", "disclaimer",
                      "not an official", "listed alphabetically"]
FORBIDDEN_TYPES = {"ProfilePage", "Review", "AggregateRating", "FAQPage"}


def _types(data):
    """Every @type in a JSON-LD object, nested ones included."""
    found = []
    if isinstance(data, dict):
        kind = data.get("@type")
        if kind:
            found.extend(kind if isinstance(kind, list) else [kind])
        for value in data.values():
            found.extend(_types(value))
    elif isinstance(data, list):
        for value in data:
            found.extend(_types(value))
    return found


def title_core(title):
    """The part of a title that names the page ('Craig Vishwesh', 'Students A–Z')."""
    for sep in (" | ", " — ", ": "):
        title = title.split(sep)[0]
    return title


def validate(builder, model, cfg, aliases):
    out = builder.out
    site = builder.site_url
    audit = Audit()
    pages = builder.pages
    parsed = {}
    for page in pages:
        parsed[page.path] = parse(out / page.output_file)
    indexable = [p for p in pages if p.indexable]

    def absolute(path):
        return site + path

    # 1. Per-page metadata ----------------------------------------------------
    problems = []
    for page in indexable:
        doc = parsed[page.path]
        expected = absolute(page.path)
        issues = []
        if not doc.title.strip():
            issues.append("no title")
        if not doc.meta.get("description"):
            issues.append("no description")
        if doc.meta.get("robots") != "index,follow":
            issues.append(f"robots={doc.meta.get('robots')!r}")
        if doc.canonical != expected:
            issues.append(f"canonical={doc.canonical!r}")
        for key in ("og:title", "og:description", "og:url", "og:type", "twitter:card"):
            if not doc.meta.get(key):
                issues.append(f"no {key}")
        if doc.meta.get("og:url") != expected:
            issues.append("og:url differs from canonical")
        if len(doc.h1) != 1:
            issues.append(f"{len(doc.h1)} h1 elements")
        if doc.jsonld_errors:
            issues.append(f"invalid JSON-LD: {doc.jsonld_errors}")
        if page.path != "/":
            crumbs = [d for d in doc.jsonld if d.get("@type") == "BreadcrumbList"]
            if len(crumbs) != 1:
                issues.append("missing BreadcrumbList JSON-LD")
            else:
                ld_items = [(i["name"], i["item"]) for i in crumbs[0]["itemListElement"]]
                visible = [(text, absolute(href) if href else expected) for text, href in doc.breadcrumbs]
                if ld_items != visible:
                    issues.append("BreadcrumbList JSON-LD does not match visible breadcrumbs")
        if issues:
            problems.append(f"{page.path}: {', '.join(issues)}")
    audit.check("Every indexable page has title, description, canonical, index,follow robots, "
                "OpenGraph/Twitter tags, one H1 and matching BreadcrumbList JSON-LD",
                not problems, "; ".join(problems[:20]))

    # 2. Uniqueness, length and relevance of titles and descriptions --------------
    for label, getter in (("title", lambda d: d.title), ("meta description", lambda d: d.meta.get("description")),
                          ("canonical URL", lambda d: d.canonical)):
        counts = Counter(getter(parsed[p.path]) for p in indexable)
        dupes = [v for v, c in counts.items() if c > 1]
        audit.check(f"No two pages share a {label}", not dupes, "; ".join(map(str, dupes[:10])))
    long_titles = [f"{p.path} ({len(parsed[p.path].title)})" for p in indexable if len(parsed[p.path].title) > 100]
    audit.check("No title is longer than 100 characters", not long_titles, "; ".join(long_titles[:10]))
    long_descriptions = [f"{p.path} ({len(parsed[p.path].meta.get('description', ''))})" for p in indexable
                         if len(parsed[p.path].meta.get("description", "")) > 160]
    audit.check("Every meta description is at most 160 characters (shown in full in search results)",
                not long_descriptions, "; ".join(long_descriptions[:10]))
    def matches(doc):
        title, text = doc.title.casefold(), doc.visible_text.casefold()
        return title_core(doc.title).casefold() in text or any(h.casefold() in title for h in doc.h1)
    mismatched = [p.path for p in indexable if not matches(parsed[p.path])]
    audit.check("Every title names something shown on its page (title matches content)", not mismatched,
                "; ".join(mismatched[:10]))

    # 3. Links --------------------------------------------------------------------
    ids_by_path = {page.path: parsed[page.path].ids for page in pages}
    broken, query_links, external, nofollow = [], [], Counter(), []
    asset_paths = {url for url in builder.assets.values()}
    for page in pages:
        doc = parsed[page.path]
        nofollow.extend(f"{page.path}: {href}" for href in doc.nofollow)
        for href, _ in doc.links:
            if not href:
                broken.append(f"{page.path}: empty href")
                continue
            if href.startswith(("http://", "https://")):
                external[href] += 1
                continue
            if href.startswith("#"):
                if href[1:] not in doc.ids:
                    broken.append(f"{page.path}: missing anchor {href}")
                continue
            if "?" in href:
                query_links.append(f"{page.path}: {href}")
            path, _, fragment = href.partition("#")
            if path in ids_by_path:
                if fragment and fragment not in ids_by_path[path]:
                    broken.append(f"{page.path}: missing anchor {href}")
            elif path not in asset_paths and not (out / path.lstrip("/")).is_file():
                broken.append(f"{page.path}: {href}")
    audit.check("No broken internal links or anchors", not broken, "; ".join(broken[:20]))
    audit.check("No query-string links (no duplicate query-string pages)", not query_links,
                "; ".join(query_links[:10]))
    audit.check("External links are plain links (no nofollow)", not nofollow, "; ".join(nofollow[:10]))

    # 4. Sitemaps and robots -----------------------------------------------------
    index = (out / "sitemap.xml").read_text(encoding="utf-8")
    children = re.findall(r"<loc>(.*?)</loc>", index)
    locs = []
    for child in children:
        path = out / child[len(site):].lstrip("/")
        locs.extend(re.findall(r"<loc>(.*?)</loc>", path.read_text(encoding="utf-8")) if path.exists() else [])
    expected_locs = {absolute(p.path) for p in indexable}
    audit.check("sitemap.xml is a sitemap index of the static, results, people and schools sitemaps",
                "<sitemapindex" in index and children == [absolute(f"/sitemap-{n}.xml") for n in
                                                         ("static", "results", "people", "schools")])
    audit.check("The sitemaps list exactly the indexable pages, once each",
                set(locs) == expected_locs and len(locs) == len(set(locs)),
                f"{len(locs)} URLs; missing {sorted(expected_locs - set(locs))[:5]}; "
                f"extra {sorted(set(locs) - expected_locs)[:5]}")
    all_maps = index + "".join((out / c[len(site):].lstrip("/")).read_text(encoding="utf-8") for c in children
                               if (out / c[len(site):].lstrip("/")).exists())
    audit.check("Sitemaps have no priority/changefreq values", "<priority>" not in all_maps and
                "<changefreq>" not in all_maps)
    robots = (out / "robots.txt").read_text(encoding="utf-8")
    audit.check("robots.txt allows crawling and points to the sitemap",
                f"Sitemap: {absolute('/sitemap.xml')}" in robots and "Disallow: /\n" not in robots)
    for key in cfg.KEY_PAGES:
        page = next((p for p in pages if p.path == key), None)
        audit.check(f"Key page {key} exists, is indexable and is in the sitemaps",
                    page and page.indexable and absolute(key) in locs)
    not_found = parsed.get("/404.html")
    audit.check("404.html exists, is noindex and is not in the sitemaps",
                not_found and not_found.meta.get("robots", "").startswith("noindex")
                and absolute("/404.html") not in locs)

    # 5. Hidden content, disclaimers and JavaScript --------------------------------
    hidden = [f"{p.path}: <{t}>" for p in pages for t, _ in parsed[p.path].hidden]
    audit.check("No hidden elements or inline hiding styles in any page", not hidden, "; ".join(hidden[:10]))
    css = "".join((out / url.lstrip("/")).read_text(encoding="utf-8")
                  for url in builder.assets.values() if url.endswith(".css"))
    audit.check("Stylesheet has no content-hiding rules", not HIDING_STYLE.search(css))
    disclaimers = [f"{p.path}: “{phrase}”" for p in pages for phrase in DISCLAIMER_PHRASES
                   if phrase in parsed[p.path].visible_text.casefold()]
    audit.check("No disclaimers or notes about the source file in visible text", not disclaimers,
                "; ".join(disclaimers[:10]))
    bad_scripts = [f"{p.path}: {src or type_}" for p in pages for src, type_ in parsed[p.path].scripts
                   if not (type_ == "application/ld+json" or (src and src == builder.assets["search.js"]))]
    audit.check("Only JSON-LD and the deferred search script are used (no inline JavaScript)",
                not bad_scripts, "; ".join(bad_scripts[:10]))
    table_problems = []
    for page in pages:
        if page.kind in ("year", "person", "school"):
            rows = [r for r in parsed[page.path].tables[0] if r and r[0]["tag"] == "td"]
            expected = page.entity.results
            if len(rows) != len(expected):
                table_problems.append(page.path)
    audit.check("Results tables are complete in the static HTML (no JavaScript needed)",
                not table_problems, "; ".join(table_problems[:10]))

    # 6. Workbook order and values ---------------------------------------------------
    order_problems = []
    for page in pages:
        if page.kind != "year":
            continue
        oy = page.entity
        rows = [r for r in parsed[page.path].tables[0] if r and r[0]["tag"] == "td"]
        shown = [(row[0]["text"], row[1]["text"], row[2]["text"], row[3]["text"]) for row in rows]
        recorded = [(str(r.rank), r.name, r.school_text, r.award)
                    for r in sorted(oy.results, key=lambda r: r.raw.row)]
        if shown != recorded:
            order_problems.append(page.path)
    audit.check("Every results table shows the workbook's rows in the workbook's order, with ranks, names, "
                "schools and awards exactly as recorded", not order_problems, "; ".join(order_problems[:10]))
    semantic = [f"{p.path} (table {i + 1})" for p in pages for i, parts in enumerate(parsed[p.path].table_parts)
                if parts != {"caption", "thead", "tbody"}]
    audit.check("Every table has a caption, thead and tbody", not semantic, "; ".join(semantic[:10]))

    # 7. Every name and school in tables is linked -------------------------------
    unlinked = []
    placeholders_people = set(aliases.NON_PERSON_NAMES)
    placeholders_schools = set(aliases.NON_SCHOOL_VALUES) | {"—"}
    for page in pages:
        for table in parsed[page.path].tables:
            for row in table:
                for cell in row:
                    classes = cell["class"].split()
                    if "name" in classes and not cell["links"] and cell["text"] not in placeholders_people:
                        unlinked.append(f"{page.path}: name {cell['text']!r}")
                    if "school" in classes and not cell["links"] and cell["text"] not in placeholders_schools:
                        unlinked.append(f"{page.path}: school {cell['text']!r}")
    audit.check("Every person name and school in every table links to its profile",
                not unlinked, "; ".join(unlinked[:10]))

    # 8. Site name, header, tabs, favicons, structured data ----------------------------
    brand = getattr(cfg, "BRAND_TEXT", cfg.SITE_NAME)
    bad_brand = [p.path for p in pages if parsed[p.path].brand != brand]
    audit.check(f"Every page shows “{brand}” as the site title in the header", not bad_brand,
                "; ".join(bad_brand[:10]))
    bad_name = [p.path for p in pages if parsed[p.path].meta.get("og:site_name") != cfg.SITE_NAME]
    audit.check(f"og:site_name is “{cfg.SITE_NAME}” on every page", not bad_name, "; ".join(bad_name[:10]))
    tabs = [(label, url) for _, label, url in builder.nav]
    top_board = max((b.year for b in model.boards if b.year), default=None)
    wanted = [(f"Top Students {top_board}", f"/leaderboard/{top_board}/"),
              (f"Top Schools {top_board}", f"/leaderboard/{top_board}/schools/")] if top_board else []
    missing_tabs = [p.path for p in pages if not all((url, label) in parsed[p.path].links for label, url in tabs)]
    audit.check(f"Every page has the tabs {', '.join(label for label, _ in tabs)}",
                all(t in tabs for t in wanted) and not missing_tabs, "; ".join(missing_tabs[:10]))
    home = parsed["/"]
    website = [d for d in home.jsonld if d.get("@type") == "WebSite"]
    alternate = list(getattr(cfg, "SITE_ALTERNATE_NAMES", []))
    audit.check(f"Home page WebSite JSON-LD names the site “{cfg.SITE_NAME}” (alternate name "
                f"{', '.join(alternate) or 'none'})",
                len(website) == 1 and website[0].get("name") == cfg.SITE_NAME
                and website[0].get("url") == absolute("/")
                and (not alternate or website[0].get("alternateName") in (alternate[0], alternate)))
    forbidden = [f"{p.path}: {t}" for p in pages for d in parsed[p.path].jsonld for t in _types(d)
                 if t in FORBIDDEN_TYPES]
    audit.check("No ProfilePage, Review, AggregateRating or FAQPage structured data", not forbidden,
                "; ".join(forbidden[:10]))
    icons = {("icon", "/favicon.ico"), ("icon", "/favicon.svg"), ("apple-touch-icon", "/apple-touch-icon.png")}
    no_icons = [p.path for p in pages if not icons <= set(parsed[p.path].head_links)]
    audit.check("Every page links the favicon (ICO, SVG) and Apple touch icon, and the files exist",
                not no_icons and all((out / href.lstrip("/")).is_file() for _, href in icons),
                "; ".join(no_icons[:10]))

    # 9. Official results links, year navigation and year hubs ----------------------
    missing_official = []
    for o in model.olympiads:
        if not o.official_url:
            continue
        for path in [o.url] + [oy.url for oy in o.year_pages] + ["/"]:
            if o.official_url not in [h for h, _ in parsed[path].links]:
                missing_official.append(f"{path}: {o.abbr}")
    audit.check("The home page, every olympiad page and every olympiad year page link to the olympiad's "
                "official results page", not missing_official, "; ".join(missing_official[:10]))
    nav_problems = []
    for o in model.olympiads:
        landing = {h for h, _ in parsed[o.url].links}
        nav_problems += [f"{o.url} -> {oy.year}" for oy in o.year_pages if oy.url not in landing]
        for oy in o.year_pages:
            links = {h for h, _ in parsed[oy.url].links}
            nav_problems += [f"{oy.url} -> {x.year}" for x in o.year_pages if x is not oy and x.url not in links]
    audit.check("Every olympiad page links to all of its years, and every year page links to every other year",
                not nav_problems, "; ".join(nav_problems[:10]))
    hub_problems = []
    results_links = {h for h, _ in parsed["/results/"].links}
    for year, year_pages in builder.year_pages.items():
        target = builder.year_url(year)
        if target not in results_links:
            hub_problems.append(f"/results/ -> {year}")
        hub = builder.hub_url(year)
        if not hub:
            continue
        links = {h for h, _ in parsed[hub].links}
        hub_problems += [f"{hub} -> {oy.url}" for oy in year_pages if oy.url not in links]
        hub_problems += [f"{oy.url} -> {hub}" for oy in year_pages if hub not in {h for h, _ in parsed[oy.url].links}]
        board = model.board("people", year)
        if board and board.url not in links:
            hub_problems.append(f"{hub} -> {board.url}")
    audit.check(f"/results/ links every year; each of the {len(builder.hubs)} year pages links to all of that "
                "year's olympiad results (and leaderboard) and is linked back from them", not hub_problems,
                "; ".join(hub_problems[:10]))
    hub_2026 = parsed.get("/results/2026/")
    if hub_2026:
        audit.check("/results/2026/ title and H1 are exactly as specified",
                    hub_2026.title == "Canadian Olympiad Results 2026 — CMO, CPhO, CCO, CBO, CEO & CAAO"
                    and hub_2026.h1 == ["Canadian Olympiad Results 2026"])

    # 10. Redirect aliases ---------------------------------------------------------
    redirects = (out / "_redirects").read_text(encoding="utf-8")
    alias_problems = []
    for source, target, prefix in builder.rules:
        if (out / source.lstrip("/") / "index.html").exists():
            alias_problems.append(f"page generated at alias {source}")
        if f"{source} {target} 301" not in redirects:
            alias_problems.append(f"no 301 rule for {source}")
        if prefix and f"{source}* {target}:splat 301" not in redirects:
            alias_problems.append(f"no prefix rule for {source}*")
    for alias in ("/olympiads/cpho/2026/", "/olympiads/cap-prize-exam/2026/",
                  "/olympiads/cap-high-school-prize-exam/2026/", "/canadian-physics-olympiad-2026/",
                  "/students/craig-vishwesh/", "/people/c-vishwesh/", "/people/craig-vishwesh-2/"):
        if (out / alias.lstrip("/") / "index.html").exists():
            alias_problems.append(f"duplicate page at {alias}")
    if "/students/* /people/:splat 301" not in redirects:
        alias_problems.append("no /students/* -> /people/:splat rule")
    audit.check("Alias URLs are 301 redirects, not duplicate indexable pages (incl. /students/* -> /people/*)",
                not alias_problems, "; ".join(alias_problems))

    # 11. Priority students ---------------------------------------------------------
    priority_rows = _priority_checks(audit, builder, model, cfg, parsed, absolute)

    # 12. CPhO 2026 / Craig specifics ---------------------------------------------
    specifics = _specific_checks(audit, builder, model, cfg, parsed, absolute)

    # 13. Overall-leaderboard top N ----------------------------------------------------
    specifics["featured"] = _featured_checks(audit, builder, model, cfg, parsed, absolute)

    # 14. Every student and every school: one page each, same pattern ----------------
    specifics["everyone"] = _everyone_checks(audit, builder, model, cfg, aliases, parsed, absolute)

    specifics["title_lengths"] = Counter(
        "≤ 60" if len(parsed[p.path].title) <= 60 else "61–70" if len(parsed[p.path].title) <= 70
        else "71–80" if len(parsed[p.path].title) <= 80 else "81–100" for p in indexable)
    specifics["description_lengths"] = [len(parsed[p.path].meta.get("description", "")) for p in indexable]
    return audit, priority_rows, specifics, dict(external=external, parsed=parsed, locs=locs)


def _profile_links_back(doc, url):
    return any(href == url for href, _ in doc.links)


def _person_entity(doc):
    """The Person main entity of a profile's WebPage JSON-LD (or None)."""
    pages = [d for d in doc.jsonld if d.get("@type") == "WebPage"]
    if len(pages) != 1:
        return None, None
    entity = pages[0].get("mainEntity")
    return pages[0], entity if isinstance(entity, dict) and entity.get("@type") == "Person" else None


def _priority_checks(audit, builder, model, cfg, parsed, absolute):
    rows = []
    problems = []
    for person in model.priority_people:
        doc = parsed[person.url]
        primary = person.priority.primary
        oy = primary.oy
        year_doc = parsed[oy.url]
        results_url_links = [href for href, _ in year_doc.links]
        text = doc.visible_text
        page_ld, entity = _person_entity(doc)
        ld_ok = False
        if entity:
            aff = entity.get("affiliation", [])
            aff = [aff] if isinstance(aff, dict) else aff
            visible_schools = {(t, absolute(h)) for h, t in doc.links}
            ld_ok = (entity.get("name") == doc.h1[0] and page_ld.get("url") == doc.canonical and
                     page_ld.get("name") == f"{person.name} — Canadian Olympiad Results" and
                     all((a["name"], a["url"]) in visible_schools for a in aff) and
                     set(entity) <= {"@type", "name", "affiliation"})
        same_name_pages = [p for p in model.people if p.name == person.name]
        checks = {
            "one canonical URL": len({p.url for p in same_name_pages if primary in p.results}) == 1
                                 and doc.canonical == absolute(person.url),
            "name in title": person.name in doc.title,
            "olympiad in title/description": (primary.olympiad.short in doc.title
                                              or primary.olympiad.abbr in doc.title
                                              or primary.olympiad.name in doc.meta.get("description", "")),
            "rank/award accurate": (seo.placement_award(primary).lower() in text.lower() and
                                    (primary.is_hm or ordinal_in(primary, text))),
            "school accurate": (primary.school is None or primary.school.name in text),
            "achievement visible": f"{primary.year}" in text and primary.olympiad.short in text,
            "results page links to profile": person.url in results_url_links,
            "profile links back to results page": _profile_links_back(doc, oy.url),
            "WebPage/Person JSON-LD matches visible content": ld_ok,
            "no hidden text": not doc.hidden,
        }
        failed = [k for k, v in checks.items() if not v]
        if failed:
            problems.append(f"{person.name}: {', '.join(failed)}")
        rows.append(dict(
            name=person.name, url=person.url, title=doc.title,
            description=doc.meta.get("description", ""),
            primary=f"{seo.placement_award(primary)} — {primary.olympiad.abbr} {primary.year}",
            score=person.priority.score, failed=failed,
        ))
    audit.check(f"All {len(rows)} priority students pass the per-student SEO checks "
                "(canonical URL, title, rank/award, school, visible achievement, two-way links, JSON-LD)",
                not problems, "; ".join(problems[:20]))
    return rows


def ordinal_in(result, text):
    return ordinal(result.rank) in text


def _everyone_checks(audit, builder, model, cfg, aliases, parsed, absolute):
    """One page per student and per school, each following Craig Vishwesh's pattern."""
    hrefs = {path: {h for h, _ in doc.links} for path, doc in parsed.items()}
    info = {}

    person_pages = {p.path for p in builder.pages if p.kind == "person"}
    no_person = [r for r in model.results if r.name not in aliases.NON_PERSON_NAMES and not r.person]
    duplicated = [r.name for r in model.results if r.person and sum(r in q.results for q in model.people) != 1]
    audit.check(f"Every student has exactly one page ({len(model.people)} students, {len(person_pages)} pages)",
                person_pages == {p.url for p in model.people} and not no_person and not duplicated,
                f"results without a profile: {len(no_person)}; in several profiles: {len(duplicated)}")
    school_pages = {p.path for p in builder.pages if p.kind == "school"}
    no_school = [r for r in model.results if r.school_text not in aliases.NON_SCHOOL_VALUES and not r.school]
    audit.check(f"Every school has exactly one page ({len(model.schools)} schools, {len(school_pages)} pages)",
                school_pages == {s.url for s in model.schools} and not no_school,
                f"results without a school page: {len(no_school)}")
    ids = [e.id for e in model.people + model.schools]
    audit.check("Every student and school has a unique stable ID (data/entity_ids.json)",
                all(ids) and len(ids) == len(set(ids)))
    info["unnamed_results"] = sum(1 for r in model.results if r.name in aliases.NON_PERSON_NAMES)
    info["schoolless_results"] = sum(1 for r in model.results if r.school_text in aliases.NON_SCHOOL_VALUES)

    problems = []
    for person in model.people:
        doc = parsed[person.url]
        text = doc.visible_text
        overrides = cfg.PAGE_OVERRIDES.get(person.url, {})
        r = person.headline
        if person.slug in cfg.FEATURED_RESULTS:
            code, year = cfg.FEATURED_RESULTS[person.slug]
            r = next((x for x in person.results if (x.olympiad.code, x.year) == (code, year)), r)
        description = doc.meta.get("description", "")
        page_ld, entity = _person_entity(doc)
        aff = entity.get("affiliation", []) if entity else []
        aff = [aff] if isinstance(aff, dict) else aff
        visible = {(t, absolute(h)) for h, t in doc.links}
        checks = {
            "title": (doc.title == overrides.get("title", seo.person_title(person))
                      and doc.title.startswith(f"{person.name} — ")
                      and doc.title.endswith(seo.SITE_SUFFIX)),
            "description": (description == overrides.get("description", seo.person_description(person))
                            and description.startswith(person.name)),
            "H1": doc.h1 == [person.name],
            "highlight": seo.person_highlight(person) in text,
            "featured section": (f"{r.year} {r.olympiad.short}" in doc.h2
                                 and seo.featured_sentence(person, r).text in text),
            "links to results page": (r.oy.url, r.olympiad.short) in doc.links,
            "links to school page": r.school is None or r.school.url in hrefs[person.url],
            "results page links back": person.url in hrefs[r.oy.url],
            "school page links back": r.school is None or person.url in hrefs[r.school.url],
            "WebPage/Person JSON-LD": (entity is not None and entity.get("name") == person.name
                                       and page_ld.get("url") == absolute(person.url)
                                       and all((a["name"], a["url"]) in visible for a in aff)),
            "Related Results": "Related Results" in doc.h2,
        }
        failed = [k for k, v in checks.items() if not v]
        if failed:
            problems.append(f"{person.url}: {', '.join(failed)}")
    audit.check(f"All {len(model.people)} student pages follow Craig Vishwesh's pattern (title, description, "
                "highlight, featured section, links to and from the results page and school page, JSON-LD)",
                not problems, "; ".join(problems[:15]))

    problems = []
    for school in model.schools:
        doc = parsed[school.url]
        text = doc.visible_text
        r = school.headline
        heading, sentence = seo.school_featured(school)
        checks = {
            "title": doc.title == seo.school_title(school),
            "description": (doc.meta.get("description") == seo.school_description(school)
                            and doc.meta.get("description", "").startswith(f"{school.name} olympiad results:")),
            "H1": doc.h1 == [seo.school_h1(school)],
            "intro": seo.school_intro(school) in text,
            "facts": all(f"{label}:" in text for label in ("Archive entries", "Students", "Years represented",
                                                           "Competitions represented")),
            "highlight": seo.school_highlight(school) in text,
            "featured section": heading in doc.h2 and sentence.text in text,
            "links to top result": r.oy.url in hrefs[school.url],
            "links to every student": all(p.url in hrefs[school.url] for p in school.persons),
            "every student links back": all(school.url in hrefs[p.url] for p in school.persons),
        }
        failed = [k for k, v in checks.items() if not v]
        if failed:
            problems.append(f"{school.url}: {', '.join(failed)}")
    audit.check(f"All {len(model.schools)} school pages follow the same pattern (“<School> Olympiad Results” "
                "title and H1, intro, entries, years and competitions, featured result, links to every student "
                "and back)", not problems, "; ".join(problems[:15]))
    return info


def _featured_checks(audit, builder, model, cfg, parsed, absolute):
    """Every overall-leaderboard top-N student gets Craig Vishwesh's treatment."""
    rows, problems = [], []
    locs = set()
    for name in ("people",):
        text = (builder.out / f"sitemap-{name}.xml").read_text(encoding="utf-8")
        locs |= set(re.findall(r"<loc>(.*?)</loc>", text))
    home_links = {href for href, _ in parsed["/"].links}
    board_links = [href for href, _ in parsed["/leaderboard/"].links]
    for person in model.featured_people:
        doc = parsed[person.url]
        r = person.priority.primary
        entry = person.priority.leaderboard
        text = doc.visible_text
        title = cfg.PAGE_OVERRIDES.get(person.url, {}).get("title") or seo.person_title(person)
        description = doc.meta.get("description", "")
        highlight = f"{seo.cap(seo.placement_award(r))} — {r.olympiad.short} / {r.olympiad.code} {r.year}"
        sentence = seo.featured_sentence(person, r).text
        year_links = {href for href, _ in parsed[r.oy.url].links}
        checks = {
            "one canonical URL in sitemap": (doc.canonical == absolute(person.url)
                                             and absolute(person.url) in locs),
            "title pattern": (doc.title == title and doc.title.startswith(f"{person.name} — ")
                              and doc.title.endswith(seo.SITE_SUFFIX)),
            "description pattern": (description == (cfg.PAGE_OVERRIDES.get(person.url, {}).get("description")
                                                    or seo.person_description(person))
                                    and description.startswith(person.name) and str(r.year) in description),
            "H1 is the name": doc.h1 == [person.name],
            "highlight line": highlight in text,
            "featured heading and sentence": f"{r.year} {r.olympiad.short}" in doc.h2 and sentence in text,
            "links to results page": (r.oy.url, r.olympiad.short) in doc.links,
            "links to school page": r.school is None or r.school.url in {h for h, _ in doc.links},
            "links to overall leaderboard": "/leaderboard/" in {h for h, _ in doc.links},
            "linked from home page": person.url in home_links,
            "linked twice from overall leaderboard (table + top list)": board_links.count(person.url) >= 2,
            "linked from school page": r.school is None or person.url in {
                h for h, _ in parsed[r.school.url].links},
            "linked from results page": person.url in year_links,
            "no hidden text": not doc.hidden,
        }
        failed = [k for k, v in checks.items() if not v]
        if failed:
            problems.append(f"{person.name}: {', '.join(failed)}")
        rows.append(dict(rank=entry.row.rank, name=person.name, url=person.url, title=doc.title,
                         description=description, headline=highlight, failed=failed))
    audit.check(f"All {len(rows)} overall-leaderboard top-{model.featured_top_n} students have the same profile "
                "treatment as Craig Vishwesh (title, description, highlight, featured section, "
                "links from home page, leaderboard, school page and results page)",
                rows and not problems, "; ".join(problems[:20]))
    return rows


def _specific_checks(audit, builder, model, cfg, parsed, absolute):
    info = {}
    cpho = model.olympiad_by_code["CPhO-CAP"]
    cmo = model.olympiad_by_code["CMO"]
    oy = cpho.years.get(2026)
    if not oy:
        audit.check("CPhO/CAP 2026 exists in the workbook", False)
        return info
    doc = parsed[oy.url]
    overrides = cfg.PAGE_OVERRIDES[oy.url]
    info["cpho_2026"] = dict(url=absolute(oy.url), title=doc.title, description=doc.meta.get("description"),
                             og_title=doc.meta.get("og:title"), h1=doc.h1[0])
    audit.check("CPhO 2026 title is exactly as specified", doc.title == overrides["title"], doc.title)
    audit.check("CPhO 2026 title contains “Canadian Physics Olympiad 2026”",
                "Canadian Physics Olympiad 2026" in doc.title)
    audit.check("CPhO 2026 meta description is exactly as specified",
                doc.meta.get("description") == overrides["description"])
    audit.check("CPhO 2026 H1 is “Canadian Physics Olympiad 2026 Results”",
                doc.h1 == ["Canadian Physics Olympiad 2026 Results"])
    audit.check("CPhO 2026 social title is “Canadian Physics Olympiad 2026 Results — Craig Vishwesh 1st”",
                doc.meta.get("og:title") == "Canadian Physics Olympiad 2026 Results — Craig Vishwesh 1st"
                and doc.meta.get("twitter:title") == doc.meta.get("og:title"))
    opening = ("Craig Vishwesh of Unionville High School placed 1st in the 2026 Canadian Physics Olympiad / "
               "CAP High School Prize Exam. The complete 2026 national results are listed below.")
    lead = doc.visible_text.split("Canadian Physics Olympiad 2026 Results", 1)[-1].strip()
    audit.check("CPhO 2026 visible opening copy is exactly as specified, directly under the H1",
                lead.startswith(opening))
    types = [d.get("@type") for d in doc.jsonld]
    audit.check("CPhO 2026 structured data is WebPage, BreadcrumbList and an ItemList of the visible table",
                sorted(types) == ["BreadcrumbList", "ItemList", "WebPage"])
    source = [(h, t) for h, t in doc.links if h == cpho.official_url]
    audit.check("CPhO 2026 has a visible Source section linking “UBC CAP High School Prize Exam results”",
                "Source" in doc.h2 and ("https://outreach.phas.ubc.ca/exams-and-competitions/cap-high-school-prize-"
                                        "exam/cap-english/", "UBC CAP High School Prize Exam results") in source)
    top10 = oy.top(10)
    top_urls = [r.person.url for r in top10]
    links = [href for href, _ in doc.links]
    audit.check("CPhO 2026 links to all 10 top profiles", all(u in links for u in top_urls))
    back = [r.person.name for r in top10 if not _profile_links_back(parsed[r.person.url], oy.url)]
    audit.check("All 10 CPhO 2026 top profiles link back to the CPhO 2026 page", not back, ", ".join(back))
    one_page = [r.name for r in top10 if sum(1 for p in model.people if r in p.results) != 1]
    audit.check("Every CPhO 2026 top-10 student has exactly one canonical person page", not one_page)
    cmo_2026 = cmo.years.get(2026)
    cmo_group = cmo_2026.top(cfg.PRIORITY_TOP_N) if cmo_2026 else []
    one_page = [r.name for r in cmo_group if sum(1 for p in model.people if r in p.results) != 1]
    audit.check(f"Every CMO 2026 top-group student ({len(cmo_group)}) has exactly one canonical person page",
                cmo_group and not one_page)
    audit.check("“Top 2026 Canadian Physics Olympiad Results” section links the ten profiles",
                "Top 2026 Canadian Physics Olympiad Results" in doc.h2)
    itemlists = [d for d in doc.jsonld if d.get("@type") == "ItemList"]
    table_rows = [row for row in doc.tables[0] if row and row[0]["tag"] == "td"]
    visible = [(int(row[0]["text"]), row[1]["text"], absolute(row[1]["links"][0][0])) for row in table_rows]
    ld_rows = [(i["position"], i["name"], i.get("url")) for i in itemlists[0]["itemListElement"]] if itemlists else []
    audit.check("CPhO 2026 ItemList JSON-LD matches the visible table exactly", ld_rows == visible,
                f"{len(ld_rows)} items")
    haystack = (doc.visible_text + " " + doc.title).casefold()
    words = set(re.findall(r"[\w/]+", haystack))
    phrases = {phrase: (all(w in words for w in re.findall(r"[\w/]+", phrase.casefold())),
                        phrase.casefold() in haystack) for phrase in cfg.CPHO_2026_PHRASES}
    info["phrases"] = phrases
    audit.check("CPhO 2026 page covers every listed search (all its words on the page, without repetition)",
                all(covered for covered, _ in phrases.values()),
                ", ".join(p for p, (ok, _) in phrases.items() if not ok))
    others = [x.years[2026].url for x in model.olympiads if x is not cpho and 2026 in x.years]
    audit.check("CPhO 2026 “Related Results” links the other 2026 olympiad results",
                "Related Results" in doc.h2 and all(u in links for u in others))

    index_doc = parsed[cpho.url]
    idx = cfg.PAGE_OVERRIDES[cpho.url]
    audit.check("CPhO archive page title, H1 and intro are exactly as specified",
                index_doc.title == idx["title"] and index_doc.h1 == ["Canadian Physics Olympiad Results"]
                and idx["intro"] in index_doc.visible_text)
    audit.check("CPhO archive links “Canadian Physics Olympiad 2026 Results” as its latest year",
                (oy.url, "Canadian Physics Olympiad 2026 Results") in index_doc.links)
    missing_years = [y for y in cpho.years if cpho.years[y].url not in [h for h, _ in index_doc.links]]
    audit.check("CPhO index links to every CPhO/CAP year", not missing_years, str(missing_years))

    cmo_doc = parsed.get(cmo_2026.url) if cmo_2026 else None
    if cmo_doc:
        audit.check("CMO 2026 title and H1 are exactly as specified",
                    cmo_doc.title == cfg.PAGE_OVERRIDES[cmo_2026.url]["title"]
                    and cmo_doc.h1 == ["Canadian Mathematical Olympiad 2026 Results"])

    craig = model.people_by_slug.get("craig-vishwesh")
    cdoc = parsed[craig.url]
    cov = cfg.PAGE_OVERRIDES[craig.url]
    info["craig"] = dict(url=absolute(craig.url), title=cdoc.title, description=cdoc.meta.get("description"),
                         h1=cdoc.h1[0], results=len(craig.results))
    text = cdoc.visible_text
    for needle in ("Canadian Physics Olympiad", "2026", "1st", "Unionville High School"):
        audit.check(f"Craig Vishwesh's page contains “{needle}”", needle in text)
    audit.check("Craig Vishwesh's title, description and H1 are exactly as specified",
                cdoc.title == cov["title"] and cdoc.meta.get("description") == cov["description"]
                and cdoc.h1 == ["Craig Vishwesh"])
    audit.check("Craig Vishwesh's page shows “1st — Canadian Physics Olympiad / CPhO-CAP 2026”",
                "1st — Canadian Physics Olympiad / CPhO-CAP 2026" in text)
    sentence = ("Craig Vishwesh placed 1st in the 2026 Canadian Physics Olympiad / CAP High School Prize Exam "
                "representing Unionville High School.")
    audit.check("Craig Vishwesh's page has the “2026 Canadian Physics Olympiad” heading and sentence",
                "2026 Canadian Physics Olympiad" in cdoc.h2 and sentence in text)
    craig_links = dict((href, t) for href, t in cdoc.links)
    audit.check("Craig Vishwesh's page links “Canadian Physics Olympiad” to the CPhO 2026 page",
                (oy.url, "Canadian Physics Olympiad") in cdoc.links)
    audit.check("Craig Vishwesh's page links to /schools/unionville-high-school/",
                "/schools/unionville-high-school/" in craig_links)
    audit.check("Craig Vishwesh's page shows all of his workbook results",
                len([r for r in cdoc.tables[0] if r and r[0]["tag"] == "td"]) == len(craig.results)
                == len([r for r in model.results if r.name == "Craig Vishwesh"]))
    same = [p.path for p in builder.pages if p.path != craig.url and "vishwesh" in p.path]
    audit.check("Craig Vishwesh has one canonical page, /people/craig-vishwesh/ (no other Vishwesh URLs)",
                not same, ", ".join(same))
    head = text.split("Results Craig Vishwesh:", 1)[0]
    audit.check("Craig Vishwesh's page states the 2026 CPhO result near the top, before the results table",
                sentence in head)
    variants = sorted({v for p in builder.pages for v in re.findall(r"\bC(?:raig)?\.? ?V\.? Vishwesh\b|"
                                                                    r"Craig-Vishwesh|Craig Vishwesh 2026",
                                                                    parsed[p.path].visible_text)})
    audit.check("The name is always written “Craig Vishwesh” (no variants)", not variants, ", ".join(variants))
    doorways = [p for p in cfg.DOORWAY_PATHS if (builder.out / p.lstrip("/") / "index.html").exists()]
    audit.check("No doorway or duplicate pages for Craig Vishwesh or CPhO 2026", not doorways, ", ".join(doorways))
    school = model.schools_by_slug["unionville-high-school"]
    school_doc = parsed[school.url]
    pairs = [("CPhO 2026 → Craig Vishwesh", doc, craig.url), ("Craig Vishwesh → CPhO 2026", cdoc, oy.url),
             ("Craig Vishwesh → Unionville High School", cdoc, school.url),
             ("Unionville High School → Craig Vishwesh", school_doc, craig.url),
             ("CPhO 2026 → Unionville High School", doc, school.url),
             ("/results/2026/ → CPhO 2026", parsed["/results/2026/"], oy.url),
             ("home page → CPhO 2026", parsed["/"], oy.url)]
    broken = [name for name, source, target in pairs if target not in [h for h, _ in source.links]]
    audit.check("Link pairs work: " + "; ".join(name for name, _, _ in pairs), not broken, ", ".join(broken))
    rows = [r for r in school_doc.tables[0] if r and r[0]["tag"] == "td"]
    craig_row = [r for r in rows if r[3]["text"] == "Craig Vishwesh" and r[1]["text"] == "Canadian Physics Olympiad"
                 and r[0]["text"] == "2026"]
    audit.check("Unionville High School's results table has Craig Vishwesh's 2026 CPhO result, linked to his "
                "page and to the CPhO 2026 page",
                len(craig_row) == 1 and (craig.url, "Craig Vishwesh") in craig_row[0][3]["links"]
                and (oy.url, "Canadian Physics Olympiad") in craig_row[0][1]["links"])
    cluster = ["/people/craig-vishwesh/", "/schools/unionville-high-school/", cpho.url, oy.url,
               "/results/2026/", "/leaderboard/", "/leaderboard/2026/", "/"]
    missing = [p for p in cluster if p != "/people/craig-vishwesh/" and
               "/people/craig-vishwesh/" not in [h for h, _ in parsed[p].links]]
    audit.check("Craig Vishwesh's profile is linked from CPhO 2026, the CPhO archive, /results/2026/, both "
                "leaderboards, Unionville High School and the homepage", not missing, ", ".join(missing))
    cpho_links = ["/", "/results/2026/", cpho.url, "/leaderboard/2026/", craig.url, "/schools/unionville-high-school/"]
    missing = [p for p in cpho_links if oy.url not in [h for h, _ in parsed[p].links]]
    audit.check("The CPhO 2026 page is linked from the homepage, /results/2026/, the CPhO archive, the 2026 "
                "leaderboard, Craig Vishwesh's profile and Unionville High School", not missing, ", ".join(missing))
    info["cluster_anchors"] = {p: sorted({t for h, t in parsed[p].links if h == "/people/craig-vishwesh/"})
                               for p in cluster if p != "/people/craig-vishwesh/"}
    info["craig_outgoing"] = sorted({(h, t) for h, t in cdoc.links
                                     if h in (oy.url, cpho.url, "/leaderboard/", "/leaderboard/2026/",
                                              "/schools/unionville-high-school/", "/results/2026/")})
    return info
