# TaskFlow architecture

## Java backend path

```mermaid
flowchart LR
  Browser[Browser UI] -->|HTTPS + Basic Auth + JSON| Security[Spring Security]
  Security --> Controller[TaskController]
  Controller --> Service[TaskService]
  Service --> Repo[Spring Data JPA]
  Repo -->|JDBC| PG[(PostgreSQL / Supabase)]
  Controller -->|validation + errors| Browser
```

The browser sends a JSON request to a versioned REST endpoint. Spring Security authenticates the account. The controller validates the request and delegates the use case to a service. The service scopes every task and category query to the authenticated email, then uses a JPA repository to read or write PostgreSQL. The database enforces foreign keys and enum checks.

The public demo registration endpoint creates an account and four starter categories. Passwords are stored as BCrypt hashes. The browser keeps the Basic Authorization header in page memory only; refresh requires signing in again. Production data isolation is enforced by the owner filter in the service and repository queries. The demo schema also uses a composite category/owner foreign key.

## Direct Supabase path

```mermaid
flowchart LR
  Browser[Browser demo] -->|publishable key + email/password| Auth[Supabase Auth]
  Auth -->|user JWT| Browser
  Browser -->|HTTPS + JWT + JSON| REST[Generated PostgREST API]
  REST --> Grants[Postgres grants]
  Grants --> RLS[Row-level security policies]
  RLS --> PG[(PostgreSQL)]
```

The client uses Supabase Auth to sign a user in, then calls the generated REST API with the publishable key and the user's JWT. PostgREST executes as the appropriate database role. Grants decide which operations are available, and RLS checks that a row's `owner_id` matches `auth.uid()`. The demo stores direct-access rows in separate `direct_*` tables so it can share the same Supabase project as the Spring Boot tables without schema collisions.

## Database relationship

```mermaid
erDiagram
  APP_USERS ||--o{ CATEGORIES : owns
  APP_USERS ||--o{ TASKS : owns
  CATEGORIES ||--o{ TASKS : groups
  APP_USERS { bigint id PK string email UK string password_hash }
  CATEGORIES { bigint id PK string name string color bigint owner_id FK }
  TASKS { bigint id PK string title string status string priority date due_date bigint category_id FK bigint owner_id FK }
```

For the Spring path, each task has one category and one owner. A category belongs to one owner and groups zero or more tasks. The `direct_*` Supabase tables use UUID keys and Supabase Auth users, but preserve the same ownership relationship.

## Deployment shape

The Render web service runs the Spring Boot jar and connects over TLS to Supabase PostgreSQL. Static frontend files are packaged into the jar. Supabase supplies the managed PostgreSQL database; the Java process remains a separate application service. Database credentials live only in service environment variables. The health endpoint is `/actuator/health`.
