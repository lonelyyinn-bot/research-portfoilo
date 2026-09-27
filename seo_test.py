#!/usr/bin/env python3
"""Crawl the built site over HTTP and check it the way a search engine sees it.

    python seo_test.py                 # crawls dist/ (run python build.py first)
    python seo_test.py --dir dist --site-url https://canadianolympiads.ca

dist/ is served locally with the same rules as production (serve.py: the
_redirects file, 404.html with a 404 status, no directory listings). The
crawl starts at the home page, follows every internal link, then fetches
every URL in the sitemaps. One row per URL goes to reports/crawl.csv, and
PRIORITY-PAGES-REPORT.md covers the CPhO 2026 page and Craig Vishwesh's page.

The test fails (exit status 1) when:
  * a canonical page has no title or no H1
  * two priority pages share a title
  * an internal link is broken (404) or points at a redirect
  * a priority page is noindex
  * a page's canonical URL is not its own URL
  * a sitemap lists a URL that returns 404 or redirects
  * Craig Vishwesh's page or the CPhO 2026 page is missing, or they do not
    link to each other
  * the raw HTML (no JavaScript) of those two pages lacks the key facts
  * an alias URL is not a single 301 hop to a live page, or a missing
    student page does not return 404
Standard library only.
"""

import argparse
import csv
import functools
import http.server
import re
import sys
import threading
import urllib.error
import urllib.request
import urllib.robotparser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import serve  # noqa: E402
from sitegen.validate import HIDING_STYLE, PageParser  # noqa: E402

CPHO_2026 = "/olympiads/canadian-physics-olympiad/2026/"
CRAIG = "/people/craig-vishwesh/"
CPHO_2026_STRINGS = ["Canadian Physics Olympiad 2026", "Craig Vishwesh", "1st", "Unionville High School",
                     "CAP High School Prize Exam"]
CRAIG_STRINGS = ["Craig Vishwesh", "Canadian Physics Olympiad", "2026", "1st", "Unionville High School"]
MISSING_STUDENT = "/people/this-student-does-not-exist/"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


@dataclass
class Crawl:
    site_url: str
    rows: list = field(default_factory=list)       # one dict per URL
    checks: list = field(default_factory=list)     # (name, ok, detail)
    stats: dict = field(default_factory=dict)
    primary: list = field(default_factory=list)    # per-URL facts for the two most important pages
    primary_checks: list = field(default_factory=list)   # (name, ok, detail) for those pages

    def check(self, name, ok, detail=""):
        self.checks.append((name, bool(ok), detail))

    @property
    def failures(self):
        return [c for c in self.checks if not c[1]]


class _Server:
    """dist/ served by serve.py's production-like handler on a free port."""

    def __init__(self, site_dir):
        serve.Handler.rules = serve.load_redirects(site_dir)
        handler = functools.partial(_QuietHandler, directory=str(site_dir))
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


class _QuietHandler(serve.Handler):
    def log_message(self, *args):
        pass


def _fetch(opener, base, path):
    """(status, headers, body) without following redirects."""
    try:
        with opener.open(base + path, timeout=30) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, error.read() or b""


def _sitemap_paths(fetch, site_url):
    status, _, body = fetch("/sitemap.xml")
    if status != 200:
        return [], []
    children = re.findall(r"<loc>(.*?)</loc>", body.decode("utf-8"))
    paths = []
    for child in children:
        status, _, child_body = fetch(child[len(site_url):])
        if status == 200:
            paths += [loc[len(site_url):] for loc in re.findall(r"<loc>(.*?)</loc>", child_body.decode("utf-8"))]
    return children, paths


