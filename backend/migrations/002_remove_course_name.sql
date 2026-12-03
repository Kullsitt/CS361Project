-- Deprecated destructive migration neutralized: course_name_th must be preserved.
-- Safe no-op / additive guard so running historical migration sequences never drops course_name_th.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
ALTER TABLE teaching_workloads ADD COLUMN IF NOT EXISTS course_name_th text;
