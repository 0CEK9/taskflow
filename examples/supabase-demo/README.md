# Direct Supabase REST comparison

This separate demo uses Supabase Auth and the generated PostgREST API directly from a browser. It illustrates the BaaS path beside TaskFlow's Spring Boot API. It uses only a project URL and a publishable key. Never put a secret or `service_role` key in a browser.

## Local setup

1. Create a Supabase project and open SQL Editor.
2. Run `../database/schema.sql` first, then `../database/supabase-rls.sql`. The first file prepares the Spring backend schema; the second adds isolated `direct_*` tables and browser policies and revokes browser access to the Spring tables.
3. Open `index.html` from a local static server (for example `python -m http.server 5500`) and browse to `http://localhost:5500`.
4. The deployed page is preconfigured through `config.js` and opens at sign-in. For a different project, edit `config.js` before publishing or leave its values empty to use the setup form. Register or use a confirmed demo email and password, then sign in.
5. Create, edit, filter, complete and delete tasks. Open browser devtools Network to see direct REST calls. Use a second account to demonstrate that row-level security hides the first account's rows. Verify row isolation through the authenticated browser sessions; the SQL Editor runs with elevated privileges and is not an end-user RLS test.

The form supports full task updates, search and status/priority filters. The browser renders user-provided values with DOM text nodes. Client validation helps the user, while PostgreSQL constraints and RLS remain the authority.

New Supabase Auth accounts require email confirmation in the current project configuration. A participant such as Jakub needs an already confirmed account to sign in; if new sign-ups must work, configure a reliable SMTP sender in Supabase Auth.

## Deploy the static demo

The workflow at `.github/workflows/deploy-supabase-pages.yml` publishes this directory to GitHub Pages after it is added to a public repository and GitHub Pages is set to **Build and deployment → GitHub Actions**. `config.js` contains the project URL and publishable key so visitors do not need to configure a project. These are browser-visible public values; never add a database password or a secret/service-role key to the source. After deployment, add the exact Pages URL (including the project path) to Supabase Auth's allowed redirect URLs. The GitHub Actions run reports the real Pages URL after deployment.

## Verify real two-user isolation

Create two disposable authenticated users in the Supabase project. Set the following variables locally; never commit them or paste passwords into the repository:

```powershell
$env:SUPABASE_URL = 'https://<project-ref>.supabase.co'
$env:SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_...'
$env:SUPABASE_TEST_USER_A_EMAIL = 'test-a@example.test'
$env:SUPABASE_TEST_USER_A_PASSWORD = '<local test password>'
$env:SUPABASE_TEST_USER_B_EMAIL = 'test-b@example.test'
$env:SUPABASE_TEST_USER_B_PASSWORD = '<local test password>'
python .\verify_rls.py
```

The script uses only the publishable key and each user's short-lived access token. It tests own-row CRUD, cross-user reads, a forged owner insert, and cross-owner update/delete attempts; it then tries to remove its unique temporary rows. The JSON report is written under `.run/`. A report is evidence only when the script has actually run against the deployed project and says `passed: true`. It does not replace checking the Pages and Spring applications in a browser.

For a reproducible live check using temporary confirmed accounts, run `tools/run-disposable-live-rls.ps1` from PowerShell after authenticating the Supabase CLI. It reads the publishable and service-role keys only into the local process, runs the live verifier and browser captures, then deletes the test users and their rows. It never writes those keys or passwords to the repository.

## What this demonstrates

- The browser calls Supabase without a custom Java backend.
- Supabase Auth returns a user JWT; PostgREST uses it to evaluate policies.
- Every task and category has an `owner_id`; RLS checks `auth.uid()` for reads and writes.
- The publishable key identifies the project. It is not a substitute for the RLS policies and it is not a secret key.
