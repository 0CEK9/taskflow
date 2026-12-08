# TaskFlow demonstration recording script

This plan defines the three demo slots in `doc/video-assembly.json`: about 15 minutes for the local application, 10 minutes for the REST API/database/tests, and 10 minutes for Supabase RLS and deployment. The final edit inserts them after slides 32, 38 and 45. The current video uses Playwright-captured local screens, local test/API evidence and Kokoro narration. Supabase is configured and the Spring service is live; two-user RLS verification and a real cloud screen recording remain outstanding.

## Current assembled video

The current local MP4 is `.run/final/taskflow-presentation.mp4` and measures 128.01 minutes. Its three demo slots total about 35.35 minutes. The UI slot opens with the real 20.84-second Playwright browser capture; the remaining demo time is narrated, timed walkthrough footage built from captured screens and actual local API/test evidence. The Supabase/deployment slot is a preparation walkthrough, not a live RLS verification or deployed-service recording. If the assessment requires continuous manual recordings or live cloud proof, record replacements using the instructions below and rebuild the MP4.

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

Playwright signs in with the synthetic local demo account, creates a temporary task, exercises search and priority filtering, updates and completes it, demonstrates deletion, and removes its temporary rows. It writes the 1920×1080 browser video, actual HTTP-response report and reusable screenshots under `.run/playwright-recordings/` and `.run/demo-frames/`. The live browser recording is 20.84 seconds; it is inserted at the opening of the UI walkthrough. Kokoro generates the longer local demo narration from [demo-narration.json](demo-narration.json), and FFmpeg creates the three 15/10/10-minute slots from the captured screens and narration. The API/test clip shows actual local responses and the Maven test report. The Supabase/deployment clip is a source and configuration walkthrough labelled not applied/not deployed. It is not a live RLS test or deployment recording. The matching short-preview script remains in [playwright-preview-narration.md](playwright-preview-narration.md).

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

This section requires a real Supabase project and hosting account. Use a disposable project and two synthetic test users. A publishable key may be used in the browser; never expose the database password, secret API key or `service_role` key. Supabase SQL Editor runs with an elevated database role, so it is useful for inspecting policies but does not prove what an authenticated browser user can see. Verify isolation from two signed-in user sessions in the actual direct demo.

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

**3:00–5:00 — User A.** In PowerShell from the repository root, start the static site:

```powershell
Set-Location examples/supabase-demo
python -m http.server 5500
```

Open `http://localhost:5500`, enter the real project URL and publishable key, register/sign in as user A, create a category and synthetic task, and show it in the list. Keep secret and `service_role` credentials off-screen.

**5:00–7:00 — User B.** Use a separate private browser profile or clean session. Sign in as user B. Show that B cannot see A's task; create a different task, switch back to A and verify B's task is also hidden. Explain that `owner_id = auth.uid()` scopes both tables. Report only what the live project displays.

**7:00–8:00 — Cross-owner check.** The current direct demo UI supports create, read, status update and delete but does not expose an owner-ID edit. Do not imply that it tested a forged owner update. Show the policies' `WITH CHECK` expressions and state that this is policy inspection. The two-user read-isolation check is the live RLS demonstration.

**8:00–9:30 — Deployment configuration.** Show `render.yaml` and the environment-variable names in the Render dashboard with all values hidden. Explain that the production Spring app uses Supabase PostgreSQL with `SPRING_PROFILES_ACTIVE=prod` and validates a schema applied beforehand. Show a public HTTPS health endpoint only after a real deployment exists.

**9:30–10:00 — Actual outcome.** Show `https://taskflow-demo-okrv.onrender.com/` and its real `/actuator/health` response with `status: UP`. Show the signed-in create/update/delete flow from the recording. The account owner confirmed that the task update persisted after signing in again; no screen recording has been captured yet. State that two-user Supabase RLS verification remains pending. Never show passwords or secret environment values.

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
