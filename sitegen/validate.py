"""Post-build validation and SEO audit.

Every check reads the generated files in dist/ (not the in-memory model),
so it verifies what visitors and crawlers actually receive.
"""

import json
import re
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path

from . import seo
from .text import fold, ordinal

HIDING_STYLE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?![.\d])|"
                          r"font-size\s*:\s*0(?![.\d])|text-indent\s*:\s*-\d", re.I)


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
        self.breadcrumbs = []      # (text, href or None)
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
        elif tag == "link" and a.get("rel") == "canonical":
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
        elif tag == "table":
            self.tables.append([])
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

    # 2. Uniqueness ---------------------------------------------------------------
    for label, getter in (("title", lambda d: d.title), ("meta description", lambda d: d.meta.get("description")),
                          ("canonical URL", lambda d: d.canonical)):
        counts = Counter(getter(parsed[p.path]) for p in indexable)
        dupes = [v for v, c in counts.items() if c > 1]
        audit.check(f"No two pages share a {label}", not dupes, "; ".join(map(str, dupes[:10])))

    # 3. Links --------------------------------------------------------------------
    ids_by_path = {page.path: parsed[page.path].ids for page in pages}
    broken, query_links, external = [], [], Counter()
    asset_paths = {url for url in builder.assets.values()} | {"/favicon.svg"}
    for page in pages:
        doc = parsed[page.path]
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

    # 4. Sitemap and robots ----------------------------------------------------
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    locs = re.findall(r"<loc>(.*?)</loc>", sitemap)
    expected_locs = {absolute(p.path) for p in indexable}
    audit.check("sitemap.xml lists exactly the indexable pages",
                set(locs) == expected_locs and len(locs) == len(set(locs)),
                f"{len(locs)} URLs; missing {sorted(expected_locs - set(locs))[:5]}; "
                f"extra {sorted(set(locs) - expected_locs)[:5]}")
    audit.check("sitemap.xml has no priority/changefreq values", "<priority>" not in sitemap and
                "<changefreq>" not in sitemap)
    robots = (out / "robots.txt").read_text(encoding="utf-8")
    audit.check("robots.txt allows crawling and points to the sitemap",
                f"Sitemap: {absolute('/sitemap.xml')}" in robots and "Disallow: /\n" not in robots)
    for key in cfg.KEY_PAGES:
        page = next((p for p in pages if p.path == key), None)
        audit.check(f"Key page {key} exists, is indexable and is in sitemap.xml",
                    page and page.indexable and absolute(key) in locs)
    not_found = parsed.get("/404.html")
    audit.check("404.html exists, is noindex and is not in the sitemap",
                not_found and not_found.meta.get("robots", "").startswith("noindex")
                and absolute("/404.html") not in locs)

    # 5. Hidden content and JavaScript -------------------------------------------
    hidden = [f"{p.path}: <{t}>" for p in pages for t, _ in parsed[p.path].hidden]
    audit.check("No hidden elements or inline hiding styles in any page", not hidden, "; ".join(hidden[:10]))
    css = "".join((out / url.lstrip("/")).read_text(encoding="utf-8")
                  for url in builder.assets.values() if url.endswith(".css"))
    audit.check("Stylesheet has no content-hiding rules", not HIDING_STYLE.search(css))
    bad_scripts = [f"{p.path}: {src or type_}" for p in pages for src, type_ in parsed[p.path].scripts
                   if not (type_ == "application/ld+json" or (src and src == builder.assets["search.js"]))]
    audit.check("Only JSON-LD and the deferred search script are used (no inline JavaScript)",
                not bad_scripts, "; ".join(bad_scripts[:10]))
    table_problems = []
    for page in pages:
        if page.kind == "year":
            rows = [r for r in parsed[page.path].tables[0] if r and r[0]["tag"] == "td"]
            if len(rows) != len(page.entity.results):
                table_problems.append(page.path)
        elif page.kind == "person":
            rows = [r for r in parsed[page.path].tables[0] if r and r[0]["tag"] == "td"]
            if len(rows) != len(page.entity.results):
                table_problems.append(page.path)
    audit.check("Results tables are complete in the static HTML (no JavaScript needed)",
                not table_problems, "; ".join(table_problems[:10]))

    # 6. Every name and school in tables is linked -------------------------------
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

    # 7. Redirect aliases ---------------------------------------------------------
    redirects = (out / "_redirects").read_text(encoding="utf-8")
    alias_problems = []
    for source, target, _ in builder.rules:
        if (out / source.lstrip("/") / "index.html").exists():
            alias_problems.append(f"page generated at alias {source}")
        if f"{source} {target} 301" not in redirects:
            alias_problems.append(f"no 301 rule for {source}")
    for alias in ("/olympiads/cpho/2026/", "/olympiads/cap-prize-exam/2026/",
                  "/olympiads/cap-high-school-prize-exam/2026/", "/canadian-physics-olympiad-2026/"):
        if (out / alias.lstrip("/") / "index.html").exists():
            alias_problems.append(f"duplicate page at {alias}")
    audit.check("Alias URLs are 301 redirects, not duplicate indexable pages", not alias_problems,
                "; ".join(alias_problems))

    # 8. Priority students ---------------------------------------------------------
    priority_rows = _priority_checks(audit, builder, model, cfg, parsed, absolute)

    # 9. CPhO 2026 / Craig specifics ---------------------------------------------
    specifics = _specific_checks(audit, builder, model, cfg, parsed, absolute)

    # 10. Overall-leaderboard top N get Craig's treatment ------------------------
    specifics["featured"] = _featured_checks(audit, builder, model, cfg, parsed, absolute)

    # 11. Every student and every school: one page each, same pattern ----------------
    specifics["everyone"] = _everyone_checks(audit, builder, model, cfg, aliases, parsed, absolute)

    return audit, priority_rows, specifics, dict(external=external)


