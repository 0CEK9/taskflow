-- Filter by status and project; results put dated work first.
SELECT t.id, t.title, t.status, t.priority, t.due_date, c.name AS category
FROM tasks t
JOIN categories c ON c.id = t.category_id
JOIN app_users u ON u.id = t.owner_id
WHERE t.status = 'TODO' AND c.name = 'Study' AND u.email = :current_user_email
ORDER BY t.due_date NULLS LAST, t.created_at DESC;

-- Count open work by category.
SELECT c.name, COUNT(*) AS open_tasks
FROM categories c
JOIN app_users u ON u.id = c.owner_id
LEFT JOIN tasks t ON t.category_id = c.id AND t.status <> 'DONE' AND t.owner_id = c.owner_id
WHERE u.email = :current_user_email
GROUP BY c.id, c.name
ORDER BY c.name;

-- A safe update: keep the identifier in the WHERE clause.
UPDATE tasks
SET status = 'DONE', updated_at = now()
WHERE id = :task_id AND owner_id = :current_user_id;

-- Remove one task by primary key.
DELETE FROM tasks WHERE id = :task_id AND owner_id = :current_user_id;
