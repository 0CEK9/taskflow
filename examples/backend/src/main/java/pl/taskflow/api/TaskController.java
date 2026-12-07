package pl.taskflow.api;

import jakarta.validation.Valid;
import java.time.LocalDate;
import java.util.List;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import java.security.Principal;
import pl.taskflow.dto.CategoryResponse;
import pl.taskflow.dto.TaskRequest;
import pl.taskflow.dto.TaskResponse;
import pl.taskflow.model.TaskPriority;
import pl.taskflow.model.TaskStatus;
import pl.taskflow.service.TaskService;

@RestController
@RequestMapping("/api/v1")
public class TaskController {
    private final TaskService service;

    public TaskController(TaskService service) { this.service = service; }

    @GetMapping("/tasks")
    public List<TaskResponse> list(Principal principal, @RequestParam(required = false) TaskStatus status,
                                   @RequestParam(required = false) TaskPriority priority,
                                   @RequestParam(required = false) Long categoryId,
                                   @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate dueBefore,
                                   @RequestParam(required = false) String q) {
        return service.list(principal.getName(), status, priority, categoryId, dueBefore, q);
    }

    @GetMapping("/tasks/{id}")
    public TaskResponse get(Principal principal, @PathVariable Long id) { return service.get(principal.getName(), id); }

    @PostMapping("/tasks")
    @ResponseStatus(HttpStatus.CREATED)
    public TaskResponse create(Principal principal, @Valid @RequestBody TaskRequest request) { return service.create(principal.getName(), request); }

    @PutMapping("/tasks/{id}")
    public TaskResponse update(Principal principal, @PathVariable Long id, @Valid @RequestBody TaskRequest request) { return service.update(principal.getName(), id, request); }

    @DeleteMapping("/tasks/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void delete(Principal principal, @PathVariable Long id) { service.delete(principal.getName(), id); }

    @GetMapping("/categories")
    public List<CategoryResponse> categories(Principal principal) { return service.categories(principal.getName()); }
}
