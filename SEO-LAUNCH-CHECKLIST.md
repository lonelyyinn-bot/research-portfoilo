# SEO launch checklist — canadianolympiads.ca

Work through these in order after the first deploy. The build has already
checked everything that can be checked locally (see `SEO-AUDIT.md` and
`PRIORITY-PAGES-REPORT.md`); these steps need the live site or a Google or
Bing account.

1. **Deploy on Netlify.** Either connect the GitHub repository (Netlify reads
   `netlify.toml`: build `pip install -r requirements.txt && python build.py`,
   publish `dist`) or drag the contents of `dist/` onto Netlify Drop. A failed
   check fails the build, so a broken site is never published.

2. **Connect the domain.** In Netlify → Domain management add
   `canadianolympiads.ca` and set it as the **primary domain**; add
   `www.canadianolympiads.ca` too. Point the DNS records where Netlify says,
   then enable HTTPS (Let's Encrypt, automatic).

3. **Check the redirects on the live site.** Each of these should answer
   `301` and land on `https://canadianolympiads.ca/...`:
   - `http://canadianolympiads.ca/`
   - `http://www.canadianolympiads.ca/`
   - `https://www.canadianolympiads.ca/`
   - `https://canadianolympiads.ca/people/craig-vishwesh` (no trailing slash)
   - `https://canadianolympiads.ca/cpho/2026/` and
     `https://canadianolympiads.ca/olympiads/cap-prize-exam/2026/`

   And `https://canadianolympiads.ca/people/not-a-student/` should show the
   "Page not found" page with status `404`. For example:
   `curl -sI https://www.canadianolympiads.ca/ | head -3`.

4. **Check the official links.** Open the six "Official results" links (home
   page table and the Source section of each olympiad page) and make sure each
   still opens the right page.

5. **Add the site to Google Search Console.** Add a *Domain* property for
   `canadianolympiads.ca` and verify it with the DNS TXT record Google gives.

6. **Submit the sitemap.** Search Console → Sitemaps → submit
   `https://canadianolympiads.ca/sitemap.xml`. It is a sitemap index of four
   sitemaps (static pages, results, students, schools) with 2,246 URLs. Its
   status should become "Success".

7. **Request indexing of the priority pages.** Search Console → URL
   Inspection → paste each URL → "Test live URL" → "Request indexing". Do the
   first six today, in this order, then continue down `priority-urls.txt`
   (Google limits requests per day):
   - https://canadianolympiads.ca/
   - https://canadianolympiads.ca/olympiads/canadian-physics-olympiad/2026/
   - https://canadianolympiads.ca/people/craig-vishwesh/
   - https://canadianolympiads.ca/olympiads/canadian-physics-olympiad/
   - https://canadianolympiads.ca/results/2026/
   - https://canadianolympiads.ca/schools/unionville-high-school/

8. **Check what Google renders.** In the URL Inspection live test, "View
   tested page" for the CPhO 2026 page and Craig Vishwesh's page: the
   screenshot and HTML should show the title, the opening sentence and the
   results table. The Rich Results Test
   (https://search.google.com/test/rich-results) should show the breadcrumbs
   without errors.

9. **Add the site to Bing Webmaster Tools.** Import it from Search Console (one
   click) and submit the same sitemap.

10. **Watch the Page indexing report** for the first weeks. Pages under
    "Crawled – currently not indexed" or "Discovered – currently not indexed"
    are normal for a new site. Fix anything under "Not found (404)",
    "Redirect error" or "Duplicate without user-selected canonical" (none are
    expected; the build checks for them).

11. **Check Core Web Vitals and search performance** once there is data
    (Experience → Core Web Vitals; Performance → queries such as "Canadian
    Physics Olympiad 2026" and "Craig Vishwesh"). Search Console shows how
    pages are doing; where they rank is decided by Google.

12. **Keep it up to date.** For every new workbook: replace the file in
    `data/`, run `python build.py`, check that all checks pass, commit
    (including `data/entity_ids.json`) and deploy. When many pages change,
    resubmit the sitemap.
