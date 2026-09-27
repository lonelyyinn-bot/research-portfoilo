"""Render the static site: pages, assets, sitemaps, robots, redirects, search."""

import hashlib
import json
import shutil
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from . import icons, minify, normalize, seo
from .text import (Rich, count_word, fold, format_points, join_rich, join_words, ordinal, plural,
                   slugify, sort_key, year_range, year_spans)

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

# Which child sitemap each page kind is listed in.
SITEMAP_GROUPS = {
    "home": "static", "index": "static",
    "results-index": "results", "hub": "results", "olympiad": "results", "year": "results",
    "leaderboard": "results",
    "person": "people", "school": "schools",
}
SITEMAPS = ["static", "results", "people", "schools"]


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

    @property
    def sitemap(self):
        return SITEMAP_GROUPS.get(self.kind)


def jsonld_filter(data):
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for char, repl in (("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e")):
        text = text.replace(char, repl)
    return Markup(text)


def letter_of(name):
    first = fold(name)[:1].upper()
    return first if "A" <= first <= "Z" else "#"


def official_link(o, with_host=True):
    """'UBC CAP High School Prize Exam results (outreach.phas.ubc.ca)'."""
    if not o.official_url:
        return None
    link = Rich().link(o.official_label or o.official_host, o.official_url)
    return link.add(f" ({o.official_host})") if with_host else link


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
        self.rules = []
        self.env = Environment(
            loader=FileSystemLoader(str(self.root / "templates")),
            autoescape=select_autoescape(["html"]),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.filters.update(points=format_points, ordinal=ordinal, jsonld=jsonld_filter)
        seo.configure(cfg)

        by_year = defaultdict(list)
        for oy in model.year_pages:
            by_year[oy.year].append(oy)
        self.year_pages = {y: sorted(v, key=lambda oy: oy.olympiad.order) for y, v in by_year.items()}
        minimum = getattr(cfg, "HUB_MIN_OLYMPIADS", 2)
        self.hubs = {y: pages for y, pages in self.year_pages.items() if len(pages) >= minimum}

        # Main tabs, plus "Top Students <year>" and "Top Schools <year>" for the
        # latest leaderboard year (the workbook's newest "Leaderboard <year>" sheets).
        self.nav = list(NAV)
        year = max((b.year for b in model.boards if b.year), default=None)
        if year and model.board("people", year):
            self.nav.append(("top-students", f"Top Students {year}", model.board("people", year).url))
        if year and model.board("schools", year):
            self.nav.append(("top-schools", f"Top Schools {year}", model.board("schools", year).url))

    # ------------------------------------------------------------------
    def absolute(self, path):
        return self.site_url + path

    def hub_url(self, year):
        return f"/results/{year}/" if year in self.hubs else None

    def year_url(self, year):
        """Where a bare year links: its hub, or its only results page."""
        if year in self.hubs:
            return self.hub_url(year)
        pages = self.year_pages.get(year)
        return pages[0].url if pages else None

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
        for year in sorted(self.hubs, reverse=True):
            self.page_hub(year)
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
    def _first_line(self, oy, label=None):
        """'Canadian Physics Olympiad 2026 Results — Craig Vishwesh — 1st'."""
        winners = [r for r in oy.at_rank(1) if not r.is_hm]
        item = Rich().link(label or f"{oy.olympiad.short} {oy.year} Results", oy.url)
        if winners:
            item.add(" — ").add(join_rich([seo.person_ref(r.person, r.person.name) if r.person else Rich(r.name)
                                           for r in winners]))
            item.add(" — " + ("1st" if len(winners) == 1 else "tied 1st"))
        return item

    def page_home(self):
        m = self.model
        latest_year = m.latest_year
        latest = self.year_pages.get(latest_year, [])
        stats = dict(results=len(m.results), people=len(m.people), schools=len(m.schools),
                     first=m.years[0], last=m.years[-1], olympiads=len(m.olympiads))
        names = join_words([o.name for o in m.olympiads])
        intro = (f"{self.cfg.SITE_NAME} is an independent archive of results from "
                 f"{count_word(len(m.olympiads))} Canadian national olympiads — the {names} — "
                 f"from {stats['first']} to {stats['last']}: {stats['results']} results for "
                 f"{stats['people']} students from {stats['schools']} schools.")
        commons = seo._and_list(o.common for o in m.olympiads)
        featured_n = m.featured_top_n or 10
        overall = m.board("people", None)
        overall_top = [e for e in overall.entries if e.row.rank <= featured_n] if overall else []
        years = [(y, self.year_url(y), len(self.year_pages[y])) for y in sorted(self.year_pages, reverse=True)]
        olympiads = [(o, official_link(o, with_host=False)) for o in m.olympiads]
        self.add(Page(
            path="/", template="home.html", kind="home", section="home",
            title=f"{self.cfg.ARCHIVE_NAME} — {commons}{seo.SITE_SUFFIX}",
            description=seo.fit(
                f"Canadian olympiad results, {stats['first']}–{stats['last']}: {stats['results']} results for "
                f"{stats['people']} students from {stats['schools']} schools in the "
                f"{join_words([o.abbr for o in m.olympiads])}, plus leaderboards."),
            h1=self.cfg.ARCHIVE_NAME,
            jsonld=[seo.website_ld(self.cfg.SITE_NAME, getattr(self.cfg, "SITE_ALTERNATE_NAMES", []),
                                   self.absolute)],
            context=dict(intro=intro, latest=[self._first_line(oy) for oy in latest], latest_year=latest_year,
                         latest_hub=self.hub_url(latest_year), olympiads=olympiads, overall=overall,
                         featured_n=featured_n, overall_top=overall_top, stats=stats, years=years,
                         latest_board=m.board("people", latest_year)),
        ))

    # Results by year --------------------------------------------------------
    def page_results_index(self):
        m = self.model
        rows = []
        for year in sorted(self.year_pages, reverse=True):
            pages = self.year_pages[year]
            rows.append((year, self.year_url(year), pages, sum(len(oy.results) for oy in pages)))
        hub_years = sorted(self.hubs)
        self.add(Page(
            path="/results/", template="results_index.html", kind="results-index", section="results",
            title=f"Canadian Olympiad Results by Year, {m.years[0]}–{m.years[-1]}{seo.SITE_SUFFIX}",
            description=seo.fit(
                f"Canadian olympiad results by year, {m.years[0]}–{m.years[-1]}: every year's results for the "
                f"{join_words([o.abbr for o in m.olympiads])}, with a page for each year from {hub_years[0]}."),
            h1="Canadian Olympiad Results by Year",
            breadcrumbs=[HOME, CRUMB_RESULTS],
            context=dict(rows=rows),
        ))

    def page_hub(self, year):
        m = self.model
        pages = self.year_pages[year]
        results = [r for oy in pages for r in oy.results]
        people = {r.person for r in results if r.person}
        school_counts = Counter(r.school for r in results if r.school)
        schools = sorted(school_counts.items(), key=lambda item: sort_key(item[0].name))
        rows = []
        for oy in pages:
            winners = [r for r in oy.at_rank(1) if not r.is_hm]
            unique = []
            for r in winners:
                if r.school and r.school not in unique:
                    unique.append(r.school)
            rows.append((oy, seo.winners_cell(oy), join_rich([seo.school_ref(s) for s in unique]) or Rich("—")))
        top = []
        for oy in pages:
            items = []
            for r in oy.results:
                if r.rank > 3 or r.is_hm:
                    continue
                item = Rich(f"{seo.cap(seo.placement_award(r))} — ",
                            seo.person_ref(r.person, r.name) if r.person else Rich(r.name))
                if r.school:
                    item.add(", ").add(seo.school_ref(r.school))
                items.append(item)
            if items:
                top.append((oy, items))
        board = m.board("people", year)
        school_board = m.board("schools", year)
        board_line = None
        if board and board.entries:
            lead = min(board.entries, key=lambda e: e.row.rank)
            leaders = [e for e in board.entries if e.row.rank == lead.row.rank]
            board_line = Rich("The ").link(f"{year} Canadian Olympiad Leaderboard", board.url).add(
                " is led by " if len(leaders) == 1 else " is shared at 1st by ")
            board_line.add(join_rich([
                Rich(seo.person_ref(e.person, e.row.name) if e.person else Rich(e.row.name), " of ",
                     Rich().link(e.row.school, e.school.url) if e.school else Rich(e.row.school))
                for e in leaders]))
            board_line.add(f" with {format_points(lead.row.total)} points.")
        hub_years = sorted(self.hubs)
        i = hub_years.index(year)
        prev_year = hub_years[i - 1] if i > 0 else None
        next_year = hub_years[i + 1] if i + 1 < len(hub_years) else None
        names = join_words([oy.olympiad.name for oy in pages])
        intro = (f"{year} results from {count_word(len(pages))} Canadian national olympiads: {names}. "
                 f"{len(results)} results for {len(people)} students from {len(school_counts)} schools.")
        self.add(Page(
            path=self.hub_url(year), template="results_year.html", kind="hub", section="results",
            title=seo.hub_title(year, pages),
            description=seo.hub_description(year, pages, len(people), len(school_counts)),
            h1=f"Canadian Olympiad Results {year}",
            breadcrumbs=[HOME, CRUMB_RESULTS, (str(year), self.hub_url(year))],
            context=dict(year=year, intro=intro, rows=rows, top=top, board=board, school_board=school_board,
                         board_line=board_line, schools=schools, prev_year=prev_year, next_year=next_year,
                         olympiads=m.olympiads),
        ))

    # Olympiads ----------------------------------------------------------------
    def page_olympiads_index(self):
        m = self.model
        olympiads = m.olympiads   # workbook order
        commons = seo._and_list(o.common for o in olympiads)
        self.add(Page(
            path="/olympiads/", template="olympiads_index.html", kind="index", section="olympiads",
            title=f"Canadian National Olympiads: {commons}{seo.SITE_SUFFIX}",
            description=seo.fit(
                f"The {count_word(len(olympiads))} Canadian national olympiads in the archive — "
                f"{join_words([o.abbr for o in olympiads])} — with results for every year from "
                f"{m.years[0]} to {m.years[-1]}."),
            h1="Olympiads",
            breadcrumbs=[HOME, CRUMB_OLYMPIADS],
            context=dict(olympiads=olympiads),
        ))

    def page_olympiad(self, o):
        m = self.model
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
        others = [x for x in m.olympiads if x is not o]
        boards = [b for b in m.boards if b.year is None or b.year in o.years]
        self.add(Page(
            path=o.url, template="olympiad.html", kind="olympiad", section="olympiads",
            title=seo.olympiad_title(o), description=seo.olympiad_description(o),
            h1=f"{o.short} Results",
            breadcrumbs=[HOME, CRUMB_OLYMPIADS, (o.short, o.url)],
            context=dict(o=o, intro=self.override(o.url, "intro", seo.olympiad_intro(o)),
                         facts=seo.olympiad_facts(o), latest=latest, latest_line=latest_line, rows=rows,
                         official=official_link(o), others=others, boards=boards,
                         latest_hub=self.hub_url(latest.year), year_nav=list(reversed(o.year_pages))),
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
        title, description = seo.year_title(oy), seo.year_description(oy)
        jsonld = [seo.webpage_ld(f"{o.short} {oy.year} Results", self.absolute(oy.url))]
        if oy.ranks_are_positions:
            jsonld.append(seo.itemlist_ld(oy, self.absolute))
        board = m.board("people", oy.year)
        self.add(Page(
            path=oy.url, template="olympiad_year.html", kind="year", section="olympiads",
            title=title, description=description,
            h1=f"{o.short} {oy.year} Results",
            breadcrumbs=[HOME, CRUMB_OLYMPIADS, (o.short, o.url), (str(oy.year), oy.url)],
            jsonld=jsonld,
            context=dict(
                oy=oy, o=o,
                intro=seo.year_intro(oy, self.override(oy.url, "intro_closing"),
                                     podium=self.override(oy.url, "intro_podium", (2, 3))),
                table_heading=f"{o.common} results {oy.year}",
                caption=f"{oy.year} {o.short} Results",
                about=seo.year_about(oy, m), top=top, top_heading=top_heading, others=others,
                official=official_link(o), hub=self.hub_url(oy.year), board=board,
                year_nav=list(reversed(o.year_pages)),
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

    def _board_description(self, name, board, noun):
        """'2026 Canadian Olympiad Leaderboard: 150 students ranked by combined
        olympiad points. Craig Vishwesh of Unionville High School is 1st with
        3043.75 points.'"""
        head = f"{name}: {len(board.entries)} {noun} ranked by combined olympiad points."
        leaders = [e for e in board.entries if e.row.rank == min(x.row.rank for x in board.entries)]
        if not leaders:
            return seo.fit(head)
        points = format_points(leaders[0].row.total)
        if noun == "schools":
            who = join_words([e.row.school for e in leaders])
            return seo.fit(f"{head} {who} {'is' if len(leaders) == 1 else 'share'} 1st with {points} points.", head)
        names = join_words([e.row.name for e in leaders])
        with_school = join_words([f"{e.row.name} of {e.row.school}" for e in leaders])
        verb = "is" if len(leaders) == 1 else "share"
        return seo.fit(f"{head} {with_school} {verb} 1st with {points} points.",
                       f"{head} {names} {verb} 1st with {points} points.", head)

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
                             f"{start} to {m.latest_year}. ", self._leader_sentence(board),
                             f" {len(board.entries)} students are listed.")
                if latest_board and latest_board.entries:
                    lead = min(latest_board.entries, key=lambda e: e.row.rank)
                    intro.add(" The ").link(f"{latest_board.year} leaderboard", latest_board.url).add(" is led by ")
                    intro.add(seo.person_ref(lead.person, lead.row.name) if lead.person else Rich(lead.row.name))
                    intro.add(f" of {lead.row.school}.")
                crumbs = [HOME, CRUMB_LEADERBOARD]
                leader = min(board.entries, key=lambda e: e.row.rank) if board.entries else None
                title = f"Overall Canadian Olympiad Leaderboard, {start}–{m.latest_year}"
                if leader:
                    title += f" — {leader.row.name} 1st"
                description = self._board_description(
                    f"Overall Canadian Olympiad Leaderboard, {start}–{m.latest_year}", board, "students")
                caption = f"Overall Canadian Olympiad Leaderboard, {start}–{m.latest_year}: {len(board.entries)} students"
            else:
                path, h1 = board.url, f"{board.year} Canadian Olympiad Leaderboard"
                intro = Rich(self._leader_sentence(board),
                             f" {len(board.entries)} students scored leaderboard points in {board.year}.")
                crumbs = [HOME, CRUMB_LEADERBOARD, (str(board.year), board.url)]
                leader = min(board.entries, key=lambda e: e.row.rank) if board.entries else None
                title = f"{board.year} Canadian Olympiad Leaderboard"
                if leader:
                    title += f" — {leader.row.name} 1st"
                description = self._board_description(f"{board.year} Canadian Olympiad Leaderboard", board,
                                                       "students")
                caption = f"{board.year} Canadian Olympiad Leaderboard: {len(board.entries)} students"
            year_links = [(y, m.board("people", y).url) for y in years]
            results_links = [x.years[board.year] for x in m.olympiads if board.year and board.year in x.years]
            self.add(Page(
                path=path, template="leaderboard.html", kind="leaderboard", section="leaderboard",
                title=title + seo.SITE_SUFFIX, description=description, h1=h1, breadcrumbs=crumbs,
                context=dict(board=board, intro=intro, columns=[codes[c] for c in board.columns],
                             year_links=year_links, school_board=m.board("schools", board.year),
                             results_links=results_links, scoring=m.scoring if board.year is None else None,
                             overall=m.board("people", None), caption=caption,
                             hub=self.hub_url(board.year or m.latest_year), hub_year=board.year or m.latest_year,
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
            intro.add(f"{len(board.entries)} schools are listed.")
            crumbs = [HOME, CRUMB_LEADERBOARD] + ([(str(board.year), m.board("people", board.year).url)]
                                                  if board.year and m.board("people", board.year) else [])
            crumbs.append(("School leaderboard", board.url))
            title = h1 + (f" — {leader.row.school} 1st" if leader else "")
            description = self._board_description(h1, board, "schools")
            self.add(Page(
                path=board.url, template="school_leaderboard.html", kind="leaderboard", section="leaderboard",
                title=title + seo.SITE_SUFFIX, description=description, h1=h1, breadcrumbs=crumbs,
                context=dict(board=board, intro=intro, columns=[codes[c] for c in board.columns],
                             year_links=[(y, m.board("schools", y).url) for y in years if m.board("schools", y)],
                             people_board=m.board("people", board.year),
                             overall=m.board("schools", None),
                             caption=f"{h1}: {len(board.entries)} schools"),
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
        related = seo.related_links(p, self.model)
        hub = self.hub_url(r.year)
        if hub:
            related.append(Rich().link(f"Canadian Olympiad Results {r.year}", hub))
        self.add(Page(
            path=p.url, template="person.html", kind="person", section="people", og_type="profile",
            title=seo.person_title(p), description=seo.person_description(p), h1=p.name,
            breadcrumbs=[HOME, CRUMB_PEOPLE, (p.name, p.url)],
            jsonld=[seo.person_ld(p, organizations, self.absolute)],
            context=dict(
                person=p, highlight=seo.person_highlight(p),
                summary=seo.person_summary(p), featured=featured,
                listed_as=sorted(p.listed_as.items()), related=related,
                affiliations=organizations, homonyms=homonyms,
                year_links={y: self.hub_url(y) for y in p.years},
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
        facts = [
            ("Archive entries", str(len(s.results))),
            ("Students", str(len(s.persons))),
            ("Years represented", year_spans(s.years)),
            ("Competitions represented", join_words([o.name for o in s.olympiads])),
        ]
        self.add(Page(
            path=s.url, template="school.html", kind="school", section="schools",
            title=seo.school_title(s), description=seo.school_description(s), h1=seo.school_h1(s),
            breadcrumbs=[HOME, CRUMB_SCHOOLS, (s.name, s.url)],
            context=dict(school=s, intro=seo.school_intro(s), facts=facts, top=seo.school_top_results(s),
                         highlight=seo.school_highlight(s), featured=seo.school_featured(s),
                         listed_as=sorted(s.listed_as.items()), show_listed=bool(s.listed_as),
                         year_links={y: self.hub_url(y) for y in s.years}),
            entity=s,
        ))

    def page_404(self):
        self.add(Page(
            path="/404.html", template="404.html", kind="404", indexable=False,
            title=f"Page Not Found{seo.SITE_SUFFIX}",
            description="This page does not exist. Search or browse Canadian olympiad results by year, olympiad, student or school.",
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
        for name, shrink in (("style.css", minify.css), ("search.js", minify.js)):
            data = shrink((static / name).read_text(encoding="utf-8")).encode("utf-8")
            url = self.fingerprint(name, data)
            self.assets[name] = url
            self.write(url, data)
        index = json.dumps(self.search_index(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        url = self.fingerprint("search-index.json", index)
        self.assets["search-index.json"] = url
        self.write(url, index)
        self.write("/favicon.svg", (static / "favicon.svg").read_bytes())
        self.write("/favicon.ico", icons.favicon_ico())
        self.write("/apple-touch-icon.png", icons.png(180))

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
        for year in sorted(self.hubs, reverse=True):
            pages = self.hubs[year]
            entries.append([f"Canadian Olympiad Results {year}", self.hub_url(year), "Results",
                            ", ".join(oy.olympiad.abbr for oy in pages), str(year)])
        for board in m.boards + m.school_boards:
            page = next(p for p in self.pages if p.path == board.url)
            entries.append([page.h1, board.url, "Leaderboard", "", ""])
        return entries

    def render_pages(self):
        common = dict(
            site=dict(name=self.cfg.SITE_NAME, brand=getattr(self.cfg, "BRAND_TEXT", self.cfg.SITE_NAME),
                      url=self.site_url),
            nav=self.nav, assets=self.assets, all_olympiads=self.model.olympiads, model=self.model,
        )
        tabs = {url: key for key, _, url in self.nav}
        for page in self.pages:
            template = self.env.get_template(page.template)
            canonical = self.absolute(page.path) if page.indexable else None
            current = tabs.get(page.path, page.section)   # the one tab to highlight
            html = template.render(page=page, canonical=canonical, nav_current=current,
                                   **common, **page.context)
            self.write(page.output_file, minify.html(html))

    def lastmod(self):
        modified = self.model.workbook.modified
        return modified.strftime("%Y-%m-%d") if modified else None

    def write_sitemaps_and_robots(self):
        """/sitemap.xml is a sitemap index of four child sitemaps. Only
        canonical, indexable pages are listed; lastmod is the date the
        workbook was last saved (when the data last changed)."""
        lastmod = self.lastmod()
        stamp = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        groups = defaultdict(list)
        for page in self.pages:
            if page.indexable:
                if page.sitemap is None:
                    raise SystemExit(f"No sitemap group for page kind {page.kind!r} ({page.path})")
                groups[page.sitemap].append(page)
        index = ['<?xml version="1.0" encoding="UTF-8"?>',
                 '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
        self.sitemap_files = {}
        for name in SITEMAPS:
            lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
            for page in groups.get(name, []):
                lines.append(f"<url><loc>{xml_escape(self.absolute(page.path))}</loc>{stamp}</url>")
            lines.append("</urlset>")
            path = f"/sitemap-{name}.xml"
            self.write(path, "\n".join(lines) + "\n")
            self.sitemap_files[path] = [p.path for p in groups.get(name, [])]
            index.append(f"<sitemap><loc>{xml_escape(self.absolute(path))}</loc>{stamp}</sitemap>")
        index.append("</sitemapindex>")
        self.write("/sitemap.xml", "\n".join(index) + "\n")
        self.write("/robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {self.absolute('/sitemap.xml')}\n")

    def redirect_rules(self):
        """[(from_path, to_path, is_prefix)] — prefix rules also map sub-paths."""
        rules = []
        for o in self.model.olympiads:
            for alias in o.redirect_aliases:
                rules.append((f"/olympiads/{alias}/", o.url, True))
        for source, target in self.cfg.REDIRECTS:
            rules.append((source, target, False))
        for source, target in getattr(self.cfg, "PREFIX_REDIRECTS", []):
            rules.append((source, target, True))
        existing = {p.path for p in self.pages}
        sources = {rule[0] for rule in rules}
        # Every recorded spelling of a student or school resolves to its page,
        # and so does any slug a student or school had in an earlier build.
        by_id = {e.id: e for e in self.model.people + self.model.schools if e.id}
        moved = [(f"/{'people' if kind == 'people' else 'schools'}/{old}/", by_id.get(ident))
                 for kind, old, ident in normalize.previous_slugs(self.root / self.cfg.ENTITY_IDS_PATH)]
        for base, entities in (("/people/", self.model.people), ("/schools/", self.model.schools)):
            for entity in entities:
                for variant in sorted(entity.variants):
                    source = f"{base}{slugify(variant)}/"
                    if source != entity.url and source not in existing and source not in sources:
                        rules.append((source, entity.url, False))
                        sources.add(source)
        for source, entity in moved:
            if entity and source != entity.url and source not in existing and source not in sources:
                rules.append((source, entity.url, False))
                sources.add(source)
        for source, target, _ in rules:
            if source in existing:
                raise SystemExit(f"Redirect source {source} is also a generated page")
            if target not in existing:
                raise SystemExit(f"Redirect target {target} is not a generated page")
        return rules

    def host_rules(self):
        """Netlify domain-level rules: www and http variants -> the canonical origin."""
        scheme, _, host = self.site_url.partition("://")
        if scheme != "https" or host.startswith(("www.", "localhost", "127.")) or ":" in host:
            return []
        return [(f"https://www.{host}/*", f"{self.site_url}/:splat"),
                (f"http://www.{host}/*", f"{self.site_url}/:splat")]

    def write_redirects(self):
        rules = self.redirect_rules()
        netlify = ["# Permanent (301) redirects to canonical URLs. Generated by build.py.",
                   "# Netlify reads this file for Git deploys and drag-and-drop deploys."]
        for source, target in self.host_rules():
            netlify.append(f"{source} {target} 301!")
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
        headers = [
            "# Response headers (Netlify and Cloudflare Pages). Generated by build.py.",
            "/*",
            "  X-Content-Type-Options: nosniff",
            "  Referrer-Policy: strict-origin-when-cross-origin",
            "/assets/*",
            "  Cache-Control: public, max-age=31536000, immutable",
            "/favicon.ico",
            "  Cache-Control: public, max-age=604800",
            "/favicon.svg",
            "  Cache-Control: public, max-age=604800",
            "/apple-touch-icon.png",
            "  Cache-Control: public, max-age=604800",
        ]
        self.write("/_headers", "\n".join(headers) + "\n")
        self.rules = rules

    def build(self):
        self.build_pages()
        self.prepare_output()
        self.write_assets()
        self.render_pages()
        self.write_sitemaps_and_robots()
        self.write_redirects()
        return self
