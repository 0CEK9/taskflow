# TaskFlow assessment compliance audit

This audit compares the workspace with the official assessment requirements, presentation topics, repository guide and topic allocation. It separates local artifacts from results requiring an external account or real recording.

Official sources: [student assessment requirements](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/student-assessment-requirements.md), [presentation topics](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-topics.md), [repository guide](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-repository-guide.md) and [topic allocation](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-topic-allocation.md).

## Requirement map

| Requirement | Local evidence | Status and remaining work |
|---|---|---|
| A07: compare HTML/JavaScript + Supabase with Java REST + SQL using the same task-manager use case | 48-slide deck, Java application, direct Supabase client, separate table designs, comparison notes and UI walkthrough | Supabase direct demo and Spring service are live. Spring sign-in and CRUD were confirmed in the live UI. Instructor confirmation and two-user Supabase RLS verification remain outstanding. |
| B05: explain Supabase REST and direct JavaScript calls, with public client configuration and RLS | Direct client, GitHub Pages workflow, schema/RLS SQL, inspection queries, two-user verifier and demo instructions | Pages is live; SQL is applied and one account signed in. Two-user RLS behavior has not been verified. |
| B08: explain Java framework concepts and implement the chosen framework | Framework comparison in the deck and Spring Boot controller/service/repository implementation | Local implementation and explanation are present. |
| Show comparable task operations in both architectures | Spring browser UI and REST API; direct client supports category setup, task CRUD, search and filters | Spring was exercised locally. The direct client was UI-tested with mocked HTTP transport; real Supabase CRUD remains pending. |
| Use meaningful technical narration and editable speaker notes | 13,635-word script across 48 slides; PPTX notes verification reports zero mismatches | Locally verified. Run tools/verify-presentation.py again before publishing the latest PPTX. |
| Produce individual narration audio and combine it with slides | Per-slide Kokoro WAVs, two English voices, cache manifest and FFmpeg build report | Locally generated and assembled. Demo narration for the updated direct-client scene was regenerated and the final clip and MP4 were rebuilt and measured. |
| Meet duration threshold and target | Current MP4 measures 128.01 minutes; configured target is 125–130 minutes | Verified for the current output after rebuilding the changed demo narration and clip. |
| Include practical demonstrations of UI, API, SQL, tests, RLS and deployment | Three demo slots totalling about 35.35 minutes, exact script, captured local evidence and one Playwright UI recording | About 35.35 minutes are present as narrated demo chapters, but most use captured evidence rather than continuous screen recordings. Only local Playwright behavior is live footage. Live Render health and CRUD are now verified, but the current video does not show them. Live two-user RLS remains unverified. Replace only the cloud deployment section if new footage is added. |
| Deploy architecture A and B and show real outcomes | GitHub Pages and Render deployments, Supabase SQL, production profile and live smoke test | Pages is live at `https://73454tughan.github.io/taskflow/`. Spring is live at `https://taskflow-demo-okrv.onrender.com/`; health returned `UP` and the account owner confirmed sign-in and CRUD. The current video has not yet been updated with live cloud footage. Two-user RLS is still unverified. |
| Include README, source, reproducible instructions and real evidence | Root README, backend/frontend/SQL, deployment and recording docs, screenshots and test reports | Local source and instructions are present. Individual contributions, each student's published repository copy, shared YouTube link and PPTX share URL still need real account-holder actions. |
| Submit individually | Checklist and submission slots are in doc/submission-checklist.md | Each student must publish a complete copy and submit the actual repository, YouTube and PPTX URLs from their own Platon account. |
| Individual practical assessment without AI | Study guide with architecture, API, SQL, RLS and practice exercises | Preparation material is provided. Each student must demonstrate their own understanding without AI during the assessment. |
| Separate course assignment for higher lecture grades | Official assessment requirements | The official requirements make the separate Cross-Application REST API Integration assignment mandatory for final lecture grades 4.0?5.0, with each student independently deploying another application. The individual practical assessment without AI is required for grades above 3.5. This project does not replace those requirements or guarantee a grade of 5. |

## Verified local results and limits

- Presentation consistency: 48 slides, 13,635 words, synchronized JSON, Markdown and PowerPoint notes (re-verified this turn; run once more only if the deck or script changes before submission).
- Backend automated tests: the latest clean Maven run passed 7 tests, with 0 failures, 0 errors and 0 skipped.
- Supabase browser UI mock test: exercises connect, sign-in, create, filter, edit, delete, XSS-safe text and a request error. It mocks the HTTP transport and is not an Auth, RLS, cloud or deployment test.
- Live Spring check: the account owner reported sign-in, task creation, status update persisted after a fresh sign-in, and task deletion on 2026-12-08. The page showed “Connected to TaskFlow API.” No screen recording or independent request report was saved.
- RLS verifier: checks two accounts, own-row operations, cross-account reads, forged-owner insert and cross-owner update/delete when configured. It has not been executed against a project.
- Video: the latest build report measures 7,680.69 seconds (128.01 minutes); the refreshed output was rechecked after rebuilding the changed demo clip.

## Account-holder actions

1. Ask the instructor to confirm the proposed combined topic and evidence scope.
2. Create a second confirmed Supabase test user and run the live RLS verifier; save its actual report.
3. Record a real cloud demonstration of the Render health endpoint and the signed-in CRUD flow. Add a Supabase two-user recording only after that check passes.
4. Update only the affected cloud video section, review the final MP4, and upload it as unlisted.
5. Add accurate individual contribution statements, publish the second student's repository copy, obtain the real PPTX sharing URL, and submit actual links on Platon.
