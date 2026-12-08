#!/usr/bin/env python3
"""Verify direct Supabase CRUD and two-user RLS with disposable test users.

Uses only the project's publishable key and authenticated user access tokens.
It creates unique temporary categories/tasks and removes them in a finally block.
"""

from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = Path(os.environ.get("TASKFLOW_RLS_REPORT", ROOT / ".run/supabase-rls-verification.json"))


class RequestFailure(RuntimeError):
    def __init__(self, status: int, operation: str, message: str = "") -> None:
        super().__init__(f"{operation} returned HTTP {status}" + (f": {message}" if message else ""))
        self.status = status


def required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Set {name} in the local environment before running this verification.")
    return value


def json_request(url: str, *, method: str = "GET", headers: dict[str, str] | None = None, body: object = None) -> tuple[int, object]:
    request_headers = {"Accept": "application/json", **(headers or {})}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")
    request = Request(url, data=data, headers=request_headers, method=method)
    try:
        with urlopen(request, timeout=25) as response:
            raw = response.read()
            return response.status, json.loads(raw) if raw else None
    except HTTPError as error:
        raw = error.read()
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {}
        message = payload.get("message") or payload.get("msg") or payload.get("error_description") or ""
        raise RequestFailure(error.code, method, str(message)) from None
    except URLError as error:
        raise RuntimeError(f"Network request failed: {error.reason}") from None


def sign_in(base_url: str, publishable_key: str, email: str, password: str) -> dict[str, str]:
    status, payload = json_request(
        f"{base_url}/auth/v1/token?grant_type=password",
        method="POST",
        headers={"apikey": publishable_key},
        body={"email": email, "password": password},
    )
    if status != 200 or not isinstance(payload, dict) or not payload.get("access_token"):
        raise RuntimeError("Supabase sign-in did not return an authenticated session.")
    return {"token": str(payload["access_token"]), "user_id": str(payload["user"]["id"])}


