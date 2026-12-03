-- Restore original schema from schema database.png without dropping tables or deleting data.
-- Safe and idempotent: preserves all existing rows in teaching_workloads and professor_publications.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';

-- 1. Restore course_name_th on teaching_workloads if missing.
ALTER TABLE teaching_workloads ADD COLUMN IF NOT EXISTS course_name_th text;

-- 2. Restore id UUID primary key on professor_publications while keeping UNIQUE(professor_id, publication_id).
ALTER TABLE professor_publications ADD COLUMN IF NOT EXISTS id uuid DEFAULT gen_random_uuid();
UPDATE professor_publications SET id = gen_random_uuid() WHERE id IS NULL;
ALTER TABLE professor_publications ALTER COLUMN id SET DEFAULT gen_random_uuid();
ALTER TABLE professor_publications ALTER COLUMN id SET NOT NULL;

DO $$
DECLARE
    pk_name text;
    pk_cols text[];
    has_unique_pair boolean;
BEGIN
    SELECT c.conname, array_agg(a.attname::text ORDER BY k.ord)
    INTO pk_name, pk_cols
    FROM pg_constraint c
    JOIN unnest(c.conkey) WITH ORDINALITY AS k(attnum, ord) ON true
    JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = k.attnum
    WHERE c.conrelid = 'professor_publications'::regclass
      AND c.contype = 'p'
    GROUP BY c.conname;

    IF pk_name IS NOT NULL AND pk_cols <> ARRAY['id'] THEN
        EXECUTE format('ALTER TABLE professor_publications DROP CONSTRAINT %I', pk_name);
        pk_name := NULL;
    END IF;

    IF pk_name IS NULL THEN
        ALTER TABLE professor_publications ADD CONSTRAINT professor_publications_pkey PRIMARY KEY (id);
    END IF;

    SELECT EXISTS (
        SELECT 1
        FROM pg_constraint c
        WHERE c.conrelid = 'professor_publications'::regclass
          AND c.contype = 'u'
          AND (
              SELECT array_agg(a.attname::text ORDER BY a.attname)
              FROM unnest(c.conkey) AS k(attnum)
              JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = k.attnum
          ) = ARRAY['professor_id', 'publication_id']
    ) INTO has_unique_pair;

    IF NOT has_unique_pair THEN
        ALTER TABLE professor_publications
            ADD CONSTRAINT professor_publications_professor_id_publication_id_key
            UNIQUE (professor_id, publication_id);
    END IF;
END $$;
