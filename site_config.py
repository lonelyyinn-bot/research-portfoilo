"""Site-wide configuration for the Canadian Olympiads static site.

Everything a maintainer is likely to change lives here or in ``aliases.py``.
The build never edits the workbook; these settings only control how its
contents are presented.
"""

# --------------------------------------------------------------------------
# Site identity and paths
# --------------------------------------------------------------------------

SITE_NAME = "Canadian Olympiads"            # og:site_name and title suffix
ARCHIVE_NAME = "Canadian Olympiad Results"  # visible archive name (home H1)

# Absolute origin used for canonical URLs, og:url, JSON-LD and sitemap.xml.
# Override with the SITE_URL environment variable or `--site-url`.
DEFAULT_SITE_URL = "https://canadianolympiads.ca"

WORKBOOK_PATH = "data/Canadian_Olympiad_Results_CBO_2026_FINAL.xlsx"
MASTER_CSV_PATH = "data/master_results.csv"
OUTPUT_DIR = "dist"
REPORTS_DIR = "reports"

# --------------------------------------------------------------------------
# Olympiads (one entry per competition sheet, in workbook order)
#
#   code   - worksheet name, also used in leaderboard column headers
#   label  - prefix of the workbook "Contest" column, e.g. "CPhO/CAP 2026"
#   slug   - URL segment under /olympiads/
#   name   - full friendly name
#   short  - name used in H1s and titles
#   abbr   - abbreviation shown in tables
#   common - short form used in captions ("CPhO results 2026")
#   redirect_aliases - extra /olympiads/<alias>/ paths that 301 to the slug
# --------------------------------------------------------------------------

OLYMPIADS = [
    {
        "code": "CMO",
        "label": "CMO",
        "slug": "canadian-mathematical-olympiad",
        "name": "Canadian Mathematical Olympiad",
        "short": "Canadian Mathematical Olympiad",
        "abbr": "CMO",
        "common": "CMO",
        "redirect_aliases": ["cmo"],
    },
    {
        "code": "CPhO-CAP",
        "label": "CPhO/CAP",
        "slug": "canadian-physics-olympiad",
        "name": "Canadian Physics Olympiad / CAP High School Prize Exam",
        "short": "Canadian Physics Olympiad",
        "abbr": "CPhO/CAP",
        "common": "CPhO",
        "redirect_aliases": [
            "cpho",
            "cpho-cap",
            "cap",
            "cap-prize-exam",
            "cap-high-school-prize-exam",
        ],
    },
    {
        "code": "CCO",
        "label": "CCO",
        "slug": "canadian-computing-olympiad",
        "name": "Canadian Computing Olympiad",
        "short": "Canadian Computing Olympiad",
        "abbr": "CCO",
        "common": "CCO",
        "redirect_aliases": ["cco"],
    },
    {
        "code": "CBO",
        "label": "CBO",
        "slug": "canadian-biology-olympiad",
        "name": "Canadian Biology Olympiad",
        "short": "Canadian Biology Olympiad",
        "abbr": "CBO",
        "common": "CBO",
        "redirect_aliases": ["cbo"],
    },
    {
        "code": "CEO",
        "label": "CEO",
        "slug": "canadian-economics-olympiad",
        "name": "Canadian Economics Olympiad",
        "short": "Canadian Economics Olympiad",
        "abbr": "CEO",
        "common": "CEO",
        "redirect_aliases": ["ceo"],
    },
    {
        "code": "CAAO",
        "label": "CAAO",
        "slug": "canadian-astronomy-and-astrophysics-olympiad",
        "name": "Canadian Astronomy and Astrophysics Olympiad",
        "short": "Canadian Astronomy and Astrophysics Olympiad",
        "abbr": "CAAO",
        "common": "CAAO",
        "redirect_aliases": ["caao"],
    },
]

# Award values that are Honourable Mentions. Titles and summaries describe
# these by the award ("Honourable Mention") instead of an ordinal placement;
# the Rank column still shows the workbook value unchanged.
HONOURABLE_MENTION_AWARDS = {"HM", "Honourable Mention"}
MEDAL_AWARDS = {"Gold", "Silver", "Bronze"}

# Schools that are shown and linked but are not organizations, so they are
# left out of the Person JSON-LD "affiliation" property.
NON_ORGANIZATION_SCHOOLS = {"Homeschool"}

# --------------------------------------------------------------------------
# Extra permanent redirects (alias path -> canonical path). Written to
# dist/_redirects (Netlify, Cloudflare Pages), dist/.htaccess (Apache) and
# dist/vercel.json (Vercel). No duplicate pages are ever generated for them.
# The /olympiads/<alias>/ redirects come from "redirect_aliases" above.
# --------------------------------------------------------------------------

