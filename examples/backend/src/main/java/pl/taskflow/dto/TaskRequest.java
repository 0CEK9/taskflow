package pl.taskflow.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.time.LocalDate;
import pl.taskflow.model.TaskPriority;
import pl.taskflow.model.TaskStatus;

public record TaskRequest(
        @NotBlank(message = "Title is required") @Size(max = 120, message = "Title must be 120 characters or fewer") String title,
        @Size(max = 1000, message = "Description must be 1,000 characters or fewer") String description,
        @NotNull(message = "Status is required") TaskStatus status,
        @NotNull(message = "Priority is required") TaskPriority priority,
        LocalDate dueDate,
        @NotNull(message = "Category is required") Long categoryId) { }