def _profile_links_back(doc, url):
    return any(href == url for href, _ in doc.links)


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
        person_ld = [d for d in doc.jsonld if d.get("@type") == "Person"]
        ld_ok = False
        if len(person_ld) == 1:
            ld = person_ld[0]
            aff = ld.get("affiliation", [])
            aff = [aff] if isinstance(aff, dict) else aff
            visible_schools = {(t, absolute(h)) for h, t in doc.links}
            ld_ok = (ld.get("name") == doc.h1[0] and ld.get("url") == doc.canonical and
                     all((a["name"], a["url"]) in visible_schools for a in aff) and
                     set(ld) <= {"@context", "@type", "name", "url", "affiliation"})
        same_name_pages = [p for p in model.people if p.name == person.name]
        checks = {
            "one canonical URL": len({p.url for p in same_name_pages if primary in p.results}) == 1
                                 and doc.canonical == absolute(person.url),
            "name in title": person.name in doc.title,
            "2026 olympiad in title/description": (primary.olympiad.short in doc.title
                                                   or primary.olympiad.abbr in doc.title
                                                   or primary.olympiad.name in doc.meta.get("description", "")),
            "rank/award accurate": (seo.placement_award(primary).lower() in text.lower() and
                                    (primary.is_hm or ordinal_in(primary, text))),
            "school accurate": (primary.school is None or primary.school.name in text),
            "achievement visible": f"{primary.year}" in text and primary.olympiad.short in text,
            "results page links to profile": person.url in results_url_links,
            "profile links back to results page": _profile_links_back(doc, oy.url),
            "JSON-LD matches visible content": ld_ok,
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
        person_ld = [d for d in doc.jsonld if d.get("@type") == "Person"]
        aff = person_ld[0].get("affiliation", []) if person_ld else []
        aff = [aff] if isinstance(aff, dict) else aff
        visible = {(t, absolute(h)) for h, t in doc.links}
        checks = {
            "title": (doc.title == overrides.get("title", seo.person_title(person))
                      and doc.title.startswith(f"{person.name} — ")
                      and seo.title_token(person.headline) in doc.title),
            "description": (description == overrides.get("description", seo.person_description(person))
                            and description.startswith(f"{person.name} olympiad results. {person.name}")),
            "H1": doc.h1 == [person.name],
            "highlight": seo.person_highlight(person) in text,
            "featured section": (f"{r.year} {r.olympiad.short}" in doc.h2
                                 and seo.featured_sentence(person, r).text in text),
            "links to results page": (r.oy.url, r.olympiad.short) in doc.links,
            "links to school page": r.school is None or r.school.url in hrefs[person.url],
            "results page links back": person.url in hrefs[r.oy.url],
            "school page links back": r.school is None or person.url in hrefs[r.school.url],
            "Person JSON-LD": (len(person_ld) == 1 and person_ld[0].get("name") == person.name
                               and person_ld[0].get("url") == absolute(person.url)
                               and all((a["name"], a["url"]) in visible for a in aff)),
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
            "title": doc.title == seo.school_title(school) and seo.title_token(r) in doc.title,
            "description": (doc.meta.get("description") == seo.school_description(school)
                            and doc.meta.get("description", "").startswith(f"{school.name} olympiad results.")),
            "H1": doc.h1 == [school.name],
            "highlight": seo.school_highlight(school) in text,
            "featured section": heading in doc.h2 and sentence.text in text,
            "links to top result": r.oy.url in hrefs[school.url],
            "links to every student": all(p.url in hrefs[school.url] for p in school.persons),
            "every student links back": all(school.url in hrefs[p.url] for p in school.persons),
        }
        failed = [k for k, v in checks.items() if not v]
        if failed:
            problems.append(f"{school.url}: {', '.join(failed)}")
    audit.check(f"All {len(model.schools)} school pages follow the same pattern (title, description, highlight, "
                "featured section, links to every student and back)", not problems, "; ".join(problems[:15]))
    return info


def _featured_checks(audit, builder, model, cfg, parsed, absolute):
    """Every overall-leaderboard top-N student gets Craig Vishwesh's treatment."""
    rows, problems = [], []
    sitemap = (builder.out / "sitemap.xml").read_text(encoding="utf-8")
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
                                             and sitemap.count(f"<loc>{absolute(person.url)}</loc>") == 1),
            "title pattern": (doc.title == title and doc.title.startswith(f"{person.name} — ")
                              and seo.title_token(r) in doc.title and doc.title.endswith(" | Olympiad Results")),
            "description pattern": (description.startswith(f"{person.name} olympiad results. {person.name}")
                                    and f"{r.year} {r.olympiad.name}" in description
                                    and description.endswith("complete Canadian olympiad results.")),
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
               "CAP High School Prize Exam. Lucas Guo placed 2nd and Nick Kamali placed 3rd. The complete 2026 "
               "national results are listed below.")
    audit.check("CPhO 2026 visible opening copy is exactly as specified", opening in doc.visible_text)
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
    phrases = {phrase: phrase in doc.visible_text or phrase in doc.title for phrase in cfg.CPHO_2026_PHRASES}
    info["phrases"] = phrases
    audit.check("CPhO 2026 page includes the requested phrases in visible text", all(phrases.values()),
                ", ".join(p for p, ok in phrases.items() if not ok))

    index_doc = parsed[cpho.url]
    idx = cfg.PAGE_OVERRIDES[cpho.url]
    audit.check("CPhO index page title, H1 and intro are exactly as specified",
                index_doc.title == idx["title"] and index_doc.h1 == ["Canadian Physics Olympiad Results"]
                and idx["intro"] in index_doc.visible_text)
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
    cluster = ["/people/craig-vishwesh/", "/schools/unionville-high-school/", cpho.url, oy.url,
               "/leaderboard/", "/leaderboard/2026/", "/"]
    missing = [p for p in cluster if p != "/people/craig-vishwesh/" and
               "/people/craig-vishwesh/" not in [h for h, _ in parsed[p].links]]
    audit.check("Craig Vishwesh's profile is linked from CPhO 2026, the CPhO archive, both leaderboards, "
                "Unionville High School and the homepage", not missing, ", ".join(missing))
    info["cluster_anchors"] = {p: sorted({t for h, t in parsed[p].links if h == "/people/craig-vishwesh/"})
                               for p in cluster if p != "/people/craig-vishwesh/"}
    info["craig_outgoing"] = sorted({(h, t) for h, t in cdoc.links
                                     if h in (oy.url, cpho.url, "/leaderboard/", "/leaderboard/2026/",
                                              "/schools/unionville-high-school/")})
    return info