def crawl_site(site_dir, site_url, priority=(), key_pages=(), workers=16):
    site_dir, site_url = Path(site_dir), site_url.rstrip("/")
    result = Crawl(site_url)
    opener = urllib.request.build_opener(_NoRedirect)
    with _Server(site_dir) as server:
        fetch = functools.partial(_fetch, opener, server.base)
        pages = {}                       # path -> row
        docs = {}                        # path -> PageParser (HTML 200 only)

        def visit(path):
            status, headers, body = fetch(path)
            row = dict(url=site_url + path, path=path, status=status, location=headers.get("Location", ""),
                       title="", title_length=0, description="", canonical="", h1="", robots="",
                       internal_links=0, broken_links="", structured_data="")
            doc = None
            if status == 200 and headers.get("Content-Type", "").startswith("text/html"):
                doc = PageParser()
                doc.feed(body.decode("utf-8"))
                doc.raw = body.decode("utf-8")
                doc.h1 = [" ".join(h.split()) for h in doc.h1]
                row.update(title=doc.title, title_length=len(doc.title), description=doc.meta.get("description", ""),
                           canonical=doc.canonical or "", h1=" | ".join(doc.h1), robots=doc.meta.get("robots", ""),
                           structured_data=", ".join(sorted({d.get("@type", "?") for d in doc.jsonld})))
            return path, row, doc

        def internal(doc):
            out = []
            for href, _ in doc.links:
                if href and href.startswith("/") and not href.startswith("//"):
                    out.append(href.split("#")[0])
            return out

        # 1. Crawl from the home page, following every internal link.
        frontier = ["/"]
        with ThreadPoolExecutor(workers) as pool:
            while frontier:
                for path, row, doc in pool.map(visit, frontier):
                    pages[path] = row
                    if doc:
                        docs[path] = doc
                reached = {h for p in frontier if p in docs for h in internal(docs[p])}
                frontier = sorted(h for h in reached if h not in pages)
            linked = set(pages)
            # 2. Every sitemap URL, including any the links did not reach.
            children, sitemap = _sitemap_paths(fetch, site_url)
            extra = sorted({p for p in list(sitemap) + list(priority) + list(key_pages) if p not in pages})
            for path, row, doc in pool.map(visit, extra):
                pages[path] = row
                if doc:
                    docs[path] = doc

        # Links from every HTML page: broken (404) or pointing at a redirect.
        broken, to_redirect = [], []
        incoming, incoming_links = Counter(), Counter()
        for path, doc in docs.items():
            targets = internal(doc)
            incoming.update(set(t for t in targets if t != path))
            incoming_links.update(t for t in targets if t != path)
            pages[path]["internal_links"] = len(targets)
            bad = sorted({t for t in targets if pages.get(t, {}).get("status") == 404})
            pages[path]["broken_links"] = " ".join(bad)
            broken += [f"{path} -> {t}" for t in bad]
            to_redirect += [f"{path} -> {t}" for t in sorted(set(targets))
                            if pages.get(t, {}).get("status") in (301, 302, 307, 308)]
        result.rows = sorted(pages.values(), key=lambda r: r["path"])

        ok_pages = {p: d for p, d in docs.items() if pages[p]["status"] == 200}
        indexable = {p: d for p, d in ok_pages.items() if d.meta.get("robots") == "index,follow"}
        result.check(f"Crawl from the home page reaches every sitemap URL ({len(linked)} URLs reached by links)",
                     not (set(sitemap) - linked), f"not linked: {sorted(set(sitemap) - linked)[:10]}")
        result.check("Every canonical page has a title and an H1",
                     all(d.title.strip() and d.h1 for d in indexable.values()),
                     "; ".join(p for p, d in indexable.items() if not (d.title.strip() and d.h1))[:500])
        result.check("No broken internal links (links to 404 pages)", not broken, "; ".join(broken[:10]))
        result.check("Internal links point straight at live pages (no links to redirects)", not to_redirect,
                     "; ".join(to_redirect[:10]))
        wrong = [p for p, d in indexable.items() if d.canonical != site_url + p]
        result.check("Every indexable page's canonical URL is its own URL", not wrong, "; ".join(wrong[:10]))
        titles = Counter(d.title for d in indexable.values())
        result.check("No two indexable pages share a title", all(c == 1 for c in titles.values()),
                     "; ".join(t for t, c in titles.items() if c > 1)[:500])
        several = [p for p, d in ok_pages.items() if len(re.findall(r"<title[\s>]", d.raw)) != 1]
        result.check("Every page's HTML has exactly one <title>", not several, "; ".join(several[:10]))

        priority_paths = [p for p in priority]
        missing = [p for p in priority_paths if pages.get(p, {}).get("status") != 200]
        result.check(f"All {len(priority_paths)} priority URLs return 200", not missing, "; ".join(missing))
        noindex = [p for p in priority_paths if p in ok_pages and ok_pages[p].meta.get("robots") != "index,follow"]
        result.check("No priority page is noindex", not noindex, "; ".join(noindex))
        priority_titles = Counter(ok_pages[p].title for p in priority_paths if p in ok_pages)
        result.check("No two priority pages share a title", all(c == 1 for c in priority_titles.values()))

        bad_sitemap = [f"{p} ({pages.get(p, {}).get('status')})" for p in sitemap
                       if pages.get(p, {}).get("status") != 200]
        result.check(f"Every sitemap URL returns 200 ({len(sitemap)} URLs in {len(children)} sitemaps; "
                     "no 404s, no redirects)", sitemap and not bad_sitemap, "; ".join(bad_sitemap[:10]))
        not_indexable = [p for p in sitemap if p in ok_pages and p not in indexable]
        result.check("Every sitemap URL is indexable and self-canonical",
                     not not_indexable and not [p for p in sitemap if p in wrong], "; ".join(not_indexable[:10]))

        # CPhO 2026 and Craig Vishwesh.
        import site_config as cfg
        cpho_title = cfg.PAGE_OVERRIDES[CPHO_2026]["title"]
        cpho, craig = ok_pages.get(CPHO_2026), ok_pages.get(CRAIG)
        result.check("The CPhO 2026 page and Craig Vishwesh's page exist (200)", cpho and craig)
        if cpho and craig:
            result.check("The CPhO 2026 page links to Craig Vishwesh's page", CRAIG in internal(cpho))
            result.check("Craig Vishwesh's page links to the CPhO 2026 page", CPHO_2026 in internal(craig))
            raw_missing = [s for s in CPHO_2026_STRINGS if s not in cpho.raw]
            result.check("Raw HTML of the CPhO 2026 page (no JavaScript) contains “" + "”, “".join(CPHO_2026_STRINGS)
                         + "” and has the exact title", not raw_missing and cpho.title == cpho_title,
                         f"missing {raw_missing}; title {cpho.title!r}")
            text = cpho.visible_text
            result.check("… and those words are visible content on the CPhO 2026 page",
                         all(s in text for s in CPHO_2026_STRINGS))
            text = craig.visible_text
            craig_missing = [s for s in CRAIG_STRINGS if s not in text]
            result.check("Raw HTML of Craig Vishwesh's page shows “" + "”, “".join(CRAIG_STRINGS)
                         + "” as visible content", not craig_missing, f"missing {craig_missing}")

        # 3. Status codes for alternate URLs (added to the report as rows too).
        def record(path, status, headers):
            result.rows.append(dict(url=site_url + path, path=path, status=status,
                                    location=headers.get("Location", "") if headers else "",
                                    title="", title_length=0, description="", canonical="", h1="", robots="",
                                    internal_links=0, broken_links="", structured_data=""))

        redirect_problems = []
        rules = [r for r in serve.load_redirects(site_dir) if not r[0].endswith("*")]
        samples = [(source, target) for source, target, _ in rules]
        samples += [("/students/craig-vishwesh/", "/people/craig-vishwesh/"),
                    ("/olympiads/cpho/2026/", CPHO_2026),
                    ("/olympiads/cap-prize-exam/2026/", CPHO_2026),
                    ("/cpho/2026/", CPHO_2026),
                    ("/cap-prize-exam/2026/", CPHO_2026),
                    ("/cap-high-school-prize-exam/2026/", CPHO_2026)]
        for source, target in samples:
            status, headers, _ = fetch(source)
            record(source, status, headers)
            location = headers.get("Location", "")
            final = pages.get(location, {}).get("status") or fetch(location)[0]
            if status != 301 or location != target or final != 200:
                redirect_problems.append(f"{source} -> {status} {location} -> {final}")
        result.check(f"All {len(samples)} alias URLs are a single 301 hop to a live page (no chains)",
                     not redirect_problems, "; ".join(redirect_problems[:10]))
        slash_problems = []
        for path in ["/results/2026/", CPHO_2026, CRAIG, "/schools/unionville-high-school/", "/leaderboard/2026/"]:
            status, headers, _ = fetch(path.rstrip("/"))
            record(path.rstrip("/"), status, headers)
            if status != 301 or headers.get("Location") != path:
                slash_problems.append(f"{path.rstrip('/')} -> {status} {headers.get('Location')}")
        result.check("URLs without the trailing slash 301 to the canonical URL", not slash_problems,
                     "; ".join(slash_problems))
        status, headers, body = fetch(MISSING_STUDENT)
        record(MISSING_STUDENT, status, headers)
        result.check("A missing student page returns 404 with the 404 page (not a redirect to the home page)",
                     status == 404 and b"Page not found" in body, f"status {status}")
        status, headers, _ = fetch("/People/Craig-Vishwesh/")
        record("/People/Craig-Vishwesh/", status, headers)
        result.check("Upper-case variants are not served as duplicate pages", status in (301, 404), f"status {status}")

        _primary_pages(result, fetch, pages, docs, ok_pages, set(sitemap), incoming, incoming_links,
                       site_url, site_dir)

        for row in result.rows:
            row["incoming_links"] = incoming.get(row["path"], 0)
        result.rows.sort(key=lambda r: (r["status"] != 200, r["path"]))
        result.stats = dict(
            crawled=len(result.rows), pages=len(pages), linked=len(linked), html=len(docs), indexable=len(indexable),
            sitemap=len(sitemap), sitemaps=len(children), broken=len(broken), to_redirect=len(to_redirect),
            redirects_tested=len(samples), redirect_problems=len(redirect_problems),
            canonical_errors=len(wrong), statuses=Counter(r["status"] for r in result.rows),
        )
    return result


