package pl.taskflow.service;

import java.time.LocalDate;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import pl.taskflow.dto.CategoryResponse;
import pl.taskflow.dto.TaskRequest;
import pl.taskflow.dto.TaskResponse;
import pl.taskflow.model.Category;
import pl.taskflow.model.AppUser;
import pl.taskflow.model.Task;
import pl.taskflow.model.TaskPriority;
import pl.taskflow.model.TaskStatus;
import pl.taskflow.repository.CategoryRepository;
import pl.taskflow.repository.AppUserRepository;
import pl.taskflow.repository.TaskRepository;

@Service
@Transactional
public class TaskService {
    private final TaskRepository tasks;
    private final CategoryRepository categories;
    private final AppUserRepository users;

    public TaskService(TaskRepository tasks, CategoryRepository categories, AppUserRepository users) {
        this.tasks = tasks;
        this.categories = categories;
        this.users = users;
    }

    @Transactional(readOnly = true)
    public List<TaskResponse> list(String email, TaskStatus status, TaskPriority priority, Long categoryId, LocalDate dueBefore, String query) {
        // Keep the search parameter typed as text for PostgreSQL. A null value in
        // the optional LIKE expression can be bound as bytea by the JDBC driver.
        String normalized = query == null || query.isBlank() ? "" : query.trim();
        return tasks.search(email, status, priority, categoryId, dueBefore, normalized).stream().map(TaskResponse::from).toList();
    }

    @Transactional(readOnly = true)
    public TaskResponse get(String email, Long id) { return TaskResponse.from(requireTask(email, id)); }

    public TaskResponse create(String email, TaskRequest request) {
        AppUser owner = requireUser(email);
        Category category = requireCategory(email, request.categoryId());
        Task saved = tasks.save(new Task(request.title().trim(), clean(request.description()), request.status(),
                request.priority(), request.dueDate(), category, owner));
        return TaskResponse.from(saved);
    }

    public TaskResponse update(String email, Long id, TaskRequest request) {
        Task task = requireTask(email, id);
        task.update(request.title().trim(), clean(request.description()), request.status(), request.priority(),
                request.dueDate(), requireCategory(email, request.categoryId()));
        return TaskResponse.from(task);
    }

    public void delete(String email, Long id) {
        if (!tasks.existsByIdAndOwnerEmailIgnoreCase(id, email)) throw new NotFoundException("Task " + id + " was not found");
        tasks.deleteByIdAndOwnerEmailIgnoreCase(id, email);
    }

    @Transactional(readOnly = true)
    public List<CategoryResponse> categories(String email) {
        return categories.findAllByOwnerEmailIgnoreCaseOrderByNameAsc(email).stream().map(CategoryResponse::from).toList();
    }

    private Task requireTask(String email, Long id) {
        return tasks.findByIdAndOwnerEmailIgnoreCase(id, email).orElseThrow(() -> new NotFoundException("Task " + id + " was not found"));
    }

    private Category requireCategory(String email, Long id) {
        return categories.findByIdAndOwnerEmailIgnoreCase(id, email).orElseThrow(() -> new NotFoundException("Category " + id + " was not found"));
    }

    private AppUser requireUser(String email) { return users.findByEmailIgnoreCase(email).orElseThrow(() -> new NotFoundException("Account was not found")); }

    private String clean(String value) { return value == null || value.isBlank() ? null : value.trim(); }
}
