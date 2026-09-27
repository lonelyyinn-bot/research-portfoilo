"""Site-wide configuration for the Canadian Olympiads static site.

Everything a maintainer is likely to change lives here or in the two alias
files (person_aliases.json, school_aliases.json). The build never edits the
workbook; these settings only control how its contents are presented.
"""

# --------------------------------------------------------------------------
# Site identity and paths
# --------------------------------------------------------------------------

SITE_NAME = "Canadian Olympiads"            # title suffix, og:site_name, WebSite JSON-LD
BRAND_TEXT = "canadianolympiads.ca"         # site title shown in the header bar
SITE_ALTERNATE_NAMES = ["canadianolympiads.ca"]   # WebSite JSON-LD alternateName
ARCHIVE_NAME = "Canadian Olympiad Results"  # home page H1

# Absolute origin used for canonical URLs, og:url, JSON-LD and the sitemaps.
# Override with the SITE_URL environment variable or `--site-url`.
DEFAULT_SITE_URL = "https://canadianolympiads.ca"

WORKBOOK_PATH = "data/Canadian_Olympiad_Results_CBO_2026_FINAL.xlsx"
MASTER_CSV_PATH = "data/master_results.csv"
ENTITY_IDS_PATH = "data/entity_ids.json"
PERSON_ALIASES_PATH = "person_aliases.json"
SCHOOL_ALIASES_PATH = "school_aliases.json"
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
#   common - short form used in hub titles and copy ("CPhO 2026 results")
#   redirect_aliases - extra /olympiads/<alias>/ paths that 301 to the slug
#   official_url / official_label - the olympiad's own results page, linked
#            from the home page, the olympiad page and every year page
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
        "official_url": "https://cms.math.ca/competitions/cmo/",
        "official_label": "Canadian Mathematical Society: Canadian Mathematical Olympiad",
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
        "official_url": "https://outreach.phas.ubc.ca/exams-and-competitions/cap-high-school-prize-exam/cap-english/",
        "official_label": "UBC CAP High School Prize Exam results",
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
        "official_url": "https://cemc.uwaterloo.ca/contests/ccc/ioi",
        "official_label": "University of Waterloo CEMC: Canadian Computing Olympiad and IOI",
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
        "official_url": "https://www.canadianbiologyolympiad.ca/",
        "official_label": "Canadian Biology Olympiad website",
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
        "official_url": "https://www.ceo-oec.ca/history",
        "official_label": "Canadian Economics Olympiad history",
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
        "official_url": "https://caao.ca/results/caao-results/",
        "official_label": "CAAO results",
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

# Year hubs (/results/<year>/) are generated for years with results in at
# least this many olympiads; other years link straight to their one page.
HUB_MIN_OLYMPIADS = 2

# --------------------------------------------------------------------------
# Extra permanent redirects (alias path -> canonical path). Written to
# dist/_redirects (Netlify, Cloudflare Pages), dist/.htaccess (Apache) and
# dist/vercel.json (Vercel). No duplicate pages are ever generated for them.
# The /olympiads/<alias>/ redirects come from "redirect_aliases" above.
# PREFIX_REDIRECTS also map every path below the prefix (/students/x/ ->
# /people/x/).
# --------------------------------------------------------------------------

REDIRECTS = [
    ("/canadian-physics-olympiad-2026/", "/olympiads/canadian-physics-olympiad/2026/"),
    ("/cpho-2026/", "/olympiads/canadian-physics-olympiad/2026/"),
]

PREFIX_REDIRECTS = [
    ("/students/", "/people/"),
    ("/cpho/", "/olympiads/canadian-physics-olympiad/"),
    ("/cap-prize-exam/", "/olympiads/canadian-physics-olympiad/"),
    ("/cap-high-school-prize-exam/", "/olympiads/canadian-physics-olympiad/"),
]

# --------------------------------------------------------------------------
# Priority (SEO) group: students with a result ranked 1..PRIORITY_TOP_N in
# the latest year get richer titles, descriptions and cross-links. The score
# used to order them is written to reports/ only and never shown on the site.
# --------------------------------------------------------------------------

PRIORITY_YEAR = None      # None = latest year present in the workbook
PRIORITY_TOP_N = 10

