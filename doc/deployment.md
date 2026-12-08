# TaskFlow Supabase and Render deployment

This document records the real Supabase, GitHub Pages and Render configuration. The Supabase SQL setup and static demo are live. Spring Boot is deployed to Render and its public health endpoint has returned `UP`; signed-in CRUD and two-user RLS checks are still pending. The local Spring Boot profile uses H2 and does not require Supabase credentials.

## Production layout

- The Spring Boot application uses the `app_users`, `categories` and `tasks` tables through JDBC/JPA. Browser requests go through the authenticated Spring API. Browser roles `anon` and `authenticated` have no table grants on these three tables.
- The separate comparison app in `examples/supabase-demo` calls Supabase Auth and PostgREST directly. It uses only `direct_categories` and `direct_tasks`, with RLS policies based on `auth.uid()`.
- Keep these paths separate. Do not configure Spring to use a browser publishable key, and do not put a database password, Supabase secret key or `service_role` key in browser code.

## 1. Create a free Supabase project

1. The development project is `vdjptevyhfriupqxfese` at `https://vdjptevyhfriupqxfese.supabase.co`; its dashboard reports Healthy. Keep the database password in a private team password manager.
2. In **Project Settings → Database**, obtain the database connection details. Prefer the direct connection when the hosting network supports it; otherwise use the session pooler details shown by Supabase. Copy the full connection host and user from the dashboard because pooler usernames can include the project reference.
3. Keep the database password in the hosting provider's secret store. Do not save it in this repository or record it on screen.
4. `examples/database/schema.sql` and `examples/database/supabase-rls.sql` have both been applied to the live database through the authenticated Supabase CLI.
5. Catalog checks confirmed the direct tables have RLS enabled, the eight owner policies exist, and grants separate the direct-demo tables from Spring's tables. These are configuration checks, not a runtime test of two different users; that check remains pending.

No paid plan is needed for this course demonstration. Supabase's Free projects can pause after a week of low database activity, so open the project and exercise both applications shortly before the presentation. Do not upgrade or enable paid add-ons without the account holder's approval.

The first script creates an empty production application schema. It does not create an account. After deployment, register a synthetic test account through the HTTPS API, or use the onboarding path agreed by the team. Do not copy the local demo password into production.

## 2. Configure and publish the direct Supabase demo

1. In **Project Settings → API**, copy the project URL and the publishable key. These are client configuration values; do not use the legacy secret key or `service_role` key.
2. Before public deployment, publish only the static source. The repository includes `.github/workflows/deploy-supabase-pages.yml`, which deploys `examples/supabase-demo/` to GitHub Pages on a push to `main`. For each repository copy, open **Settings → Pages**, choose **GitHub Actions** as the source, then run the workflow. The workflow completed successfully, and the deployed page returned HTTP 200 on 2026-12-07 at `https://73454tughan.github.io/taskflow/`. Add that exact URL and the local test URL (`http://localhost:5500/**`) under Supabase Auth's allowed redirect URLs. Keep the Supabase site URL pointed at the real Pages URL.

3. Start the static site locally with:

   ```powershell
   Set-Location examples/supabase-demo
   python -m http.server 5500
   ```

4. Open `http://localhost:5500`, enter the project URL and publishable key, then create two synthetic users. Never commit a key or password. The static demo keeps its project settings in page memory.
5. Verify the CRUD workflow in the actual browser client. For reproducible two-user checks, create two confirmed disposable accounts, set the environment variables listed in `examples/supabase-demo/README.md`, and run `python .\\verify_rls.py` from that directory. It writes `.run/supabase-rls-verification.json`. That report is a real result only after the script connects to the configured project and completes with `passed: true`.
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

- Supabase project `vdjptevyhfriupqxfese` and both SQL scripts are applied. Catalog inspection confirmed the direct-demo tables, RLS policies and grants. One browser account signed in. The redirect allow-list showed the local and GitHub Pages paths; the Site URL value was not confirmed. Two-user RLS runtime verification remains pending.
- Public repository: `https://github.com/73454tughan/taskflow`. GitHub Pages is live at `https://73454tughan.github.io/taskflow/` and returned HTTP 200 on 2026-12-07.
- Render CLI is authenticated in the account workspace. Spring Boot is live at `https://taskflow-demo-okrv.onrender.com/`. Deployment of commit `f42a5d0` completed on 2026-12-08; the app page returned HTTP 200 and `/actuator/health` returned HTTP 200 with `status: UP`. The app no longer sends the browser Basic-auth challenge, the hard-coded name greeting was removed, and the PostgreSQL task search handles an empty query.
- On 2026-12-08, the account owner confirmed live sign-in, task creation, a status update that persisted after signing in again, and deletion of the temporary task. The page reported “Connected to TaskFlow API.” This is manual account-owner confirmation; no independent request log or screen recording was saved.
- Still pending: two-user Supabase RLS isolation and a real cloud demonstration recording for the affected video section. The Render app account is separate from Supabase Auth.
- Video upload and course portal submission remain account-holder actions; this workspace contains no upload or submission receipt.
