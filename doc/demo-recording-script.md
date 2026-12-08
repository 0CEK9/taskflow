# TaskFlow demonstration recording script

This plan defines the three demo slots in `doc/video-assembly.json`: about 15 minutes for the local application, 10 minutes for the REST API/database/tests, and 10 minutes for Supabase RLS and deployment. They are inserted after slides 32, 38 and 45. The final cloud slot now includes real Playwright recordings from the deployed GitHub Pages/Supabase and Spring Boot services, plus a live RLS report. The verification used two disposable Supabase accounts and cleaned up both accounts and all test rows afterward.

## Current assembled video

The current MP4 is `.run/final/taskflow-presentation.mp4` and measures 126.90 minutes (7,614.23 seconds), verified with FFprobe. Its three demonstration slots total about 35.35 minutes. The 10-minute cloud slot contains 207.2 seconds of live browser footage: 141.6 seconds of direct Supabase CRUD/RLS and 65.6 seconds of Spring Boot CRUD/persistence. Live Supabase RLS passed 17 of 17 checks, and both production browser runs verified create, update, reload persistence and cleanup. Four outdated slide narration tracks (slides 40, 43, 44 and 48) were corrected and rebuilt along with the cloud chapter; all other slide visuals, audio and demo content were reused. Evidence and reports are under `.run/live-cloud-evidence/` and `.run/supabase-rls-verification.json` (local, ignored artifacts).

## Recording setup

Use OBS Studio or another screen recorder. Capture the application window at 1920×1080, 30 fps, with a clear live explanation. Use window capture for the browser, terminal and SQL editor; keep the cursor visible and move it slowly. Turn on Do Not Disturb, close personal tabs and notifications, and use synthetic task titles and test accounts. Do not record passwords, database passwords, access tokens, secret API keys, `service_role` keys, or recovery information. If a secret appears, stop and record that section again.

Before each take, record a slate with the clip name and section title, wait two seconds, then begin. At the end, leave the final result visible for two seconds. Keep the clips separate; the assembly pipeline inserts them between narrated slides. Save MP4 files with H.264 video and AAC audio in `.run/demo-clips/`:

| File | Insertion point | Target duration |
|---|---:|---:|
| `01-taskflow-ui-crud.mp4` | after slide 32 | about 15:00 |
| `02-api-database-tests.mp4` | after slide 38 | about 10:00 |
| `03-supabase-rls-deployment.mp4` | after slide 45 | about 10:00 |

These are approximate slot targets. Explain the action while working, pause for results, and do not pad with an empty screen. If a cloud step cannot be performed, show the prepared configuration and state that it was not run; do not imply a live result.

## Automated local UI capture with Playwright

For a reproducible local browser pass, start the backend as described for Clip 1, then run:

```powershell
python tools/record-taskflow-ui.py
```

Playwright signs in with the synthetic local demo account, creates a temporary task, exercises search and priority filtering, updates and completes it, demonstrates deletion, and removes its temporary rows. It writes the 1920×1080 browser video, actual HTTP-response report and reusable screenshots under `.run/playwright-recordings/` and `.run/demo-frames/`. The live browser recording is 20.84 seconds and opens the UI walkthrough. Kokoro generates the local demo narration from [demo-narration.json](demo-narration.json), and FFmpeg builds the three demonstration slots. The API/test clip shows local responses and the Maven test report. The cloud clip now shows the deployed direct Supabase and Spring Boot paths and verified live RLS results. The matching short-preview script remains in [playwright-preview-narration.md](playwright-preview-narration.md).

## Clip 1 — TaskFlow UI, CRUD and filters (15 minutes)

### Prepare

Open PowerShell in the repository. Confirm Java 17 or newer with `java -version`, then start the app:

```powershell
Set-Location examples/backend
.\mvnw.cmd spring-boot:run
```

Wait for the Spring Boot “Started” message. Open `http://localhost:8080` in a clean browser window. Use the local demo account in the project README, or register a synthetic account. Do not use a real school or personal password.

### Recording checkpoints

- **0:00–1:30:** Identify the local app and demo-only database. Explain that this path uses a Spring Boot API and H2 in the `dev` profile. Show the sign-in page and authenticate.
- **1:30–3:00:** Point out the dashboard, status counts, project/category list, search and status tabs. Explain that counts and filters reflect the signed-in user's tasks.
- **3:00–5:00:** Create a task named `Prepare API demo`, description `Show create, filter, update and delete`, status `To do`, priority `High`; choose an existing category and a future due date. Save it and show the new row.
- **5:00–7:00:** Search for `API demo`, filter to its category, then switch to the high-priority or open-task view. Explain the visible result and clear each filter.
- **7:00–9:30:** Edit the title and description, change the status to in progress, and save. Show the updated row and status count. Explain that the form sends the editable fields to the API's `PUT` route.
- **9:30–11:00:** Mark the task done and open the completed view. Explain the difference between updating a task's status and deleting it.
- **11:00–12:30:** Create a second synthetic task. If the UI allows it, demonstrate blank-title validation and show the result. Do not claim server validation was tested from a client-side message alone.
- **12:30–14:00:** Delete the second task and confirm it disappears. Return to the first task and show its completed state. Summarize the CRUD path and filters exercised.
- **14:00–15:00:** Hold on the finished dashboard, state which environment was used, leave the local URL visible and wait two seconds before stopping.

