# Canadian Olympiad Results — static site

A searchable archive of Canadian national olympiad results, generated as plain
static HTML from one Excel workbook:

| Code | Olympiad | Years |
|---|---|---|
| CMO | Canadian Mathematical Olympiad | 1969–2026 |
| CPhO-CAP | Canadian Physics Olympiad / CAP High School Prize Exam | 1994–2026 |
| CCO | Canadian Computing Olympiad | 2015–2026 |
| CBO | Canadian Biology Olympiad | 2011–2026 |
| CEO | Canadian Economics Olympiad | 2020–2026 |
| CAAO | Canadian Astronomy and Astrophysics Olympiad | 2021–2026 |

The current build has 2,219 results, 1,641 student profiles, 419 school
profiles, 130 olympiad-year pages and 12 leaderboard pages (2,214 HTML files).
All of it is pre-built in `dist/`, ready to upload.

## Folder layout

```
build.py                 build script (entry point)
serve.py                 local preview server for dist/ (standard library only)
site_config.py           site URL, olympiad names/slugs, page overrides, redirects, priority settings
aliases.py               SCHOOL_ALIASES, PERSON_ALIASES, PERSON_SPLITS, placeholder values
sitegen/                 build code
  workbook.py            reads every sheet exactly, validates structure
  model.py               people / schools / olympiads / leaderboards, slugs, priority group
  seo.py                 all generated copy, titles, descriptions, JSON-LD
  render.py              writes pages, assets, sitemap.xml, robots.txt, redirects, search index
  export.py              writes the master dataset CSV
  validate.py            post-build checks, SEO audit and identity review reports
templates/               Jinja2 HTML templates
static/                  style.css, search.js, favicon.svg
data/
  Canadian_Olympiad_Results_CBO_2026_FINAL.xlsx   source of truth
  master_results.csv     normalized master dataset (generated)
dist/                    the generated website (deploy this folder)
reports/
  seo-audit.md           result of every post-build check (generated)
  identity-review.md     how names/schools were merged or split, plus a review list (generated)
```

## Build

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python build.py --site-url https://canadianolympiads.ca
```

The build takes about 6 seconds. It:

1. reads the workbook (`--workbook` to use another file),
2. rebuilds `dist/` from scratch,
3. writes `data/master_results.csv`,
4. re-parses every generated page and runs the audit (`reports/seo-audit.md`),
5. writes `reports/identity-review.md`.

It exits with status 1 if the workbook structure is unexpected (missing sheet,
renamed column, a Contest value that does not match its sheet and year) or if
any audit check fails. Output is deterministic: the same inputs produce
byte-identical files.

**Set the real domain before deploying.** Canonical URLs, `og:url`, JSON-LD
and `sitemap.xml` use absolute URLs. The default is
`https://canadianolympiads.ca` (the domain used in the brief's example); use
`--site-url`, the `SITE_URL` environment variable, or `DEFAULT_SITE_URL` in
`site_config.py` to change it, then rebuild.

## Preview locally

```bash
python serve.py                    # then open http://127.0.0.1:8000/
python serve.py --port 8080        # another port
```

`serve.py` serves `dist/` the way the production hosts do: `/path/` serves
`/path/index.html`, the 301 rules in `dist/_redirects` apply (so
`/olympiads/cpho/2026/` redirects to the canonical page), and unknown URLs get
`404.html` with a 404 status. `python -m http.server --directory dist` also
works, but it ignores the redirects and shows its own 404 page.

## Updating results

1. Replace `data/Canadian_Olympiad_Results_CBO_2026_FINAL.xlsx` (or pass
   `--workbook path/to/new.xlsx`). Keep the sheet names and columns:
   `Contest | Rank | Name | School | Medal / Award | Year | Points` for the six
   competition sheets, plus `Scoring`, `Leaderboard`, `Leaderboard YYYY`,
   `School Leaderboard` and `School Leaderboard YYYY`. New leaderboard years are
   picked up automatically.
2. Run the build and read `reports/identity-review.md` for new name/school
   variants.
3. Commit and deploy `dist/`.

`PAGE_OVERRIDES` in `site_config.py` holds the exact titles and descriptions
requested for the CPhO 2026 page, the CPhO archive page, the CMO 2026 page and
Craig Vishwesh's profile. `REQUIRED_FACTS` lists the workbook facts those
texts depend on; if a new workbook contradicts them, the build stops instead of
publishing a stale claim.

## Names and schools (aliases)

Results tables always show the name and school **exactly as recorded** in the
workbook. `aliases.py` only decides which profile a recorded value links to:

- `SCHOOL_ALIASES` merges obvious variants (`U. T. S.` → University of
  Toronto Schools, `Burnaby North` → Burnaby North Secondary School,
  `Maisoneuve` → Collège de Maisonneuve, …). 52 variants are merged; the
  school page lists every recorded spelling.
