#!/usr/bin/env python3
"""Run the live RLS verifier with short-lived synthetic Supabase accounts.

The PowerShell wrapper retrieves keys from the authenticated Supabase CLI.
Only the verifier's pass/fail results are written to the evidence report; keys,
passwords, emails and user IDs are never printed or saved.
"""

from __future__ import annotations

import json
import os
import secrets
import string
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / ".run" / "supabase-rls-verification.json"


def request_json(url: str, *, method: str, key: str, bearer: str, body: object = None) -> tuple[int, object]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"apikey": key, "Authorization": f"Bearer {bearer}", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, method=method, headers=headers)
    try:
        with urlopen(request, timeout=25) as response:
            raw = response.read()
            payload = json.loads(raw) if raw else None
            return response.status, payload
    except HTTPError as error:
        error.read()
        return error.code, None


def require_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required local environment variable: {name}")
    return value


def main() -> int:
    base_url = require_env("SUPABASE_URL").rstrip("/")
    publishable = require_env("SUPABASE_PUBLISHABLE_KEY")
    service_role = require_env("SUPABASE_SERVICE_ROLE_KEY")
    nonce = secrets.token_hex(6)
    alphabet = string.ascii_letters + string.digits
    accounts = [
        {
            "email": f"taskflow-rls-{nonce}-{label}@example.com",
            "password": "Tf!" + "".join(secrets.choice(alphabet) for _ in range(32)),
            "id": None,
        }
        for label in ("a", "b")
    ]
    provisioned = 0
    verify_exit = 1
    ui_capture_exit = 1
    spring_capture_exit = 1
    cleanup_ok = True
    checks_passed = False
    ui_capture_passed = False
    spring_capture_passed = False
    env = os.environ.copy()

    try:
        for account in accounts:
            status, payload = request_json(
                f"{base_url}/auth/v1/admin/users",
                method="POST",
                key=service_role,
                bearer=service_role,
                body={"email": account["email"], "password": account["password"], "email_confirm": True},
            )
            if status not in (200, 201) or not isinstance(payload, dict):
                raise RuntimeError(f"Synthetic account creation returned HTTP {status}.")
            user = payload.get("user", payload)
            account["id"] = user.get("id") if isinstance(user, dict) else None
            if not account["id"]:
                raise RuntimeError("Supabase did not return a synthetic account ID.")
            provisioned += 1

        env.update(
            {
                "SUPABASE_URL": base_url,
                "SUPABASE_PUBLISHABLE_KEY": publishable,
                "SUPABASE_TEST_USER_A_EMAIL": accounts[0]["email"],
                "SUPABASE_TEST_USER_A_PASSWORD": accounts[0]["password"],
                "SUPABASE_TEST_USER_B_EMAIL": accounts[1]["email"],
                "SUPABASE_TEST_USER_B_PASSWORD": accounts[1]["password"],
            }
        )
        print("Two confirmed synthetic test accounts provisioned; identifiers and passwords are suppressed.")
        result = subprocess.run(
            [sys.executable, str(ROOT / "examples" / "supabase-demo" / "verify_rls.py")],
            cwd=ROOT,
            env=env,
            check=False,
        )
        verify_exit = result.returncode
        if verify_exit == 0:
            capture_env = env.copy()
            capture_env.pop("SUPABASE_SERVICE_ROLE_KEY", None)
            capture_env.pop("SUPABASE_PUBLISHABLE_KEY", None)
            capture = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "record-live-supabase-ui.py")],
                cwd=ROOT,
                env=capture_env,
                check=False,
            )
            ui_capture_exit = capture.returncode
            ui_report_path = ROOT / ".run" / "live-cloud-evidence" / "live-supabase-ui-results.json"
            if ui_report_path.is_file():
                try:
                    ui_capture_passed = bool(json.loads(ui_report_path.read_text(encoding="utf-8")).get("passed"))
                except (OSError, json.JSONDecodeError):
                    ui_capture_passed = False
        if ui_capture_exit == 0:
            spring_env = env.copy()
            for name in (
                "SUPABASE_PUBLISHABLE_KEY",
                "SUPABASE_TEST_USER_A_EMAIL",
                "SUPABASE_TEST_USER_A_PASSWORD",
                "SUPABASE_TEST_USER_B_EMAIL",
                "SUPABASE_TEST_USER_B_PASSWORD",
            ):
                spring_env.pop(name, None)
            capture = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "record-live-spring-ui.py")],
                cwd=ROOT,
                env=spring_env,
                check=False,
            )
            spring_capture_exit = capture.returncode
            spring_report_path = ROOT / ".run" / "live-cloud-evidence" / "live-spring-ui-results.json"
            if spring_report_path.is_file():
                try:
                    spring_capture_passed = bool(json.loads(spring_report_path.read_text(encoding="utf-8")).get("passed"))
                except (OSError, json.JSONDecodeError):
                    spring_capture_passed = False
        if REPORT.is_file():
            try:
                checks_passed = bool(json.loads(REPORT.read_text(encoding="utf-8")).get("passed"))
            except (OSError, json.JSONDecodeError):
                checks_passed = False
    except Exception as error:
        print(f"Live RLS run could not complete: {type(error).__name__}: {error}")
    finally:
        # Remove any surviving test rows through the privileged test-only
        # cleanup path, limited strictly to the generated user IDs.
        for account in accounts:
            user_id = account.get("id")
            if not user_id:
                continue
            for table in ("direct_tasks", "direct_categories"):
                status, _ = request_json(
                    f"{base_url}/rest/v1/{table}?owner_id=eq.{user_id}",
                    method="DELETE",
                    key=service_role,
                    bearer=service_role,
                )
                if status not in (200, 204):
                    cleanup_ok = False
            status, _ = request_json(
                f"{base_url}/auth/v1/admin/users/{user_id}",
                method="DELETE",
                key=service_role,
                bearer=service_role,
            )
            if status not in (200, 204):
                cleanup_ok = False

        for name in (
            "SUPABASE_SERVICE_ROLE_KEY",
            "SUPABASE_PUBLISHABLE_KEY",
            "SUPABASE_TEST_USER_A_EMAIL",
            "SUPABASE_TEST_USER_A_PASSWORD",
            "SUPABASE_TEST_USER_B_EMAIL",
            "SUPABASE_TEST_USER_B_PASSWORD",
        ):
            env.pop(name, None)
        for account in accounts:
            account["password"] = ""
            account["email"] = ""

        REPORT.parent.mkdir(parents=True, exist_ok=True)
        try:
            report = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.is_file() else {}
        except json.JSONDecodeError:
            report = {}
        report.update(
            {
                "temporary_accounts_created": provisioned,
                "temporary_accounts_deleted": cleanup_ok and provisioned == 2,
                "live_browser_crud_and_rls_capture_passed": ui_capture_passed,
                "live_spring_crud_persistence_capture_passed": spring_capture_passed,
                "live_browser_capture_file": ".run/live-cloud-evidence/live-supabase-crud-rls.mp4",
                "live_spring_capture_file": ".run/live-cloud-evidence/live-spring-crud-persistence.mp4",
                "run_at_utc": report.get("run_at_utc", datetime.now(timezone.utc).isoformat()),
            }
        )
        if isinstance(report.get("cleanup_results"), list):
            report["cleanup_results"] = [
                {key: value for key, value in item.items() if key != "id"}
                for item in report["cleanup_results"]
            ]
        report["passed"] = (
            bool(report.get("passed"))
            and checks_passed
            and cleanup_ok
            and provisioned == 2
            and ui_capture_passed
            and spring_capture_passed
        )
        REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Live browser capture: {'PASS' if ui_capture_passed and ui_capture_exit == 0 else 'FAIL'}.")
    print(f"Live Spring capture: {'PASS' if spring_capture_passed and spring_capture_exit == 0 else 'FAIL'}.")
    print(f"Temporary-account cleanup: {'PASS' if cleanup_ok and provisioned == 2 else 'FAIL'}.")
    print(f"Live RLS report: {REPORT}")
    return 0 if verify_exit == 0 and ui_capture_exit == 0 and spring_capture_exit == 0 and checks_passed and ui_capture_passed and spring_capture_passed and cleanup_ok and provisioned == 2 else 1


if __name__ == "__main__":
    raise SystemExit(main())