def write_report(path, audit, priority_rows, specifics, extra, builder, model, cfg, warnings):
    pages = builder.pages
    kinds = Counter(p.kind for p in pages)
    lines = ["# SEO audit report", "",
             f"Site URL: `{builder.site_url}` · Pages: {len(pages)} "
             f"({sum(1 for p in pages if p.indexable)} indexable) · Checks: {len(audit.checks)} · "
             f"Failures: {len(audit.failures)}", ""]
    lines += ["## Pages", "", "| Kind | Pages |", "|---|---:|"]
    for kind, count in sorted(kinds.items()):
        lines.append(f"| {kind} | {count} |")
    everyone = specifics.get("everyone", {})
    if everyone:
        lines += ["", f"Every student has one page and every school has one page. Results without a page: "
                      f"{everyone['unnamed_results']} recorded as “Redacted for privacy” (no name) link to no "
                      f"student; {everyone['schoolless_results']} with no school recorded (“—” or redacted) "
                      f"link to no school. Recorded spelling variants redirect to the canonical page."]
    lines += ["", "## Checks", "", "| Result | Check | Detail |", "|---|---|---|"]
    for name, ok, detail in audit.checks:
        lines.append(f"| {'PASS' if ok else '**FAIL**'} | {md(name)} | {md(detail)} |")
    cp = specifics.get("cpho_2026")
    if cp:
        lines += ["", "## Canadian Physics Olympiad 2026 page", "",
                  f"- URL: {cp['url']}", f"- Title: {cp['title']}", f"- Meta description: {cp['description']}",
                  f"- og:title / twitter:title: {cp['og_title']}", f"- H1: {cp['h1']}", "",
                  "Requested phrases (visible text):", ""]
        for phrase, ok in specifics.get("phrases", {}).items():
            lines.append(f"- {'✓' if ok else '✗'} {phrase}")
    cr = specifics.get("craig")
    if cr:
        lines += ["", "## Craig Vishwesh profile", "",
                  f"- URL: {cr['url']}", f"- Title: {cr['title']}", f"- Meta description: {cr['description']}",
                  f"- H1: {cr['h1']}", f"- Results on page: {cr['results']}", "",
                  "Anchor text used for links to the profile:", ""]
        for page, anchors in specifics.get("cluster_anchors", {}).items():
            lines.append(f"- `{page}`: {', '.join(f'“{a}”' for a in anchors) or '—'}")
        lines += ["", "Links from the profile into the cluster:", ""]
        for href, text in specifics.get("craig_outgoing", []):
            lines.append(f"- “{text}” → `{href}`")
    featured = specifics.get("featured", [])
    if featured:
        lines += ["", f"## Overall leaderboard top {model.featured_top_n}", "",
                  "These students get the same profile treatment as Craig Vishwesh.", "",
                  "| Rank | Student | Headline result | Title | Meta description | Checks |",
                  "|---:|---|---|---|---|---|"]
        for row in featured:
            status = "all pass" if not row["failed"] else "FAIL: " + ", ".join(row["failed"])
            lines.append(f"| {row['rank']} | [{md(row['name'])}]({builder.site_url}{row['url']}) | "
                         f"{md(row['headline'])} | {md(row['title'])} | {md(row['description'])} | {md(status)} |")
    lines += ["", "## Priority students", "",
              "Selected automatically: every student with a result ranked 1–"
              f"{model.priority_top_n} in a {model.priority_year} competition, plus the overall "
              f"leaderboard top {model.featured_top_n}. The score only orders templating work and is "
              "never shown on the site.", "",
              "| Student | Primary result | Score | Title | Checks |", "|---|---|---:|---|---|"]
    for row in priority_rows:
        status = "all pass" if not row["failed"] else "FAIL: " + ", ".join(row["failed"])
        lines.append(f"| [{md(row['name'])}]({builder.site_url}{row['url']}) | {md(row['primary'])} | {row['score']} | "
                     f"{md(row['title'])} | {md(status)} |")
    lines += ["", "## Redirects (301)", "", "| From | To |", "|---|---|"]
    for source, target, prefix in builder.rules:
        lines.append(f"| `{source}{'*' if prefix else ''}` | `{target}{':splat' if prefix else ''}` |")
    lines += ["", "## Build warnings", ""]
    lines += [f"- {w}" for w in warnings] or ["- none"]
    if extra["external"]:
        lines += ["", "## External links", ""] + [f"- {u} ({c})" for u, c in extra["external"].most_common()]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_identity_report(path, model):
    log = model.log
    lines = ["# Identity review", "",
             "How recorded names and schools were linked to profiles. Tables on the site always show the "
             "recorded text; edit `aliases.py` to change any of the decisions below.", ""]
    lines += ["## Person aliases applied", "", "| Recorded | Profile | Results |", "|---|---|---|"]
    for raw, canonical, hits in log.person_aliases:
        where = ", ".join(f"{r.olympiad.abbr} {r.year}" for r in hits)
        lines.append(f"| {md(raw)} | {md(canonical)} | {where} |")
    lines += ["", "## Person splits applied", "", "| Recorded name | Result | Separate profile |", "|---|---|---|"]
    for raw, abbr, year, slug in log.person_splits:
        lines.append(f"| {md(raw)} | {abbr} {year} | `/people/{slug}/` |")
    lines += ["", "## Automatic merges (case/accent/punctuation only)", ""]
    lines += [f"- {name}: {', '.join(variants)}" for name, variants in log.person_auto_merges + log.school_auto_merges] \
        or ["- none"]
    lines += ["", "## School aliases applied", "", "| Recorded | School page | Results |", "|---|---|---:|"]
    for raw, canonical, count in log.school_aliases:
        lines.append(f"| {md(raw)} | {md(canonical)} | {count} |")
    lines += ["", "## Slug collisions resolved", ""]
    lines += [f"- {kind} `{base}`: " + ", ".join(f"{name} → {slug}" for name, slug in assigned)
              for kind, base, assigned in log.slug_collisions] or ["- none"]

    lines += ["", "## For manual review", "",
              "Names below are treated as one student (as the workbook's leaderboards do) but have "
              "features worth checking. Add a PERSON_SPLITS entry if they are different students.", "",
              "| Name | Results |", "|---|---|"]
    for person in model.people:
        schools = {r.school.key for r in person.results if r.school}
        span = person.years[-1] - person.years[0]
        if len(schools) > 1 or span > 4:
            detail = "; ".join(f"{r.olympiad.abbr} {r.year} #{r.rank} {r.school_text}" for r in
                               sorted(person.results, key=lambda r: (r.year, r.olympiad.order)))
            lines.append(f"| {md(person.name)} (`/people/{person.slug}/`) | {md(detail)} |")
    lines += ["", "## Similar names at the same school", "",
              "Pairs of different recorded names that differ by one or two letters and share a school "
              "(possible spelling variants). Add a PERSON_ALIASES entry to merge.", ""]
    pairs = _similar_pairs(model)
    lines += [f"- {a.name} ({', '.join(f'{r.olympiad.abbr} {r.year}' for r in a.results)}) / "
              f"{b.name} ({', '.join(f'{r.olympiad.abbr} {r.year}' for r in b.results)}) — {school}"
              for a, b, school in pairs] or ["- none"]
    lines += ["", "## Build warnings", ""] + ([f"- {w}" for w in log.warnings] or ["- none"])
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _distance(a, b, limit=2):
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def _similar_pairs(model):
    by_school = defaultdict(list)
    for person in model.people:
        for school in {r.school for r in person.results if r.school}:
            by_school[school].append(person)
    pairs = []
    for school, people in by_school.items():
        people = sorted(set(people), key=lambda p: p.slug)
        for i, a in enumerate(people):
            for b in people[i + 1:]:
                fa, fb = fold(a.name), fold(b.name)
                if fa.split()[:1] == fb.split()[:1] and _distance(fa, fb) <= 2:
                    same_year = {(r.olympiad.code, r.year) for r in a.results} & \
                                {(r.olympiad.code, r.year) for r in b.results}
                    if not same_year:
                        pairs.append((a, b, school.name))
    return sorted(pairs, key=lambda t: (t[0].name, t[1].name))
