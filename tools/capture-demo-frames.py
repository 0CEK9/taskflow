#!/usr/bin/env python3
"""Capture real local app/API screens and source walkthrough frames with Playwright."""

from __future__ import annotations

import asyncio
import base64
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".run" / "demo-frames"
BASE = "http://localhost:8080/api/v1"
EMAIL = "demo@taskflow.local"
PASSWORD = "taskflow-demo"


def api_call(method: str, path: str, payload=None, authenticated: bool = True):
    headers = {"Content-Type": "application/json"}
    if authenticated:
        raw = f"{EMAIL}:{PASSWORD}".encode("utf-8")
        headers["Authorization"] = "Basic " + base64.b64encode(raw).decode("ascii")
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urlopen(request, timeout=15) as response:
            raw_body = response.read().decode("utf-8")
            return response.status, json.loads(raw_body) if raw_body else None
    except HTTPError as error:
        raw_body = error.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw_body) if raw_body else None
        except json.JSONDecodeError:
            body = raw_body
        return error.code, body


def page_html(title: str, subtitle: str, tag: str, body: str) -> str:
    return f"""<!doctype html><html><head><meta charset='utf-8'><style>
      *{{box-sizing:border-box}}body{{margin:0;background:#f2f5fb;color:#14223a;font-family:Segoe UI,Arial,sans-serif}}
      header{{height:74px;padding:0 66px;background:#10213b;color:white;display:flex;align-items:center;justify-content:space-between}}
      header strong{{font-size:22px;letter-spacing:.3px}}header span{{font-size:15px;color:#c6d3e8}}
      main{{padding:52px 72px}}.eyebrow{{font-size:14px;font-weight:700;letter-spacing:1.6px;color:#536d95;text-transform:uppercase}}
      h1{{font-size:38px;margin:12px 0 10px}}.subtitle{{font-size:20px;line-height:1.45;color:#52637d;margin:0 0 25px}}
      .tag{{display:inline-block;background:#e4edff;color:#1f55b0;border-radius:20px;padding:8px 14px;font-weight:700;font-size:14px}}
      .panel{{background:white;border:1px solid #dce4ef;border-radius:14px;padding:22px 26px;box-shadow:0 10px 28px #1227460d;margin-top:18px}}
      .panel h2{{font-size:19px;margin:0 0 14px}}pre{{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:16px/1.48 Consolas,'Cascadia Code',monospace;color:#e3efff;background:#10213b;padding:24px;border-radius:10px;max-height:690px;overflow:hidden}}
      .two{{display:grid;grid-template-columns:1fr 1fr;gap:22px}}.status{{font-weight:800;color:#137452}}.status.warn{{color:#a76b13}}.footer{{margin-top:22px;color:#65758d;font-size:14px}}
      .notice{{padding:13px 17px;border-radius:9px;background:#fff3dc;color:#80540f;border:1px solid #f1d8a6;font-weight:700;margin:14px 0}}
      </style></head><body><header><strong>TaskFlow · Technical Demonstration</strong><span>Local evidence walkthrough</span></header>
      <main><div class='eyebrow'>{html.escape(tag)}</div><h1>{html.escape(title)}</h1><p class='subtitle'>{html.escape(subtitle)}</p>{body}</main></body></html>"""


async def render_panel(page, directory: Path, filename: str, title: str, subtitle: str, tag: str,
                       request_text: str, response_text: str, status: int, note: str = "") -> None:
    status_text = f"HTTP {status}"
    status_class = "status warn" if status >= 400 else "status"
    note_html = f"<div class='notice'>{html.escape(note)}</div>" if note else ""
    body = f"""{note_html}<div class='two'><section class='panel'><h2>Request</h2><pre>{html.escape(request_text)}</pre></section>
      <section class='panel'><h2>Observed response · <span class='{status_class}'>{status_text}</span></h2><pre>{html.escape(response_text)}</pre></section></div>"""
    await page.set_content(page_html(title, subtitle, tag, body), wait_until="domcontentloaded")
    await page.screenshot(path=str(directory / filename))


async def render_source(page, directory: Path, filename: str, title: str, subtitle: str,
                       tag: str, source_label: str, content: str, note: str = "") -> None:
    note_html = f"<div class='notice'>{html.escape(note)}</div>" if note else ""
    lines = content.rstrip().splitlines()
    numbered = "\n".join(f"{idx:03d}  {line}" for idx, line in enumerate(lines, start=1))
    body = f"{note_html}<section class='panel'><h2>{html.escape(source_label)}</h2><pre>{html.escape(numbered)}</pre></section>"
    await page.set_content(page_html(title, subtitle, tag, body), wait_until="domcontentloaded")
    await page.screenshot(path=str(directory / filename))


def excerpt(path: Path, start: int = 0, end: int | None = None) -> str:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return "\n".join(lines[start:end])


