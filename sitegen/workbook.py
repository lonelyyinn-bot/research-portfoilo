"""Read the results workbook exactly as recorded.

Only whitespace is normalized (NFC Unicode, single spaces, no padding).
Ranks, awards, names, schools and points are kept as stored. Any structural
surprise (missing sheet, renamed column, wrong type, contest/year mismatch)
stops the build with a message pointing at the sheet and row.
"""

import datetime
import re
from dataclasses import dataclass, field

import openpyxl

from .text import clean

COMPETITION_HEADER = ["Contest", "Rank", "Name", "School", "Medal / Award", "Year", "Points"]
OVERALL_LEADERBOARD_HEADER = ["Rank", "Name", "School", "Total Points"]
TOTAL = "Total Points"
STUDENTS = "Scoring Students"


class WorkbookError(Exception):
    pass


@dataclass(frozen=True)
class RawResult:
    contest: str          # olympiad code (worksheet name), e.g. "CPhO-CAP"
    contest_label: str    # workbook "Contest" value, e.g. "CPhO/CAP 2026"
    year: int
    rank: int
    name: str
    school: str
    award: str
    points: float
    sheet: str
    row: int


@dataclass
class LeaderboardRow:
    rank: int
    name: str
    school: str
    points: dict          # olympiad code -> points (yearly sheets only)
    total: float
    row: int


@dataclass
class SchoolLeaderboardRow:
    rank: int
    school: str
    points: dict
    total: float
    students: int
    row: int


@dataclass
class Leaderboard:
    sheet: str
    year: int | None      # None for the overall (all-years) sheet
    columns: list         # olympiad codes in sheet order
    rows: list


@dataclass
class Scoring:
    base_points: list = field(default_factory=list)   # [(rank, points)]
    multipliers: list = field(default_factory=list)   # [(olympiad code, multiplier)]
    rules: list = field(default_factory=list)         # [(rule, value)]

    def rule(self, name, default=None):
        for rule, value in self.rules:
            if rule == name:
                return value
        return default


@dataclass
class Workbook:
    path: str
    modified: datetime.datetime | None
    sheet_names: list
    results: list
    leaderboards: list
    school_leaderboards: list
    scoring: Scoring


def _header(ws):
    row = next(ws.iter_rows(min_row=1, max_row=1, values_only=True), ())
    values = [clean(v) if isinstance(v, str) else v for v in row]
    while values and values[-1] is None:
        values.pop()
    return values


def _is_blank(values):
    return all(v is None or (isinstance(v, str) and not v.strip()) for v in values)


