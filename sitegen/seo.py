"""Page copy and metadata generated only from workbook records.

Wording rules
-------------
* Ranks are the workbook ranks. Shared ranks are described as ties.
* Honourable Mention results are described by the award, never as an
  ordinal placement.
* No pronouns are used for students; copy repeats the name instead.
"""

from .text import Rich, count_word, join_rich, join_words, ordinal, plural, year_range

SITE_SUFFIX = " | Canadian Olympiads"
ARCHIVE = "Canadian Olympiads archive"

# Person titles longer than this drop the second result, then switch to the
# olympiad abbreviation ("Name — 1st CAAO 2026 | Canadian Olympiads").
TITLE_DROP_SECONDARY = 80
TITLE_USE_ABBREVIATION = 90

# Meta descriptions are kept short enough to show in full in search results:
# each generator offers versions from most to least detailed and the first
# one of at most DESCRIPTION_MAX characters is used.
DESCRIPTION_MAX = 155


def fit(*candidates):
    """The first candidate of at most DESCRIPTION_MAX characters (else the shortest)."""
    candidates = [c for c in candidates if c]
    for text in candidates:
        if len(text) <= DESCRIPTION_MAX:
            return text
    return min(candidates, key=len)


def configure(cfg):
    global SITE_SUFFIX, ARCHIVE
    SITE_SUFFIX = f" | {cfg.SITE_NAME}"
    ARCHIVE = f"{cfg.SITE_NAME} archive"


def strip_suffix(title):
    return title.rsplit(" | ", 1)[0] if " | " in title else title


def cap(text):
    return text[:1].upper() + text[1:]


# --------------------------------------------------------------------------
# Result wording
# --------------------------------------------------------------------------

def placement(r):
    """'1st', 'tied 3rd' or 'Honourable Mention'."""
    if r.is_hm:
        return "Honourable Mention"
    return ("tied " if r.tied else "") + ordinal(r.rank)


def placement_award(r):
    """'1st (Gold)', 'tied 3rd (Bronze)', '8th', 'Honourable Mention'."""
    if r.is_hm:
        return "Honourable Mention"
    text = placement(r)
    return f"{text} ({r.award})" if r.has_award else text


def contest_name(r):
    return f"{r.year} {r.olympiad.name}"


def result_clause(r, verb=True, link=True):
    """'placed 1st (Gold) in the 2026 Canadian Mathematical Olympiad'."""
    contest = Rich().link(contest_name(r), r.oy.url) if link else Rich(contest_name(r))
    if r.is_hm:
        lead = "received an Honourable Mention in the " if verb else "an Honourable Mention in the "
    else:
        award = f" ({r.award})" if r.has_award else ""
        if r.tied:
            lead = f"tied for {ordinal(r.rank)}{award} in the " if verb else f"tied {ordinal(r.rank)}{award} in the "
        else:
            lead = f"placed {ordinal(r.rank)}{award} in the " if verb else f"{ordinal(r.rank)}{award} in the "
    return Rich(lead, contest)


def title_token(r, full=True):
    """Title fragment: '1st Canadian Physics Olympiad 2026', 'Tied 3rd CMO 2012',
    'Honourable Mention CMO 2024'."""
    name = r.olympiad.short if full else r.olympiad.abbr
    if r.is_hm:
        return f"Honourable Mention {r.olympiad.abbr} {r.year}"
    if r.tied:
        return f"Tied {ordinal(r.rank)} {name} {r.year}"
    return f"{ordinal(r.rank)} {name} {r.year}"


def school_ref(school, link=True):
    if school is None:
        return None
    return Rich().link(school.name, school.url) if link else Rich(school.name)


def person_ref(person, text=None, link=True):
    label = text or person.name
    return Rich().link(label, person.url) if (link and person) else Rich(label)


def subject(person, r, link=True):
    """'Craig Vishwesh of Unionville High School' (the name is never linked
    on the person's own page, so only the school is)."""
    out = Rich(person.name)
    if r.school:
        out.add(" of ").add(school_ref(r.school, link))
    return out


# --------------------------------------------------------------------------
# People — every profile follows the Craig Vishwesh pattern, built from the
# student's headline result (see model._build_headlines).
# --------------------------------------------------------------------------