If the initial sample data differs, use the categories that are actually shown. The interface chooses the category ID; do not assume a fixed ID.

## Clip 2 — REST API, SQL and automated tests (10 minutes)

Keep the backend running. Open a second PowerShell window. These commands use the local demo credentials and only the local development database. The header construction avoids printing the encoded credential as a literal token:

```powershell
$base = 'http://localhost:8080/api/v1'
$pair = 'demo@taskflow.local:taskflow-demo'
$encoded = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes($pair))
$headers = @{ Authorization = "Basic $encoded" }
```

### Recording checkpoints and exact requests

**0:00–1:00 — API overview.** Show `doc/api-documentation.md`. Explain that task routes require HTTP Basic authentication in this local demo and that public deployments must use HTTPS.

**1:00–2:00 — Read categories.** Choose an ID from the response instead of assuming one:

```powershell
$categories = Invoke-RestMethod "$base/categories" -Headers $headers
$categories | Format-Table id,name,color
$categoryId = $categories[0].id
```

**2:00–3:30 — Create a task.** Keep the response for subsequent requests:

```powershell
$body = @{
  title = 'API recording task'
  description = 'Synthetic task for the live demonstration'
  status = 'TODO'
  priority = 'HIGH'
  dueDate = (Get-Date).AddDays(7).ToString('yyyy-MM-dd')
  categoryId = $categoryId
} | ConvertTo-Json
$created = Invoke-RestMethod "$base/tasks" -Method Post -Headers $headers -ContentType 'application/json' -Body $body
$created | Format-List
```

**3:30–4:30 — Read and filter.** Show the individual item and a filtered list:

```powershell
Invoke-RestMethod "$base/tasks/$($created.id)" -Headers $headers | Format-List
Invoke-RestMethod "$base/tasks?priority=HIGH&q=recording" -Headers $headers | Format-Table id,title,status,priority
```

**4:30–5:30 — Update with `PUT`.** Send all editable fields:

```powershell
$body = @{
  title = 'API recording task updated'
  description = 'The full editable resource is sent with PUT'
  status = 'IN_PROGRESS'
  priority = 'HIGH'
  dueDate = $created.dueDate
  categoryId = $categoryId
} | ConvertTo-Json
Invoke-RestMethod "$base/tasks/$($created.id)" -Method Put -Headers $headers -ContentType 'application/json' -Body $body | Format-List
```

**5:30–6:00 — Delete.** Explain that `204 No Content` is the expected successful response:

```powershell
Invoke-WebRequest "$base/tasks/$($created.id)" -Method Delete -Headers $headers | Select-Object StatusCode
```

**6:00–7:00 — SQL and schema.** Show `examples/database/schema.sql` and `examples/database/queries.sql`. Explain owner foreign keys, the composite task/category ownership relationship, check constraints and indexes. The API commands above use the local H2 database, so the SQL Editor will not contain that local task. If a team Supabase PostgreSQL project is ready, run these read-only examples there using a synthetic account registered against that project. If it is not configured, show the query text and explicitly say it was not executed:

```sql
SELECT t.id, t.title, t.status, t.priority, t.due_date, c.name AS category
FROM tasks t
JOIN categories c ON c.id = t.category_id AND c.owner_id = t.owner_id
JOIN app_users u ON u.id = t.owner_id
WHERE u.email = 'demo@example.test'
  AND t.status = 'TODO'
  AND c.name = 'Study'
ORDER BY t.due_date NULLS LAST, t.created_at DESC;
```

```sql
SELECT c.name, COUNT(t.id) FILTER (WHERE t.status <> 'DONE') AS open_tasks
FROM categories c
JOIN app_users u ON u.id = c.owner_id
LEFT JOIN tasks t ON t.category_id = c.id AND t.owner_id = c.owner_id
WHERE u.email = 'demo@example.test'
GROUP BY c.id, c.name
ORDER BY c.name;
```

Also show `queries.sql`'s owner-scoped update/delete examples. Explain that `:current_user_email`, `:task_id` and `:current_user_id` are bind parameters supplied by an application or SQL client, not literal values for a SQL Editor. Do not run mutation statements against a shared or production database during the recording.

**7:00–9:00 — Automated tests.** In PowerShell, run:

```powershell
Set-Location examples/backend
.\mvnw.cmd test
```

Show the Maven/Surefire summary after the command exits. Explain which assertions cover authentication, CRUD, validation, filters and account isolation. Do not claim a pass before the process completes.

