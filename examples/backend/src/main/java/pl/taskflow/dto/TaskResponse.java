package pl.taskflow.dto;

import java.time.Instant;
import java.time.LocalDate;
import pl.taskflow.model.Task;
import pl.taskflow.model.TaskPriority;
import pl.taskflow.model.TaskStatus;

public record TaskResponse(Long id, String title, String description, TaskStatus status, TaskPriority priority,
                           LocalDate dueDate, Long categoryId, String categoryName, String categoryColor,
                           Instant createdAt, Instant updatedAt) {
    public static TaskResponse from(Task task) {
        return new TaskResponse(task.getId(), task.getTitle(), task.getDescription(), task.getStatus(), task.getPriority(),
                task.getDueDate(), task.getCategory().getId(), task.getCategory().getName(), task.getCategory().getColor(),
                task.getCreatedAt(), task.getUpdatedAt());
    }
}