def _first_places(results, link):
    firsts = sorted((r for r in results if r.rank == 1 and not r.is_hm), key=lambda r: (r.olympiad.order, r.year))
    return [Rich().link(f"{r.olympiad.abbr} {r.year}", r.oy.url) if link else Rich(f"{r.olympiad.abbr} {r.year}")
            for r in firsts]


def person_summary(person, link=True):
    """Overview of the student's record. None for a single result: the
    featured sentence already states it."""
    results = person.results
    n = len(results)
    if n == 1:
        return None
    lead = person.headline
    others = sorted((r for r in results if r is not lead), key=lambda r: r.strength)
    if len(person.years) == 1:
        return Rich(
            f"{person.name} is listed in the {ARCHIVE} for {count_word(n)} {lead.year} competitions: ",
            join_rich([result_clause(r, verb=False, link=link) for r in [lead] + others]), ".")
    names = join_words([o.short for o in person.olympiads])
    out = Rich(f"{person.name} is listed in the {ARCHIVE} with {n} results in the {names} from "
               f"{person.years[0]} to {person.years[-1]}")
    extras = [r for r in (person.priority.results if person.priority else []) if r is not lead]
    firsts = _first_places(others, link)
    if extras:
        out.add(", including ").add(join_rich([result_clause(r, verb=False, link=link) for r in extras]))
    elif len(firsts) >= 2:
        out.add(", including 1st places in ").add(join_rich(firsts))
    elif others:
        out.add(", including ").add(result_clause(others[0], verb=False, link=link))
    return out.add(".")


def person_highlight(person):
    r = person.headline
    return f"{cap(placement_award(r))} — {r.olympiad.short} / {r.olympiad.code} {r.year}"


def person_title(person):
    """'Craig Vishwesh — 1st Canadian Physics Olympiad 2026 | Canadian Olympiads'."""
    base = f"{person.name} — {title_token(person.headline)}"
    title = base + (f", {title_token(person.secondary, full=False)}" if person.secondary else "") + SITE_SUFFIX
    if len(title) > TITLE_DROP_SECONDARY:
        title = base + SITE_SUFFIX
    if len(title) > TITLE_USE_ABBREVIATION:
        title = f"{person.name} — {title_token(person.headline, full=False)}{SITE_SUFFIX}"
    return title


def _short_clause(r):
    """result_clause with the olympiad's short name: 'placed 1st in the 2026
    Canadian Physics Olympiad'."""
    text = result_clause(r, link=False).text
    return text.replace(r.olympiad.name, r.olympiad.short) if r.olympiad.name != r.olympiad.short else text


def person_description(person):
    """'Lucas Guo of Sheshatshiu Innu School placed 2nd in the 2026 Canadian
    Physics Olympiad / CAP High School Prize Exam. View Lucas Guo's olympiad
    results.' — the same shape as Craig Vishwesh's, without pronouns, and
    shortened step by step to fit DESCRIPTION_MAX."""
    lead, name = person.headline, person.name
    school = f" of {lead.school.name}" if lead.school else ""
    clause, short = result_clause(lead, link=False).text, _short_clause(lead)
    extra = f" and {result_clause(person.secondary, verb=False, link=False).text}" if person.secondary else ""
    view = f" View {name}'s olympiad results."
    return fit(
        f"{name}{school} {clause}{extra}.{view}",
        f"{name}{school} {clause}.{view}",
        f"{name}{school} {short}.{view}",
        f"{name}{school} {short}.",
        f"{name} {short}.{view}",
        f"{name} {short}.",
    )


def featured_sentence(person, r, link_person=False, link_school=True, with_school=True):
    """'Craig Vishwesh placed 1st in the 2026 Canadian Physics Olympiad /
    CAP High School Prize Exam representing Unionville High School.'"""
    name = person.name if person else r.name
    out = Rich().link(name, person.url) if (link_person and person) else Rich(name)
    if r.is_hm:
        out.add(" received an Honourable Mention in the ")
    elif r.tied:
        out.add(f" tied for {ordinal(r.rank)}" + (f" ({r.award})" if r.has_award else "") + " in the ")
    else:
        out.add(f" placed {ordinal(r.rank)}" + (f" ({r.award})" if r.has_award else "") + " in the ")
    out.add(f"{r.year} ").link(r.olympiad.short, r.oy.url)
    rest = r.olympiad.name[len(r.olympiad.short):]
    if rest:
        out.add(rest)
    if r.school and with_school:
        out.add(" representing ").add(school_ref(r.school, link=link_school))
    return out.add(".")


