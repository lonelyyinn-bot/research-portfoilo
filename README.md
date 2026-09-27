# canadianolympiads.ca — Canadian Olympiad Results

A static website of Canadian national olympiad results, generated as plain
HTML from one Excel workbook and ready to host on Netlify:

| Code | Olympiad | Years |
|---|---|---|
| CMO | Canadian Mathematical Olympiad | 1969–2026 |
| CPhO-CAP | Canadian Physics Olympiad / CAP High School Prize Exam | 1994–2026 |
| CCO | Canadian Computing Olympiad | 2015–2026 |
| CBO | Canadian Biology Olympiad | 2011–2026 |
| CEO | Canadian Economics Olympiad | 2020–2026 |
| CAAO | Canadian Astronomy and Astrophysics Olympiad | 2021–2026 |

The current build has 2,219 results, 1,641 student pages, 419 school pages,
130 olympiad-year pages, 33 year pages and 12 leaderboards (2,247 HTML files).
The site shows the workbook's rows in the workbook's order, with ranks,
names, schools, awards and points exactly as recorded.

## Host it on Netlify

**Option 1 — drag and drop.** Open https://app.netlify.com/drop and drop the
*contents* of `dist/` (or the zip of it). `dist/_redirects`,
`dist/_headers` and `dist/404.html` are picked up automatically.

**Option 2 — connect this GitHub repository** (rebuilds on every push). New
site → Import from Git → pick the repository. `netlify.toml` sets everything:
build command `pip install -r requirements.txt && python build.py`, publish
directory `dist`, Python 3.11. The build runs every check and stops the deploy
if one fails.

Then, in Domain management, add `canadianolympiads.ca` as the primary domain
(plus `www.canadianolympiads.ca`) and enable HTTPS. `www` and `http://`
requests 301 to `https://canadianolympiads.ca/`. After launch follow
`SEO-LAUNCH-CHECKLIST.md` (Search Console, sitemap, priority URLs).

## Folder layout

```
build.py                    build script (entry point); runs all checks
seo_test.py                 crawl test: serves dist/ over HTTP and checks every URL
serve.py                    local preview server for dist/ (standard library only)
site_config.py              site name, domain, olympiads + official links, page texts, redirects
person_aliases.json         student name rules: aliases, splits, not-merged list
school_aliases.json         school name rules: aliases, kept-separate list
netlify.toml                Netlify build settings
sitegen/                    build code
  workbook.py               reads every sheet exactly, validates structure
  model.py                  students / schools / olympiads / leaderboards, slugs
  normalize.py              loads the alias files; stable IDs (data/entity_ids.json)
  seo.py                    generated copy, titles, descriptions, JSON-LD
  render.py                 pages, sitemaps, robots.txt, redirects, headers, search index
  icons.py, minify.py       favicons; HTML/CSS/JS minification
  export.py                 master dataset CSV
  validate.py               checks on the generated files
  reports.py                SEO-AUDIT.md, priority-urls.txt, data-quality report
templates/                  Jinja2 HTML templates
static/                     style.css, search.js, favicon.svg
data/
  Canadian_Olympiad_Results_CBO_2026_FINAL.xlsx   the source workbook
  master_results.csv        one row per result (generated)
  entity_ids.json           permanent ID of every student and school (generated; commit it)
dist/                       the generated website (deploy this folder)
SEO-AUDIT.md                every check, page counts, performance, human actions (generated)
PRIORITY-PAGES-REPORT.md    PASS/FAIL report for the CPhO 2026 page and Craig Vishwesh's page (generated)
SEO-LAUNCH-CHECKLIST.md     steps after the first deploy
priority-urls.txt           URLs to submit first in Search Console (generated)
reports/
  data-quality.md           duplicate names, possible duplicates, aliases, missing values (generated)
  crawl.csv                 one row per crawled URL: status, title, canonical, H1, links (generated)
```

## Build

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python build.py
```

The build takes about 20 seconds. It reads the workbook, rebuilds `dist/`
from scratch, writes the data files, then checks the result twice: it
re-parses every generated page (`sitegen/validate.py`) and crawls the site over
HTTP (`seo_test.py`). It exits with status 1 if the workbook structure is
unexpected or any check fails. The same inputs always produce the same files.

The domain is `https://canadianolympiads.ca` (`DEFAULT_SITE_URL` in
`site_config.py`); `--site-url` or `SITE_URL` override it for a test deploy.

## Preview locally

```bash
python serve.py                    # then open http://127.0.0.1:8000/
python seo_test.py                 # re-run only the crawl test
```

`serve.py` serves `dist/` the way Netlify does: `/path/` serves
`/path/index.html`, `/path` 301s to `/path/`, the rules in `dist/_redirects`
apply and unknown URLs get `404.html` with a 404 status.

## Updating results

1. Replace the workbook in `data/` (or pass `--workbook path/to/new.xlsx`).
   Keep the sheet names and columns:
   `Contest | Rank | Name | School | Medal / Award | Year | Points` for the six
   competition sheets, plus `Scoring`, `Leaderboard`, `Leaderboard YYYY`,
   `School Leaderboard` and `School Leaderboard YYYY`. New years and new
   leaderboard years are picked up automatically, including the "Top Students
   YYYY" and "Top Schools YYYY" tabs.
2. Run `python build.py` and read `reports/data-quality.md` for new name or
   school variants.
3. Commit everything, including `data/entity_ids.json`, and deploy.

