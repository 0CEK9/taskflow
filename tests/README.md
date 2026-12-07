# Automated tests

The Spring Boot API suite is in the Maven-standard test source tree:

`examples/backend/src/test/java/pl/taskflow/TaskFlowApiTest.java`

Run it from `examples/backend`:

```powershell
cd examples/backend
.\mvnw.cmd test
```

The suite covers authentication, CRUD and filtering, validation, account registration, and owner isolation. Production database and live Supabase policy tests still need a configured PostgreSQL/Supabase environment.
