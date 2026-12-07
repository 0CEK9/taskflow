package pl.taskflow.config;

import java.time.LocalDate;
import java.util.List;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import pl.taskflow.model.AppUser;
import pl.taskflow.model.Category;
import pl.taskflow.model.Task;
import pl.taskflow.model.TaskPriority;
import pl.taskflow.model.TaskStatus;
import pl.taskflow.repository.CategoryRepository;
import pl.taskflow.repository.AppUserRepository;
import pl.taskflow.repository.TaskRepository;

@Configuration
@Profile("dev")
public class DemoData {
    @Bean
    CommandLineRunner seedDemoData(CategoryRepository categories, TaskRepository tasks,
                                   AppUserRepository users, PasswordEncoder passwordEncoder,
                                   @Value("${TASKFLOW_DEMO_EMAIL:demo@taskflow.local}") String demoEmail,
                                   @Value("${TASKFLOW_DEMO_PASSWORD:taskflow-demo}") String demoPassword) {
        return args -> {
            var owner = users.findByEmailIgnoreCase(demoEmail).orElseGet(() -> users.save(
                    new AppUser(demoEmail, passwordEncoder.encode(demoPassword))));
            var all = categories.findAllByOwnerEmailIgnoreCaseOrderByNameAsc(owner.getEmail());
            if (all.isEmpty()) {
                all = categories.saveAll(List.of(new Category("Work", "#5278f6", owner), new Category("Study", "#9966e8", owner),
                        new Category("Personal", "#25a982", owner), new Category("Ideas", "#e39b34", owner)));
            }
            if (tasks.search(owner.getEmail(), null, null, null, null, null).isEmpty()) {
                var work = all.stream().filter(c -> c.getName().equals("Work")).findFirst().orElse(all.get(0));
                var study = all.stream().filter(c -> c.getName().equals("Study")).findFirst().orElse(all.get(0));
                var personal = all.stream().filter(c -> c.getName().equals("Personal")).findFirst().orElse(all.get(0));
                tasks.saveAll(List.of(
                        new Task("Prepare architecture walkthrough", "Show the request from browser to controller, service and database.", TaskStatus.IN_PROGRESS, TaskPriority.HIGH, LocalDate.now().plusDays(2), work, owner),
                        new Task("Review REST API examples", "Check create, update, delete and invalid request examples.", TaskStatus.TODO, TaskPriority.MEDIUM, LocalDate.now().plusDays(4), study, owner),
                        new Task("Add category filtering", "Verify that the list and counters react to category selection.", TaskStatus.TODO, TaskPriority.LOW, LocalDate.now().plusDays(7), work, owner),
                        new Task("Publish project notes", "Write down the presentation sources and deployment steps.", TaskStatus.DONE, TaskPriority.MEDIUM, LocalDate.now().minusDays(1), personal, owner)));
            }
        };
    }
}