def related_links(person, model):
    links = []
    seen = set()

    def add(text, href):
        if href not in seen:
            seen.add(href)
            links.append(Rich().link(text, href))

    for r in sorted(person.results, key=lambda r: (-r.year, r.olympiad.order)):
        add(f"{r.olympiad.short} {r.year} results", r.oy.url)
    for entry in person.leaderboard_entries:
        board = entry.board
        add(f"{board.year} Canadian Olympiad Leaderboard" if board.year else
            "Overall Canadian Olympiad Leaderboard", board.url)
    if person.priority:
        board = model.board("people", person.priority.primary.year)
        if board:
            add(f"{board.year} Canadian Olympiad Leaderboard", board.url)
    for school in person.schools:
        add(f"{school.name} olympiad results", school.url)
    for olympiad in person.olympiads:
        add(f"All {olympiad.short} results", olympiad.url)
    return links


# --------------------------------------------------------------------------
# Schools — the same pattern, built from the school's strongest result.
# --------------------------------------------------------------------------

def school_top_results(school, limit=5):
    ranked = sorted(school.results, key=lambda r: r.strength)
    chosen = ranked[:limit] + [r for r in ranked[limit:] if r.person and r.person.priority
                               and r.person.priority.featured and r is r.person.priority.primary]
    ranked = sorted(chosen, key=lambda r: r.strength)
    items = []
    for r in ranked:
        item = Rich(f"{cap(placement_award(r))} — ").link(f"{r.olympiad.short} {r.year}", r.oy.url)
        if r.person:
            item.add(": ").link(r.person.name, r.person.url)
        else:
            item.add(f": {r.name}")
        items.append(item)
    return items


def school_summary(school):
    n, m = len(school.results), len(school.persons)
    names = join_words([o.short for o in school.olympiads])
    return Rich(f"{school.name} has {n} {plural(n, 'result')} by {m} {plural(m, 'student')} in the "
                f"{ARCHIVE}, in the {names}, {year_range(school.years)}.")


def school_highlight(school):
    r = school.headline
    who = r.person.name if r.person else r.name
    return f"Top result: {cap(placement_award(r))} — {r.olympiad.short} / {r.olympiad.code} {r.year} ({who})"


def school_featured(school):
    r = school.headline
    return f"{r.year} {r.olympiad.short}", featured_sentence(r.person, r, link_person=True, link_school=False)


def school_h1(school):
    return f"{school.name} Olympiad Results"


def school_title(school):
    """'Unionville High School Olympiad Results | Canadian Olympiads'."""
    return school_h1(school) + SITE_SUFFIX


def school_intro(school):
    return (f"View Canadian olympiad results associated with {school.name}, including students, "
            f"competitions, awards and years represented in the archive.")


def school_description(school):
    """'Unionville High School olympiad results: 19 results by 12 students,
    2016–2026. Top result: Craig Vishwesh placed 1st in the 2026 Canadian
    Physics Olympiad.'"""
    n, m = len(school.results), len(school.persons)
    r = school.headline
    who = r.person.name if r.person else r.name
    counts = (f"{school.name} olympiad results: {n} {plural(n, 'result')} by {m} {plural(m, 'student')}, "
              f"{year_range(school.years)}.")
    return fit(
        f"{counts} Top result: {who} {result_clause(r, link=False).text}.",
        f"{counts} Top result: {who} {_short_clause(r)}.",
        f"{counts} Top result: {who}, {title_token(r, full=False)}.",
        counts,
    )


# --------------------------------------------------------------------------
# Olympiad years
# --------------------------------------------------------------------------

def _podium_group(oy, rank):
    return [r for r in oy.at_rank(rank) if not r.is_hm]


def _award_suffix(group):
    awards = {r.award for r in group}
    if len(awards) == 1 and group[0].has_award:
        return f" ({group[0].award})"
    return ""


