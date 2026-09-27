"""Render the static site: pages, assets, sitemap, robots, redirects, search."""

import hashlib
import json
import shutil
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from . import seo
from .text import (Rich, count_word, fold, format_points, join_rich, join_words, ordinal, plural,
                   slugify, sort_key, year_range)

NAV = [
    ("results", "Results", "/results/"),
    ("olympiads", "Olympiads", "/olympiads/"),
    ("leaderboard", "Leaderboard", "/leaderboard/"),
    ("people", "Students", "/people/"),
    ("schools", "Schools", "/schools/"),
]

HOME = ("Home", "/")
CRUMB_RESULTS = ("Results", "/results/")
CRUMB_OLYMPIADS = ("Olympiads", "/olympiads/")
CRUMB_PEOPLE = ("Students", "/people/")
CRUMB_SCHOOLS = ("Schools", "/schools/")
CRUMB_LEADERBOARD = ("Leaderboard", "/leaderboard/")


@dataclass
class Page:
    path: str
    template: str
    title: str
    description: str
    h1: str
    kind: str
    section: str = ""
    og_title: str = ""
    og_type: str = "website"
    indexable: bool = True
    breadcrumbs: list = field(default_factory=list)
    jsonld: list = field(default_factory=list)
    context: dict = field(default_factory=dict)
    entity: object = None

    @property
    def output_file(self):
        if self.path.endswith(".html"):
            return self.path.lstrip("/")
        return self.path.lstrip("/") + "index.html"


