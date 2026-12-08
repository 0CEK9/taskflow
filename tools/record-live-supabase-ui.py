#!/usr/bin/env python3
"""Capture real GitHub Pages-to-Supabase CRUD, persistence and RLS UI evidence.

Test credentials are read only from the parent process environment. The video,
screenshots and report contain synthetic test data; request headers and tokens
are never recorded.
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import shutil
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "https://73454tughan.github.io/taskflow/"
OUTPUT_DIR = ROOT / ".run" / "live-cloud-evidence"
VIDEO_DIR = OUTPUT_DIR / "playwright-video"
SCREENSHOT_DIR = OUTPUT_DIR / "screenshots"
VIDEO_PATH = OUTPUT_DIR / "live-supabase-crud-rls.mp4"
REPORT_PATH = OUTPUT_DIR / "live-supabase-ui-results.json"


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required local environment variable: {name}")
    return value


async def pause(page, milliseconds: int = 17500) -> None:
    await page.wait_for_timeout(milliseconds)


async def sign_in(page, email: str, password: str) -> None:
    await page.locator("#auth-panel").wait_for(state="visible", timeout=20000)
    await page.locator("#email").fill(email)
    await page.locator("#password").fill(password)
    await page.locator("#sign-in").click()
    await page.locator("#tasks-panel").wait_for(state="visible", timeout=25000)
    await page.locator("#task-category option").first.wait_for(state="attached", timeout=15000)


def main_report(events: list[dict[str, object]], checks: dict[str, bool]) -> dict[str, object]:
    status_ok = all(200 <= int(event["status"]) < 300 for event in events)
    auth_events = [event for event in events if str(event["path"]).startswith("/auth/v1/")]
    direct_rest_events = [event for event in events if str(event["path"]).startswith("/rest/v1/direct_")]
    return {
        "site_url": SITE_URL,
        "live_supabase_auth_requests": len(auth_events),
        "live_direct_postgrest_requests": len(direct_rest_events),
        "all_observed_supabase_responses_2xx": status_ok,
        "checks": checks,
        "passed": all(checks.values()) and status_ok and bool(auth_events) and bool(direct_rest_events),
        "video": str(VIDEO_PATH.relative_to(ROOT)),
        "screenshots": str(SCREENSHOT_DIR.relative_to(ROOT)),
        "recorded_request_metadata_only": True,
    }


async def run_capture(email_a: str, password_a: str, email_b: str, password_b: str) -> dict[str, object]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    nonce = secrets.token_hex(5)
    title_a = f"A07 direct Supabase live A {nonce}"
    title_b = f"A07 direct Supabase live B {nonce}"
    events: list[dict[str, object]] = []
    checks = {
        "public_page_auto_connects": False,
        "user_a_create_and_update": False,
        "user_a_task_persists_after_reload_and_sign_in": False,
        "user_b_cannot_see_user_a_task": False,
        "user_b_create_is_hidden_from_user_a": False,
        "user_a_delete": False,
        "user_b_delete": False,
    }
    page_errors: list[str] = []

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="msedge", headless=True)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1920, "height": 1080},
        )
        page = await context.new_page()
        video = page.video
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        def capture_response(response) -> None:
            parts = urlsplit(response.url)
            if parts.hostname == "vdjptevyhfriupqxfese.supabase.co" and (
                parts.path.startswith("/auth/v1/") or parts.path.startswith("/rest/v1/direct_")
            ):
                events.append({"method": response.request.method, "path": parts.path, "status": response.status})

        page.on("response", capture_response)
        await page.goto(SITE_URL, wait_until="domcontentloaded", timeout=45000)
        await page.locator("#auth-panel").wait_for(state="visible", timeout=20000)
        checks["public_page_auto_connects"] = await page.locator("#setup-panel").is_hidden()

        # A factual capture label derived from the page's actual URL. It adds no
        # application data and avoids exposing any authorization headers.
        await page.evaluate(
            """() => {
              const label = document.createElement('div');
              label.id = 'capture-origin-label';
              label.textContent = `LIVE DEPLOYMENT  ${location.origin}${location.pathname}`;
              Object.assign(label.style, {position:'fixed',right:'18px',bottom:'14px',zIndex:'99999',
                padding:'8px 12px',borderRadius:'7px',background:'#17202e',color:'#fff',
                font:'600 12px system-ui',opacity:'0.92',pointerEvents:'none'});
              document.body.append(label);
            }"""
        )
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-sign-in.png"), full_page=True)
        await pause(page, 6000)

        await sign_in(page, email_a, password_a)
        await page.locator("#task-title").fill(title_a)
        await page.locator("#task-description").fill("Live direct Supabase CRUD and persistence evidence")
        await page.locator("#task-priority").select_option("HIGH")
        await page.locator("#create-task").click()
        task_a = page.locator(".task-row").filter(has_text=title_a)
        await task_a.wait_for(state="visible", timeout=20000)
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-a-created.png"), full_page=True)
        await pause(page)

        await task_a.locator("button[data-action='edit']").click()
        await page.locator("#edit-status").select_option("IN_PROGRESS")
        await page.locator("#save-edit").click()
        await page.locator("#edit-dialog").wait_for(state="hidden", timeout=20000)
        await page.wait_for_function(
            "() => !document.querySelector('#task-state').textContent.toLowerCase().includes('loading')",
            timeout=20000,
        )
        task_a = page.locator(".task-row").filter(has_text=title_a)
        await task_a.wait_for(state="visible", timeout=15000)
        checks["user_a_create_and_update"] = "in progress" in (await task_a.inner_text()).lower()
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-a-updated.png"), full_page=True)
        await pause(page)

        await page.reload(wait_until="domcontentloaded", timeout=45000)
        await sign_in(page, email_a, password_a)
        task_a = page.locator(".task-row").filter(has_text=title_a)
        await task_a.wait_for(state="visible", timeout=20000)
        checks["user_a_task_persists_after_reload_and_sign_in"] = "in progress" in (await task_a.inner_text()).lower()
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-a-after-reload.png"), full_page=True)
        await pause(page)

        await page.locator("#sign-out").click()
        await page.locator("#auth-panel").wait_for(state="visible", timeout=15000)
        await sign_in(page, email_b, password_b)
        checks["user_b_cannot_see_user_a_task"] = await page.locator(".task-row").filter(has_text=title_a).count() == 0
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-b-cannot-see-a.png"), full_page=True)
        await pause(page)

        await page.locator("#task-title").fill(title_b)
        await page.locator("#task-description").fill("Separate synthetic account task")
        await page.locator("#create-task").click()
        task_b = page.locator(".task-row").filter(has_text=title_b)
        await task_b.wait_for(state="visible", timeout=20000)
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-b-created.png"), full_page=True)
        await pause(page)

        await page.locator("#sign-out").click()
        await page.locator("#auth-panel").wait_for(state="visible", timeout=15000)
        await sign_in(page, email_a, password_a)
        task_a = page.locator(".task-row").filter(has_text=title_a)
        await task_a.wait_for(state="visible", timeout=20000)
        checks["user_b_create_is_hidden_from_user_a"] = await page.locator(".task-row").filter(has_text=title_b).count() == 0
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-a-sees-only-own.png"), full_page=True)
        await pause(page)

        page.on("dialog", lambda dialog: asyncio.create_task(dialog.accept()))
        await task_a.locator("button[data-action='delete']").click()
        await task_a.wait_for(state="detached", timeout=15000)
        checks["user_a_delete"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "live-supabase-user-a-deleted.png"), full_page=True)
        await pause(page)

        await page.locator("#sign-out").click()
        await page.locator("#auth-panel").wait_for(state="visible", timeout=15000)
        await sign_in(page, email_b, password_b)
        task_b = page.locator(".task-row").filter(has_text=title_b)
        await task_b.wait_for(state="visible", timeout=15000)
        await task_b.locator("button[data-action='delete']").click()
        await task_b.wait_for(state="detached", timeout=15000)
        checks["user_b_delete"] = True
        await pause(page, 5000)

        if page_errors:
            checks["browser_has_no_page_errors"] = False
        else:
            checks["browser_has_no_page_errors"] = True
        await context.close()
        if video:
            await video.save_as(VIDEO_PATH)
        await browser.close()

    report = main_report(events, checks)
    report["browser_page_errors"] = len(page_errors)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not report["passed"]:
        raise RuntimeError("Live direct Supabase UI verification did not pass; see the sanitized local report.")
    print(f"Live direct Supabase browser proof: PASS ({len(events)} authenticated API responses captured).")
    print(f"CRUD, persistence and two-user visibility clip: {VIDEO_PATH}")
    print(f"Sanitized live UI report: {REPORT_PATH}")
    return report


async def main() -> None:
    await run_capture(
        required_env("SUPABASE_TEST_USER_A_EMAIL"),
        required_env("SUPABASE_TEST_USER_A_PASSWORD"),
        required_env("SUPABASE_TEST_USER_B_EMAIL"),
        required_env("SUPABASE_TEST_USER_B_PASSWORD"),
    )


if __name__ == "__main__":
    asyncio.run(main())
