# TaskFlow REST API

Base URL: `http://localhost:8080/api/v1` (replace with the deployed HTTPS origin). Requests and responses use JSON. Task routes use HTTP Basic authentication; create an account at `/api/v1/auth/register` first. Every task/category query is scoped to the authenticated account.

## Account registration

`POST /auth/register` is public. It validates the email and requires a password from 12 to 128 characters. A successful response is `201 Created` and creates starter categories.

```json
{"email":"student@example.com","password":"a-long-demo-password"}
```

Duplicate emails return `409 Conflict`. Do not send credentials over plain HTTP outside a local demonstration.

## Categories

`GET /categories` returns the signed-in user's categories:

```json
[{"id":1,"name":"Study","color":"#9966e8"}]
```

## Tasks

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/tasks` | List tasks; accepts filters below | 200 |
| GET | `/tasks/{id}` | Read one owned task | 200 |
| POST | `/tasks` | Create task | 201 |
| PUT | `/tasks/{id}` | Replace editable fields | 200 |
| DELETE | `/tasks/{id}` | Delete one owned task | 204 |

List filters are optional: `status=TODO\|IN_PROGRESS\|DONE`, `priority=LOW\|MEDIUM\|HIGH`, `categoryId=1`, `dueBefore=2026-12-09`, and `q=architecture`. Filters can be combined.

Create/update body:

```json
{
  "title":"Review API contracts",
  "description":"Check status codes and validation behavior",
  "status":"IN_PROGRESS",
  "priority":"HIGH",
  "dueDate":"2026-12-09",
  "categoryId":1
}
```

`title`, `status`, `priority`, and `categoryId` are required. Title is limited to 120 characters; description to 1,000. `dueDate` is an ISO date or `null`.

The response includes the task ID, category label/color, and create/update timestamps. A task ID owned by a different account is returned as `404`, so the API does not reveal whether another user's task exists.

## Errors

| Status | Example cause |
|---|---|
| 400 | Missing/invalid enum, malformed JSON, or validation failure |
| 401 | No valid Basic credentials |
| 404 | Task/category does not exist in this account |
| 409 | Account email already registered |

Errors use a stable shape with `timestamp`, `status`, `error`, `message`, `path`, and optional `fieldErrors`.

## Example

```bash
curl -u student@example.com:a-long-demo-password \
  -H 'Content-Type: application/json' \
  -d '{"title":"Test Task","status":"TODO","priority":"MEDIUM","categoryId":1}' \
  https://your-host.example/api/v1/tasks
```

For public deployment, use HTTPS and a strong password. The browser does not persist the Basic credential beyond the open page.