# Students ranked 1..FEATURED_LEADERBOARD_TOP_N on the overall "Leaderboard"
# sheet are linked from the home page and the overall leaderboard's top list.
# Their headline result is their strongest result (best rank, then most
# recent).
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
            "Unionville High School placed 1st in the 2026 CPhO / CAP High School Prize "
            "Exam. View the complete national results."
        ),
        "intro_podium": [],   # the opening names the 1st place only
        "intro_closing": "The complete 2026 national results are listed below.",
        "top_list_heading": "Top 2026 Canadian Physics Olympiad Results",
    },
    "/olympiads/canadian-physics-olympiad/": {
        "title": "Canadian Physics Olympiad Results & Rankings | CPhO / CAP",
        "intro": (
            "Browse Canadian Physics Olympiad / CAP High School Prize Exam results by "
            "year, including national rankings, schools and competitor profiles."
        ),
    },
    "/olympiads/canadian-mathematical-olympiad/2026/": {
        "title": "Canadian Mathematical Olympiad 2026 Results | CMO Rankings",
    },
    "/results/2026/": {
        "title": "Canadian Olympiad Results 2026 — CMO, CPhO, CCO, CBO, CEO & CAAO",
    },
    "/people/craig-vishwesh/": {
        "title": "Craig Vishwesh — 1st Canadian Physics Olympiad 2026 | Canadian Olympiads",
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

# Pages that must exist, be indexable and be listed in the sitemaps.
KEY_PAGES = [
    "/",
    "/olympiads/canadian-physics-olympiad/",
    "/olympiads/canadian-physics-olympiad/2026/",
    "/people/craig-vishwesh/",
    "/schools/unionville-high-school/",
    "/results/2026/",
    "/leaderboard/",
    "/leaderboard/2026/",
]

# First lines of priority-urls.txt (in this order). The build appends the
# CMO 2026 page and the other 2026 CPhO and CMO top-group student profiles.
PRIORITY_URLS = [
    "/",
    "/olympiads/canadian-physics-olympiad/2026/",
    "/people/craig-vishwesh/",
    "/olympiads/canadian-physics-olympiad/",
    "/results/2026/",
    "/leaderboard/2026/",
    "/schools/unionville-high-school/",
]

# Searches the CPhO 2026 page should answer. The audit checks that every word
# of each search appears on the page (title or visible text); the copy is
# written naturally, so most searches are not repeated word for word.
CPHO_2026_PHRASES = [
    "Canadian Physics Olympiad 2026",
    "Canadian Physics Olympiad results 2026",
    "Canadian Physics Olympiad results",
    "Canadian Physics Olympiad rankings",
    "CPhO 2026",
    "CPhO results 2026",
    "CAP Prize Exam 2026",
    "CAP High School Prize Exam 2026",
    "Craig Vishwesh Canadian Physics Olympiad",
    "Canadian Physics Olympiad Craig Vishwesh",
    "Craig Vishwesh physics olympiad",
    "Craig Vishwesh CPhO",
    "Craig Vishwesh CAP Prize Exam",
]

# The two most important pages; the build writes PRIORITY-PAGES-REPORT.md
# with a PASS/FAIL line for each of their checks.
PRIMARY_PAGES = {
    "cpho_2026": "/olympiads/canadian-physics-olympiad/2026/",
    "craig": "/people/craig-vishwesh/",
    "school": "/schools/unionville-high-school/",
    "archive": "/olympiads/canadian-physics-olympiad/",
    "hub": "/results/2026/",
}

# URLs that must never exist as pages (one page per search intent).
DOORWAY_PATHS = [
    "/craig-vishwesh-canadian-physics-olympiad/",
    "/craig-vishwesh-cpho-2026/",
    "/canadian-physics-olympiad-craig-vishwesh/",
    "/cpho/2026/",
    "/cap-prize-exam/2026/",
    "/cap-high-school-prize-exam/2026/",
    "/olympiads/cpho/2026/",
    "/canadian-physics-olympiad-2026/",
    "/students/craig-vishwesh/",
    "/people/c-vishwesh/",
    "/people/craig-vishwesh-2/",
]