def year_intro(oy, closing=None, podium=(2, 3)):
    """Opening copy: the 1st place, the other podium places in `podium`, then
    a closing line."""
    sentences = []
    firsts = _podium_group(oy, 1)
    if firsts:
        subjects = join_rich([
            Rich(person_ref(r.person, r.person.name if r.person else r.name))
            + (Rich(" of ", school_ref(r.school)) if r.school else Rich())
            for r in firsts])
        verb = "placed 1st" if len(firsts) == 1 else "tied for 1st"
        sentences.append(Rich(subjects, f" {verb}{_award_suffix(firsts)} in the {oy.year} {oy.olympiad.name}."))
    rest = []
    for rank in podium:
        group = _podium_group(oy, rank)
        if not group:
            continue
        names = join_rich([person_ref(r.person, r.person.name if r.person else r.name) for r in group])
        verb = f"placed {ordinal(rank)}" if len(group) == 1 else f"tied for {ordinal(rank)}"
        rest.append(Rich(names, f" {verb}{_award_suffix(group)}"))
    if rest:
        sentences.append(join_rich(rest) + ".")
    n = len(oy.results)
    sentences.append(Rich(closing or f"All {n} {plural(n, 'result')} recorded for {oy.year} are listed below."))
    out = Rich()
    for i, sentence in enumerate(sentences):
        if i:
            out.add(" ")
        out.add(sentence)
    return out


def _winner_names(oy):
    return [r.person.name if r.person else r.name for r in _podium_group(oy, 1)]


def year_title(oy):
    """'Canadian Physics Olympiad 2026 Results — Craig Vishwesh 1st | Canadian
    Olympiads'. Long titles drop the site name, then the winners."""
    names = _winner_names(oy)
    base = f"{oy.olympiad.short} {oy.year} Results"
    if len(names) == 1:
        title = f"{base} — {names[0]} 1st"
    elif names:
        title = f"{base} — {' & '.join(names)} Tied 1st"
    else:
        title = base
    if len(title + SITE_SUFFIX) <= TITLE_USE_ABBREVIATION:
        return title + SITE_SUFFIX
    return title if len(title) <= 100 else base + SITE_SUFFIX


def year_description(oy):
    """'Canadian Physics Olympiad 2026 results. Craig Vishwesh of Unionville
    High School placed 1st. View the complete CPhO / CAP national rankings.'"""
    o = oy.olympiad
    firsts = _podium_group(oy, 1)
    head = f"{o.short} {oy.year} results."
    view = f" View the complete {o.abbr.replace('/', ' / ')} national rankings."
    verb = "placed 1st" if len(firsts) == 1 else "tied for 1st"
    names = [r.person.name if r.person else r.name for r in firsts]
    with_schools = join_words([n + (f" of {r.school.name}" if r.school else "") for n, r in zip(names, firsts)])
    if not firsts:
        return fit(head + view, head)
    return fit(
        f"{head} {with_schools} {verb}.{view}",
        f"{head} {join_words(names)} {verb}.{view}",
        f"{head} {with_schools} {verb}.",
        f"{head} {join_words(names)} {verb}.",
        head + view,
    )


def year_about(oy, model):
    """Short explanatory paragraphs under the results table."""
    paragraphs = []
    o, y = oy.olympiad, oy.year
    if o.code == "CPhO-CAP":
        paragraphs.append(Rich(
            f"On this site, “{o.short}” refers to the {o.name} ({o.abbr}). The {o.common} {y} results "
            f"above therefore also cover the CAP High School Prize Exam {y} (CAP Prize Exam {y})."))
        ranks = [r.rank for r in oy.results]
        ties = " with shared ranks" if len(set(ranks)) != len(ranks) else ""
        paragraphs.append(Rich(
            f"The table gives the {o.short} rankings for {y}: {len(ranks)} students, "
            f"ranked {min(ranks)} to {max(ranks)}{ties}. For other years of Canadian physics competition "
            f"results, see ").link(f"all {o.short} results", o.url).add(
            f" ({year_range(o.years)})."))
    start = model.leaderboard_start
    board = model.board("people", y)
    if board:
        paragraphs.append(Rich("Points count toward the ")
                          .link(f"{y} Canadian Olympiad Leaderboard", board.url).add("."))
    elif start and y < start:
        paragraphs.append(Rich(f"Leaderboard points start in {start}, so {y} results have 0 points."))
    return paragraphs


def top_list(oy, n):
    items = []
    for r in oy.top(n):
        item = Rich(f"{cap(placement_award(r))} — ", person_ref(r.person, r.name) if r.person else Rich(r.name))
        if r.school:
            item.add(f", {r.school.name}")
        items.append(item)
    return items


