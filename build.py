#!/usr/bin/env python3
"""Build the Canadian Olympiads static site from the results workbook.

    python build.py                          # uses site_config.DEFAULT_SITE_URL
    python build.py --site-url https://example.org
    SITE_URL=https://example.org python build.py

Outputs:
    dist/                      the deployable static site (Netlify: publish directory)
    data/master_results.csv    normalized master dataset (one row per result)
    data/entity_ids.json       permanent IDs of every student and school
    SEO-AUDIT.md               validation, crawl test and SEO audit of dist/
    PRIORITY-PAGES-REPORT.md   PASS/FAIL report for the CPhO 2026 page and Craig Vishwesh's page
    priority-urls.txt          URLs to submit first in Google Search Console
    reports/data-quality.md    names, schools, slugs and rows to review
    reports/crawl.csv          one row per crawled URL

Exit status is non-zero if the workbook cannot be read or any check fails.
"""

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import seo_test  # noqa: E402
import site_config as cfg  # noqa: E402
from sitegen import export, model as model_module, normalize, render, reports, validate, workbook  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workbook", default=cfg.WORKBOOK_PATH, help="path to the .xlsx workbook")
    parser.add_argument("--out", default=cfg.OUTPUT_DIR, help="output directory (default: dist)")
    parser.add_argument("--site-url", default=os.environ.get("SITE_URL", cfg.DEFAULT_SITE_URL),
                        help="absolute site origin for canonical URLs (default: $SITE_URL or site_config)")
    parser.add_argument("--skip-validation", action="store_true", help="do not run the audit and crawl test")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    started = time.time()
    site_url = args.site_url.rstrip("/")
    if not site_url.startswith(("https://", "http://")):
        print(f"error: --site-url must be absolute (got {site_url!r})", file=sys.stderr)
        return 2

    try:
        aliases = normalize.load_aliases(ROOT / cfg.PERSON_ALIASES_PATH, ROOT / cfg.SCHOOL_ALIASES_PATH)
        wb = workbook.load(ROOT / args.workbook, cfg.OLYMPIADS)
        model = model_module.build(wb, cfg, aliases)
    except (normalize.AliasError, workbook.WorkbookError, model_module.ModelError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    ids_changed, moved = normalize.assign_ids(ROOT / cfg.ENTITY_IDS_PATH, model)

    out_dir = (ROOT / args.out).resolve()
    builder = render.SiteBuilder(model, cfg, site_url, out_dir, ROOT).build()
    rows = export.write_master_csv(model, ROOT / cfg.MASTER_CSV_PATH, builder.absolute)

    print(f"Workbook: {args.workbook} ({len(wb.results)} results in {len(cfg.OLYMPIADS)} competition sheets)")
    print(f"People: {len(model.people)} · Schools: {len(model.schools)} · "
          f"Olympiad years: {len(model.year_pages)} · Year hubs: {len(builder.hubs)} · "
          f"Leaderboards: {len(model.boards) + len(model.school_boards)}")
    print(f"Pages: {len(builder.pages)} written to {out_dir}")
    print(f"Master dataset: {cfg.MASTER_CSV_PATH} ({rows} rows)")
    if ids_changed:
        print(f"Stable IDs updated: {cfg.ENTITY_IDS_PATH} (commit it)")
    for kind, ident, old, new in moved:
        print(f"  slug changed: {kind} {ident} {old} -> {new} (301 redirect added)")

    warnings = model.log.warnings + builder.warnings
    reports_dir = ROOT / cfg.REPORTS_DIR
    reports_dir.mkdir(exist_ok=True)
    reports.write_data_quality(reports_dir / "data-quality.md", model, aliases, ROOT / cfg.ENTITY_IDS_PATH)
    priority = reports.write_priority_urls(ROOT / "priority-urls.txt", builder, model, cfg)
    print(f"Priority URLs: priority-urls.txt ({len(priority)} URLs)")
    status = 0
    if not args.skip_validation:
        audit, priority_rows, specifics, extra = validate.validate(builder, model, cfg, aliases)
        crawl = seo_test.crawl_site(out_dir, site_url, priority=priority, key_pages=cfg.KEY_PAGES)
        seo_test.write_csv(reports_dir / "crawl.csv", crawl)
        (ROOT / "PRIORITY-PAGES-REPORT.md").write_text(seo_test.primary_report(crawl), encoding="utf-8")
        reports.write_seo_audit(ROOT / "SEO-AUDIT.md", audit, priority_rows, specifics, extra, crawl,
                                builder, model, cfg, warnings)
        checks = len(audit.checks) + len(crawl.checks)
        failures = audit.failures + crawl.failures
        print(f"SEO audit: {checks - len(failures)}/{checks} checks passed "
              f"({len(crawl.rows)} URLs crawled) -> SEO-AUDIT.md")
        for name, _, detail in failures:
            print(f"  FAIL: {name}" + (f" — {detail}" if detail else ""))
        passed = sum(ok for _, ok, _ in crawl.primary_checks)
        print(f"Priority pages: {passed}/{len(crawl.primary_checks)} PASS -> PRIORITY-PAGES-REPORT.md")
        status = 1 if failures else 0
    for warning in warnings:
        print(f"  warning: {warning}")
    print(f"Done in {time.time() - started:.1f}s")
    return status


if __name__ == "__main__":
    sys.exit(main())
