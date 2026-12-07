# Spring Boot backend

TaskFlow uses Spring MVC for REST controllers, Bean Validation for input checks, Spring Security HTTP Basic for authentication, Spring Data JPA for persistence, and PostgreSQL in production. The development profile uses H2 and seeds a demo account.

```powershell
.\mvnw.cmd spring-boot:run
.\mvnw.cmd test
```

The backend packages the sibling `examples/frontend` files into `/static` during the Maven resource phase. In production, set `SPRING_PROFILES_ACTIVE=prod`, the `SPRING_DATASOURCE_*` variables, and `PORT` if the host requires it. Create the tables first using `examples/database/schema.sql`.
