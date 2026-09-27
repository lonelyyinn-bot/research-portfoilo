"""Write the normalized master results dataset (CSV)."""

import csv


def _number(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return repr(value) if isinstance(value, float) else str(value)


def write_master_csv(model, path, absolute):
    """One row per workbook result. The first seven columns are the master
    fields (contest, year, rank, name, school, award, points) exactly as
    recorded; the rest show how each row was linked."""
    fields = [
        "contest", "year", "rank", "name", "school", "award", "points",
        "olympiad", "person_id", "person", "person_url", "school_id", "canonical_school", "school_url",
        "source_sheet", "source_row",
    ]
    rows = sorted(model.results, key=lambda r: (r.olympiad.order, r.raw.row))   # workbook order
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fields)
        for r in rows:
            writer.writerow([
                r.olympiad.code, r.year, r.rank, r.name, r.school_text, r.award, _number(r.points),
                r.olympiad.name,
                r.person.id if r.person else "",
                r.person.name if r.person else "",
                absolute(r.person.url) if r.person else "",
                r.school.id if r.school else "",
                r.school.name if r.school else "",
                absolute(r.school.url) if r.school else "",
                r.raw.sheet, r.raw.row,
            ])
    return len(rows)
