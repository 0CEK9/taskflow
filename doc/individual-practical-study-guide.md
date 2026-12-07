# TaskFlow individual practical assessment study guide

Use this guide to prepare to explain and modify the project without AI. The official practical assessment is individual. Be ready to describe a request, read the relevant class or SQL, predict a response, and make a small safe change.

## Architecture in one minute

The Spring path is:

    Browser UI → Spring Security → REST controller → service → JPA repository → H2 locally / PostgreSQL in production

The direct Supabase path is:

    Browser UI → Supabase Auth → PostgREST → PostgreSQL direct_* tables → RLS policy using auth.uid()

In the Spring path, the backend chooses the authenticated owner and scopes each query. In the direct path, the signed-in user's JWT reaches PostgREST and PostgreSQL policies filter or reject each operation. A publishable key identifies a Supabase project; it is not authorization by itself. A database password or service-role key must never be embedded in the browser.

The two paths deliberately use different tables: app_users, categories and tasks for Spring; direct_categories and direct_tasks for the browser demo.

## Where to look

- API routes and JSON contract: doc/api-documentation.md.
- Framework and architecture explanation: doc/architecture.md and doc/comparison.md.
- Controllers, services, repositories and tests: examples/backend/src/main/java and examples/backend/src/test/java.
- Main browser app: examples/frontend.
- Direct Supabase app and verifier: examples/supabase-demo.
- PostgreSQL schema, RLS and example queries: examples/database.
- Deployment environment: render.yaml, Dockerfile and doc/deployment.md.
- Presentation notes: doc/presentation-script.md.

## Request path and API details

Base path: /api/v1. Registration is public; task and category routes require this local demo's HTTP Basic authentication. A real public deployment must use HTTPS. The browser does not choose the owner ID for the Spring task request.

| Method | Path | Purpose | Normal result |
|---|---|---|---|
| GET | /tasks | List tasks, optionally filtered | 200 |
| GET | /tasks/{id} | Read one task owned by this user | 200 |
| POST | /tasks | Create a task | 201 |
| PUT | /tasks/{id} | Replace editable fields | 200 |
| DELETE | /tasks/{id} | Delete an owned task | 204 |
| GET | /categories | List this user's categories | 200 |

Know the error behavior: invalid input returns 400, unauthenticated access returns 401, missing or other-owner IDs return 404, and duplicate registration returns 409. A task title is required and limited to 120 characters. Description is optional and limited to 1,000 characters. Status, priority and category are validated by the server, not only by the browser.

A PUT sends all editable fields. A status change must read or carry the current values so it does not accidentally clear other fields. Explain the difference between updating a task to DONE and deleting the task.

## Database concepts to explain

The Spring schema connects each category and task to an owner. The task/category relationship also preserves ownership, so a task cannot point at a category belonging to a different account. Check constraints restrict status and priority to supported values. Indexes help common owner/date or foreign-key queries.

The direct schema gives owner_id a default based on auth.uid(), but that default is not the security boundary. RLS is. For each direct table, explain:

- SELECT and DELETE policies use USING to limit visible or removable existing rows.
- INSERT uses WITH CHECK to require the inserted owner_id to match auth.uid().
- UPDATE uses USING for the old row and WITH CHECK for the replacement row.
- The composite category/owner relationship prevents cross-owner category references.
- The authenticated role receives only the table privileges the direct client needs; anonymous browser access is revoked.

The SQL Editor runs with elevated privileges. A policy catalog query can inspect configuration, but users A and B must exercise the API to demonstrate row isolation.

## Useful local commands

Run the app from examples/backend:

    .\mvnw.cmd spring-boot:run

Run the tests:

    .\mvnw.cmd test

Start the direct demo's static page from examples/supabase-demo:

    python -m http.server 5500

Run the browser UI mock-transport check from the repository root:

    python tools/test-supabase-demo.py

The UI test is local and mocked. It does not prove real sign-in, RLS or cloud deployment.

## Practice without AI

Try these exercises in a disposable local workspace. Explain the expected outcome before running each command.

1. Find the POST /tasks controller method. Trace how the authenticated account reaches the service and how the response becomes 201.
2. Send a task request with a blank title. Identify whether the rejection occurs in browser validation, API validation, or both. Explain the 400 response body.
3. Request an item ID owned by a different test account. Explain why the API returns 404 rather than exposing the record.
4. Add a list filter or adjust one validation limit. Update or add a test, run the suite, and explain what the test proves and does not prove.
5. Read the SQL for task/category ownership. Explain why a single foreign key to category_id is weaker than a composite category_id + owner_id relationship.
6. In a disposable Supabase project, sign in as users A and B. Create one task per user and verify each sees its own row but cannot see the other's. Then inspect the policy catalog and distinguish that inspection from the authenticated-user test.
7. Explain what belongs in Render secret configuration, which values may be entered in the direct browser demo, and why HTTPS is required.
8. Compare a failure from the Java API with a Supabase/PostgREST error. State what response or log you would inspect first.

## Short oral rehearsal

For each architecture, answer in your own words:

- Who authenticates the request and identifies the current user?
- Where is the owner identity assigned or checked?
- Which layer validates the task fields?
- What does the browser know that must remain secret?
- How would you demonstrate another user's task is hidden?
- Which evidence is local, and which result requires a real external service?
- What would fail if the PostgreSQL schema were missing at deployment?

The best preparation is to make a small change, predict the effect, run the relevant local check, and explain the result without reading generated narration.
