-- Supabase direct-REST demo. Run as the project owner in SQL Editor.
CREATE TABLE IF NOT EXISTS public.direct_categories (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
  name text NOT NULL CHECK (length(name) BETWEEN 1 AND 40),
  color text NOT NULL DEFAULT '#5278f6' CHECK (color ~ '^#[0-9A-Fa-f]{6}$'),
  UNIQUE (owner_id, name),
  UNIQUE (id, owner_id)
);

CREATE TABLE IF NOT EXISTS public.direct_tasks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
  category_id uuid NOT NULL,
  title text NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 120),
  description text CHECK (description IS NULL OR length(description) <= 1000),
  status text NOT NULL DEFAULT 'TODO' CHECK (status IN ('TODO', 'IN_PROGRESS', 'DONE')),
  priority text NOT NULL DEFAULT 'MEDIUM' CHECK (priority IN ('LOW', 'MEDIUM', 'HIGH')),
  due_date date,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (category_id, owner_id) REFERENCES public.direct_categories(id, owner_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_direct_categories_owner ON public.direct_categories (owner_id);
CREATE INDEX IF NOT EXISTS idx_direct_tasks_owner_due ON public.direct_tasks (owner_id, due_date);
CREATE INDEX IF NOT EXISTS idx_direct_tasks_category ON public.direct_tasks (category_id);

ALTER TABLE public.direct_categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.direct_tasks ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON public.direct_categories, public.direct_tasks FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.direct_categories, public.direct_tasks TO authenticated;

DROP POLICY IF EXISTS "category owner reads rows" ON public.direct_categories;
DROP POLICY IF EXISTS "category owner creates rows" ON public.direct_categories;
DROP POLICY IF EXISTS "category owner updates rows" ON public.direct_categories;
DROP POLICY IF EXISTS "category owner deletes rows" ON public.direct_categories;
DROP POLICY IF EXISTS "task owner reads rows" ON public.direct_tasks;
DROP POLICY IF EXISTS "task owner creates rows" ON public.direct_tasks;
DROP POLICY IF EXISTS "task owner updates rows" ON public.direct_tasks;
DROP POLICY IF EXISTS "task owner deletes rows" ON public.direct_tasks;

CREATE POLICY "category owner reads rows" ON public.direct_categories
  FOR SELECT TO authenticated USING (owner_id = (SELECT auth.uid()));
CREATE POLICY "category owner creates rows" ON public.direct_categories
  FOR INSERT TO authenticated WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY "category owner updates rows" ON public.direct_categories
  FOR UPDATE TO authenticated USING (owner_id = (SELECT auth.uid())) WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY "category owner deletes rows" ON public.direct_categories
  FOR DELETE TO authenticated USING (owner_id = (SELECT auth.uid()));

CREATE POLICY "task owner reads rows" ON public.direct_tasks
  FOR SELECT TO authenticated USING (owner_id = (SELECT auth.uid()));
CREATE POLICY "task owner creates rows" ON public.direct_tasks
  FOR INSERT TO authenticated WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY "task owner updates rows" ON public.direct_tasks
  FOR UPDATE TO authenticated USING (owner_id = (SELECT auth.uid())) WITH CHECK (owner_id = (SELECT auth.uid()));
CREATE POLICY "task owner deletes rows" ON public.direct_tasks
  FOR DELETE TO authenticated USING (owner_id = (SELECT auth.uid()));

-- Spring's tables are accessed by the trusted backend only, never by browser roles.
REVOKE ALL ON public.app_users, public.categories, public.tasks FROM anon, authenticated;
