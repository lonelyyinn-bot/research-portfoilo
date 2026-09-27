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
PERSON_SUFFIX = " | Olympiad Results"
ARCHIVE = "Canadian Olympiad Results archive"


def configure(cfg):
    global SITE_SUFFIX, ARCHIVE
    SITE_SUFFIX = f" | {cfg.SITE_NAME}"
    ARCHIVE = f"{cfg.ARCHIVE_NAME} archive"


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
    """Title fragment: '#1 Canadian Physics Olympiad 2026', 'Bronze CMO 2012'."""
    name = r.olympiad.short if full else r.olympiad.abbr
    if r.is_hm:
        return f"Honourable Mention {r.olympiad.abbr} {r.year}"
    if r.tied and r.medal:
        return f"{r.medal} {name} {r.year}"
    if r.tied:
        return f"Tied #{r.rank} {name} {r.year}"
    return f"#{r.rank} {name} {r.year}"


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
# People
# --------------------------------------------------------------------------

def _primary_first(person):
    if person.priority:
        primary = person.priority.primary
        return [primary] + sorted((r for r in person.results if r is not primary), key=lambda r: r.strength)
    return sorted(person.results, key=lambda r: r.strength)


def person_summary(person, link=True):
    results = person.results
    n = len(results)
    ordered = _primary_first(person)
    lead = ordered[0]
    if n == 1:
        return Rich(subject(person, lead, link), " ", result_clause(lead, link=link), ".")
    if len(person.years) == 1:
        return Rich(
            f"{person.name} is listed in the {ARCHIVE} for {count_word(n)} {lead.year} competitions: ",
            join_rich([result_clause(r, verb=False, link=link) for r in ordered]), ".")
    first, last = person.years[0], person.years[-1]
    if person.priority:
        extras = [r for r in person.priority.results if r is not lead]
        out = Rich(subject(person, lead, link), " ", result_clause(lead, link=link))
        if extras:
            out.add(" and ").add(join_rich([result_clause(r, verb=False, link=link) for r in extras]))
        out.add(f". The archive lists {n} results for {person.name} from {first} to {last}")
        mentioned = [lead] + extras
        others = [r for r in ordered if r not in mentioned]
        firsts = sorted((r for r in others if r.rank == 1 and not r.is_hm),
                        key=lambda r: (r.olympiad.order, r.year))
        if len(firsts) >= 2:
            items = [Rich().link(f"{r.olympiad.abbr} {r.year}", r.oy.url) if link
                     else Rich(f"{r.olympiad.abbr} {r.year}") for r in firsts]
            out.add(", including 1st places in ").add(join_rich(items))
        elif others:
            out.add(", including ").add(result_clause(others[0], verb=False, link=link))
        return out.add(".")
    names = join_words([o.short for o in person.olympiads])
    out = Rich(f"{person.name} is listed in the {ARCHIVE} with {n} results in the {names} from {first} to {last}.")
    firsts = [r for r in ordered if r.rank == 1 and not r.is_hm]
    if len(firsts) >= 2:
        items = [Rich().link(f"{r.olympiad.abbr} {r.year}", r.oy.url) if link else Rich(f"{r.olympiad.abbr} {r.year}")
                 for r in sorted(firsts, key=lambda r: (r.olympiad.order, r.year))]
        out.add(" First-place results: ").add(join_rich(items)).add(".")
    else:
        out.add(" Best result: ").add(result_clause(lead, verb=False, link=link)).add(".")
    return out


def person_highlight(person):
    r = person.priority.primary
    return f"{cap(placement_award(r))} — {r.olympiad.short} / {r.olympiad.code} {r.year}"


def person_title(person):
    if person.priority:
        title = f"{person.name} — {title_token(person.priority.primary)}"
        if person.priority.secondary:
            title += f", {title_token(person.priority.secondary, full=False)}"
        return title + PERSON_SUFFIX
    tokens = []
    seen = set()
    for r in sorted(person.results, key=lambda r: r.strength):
        token = title_token(r, full=False)
        if token not in seen:
            tokens.append(token)
            seen.add(token)
        if len(tokens) == 2:
            break
    return f"{person.name} — {', '.join(tokens)}{PERSON_SUFFIX}"


def person_description(person):
    if person.priority:
        lead = person.priority.primary
        secondary = person.priority.secondary
        if person.priority.featured:
            # Same shape as Craig Vishwesh's description.
            extras = [secondary] if secondary else []
        else:
            extras = [r for r in person.priority.results if r is not lead]
            if secondary and secondary not in extras:
                extras.append(secondary)
        out = Rich(subject(person, lead, link=False), " ", result_clause(lead, link=False))
        if extras:
            out.add(" and ").add(join_rich([result_clause(r, verb=False, link=False) for r in extras]))
        if person.priority.featured:
            return (f"{person.name} olympiad results. {out.text}. "
                    f"View {person.name}'s complete Canadian olympiad results.")
        out.add(f". View all Canadian olympiad results for {person.name}.")
        return out.text
    if len(person.results) == 1:
        return person_summary(person, link=False).text + f" View all Canadian olympiad results for {person.name}."
    best = sorted(person.results, key=lambda r: r.strength)[:3]
    clauses = join_words([result_clause(r, verb=False, link=False).text for r in best], "and")
    schools = [s.name for s in person.schools[:2]]
    text = (f"{person.name}'s Canadian olympiad results: {clauses}. "
            f"{len(person.results)} results, {year_range(person.years)}")
    if schools:
        text += f", representing {join_words(schools)}"
    return text + "."