- `PERSON_ALIASES` merges spelling/order variants of one student (for example
  the CPhO/CAP 2006 list records names surname-first: `Zhao Yufei` →
  Yufei Zhao). The profile says how the name was recorded.
- `PERSON_SPLITS` separates different students who share a name
  (`Adrian Tang`, CMO 1998 vs CAAO 2021–2023). Each entry names the result and
  the separate profile's URL slug.
- Values that differ only by case, accents, punctuation or spacing are merged
  automatically.
- `—` and `Redacted for privacy` are placeholders: shown as recorded, never
  linked, no page.

Otherwise one name is one student, which is also how the workbook's own
leaderboards group results. `reports/identity-review.md` lists every alias and
split applied, students recorded at several schools or across many years, and
similar names at the same school (for example `Jonathan Zang` / `Jonathan
Zung`, UTS 2009/2010), so they can be merged or split by editing `aliases.py`.

Slugs are deterministic ASCII (`Collège Jean-de-Brébeuf` →
`college-jean-de-brebeuf`). If two profiles would get the same slug, the one
with the earliest result keeps it and the others get `-2`, `-3`, …; explicit
`PERSON_SPLITS` slugs are reserved first so URLs stay stable.

## Data rules

- **Master dataset** — `data/master_results.csv` has one row per result:
  `contest, year, rank, name, school, award, points` exactly as recorded,
  followed by the linked profile, canonical school and source sheet/row.
- **Ranks** are the workbook ranks; shared ranks are shown as ties.
  Honourable Mention results are described as "Honourable Mention" in titles
  and summaries rather than as a numbered place.
- **Points** are displayed with the workbook's `0.##` number format
  (at most two decimals, half-up): `944.9999999999999` shows as `945`,
  `2.1875` as `2.19`. The CSV keeps full precision. Results before 2022 carry
  0 points because leaderboard scoring starts in 2022; pages say so.
- **Leaderboards** reproduce the `Leaderboard*` and `School Leaderboard*`
  sheets row for row, including the school names as recorded there.
- Only whitespace is normalized when reading the workbook.
- Generated sentences use only workbook facts and avoid pronouns for students.

## Pages and URLs

| URL | Content |
|---|---|
| `/` | overview, latest results, olympiads, top 20 of the overall leaderboard |
| `/results/` | every olympiad-year page, newest first |
| `/olympiads/` | olympiads A–Z with every year linked |
| `/olympiads/{olympiad}/` | results by year with each year's 1st place |
| `/olympiads/{olympiad}/{year}/` | full results table, intro, previous/next year |
| `/people/` and `/people/{name}/` | students A–Z; one profile per student with every result |
| `/schools/` and `/schools/{school}/` | schools A–Z; one profile per school with every result |
| `/leaderboard/`, `/leaderboard/{year}/` | overall and yearly leaderboards (2022–2026) |
| `/leaderboard/schools/`, `/leaderboard/{year}/schools/` | school leaderboards |
| `/404.html` | not-found page (`noindex`) |

Olympiad slugs: `canadian-mathematical-olympiad`, `canadian-physics-olympiad`,
`canadian-computing-olympiad`, `canadian-biology-olympiad`,
`canadian-economics-olympiad`, `canadian-astronomy-and-astrophysics-olympiad`.

## SEO

- Every page is complete static HTML: unique `<title>` and meta description,
  absolute canonical URL, `index,follow`, OpenGraph and Twitter tags, visible
  breadcrumbs and `BreadcrumbList` JSON-LD.
- Person pages add conservative `Person` JSON-LD (name, URL, school
  affiliations shown on the page). Year pages whose ranks run 1…N without ties
  (including CPhO/CAP 2026) add an `ItemList` that mirrors the table.
- Every name and school in every table is a plain `<a href>` to its profile.
- `sitemap.xml` lists all 2,213 indexable pages (no priority/changefreq);
  `robots.txt` points to it.
- Every student (1,641) and every school (419) has exactly one page, and every
  page follows Craig Vishwesh's pattern, built from the student's or school's
  headline result:
  - title: `Lucas Guo — #2 Canadian Physics Olympiad 2026 | Olympiad Results`
    (Honourable Mentions: `Stephen Cui — Honourable Mention CMO 2026 | …`;
    shared ranks with a medal: `Ryan Li — Bronze Canadian Mathematical Olympiad
    2026 | …`); schools: `Unionville High School Olympiad Results — #1 Canadian
    Physics Olympiad 2026 | Canadian Olympiads`
  - description: "`<Name>` olympiad results. `<Name>` of `<School>` placed … in
    the `<year> <Olympiad>`. View `<Name>`'s complete Canadian olympiad
    results." (schools: the same shape with the school's top result)
  - a highlight line, e.g. `1st — Canadian Physics Olympiad / CPhO-CAP 2026`
  - a "`<year> <Olympiad>`" section with one linked sentence, plus a one-line
    overview when there is more than one result
  - two-way links with the results page and the school page, and `Person`
    JSON-LD on student pages
