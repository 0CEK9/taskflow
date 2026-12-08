# Submission checklist

The official repository guide asks each student to submit an individual repository URL, the shared unlisted YouTube presentation URL and the shared PowerPoint URL. The account holder supplied the video URL https://www.youtube.com/watch?v=9mxh8zu5NK0; its title metadata matches the prepared title. Confirm the video is Unlisted and plays fully before submission. The PowerPoint sharing URL is still needed.

## Local deliverables

- [x] Spring Boot backend, browser UI, PostgreSQL schema and SQL examples.
- [x] Separate direct Supabase demo with registration/sign-in, category setup, create/read/update/delete, search and filters.
- [x] RLS policies and automated two-user verification completed against the live Supabase project; 17 of 17 checks passed.
- [x] Playwright captured live direct-Supabase CRUD, persistence and two-user visibility, plus Spring Boot CRUD and persistence. Temporary test accounts and data were removed.
- [x] Latest clean Maven run passed 7 Spring API tests with 0 failures, 0 errors and 0 skipped; rerun before final publication.
- [x] 48-slide editable PowerPoint and PDF export.
- [x] 13,635-word narration synchronized with all 48 speaker notes; verify again before publishing.
- [x] Local Kokoro configured with two distinct English voices and resumable cached slide audio.
- [x] FFmpeg pipeline assembles slide images, narration and demo clips and measures the finished MP4 with FFprobe.
- [x] Current video output measures 128.01 minutes, within the configured 125–130-minute target. Rebuild and recheck after final media updates.
- [x] Detailed recording instructions include UI, API requests, SQL, tests, two-user RLS checks and deployment steps.
- [x] Individual no-AI practical study guide and assessment compliance audit.
- [x] Supabase schema/RLS SQL, GitHub Pages workflow, Render blueprint and deployment instructions.

## Still needs the account holders or instructor

- [ ] Obtain instructor confirmation of the proposed combined A07 scope and expected practical-recording evidence.
- [ ] If continuous manual screen recording is required, record and review the real application, API/test, RLS and deployment steps. Existing demo chapters total about 35.35 minutes, but most are narrated walkthroughs from captured evidence; only a short local UI segment is real Playwright footage.
- [x] Create the Supabase project and apply schema.sql followed by supabase-rls.sql; catalog inspection confirmed the tables, RLS policies and grants.
- [x] Run live two-user RLS verification and preserve the sanitized local report and browser evidence under `.run/supabase-rls-verification.json` and `.run/live-cloud-evidence/`.
- [x] Publish the direct demo through GitHub Pages: https://73454tughan.github.io/taskflow/ (HTTP 200 observed 2026-12-07).
- [x] Publish the project repository from student 73454's GitHub account: https://github.com/73454tughan/taskflow.
- [ ] Add and review an accurate individual contribution statement in the published repository before submission.
- [ ] Publish a complete repository copy from student 70407's GitHub account and add an accurate individual contribution statement.
- [x] Deploy Spring Boot to Render with provider-stored PostgreSQL secrets: https://taskflow-demo-okrv.onrender.com/; `/actuator/health` returned HTTP 200 with `status: UP` on 2026-12-07.
- [x] Account owner confirmed live Spring sign-in and task create/read/update/delete on 2026-12-08; status persisted after signing in again and the temporary task was deleted. This Spring account is separate from Supabase Auth.
- [ ] Confirm the supplied YouTube upload is Unlisted, review full playback and check audio/frames. Link: https://www.youtube.com/watch?v=9mxh8zu5NK0.
- [ ] Publish/share the editable PPTX at the instructor-approved location and record the real share URL.
- [ ] Submit each student's own repository URL, shared YouTube URL and shared PPTX URL in Platon from that student's account.
- [ ] Complete the separate Cross-Application REST API Integration assignment and each student's individual practical assessment where required.

Do not mark an external/deployment item complete until the account holder has performed it and the result has been checked.
