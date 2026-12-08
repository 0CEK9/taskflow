# YouTube upload description and chapters

The earlier upload at https://www.youtube.com/watch?v=9mxh8zu5NK0 has been superseded. Four stale narration passages were corrected and the final MP4 was rebuilt. Upload the current `.run/final/taskflow-presentation.mp4` with the title below, set visibility to Unlisted, and replace the old URL with the new one after checking playback.

## Suggested title

TaskFlow: Java REST API and Supabase Architecture Comparison | A07, B05, B08

## Description

TaskFlow compares two implementations of the same task-management use case: a Spring Boot REST API backed by a relational schema, and a browser client that calls Supabase Auth and PostgREST directly with PostgreSQL row-level security.

The presentation covers HTTP and REST, the Java framework landscape, Spring Boot layers, Supabase services, schema design and ownership constraints, authentication and authorization boundaries, test evidence, deployment configuration and limitations.

The practical demonstration sections total about 35 minutes and combine narrated walkthroughs with real browser recordings. The cloud chapter includes live recordings of the deployed direct Supabase and Spring Boot applications. Two-user RLS verification against Supabase passed 17 of 17 checks, including cross-account read isolation and blocked cross-owner writes. CRUD and persistence were verified in both architectures, and the Spring health endpoint returned HTTP 200 with status UP. Temporary test accounts and data were removed after verification.

The direct Supabase page loads its public project configuration automatically. Email confirmation is enabled, but SMTP is not configured; new sign-ups therefore need manual confirmation before they can sign in. Existing confirmed accounts can sign in normally.

Authors: Tughanbulut Kurtulush (73454) and Cihan Karayigit (70407).
Allocated topics: B05, Supabase REST API; B08, Java application frameworks. Combined topic: A07, architecture comparison.
Individual contribution statements should be added by each student based on actual work.

Repository: https://github.com/73454tughan/taskflow
Direct Supabase demo: https://73454tughan.github.io/taskflow/
Spring Boot application: https://taskflow-demo-okrv.onrender.com/
Final YouTube URL: add after uploading the corrected MP4. Do not submit the superseded upload URL above.

The editable PowerPoint and source files are in the repository. Add the instructor-approved PowerPoint sharing URL separately when submitting.

## Chapter timestamps

Generated from the current FFmpeg build report. Refresh after rebuilding the video.

00:00 Introduction and learning objectives
04:22 HTTP requests, REST and TaskFlow
12:38 Java framework landscape
22:52 Spring Boot architecture
33:13 Supabase and backend-as-a-service
43:14 Comparing two backend paths
45:31 Relational model and ownership constraints
57:09 TaskFlow UI walkthrough
01:12:30 Local interface and API flow
01:23:45 Direct Supabase and row-level security
01:26:23 REST API, SQL and automated tests
01:36:23 Test evidence and validation
01:45:26 Production deployment path
01:51:12 Live Supabase RLS and deployment verification
02:01:12 Architecture comparison and tradeoffs
02:03:32 Lessons learned
02:05:32 Sources and questions