def _primary_pages(result, fetch, pages, docs, ok_pages, sitemap, incoming, incoming_links, site_url, site_dir):
    """Facts and PASS/FAIL checks for the CPhO 2026 page and Craig Vishwesh's page."""
    import site_config as cfg
    targets = cfg.PRIMARY_PAGES
    cpho_path, craig_path = targets["cpho_2026"], targets["craig"]
    school_path, hub_path = targets["school"], targets["hub"]
    robots = urllib.robotparser.RobotFileParser()
    status, _, body = fetch("/robots.txt")
    robots.parse(body.decode("utf-8").splitlines() if status == 200 else [])
    css = "".join(fetch(href)[2].decode("utf-8") for rel, href in docs["/"].head_links if rel == "stylesheet")
    required = {cpho_path: CPHO_2026_STRINGS, craig_path: CRAIG_STRINGS}
    titles = {cpho_path: cfg.PAGE_OVERRIDES[cpho_path]["title"], craig_path: cfg.PAGE_OVERRIDES[craig_path]["title"]}

    def links(path):
        doc = docs.get(path)
        return [h for h, _ in doc.links] if doc else []

    for path in (cpho_path, craig_path):
        doc = ok_pages.get(path)
        official = [(h, t) for h, t in (doc.links if doc else []) if h.startswith(("http://", "https://"))]
        row = pages.get(path, {})
        result.primary.append(dict(
            url=site_url + path, status=row.get("status"), title=doc.title if doc else "",
            description=doc.meta.get("description", "") if doc else "", canonical=doc.canonical if doc else "",
            h1=" | ".join(doc.h1) if doc else "", robots=doc.meta.get("robots", "") if doc else "",
            robots_txt="allowed" if robots.can_fetch("*", site_url + path) else "BLOCKED",
            incoming_pages=incoming.get(path, 0), incoming_links=incoming_links.get(path, 0),
            in_sitemap=path in sitemap,
            structured_data=[d.get("@type") for d in doc.jsonld] if doc else [],
            source=official, broken=row.get("broken_links", ""),
            terms={term: term in (doc.raw if doc else "") and term in (doc.visible_text if doc else "")
                   for term in required[path]},
        ))

    cpho, craig = ok_pages.get(cpho_path), ok_pages.get(craig_path)
    other_titles = [p for p, d in ok_pages.items() if p not in (cpho_path, craig_path) and d.title in titles.values()]
    duplicates = [p for p, d in ok_pages.items() if p not in (cpho_path, craig_path)
                  and d.canonical in (site_url + cpho_path, site_url + craig_path)]
    duplicates += [p for p in cfg.DOORWAY_PATHS if fetch(p)[0] == 200]
    hidden = [p for p in (cpho_path, craig_path) if not ok_pages.get(p) or ok_pages[p].hidden]
    checks = [
        ("CPhO 2026 page is indexable", cpho and pages[cpho_path]["status"] == 200
         and cpho.meta.get("robots") == "index,follow" and robots.can_fetch("*", site_url + cpho_path)),
        ("Craig page is indexable", craig and pages[craig_path]["status"] == 200
         and craig.meta.get("robots") == "index,follow" and robots.can_fetch("*", site_url + craig_path)),
        ("CPhO canonical is correct", cpho and cpho.canonical == site_url + cpho_path),
        ("Craig canonical is correct", craig and craig.canonical == site_url + craig_path),
        ("CPhO page links to Craig", craig_path in links(cpho_path)),
        ("Craig links to CPhO", cpho_path in links(craig_path)),
        ("CPhO page links to Unionville", school_path in links(cpho_path)),
        ("Craig links to Unionville", school_path in links(craig_path)),
        ("Unionville links to Craig", craig_path in links(school_path)),
        ("homepage links to CPhO 2026", cpho_path in links("/")),
        ("2026 hub links to CPhO 2026", cpho_path in links(hub_path)),
        ("sitemap contains CPhO 2026", cpho_path in sitemap),
        ("sitemap contains Craig", craig_path in sitemap),
        ("no duplicate canonical page exists", not duplicates),
        ("no duplicate title exists", cpho and craig and cpho.title == titles[cpho_path]
         and craig.title == titles[craig_path] and not other_titles),
        ("no hidden keyword text exists", not hidden and not HIDING_STYLE.search(css)),
        ("no noindex exists", cpho and craig and "noindex" not in cpho.meta.get("robots", "")
         and "noindex" not in craig.meta.get("robots", "")),
        ("important text exists in initial HTML", all(all(r["terms"].values()) for r in result.primary)),
    ]
    details = {"no duplicate canonical page exists": ", ".join(duplicates),
               "no duplicate title exists": ", ".join(other_titles),
               "no hidden keyword text exists": ", ".join(hidden)}
    for name, ok in checks:
        result.primary_checks.append((name, bool(ok), details.get(name, "")))
        result.check(f"Priority pages: {name}", ok, details.get(name, ""))


