package pl.taskflow.repository;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import pl.taskflow.model.Task;
import pl.taskflow.model.TaskPriority;
import pl.taskflow.model.TaskStatus;

public interface TaskRepository extends JpaRepository<Task, Long> {
    @Query("select t from Task t where lower(t.owner.email) = lower(:ownerEmail) " +
            "and (:status is null or t.status = :status) " +
            "and (:priority is null or t.priority = :priority) " +
            "and (:categoryId is null or t.category.id = :categoryId) " +
            "and (:dueBefore is null or t.dueDate <= :dueBefore) " +
            "and (:q is null or lower(t.title) like lower(concat('%', :q, '%')) " +
            "or lower(coalesce(t.description, '')) like lower(concat('%', :q, '%'))) " +
            "order by case t.status when pl.taskflow.model.TaskStatus.TODO then 0 when pl.taskflow.model.TaskStatus.IN_PROGRESS then 1 else 2 end, " +
            "case when t.dueDate is null then 1 else 0 end, t.dueDate asc, t.createdAt desc")
    List<Task> search(@Param("ownerEmail") String ownerEmail, @Param("status") TaskStatus status, @Param("priority") TaskPriority priority,
                      @Param("categoryId") Long categoryId, @Param("dueBefore") LocalDate dueBefore,
                      @Param("q") String q);

    Optional<Task> findByIdAndOwnerEmailIgnoreCase(Long id, String email);
    boolean existsByIdAndOwnerEmailIgnoreCase(Long id, String email);
    void deleteByIdAndOwnerEmailIgnoreCase(Long id, String email);
}
