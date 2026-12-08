# TaskFlow: Spring Boot REST API and Supabase comparison

TaskFlow compares a custom Java REST backend with a browser client that calls Supabase Auth and PostgREST directly. The repository contains both application paths, database scripts, an editable presentation, synchronized speaker notes, narration sources, local TTS and FFmpeg tools, and deployment instructions.

## Team and assignment scope

- Tughanbulut Kurtulush — student 73454 — allocated topic B05, Supabase REST API.
- Cihan Karayigit — student 70407 — allocated topic B08, Java application frameworks.
- Combined topic: A07, comparing architecture A (HTML/JavaScript with Supabase) and architecture B (Java REST API with SQL).

Both students are listed as project authors. This workspace began without Git history, so commit history cannot independently verify the division of work. The contribution statement below records the team's stated allocation.

### Contribution statement — Cihan Karayigit (student 70407)

Based on the team's stated division of work, Cihan contributed the TaskFlow application: the Java/Spring Boot REST path and the browser-to-Supabase path, including sign-in and authentication, task CRUD, PostgreSQL schema and RLS integration, and application/deployment integration.

### Assessment scope

Instructor confirmation of the combined scope is still needed. The individual practical assessment and the separate Cross-Application REST API Integration assignment are additional course requirements; this project alone does not establish a final course grade.

## Submission links

- **GitHub repository:** https://github.com/0CEK9/taskflow
- **YouTube recording (unlisted):** https://www.youtube.com/watch?v=CNI4OjsNAoI
- **Editable PowerPoint:** https://github.com/0CEK9/taskflow/blob/main/presentation.pptx

## Learning objectives

1. Trace an HTTP request through a browser, API, service, repository and relational database.
2. Explain REST resources, CRUD methods, JSON contracts, status codes and validation errors.
3. Compare a Spring Boot API with a direct browser-to-Supabase REST flow.
4. Explain authentication, account ownership, trust boundaries, JWTs, publishable keys and PostgreSQL row-level security.
5. Read the TaskFlow schema and explain its keys, constraints, indexes and account-scoped queries.
6. Use automated tests and observed responses to distinguish local verification from deployment evidence.

## The two application paths

| Path | Request route | Security boundary | Current evidence |
|---|---|---|---|
| Spring Boot | Browser → Java REST API → repository → H2 locally or PostgreSQL when configured | Spring authentication, validation and owner-scoped repository queries | Live Render deployment; health is UP. Account-owner-confirmed sign-in and CRUD succeeded on 2026-12-08. |
| Supabase direct | Browser → Supabase Auth/PostgREST → PostgreSQL | Auth JWT plus RLS on direct-demo tables | Public demo is preconfigured and deployed at https://73454tughan.github.io/taskflow/; live two-user RLS verification passed 17/17 checks |

The paths deliberately use different tables. Spring owns app_users, categories and tasks. The direct browser demo uses direct_categories and direct_tasks. The browser receives only a Supabase publishable key; database credentials and secret/service-role keys remain server-side.

## Run the Spring application

Requirements: Java 17 or newer. From PowerShell:

    Set-Location examples/backend
    .\mvnw.cmd spring-boot:run

Open http://localhost:8080. The dev profile uses an in-memory H2 database and synthetic sample data. Local demo sign-in:

- Email: demo@taskflow.local
- Password: taskflow-demo

These credentials are for the local demo only. A restart recreates the development data.

Run the API test suite:

    Set-Location examples/backend
    .\mvnw.cmd test

The latest clean Maven run passed: 7 tests, 0 failures, 0 errors and 0 skipped. The result file is under examples/backend/target/surefire-reports. Re-run the command after later source changes.

## Run the direct Supabase demo

The static client source is examples/supabase-demo. First create a disposable Supabase project and, in its SQL Editor, run examples/database/schema.sql followed by examples/database/supabase-rls.sql. Then serve the static page locally:

    Set-Location examples/supabase-demo
    python -m http.server 5500

Open http://localhost:5500. The demo loads the public project URL and publishable key from config.js by default; no manual project setup is needed. It supports registration, sign-in, category setup, create/read/update/delete, search and status/priority filters. New accounts still require email confirmation; SMTP is not configured for this project.

