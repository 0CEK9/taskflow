#!/usr/bin/env python3
"""Render a sanitized visual summary from the real live RLS JSON report."""

from __future__ import annotations

import asyncio
import html
import json
from pathlib import Path

from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / ".run" / "supabase-rls-verification.json"
OUTPUT = ROOT / ".run" / "live-cloud-evidence" / "screenshots" / "live-supabase-rls-report.png"


async def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    checks = report.get("checks", [])
    passed = sum(bool(check.get("passed")) for check in checks)
    if not report.get("passed") or passed != len(checks) or not report.get("temporary_accounts_deleted"):
        raise SystemExit("Refusing to render a passing RLS graphic from an incomplete live report.")
    items = "".join(
        f"<li><span class='mark'>PASS</span><span>{html.escape(str(check['name']))}</span></li>"
        for check in checks
    )
    page_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      *{{box-sizing:border-box}}body{{margin:0;background:#f4f6fb;color:#17202e;font:16px 'Segoe UI',sans-serif}}
      main{{width:1760px;margin:55px auto;padding:52px 60px;background:#fff;border:1px solid #e1e6ef;border-radius:20px}}
      .eyebrow{{font-size:15px;letter-spacing:2px;color:#5278f6;font-weight:700}}
      h1{{font-size:40px;margin:12px 0 7px}}.summary{{font-size:20px;color:#617086;margin:0 0 24px}}
      .result{{display:inline-block;background:#e8f7ef;color:#187449;font-weight:700;padding:11px 16px;border-radius:9px;margin:8px 0 24px}}
      ul{{display:grid;grid-template-columns:1fr 1fr;gap:10px 24px;padding:0;list-style:none}}
      li{{display:flex;align-items:center;gap:12px;padding:10px 12px;border-bottom:1px solid #edf0f4;color:#344054}}
      .mark{{font-size:12px;font-weight:800;color:#187449;background:#e8f7ef;border-radius:5px;padding:6px 8px;min-width:50px;text-align:center}}
      footer{{margin-top:24px;padding-top:16px;border-top:1px solid #e8ebf1;color:#778395;font-size:13px}}
    </style></head><body><main><div class="eyebrow">LIVE SUPABASE • AUTHENTICATED POSTGREST REQUESTS</div>
      <h1>Row level security verification</h1>
      <p class="summary">{passed} of {len(checks)} checks passed against the deployed project</p>
      <div class="result">PASS · two synthetic users · temporary rows and accounts removed</div>
      <ul>{items}</ul>
      <footer>Rendered from the saved live execution report. No account IDs, emails, passwords, bearer tokens or API keys are shown.</footer>
    </main></body></html>"""
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="msedge", headless=True)
        page = await browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        await page.set_content(page_html, wait_until="domcontentloaded")
        await page.screenshot(path=str(OUTPUT), full_page=True)
        await browser.close()
    print(f"Sanitized live RLS report image: {OUTPUT}")


if __name__ == "__main__":
    asyncio.run(main())
