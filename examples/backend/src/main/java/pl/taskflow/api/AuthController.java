package pl.taskflow.api;

import jakarta.validation.Valid;
import java.util.List;
import java.util.Locale;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import pl.taskflow.dto.RegistrationRequest;
import pl.taskflow.model.AppUser;
import pl.taskflow.model.Category;
import pl.taskflow.repository.AppUserRepository;
import pl.taskflow.repository.CategoryRepository;
import pl.taskflow.service.ConflictException;

@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {
    public record RegistrationResponse(String email, String message) { }

    private final AppUserRepository users;
    private final CategoryRepository categories;
    private final PasswordEncoder passwordEncoder;

    public AuthController(AppUserRepository users, CategoryRepository categories, PasswordEncoder passwordEncoder) {
        this.users = users;
        this.categories = categories;
        this.passwordEncoder = passwordEncoder;
    }

    @PostMapping("/register")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    public RegistrationResponse register(@Valid @RequestBody RegistrationRequest request) {
        String email = request.email().trim().toLowerCase(Locale.ROOT);
        if (users.existsByEmailIgnoreCase(email)) throw new ConflictException("An account with this email already exists");
        AppUser user;
        try {
            user = users.saveAndFlush(new AppUser(email, passwordEncoder.encode(request.password())));
            categories.saveAll(List.of(new Category("Work", "#5278f6", user), new Category("Study", "#9966e8", user),
                    new Category("Personal", "#25a982", user), new Category("Ideas", "#e39b34", user)));
        } catch (DataIntegrityViolationException exception) {
            throw new ConflictException("An account with this email already exists");
        }
        return new RegistrationResponse(email, "Account created. Sign in to open your private task list.");
    }
}
