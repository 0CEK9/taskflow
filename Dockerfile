FROM maven:3.9.12-eclipse-temurin-17 AS build
WORKDIR /workspace
COPY examples/backend ./examples/backend
COPY examples/frontend ./examples/frontend
WORKDIR /workspace/examples/backend
RUN mvn -B -DskipTests package

FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=build /workspace/examples/backend/target/taskflow-1.0.0.jar /app/taskflow.jar
ENV SPRING_PROFILES_ACTIVE=prod
EXPOSE 8080
ENTRYPOINT ["java", "-jar", "/app/taskflow.jar"]
