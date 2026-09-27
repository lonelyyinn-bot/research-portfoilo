"""Normalized data model: results, olympiads, people, schools, leaderboards.

Identity rules
--------------
* A person is identified by their canonical name (after PERSON_ALIASES and
  automatic case/accent/punctuation folding), matching how the workbook's own
  leaderboards group results, except for results listed in PERSON_SPLITS.
* A school is identified by its canonical name (after SCHOOL_ALIASES and the
  same folding). Placeholder values ("—", "Redacted for privacy") are not
  schools.
* Ranks, awards and points are never altered.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .text import fold, slugify, sort_key


class ModelError(Exception):
    pass


AWARD_LEVEL = {"Gold": 0, "Silver": 1, "Bronze": 2}


@dataclass(eq=False)
class Olympiad:
    code: str
    label: str
    slug: str
    name: str
    short: str
    abbr: str
    common: str
    order: int
    redirect_aliases: list
    official_url: str = ""
    official_label: str = ""
    years: dict = field(default_factory=dict)  # year -> OlympiadYear

    @property
    def official_host(self):
        host = self.official_url.split("//", 1)[-1].split("/", 1)[0]
        return host[4:] if host.startswith("www.") else host

    @property
    def url(self):
        return f"/olympiads/{self.slug}/"

    @property
    def year_pages(self):
        return [self.years[y] for y in sorted(self.years)]

    @property
    def latest(self):
        return self.years[max(self.years)]

    @property
    def results(self):
        return [r for oy in self.year_pages for r in oy.results]


@dataclass(eq=False)
class OlympiadYear:
    olympiad: Olympiad
    year: int
    results: list = field(default_factory=list)
    prev: "OlympiadYear | None" = None
    next: "OlympiadYear | None" = None

    @property
    def url(self):
        return f"{self.olympiad.url}{self.year}/"

    def at_rank(self, rank):
        return [r for r in self.results if r.rank == rank]

    @property
    def ranks_are_positions(self):
        """True when ranks are exactly 1..N in table order (no ties)."""
        return [r.rank for r in self.results] == list(range(1, len(self.results) + 1))

    def top(self, n):
        return [r for r in self.results if r.rank <= n]


@dataclass(eq=False)
class Result:
    raw: object
    olympiad: Olympiad
    oy: OlympiadYear = None
    person: "Person | None" = None
    school: "School | None" = None
    tied: bool = False
    is_hm: bool = False

    @property
    def rank(self):
        return self.raw.rank

    @property
    def year(self):
        return self.raw.year

    @property
    def name(self):
        return self.raw.name

    @property
    def school_text(self):
        return self.raw.school

    @property
    def award(self):
        return self.raw.award

    @property
    def points(self):
        return self.raw.points

    @property
    def medal(self):
        return self.raw.award if self.raw.award in AWARD_LEVEL else None

    @property
    def has_award(self):
        return self.raw.award not in ("—", "-", "")

    @property
    def award_level(self):
        if self.medal:
            return AWARD_LEVEL[self.medal]
        return 3 if self.is_hm else 4

    @property
    def strength(self):
        """Sort key for 'best result' selection: rank (Honourable Mentions after
        placements with the same number), then most recent, then award."""
        return (self.rank, self.is_hm, -self.year, self.award_level, self.olympiad.order)


@dataclass(eq=False)
class Person:
    key: tuple
    name: str
    results: list
    slug: str = ""
    id: str = ""                        # stable archive ID (data/entity_ids.json)
    variants: Counter = field(default_factory=Counter)
    homonyms: list = field(default_factory=list)
    leaderboard_entries: list = field(default_factory=list)
    priority: "Priority | None" = None
    headline: "Result | None" = None    # result shown in the title, highlight and featured section
    secondary: "Result | None" = None   # a better-ranked result than the headline, if any

    @property
    def url(self):
        return f"/people/{self.slug}/"

    @property
    def schools(self):
        seen = []
        for r in self.results:
            if r.school and r.school not in seen:
                seen.append(r.school)
        return seen

    @property
    def olympiads(self):
        return sorted({r.olympiad for r in self.results}, key=lambda o: o.order)

    @property
    def years(self):
        return sorted({r.year for r in self.results})

    @property
    def listed_as(self):
        """Recorded spellings that differ from the display name."""
        out = defaultdict(list)
        for r in self.results:
            if r.name != self.name:
                out[r.name].append(r)
        return dict(out)


@dataclass(eq=False)
class School:
    key: str
    name: str
    results: list
    slug: str = ""
    id: str = ""                        # stable archive ID (data/entity_ids.json)
    variants: Counter = field(default_factory=Counter)
    leaderboard_entries: list = field(default_factory=list)

    @property
    def url(self):
        return f"/schools/{self.slug}/"

    @property
    def headline(self):
        return min(self.results, key=lambda r: r.strength)

    @property
    def persons(self):
        seen = []
        for r in self.results:
            if r.person and r.person not in seen:
                seen.append(r.person)
        return seen

    @property
    def olympiads(self):
        return sorted({r.olympiad for r in self.results}, key=lambda o: o.order)

    @property
    def years(self):
        return sorted({r.year for r in self.results})

    @property
    def listed_as(self):
        out = defaultdict(int)
        for r in self.results:
            if r.school_text != self.name:
                out[r.school_text] += 1
        return dict(out)


@dataclass(eq=False)
class Board:
    kind: str             # "people" or "schools"
    year: int | None      # None = overall
    sheet: str
    columns: list
    entries: list = field(default_factory=list)

    @property
    def url(self):
        base = "/leaderboard/" if self.year is None else f"/leaderboard/{self.year}/"
        return base if self.kind == "people" else base + "schools/"


@dataclass(eq=False)
class BoardEntry:
    board: Board
    row: object
    person: Person | None = None
    school: School | None = None


@dataclass
class Priority:
    primary: Result
    results: list          # this person's results inside a latest-year top group
    secondary: Result | None
    score: float           # SEO templating only; never displayed
    reasons: list = field(default_factory=list)
    leaderboard: "BoardEntry | None" = None   # overall-leaderboard row when in the featured top N

    @property
    def featured(self):
        """Overall-leaderboard top N: gets the full Craig Vishwesh profile treatment."""
        return self.leaderboard is not None


@dataclass
class IdentityLog:
    person_aliases: list = field(default_factory=list)   # (raw, canonical, results)
    person_auto_merges: list = field(default_factory=list)
    person_splits: list = field(default_factory=list)    # (raw, contest, year, slug)
    school_aliases: list = field(default_factory=list)   # (raw, canonical, count)
    school_auto_merges: list = field(default_factory=list)
    slug_collisions: list = field(default_factory=list)
    warnings: list = field(default_factory=list)


class Model:
    def __init__(self):
        self.olympiads = []
        self.olympiad_by_code = {}
        self.results = []
        self.people = []
        self.people_by_slug = {}
        self.schools = []
        self.schools_by_slug = {}
        self.boards = []
        self.school_boards = []
        self.scoring = None
        self.leaderboard_start = None
        self.priority_year = None
        self.priority_top_n = 10
        self.featured_top_n = 0
        self.log = IdentityLog()
        self.workbook = None

    # Convenience lookups -------------------------------------------------
    @property
    def year_pages(self):
        return [oy for o in self.olympiads for oy in o.year_pages]

    @property
    def years(self):
        return sorted({r.year for r in self.results})

    @property
    def latest_year(self):
        return max(self.years)

    def board(self, kind, year):
        for b in (self.boards if kind == "people" else self.school_boards):
            if b.year == year:
                return b
        return None

    @property
    def priority_people(self):
        people = [p for p in self.people if p.priority]
        return sorted(people, key=lambda p: (-p.priority.score, sort_key(p.name)))

    @property
    def featured_people(self):
        people = [p for p in self.people if p.priority and p.priority.featured]
        return sorted(people, key=lambda p: (p.priority.leaderboard.row.rank, p.priority.leaderboard.row.row))


# --------------------------------------------------------------------------
# Builders
# --------------------------------------------------------------------------

def _most_common(counter, recency):
    """Pick a display value: most frequent, then most recent, then alphabetical."""
    return sorted(counter, key=lambda v: (-counter[v], -recency.get(v, 0), sort_key(v)))[0]


def _assign_slugs(entities, base_slug, reserved, log, kind):
    by_base = defaultdict(list)
    for entity in entities:
        by_base[base_slug(entity)].append(entity)
    taken = set(reserved)
    for base in sorted(by_base):
        group = sorted(
            by_base[base],
            key=lambda e: (min(r.year for r in e.results), -len(e.results), sort_key(e.name), str(e.key)),
        )
        assigned = []
        for entity in group:
            slug, n = base, 1
            while slug in taken:
                n += 1
                slug = f"{base}-{n}"
            entity.slug = slug
            taken.add(slug)
            assigned.append((entity.name, slug))
        if len(group) > 1 or base in reserved:
            log.slug_collisions.append((kind, base, assigned))


def build(workbook, cfg, aliases):
    model = Model()
    model.workbook = workbook
    model.scoring = workbook.scoring
    log = model.log
    hm_awards = set(cfg.HONOURABLE_MENTION_AWARDS)

    # Olympiads and results ------------------------------------------------
    for order, spec in enumerate(cfg.OLYMPIADS):
        olympiad = Olympiad(
            code=spec["code"], label=spec["label"], slug=spec["slug"], name=spec["name"],
            short=spec["short"], abbr=spec["abbr"], common=spec["common"], order=order,
            redirect_aliases=list(spec.get("redirect_aliases", [])),
            official_url=spec.get("official_url", ""), official_label=spec.get("official_label", ""),
        )
        model.olympiads.append(olympiad)
        model.olympiad_by_code[olympiad.code] = olympiad

    for raw in workbook.results:
        olympiad = model.olympiad_by_code[raw.contest]
        result = Result(raw=raw, olympiad=olympiad, is_hm=raw.award in hm_awards)
        oy = olympiad.years.get(raw.year)
        if oy is None:
            oy = olympiad.years[raw.year] = OlympiadYear(olympiad=olympiad, year=raw.year)
        result.oy = oy
        oy.results.append(result)
        model.results.append(result)

    for olympiad in model.olympiads:
        pages = olympiad.year_pages
        for i, oy in enumerate(pages):
            oy.results.sort(key=lambda r: r.raw.row)   # the workbook's own order
            counts = Counter(r.rank for r in oy.results)
            for r in oy.results:
                r.tied = counts[r.rank] > 1
            names = Counter(r.name for r in oy.results)
            duplicated = [n for n, c in names.items() if c > 1]
            if duplicated:
                log.warnings.append(f"{olympiad.abbr} {oy.year}: same name listed twice: {duplicated}")
            if min(counts) != 1:
                log.warnings.append(f"{olympiad.abbr} {oy.year}: no rank 1 (lowest rank {min(counts)})")
            oy.prev = pages[i - 1] if i > 0 else None
            oy.next = pages[i + 1] if i + 1 < len(pages) else None

    _build_people(model, aliases, log)
    _build_schools(model, aliases, log)
    _build_leaderboards(model, workbook, aliases, log)
    _build_priority(model, cfg)
    _build_headlines(model, cfg)
    _check_required_facts(model, cfg)
    return model


def _build_people(model, aliases, log):
    alias = dict(aliases.PERSON_ALIASES)
    splits = dict(aliases.PERSON_SPLITS)
    for raw, target in alias.items():
        if target in alias:
            raise ModelError(f"PERSON_ALIASES chain: {raw!r} -> {target!r} -> {alias[target]!r}")
    for slug in set(splits.values()):
        if slugify(slug) != slug:
            raise ModelError(f"PERSON_SPLITS slug {slug!r} is not a valid slug")

    groups = defaultdict(list)
    used_alias, used_split = set(), set()
    for r in model.results:
        if r.name in aliases.NON_PERSON_NAMES:
            continue
        split_key = (r.name, r.olympiad.code, r.year)
        if split_key in splits:
            used_split.add(split_key)
            groups[("split", splits[split_key])].append(r)
            log.person_splits.append((r.name, r.olympiad.abbr, r.year, splits[split_key]))
            continue
        if r.name in alias:
            used_alias.add(r.name)
        groups[("name", fold(alias.get(r.name, r.name)))].append(r)

    for key in sorted(set(alias) - used_alias):
        log.warnings.append(f"PERSON_ALIASES entry not used by any result: {key!r}")
    for key in sorted(set(splits) - used_split):
        log.warnings.append(f"PERSON_SPLITS entry not used by any result: {key!r}")

    people = []
    for key, results in groups.items():
        variants = Counter(r.name for r in results)
        recency = {}
        for r in results:
            recency[r.name] = max(recency.get(r.name, 0), r.year)
        targets = Counter(alias[r.name] for r in results if r.name in alias)
        if targets:
            name = _most_common(targets, {})
        else:
            name = _most_common(variants, recency)
        results.sort(key=lambda r: (-r.year, r.olympiad.order, r.rank))
        person = Person(key=key, name=name, results=results, variants=variants)
        for r in results:
            r.person = person
        people.append(person)
        if key[0] == "name" and not targets and len(variants) > 1:
            log.person_auto_merges.append((name, sorted(variants)))

    for raw in sorted(used_alias):
        hits = [r for r in model.results if r.name == raw]
        log.person_aliases.append((raw, alias[raw], hits))

    reserved = {key[1] for key in groups if key[0] == "split"}
    for person in people:
        if person.key[0] == "split":
            person.slug = person.key[1]
    _assign_slugs([p for p in people if p.key[0] == "name"], lambda p: slugify(p.name), reserved, log, "person")

    by_name = defaultdict(list)
    for person in people:
        by_name[fold(person.name)].append(person)
    for same in by_name.values():
        if len(same) > 1:
            for person in same:
                person.homonyms = sorted((p for p in same if p is not person), key=lambda p: p.slug)

    model.people = sorted(people, key=lambda p: (sort_key(p.name), p.slug))
    model.people_by_slug = {p.slug: p for p in model.people}
    if len(model.people_by_slug) != len(model.people):
        raise ModelError("Duplicate person slugs after assignment")


def _canonical_school(raw, aliases):
    if raw in aliases.NON_SCHOOL_VALUES:
        return None
    return aliases.SCHOOL_ALIASES.get(raw, raw)


def _build_schools(model, aliases, log):
    alias = dict(aliases.SCHOOL_ALIASES)
    for raw, target in alias.items():
        if target in alias:
            raise ModelError(f"SCHOOL_ALIASES chain: {raw!r} -> {target!r} -> {alias[target]!r}")
    groups = defaultdict(list)
    for r in model.results:
        canonical = _canonical_school(r.school_text, aliases)
        if canonical is None:
            continue
        groups[fold(canonical)].append(r)

    used = {r.school_text for r in model.results if r.school_text in alias}
    for key in sorted(set(alias) - used):
        log.warnings.append(f"SCHOOL_ALIASES entry not used by any result: {key!r}")

    schools = []
    for key, results in groups.items():
        variants = Counter(r.school_text for r in results)
        recency = {}
        for r in results:
            recency[r.school_text] = max(recency.get(r.school_text, 0), r.year)
        targets = Counter(alias[r.school_text] for r in results if r.school_text in alias)
        name = _most_common(targets, {}) if targets else _most_common(variants, recency)
        results.sort(key=lambda r: (-r.year, r.olympiad.order, r.rank))
        school = School(key=key, name=name, results=results, variants=variants)
        for r in results:
            r.school = school
        schools.append(school)
        if not targets and len(variants) > 1:
            log.school_auto_merges.append((name, sorted(variants)))

    for raw in sorted(used):
        log.school_aliases.append((raw, alias[raw], sum(1 for r in model.results if r.school_text == raw)))

    _assign_slugs(schools, lambda s: slugify(s.name), set(), log, "school")
    model.schools = sorted(schools, key=lambda s: (sort_key(s.name), s.slug))
    model.schools_by_slug = {s.slug: s for s in model.schools}


def _build_leaderboards(model, workbook, aliases, log):
    start = model.scoring.rule("Leaderboard start year")
    model.leaderboard_start = int(start) if start else min(
        (b.year for b in workbook.leaderboards if b.year), default=None)

    name_index = defaultdict(list)
    fold_index = defaultdict(list)
    for person in model.people:
        for variant in person.variants:
            name_index[variant].append(person)
        fold_index[fold(person.name)].append(person)
    school_index = {s.key: s for s in model.schools}

    def resolve_school(text):
        canonical = _canonical_school(text, aliases)
        return school_index.get(fold(canonical)) if canonical else None

    def resolve_person(name, school_text, year):
        if name in aliases.NON_PERSON_NAMES:
            return None
        candidates = name_index.get(name) or fold_index.get(
            fold(aliases.PERSON_ALIASES.get(name, name))) or []
        if not candidates:
            log.warnings.append(f"Leaderboard name not found in results: {name!r} ({year or 'overall'})")
            return None
        if len(candidates) == 1:
            return candidates[0]
        school = resolve_school(school_text)

        def score(p):
            window = [r for r in p.results
                      if (year is None and r.year >= (model.leaderboard_start or 0)) or r.year == year]
            points = sum(r.points for r in window)
            return (points > 0, any(r.school is school for r in window), points)

        return max(sorted(candidates, key=lambda p: p.slug), key=score)

    for sheet in workbook.leaderboards:
        board = Board(kind="people", year=sheet.year, sheet=sheet.sheet, columns=sheet.columns)
        for row in sheet.rows:
            entry = BoardEntry(board=board, row=row,
                               person=resolve_person(row.name, row.school, sheet.year),
                               school=resolve_school(row.school))
            board.entries.append(entry)
            if entry.person:
                entry.person.leaderboard_entries.append(entry)
        model.boards.append(board)
    for sheet in workbook.school_leaderboards:
        board = Board(kind="schools", year=sheet.year, sheet=sheet.sheet, columns=sheet.columns)
        for row in sheet.rows:
            entry = BoardEntry(board=board, row=row, school=resolve_school(row.school))
            if entry.school is None:
                log.warnings.append(f"School leaderboard school not found: {row.school!r}")
            else:
                entry.school.leaderboard_entries.append(entry)
            board.entries.append(entry)
        model.school_boards.append(board)

    board_order = lambda b: (b.year is not None, -(b.year or 0))
    model.boards.sort(key=board_order)
    model.school_boards.sort(key=board_order)
    for person in model.people:
        person.leaderboard_entries.sort(key=lambda e: board_order(e.board))
    for school in model.schools:
        school.leaderboard_entries.sort(key=lambda e: board_order(e.board))


def _pinned_primary(person, cfg):
    override = cfg.PRIMARY_RESULT_OVERRIDES.get(person.slug)
    if not override:
        return None
    pinned = [r for r in person.results if (r.olympiad.code, r.year) == tuple(override)]
    if not pinned:
        raise ModelError(f"PRIMARY_RESULT_OVERRIDES: {person.slug} has no {override} result")
    return pinned[0]


def _build_priority(model, cfg):
    """Choose the SEO priority group.

    * every student ranked 1..PRIORITY_TOP_N in a latest-year competition;
    * every student ranked 1..FEATURED_LEADERBOARD_TOP_N on the overall
      leaderboard ("featured": the full Craig Vishwesh treatment).

    The primary (headline) result is the student's best latest-year result
    when they are in a latest-year top group, otherwise their strongest
    result overall. The score only orders templating work in the reports.
    """
    year = cfg.PRIORITY_YEAR or model.latest_year
    top_n = cfg.PRIORITY_TOP_N
    featured_n = getattr(cfg, "FEATURED_LEADERBOARD_TOP_N", 0)
    model.priority_year, model.priority_top_n, model.featured_top_n = year, top_n, featured_n

    grouped = defaultdict(list)
    for olympiad in model.olympiads:
        oy = olympiad.years.get(year)
        if not oy:
            continue
        for r in oy.top(top_n):
            if r.person:
                grouped[r.person].append(r)
    leaders = {}
    overall = model.board("people", None)
    for entry in (overall.entries if overall else []):
        if entry.row.rank <= featured_n and entry.person and entry.person not in leaders:
            leaders[entry.person] = entry

    for person in sorted(set(grouped) | set(leaders), key=lambda p: p.slug):
        results = sorted(grouped.get(person, []), key=lambda r: (r.rank, r.award_level, r.olympiad.order))
        primary = (_pinned_primary(person, cfg) or (results[0] if results else None)
                   or min(person.results, key=lambda r: r.strength))
        better = [r for r in person.results
                  if r is not primary and not r.is_hm and r.rank < primary.rank]
        secondary = min(better, key=lambda r: r.strength) if better else None
        entry = leaders.get(person)

        reasons = [f"{r.olympiad.abbr} {r.year} #{r.rank}" for r in results]
        if entry:
            reasons.append(f"overall leaderboard #{entry.row.rank}")
        medals = [AWARD_LEVEL[r.medal] for r in results if r.medal]
        score = (
            (max(0, top_n + 1 - results[0].rank) * 10 if results else 0)   # latest-year placement
            + ((30 - 10 * min(medals)) if medals else (5 if any(r.is_hm for r in results) else 0))
            + 5 * len(person.olympiads)                                    # different olympiads
            + 2 * min(len(person.results), 10)                             # historical results
            + (25 if results else 0)                                       # in a latest-year top table
            + (max(0, featured_n + 1 - entry.row.rank) * 5 if entry else 0)  # overall leaderboard
        )
        person.priority = Priority(primary=primary, results=results, secondary=secondary, score=score,
                                   reasons=reasons, leaderboard=entry)


def _build_headlines(model, cfg):
    """Every student's headline result: the priority primary when they are in
    the priority group, otherwise a pinned result or their strongest one."""
    for person in model.people:
        if person.priority:
            person.headline, person.secondary = person.priority.primary, person.priority.secondary
            continue
        headline = _pinned_primary(person, cfg) or min(person.results, key=lambda r: r.strength)
        better = [r for r in person.results if r is not headline and not r.is_hm and r.rank < headline.rank]
        person.headline = headline
        person.secondary = min(better, key=lambda r: r.strength) if better else None


def _check_required_facts(model, cfg):
    for code, year, rank, name, school in cfg.REQUIRED_FACTS:
        olympiad = model.olympiad_by_code.get(code)
        oy = olympiad.years.get(year) if olympiad else None
        ok = oy and any(r.rank == rank and r.name == name and r.school_text == school for r in oy.results)
        if not ok:
            raise ModelError(
                f"REQUIRED_FACTS no longer supported by the workbook: {code} {year} rank {rank} "
                f"{name} ({school}). Update PAGE_OVERRIDES / REQUIRED_FACTS in site_config.py.")