REDIRECTS = [
    ("/canadian-physics-olympiad-2026/", "/olympiads/canadian-physics-olympiad/2026/"),
    ("/cpho-2026/", "/olympiads/canadian-physics-olympiad/2026/"),
    ("/students/", "/people/"),
]

# --------------------------------------------------------------------------
# Priority (SEO) group: students with a result ranked 1..PRIORITY_TOP_N in
# the latest year get richer titles, descriptions and cross-links. The score
# used to order them is written to reports/ only and never shown on the site.
# --------------------------------------------------------------------------

PRIORITY_YEAR = None      # None = latest year present in the workbook
PRIORITY_TOP_N = 10

# Students ranked 1..FEATURED_LEADERBOARD_TOP_N on the overall "Leaderboard"
# sheet get the same profile treatment as Craig Vishwesh: "#rank Olympiad
# year" title, "<Name> olympiad results." description, highlight line,
# "<year> <Olympiad>" section, and links from the home page, the overall
# leaderboard, their school page and their results page. Their headline
# result is their strongest result (best rank, then most recent).
FEATURED_LEADERBOARD_TOP_N = 20

# Pin a person's primary achievement (used in title/highlight) when needed.
PRIMARY_RESULT_OVERRIDES = {
    "craig-vishwesh": ("CPhO-CAP", 2026),
}

# Visible "<year> <Olympiad>" section on a profile (heading + one sentence).
FEATURED_RESULTS = {
    "craig-vishwesh": ("CPhO-CAP", 2026),
}

# --------------------------------------------------------------------------
# Exact page metadata requested for specific pages. Each value must stay
# true to the workbook: REQUIRED_FACTS are checked on every build and the
# build fails if the data no longer supports them.
# --------------------------------------------------------------------------

PAGE_OVERRIDES = {
    "/olympiads/canadian-physics-olympiad/2026/": {
        "title": "Canadian Physics Olympiad 2026 Results — Craig Vishwesh 1st | Canadian Olympiads",
        "og_title": "Canadian Physics Olympiad 2026 Results — Craig Vishwesh 1st",
        "description": (
            "Canadian Physics Olympiad 2026 results and rankings. Craig Vishwesh of "
            "Unionville High School placed 1st, followed by Lucas Guo and Nick Kamali. "
            "View the complete 2026 CPhO / CAP High School Prize Exam results."
        ),
        "intro_closing": "The complete 2026 national results are listed below.",
        "top_list_heading": "Top 2026 Canadian Physics Olympiad Results",
    },
    "/olympiads/canadian-physics-olympiad/": {
        "title": "Canadian Physics Olympiad Results & Historical Rankings | CPhO / CAP",
        "intro": (
            "Browse Canadian Physics Olympiad / CAP High School Prize Exam results by "
            "year, including student rankings, schools and individual competitor profiles."
        ),
    },
    "/olympiads/canadian-mathematical-olympiad/2026/": {
        "title": "Canadian Mathematical Olympiad 2026 Results | CMO Rankings",
    },
    "/people/craig-vishwesh/": {
        "title": "Craig Vishwesh — #1 Canadian Physics Olympiad 2026 | Olympiad Results",
        "description": (
            "Craig Vishwesh olympiad results. Craig Vishwesh of Unionville High School "
            "placed 1st in the 2026 Canadian Physics Olympiad / CAP High School Prize "
            "Exam. View his complete Canadian olympiad results."
        ),
    },
}

# (contest code, year, rank, name as recorded, school as recorded)
REQUIRED_FACTS = [
    ("CPhO-CAP", 2026, 1, "Craig Vishwesh", "Unionville High School"),
    ("CPhO-CAP", 2026, 2, "Lucas Guo", "Sheshatshiu Innu School"),
    ("CPhO-CAP", 2026, 3, "Nick Kamali", "Laureates Academy for Gifted Students"),
]

# Pages that must exist, be indexable and be listed in sitemap.xml.
KEY_PAGES = [
    "/",
    "/olympiads/canadian-physics-olympiad/",
    "/olympiads/canadian-physics-olympiad/2026/",
    "/people/craig-vishwesh/",
    "/schools/unionville-high-school/",
    "/leaderboard/",
    "/leaderboard/2026/",
]

# Phrases the SEO audit reports on for the CPhO 2026 page (each should be
# present in visible text; they are written into the page copy naturally).
CPHO_2026_PHRASES = [
    "Canadian Physics Olympiad 2026",
    "Canadian Physics Olympiad results",
    "Canadian Physics Olympiad rankings",
    "CPhO 2026 results",
    "CPhO results 2026",
    "CAP Prize Exam 2026",
    "CAP High School Prize Exam 2026",
    "Canadian physics competition results",
]
