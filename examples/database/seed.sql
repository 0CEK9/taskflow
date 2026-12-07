-- The dev profile creates this account and starter data automatically.
-- This file is useful only after that account exists in the database.
INSERT INTO categories (name, color, owner_id)
SELECT starter.name, starter.color, app_users.id
FROM (VALUES ('Work', '#5278f6'), ('Study', '#9966e8'), ('Personal', '#25a982'), ('Ideas', '#e39b34'))
  AS starter(name, color)
CROSS JOIN app_users
WHERE app_users.email = 'demo@taskflow.local'
ON CONFLICT (owner_id, name) DO NOTHING;

INSERT INTO tasks (title, description, status, priority, due_date, category_id, owner_id)
SELECT 'Prepare architecture walkthrough', 'Show browser, controller, service and database layers.', 'IN_PROGRESS', 'HIGH', CURRENT_DATE + 2, categories.id, categories.owner_id
FROM categories JOIN app_users ON app_users.id = categories.owner_id
WHERE categories.name = 'Work' AND app_users.email = 'demo@taskflow.local'
AND NOT EXISTS (SELECT 1 FROM tasks WHERE title = 'Prepare architecture walkthrough' AND owner_id = categories.owner_id);