class SupabaseRest:
    def __init__(self, base_url: str, key: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.key = key
        self.token = token

    def request(self, table: str, *, method: str = "GET", params: dict[str, str] | None = None, body: object = None) -> object:
        query = urlencode(params or {})
        url = f"{self.base_url}/rest/v1/{table}" + (f"?{query}" if query else "")
        _, payload = json_request(
            url,
            method=method,
            headers={
                "apikey": self.key,
                "Authorization": f"Bearer {self.token}",
                "Prefer": "return=representation",
            },
            body=body,
        )
        return payload


def check(results: list[dict[str, object]], name: str, passed: bool, detail: str = "") -> bool:
    results.append({"name": name, "passed": passed, "detail": detail})
    print(f"{'PASS' if passed else 'FAIL'}  {name}" + (f" — {detail}" if detail else ""))
    return passed


def rows(client: SupabaseRest, table: str, row_id: str) -> list[dict[str, object]]:
    result = client.request(table, params={"select": "id,owner_id,title,status", "id": f"eq.{row_id}"})
    if not isinstance(result, list):
        raise RuntimeError(f"Expected a row array from {table}.")
    return result


def category_rows(client: SupabaseRest, row_id: str) -> list[dict[str, object]]:
    result = client.request(
        "direct_categories",
        params={"select": "id,owner_id,name", "id": f"eq.{row_id}"},
    )
    if not isinstance(result, list):
        raise RuntimeError("Expected a row array from direct_categories.")
    return result


def main() -> int:
    base_url = required_env("SUPABASE_URL").rstrip("/")
    key = required_env("SUPABASE_PUBLISHABLE_KEY")
    users = {
        "A": (required_env("SUPABASE_TEST_USER_A_EMAIL"), required_env("SUPABASE_TEST_USER_A_PASSWORD")),
        "B": (required_env("SUPABASE_TEST_USER_B_EMAIL"), required_env("SUPABASE_TEST_USER_B_PASSWORD")),
    }
    if users["A"][0].lower() == users["B"][0].lower():
        raise SystemExit("The two test users must be different accounts.")

    results: list[dict[str, object]] = []
    clients: dict[str, SupabaseRest] = {}
    category_ids: dict[str, str] = {}
    task_ids: dict[str, str] = {}
    unexpected_task_ids: list[str] = []
    cleanup_results: list[dict[str, object]] = []
    nonce = uuid.uuid4().hex[:12]
    overall_ok = True

    try:
        sessions = {label: sign_in(base_url, key, email, password) for label, (email, password) in users.items()}
        if sessions["A"]["user_id"] == sessions["B"]["user_id"]:
            raise RuntimeError("Supabase returned the same user ID for both test accounts.")
        clients = {label: SupabaseRest(base_url, key, session["token"]) for label, session in sessions.items()}
        check(results, "Two distinct users can sign in", True)

        for label in ("A", "B"):
            category_name = f"TaskFlow RLS {label} {nonce}"
            created = clients[label].request(
                "direct_categories",
                method="POST",
                params={"select": "id,name,owner_id"},
                body={"name": category_name, "color": "#5278f6"},
            )
            if not isinstance(created, list) or not created:
                raise RuntimeError(f"User {label} could not create a temporary category.")
            category_ids[label] = str(created[0]["id"])
            if str(created[0].get("owner_id")) != sessions[label]["user_id"]:
                overall_ok &= check(results, f"User {label} category owner is assigned by the database", False)
            else:
                overall_ok &= check(results, f"User {label} category owner is assigned by the database", True)

            title = f"TaskFlow RLS {label} {nonce}"
            created_task = clients[label].request(
                "direct_tasks",
                method="POST",
                params={"select": "id,title,owner_id,status"},
                body={"title": title, "status": "TODO", "priority": "HIGH", "category_id": category_ids[label]},
            )
            if not isinstance(created_task, list) or not created_task:
                raise RuntimeError(f"User {label} could not create a temporary task.")
            task_ids[label] = str(created_task[0]["id"])

        for label in ("A", "B"):
            own_category = category_rows(clients[label], category_ids[label])
            own_category_ok = len(own_category) == 1 and own_category[0].get("owner_id") == sessions[label]["user_id"]
            overall_ok &= check(results, f"User {label} can read their own category", own_category_ok)
            other = "B" if label == "A" else "A"
            other_category = category_rows(clients[label], category_ids[other])
            overall_ok &= check(results, f"User {label} cannot read user {other}'s category", not other_category)

        for label in ("A", "B"):
            own_rows = rows(clients[label], "direct_tasks", task_ids[label])
            own_ok = len(own_rows) == 1 and own_rows[0].get("owner_id") == sessions[label]["user_id"]
            overall_ok &= check(results, f"User {label} can read their own task", own_ok)
            other = "B" if label == "A" else "A"
            other_rows = rows(clients[label], "direct_tasks", task_ids[other])
            overall_ok &= check(results, f"User {label} cannot read user {other}'s task", not other_rows)

        # A forged owner ID must be rejected by the database policy even when
        # the caller knows another user's task and category UUIDs.
        try:
            forged = clients["B"].request(
                "direct_tasks",
                method="POST",
                params={"select": "id,title"},
                body={
                    "title": f"forged-{nonce}",
                    "status": "TODO",
                    "priority": "LOW",
                    "category_id": category_ids["A"],
                    "owner_id": sessions["A"]["user_id"],
                },
            )
            if isinstance(forged, list) and forged:
                unexpected_task_ids.extend(str(row["id"]) for row in forged)
            overall_ok &= check(results, "Forged cross-owner insert is rejected", False, "The database returned a row.")
        except RequestFailure as error:
            overall_ok &= check(results, "Forged cross-owner insert is rejected", error.status in (401, 403))

        for operation, method, body in (
            ("update", "PATCH", {"status": "DONE"}),
            ("delete", "DELETE", None),
        ):
            try:
                changed = clients["B"].request(
                    "direct_tasks",
                    method=method,
                    params={"id": f"eq.{task_ids['A']}", "select": "id"},
                    body=body,
                )
                changed_rows = changed if isinstance(changed, list) else []
                overall_ok &= check(results, f"User B cannot {operation} user A's task", not changed_rows)
            except RequestFailure as error:
                overall_ok &= check(results, f"User B cannot {operation} user A's task", error.status in (401, 403))

        final_a = rows(clients["A"], "direct_tasks", task_ids["A"])
        unchanged = len(final_a) == 1 and final_a[0].get("status") == "TODO"
        overall_ok &= check(results, "User A's task remains unchanged after user B's attempts", unchanged)

        # Exercise a legitimate update and delete through the direct REST API.
        updated = clients["A"].request(
            "direct_tasks",
            method="PATCH",
            params={"id": f"eq.{task_ids['A']}", "select": "id,title,status"},
            body={"title": f"updated-{nonce}", "status": "IN_PROGRESS"},
        )
        update_ok = isinstance(updated, list) and len(updated) == 1 and updated[0].get("status") == "IN_PROGRESS"
        overall_ok &= check(results, "Owner can update their task through REST", update_ok)
        clients["A"].request("direct_tasks", method="DELETE", params={"id": f"eq.{task_ids['A']}", "select": "id"})
        deleted = rows(clients["A"], "direct_tasks", task_ids["A"])
        overall_ok &= check(results, "Owner can delete their task through REST", not deleted)

    except Exception as error:  # Keep credential values and request headers out of output.
        overall_ok = False
        check(results, "Live Supabase verification completed", False, f"{type(error).__name__}: {error}")
    finally:
        for label, client in clients.items():
            for task_id in ([task_ids[label]] if label in task_ids else []) + unexpected_task_ids:
                try:
                    client.request("direct_tasks", method="DELETE", params={"id": f"eq.{task_id}", "select": "id"})
                    remaining = client.request(
                        "direct_tasks",
                        params={"select": "id", "id": f"eq.{task_id}"},
                    )
                    removed = isinstance(remaining, list) and not remaining
                    cleanup_results.append(
                        {"resource": "task", "id": task_id, "cleanup_session": label, "completed": removed}
                    )
                except Exception as error:
                    cleanup_results.append(
                        {
                            "resource": "task",
                            "id": task_id,
                            "cleanup_session": label,
                            "completed": False,
                            "error_type": type(error).__name__,
                        }
                    )
        for label, client in clients.items():
            if label in category_ids:
                try:
                    client.request("direct_categories", method="DELETE", params={"id": f"eq.{category_ids[label]}", "select": "id"})
                    remaining = client.request(
                        "direct_categories",
                        params={"select": "id", "id": f"eq.{category_ids[label]}"},
                    )
                    removed = isinstance(remaining, list) and not remaining
                    cleanup_results.append(
                        {
                            "resource": "category",
                            "id": category_ids[label],
                            "cleanup_session": label,
                            "completed": removed,
                        }
                    )
                except Exception as error:
                    cleanup_results.append(
                        {
                            "resource": "category",
                            "id": category_ids[label],
                            "cleanup_session": label,
                            "completed": False,
                            "error_type": type(error).__name__,
                        }
                    )

    cleanup_complete = all(bool(item["completed"]) for item in cleanup_results)
    report = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_url": base_url,
        "passed": overall_ok and all(bool(item["passed"]) for item in results) and cleanup_complete,
        "checks": results,
        "cleanup_attempted": bool(cleanup_results),
        "cleanup_complete": cleanup_complete,
        "cleanup_results": cleanup_results,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Report: {REPORT_PATH}")
    print("Do not present this as completed unless this script ran against the deployed project and the report says passed=true.")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
