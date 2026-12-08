# Submission checklist

The official repository guide asks each student to submit their own repository URL, the shared unlisted YouTube presentation URL and the shared PowerPoint URL. Tughan's repository is https://github.com/73454tughan/taskflow and Cihan's copy is https://github.com/0CEK9/taskflow. The corrected video is https://www.youtube.com/watch?v=CNI4OjsNAoI; YouTube reports the expected title, Unlisted visibility and 7,615-second duration. Spot-check playback before submitting. The PowerPoint is publicly available at https://github.com/73454tughan/taskflow/blob/main/presentation.pptx; confirm this is an acceptable share URL for the instructor.

## Local deliverables

- [x] Spring Boot backend, browser UI, PostgreSQL schema and SQL examples.
- [x] Separate direct Supabase demo with registration/sign-in, category setup, create/read/update/delete, search and filters.
- [x] RLS policies and automated two-user verification completed against the live Supabase project; 17 of 17 checks passed.
- [x] Playwright captured live direct-Supabase CRUD, persistence and two-user visibility, plus Spring Boot CRUD and persistence. Temporary test accounts and data were removed.
- [x] GitHub build-and-test workflow passed on commit `527e820`; the latest clean Maven run passed 7 Spring API tests with 0 failures, 0 errors and 0 skipped.
- [x] 48-slide editable PowerPoint and PDF export; presentation verifier reports zero errors and synchronized notes.
- [x] 13,450-word narration synchronized with all 48 speaker notes.
- [x] Local Kokoro configured with two distinct English voices and resumable cached slide audio.
- [x] FFmpeg pipeline assembles slide images, narration and demo clips and measures the finished MP4 with FFprobe.
- [x] Current final video measures 126.90 minutes; FFprobe confirms H.264 video, AAC audio, 1920×1080 and the configured 125–130-minute target.
- [x] Detailed recording instructions include UI, API requests, SQL, tests, two-user RLS checks and deployment steps.
- [x] Individual no-AI practical study guide and assessment compliance audit.
- [x] Supabase schema/RLS SQL, GitHub Pages workflow, Render blueprint and deployment instructions.

## Still needs the account holders or instructor

- [ ] Obtain instructor confirmation of the proposed combined A07 scope and expected practical-recording evidence.
- [ ] If continuous manual screen recording is required, record and review the full application, API/test, RLS and deployment walkthrough. Existing demo chapters total about 35.35 minutes and include 207.2 seconds of live cloud browser footage; the remaining time uses narrated walkthroughs and captured evidence.
- [x] Create the Supabase project and apply schema.sql followed by supabase-rls.sql; catalog inspection confirmed the tables, RLS policies and grants.
- [x] Run live two-user RLS verification and preserve the sanitized local report and browser evidence under `.run/supabase-rls-verification.json` and `.run/live-cloud-evidence/`.
- [x] Publish the direct demo through GitHub Pages: https://73454tughan.github.io/taskflow/ (HTTP 200 observed 2026-12-08).
- [x] Publish the project repository from student 73454's GitHub account: https://github.com/73454tughan/taskflow.
- [x] Publish a team-reported individual contribution statement in each student's repository copy. Since the workspace began without Git history, these statements record the team's allocation and cannot be verified from earlier commits.
- [ ] Cihan reviews and confirms his contribution statement before submitting; the README change in his repository was committed from Tuan's workspace.
- [x] Deploy Spring Boot to Render with provider-stored PostgreSQL secrets: https://taskflow-demo-okrv.onrender.com/; `/actuator/health` returned HTTP 200 with `status: UP` on 2026-12-08.
- [x] Account owner confirmed live Spring sign-in and task create/read/update/delete on 2026-12-08; status persisted after signing in again and the temporary task was deleted. This Spring account is separate from Supabase Auth.
- [x] Upload the corrected MP4 as Unlisted; YouTube title and 7,615-second duration match the final local file: https://www.youtube.com/watch?v=CNI4OjsNAoI.
- [ ] Spot-check playback, audio and frames before submitting.
- [x] Public PowerPoint URL is available in the GitHub repository: https://github.com/73454tughan/taskflow/blob/main/presentation.pptx.
- [ ] Confirm the instructor accepts the GitHub PowerPoint link if a separate Drive/Slides link is expected.
- [ ] Submit each student's own repository URL, shared YouTube URL and shared PPTX URL in Platon from that student's account.
- [ ] Complete the separate Cross-Application REST API Integration assignment and each student's individual practical assessment where required.

Do not mark an external/deployment item complete until the account holder has performed it and the result has been checked.