`PAGE_OVERRIDES` in `site_config.py` holds the exact texts requested for the
CPhO 2026 page, the CPhO archive page, the CMO 2026 page, the 2026 year page
and Craig Vishwesh's page. `REQUIRED_FACTS` lists the workbook facts those
texts depend on; if a new workbook contradicts them, the build stops.

## Names and schools

Tables always show the name and school exactly as recorded. The two JSON files
only decide which page a recorded value links to:

- `school_aliases.json` → `aliases` merges obvious variants (`U. T. S.` →
  University of Toronto Schools, `Maisoneuve` → Collège de Maisonneuve, …;
  52 in total). `kept_separate` lists look-alikes that are different schools.
- `person_aliases.json` → `aliases` merges spelling or order variants of one
  student (`Zhao Yufei` → Yufei Zhao); `splits` separates different students
  who share a name (`Adrian Tang`, CMO 1998 vs CAAO 2021–2023); `not_merged`
  lists probable variants left separate because the workbook does not prove
  them.
- Values that differ only by case, accents, punctuation or spacing are merged
  automatically. `—` and `Redacted for privacy` are shown but never linked.

Every student and school has a permanent ID (`P00001`, `S00001`) in
`data/entity_ids.json`, used in `data/master_results.csv`. IDs are never
reused; if a page's slug changes, the old URL 301s to the new one.

## Pages and URLs

| URL | Content |
|---|---|
| `/` | what the site covers, latest results, olympiads with their official results links, every year, overall top 20 |
| `/results/` | every year, with the olympiads held that year |
| `/results/{year}/` | one year (1994–2026): all olympiads, top results, leaderboard, schools |
| `/olympiads/` | the six olympiads with every year linked |
| `/olympiads/{olympiad}/` | olympiad page: every year, latest result, results by year, source |
| `/olympiads/{olympiad}/{year}/` | full results table, top results, related results, all years, source |
| `/people/`, `/people/{name}/` | students A–Z; one page per student with every result |
| `/schools/`, `/schools/{school}/` | schools A–Z; one page per school with every result |
| `/leaderboard/`, `/leaderboard/{year}/` | overall and yearly leaderboards (2022–2026) |
| `/leaderboard/schools/`, `/leaderboard/{year}/schools/` | school leaderboards |

The tabs are Results, Olympiads, Leaderboard, Students, Schools, Top Students
2026 (`/leaderboard/2026/`) and Top Schools 2026
(`/leaderboard/2026/schools/`).

## SEO

- Complete static HTML: unique title and meta description, canonical URL,
  `index,follow`, OpenGraph/Twitter tags, visible breadcrumbs with matching
  `BreadcrumbList` JSON-LD. Site name "Canadian Olympiads" (title suffix,
  `og:site_name`, `WebSite` JSON-LD with alternate name canadianolympiads.ca).
- Titles: `Canadian Physics Olympiad 2026 Results — Craig Vishwesh 1st`
  (59 characters, no site name), `Craig Vishwesh — 1st Canadian Physics
  Olympiad 2026 | Canadian Olympiads`, `Unionville High School Olympiad
  Results | Canadian Olympiads`, `Canadian Olympiad Results 2026 — CMO,
  CPhO, CCO, CBO, CEO & CAAO`.
- Meta descriptions are at most 155 characters so they show in full in
  search results; each generator shortens itself step by step (dropping the
  school, then the closing "View …" sentence) and the build fails above 160.
  For example `Canadian Physics Olympiad 2026 results. Craig Vishwesh of
  Unionville High School placed 1st. View the complete CPhO / CAP national
  rankings.`
- Structured data: `WebPage` + `Person` on student pages, `WebPage` +
  `ItemList` (the visible table) on results pages, `WebSite` on the home page.
- Every table has a caption, header and body; every name and school links to
  its page; every results year links to its year page.
- `/sitemap.xml` is a sitemap index of `sitemap-static.xml`,
  `sitemap-results.xml`, `sitemap-people.xml` and `sitemap-schools.xml`
  (canonical pages only; `lastmod` is the date the workbook was saved).
- Fast: no fonts, no images, one 5 KB stylesheet, one small deferred search
  script; the search index loads only when the search box is used.
- No hidden text and no disclaimers; the checks fail the build otherwise.

## Redirects (301)

Generated into `dist/_redirects` (Netlify), `dist/.htaccess` (Apache) and
`dist/vercel.json` (Vercel):

- `www.` and `http://` → `https://canadianolympiads.ca/` (Netlify)
- `/cpho/…`, `/cap-prize-exam/…`, `/cap-high-school-prize-exam/…`,
  `/olympiads/cpho/…`, `/olympiads/cap-prize-exam/…`, `/cpho-2026/`,
  `/canadian-physics-olympiad-2026/` → the Canadian Physics Olympiad pages
- `/students/…` → `/people/…`
- every other recorded spelling of a student or school → its page
  (`/people/zhao-yufei/` → `/people/yufei-zhao/`)

## Checks

`python build.py` runs about 125 checks (listed in `SEO-AUDIT.md`), including:

- titles, descriptions and canonical URLs unique and correct; one H1 and one
  `<title>` per page; no noindex on indexable pages
- no broken links, no links to redirects, no query-string links; every
  sitemap URL returns 200; every page is reachable by links from the home page
- results tables complete in the raw HTML and in the workbook's order
- the exact CPhO 2026, CPhO archive, 2026 year page and Craig Vishwesh texts,
  and the two-way links between them (`PRIORITY-PAGES-REPORT.md`)
- redirects are a single 301 hop; a missing student page returns 404
- no hidden elements, no content-hiding CSS, no disclaimers
