package pl.taskflow;

import static org.hamcrest.Matchers.containsString;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.LocalDate;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import pl.taskflow.model.Category;
import pl.taskflow.model.AppUser;
import pl.taskflow.repository.CategoryRepository;
import pl.taskflow.repository.AppUserRepository;
import pl.taskflow.repository.TaskRepository;
import org.springframework.security.crypto.password.PasswordEncoder;

@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class TaskFlowApiTest {
    @Autowired MockMvc mvc;
    @Autowired ObjectMapper objectMapper;
    @Autowired CategoryRepository categories;
    @Autowired AppUserRepository users;
    @Autowired TaskRepository tasks;
    @Autowired PasswordEncoder passwordEncoder;

    private Long categoryId;

    @BeforeEach
    void setUp() {
        tasks.deleteAll();
        categories.deleteAll();
        users.deleteAll();
        var owner = users.save(new AppUser("test@example.com", passwordEncoder.encode("test-password-123")));
        categoryId = categories.save(new Category("Study", "#9966e8", owner)).getId();
    }

    @Test
    void apiRequiresAuthentication() throws Exception {
        mvc.perform(get("/api/v1/tasks"))
                .andExpect(status().isUnauthorized())
                .andExpect(header().doesNotExist("WWW-Authenticate"));
    }

    @Test
    @WithMockUser(username = "test@example.com")
    void createsListsFiltersUpdatesAndDeletesTask() throws Exception {
        String body = objectMapper.writeValueAsString(Map.of(
                "title", "Review API contracts", "description", "Check status codes",
                "status", "TODO", "priority", "HIGH", "dueDate", LocalDate.now().plusDays(1).toString(), "categoryId", categoryId));

        String response = mvc.perform(post("/api/v1/tasks").contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.title").value("Review API contracts"))
                .andExpect(jsonPath("$.categoryName").value("Study"))
                .andReturn().getResponse().getContentAsString();
        long id = objectMapper.readTree(response).get("id").asLong();

        mvc.perform(get("/api/v1/tasks").param("priority", "HIGH").param("categoryId", categoryId.toString()))
                .andExpect(status().isOk()).andExpect(jsonPath("$[0].id").value(id));

        String updated = objectMapper.writeValueAsString(Map.of(
                "title", "Review API contracts", "description", "Complete the review",
                "status", "DONE", "priority", "HIGH", "dueDate", LocalDate.now().plusDays(1).toString(), "categoryId", categoryId));
        mvc.perform(put("/api/v1/tasks/{id}", id).contentType(MediaType.APPLICATION_JSON).content(updated))
                .andExpect(status().isOk()).andExpect(jsonPath("$.status").value("DONE"));

        mvc.perform(delete("/api/v1/tasks/{id}", id)).andExpect(status().isNoContent());
        mvc.perform(get("/api/v1/tasks/{id}", id)).andExpect(status().isNotFound());
    }

    @Test
    @WithMockUser(username = "test@example.com")
    void rejectsBlankTitleWithFieldLevelError() throws Exception {
        String body = objectMapper.writeValueAsString(Map.of(
                "title", "  ", "status", "TODO", "priority", "LOW", "categoryId", categoryId));

        mvc.perform(post("/api/v1/tasks").contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.fieldErrors.title", containsString("required")));
    }

    @Test
    @WithMockUser(username = "test@example.com")
    void returnsNotFoundForUnknownTask() throws Exception {
        mvc.perform(get("/api/v1/tasks/99999"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.message", containsString("was not found")));
    }

    @Test
    void registrationCreatesAccountAndPrivateStarterCategories() throws Exception {
        String body = objectMapper.writeValueAsString(Map.of("email", "new@example.com", "password", "a-long-password-123"));
        mvc.perform(post("/api/v1/auth/register").contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.email").value("new@example.com"));
        org.junit.jupiter.api.Assertions.assertEquals(4, categories.findAllByOwnerEmailIgnoreCaseOrderByNameAsc("new@example.com").size());
    }

    @Test
    void rejectsDuplicateAccountAndShortPassword() throws Exception {
        String duplicate = objectMapper.writeValueAsString(Map.of("email", "test@example.com", "password", "a-long-password-123"));
        mvc.perform(post("/api/v1/auth/register").contentType(MediaType.APPLICATION_JSON).content(duplicate))
                .andExpect(status().isConflict());

        String shortPassword = objectMapper.writeValueAsString(Map.of("email", "another@example.com", "password", "short"));
        mvc.perform(post("/api/v1/auth/register").contentType(MediaType.APPLICATION_JSON).content(shortPassword))
                .andExpect(status().isBadRequest()).andExpect(jsonPath("$.fieldErrors.password").exists());
    }

    @Test
    void anotherAccountCannotReadTaskByGuessingItsId() throws Exception {
        String body = objectMapper.writeValueAsString(Map.of("title", "Private task", "status", "TODO", "priority", "LOW", "categoryId", categoryId));
        String response = mvc.perform(post("/api/v1/tasks").with(user("test@example.com"))
                        .contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isCreated()).andReturn().getResponse().getContentAsString();
        long id = objectMapper.readTree(response).get("id").asLong();
        mvc.perform(get("/api/v1/tasks/{id}", id).with(user("other@example.com")))
                .andExpect(status().isNotFound());
    }
}