async def main() -> None:
    api_dir = OUT / "api"
    rls_dir = OUT / "rls"
    api_dir.mkdir(parents=True, exist_ok=True)
    rls_dir.mkdir(parents=True, exist_ok=True)
    stamp = date.today().strftime("%Y%m%d")
    title = f"Automated API walkthrough {stamp}"
    categories_status, categories = api_call("GET", "/categories")
    if categories_status != 200 or not categories:
        raise RuntimeError(f"Local categories endpoint did not return data: HTTP {categories_status}")
    category_id = int(categories[0]["id"])
    category_json = json.dumps(categories, indent=2)
    audit = {"environment": "local Spring Boot dev profile with in-memory H2", "requests": []}

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="msedge", headless=True)
        context = await browser.new_context(viewport={"width": 1920, "height": 1080})
        page = await context.new_page()

        await render_panel(
            page, api_dir, "01-api-categories.png", "Read the account's categories",
            "Playwright fetched this response from the running local Spring API.", "GET · local API",
            "GET /api/v1/categories\nAuthorization: Basic [synthetic local account]", category_json,
            categories_status,
        )
        audit["requests"].append({"method": "GET", "path": "/categories", "status": categories_status})

        due_date = (date.today() + timedelta(days=7)).isoformat()
        payload = {
            "title": title,
            "description": "Synthetic API evidence row; removed after capture.",
            "status": "TODO",
            "priority": "HIGH",
            "dueDate": due_date,
            "categoryId": category_id,
        }
        created_status, created = api_call("POST", "/tasks", payload)
        audit["requests"].append({"method": "POST", "path": "/tasks", "status": created_status})
        if created_status != 201:
            raise RuntimeError(f"Local task create did not return 201: {created_status} {created}")
        task_id = int(created["id"])
        await render_panel(
            page, api_dir, "02-api-create.png", "Create a task through REST",
            "The category ID came from the preceding live categories response.", "POST · local API",
            "POST /api/v1/tasks\nContent-Type: application/json\nAuthorization: Basic [redacted]\n\n" + json.dumps(payload, indent=2),
            json.dumps(created, indent=2), created_status,
        )

        query = f"/tasks?priority=HIGH&q={quote('Automated API walkthrough')}"
        filtered_status, filtered = api_call("GET", query)
        if filtered_status != 200:
            raise RuntimeError(f"Local task filter did not return 200: {filtered_status}")
        audit["requests"].append({"method": "GET", "path": query, "status": filtered_status})
        await render_panel(
            page, api_dir, "03-api-filter.png", "Filter and inspect the created task",
            "The request uses the actual generated ID and filters against live local data.", "GET · local API",
            f"GET /api/v1{query}\nAuthorization: Basic [redacted]", json.dumps(filtered, indent=2), filtered_status,
        )

        update = dict(payload)
        update.update({"title": title + " updated", "description": "Updated through the local PUT route.", "status": "IN_PROGRESS"})
        updated_status, updated = api_call("PUT", f"/tasks/{task_id}", update)
        if updated_status != 200:
            raise RuntimeError(f"Local task update did not return 200: {updated_status} {updated}")
        audit["requests"].append({"method": "PUT", "path": f"/tasks/{task_id}", "status": updated_status})
        await render_panel(
            page, api_dir, "04-api-update.png", "Update the temporary task",
            "The PUT request sends the complete editable task representation.", "PUT then DELETE · local API",
            f"PUT /api/v1/tasks/{task_id}\nContent-Type: application/json\n\n" + json.dumps(update, indent=2),
            json.dumps(updated, indent=2), updated_status,
        )

        unauth_status, unauth = api_call("GET", "/tasks", authenticated=False)
        audit["requests"].append({"method": "GET", "path": "/tasks", "status": unauth_status, "authenticated": False})
        await render_panel(
            page, api_dir, "06-api-unauthorized.png", "Authentication is enforced by the API",
            "This request intentionally omits authorization and records the actual local response.", "GET · no credentials",
            "GET /api/v1/tasks\n(no Authorization header)", json.dumps(unauth, indent=2), unauth_status,
        )

        delete_status, delete_body = api_call("DELETE", f"/tasks/{task_id}")
        audit["requests"].append({"method": "DELETE", "path": f"/tasks/{task_id}", "status": delete_status})
        audit["delete_body"] = delete_body
        if delete_status != 204:
            raise RuntimeError(f"Local task delete did not return 204: {delete_status} {delete_body}")
        await render_panel(
            page, api_dir, "05-api-delete.png", "Delete the owned task",
            "The DELETE request returned 204 No Content; no response body is expected.", "DELETE · local API",
            f"DELETE /api/v1/tasks/{task_id}\nAuthorization: Basic [redacted]", "No Content", delete_status,
        )

        await render_source(
            page, api_dir, "07-schema.png", "Schema constraints and ownership",
            "This is the PostgreSQL schema source; it is not being executed by the local H2 service.", "SOURCE · NOT EXECUTED HERE",
            "examples/database/schema.sql",
            excerpt(ROOT / "examples/database/schema.sql", 0, 34),
            "Prepared PostgreSQL DDL. The local API run used the H2 dev profile.",
        )
        await render_source(
            page, api_dir, "08-query-examples.png", "Owner-scoped query examples",
            "The file shows read and mutation patterns with explicit account parameters.", "SOURCE · SQL EXAMPLE",
            "examples/database/queries.sql",
            excerpt(ROOT / "examples/database/queries.sql"),
            "The SQL examples are displayed as source, not claimed as live PostgreSQL query results.",
        )
        test_report = ROOT / "examples/backend/target/surefire-reports/pl.taskflow.TaskFlowApiTest.txt"
        await render_source(
            page, api_dir, "10-test-result.png", "Observed Maven test result",
            "Surefire report from the local test-profile run completed before this capture.", "ACTUAL LOCAL TEST REPORT",
            "target/surefire-reports/pl.taskflow.TaskFlowApiTest.txt",
            test_report.read_text(encoding="utf-8-sig"),
            "This result covers seven local tests; it does not verify a hosted database, Supabase RLS, or Render deployment.",
        )
        await render_source(
            page, api_dir, "09-test-run.png", "Security, CRUD and validation assertions",
            "Selected test names and assertions from the repository's existing JUnit suite.", "SOURCE · AUTOMATED TESTS",
            "examples/backend/src/test/java/pl/taskflow/TaskFlowApiTest.java",
            "\n".join(line for line in excerpt(ROOT / "examples/backend/src/test/java/pl/taskflow/TaskFlowApiTest.java").splitlines()
                     if "void " in line or "status().is" in line or "jsonPath" in line or "@Test" in line),
        )
        await render_source(
            page, api_dir, "11-api-documentation.png", "Documented REST contract",
            "The route table and filter contract used by the local API walkthrough.", "PROJECT DOCUMENTATION",
            "doc/api-documentation.md",
            excerpt(ROOT / "doc/api-documentation.md", 0, 42),
        )

        rls_sql = excerpt(ROOT / "examples/database/supabase-rls.sql")
        policy_start = next((i for i, line in enumerate(rls_sql.splitlines()) if "CREATE POLICY" in line), 0)
        policy_end = min(policy_start + 34, len(rls_sql.splitlines()))
        await render_source(
            page, rls_dir, "02-rls-policy.png", "Prepared owner-based RLS policies",
            "The SQL binds row ownership to the signed-in Supabase identity.", "PREPARED · NOT APPLIED IN THIS RUN",
            "examples/database/supabase-rls.sql · policy excerpt",
            "\n".join(rls_sql.splitlines()[policy_start:policy_end]),
            "No Supabase project credentials were supplied; these policies were not executed here.",
        )
        inspection_query = """select tablename, policyname, cmd, roles, qual, with_check
from pg_policies
where schemaname = 'public'
  and tablename in ('direct_categories', 'direct_tasks')
order by tablename, policyname;"""
        await render_source(
            page, rls_dir, "03-rls-query.png", "Policy catalog inspection query",
            "Use this after applying the SQL; SQL Editor output alone is not an end-user RLS test.", "QUERY PREPARED · NOT RUN",
            "Read-only PostgreSQL catalog query",
            inspection_query,
            "Requires a real Supabase PostgreSQL project. No result rows are fabricated.",
        )

        direct_path = (ROOT / "examples/supabase-demo/index.html").as_uri()
        await page.goto(direct_path, wait_until="domcontentloaded", timeout=20_000)
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(rls_dir / "01-supabase-setup.png"))

        await render_source(
            page, rls_dir, "04-render-config.png", "Render service configuration",
            "The repository blueprint declares the service and required secret environment variables.", "CONFIGURATION SOURCE",
            "render.yaml",
            (ROOT / "render.yaml").read_text(encoding="utf-8-sig"),
            "Environment values are placeholders or external secrets; no account was connected.",
        )
        deployment = excerpt(ROOT / "doc/deployment.md", 0, 26)
        await render_source(
            page, rls_dir, "05-not-deployed.png", "Deployment status: not deployed",
            "The repository documents the exact setup and checks; no hosted URL exists in this run.", "NOT DEPLOYED · NO LIVE URL",
            "doc/deployment.md · status and setup",
            deployment,
            "No Supabase or Render credentials were provided. Do not treat this page as a successful deployment.",
        )
        await render_source(
            page, rls_dir, "06-supabase-readme.png", "Direct Supabase demo setup guide",
            "The README describes the two-user test and warns against browser secret keys.", "PROJECT DOCUMENTATION",
            "examples/supabase-demo/README.md",
            excerpt(ROOT / "examples/supabase-demo/README.md"),
            "The instructions are prepared; the project URL and publishable key were not supplied.",
        )

        await context.close()
        await browser.close()

    (OUT / "api-evidence.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"api_evidence": audit, "frame_root": str(OUT), "api_frames": 11, "rls_frames": 6}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