def jsonld_filter(data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for char, repl in (("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e")):
        text = text.replace(char, repl)
    return Markup(text)


def letter_of(name):
    first = fold(name)[:1].upper()
    return first if "A" <= first <= "Z" else "#"


class SiteBuilder:
    def __init__(self, model, cfg, site_url, out_dir, root):
        self.model = model
        self.cfg = cfg
        self.site_url = site_url.rstrip("/")
        self.out = Path(out_dir)
        self.root = Path(root)
        self.pages = []
        self.warnings = []
        self.assets = {}
        self.env = Environment(
            loader=FileSystemLoader(str(self.root / "templates")),
            autoescape=select_autoescape(["html"]),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.filters.update(points=format_points, ordinal=ordinal, jsonld=jsonld_filter)
        seo.configure(cfg)

    # ------------------------------------------------------------------
    def absolute(self, path):
        return self.site_url + path

    def add(self, page):
        overrides = self.cfg.PAGE_OVERRIDES.get(page.path, {})
        page.title = overrides.get("title", page.title)
        page.description = overrides.get("description", page.description)
        page.og_title = overrides.get("og_title") or page.og_title or seo.strip_suffix(page.title)
        if page.breadcrumbs:
            page.jsonld.insert(0, seo.breadcrumb_ld(page.breadcrumbs, self.absolute))
        self.pages.append(page)
        return page

    def override(self, path, key, default=None):
        return self.cfg.PAGE_OVERRIDES.get(path, {}).get(key, default)

    # ------------------------------------------------------------------
    def build_pages(self):
        self.page_home()
        self.page_results_index()
        self.page_olympiads_index()
        for olympiad in self.model.olympiads:
            self.page_olympiad(olympiad)
            for oy in olympiad.year_pages:
                self.page_year(oy)
        self.page_leaderboards()
        self.page_people_index()
        for person in self.model.people:
            self.page_person(person)
        self.page_schools_index()
        for school in self.model.schools:
            self.page_school(school)
        self.page_404()
        self.dedupe_metadata()

    # Home -----------------------------------------------------------------
    def page_home(self):
        m = self.model
        latest = [o.latest for o in m.olympiads]
        latest_items = []
        for oy in latest:
            winners = [r for r in oy.at_rank(1) if not r.is_hm]
            item = Rich().link(f"{oy.olympiad.short} {oy.year} Results", oy.url)
            if winners:
                item.add(" — ").add(join_rich([seo.person_ref(r.person, r.person.name) if r.person else Rich(r.name)
                                               for r in winners]))
                item.add(" — " + ("1st" if len(winners) == 1 else "tied 1st"))
            latest_items.append(item)
        overall = m.board("people", None)
        stats = dict(results=len(m.results), people=len(m.people), schools=len(m.schools),
                     first=m.years[0], last=m.years[-1])
        names = join_words([o.name for o in m.olympiads])
        intro = (f"A searchable archive of Canadian national olympiad results: {stats['results']} results for "
                 f"{stats['people']} students from {stats['schools']} schools, {stats['first']}–{stats['last']}, "
                 f"covering the {names}.")
        abbrs = ", ".join(o.abbr for o in m.olympiads)
        featured_n = m.featured_top_n or 10
        overall_top = [e for e in overall.entries if e.row.rank <= featured_n] if overall else []
        self.add(Page(
            path="/", template="home.html", kind="home", section="home",
            title=f"{self.cfg.ARCHIVE_NAME} — {abbrs}{seo.SITE_SUFFIX}",
            description=(f"Searchable archive of Canadian national olympiad results, {stats['first']}–{stats['last']}: "
                         f"{stats['results']} results for {stats['people']} students from {stats['schools']} schools "
                         f"in the {join_words([o.abbr for o in m.olympiads])}, plus "
                         f"{m.leaderboard_start}–{m.latest_year} leaderboards."),
            h1=self.cfg.ARCHIVE_NAME,
            jsonld=[seo.website_ld(self.cfg.SITE_NAME, self.absolute)],
            context=dict(intro=intro, latest=latest_items, latest_year=m.latest_year,
                         olympiads=m.olympiads, overall=overall, featured_n=featured_n,
                         overall_top=overall_top, stats=stats),
        ))

    # Results by year --------------------------------------------------------
    def page_results_index(self):
        m = self.model
        by_year = defaultdict(list)
        for oy in m.year_pages:
            by_year[oy.year].append(oy)
        rows = []
        for year in sorted(by_year, reverse=True):
            for oy in sorted(by_year[year], key=lambda oy: oy.olympiad.order):
                rows.append((oy, seo.winners_cell(oy)))
        self.add(Page(
            path="/results/", template="results_index.html", kind="index", section="results",
            title=f"Canadian Olympiad Results by Year, {m.years[0]}–{m.years[-1]}{seo.SITE_SUFFIX}",
            description=(f"Every Canadian olympiad results page by year, {m.latest_year} back to {m.years[0]}: "
                         f"{len(m.year_pages)} competition results pages for the "
                         f"{join_words([o.abbr for o in m.olympiads])}, with each year's 1st place."),
            h1="Canadian Olympiad Results by Year",
            breadcrumbs=[HOME, CRUMB_RESULTS],
            context=dict(rows=rows, years=sorted(by_year, reverse=True)),
        ))

    # Olympiads ----------------------------------------------------------------
    def page_olympiads_index(self):
        m = self.model
        olympiads = sorted(m.olympiads, key=lambda o: sort_key(o.name))
        self.add(Page(
            path="/olympiads/", template="olympiads_index.html", kind="index", section="olympiads",
            title=(f"Olympiads A–Z: {count_word(len(olympiads)).capitalize()} Canadian National Olympiads "
                   f"by Year{seo.SITE_SUFFIX}"),
            description=(f"All {len(olympiads)} Canadian olympiads in the archive, A–Z: "
                         f"{join_words([o.short for o in olympiads])}, with links to every year of results."),
            h1="Olympiads",
            breadcrumbs=[HOME, CRUMB_OLYMPIADS],
            context=dict(olympiads=olympiads),
        ))

    def page_olympiad(self, o):
        rows = []
        for oy in reversed(o.year_pages):
            winners = [r for r in oy.at_rank(1) if not r.is_hm]
            unique = []
            for r in winners:
                if r.school and r.school not in unique:
                    unique.append(r.school)
            schools = join_rich([seo.school_ref(s) for s in unique]) if unique else Rich("—")
            rows.append((oy, seo.winners_cell(oy), schools))
        latest = o.latest
        latest_winners = [r for r in latest.at_rank(1) if not r.is_hm]
        latest_line = Rich().link(f"{o.short} {latest.year} Results", latest.url)
        if latest_winners:
            latest_line.add(" — " + ("1st: " if len(latest_winners) == 1 else "tied 1st: "))
            latest_line.add(join_rich([
                seo.person_ref(r.person, r.person.name) + (Rich(" (", seo.school_ref(r.school), ")") if r.school else Rich())
                for r in latest_winners]))
        self.add(Page(
            path=o.url, template="olympiad.html", kind="olympiad", section="olympiads",
            title=seo.olympiad_title(o), description=seo.olympiad_description(o),
            h1=f"{o.short} Results",
            breadcrumbs=[HOME, CRUMB_OLYMPIADS, (o.short, o.url)],
            context=dict(o=o, intro=self.override(o.url, "intro", seo.olympiad_intro(o)),
                         facts=seo.olympiad_facts(o), latest=latest, latest_line=latest_line, rows=rows),
            entity=o,
        ))

    def page_year(self, oy):
        m = self.model
        o = oy.olympiad
        others = [x.years[oy.year] for x in m.olympiads if x is not o and oy.year in x.years]
        top = []
        top_heading = ""
        if oy.year == m.priority_year:
            top = seo.top_list(oy, m.priority_top_n)
            top_heading = self.override(oy.url, "top_list_heading", f"Top {oy.year} {o.short} Results")
        jsonld = []
        if oy.ranks_are_positions:
            jsonld.append(seo.itemlist_ld(oy, self.absolute))
        self.add(Page(
            path=oy.url, template="olympiad_year.html", kind="year", section="olympiads",
            title=seo.year_title(oy), description=seo.year_description(oy),
            h1=f"{o.short} {oy.year} Results",
            breadcrumbs=[HOME, CRUMB_OLYMPIADS, (o.short, o.url), (str(oy.year), oy.url)],
            jsonld=jsonld,
            context=dict(
                oy=oy, o=o,
                intro=seo.year_intro(oy, self.override(oy.url, "intro_closing")),
                table_heading=f"{o.short} {oy.year} rankings",
                caption=f"{o.common} results {oy.year} — {len(oy.results)} {plural(len(oy.results), 'student')}",
                about=seo.year_about(oy, m), top=top, top_heading=top_heading, others=others,
            ),
            entity=oy,
        ))

    # Leaderboards -------------------------------------------------------------
    def _leader_sentence(self, board):
        m = self.model
        entries = board.entries
        if not entries:
            return Rich()
        top_rank = min(e.row.rank for e in entries)
        leaders = [e for e in entries if e.row.rank == top_rank]
        subjects = []
        for e in leaders:
            who = seo.person_ref(e.person, e.row.name) if e.person else Rich(e.row.name)
            school = Rich().link(e.row.school, e.school.url) if e.school else Rich(e.row.school)
            subjects.append(Rich(who, " of ", school))
        verb = "is" if len(leaders) == 1 else "share"
        scope = f"the {board.year} leaderboard" if board.year else "the overall leaderboard"
        out = Rich(join_rich(subjects), f" {verb} 1st on {scope} with {format_points(leaders[0].row.total)} points")
        if board.year and len(leaders) == 1:
            contributions = [r for r in m.results
                             if r.name == leaders[0].row.name and r.year == board.year and r.points > 0]
            contributions.sort(key=lambda r: (r.rank, r.olympiad.order))
            if contributions:
                out.add(", from ").add(join_rich([seo.result_clause(r, verb=False) for r in contributions]))
        return out.add(".")

    def page_leaderboards(self):
        m = self.model
        codes = {o.code: o for o in m.olympiads}
        people_boards = m.boards
        years = sorted((b.year for b in people_boards if b.year), reverse=True)
        abbrs = join_words([o.abbr for o in m.olympiads])
        start = m.leaderboard_start
        latest_board = m.board("people", max(years)) if years else None

        for board in people_boards:
            if board.year is None:
                path, h1 = "/leaderboard/", f"Overall Canadian Olympiad Leaderboard, {start}–{m.latest_year}"
                intro = Rich(f"The overall leaderboard combines leaderboard points from {abbrs} results from "
                             f"{start} to {m.latest_year}, exactly as listed on the source workbook's "
                             f"“{board.sheet}” sheet. ", self._leader_sentence(board),
                             f" {len(board.entries)} students are listed.")
                if latest_board and latest_board.entries:
                    lead = min(latest_board.entries, key=lambda e: e.row.rank)
                    intro.add(" The ").link(f"{latest_board.year} leaderboard", latest_board.url).add(" is led by ")
                    intro.add(seo.person_ref(lead.person, lead.row.name) if lead.person else Rich(lead.row.name))
                    intro.add(f" of {lead.row.school}.")
                crumbs = [HOME, CRUMB_LEADERBOARD]
                leader = min(board.entries, key=lambda e: e.row.rank) if board.entries else None
                title = f"Overall Canadian Olympiad Leaderboard {start}–{m.latest_year}"
                if leader:
                    title += f" — {leader.row.name} 1st"
                description = (f"Overall Canadian Olympiad Leaderboard, {start}–{m.latest_year}: combined points from "
                               f"{abbrs} results. " + self._leader_sentence(board).text +
                               f" {len(board.entries)} students listed.")
            else:
                path, h1 = board.url, f"{board.year} Canadian Olympiad Leaderboard"
                intro = Rich(self._leader_sentence(board),
                             f" {len(board.entries)} students scored leaderboard points in {board.year}, "
                             f"exactly as listed on the source workbook's “{board.sheet}” sheet.")
                crumbs = [HOME, CRUMB_LEADERBOARD, (str(board.year), board.url)]
                leader = min(board.entries, key=lambda e: e.row.rank) if board.entries else None
                title = f"{board.year} Canadian Olympiad Leaderboard"
                if leader:
                    title += f" — {leader.row.name} 1st"
                description = (f"{board.year} Canadian Olympiad Leaderboard: combined points from {abbrs} results. "
                               + (f"{leader.row.name} of {leader.row.school} is 1st with "
                                  f"{format_points(leader.row.total)} points. " if leader else "")
                               + f"{len(board.entries)} students listed.")
            year_links = [(y, m.board("people", y).url) for y in years]
            results_links = [x.years[board.year] for x in m.olympiads if board.year and board.year in x.years]
            self.add(Page(
                path=path, template="leaderboard.html", kind="leaderboard", section="leaderboard",
                title=title + seo.SITE_SUFFIX, description=description, h1=h1, breadcrumbs=crumbs,
                context=dict(board=board, intro=intro, columns=[codes[c] for c in board.columns],
                             year_links=year_links, school_board=m.board("schools", board.year),
                             results_links=results_links, scoring=m.scoring if board.year is None else None,
                             overall=m.board("people", None),
                             top=seo.leaderboard_top_list(m) if board.year is None else [],
                             top_heading=f"Top {m.featured_top_n} on the overall leaderboard"),
                entity=board,
            ))

        for board in m.school_boards:
            scope = str(board.year) if board.year else f"overall {start}–{m.latest_year}"
            h1 = f"{board.year} School Leaderboard" if board.year else f"School Leaderboard, {start}–{m.latest_year}"
            leader = min(board.entries, key=lambda e: e.row.rank) if board.entries else None
            intro = Rich()
            if leader:
                school = Rich().link(leader.row.school, leader.school.url) if leader.school else Rich(leader.row.school)
                intro.add(school).add(f" is 1st on the {scope} school "
                                      f"leaderboard with {format_points(leader.row.total)} points from "
                                      f"{leader.row.students} scoring {plural(leader.row.students, 'student')}. ")
            intro.add(f"{len(board.entries)} schools are listed, exactly as recorded on the source workbook's "
                      f"“{board.sheet}” sheet; school names appear as recorded there.")
            crumbs = [HOME, CRUMB_LEADERBOARD] + ([(str(board.year), m.board("people", board.year).url)]
                                                  if board.year and m.board("people", board.year) else [])
            crumbs.append(("School leaderboard", board.url))
            title = h1 + (f" — {leader.row.school} 1st" if leader else "")
            description = (f"{h1}: combined leaderboard points of each school's students in {abbrs}. "
                           + (f"{leader.row.school} is 1st with {format_points(leader.row.total)} points. " if leader else "")
                           + f"{len(board.entries)} schools listed.")
            self.add(Page(
                path=board.url, template="school_leaderboard.html", kind="leaderboard", section="leaderboard",
                title=title + seo.SITE_SUFFIX, description=description, h1=h1, breadcrumbs=crumbs,
                context=dict(board=board, intro=intro, columns=[codes[c] for c in board.columns],
                             year_links=[(y, m.board("schools", y).url) for y in years if m.board("schools", y)],
                             people_board=m.board("people", board.year),
                             overall=m.board("schools", None)),
                entity=board,
            ))

    # People -------------------------------------------------------------------
    def page_people_index(self):
        m = self.model
        groups = defaultdict(list)
        for person in m.people:
            groups[letter_of(person.name)].append(person)
        letters = sorted(groups, key=lambda l: (l == "#", l))
        self.add(Page(
            path="/people/", template="people_index.html", kind="index", section="people",
            title=f"Students A–Z: {len(m.people)} Canadian Olympiad Competitors{seo.SITE_SUFFIX}",
            description=(f"Alphabetical index of all {len(m.people)} students with results in the Canadian olympiad "
                         f"archive ({join_words([o.abbr for o in m.olympiads])}), {m.years[0]}–{m.years[-1]}."),
            h1="Students A–Z",
            breadcrumbs=[HOME, CRUMB_PEOPLE],
            context=dict(groups=[(letter, groups[letter]) for letter in letters], total=len(m.people)),
        ))

    def page_person(self, p):
        cfg = self.cfg
        feature_result = p.headline
        if p.slug in cfg.FEATURED_RESULTS:
            code, year = cfg.FEATURED_RESULTS[p.slug]
            match = [r for r in p.results if r.olympiad.code == code and r.year == year]
            feature_result = match[0] if match else feature_result
        r = feature_result
        featured = (f"{r.year} {r.olympiad.short}", seo.featured_sentence(p, r))
        organizations = [s for s in p.schools if s.name not in cfg.NON_ORGANIZATION_SCHOOLS]
        homonyms = []
        for h in p.homonyms:
            detail = f"{', '.join(o.abbr for o in h.olympiads)} {year_range(h.years)}"
            if h.schools:
                detail = f"{h.schools[0].name}, {detail}"
            homonyms.append((h, detail))
        self.add(Page(
            path=p.url, template="person.html", kind="person", section="people", og_type="profile",
            title=seo.person_title(p), description=seo.person_description(p), h1=p.name,
            breadcrumbs=[HOME, CRUMB_PEOPLE, (p.name, p.url)],
            jsonld=[seo.person_ld(p, organizations, self.absolute)],
            context=dict(
                person=p, highlight=seo.person_highlight(p),
                summary=seo.person_summary(p), featured=featured,
                listed_as=sorted(p.listed_as.items()), related=seo.related_links(p, self.model),
                affiliations=organizations, homonyms=homonyms,
            ),
            entity=p,
        ))

    # Schools ------------------------------------------------------------------
    def page_schools_index(self):
        m = self.model
        groups = defaultdict(list)
        for school in m.schools:
            groups[letter_of(school.name)].append(school)
        letters = sorted(groups, key=lambda l: (l == "#", l))
        self.add(Page(
            path="/schools/", template="schools_index.html", kind="index", section="schools",
            title=f"Schools A–Z: {len(m.schools)} Schools in Canadian Olympiad Results{seo.SITE_SUFFIX}",
            description=(f"Alphabetical index of all {len(m.schools)} schools with students in the Canadian olympiad "
                         f"archive, with result counts and years, {m.years[0]}–{m.years[-1]}."),
            h1="Schools A–Z",
            breadcrumbs=[HOME, CRUMB_SCHOOLS],
            context=dict(groups=[(letter, groups[letter]) for letter in letters], total=len(m.schools)),
        ))

    def page_school(self, s):
        self.add(Page(
            path=s.url, template="school.html", kind="school", section="schools",
            title=seo.school_title(s), description=seo.school_description(s), h1=s.name,
            breadcrumbs=[HOME, CRUMB_SCHOOLS, (s.name, s.url)],
            context=dict(school=s, summary=seo.school_summary(s), top=seo.school_top_results(s),
                         highlight=seo.school_highlight(s), featured=seo.school_featured(s),
                         listed_as=sorted(s.listed_as.items()), show_listed=bool(s.listed_as)),
            entity=s,
        ))

    def page_404(self):
        self.add(Page(
            path="/404.html", template="404.html", kind="404", indexable=False,
            title=f"Page Not Found{seo.SITE_SUFFIX}",
            description="This page does not exist. Search or browse the Canadian olympiad results archive.",
            h1="Page not found",
        ))

    # ------------------------------------------------------------------
    def dedupe_metadata(self):
        for attr in ("title", "description"):
            seen = defaultdict(list)
            for page in self.pages:
                if page.indexable:
                    seen[getattr(page, attr)].append(page)
            for value, pages in seen.items():
                if len(pages) < 2:
                    continue
                for page in pages[1:]:
                    extra = page.path.strip("/").split("/")[-1]
                    if attr == "title" and " | " in value:
                        head, tail = value.rsplit(" | ", 1)
                        new = f"{head} ({extra}) | {tail}"
                    else:
                        new = f"{value} ({extra})"
                    setattr(page, attr, new)
                    self.warnings.append(f"Duplicate {attr} made unique on {page.path}: {new!r}")

    # ------------------------------------------------------------------
    def prepare_output(self):
        out = self.out
        if out.exists():
            inside = self.root in out.resolve().parents
            ours = (out / ".nojekyll").exists() or (out / "sitemap.xml").exists() or not any(out.iterdir())
            if not (inside and ours):
                raise SystemExit(f"Refusing to clear {out}: not a previous build output inside the project.")
            shutil.rmtree(out)
        out.mkdir(parents=True)
        (out / ".nojekyll").write_bytes(b"")  # marks the directory as build output

    def fingerprint(self, name, data):
        digest = hashlib.sha1(data).hexdigest()[:10]
        stem, ext = name.rsplit(".", 1)
        return f"/assets/{stem}.{digest}.{ext}"

    def write(self, rel, data):
        path = self.out / rel.lstrip("/")
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            data = data.encode("utf-8")
        path.write_bytes(data)

    def write_assets(self):
        static = self.root / "static"
        for name in ("style.css", "search.js"):
            data = (static / name).read_bytes()
            url = self.fingerprint(name, data)
            self.assets[name] = url
            self.write(url, data)
        index = json.dumps(self.search_index(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        url = self.fingerprint("search-index.json", index)
        self.assets["search-index.json"] = url
        self.write(url, index)
        self.write("/favicon.svg", (static / "favicon.svg").read_bytes())

    def search_index(self):
        m = self.model
        entries = []
        for p in m.people:
            detail = f"{', '.join(o.abbr for o in p.olympiads)} · {year_range(p.years)}"
            if p.schools:
                detail += f" · {p.schools[0].name}"
            alt = " ".join(sorted(v for v in p.variants if v != p.name))
            entries.append([p.name, p.url, "Student", detail, alt])
        for s in m.schools:
            alt = " ".join(sorted(v for v in s.variants if v != s.name))
            entries.append([s.name, s.url, "School", f"{len(s.results)} {plural(len(s.results), 'result')} · "
                            f"{year_range(s.years)}", alt])
        for o in m.olympiads:
            entries.append([o.name, o.url, "Olympiad", year_range(o.years),
                            " ".join([o.abbr, o.common] + o.redirect_aliases)])
            for oy in o.year_pages:
                entries.append([f"{o.short} {oy.year} Results", oy.url, "Results",
                                f"{len(oy.results)} {plural(len(oy.results), 'result')}",
                                f"{o.abbr} {oy.year} {o.common} {oy.year} {o.name}"])
        for board in m.boards + m.school_boards:
            page = next(p for p in self.pages if p.path == board.url)
            entries.append([page.h1, board.url, "Leaderboard", "", ""])
        return entries

    def render_pages(self):
        common = dict(
            site=dict(name=self.cfg.SITE_NAME, archive=self.cfg.ARCHIVE_NAME, url=self.site_url),
            nav=NAV, assets=self.assets, all_olympiads=self.model.olympiads, model=self.model,
            source=Path(self.cfg.WORKBOOK_PATH).name,
        )
        for page in self.pages:
            template = self.env.get_template(page.template)
            canonical = self.absolute(page.path) if page.indexable else None
            html = template.render(page=page, canonical=canonical, **common, **page.context)
            self.write(page.output_file, html)

    def lastmod(self):
        modified = self.model.workbook.modified
        return modified.strftime("%Y-%m-%d") if modified else None

    def write_sitemap_and_robots(self):
        lastmod = self.lastmod()
        lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        for page in self.pages:
            if not page.indexable:
                continue
            lines.append(f"  <url><loc>{xml_escape(self.absolute(page.path))}</loc>"
                         + (f"<lastmod>{lastmod}</lastmod>" if lastmod else "") + "</url>")
        lines.append("</urlset>")
        self.write("/sitemap.xml", "\n".join(lines) + "\n")
        self.write("/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {self.absolute('/sitemap.xml')}\n")

    def redirect_rules(self):
        """[(from_path, to_path, is_prefix)] — prefix rules also map sub-paths."""
        rules = []
        for o in self.model.olympiads:
            for alias in o.redirect_aliases:
                rules.append((f"/olympiads/{alias}/", o.url, True))
        for source, target in self.cfg.REDIRECTS:
            rules.append((source, target, False))
        existing = {p.path for p in self.pages}
        # Every recorded spelling of a student or school resolves to its page.
        sources = {rule[0] for rule in rules}
        for base, entities in (("/people/", self.model.people), ("/schools/", self.model.schools)):
            for entity in entities:
                for variant in sorted(entity.variants):
                    source = f"{base}{slugify(variant)}/"
                    if source != entity.url and source not in existing and source not in sources:
                        rules.append((source, entity.url, False))
                        sources.add(source)
        for source, target, _ in rules:
            if source in existing:
                raise SystemExit(f"Redirect source {source} is also a generated page")
            if target not in existing:
                raise SystemExit(f"Redirect target {target} is not a generated page")
        return rules

    def write_redirects(self):
        rules = self.redirect_rules()
        netlify = ["# Permanent (301) redirects to canonical URLs.",
                   "# Used by Netlify and Cloudflare Pages. Generated by build.py."]
        apache = ["# Apache configuration. Generated by build.py.",
                  "ErrorDocument 404 /404.html", "Options -MultiViews", ""]
        vercel = []
        for source, target, prefix in rules:
            bare = source.rstrip("/")
            netlify.append(f"{bare} {target} 301")
            netlify.append(f"{source} {target} 301")
            apache.append(f"RedirectMatch 301 ^{bare}/?$ {target}")
            vercel.append({"source": bare, "destination": target, "permanent": True})
            if prefix:
                netlify.append(f"{source}* {target}:splat 301")
                apache.append(f"RedirectMatch 301 ^{source}(.+)$ {target}$1")
                vercel.append({"source": f"{source}:path*", "destination": f"{target}:path*", "permanent": True})
        self.write("/_redirects", "\n".join(netlify) + "\n")
        self.write("/.htaccess", "\n".join(apache) + "\n")
        self.write("/vercel.json", json.dumps({"trailingSlash": True, "redirects": vercel}, indent=2) + "\n")
        self.rules = rules

    def build(self):
        self.build_pages()
        self.prepare_output()
        self.write_assets()
        self.render_pages()
        self.write_sitemap_and_robots()
        self.write_redirects()
        return self
