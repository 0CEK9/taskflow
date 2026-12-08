# TaskFlow Supabase and Render deployment

This document records the real Supabase, GitHub Pages and Render configuration. Both application paths are live. The Spring health endpoint returns `UP`; live browser CRUD and persistence checks passed in both architectures. Live two-user Supabase RLS verification passed 17/17 checks. The local Spring Boot profile uses H2 and does not require Supabase credentials.

## Production layout

- The Spring Boot application uses the `app_users`, `categories` and `tasks` tables through JDBC/JPA. Browser requests go through the authenticated Spring API. Browser roles `anon` and `authenticated` have no table grants on these three tables.
- The separate comparison app in `examples/supabase-demo` calls Supabase Auth and PostgREST directly. It uses only `direct_categories` and `direct_tasks`, with RLS policies based on `auth.uid()`.
- Keep these paths separate. Do not configure Spring to use a browser publishable key, and do not put a database password, Supabase secret key or `service_role` key in browser code.

## 1. Create a free Supabase project

1. The development project is `vdjptevyhfriupqxfese` at `https://vdjptevyhfriupqxfese.supabase.co`; its dashboard reports Healthy. Keep the database password in a private team password manager.
2. In **Project Settings → Database**, obtain the database connection details. Prefer the direct connection when the hosting network supports it; otherwise use the session pooler details shown by Supabase. Copy the full connection host and user from the dashboard because pooler usernames can include the project reference.
3. Keep the database password in the hosting provider's secret store. Do not save it in this repository or record it on screen.
4. `examples/database/schema.sql` and `examples/database/supabase-rls.sql` have both been applied to the live database through the authenticated Supabase CLI.
5. Catalog checks confirmed the direct tables have RLS enabled, the owner policies exist, and grants separate the direct-demo tables from Spring's tables. A separate live two-user test passed 17/17 runtime checks; sanitized results are in `.run/supabase-rls-verification.json`.

No paid plan is needed for this course demonstration. Supabase's Free projects can pause after a week of low database activity, so open the project and exercise both applications shortly before the presentation. Do not upgrade or enable paid add-ons without the account holder's approval.

The first script creates an empty production application schema. It does not create an account. After deployment, register a synthetic test account through the HTTPS API, or use the onboarding path agreed by the team. Do not copy the local demo password into production.

## 2. Configure and publish the direct Supabase demo

1. In **Project Settings → API**, copy the project URL and the publishable key. These are client configuration values; do not use the legacy secret key or `service_role` key.
2. The repository includes `.github/workflows/deploy-supabase-pages.yml`, which deploys `examples/supabase-demo/` to GitHub Pages on a push to `main`. The workflow succeeded for commit `63162a0`; the deployed page returned HTTP 200 on 2026-12-08 at `https://73454tughan.github.io/taskflow/`. Its `config.js` loads the public project URL and publishable key by default. Keep the Pages URL and local test URL (`http://localhost:5500/**`) in Supabase Auth's allowed redirect URLs.

3. Start the static site locally with:

   ```powershell
   Set-Location examples/supabase-demo
   python -m http.server 5500
   ```

4. Open `http://localhost:5500`. The demo loads the project's public URL and publishable key from `config.js`; no manual setup is needed. Never commit a secret key or password.
5. The live CRUD and two-user checks have passed. The runner created two disposable confirmed accounts, verified category/task isolation and owner operations through the live API, captured the browser flows, then removed the accounts and rows. The sanitized result is in `.run/supabase-rls-verification.json`. New public sign-ups still require email confirmation; SMTP is not configured.
6. Supabase SQL Editor executes with an elevated role and is not a substitute for an authenticated-user RLS test. Before sharing the recording, ensure no password or private credential was recorded.

Email confirmation settings affect whether new test users can sign in immediately. Choose the project setting appropriate for the class demonstration, use disposable email addresses, and document the setting in the recording. Do not disable confirmation on a production project solely to simplify a demo.

## 3. Deploy the Spring service to Render

