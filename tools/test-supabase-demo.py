#!/usr/bin/env python3
"""Browser-test the Supabase demo UI with a mocked Supabase client.

This verifies UI behavior only. It is not a live authentication or RLS test;
use examples/supabase-demo/verify_rls.py for real two-user database evidence.
"""

from __future__ import annotations

import asyncio
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples" / "supabase-demo"

MOCK_MODULE = r"""
export function createClient() {
  const store = {
    direct_categories: [{ id: 'cat-1', name: '<img id=xss src=x onerror=alert(1)> Study', color: '#5278f6' }],
    direct_tasks: []
  };
  let nextId = 1;
  const auth = {
    signInWithPassword: async ({ email }) => ({ data: { user: { id: 'mock-user', email }, session: { access_token: 'mock-token' } }, error: null }),
    signUp: async ({ email }) => ({ data: { user: { id: 'mock-user', email }, session: { access_token: 'mock-token' } }, error: null }),
    signOut: async () => ({ error: null })
  };
  function from(table) {
    return new class {
      constructor() { this.operation = 'select'; this.filters = []; this.payload = null; }
      select() { return this; }
      order() { return this; }
      ilike(column, value) { this.filters.push(row => String(row[column] || '').toLowerCase().includes(value.replaceAll('%', '').toLowerCase())); return this; }
      eq(column, value) { this.filters.push(row => String(row[column]) === String(value)); return this; }
      insert(value) { this.operation = 'insert'; this.payload = value; return this; }
      update(value) { this.operation = 'update'; this.payload = value; return this; }
      delete() { this.operation = 'delete'; return this; }
      async execute() {
        if (window.__taskflowFailNext && table === 'direct_tasks' && this.operation === 'select') {
          window.__taskflowFailNext = false;
          return { data: null, error: { message: 'Simulated database error' } };
        }
        let matches = store[table].filter(row => this.filters.every(filter => filter(row)));
        if (this.operation === 'insert') {
          const records = (Array.isArray(this.payload) ? this.payload : [this.payload]).map(item => ({
            id: `mock-${nextId++}`, created_at: new Date().toISOString(), ...item,
            direct_categories: table === 'direct_tasks' ? { name: store.direct_categories.find(category => category.id === item.category_id)?.name || 'Study' } : undefined
          }));
          store[table].push(...records);
          return { data: records, error: null };
        }
        if (this.operation === 'update') {
          for (const row of matches) Object.assign(row, this.payload);
          return { data: matches, error: null };
        }
        if (this.operation === 'delete') {
          store[table] = store[table].filter(row => !matches.includes(row));
          return { data: matches, error: null };
        }
        return { data: matches, error: null };
      }
      then(resolve, reject) { return this.execute().then(resolve, reject); }
      async single() {
        const result = await this.execute();
        return { data: Array.isArray(result.data) ? result.data[0] || null : result.data, error: result.error };
      }
    }();
  }
  return { auth, from };
}
"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format: str, *_args: object) -> None:
        pass


async def main() -> None:
    handler = partial(QuietHandler, directory=str(DEMO))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    errors: list[str] = []

    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(channel="msedge", headless=True)
            page = await browser.new_page(viewport={"width": 1440, "height": 1000})
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.route("https://esm.sh/@supabase/supabase-js@2", lambda route: route.fulfill(
                status=200,
                content_type="application/javascript",
                headers={"Access-Control-Allow-Origin": "*"},
                body=MOCK_MODULE,
            ))

            await page.goto(f"http://127.0.0.1:{server.server_port}/", wait_until="domcontentloaded")
            await page.locator("#project-url").fill("https://test-project.supabase.co")
            await page.locator("#publishable-key").fill("sb_publishable_mock")
            await page.locator("#connect").click()
            await page.locator("#auth-panel").wait_for(state="visible")
            await page.locator("#email").fill("student-a@example.test")
            await page.locator("#password").fill("test-password-123")
            await page.locator("#sign-in").click()
            await page.locator("#tasks-panel").wait_for(state="visible")

            xss_nodes = await page.locator("#task-category img, #edit-category img, #rows img").count()
            assert xss_nodes == 0, "Untrusted Supabase text must be rendered as text, not markup."

            await page.locator("#task-title").fill("Quarterly API review")
            await page.locator("#task-description").fill("Check validation and RLS")
            await page.locator("#task-priority").select_option("HIGH")
            await page.locator("#create-task").click()
            task = page.locator(".task-row").filter(has_text="Quarterly API review")
            await task.wait_for(state="visible")

            await page.locator("#task-search").fill("Quarterly")
            await page.wait_for_timeout(400)
            assert await page.locator(".task-row").count() == 1
            await page.locator("#priority-filter").select_option("HIGH")
            await page.wait_for_timeout(400)
            assert await page.locator(".task-row").count() == 1

            await task.locator("button[data-action='edit']").click()
            await page.locator("#edit-title").fill("Quarterly API review updated")
            await page.locator("#edit-status").select_option("IN_PROGRESS")
            await page.locator("#save-edit").click()
            task = page.locator(".task-row").filter(has_text="Quarterly API review updated")
            await task.wait_for(state="visible")
            assert await task.inner_text() and "IN PROGRESS" in await task.inner_text()

            await page.locator("#task-search").fill("")
            await page.locator("#priority-filter").select_option("ALL")
            await page.wait_for_timeout(400)
            task = page.locator(".task-row").filter(has_text="Quarterly API review updated")
            page.on("dialog", lambda dialog: asyncio.create_task(dialog.accept()))
            await task.locator("button[data-action='delete']").click()
            await task.wait_for(state="detached")

            await page.evaluate("window.__taskflowFailNext = true")
            await page.locator("#clear-filters").click()
            await page.get_by_text("Request failed: Simulated database error").wait_for()

            assert not errors, f"Browser errors: {errors}"
            print("Supabase demo UI check passed (mocked transport): connect, sign-in, create, filter, edit, delete, XSS-safe text and error state.")
            print("This is a UI check only; it does not verify Supabase authentication, RLS or cloud deployment.")
            await browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


if __name__ == "__main__":
    asyncio.run(main())