def _int(value, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != int(value):
        raise WorkbookError(f"{where}: expected a whole number, found {value!r}")
    return int(value)


def _number(value, where):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise WorkbookError(f"{where}: expected a number, found {value!r}")
    return value


def _text(value, where):
    if not isinstance(value, str) or not value.strip():
        raise WorkbookError(f"{where}: expected text, found {value!r}")
    return clean(value)


def _read_competition(ws, olympiad):
    header = _header(ws)
    if header[:len(COMPETITION_HEADER)] != COMPETITION_HEADER:
        raise WorkbookError(f"Sheet {ws.title!r}: expected columns {COMPETITION_HEADER}, found {header}")
    results = []
    for row_number, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        values = list(values[:len(COMPETITION_HEADER)])
        if _is_blank(values):
            continue
        where = f"Sheet {ws.title!r} row {row_number}"
        contest_label, rank, name, school, award, year, points = values
        contest_label = _text(contest_label, where + " (Contest)")
        year = _int(year, where + " (Year)")
        expected = f"{olympiad['label']} {year}"
        if contest_label != expected:
            raise WorkbookError(f"{where}: Contest {contest_label!r} does not match {expected!r}")
        results.append(RawResult(
            contest=olympiad["code"],
            contest_label=contest_label,
            year=year,
            rank=_int(rank, where + " (Rank)"),
            name=_text(name, where + " (Name)"),
            school=_text(school, where + " (School)"),
            award=_text(award, where + " (Medal / Award)"),
            points=_number(points, where + " (Points)"),
            sheet=ws.title,
            row=row_number,
        ))
    if not results:
        raise WorkbookError(f"Sheet {ws.title!r} has no results")
    return results


def _read_leaderboard(ws, codes, year):
    header = _header(ws)
    where_sheet = f"Sheet {ws.title!r}"
    if year is None and header == OVERALL_LEADERBOARD_HEADER:
        columns = []
    else:
        if header[:3] != ["Rank", "Name", "School"] or header[-1] != TOTAL:
            raise WorkbookError(f"{where_sheet}: unexpected columns {header}")
        columns = header[3:-1]
        unknown = [c for c in columns if c not in codes]
        if unknown:
            raise WorkbookError(f"{where_sheet}: unknown olympiad columns {unknown}")
    rows = []
    for row_number, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        values = list(values[:len(header)])
        if _is_blank(values):
            continue
        where = f"{where_sheet} row {row_number}"
        points = {code: _number(values[3 + i], f"{where} ({code})") for i, code in enumerate(columns)}
        rows.append(LeaderboardRow(
            rank=_int(values[0], where + " (Rank)"),
            name=_text(values[1], where + " (Name)"),
            school=_text(values[2], where + " (School)"),
            points=points,
            total=_number(values[len(header) - 1], where + f" ({TOTAL})"),
            row=row_number,
        ))
    return Leaderboard(sheet=ws.title, year=year, columns=columns, rows=rows)


def _read_school_leaderboard(ws, codes, year):
    header = _header(ws)
    where_sheet = f"Sheet {ws.title!r}"
    if header[:2] != ["Rank", "School"] or header[-2:] != [TOTAL, STUDENTS]:
        raise WorkbookError(f"{where_sheet}: unexpected columns {header}")
    columns = header[2:-2]
    unknown = [c for c in columns if c not in codes]
    if unknown:
        raise WorkbookError(f"{where_sheet}: unknown olympiad columns {unknown}")
    rows = []
    for row_number, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        values = list(values[:len(header)])
        if _is_blank(values):
            continue
        where = f"{where_sheet} row {row_number}"
        rows.append(SchoolLeaderboardRow(
            rank=_int(values[0], where + " (Rank)"),
            school=_text(values[1], where + " (School)"),
            points={code: _number(values[2 + i], f"{where} ({code})") for i, code in enumerate(columns)},
            total=_number(values[-2], where + f" ({TOTAL})"),
            students=_int(values[-1], where + f" ({STUDENTS})"),
            row=row_number,
        ))
    return Leaderboard(sheet=ws.title, year=year, columns=columns, rows=rows)


def _read_scoring(ws):
    header = _header(ws)
    scoring = Scoring()

    def column(name):
        return header.index(name) if name in header else None

    rank_col, base_col = column("Rank"), column("Base Points")
    olympiad_col, mult_col = column("Olympiad"), column("Multiplier")
    rule_col, value_col = column("Rule"), column("Value")
    for row_number, values in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        where = f"Sheet {ws.title!r} row {row_number}"
        if rank_col is not None and values[rank_col] is not None:
            scoring.base_points.append((_int(values[rank_col], where), _number(values[base_col], where)))
        if olympiad_col is not None and values[olympiad_col] is not None:
            scoring.multipliers.append((_text(values[olympiad_col], where), _number(values[mult_col], where)))
        if rule_col is not None and values[rule_col] is not None:
            scoring.rules.append((_text(values[rule_col], where), values[value_col]))
    return scoring


def load(path, olympiads):
    try:
        wb = openpyxl.load_workbook(path, data_only=True, read_only=False)
    except FileNotFoundError:
        raise WorkbookError(f"Workbook not found: {path}") from None
    codes = [o["code"] for o in olympiads]
    names = wb.sheetnames
    missing = [code for code in codes if code not in names]
    if missing:
        raise WorkbookError(f"Workbook is missing competition sheets: {missing}")

    results = []
    for olympiad in olympiads:
        results.extend(_read_competition(wb[olympiad["code"]], olympiad))

    leaderboards, school_leaderboards = [], []
    for name in names:
        if name == "Leaderboard":
            leaderboards.append(_read_leaderboard(wb[name], codes, None))
        elif match := re.fullmatch(r"Leaderboard (\d{4})", name):
            leaderboards.append(_read_leaderboard(wb[name], codes, int(match.group(1))))
        elif name == "School Leaderboard":
            school_leaderboards.append(_read_school_leaderboard(wb[name], codes, None))
        elif match := re.fullmatch(r"School Leaderboard (\d{4})", name):
            school_leaderboards.append(_read_school_leaderboard(wb[name], codes, int(match.group(1))))

    scoring = _read_scoring(wb["Scoring"]) if "Scoring" in names else Scoring()
    return Workbook(
        path=str(path),
        modified=wb.properties.modified,
        sheet_names=names,
        results=results,
        leaderboards=leaderboards,
        school_leaderboards=school_leaderboards,
        scoring=scoring,
    )
