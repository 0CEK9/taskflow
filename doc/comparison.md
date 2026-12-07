# Custom Spring backend and Supabase BaaS

## What this project compares

Both implementations save tasks and categories in PostgreSQL. In the Spring path, application code receives the request, checks the account, validates data and executes repository operations. In the BaaS path, the browser authenticates through Supabase Auth and calls the generated PostgREST API; grants and RLS policies enforce access in PostgreSQL.

| Concern | Spring Boot REST API | Supabase direct REST |
|---|---|---|
| Request path | Browser → Spring Security → controller → service → JPA → PostgreSQL | Browser → Supabase Auth/JWT → PostgREST → grants/RLS → PostgreSQL |
| Validation | Bean Validation DTO constraints and service checks | PostgreSQL types, constraints and RLS `WITH CHECK`; client may add earlier feedback |
| Authorization | Account identity is attached by HTTP Basic; application queries include owner email | JWT claims are checked by `auth.uid()` in database policies |
| Business logic | Java service layer; easy to centralize richer workflows | Client and database policies; advanced workflows can use Edge Functions or a separate backend |
| Operations | Team manages runtime, updates, logs, scaling and API behavior | Provider manages Auth and generated API infrastructure; team still owns schema, policies, keys and usage controls |
| Database access | JPA abstracts common persistence operations; SQL remains available | PostgREST maps database schema and filters into a REST API |
| Main trade-off | More control and an explicit application boundary; more code and operations to maintain | Faster start and less custom server code; authorization rules must be designed and tested in RLS |

## Java framework comparison

| Framework | Architecture and developer model | Good fit | Watch for |
|---|---|---|---|
| Spring Boot | Opinionated Spring application, starters, auto-configuration and embedded server | Broad libraries, familiar MVC/data/security stack, production integrations | More conventions and framework surface area to learn |
| Quarkus | Container and Kubernetes-oriented stack with dev mode and native-image options | Cloud/container applications and teams valuing fast reload or native builds | Extension and version alignment matter; native builds add toolchain complexity |
| Micronaut | Compile-time dependency injection and AOP; supports Java, Kotlin and Groovy | Services that value compile-time processing and cloud-oriented libraries | Smaller ecosystem than Spring in some areas; annotation processing is part of the build model |
| Javalin | Lightweight Java/Kotlin HTTP framework built on embedded Jetty, with handlers and plugins | Small APIs where the team wants explicit routes and minimal framework machinery | The team selects and wires more surrounding pieces itself |

This project uses Spring Boot because the assignment specifically requires Spring Boot, and its controller/service/repository layers make the request path easy to teach. No head-to-head performance benchmark is claimed: these framework descriptions explain different design choices, not a measured ranking.

## Security lessons from the comparison

- A publishable Supabase key is expected to appear in public client code; it identifies the project but does not replace user authentication or RLS.
- A Supabase secret or `service_role` key bypasses RLS and must stay on a trusted server.
- RLS applies only after database grants allow the operation. Policies should name the `authenticated` role and constrain `SELECT`, `INSERT`, `UPDATE` and `DELETE`.
- The Spring sample uses BCrypt password hashes and scopes every service query to the authenticated account. For a real product, use HTTPS, a managed identity provider or a hardened session/token design, throttling and account recovery.
- The demo uses a single process-level HTTP Basic account model, not an enterprise identity service. User-scoped records and HTTPS make it suitable as an assignment demo; additional abuse controls are needed before broad public use.

## Sources

- Spring Boot reference and system requirements: https://docs.spring.io/spring-boot/3.5/system-requirements.html
- Spring Boot overview: https://spring.io/projects/spring-boot
- Quarkus getting started: https://quarkus.io/guides/getting-started/
- Micronaut Core Guide: https://docs.micronaut.io/latest/guide/
- Javalin documentation: https://javalin.io/documentation
- Supabase REST API: https://supabase.com/docs/guides/api
- Supabase Row Level Security: https://supabase.com/docs/guides/database/postgres/row-level-security
- Supabase API keys: https://supabase.com/docs/guides/getting-started/api-keys