def primary_report(crawl):
    """PRIORITY-PAGES-REPORT.md: the two most important pages, with PASS/FAIL lines."""
    lines = ["# Priority pages report", "",
             "The two most important pages: the Canadian Physics Olympiad 2026 results and Craig Vishwesh's "
             "profile. Generated by `python build.py` (or `python seo_test.py`) from the built site served "
             "over HTTP, without JavaScript.", ""]
    for page in crawl.primary:
        lines += [f"## {page['url']}", "", "| Field | Value |", "|---|---|",
                  f"| HTTP status | {page['status']} |",
                  f"| `<title>` | {page['title']} |",
                  f"| Meta description | {page['description']} |",
                  f"| Canonical | {page['canonical']} |",
                  f"| H1 | {page['h1']} |",
                  f"| Robots meta | {page['robots']} (robots.txt: {page['robots_txt']}) |",
                  f"| Internal incoming links | {page['incoming_pages']} pages ({page['incoming_links']} links) |",
                  f"| In sitemap | {'yes' if page['in_sitemap'] else 'NO'} |",
                  f"| Structured data | {', '.join(page['structured_data'])} |",
                  "| Source link | " + ("; ".join(f"[{t}]({h})" for h, t in page["source"]) or "—") + " |",
                  f"| Broken links | {page['broken'] or 'none'} |",
                  "| Required terms in the initial HTML | " + ", ".join(
                      f"{'✓' if ok else '✗'} {term}" for term, ok in page["terms"].items()) + " |", ""]
    lines += ["## Checks", "", "| Result | Check |", "|---|---|"]
    for name, ok, detail in crawl.primary_checks:
        lines.append(f"| {'PASS' if ok else '**FAIL**'} | {name}{f' — {detail}' if detail and not ok else ''} |")
    lines += ["", "## Submit in Google Search Console (URL Inspection)", ""]
    import site_config as cfg
    for path in ("/", cfg.PRIMARY_PAGES["cpho_2026"], cfg.PRIMARY_PAGES["craig"], cfg.PRIMARY_PAGES["archive"],
                 cfg.PRIMARY_PAGES["hub"], cfg.PRIMARY_PAGES["school"]):
        lines.append(f"- {crawl.site_url}{path}")
    return "\n".join(lines) + "\n"