**9:00–10:00 — Actual result.** State the test count and status printed by Maven. If any test fails, keep the failure visible and describe it accurately; do not edit the recording to imply a pass.

## Clip 3 — Supabase RLS and deployment (10 minutes)

This section documents the completed live demonstration and provides repeatable recording checkpoints. It was verified against the deployed Supabase project and Spring service using two disposable Supabase accounts and browser/API sessions. The public GitHub Pages frontend loads the project URL and publishable key from its deployed `config.js`, so a user does not need to configure a project manually. A publishable key may be used in the browser; never expose the database password, secret API key or `service_role` key. Supabase SQL Editor runs with an elevated database role, so it is useful for inspecting policies but does not prove what an authenticated browser user can see.

### Recording checkpoints

**0:00–1:30 — Schema order.** In Supabase SQL Editor, show that `schema.sql` was applied before `supabase-rls.sql`. Point to `direct_categories` and `direct_tasks`. Explain that Spring's `app_users`, `categories` and `tasks` tables are reserved for the trusted backend. Keep credentials off-screen.

**1:30–3:00 — Policy and privilege inspection.** Run the read-only policy query:

```sql
select tablename, policyname, cmd, roles, qual, with_check
from pg_policies
where schemaname = 'public'
  and tablename in ('direct_categories', 'direct_tasks')
order by tablename, policyname;
```

Then inspect table grants:

```sql
select grantee, table_name, privilege_type
from information_schema.role_table_grants
where table_schema = 'public'
  and table_name in ('direct_categories', 'direct_tasks', 'app_users', 'categories', 'tasks')
order by table_name, grantee, privilege_type;
```

**3:00–5:00 — User A.** Open the deployed direct demo at `https://73454tughan.github.io/taskflow/`. Its public project configuration loads automatically. Sign in with a confirmed account, create a synthetic task, then reload and sign in again to confirm persistence. New sign-ups require email confirmation; SMTP is not configured for this project, so use an existing confirmed account unless email delivery is configured.

```powershell
Set-Location examples/supabase-demo
python -m http.server 5500
```

For a local rerun only, open `http://localhost:5500`. The same checked-in public config loads automatically. Sign in as user A, create a category and synthetic task, and show it in the list. Keep secret and `service_role` credentials off-screen.

**5:00–7:00 — User B.** Use a separate private browser profile or clean session. Sign in as user B. Show that B cannot see A's task; create a different task, switch back to A and verify B's task is also hidden. Explain that `owner_id = auth.uid()` scopes both tables. Report only what the live project displays.

**7:00–8:00 — Cross-owner check.** The browser UI does not expose an owner-ID edit. The live automated RLS run separately used the authenticated REST API to verify that a forged cross-owner insert is rejected, user B cannot update or delete user A's task, and user A's row remains unchanged. These checks are included in the saved 17/17 live report; do not present SQL Editor output by itself as proof of user isolation.

**8:00–9:30 — Deployment configuration.** Show `render.yaml` and the environment-variable names in the Render dashboard with all values hidden. Explain that the production Spring app uses Supabase PostgreSQL with `SPRING_PROFILES_ACTIVE=prod` and validates a schema applied beforehand. Show a public HTTPS health endpoint only after a real deployment exists.

**9:30–10:00 — Actual outcome.** Show `https://taskflow-demo-okrv.onrender.com/` and `https://taskflow-demo-okrv.onrender.com/actuator/health`, which returned HTTP 200 with `status: UP` during capture. The production browser recording shows a temporary account creating, updating, reloading and deleting a task; the synthetic account was deleted after verification. The deployed direct Supabase recording shows two-user isolation and persistence. The 17/17 report is `.run/supabase-rls-verification.json`. Never show passwords or secret environment values.

### RLS enabled-state query

Use this read-only query to confirm that RLS is enabled on both direct-demo tables:

```sql
select n.nspname as schema_name, c.relname as table_name,
       c.relrowsecurity as rls_enabled,
       c.relforcerowsecurity as rls_forced
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public'
  and c.relname in ('direct_categories', 'direct_tasks');
```

The SQL Editor may show rows because it uses a privileged database role. The proof of per-user isolation is the pair of authenticated browser sessions and their observed results. Record both positive checks (each user sees their own task) and negative checks (neither sees the other user's task).

## After recording

1. Save each real recording to the exact `.run/demo-clips/` filename above. Do not create placeholder or black-screen clips to satisfy a duration.
2. Review each clip for legible text, audible explanations, accidental secrets and correct outcomes.
3. Keep raw recordings separately if storage permits; the pipeline re-encodes normalized copies into `.run/final/segments/`.
4. Run `python tools/build-video.py --dry-run` to validate all required inputs, then `python tools/build-video.py` to assemble and verify the MP4 duration with FFprobe.
5. If a demonstration failed, fix the setup and record that step again before submission. Preserve truthful outputs and test results.