1. Publish the repository from a student's GitHub account and connect that repository in Render. The existing `render.yaml` defines a Docker web service and `/actuator/health` health check.
2. Choose the free web-service plan and review the blueprint values before creating the service. No paid resources are required for this demo. Free Render services can spin down after inactivity and take about a minute to wake; this affects the first request but not Supabase PostgreSQL persistence. In Render's environment settings, add the database values as secrets:

   | Key | Value |
   |---|---|
   | `SPRING_PROFILES_ACTIVE` | `prod` |
   | `SPRING_DATASOURCE_URL` | `jdbc:postgresql://<dashboard-host>:5432/postgres?sslmode=require` (use the host/port/database shown in Supabase; session pooler may require a different username) |
   | `SPRING_DATASOURCE_USERNAME` | exact database username shown in Supabase |
   | `SPRING_DATASOURCE_PASSWORD` | Supabase database password |
   | `PORT` | `8080` (the container exposes the Spring port; Render provides its runtime port as needed) |

3. Keep all datasource values in Render's environment dashboard. Never commit `.env`; `.env.example` is only a placeholder template.
4. Deploy and wait for Render's health check. If startup reports missing tables or schema validation errors, confirm `schema.sql` was applied before troubleshooting application code. The production profile validates the schema; it does not create or alter the database.
5. Copy the real HTTPS URL from Render. Verify `https://<real-host>/actuator/health`, register a synthetic account, create/read/update/delete one task, and verify an unauthenticated task request returns `401`. Run the Maven tests from a clean checkout before recording.
6. Record the observed URL and health result only after this check. Do not use a guessed URL or show a deployment link before it exists.

Render plan availability, resource limits, egress support and Supabase connection options can change. If the selected Render plan cannot connect to Supabase's direct IPv6 endpoint, use the Supabase session pooler connection string and its matching username, or choose a host with compatible networking.

## 4. Local pre-deployment checks

From `examples/backend`:

```powershell
.\mvnw.cmd test
```

Confirm the tests finish successfully before deployment. They use the test configuration and do not prove a live Supabase connection or production authentication flow. Locally, run the app with its default `dev` profile and confirm the UI/API smoke tests. Do not set `SPRING_PROFILES_ACTIVE=prod` locally unless you intend to use a real PostgreSQL database and have populated its credentials in the process environment.

## 5. RLS verification and evidence

Apply the SQL, then test through the direct Supabase browser client with two different authenticated users. For each user, record the successful visibility of their own task and the absence of the other user's task. Attempt a cross-owner update/delete only through an authenticated client if the demo UI supports it. Capture the actual response; do not infer a runtime pass from policy text alone.

Use the SQL Editor for configuration inspection only:

```sql
select tablename, policyname, cmd, roles, qual, with_check
from pg_policies
where schemaname = 'public'
  and tablename in ('direct_categories', 'direct_tasks')
order by tablename, policyname;
```

## Current deployment status

- Supabase project `vdjptevyhfriupqxfese` and both SQL scripts are applied. Catalog inspection confirmed the direct-demo tables, RLS policies and grants. Live two-user verification passed 17/17 checks; temporary accounts and rows were removed. New registrations require email confirmation; SMTP is not configured.
- Public repository: `https://github.com/73454tughan/taskflow`. GitHub Pages is live at `https://73454tughan.github.io/taskflow/`, returned HTTP 200 on 2026-12-08 and loads the default public Supabase configuration.
- Render CLI is authenticated in the account workspace. Spring Boot is live at `https://taskflow-demo-okrv.onrender.com/`. Deployment of commit `f42a5d0` completed on 2026-12-08; the app page returned HTTP 200 and `/actuator/health` returned HTTP 200 with `status: UP`. The app no longer sends the browser Basic-auth challenge, the hard-coded name greeting was removed, and the PostgreSQL task search handles an empty query.
- On 2026-12-08, an independent Playwright run verified synthetic registration, sign-in, task creation, status update, persistence after reload and fresh sign-in, and deletion on Render. It captured 10 successful API responses and removed the temporary account and rows.
- Live two-user RLS passed 17/17 checks. Playwright captured 141.6 seconds of direct Supabase and 65.6 seconds of Spring Boot footage. The cloud chapter was refreshed and inserted into the final video.
- The prior upload at `https://www.youtube.com/watch?v=9mxh8zu5NK0` is superseded by corrected narration on slides 40, 43, 44 and 48. Upload the current `.run/final/taskflow-presentation.mp4` as Unlisted, verify playback, then record its new URL. The course portal has not been submitted.
