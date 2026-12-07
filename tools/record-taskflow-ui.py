#!/usr/bin/env python3
"""Record an honest, repeatable browser walkthrough of the local TaskFlow app.

The app must be running on http://localhost:8080 with its seeded demo account.
Playwright videos are written as WebM; FFmpeg converts them to the MP4 format
used by the presentation assembly pipeline. This script uses no cloud accounts.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / ".run" / "playwright-recordings"
DEFAULT_FRAMES = ROOT / ".run" / "demo-frames" / "ui"
BASE_URL = "http://localhost:8080"


def find_media_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    package_root = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    matches = sorted(package_root.glob(f"Gyan.FFmpeg_*/*/bin/{name}.exe")) if package_root.is_dir() else []
    return str(matches[-1]) if matches else None


def media_duration(ffprobe: str, path: Path) -> float:
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True,
        text=True,
        capture_output=True,
    )
    return float(result.stdout.strip())


def mux_preview(ffmpeg: str, ffprobe: str, video: Path, audio: Path, destination: Path) -> float:
    seconds = media_duration(ffprobe, video)
    temporary = destination.with_name(destination.stem + ".tmp.mp4")
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(video),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p",
            "-af",
            "aresample=48000:async=1:first_pts=0,apad",
            "-t",
            f"{seconds:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "24",
            "-profile:v",
            "high",
            "-level:v",
            "4.1",
            "-g",
            "60",
            "-keyint_min",
            "60",
            "-sc_threshold",
            "0",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-video_track_timescale",
            "90000",
            "-movflags",
            "+faststart",
            str(temporary),
        ],
        check=True,
    )
    temporary.replace(destination)
    return media_duration(ffprobe, destination)


def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--frame-dir", type=Path, default=DEFAULT_FRAMES)
    parser.add_argument("--headed", action="store_true", help="Show Microsoft Edge during recording")
    return parser.parse_args()


async def main() -> None:
    args = get_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=True)
    frame_dir = args.frame_dir.resolve()
    frame_dir.mkdir(parents=True, exist_ok=True)
    video_dir = output / "webm"
    video_dir.mkdir(parents=True, exist_ok=True)
    title = f"Playwright recording {date.today().isoformat()}"
    events: list[dict[str, str | int]] = []

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="msedge", headless=not args.headed)
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            device_scale_factor=1,
            record_video_dir=str(video_dir),
            record_video_size={"width": 1920, "height": 1080},
            http_credentials={
                "username": "demo@taskflow.local",
                "password": "taskflow-demo",
                "origin": BASE_URL,
            },
        )
        page = await context.new_page()
        page.on(
            "response",
            lambda response: events.append(
                {"status": response.status, "url": response.url}
            )
            if "/api/v1/" in response.url
            else None,
        )
        page.on("pageerror", lambda error: events.append({"page_error": str(error)}))

        try:
            print("1. Opening the local application", flush=True)
            await page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30_000)
            await page.wait_for_function(
                "document.querySelector('#connection-label')?.textContent.includes('Connected')",
                timeout=20_000,
            )
            await page.wait_for_timeout(1_000)
            await page.screenshot(path=str(frame_dir / "01-dashboard.png"))

            # Show the app's own login dialog, then authenticate against the
            # running local Spring API using the documented synthetic account.
            print("2. Demonstrating sign-in", flush=True)
            await page.locator("#logout").click()
            await page.screenshot(path=str(frame_dir / "02-login.png"))
            await page.locator("#login-email").fill("demo@taskflow.local")
            await page.locator("#login-password").fill("taskflow-demo")
            await page.locator("#login-form button[type='submit']").click()
            await page.wait_for_function(
                "document.querySelector('#connection-label')?.textContent.includes('Connected')",
                timeout=20_000,
            )
            await page.wait_for_timeout(2_500)
            await page.screenshot(path=str(frame_dir / "03-signed-in.png"))

            print("3. Creating and filtering a task", flush=True)
            run_id = datetime.now().strftime("%Y%m%d%H%M%S")
            primary_title = f"Playwright UI demo {run_id}"
            secondary_title = f"Temporary cleanup demo {run_id}"
            await page.locator("#add-task").click()
            await page.screenshot(path=str(frame_dir / "04-create-form.png"))
            await page.locator("#task-title").fill(primary_title)
            await page.locator("#task-description").fill(
                "Synthetic local walkthrough: create, filter, update and complete."
            )
            await page.locator("#task-priority").select_option("HIGH")
            await page.locator("#task-date").fill(
                (date.today() + timedelta(days=7)).isoformat()
            )
            await page.locator("#task-form button[type='submit']").click()
            await page.get_by_text(primary_title, exact=True).wait_for()
            await page.wait_for_timeout(2_500)
            await page.screenshot(path=str(frame_dir / "05-created-task.png"))

            await page.locator("#search").fill("Playwright UI demo")
            await page.wait_for_function("document.querySelector('#result-count')?.textContent === '1 task'")
            await page.screenshot(path=str(frame_dir / "06-search-result.png"))
            await page.wait_for_timeout(700)
            await page.locator("#filter-toggle").click()
            await page.locator("#priority-filter").select_option("HIGH")
            await page.wait_for_timeout(700)
            await page.screenshot(path=str(frame_dir / "07-priority-filter.png"))
            await page.locator("#clear-filters").click()
            await page.locator("#search").fill("")
            await page.wait_for_timeout(2_000)

            print("4. Editing and completing the task", flush=True)
            row = page.locator(".task-row").filter(has_text=primary_title)
            await row.locator(".task-title").click()
            await page.screenshot(path=str(frame_dir / "08-edit-form.png"))
            await page.locator("#task-title").fill(f"{primary_title} updated")
            await page.locator("#task-description").fill(
                "Updated through the TaskFlow task form and authenticated PUT route."
            )
            await page.locator("#task-status").select_option("IN_PROGRESS")
            await page.locator("#task-form button[type='submit']").click()
            await page.get_by_text(f"{primary_title} updated", exact=True).wait_for()
            await page.wait_for_timeout(2_000)
            await page.screenshot(path=str(frame_dir / "09-updated-task.png"))

            row = page.locator(".task-row").filter(has_text=f"{primary_title} updated")
            await row.locator("[data-action='status']").select_option("DONE")
            await page.wait_for_function(
                "Array.from(document.querySelectorAll('.task-row')).some(r => r.innerText.includes('Playwright UI demo') && r.querySelector('[data-action=status]')?.value === 'DONE')",
                timeout=15_000,
            )
            await page.locator(".nav-link[data-view='completed']").click()
            await page.get_by_text(f"{primary_title} updated", exact=True).wait_for()
            await page.wait_for_timeout(2_500)
            await page.screenshot(path=str(frame_dir / "10-completed-view.png"))

            # Create then remove a second synthetic row, showing the distinction
            # between changing status and deleting a resource.
            print("5. Demonstrating deletion and cleanup", flush=True)
            await page.locator(".nav-link[data-view='all']").click()
            await page.locator("#add-task").click()
            await page.locator("#task-title").fill(secondary_title)
            await page.locator("#task-description").fill("Synthetic row for the delete walkthrough.")
            await page.locator("#task-form button[type='submit']").click()
            await page.get_by_text(secondary_title, exact=True).wait_for()
            await page.wait_for_timeout(2_000)
            await page.screenshot(path=str(frame_dir / "11-delete-target.png"))

            async def answer_dialog(dialog) -> None:
                if dialog.type == "prompt":
                    await dialog.accept("delete")
                elif dialog.type == "confirm":
                    await dialog.accept()

            page.on("dialog", answer_dialog)
            second_row = page.locator(".task-row").filter(has_text=secondary_title)
            await second_row.locator("[data-action='menu']").click()
            await page.get_by_text(secondary_title, exact=True).wait_for(state="detached")
            await page.wait_for_timeout(600)

            # Remove the primary synthetic task from the completed view so the
            # recording leaves the local H2-backed demo account clean.
            await page.locator(".nav-link[data-view='completed']").click()
            primary_row = page.locator(".task-row").filter(has_text=f"{primary_title} updated")
            await primary_row.locator("[data-action='menu']").click()
            await page.get_by_text(f"{primary_title} updated", exact=True).wait_for(state="detached")
            await page.wait_for_timeout(1_200)
            await page.screenshot(path=str(frame_dir / "12-clean-dashboard.png"))
        finally:
            video = page.video
            await context.close()
            await browser.close()

        if video is None:
            raise RuntimeError("Playwright did not create a video file")
        source = await video.path()
        final_video = output / "taskflow-ui-crud.webm"
        source_path = Path(source)
        if source_path != final_video:
            source_path.replace(final_video)
        preview_mp4 = output / "taskflow-ui-crud.mp4"
        voiceover = output / "taskflow-ui-crud-voiceover.wav"
        mp4_seconds = None
        if voiceover.is_file():
            ffmpeg = find_media_tool("ffmpeg")
            ffprobe = find_media_tool("ffprobe")
            if not ffmpeg or not ffprobe:
                raise RuntimeError("FFmpeg/FFprobe are required to mux the Playwright voiceover")
            mp4_seconds = mux_preview(ffmpeg, ffprobe, final_video, voiceover, preview_mp4)
        report = {
            "recording": str(final_video),
            "mp4_preview": str(preview_mp4) if mp4_seconds is not None else None,
            "mp4_seconds": round(mp4_seconds, 3) if mp4_seconds is not None else None,
            "title": title,
            "application": BASE_URL,
            "account": "synthetic local demo account",
            "actions": [
                "local sign in",
                "create task",
                "search and priority filter",
                "edit task and update status",
                "mark complete and view completed tasks",
                "create and delete temporary task",
                "delete walkthrough task and restore seeded data",
            ],
            "api_responses": events,
            "page_errors": [event for event in events if "page_error" in event],
            "voiceover": str(voiceover) if mp4_seconds is not None else None,
            "warning": "This is a local TaskFlow UI recording, not a Supabase or deployment verification.",
        }
        (output / "taskflow-ui-crud.report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(json.dumps(report, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    asyncio.run(main())