def leaderboard_top_list(model):
    """'1st — Warren Bei (Rockridge Secondary School): 1st (Gold) in the 2025
    Canadian Mathematical Olympiad' for each featured student."""
    people = model.featured_people
    ranks = [p.priority.leaderboard.row.rank for p in people]
    items = []
    for person in people:
        entry = person.priority.leaderboard
        tied = ranks.count(entry.row.rank) > 1
        item = Rich(f"{'Tied ' if tied else ''}{ordinal(entry.row.rank)} — ", person_ref(person, entry.row.name),
                    f" ({entry.row.school}): ")
        items.append(item.add(result_clause(person.priority.primary, verb=False)))
    return items


# --------------------------------------------------------------------------
# Olympiads
# --------------------------------------------------------------------------

def olympiad_title(o):
    return f"{o.short} Results & Historical Rankings | {o.abbr}"


def olympiad_description(o):
    results = o.results
    people = {r.person for r in results if r.person}
    base = f"{o.name} ({o.abbr}) results by year, {year_range(o.years)}: {len(results)} results for {len(people)} students"
    return fit(f"{base}, with schools and student profiles.", f"{base}.")


def olympiad_intro(o):
    return f"Browse {o.name} ({o.abbr}) results by year, including student rankings, schools and individual competitor profiles."


def olympiad_facts(o):
    years = sorted(o.years)
    missing = [y for y in range(years[0], years[-1] + 1) if y not in o.years]
    text = (f"The archive holds {len(o.results)} {o.abbr} results from {len(years)} competition "
            f"{plural(len(years), 'year')}, {years[0]} to {years[-1]}.")
    if missing:
        text += f" No results are recorded for {join_words([str(y) for y in missing])}."
    return text


def winners_cell(oy):
    out = []
    for r in _podium_group(oy, 1):
        out.append(person_ref(r.person, r.person.name if r.person else r.name) if r.person else Rich(r.name))
    return join_rich(out)


# --------------------------------------------------------------------------
# Structured data (only facts visible on the same page)
# --------------------------------------------------------------------------

def breadcrumb_ld(crumbs, absolute):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": absolute(path)}
            for i, (name, path) in enumerate(crumbs, start=1)
        ],
    }


def person_ld(person, schools, absolute):
    """WebPage whose main entity is the student (no ProfilePage markup)."""
    entity = {"@type": "Person", "name": person.name}
    affiliations = [{"@type": "Organization", "name": s.name, "url": absolute(s.url)} for s in schools]
    if affiliations:
        entity["affiliation"] = affiliations[0] if len(affiliations) == 1 else affiliations
    return {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": f"{person.name} — Canadian Olympiad Results",
        "url": absolute(person.url),
        "mainEntity": entity,
    }


def webpage_ld(name, url):
    return {"@context": "https://schema.org", "@type": "WebPage", "name": name, "url": url}


def itemlist_ld(oy, absolute):
    items = []
    for position, r in enumerate(oy.results, start=1):
        item = {"@type": "ListItem", "position": position, "name": r.name}
        if r.person:
            item["url"] = absolute(r.person.url)
        items.append(item)
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"{oy.olympiad.short} {oy.year} Results",
        "numberOfItems": len(items),
        "itemListElement": items,
    }


def website_ld(name, alternate_names, absolute):
    data = {"@context": "https://schema.org", "@type": "WebSite", "name": name, "url": absolute("/")}
    if alternate_names:
        data["alternateName"] = alternate_names[0] if len(alternate_names) == 1 else list(alternate_names)
    return data


# --------------------------------------------------------------------------
# Year hubs (/results/<year>/)
# --------------------------------------------------------------------------

def _and_list(items):
    """'CMO, CPhO, CCO, CBO, CEO & CAAO'."""
    items = list(items)
    if len(items) < 2:
        return "".join(items)
    return ", ".join(items[:-1]) + " & " + items[-1]


def hub_title(year, pages):
    return f"Canadian Olympiad Results {year} — {_and_list(oy.olympiad.common for oy in pages)}"


def hub_description(year, pages, people, schools):
    n = sum(len(oy.results) for oy in pages)
    firsts = []
    for oy in pages:
        names = _winner_names(oy)
        if len(names) == 1:
            firsts.append(f"{names[0]} ({oy.olympiad.common})")
    text = (f"Canadian olympiad results for {year}: {join_words([oy.olympiad.abbr for oy in pages])}. "
            f"{n} results for {people} students from {schools} schools.")
    return fit(f"{text} 1st: {join_words(firsts)}." if firsts else "", text)