def featured_sentence(person, r):
    """'Craig Vishwesh placed 1st in the 2026 Canadian Physics Olympiad /
    CAP High School Prize Exam representing Unionville High School.'"""
    out = Rich(f"{person.name} ")
    if r.is_hm:
        out.add("received an Honourable Mention in the ")
    elif r.tied:
        out.add(f"tied for {ordinal(r.rank)}" + (f" ({r.award})" if r.has_award else "") + " in the ")
    else:
        out.add(f"placed {ordinal(r.rank)}" + (f" ({r.award})" if r.has_award else "") + " in the ")
    out.add(f"{r.year} ").link(r.olympiad.short, r.oy.url)
    rest = r.olympiad.name[len(r.olympiad.short):]
    if rest:
        out.add(rest)
    if r.school:
        out.add(" representing ").add(school_ref(r.school))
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
# Schools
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
    out = Rich(f"{school.name} has {n} {plural(n, 'result')} by {m} {plural(m, 'student')} in the "
               f"{ARCHIVE}, in the {names}, {year_range(school.years)}.")
    best = min(school.results, key=lambda r: r.strength)
    if best.person:
        out.add(" Top result: ").link(best.person.name, best.person.url).add(" ")
        out.add(result_clause(best)).add(".")
    return out


def school_title(school):
    best = min(school.results, key=lambda r: r.strength)
    return f"{school.name} Olympiad Results — {title_token(best, full=False)}{SITE_SUFFIX}"


def school_description(school):
    n, m = len(school.results), len(school.persons)
    abbrs = join_words([o.abbr for o in school.olympiads])
    best = min(school.results, key=lambda r: r.strength)
    text = (f"{school.name} in the {ARCHIVE}: {n} {plural(n, 'result')} by {m} {plural(m, 'student')} "
            f"in {abbrs}, {year_range(school.years)}. Top result: "
            f"{result_clause(best, verb=False, link=False).text}")
    if best.person:
        text += f" ({best.person.name})"
    return text + "."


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


def year_intro(oy, closing=None):
    """Opening copy: podium sentences plus a closing line."""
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
    for rank in (2, 3):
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
    names = _winner_names(oy)
    base = f"{oy.olympiad.short} {oy.year} Results"
    if len(names) == 1:
        return f"{base} — {names[0]} 1st{SITE_SUFFIX}"
    if names:
        return f"{base} — {' & '.join(names)} Tied 1st{SITE_SUFFIX}"
    return base + SITE_SUFFIX


def year_description(oy):
    firsts = _podium_group(oy, 1)
    parts = [f"{oy.olympiad.short} {oy.year} results and rankings."]
    if firsts:
        who = join_words([(r.person.name if r.person else r.name) + (f" of {r.school.name}" if r.school else "")
                          for r in firsts])
        sentence = f" {who} {'placed' if len(firsts) == 1 else 'tied for'} 1st"
        followers = [r.person.name if r.person else r.name
                     for rank in (2, 3) for r in _podium_group(oy, rank)]
        if followers:
            sentence += f", followed by {join_words(followers)}"
        parts.append(sentence + ".")
    n = len(oy.results)
    has_awards = any(r.has_award for r in oy.results)
    parts.append(f" View all {n} {oy.olympiad.abbr} {oy.year} {plural(n, 'result')} with schools"
                 f"{', awards' if has_awards else ''} and points.")
    return "".join(parts)


def year_about(oy, model):
    """Short explanatory paragraphs under the results table."""
    paragraphs = []
    o, y = oy.olympiad, oy.year
    if o.code == "CPhO-CAP":
        paragraphs.append(Rich(
            f"In this archive, “{o.short}” refers to the {o.name}, recorded as {o.abbr} in the source "
            f"workbook. The {o.common} {y} results above therefore also cover the CAP High School Prize "
            f"Exam {y} (CAP Prize Exam {y})."))
        ranks = [r.rank for r in oy.results]
        ties = " with shared ranks" if len(set(ranks)) != len(ranks) else ""
        paragraphs.append(Rich(
            f"The table gives the {o.short} rankings for {y} as recorded: {len(ranks)} students, "
            f"ranked {min(ranks)} to {max(ranks)}{ties}. For other years of Canadian physics competition "
            f"results, see ").link(f"all {o.short} results", o.url).add(
            f" ({year_range(o.years)})."))
    start = model.leaderboard_start
    board = model.board("people", y)
    if board:
        paragraphs.append(Rich("Points are the leaderboard points recorded in the source workbook and count toward the ")
                          .link(f"{y} Canadian Olympiad Leaderboard", board.url).add("."))
    elif start and y < start:
        paragraphs.append(Rich(
            f"Points are the leaderboard points recorded in the source workbook. Leaderboard scoring begins in "
            f"{start}, so {y} results are recorded with 0 points."))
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
    awards = "awards, " if any(r.has_award for r in results) else ""
    return (f"{o.name} ({o.abbr}) results by year, {year_range(o.years)}: {len(results)} ranked results for "
            f"{len(people)} students, with schools, {awards}points and links to every student profile.")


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
    data = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": person.name,
        "url": absolute(person.url),
    }
    affiliations = [{"@type": "Organization", "name": s.name, "url": absolute(s.url)} for s in schools]
    if affiliations:
        data["affiliation"] = affiliations[0] if len(affiliations) == 1 else affiliations
    return data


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


def website_ld(name, absolute):
    return {"@context": "https://schema.org", "@type": "WebSite", "name": name, "url": absolute("/")}
