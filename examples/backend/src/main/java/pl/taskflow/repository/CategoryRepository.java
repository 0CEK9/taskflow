package pl.taskflow.repository;

import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import pl.taskflow.model.Category;

public interface CategoryRepository extends JpaRepository<Category, Long> {
    List<Category> findAllByOwnerEmailIgnoreCaseOrderByNameAsc(String email);
    java.util.Optional<Category> findByIdAndOwnerEmailIgnoreCase(Long id, String email);
}