def write_csv(path, crawl):
    fields = ["url", "status", "location", "title", "title_length", "description", "canonical", "h1",
              "robots", "internal_links", "incoming_links", "broken_links", "structured_data"]
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(crawl.rows)


def main(argv=None):
    import site_config as cfg
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", default=str(ROOT / cfg.OUTPUT_DIR), help="built site (default: dist)")
    parser.add_argument("--site-url", default=cfg.DEFAULT_SITE_URL, help="origin used in canonical URLs")
    parser.add_argument("--csv", default=str(ROOT / cfg.REPORTS_DIR / "crawl.csv"), help="report file")
    args = parser.parse_args(argv)
    site_url = args.site_url.rstrip("/")
    priority_file = ROOT / "priority-urls.txt"
    priority = [line.strip()[len(site_url):] for line in priority_file.read_text(encoding="utf-8").splitlines()
                if line.strip().startswith(site_url)] if priority_file.exists() else list(cfg.PRIORITY_URLS)
    crawl = crawl_site(args.dir, site_url, priority=priority, key_pages=cfg.KEY_PAGES)
    Path(args.csv).parent.mkdir(exist_ok=True)
    write_csv(args.csv, crawl)
    (ROOT / "PRIORITY-PAGES-REPORT.md").write_text(primary_report(crawl), encoding="utf-8")
    for name, ok, detail in crawl.checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok or not detail else f" — {detail}"))
    print(f"{len(crawl.rows)} URLs crawled -> {args.csv}; "
          f"{len(crawl.checks) - len(crawl.failures)}/{len(crawl.checks)} checks passed")
    return 1 if crawl.failures else 0


if __name__ == "__main__":
    sys.exit(main())