For a real automated two-user check, create two disposable accounts and set these process environment variables without committing them:

    $env:SUPABASE_URL = 'https://project-ref.supabase.co'
    $env:SUPABASE_PUBLISHABLE_KEY = 'sb_publishable_...'
    $env:SUPABASE_TEST_USER_A_EMAIL = 'test-a@example.test'
    $env:SUPABASE_TEST_USER_A_PASSWORD = 'local-test-password'
    $env:SUPABASE_TEST_USER_B_EMAIL = 'test-b@example.test'
    $env:SUPABASE_TEST_USER_B_PASSWORD = 'local-test-password'
    python .\verify_rls.py

Run that command from examples/supabase-demo to repeat the API checks. The live two-user run for this project passed 17/17 checks through authenticated Supabase requests and browser sessions. The sanitized result is in .run/supabase-rls-verification.json, with Playwright evidence in .run/live-cloud-evidence/. The separate mock-transport UI test is only a local test; it does not replace those live checks.

## Database, API and deployment

The PostgreSQL application schema is examples/database/schema.sql. RLS and the separate direct-demo tables are in examples/database/supabase-rls.sql. Both scripts have been applied to the live project `vdjptevyhfriupqxfese`; catalog checks confirmed the direct tables, policies and grants, and the live two-user runtime check passed. Read-only and owner-scoped example queries are in examples/database/queries.sql. The API contract is documented in doc/api-documentation.md.

The primary project repository is https://github.com/73454tughan/taskflow. This published Cihan copy is https://github.com/0CEK9/taskflow. The direct Supabase demo is deployed at https://73454tughan.github.io/taskflow/ and returned HTTP 200 on 2026-12-08. Its public project configuration is loaded automatically. The Spring Boot service is deployed at https://taskflow-demo-okrv.onrender.com/; `/actuator/health` returned HTTP 200 with health `UP` on 2026-12-08. Live browser runs verified CRUD and persistence in both architectures. Supabase two-user RLS checks passed 17/17. See doc/deployment.md for details.

## Presentation, narration and video

The editable deck has 48 slides. The 13,450-word narration is synchronized across doc/presentation-content.json, doc/presentation-script.md and PowerPoint speaker notes. Verify with:

    python tools/verify-presentation.py

The local Kokoro workflow uses two English voices, af_heart and am_michael, and produces cached, resumable per-slide WAVs. The FFmpeg pipeline combines each rendered slide with its own narration, inserts three demo clips, and verifies output with FFprobe.

Current local output: .run/final/taskflow-presentation.mp4 — 7,614.23 seconds, or 126.90 minutes, with H.264 video at 1920×1080 and AAC audio. This satisfies the assignment duration threshold and the project's 125–130 minute target. Its 35.35-minute demo portion combines narrated walkthroughs and captured evidence with real Playwright recordings. The cloud chapter includes 207 seconds of live Supabase and Spring browser footage. Four stale narration passages were corrected without changing slide design; only their audio segments were regenerated. See doc/compliance-audit.md and doc/submission-checklist.md for evidence boundaries.

The current YouTube chapter outline and upload description are in doc/youtube-description.md. The corrected upload is https://www.youtube.com/watch?v=CNI4OjsNAoI; YouTube reports it as Unlisted with a 7,615-second duration, matching the local 126.90-minute file. Spot-check playback before submitting.

## Repository map

- presentation.pptx and presentation.pdf — editable deck and PDF export.
- doc/presentation-script.md and doc/presentation-content.json — narration source and notes.
- doc/api-documentation.md, doc/architecture.md and doc/comparison.md — technical explanation.
- doc/demo-recording-script.md — exact UI, API, SQL, test, RLS and deployment instructions.
- doc/individual-practical-study-guide.md — individual assessment preparation.
- doc/compliance-audit.md — official requirement-to-evidence audit.
- doc/deployment.md — Supabase, GitHub Pages and Render instructions.
- examples/backend — Spring Boot application and API tests.
- examples/frontend — UI served by Spring Boot.
- examples/supabase-demo — direct browser-to-Supabase application and RLS verifier.
- examples/database — PostgreSQL schemas, seed and SQL examples.
- tools/generate-narration.py and tools/generate-demo-narration.py — local, resumable Kokoro narration.
- tools/build-demo-clips.py and tools/build-video.py — FFmpeg demo and presentation assembly.
- .github/workflows — CI and GitHub Pages deployment source.

## Official assignment references

- [Student assessment requirements](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/student-assessment-requirements.md)
- [Presentation topics](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-topics.md)
- [Repository guide](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-repository-guide.md)
- [Topic allocation](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-topic-allocation.md)
