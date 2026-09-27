#!/usr/bin/env python3
"""Build the Canadian Olympiads static site from the results workbook.

    python build.py                          # uses site_config.DEFAULT_SITE_URL
    python build.py --site-url https://example.org
    SITE_URL=https://example.org python build.py

Outputs:
    dist/                      the deployable static site
    data/master_results.csv    normalized master dataset (one row per result)
    reports/seo-audit.md       validation + SEO audit of dist/
    reports/identity-review.md alias / split / review list for people and schools

Exit status is non-zero if the workbook cannot be read or any check fails.
"""

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import aliases  # noqa: E402
import site_config as cfg  # noqa: E402
from sitegen import export, model as model_module, render, validate, workbook  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workbook", default=cfg.WORKBOOK_PATH, help="path to the .xlsx workbook")
    parser.add_argument("--out", default=cfg.OUTPUT_DIR, help="output directory (default: dist)")
    parser.add_argument("--site-url", default=os.environ.get("SITE_URL", cfg.DEFAULT_SITE_URL),
                        help="absolute site origin for canonical URLs (default: $SITE_URL or site_config)")
    parser.add_argument("--skip-validation", action="store_true", help="do not run the post-build audit")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    started = time.time()
    site_url = args.site_url.rstrip("/")
    if not site_url.startswith(("https://", "http://")):
        print(f"error: --site-url must be absolute (got {site_url!r})", file=sys.stderr)
        return 2

    try:
        wb = workbook.load(ROOT / args.workbook, cfg.OLYMPIADS)
        model = model_module.build(wb, cfg, aliases)
    except (workbook.WorkbookError, model_module.ModelError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    out_dir = (ROOT / args.out).resolve()
    builder = render.SiteBuilder(model, cfg, site_url, out_dir, ROOT).build()
    rows = export.write_master_csv(model, ROOT / cfg.MASTER_CSV_PATH, builder.absolute)

    print(f"Workbook: {args.workbook} ({len(wb.results)} results in {len(cfg.OLYMPIADS)} competition sheets)")
    print(f"People: {len(model.people)} · Schools: {len(model.schools)} · "
          f"Olympiad years: {len(model.year_pages)} · Leaderboards: {len(model.boards) + len(model.school_boards)}")
    print(f"Pages: {len(builder.pages)} written to {out_dir}")
    print(f"Master dataset: {cfg.MASTER_CSV_PATH} ({rows} rows)")

    warnings = model.log.warnings + builder.warnings
    reports = ROOT / cfg.REPORTS_DIR
    reports.mkdir(exist_ok=True)
    validate.write_identity_report(reports / "identity-review.md", model)
    status = 0
    if not args.skip_validation:
        audit, priority_rows, specifics, extra = validate.validate(builder, model, cfg, aliases)
        validate.write_report(reports / "seo-audit.md", audit, priority_rows, specifics, extra,
                              builder, model, cfg, warnings)
        print(f"SEO audit: {len(audit.checks) - len(audit.failures)}/{len(audit.checks)} checks passed "
              f"-> {cfg.REPORTS_DIR}/seo-audit.md")
        for name, _, detail in audit.failures:
            print(f"  FAIL: {name}" + (f" — {detail}" if detail else ""))
        status = 1 if audit.failures else 0
    for warning in warnings:
        print(f"  warning: {warning}")
    print(f"Done in {time.time() - started:.1f}s")
    return status


if __name__ == "__main__":
    sys.exit(main())