- Headline result: for students ranked 1–10 in a 2026 competition, their best
  2026 result; for everyone else, their strongest result (best rank,
  placements before Honourable Mentions, then most recent). Craig Vishwesh's
  exact title and description are kept from `PAGE_OVERRIDES`.
- Overall leaderboard top 20 (`FEATURED_LEADERBOARD_TOP_N` in
  `site_config.py`) are also linked from the home page (top 20 table), the
  overall leaderboard ("Top 20" list) and their school's "Top results". The
  internal score used to order priority students appears only in
  `reports/seo-audit.md`, never on the site.
- Search is a small script that loads a JSON index when the search box is
  used. It never changes the URL, and nothing on the site depends on it.
- No hidden text: the audit fails the build if any page contains hidden
  elements or content-hiding styles.

## Redirects

Alias URLs such as `/olympiads/cpho/2026/`, `/olympiads/cap-prize-exam/2026/`,
`/olympiads/cap-high-school-prize-exam/2026/` and
`/canadian-physics-olympiad-2026/` permanently redirect (301) to the canonical
pages. They are never generated as pages. The rules are written to:

- `dist/_redirects` — Netlify and Cloudflare Pages
- `dist/.htaccess` — Apache
- `dist/vercel.json` — Vercel

Every other recorded spelling of a student or school also redirects to its
page (for example `/people/zhao-yufei/` → `/people/yufei-zhao/` and
`/schools/u-t-s/` → `/schools/university-of-toronto-schools/`).

Edit `REDIRECTS` and each olympiad's `redirect_aliases` in `site_config.py`.

## Deploy

Deploy the contents of `dist/` at the **root of a domain**; links are
root-relative (`/people/...`). Missing pages must return the included
`404.html` with a 404 status, and no host-level "single-page app" fallback may
be enabled.

**Netlify** — drag `dist/` onto the Netlify dashboard, or connect the repository
with build command
`pip install -r requirements.txt && python build.py --site-url https://YOUR-DOMAIN`
and publish directory `dist`. `_redirects` and `404.html` work automatically.

**Cloudflare Pages** — connect the repository with the same build command and
output directory `dist`, or upload `dist/` directly. `_redirects` and
`404.html` work automatically (the 404 page also stops Pages from serving the
home page for unknown URLs).

**Vercel** — deploy the `dist/` folder (`vercel deploy dist --prod`). It
contains `vercel.json` with the redirects; `404.html` is served for missing
pages.

**GitHub Pages** — publish `dist/` (for example with the "Deploy static
content to Pages" Actions workflow pointed at `dist`) and use a custom domain,
because a project path such as `/claude-website/` would break root-relative
links. GitHub Pages cannot send 301 redirects, so alias URLs return 404 there;
no duplicate pages are created.

**Apache** — copy `dist/` to the document root with `AllowOverride All` (or
copy the rules from `dist/.htaccess` into the server config).

**Nginx**

```nginx
server {
    server_name canadianolympiads.ca;
    root /var/www/canadian-olympiads/dist;
    error_page 404 /404.html;
    location / { try_files $uri $uri/ =404; }
    # 301 redirects: translate the lines in dist/_redirects, e.g.
    location ~ ^/olympiads/cpho(/.*)?$ { return 301 /olympiads/canadian-physics-olympiad$1; }
    location = /canadian-physics-olympiad-2026/ { return 301 /olympiads/canadian-physics-olympiad/2026/; }
}
```

**Amazon S3 / CloudFront** — upload `dist/`, set the index document to
`index.html` and the error document to `404.html`; add routing rules if you
want the redirects.

After deploying, submit `https://YOUR-DOMAIN/sitemap.xml` in Google Search
Console and Bing Webmaster Tools.

## Validation

`python build.py` re-reads the generated files and checks (see
`reports/seo-audit.md`):

- unique titles, meta descriptions and canonical URLs; one H1 per page
- canonical, robots, OpenGraph and Twitter tags on every indexable page
- BreadcrumbList JSON-LD equal to the visible breadcrumbs; Person and ItemList
  JSON-LD equal to visible content
- no broken internal links or anchors, no query-string links
- sitemap.xml lists exactly the indexable pages; 404 page is `noindex`
- every name and school in every table is linked
- no hidden elements, no content-hiding CSS, no inline JavaScript, complete
  tables without JavaScript
- alias URLs are redirects, not pages
- the exact CPhO 2026, CPhO archive, CMO 2026 and Craig Vishwesh texts, the
  internal links between Craig Vishwesh's profile, Unionville High School, the
  CPhO pages, both leaderboards and the home page, and the per-student checks
  for all priority students
- one page per student and per school, the same profile pattern on all 1,641
  student pages and 419 school pages, and the extra inbound links for the
  overall leaderboard top 20
