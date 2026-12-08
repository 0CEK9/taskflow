# TaskFlow assessment compliance audit

This audit compares the workspace with the official assessment requirements, presentation topics, repository guide and topic allocation. It separates local artifacts from results requiring an external account or real recording.

Official sources: [student assessment requirements](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/student-assessment-requirements.md), [presentation topics](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-topics.md), [repository guide](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-repository-guide.md) and [topic allocation](https://github.com/jakubsitekai/vistula-claude-glm/blob/main/grading/presentation-topic-allocation.md).

## Requirement map

| Requirement | Local evidence | Status and remaining work |
|---|---|---|
| A07: compare HTML/JavaScript + Supabase with Java REST + SQL using the same task-manager use case | 48-slide deck, Java application, direct Supabase client, separate table designs, comparison notes and UI walkthrough | Both architectures are live; CRUD and persistence were verified in production. Live two-user Supabase RLS passed 17/17 checks. Instructor confirmation of combined scope/evidence remains outstanding. |
| B05: explain Supabase REST and direct JavaScript calls, with public client configuration and RLS | Direct client, default public project config, GitHub Pages workflow, schema/RLS SQL, inspection queries and live verifier | Pages is live. Two-user RLS passed 17/17 checks. New sign-ups still require email confirmation; SMTP is not configured. |
| B08: explain Java framework concepts and implement the chosen framework | Framework comparison in the deck and Spring Boot controller/service/repository implementation | Local implementation and explanation are present. |
| Show comparable task operations in both architectures | Spring browser UI and REST API; direct client supports category setup, task CRUD, search and filters | Live Playwright runs verified create, update, reload persistence and delete in both architectures. |
| Use meaningful technical narration and editable speaker notes | 13,450-word script across 48 slides; PPTX notes verification reports zero mismatches | Locally verified after updating slides 40, 43, 44 and 48. |
| Produce individual narration audio and combine it with slides | Per-slide Kokoro WAVs, two English voices, cache manifest and FFmpeg build report | Locally generated and assembled. Demo narration for the updated direct-client scene was regenerated and the final clip and MP4 were rebuilt and measured. |
| Meet duration threshold and target | Current MP4 measures 126.90 minutes; configured target is 125–130 minutes | Verified by FFprobe after rebuilding the four corrected slide clips. |
| Include practical demonstrations of UI, API, SQL, tests, RLS and deployment | Three demo slots totalling about 35.35 minutes, detailed recording script, captured local evidence, live Supabase/Spring Playwright recordings | The cloud chapter contains 207.2 seconds of live browser footage. Other demo time is narrated walkthrough footage from captured screens and test evidence; continuous manual recording of all 35 minutes remains pending if required. |
| Deploy architecture A and B and show real outcomes | GitHub Pages, Render, Supabase SQL, production profile, health and live browser evidence | Pages and its default project config return HTTP 200. Spring health returns HTTP 200 with `UP`; live Spring CRUD/persistence passed. Live Supabase two-user RLS passed 17/17. The current video includes the refreshed live cloud chapter. |
| Include README, source, reproducible instructions and real evidence | Root README, backend/frontend/SQL, deployment and recording docs, local reports, sanitized screenshots and live recordings | Source and evidence are present. Remaining publication tasks: Cihan's repository copy, both individual contribution statements, confirming YouTube visibility/playback and confirming the PPTX link format is accepted. |
| Submit individually | Checklist and submission slots are in doc/submission-checklist.md | A new YouTube URL is needed after uploading the corrected MP4. The public PPTX is `https://github.com/73454tughan/taskflow/blob/main/presentation.pptx`. Each student must submit these plus their own repository URL from their own Platon account. |
| Individual practical assessment without AI | Study guide with architecture, API, SQL, RLS and practice exercises | Preparation material is provided. Each student must demonstrate their own understanding without AI during the assessment. |
| Separate course assignment for higher lecture grades | Official assessment requirements | The official requirements make the separate Cross-Application REST API Integration assignment mandatory for final lecture grades 4.0?5.0, with each student independently deploying another application. The individual practical assessment without AI is required for grades above 3.5. This project does not replace those requirements or guarantee a grade of 5. |

## Verified local results and limits

- Presentation verifier: 48 slides, 13,450 narration words, JSON/Markdown/PowerPoint notes synchronized, zero errors.
- GitHub build-and-test workflow passed on commit 527e820; the latest clean Maven run passed 7 tests with 0 failures, 0 errors and 0 skipped.
- Live Supabase RLS: 17/17 checks passed with two disposable users; cleanup completed. The sanitized report and browser captures remain in local .run/ artifacts.
- Live browser checks verified create, update, reload persistence and delete in the deployed direct Supabase and Spring Boot applications. Temporary test accounts and data were removed.
- Spring health endpoint returned HTTP 200 with UP.
- Video: FFprobe reports 7,614.23 seconds (126.90 minutes), 1920x1080 H.264 video and AAC audio. The cloud chapter and four stale speaker-note segments were refreshed; the final video remains within the 125-130-minute target.
- The prior YouTube URL resolves, but it points to the earlier narration and must be replaced with a fresh upload. Public metadata cannot confirm Unlisted visibility or full playback.
- Direct Supabase sign-in works for confirmed users. New registrations require email confirmation; SMTP is not configured.

## Account-holder actions

1. Upload the corrected local MP4, set visibility to Unlisted, and check playback/audio. Replace the old YouTube URL with the new one.
2. Confirm the instructor accepts the public GitHub PowerPoint link, or create a Drive/Slides link if specifically required.
3. Add accurate contribution statements and publish a complete repository copy from Cihan's account.
4. Each student submits their own repository URL plus the shared video and PowerPoint links from their own Platon account.
5. Confirm the combined A07 evidence scope with the instructor if required; complete the separate REST API assignment and individual practical assessment for the applicable grade ranges.
