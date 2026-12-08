#!/usr/bin/env python3
"""Record real production Spring Boot registration, CRUD and persistence.

A synthetic account is registered in the deployed app, used for one task, and
removed through the locally authenticated Supabase service-role cleanup path.
No credentials or authorization headers are recorded or printed.
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import shutil
import string
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
APP_URL = "https://taskflow-demo-okrv.onrender.com/"
SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://vdjptevyhfriupqxfese.supabase.co").rstrip("/")
OUTPUT_DIR = ROOT / ".run" / "live-cloud-evidence"
VIDEO_DIR = OUTPUT_DIR / "spring-playwright-video"
SCREENSHOT_DIR = OUTPUT_DIR / "screenshots"
VIDEO_PATH = OUTPUT_DIR / "live-spring-crud-persistence.mp4"
REPORT_PATH = OUTPUT_DIR / "live-spring-ui-results.json"


def admin_delete_test_user(email: str, service_role: str) -> bool:
    endpoint = f"{SUPABASE_URL}/rest/v1/app_users?email=eq.{quote(email, safe='')}&select=id"
    headers = {
        "apikey": service_role,
        "Authorization": f"Bearer {service_role}",
        "Accept": "application/json",
        "Prefer": "return=minimal",
    }
    try:
        request = Request(endpoint, method="DELETE", headers=headers)
        with urlopen(request, timeout=25) as response:
            if response.status not in (200, 204):
                return False
        check = Request(endpoint, headers={k: v for k, v in headers.items() if k != "Prefer"})
        with urlopen(check, timeout=25) as response:
            payload = json.loads(response.read() or b"[]")
        return response.status == 200 and isinstance(payload, list) and not payload
    except Exception:
        return False


async def pause(page, milliseconds: int = 9000) -> None:
    await page.wait_for_timeout(milliseconds)


async def add_origin_label(page) -> None:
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


async def capture(email: str, password: str) -> dict[str, object]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VIDEO_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    nonce = secrets.token_hex(5)
    task_title = f"A07 live Spring task {nonce}"
    events: list[dict[str, object]] = []
    errors: list[str] = []
    checks = {
        "public_render_app_loads": False,
        "synthetic_account_registered": False,
        "spring_api_sign_in_succeeds": False,
        "task_created": False,
        "task_updated": False,
        "task_persists_after_reload_and_sign_in": False,
        "task_deleted": False,
    }

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="msedge", headless=True)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(VIDEO_DIR),
            record_video_size={"width": 1920, "height": 1080},
        )
        page = await context.new_page()
        video = page.video
        page.on("pageerror", lambda error: errors.append(str(error)))

        def capture_response(response) -> None:
            parts = urlsplit(response.url)
            if parts.hostname != "taskflow-demo-okrv.onrender.com" or not parts.path.startswith("/api/v1/"):
                return
            path = parts.path
            if path.startswith("/api/v1/tasks/"):
                path = "/api/v1/tasks/:id"
            events.append({"method": response.request.method, "path": path, "status": response.status})

        page.on("response", capture_response)
        response = await page.goto(APP_URL, wait_until="domcontentloaded", timeout=90000)
        checks["public_render_app_loads"] = response is not None and response.status == 200
        await page.locator("#auth-dialog").wait_for(state="visible", timeout=30000)
        await add_origin_label(page)
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-sign-in.png"), full_page=True)
        await pause(page, 5000)

        await page.goto(APP_URL + "register.html", wait_until="domcontentloaded", timeout=90000)
        await page.locator("#email").fill(email)
        await page.locator("#password").fill(password)
        await page.get_by_role("button", name="Create account").click()
        await page.locator("#register-success").wait_for(state="visible", timeout=30000)
        checks["synthetic_account_registered"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-account-created.png"), full_page=True)
        await pause(page)

        await page.goto(APP_URL, wait_until="domcontentloaded", timeout=90000)
        await page.locator("#auth-dialog").wait_for(state="visible", timeout=30000)
        await add_origin_label(page)
        await page.locator("#login-email").fill(email)
        await page.locator("#login-password").fill(password)
        await page.locator("#login-form button[type='submit']").click()
        await page.locator("#auth-dialog").wait_for(state="hidden", timeout=30000)
        await page.get_by_text("Connected to TaskFlow API", exact=True).wait_for(state="visible", timeout=30000)
        checks["spring_api_sign_in_succeeds"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-signed-in.png"), full_page=True)
        await pause(page)

        await page.locator("#add-task").click()
        await page.locator("#task-dialog").wait_for(state="visible")
        await page.locator("#task-title").fill(task_title)
        await page.locator("#task-description").fill("Production REST CRUD and persistence evidence")
        await page.locator("#task-category").select_option(label="Work")
        await page.locator("#task-priority").select_option("HIGH")
        await page.locator("#task-form button[type='submit']").click()
        await page.locator("#task-dialog").wait_for(state="hidden", timeout=30000)
        task = page.locator(".task-row").filter(has_text=task_title)
        await task.wait_for(state="visible", timeout=20000)
        checks["task_created"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-task-created.png"), full_page=True)
        await pause(page)

        await task.locator("select[data-action='status']").select_option("IN_PROGRESS")
        await page.wait_for_function(
            "title => [...document.querySelectorAll('.task-row')].some(row => row.innerText.includes(title) && row.querySelector('select[data-action=status]')?.value === 'IN_PROGRESS')",
            arg=task_title,
            timeout=30000,
        )
        checks["task_updated"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-task-updated.png"), full_page=True)
        await pause(page)

        await page.reload(wait_until="domcontentloaded", timeout=90000)
        await page.locator("#auth-dialog").wait_for(state="visible", timeout=30000)
        await add_origin_label(page)
        await page.locator("#login-email").fill(email)
        await page.locator("#login-password").fill(password)
        await page.locator("#login-form button[type='submit']").click()
        await page.locator("#auth-dialog").wait_for(state="hidden", timeout=30000)
        task = page.locator(".task-row").filter(has_text=task_title)
        await task.wait_for(state="visible", timeout=25000)
        await page.wait_for_function(
            "title => [...document.querySelectorAll('.task-row')].some(row => row.innerText.includes(title) && row.querySelector('select[data-action=status]')?.value === 'IN_PROGRESS')",
            arg=task_title,
            timeout=25000,
        )
        checks["task_persists_after_reload_and_sign_in"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-task-after-reload.png"), full_page=True)
        await pause(page)

        async def answer_dialog(dialog) -> None:
            if dialog.type == "prompt":
                await dialog.accept("delete")
            else:
                await dialog.accept()

        page.on("dialog", lambda dialog: asyncio.create_task(answer_dialog(dialog)))
        await task.locator("button[data-action='menu']").click()
        await task.wait_for(state="detached", timeout=20000)
        checks["task_deleted"] = True
        await page.screenshot(path=str(SCREENSHOT_DIR / "render-live-task-deleted.png"), full_page=True)
        await pause(page, 5000)

        await context.close()
        if video:
            await video.save_as(VIDEO_PATH)
        await browser.close()

    api_2xx = sum(1 for event in events if 200 <= int(event["status"]) < 300)
    expected_initial_401s = sum(1 for event in events if int(event["status"]) == 401)
    no_unexpected_http_errors = all(int(event["status"]) < 400 or int(event["status"]) == 401 for event in events)
    report: dict[str, object] = {
        "app_url": APP_URL,
        "api_2xx_responses": api_2xx,
        "expected_unauthenticated_401s": expected_initial_401s,
        "all_observed_requests_succeeded_or_were_expected_401": no_unexpected_http_errors,
        "checks": checks,
        "browser_page_errors": len(errors),
        "temporary_account_cleanup_pending": True,
        "video": str(VIDEO_PATH.relative_to(ROOT)),
        "screenshots": str(SCREENSHOT_DIR.relative_to(ROOT)),
        "passed": all(checks.values()) and no_unexpected_http_errors and not errors,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


async def main() -> None:
    service_role = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not service_role:
        raise RuntimeError("The local Supabase CLI wrapper must provide a temporary service-role key for cleanup.")
    email = f"taskflow-spring-proof-{secrets.token_hex(6)}@example.com"
    REPORT_PATH.unlink(missing_ok=True)
    alphabet = string.ascii_letters + string.digits
    password = "Tf!" + "".join(secrets.choice(alphabet) for _ in range(32))
    report: dict[str, object] | None = None
    try:
        report = await capture(email, password)
    finally:
        cleaned = admin_delete_test_user(email, service_role)
        if REPORT_PATH.is_file():
            saved = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
            saved["temporary_account_cleanup_pending"] = False
            saved["temporary_account_deleted"] = cleaned
            saved["passed"] = bool(saved.get("passed")) and cleaned
            REPORT_PATH.write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            report = saved
        if not cleaned:
            raise RuntimeError("The production synthetic test account cleanup could not be confirmed.")
    if not report or not report.get("passed"):
        raise RuntimeError("Live Spring Boot UI verification failed; see the sanitized local report.")
    print(f"Live Spring Boot production UI proof: PASS ({report['api_2xx_responses']} successful API responses).")
    print(f"Task CRUD and persistence clip: {VIDEO_PATH}")
    print(f"Synthetic account and related rows deleted: {REPORT_PATH}")


if __name__ == "__main__":
    asyncio.run(main())
