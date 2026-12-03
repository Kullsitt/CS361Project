-- Bootstrap an EMPTY PostgreSQL database matching schema database.png from the start.
-- Follow with 001_dashboard_fields.sql and 003_restore_original_schema.sql if needed (both are idempotent).
CREATE TABLE professors (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), title text, academic_rank text,
 first_name_th text NOT NULL, last_name_th text NOT NULL,
 first_name_en text, last_name_en text, faculty text, department text,
 office_address text, phone_number text, email text UNIQUE,
 expertise text[], google_scholar text, research_gate text,
 research_interests text[], education text[], openalex_id text,
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 title_en text, academic_rank_en text, profile_url text, password_hash text,
 role text NOT NULL DEFAULT 'teacher'
);
CREATE TABLE publications (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), openalex_id text UNIQUE,
 title text NOT NULL, publication_year integer, publication_date date,
 work_type text, doi text, source_name text, citation_count integer DEFAULT 0,
 authors text[], raw_data jsonb, created_at timestamptz DEFAULT now(),
 updated_at timestamptz DEFAULT now(), scimago_quartile text
);
CREATE TABLE professor_publications (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 professor_id uuid REFERENCES professors(id), publication_id uuid REFERENCES publications(id),
 author_position text, created_at timestamptz DEFAULT now(), is_corresponding boolean DEFAULT false,
 contribution_percent numeric, is_selected boolean DEFAULT true, calculated_score numeric,
 UNIQUE(professor_id, publication_id)
);
CREATE TABLE workload_submissions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), professor_id uuid NOT NULL REFERENCES professors(id),
 academic_year integer NOT NULL, semester integer NOT NULL CHECK (semester BETWEEN 1 AND 3),
 total_score numeric NOT NULL DEFAULT 0, status text NOT NULL DEFAULT 'PENDING',
 created_at timestamptz DEFAULT now(), updated_at timestamptz DEFAULT now(),
 UNIQUE(professor_id, academic_year, semester)
);
CREATE TABLE teaching_workloads (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 course_code text, course_name_th text, section text, credits numeric,
 student_count integer, workload_hours numeric, is_selected boolean DEFAULT true,
 score numeric, created_at timestamptz DEFAULT now(),
 workload_subtype text, role_note text, evidence_url text, attachment_names text[],
 score_status text, role_type text, contribution_percent numeric, item_count integer
);
CREATE TABLE student_project_supervisions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 course_code text, role_type text, project_count integer, is_selected boolean DEFAULT true,
 score numeric, created_at timestamptz DEFAULT now(),
 workload_subtype text, role_note text, evidence_url text, attachment_names text[],
 score_status text, workload_title text, contribution_percent numeric, student_names text
);
CREATE TABLE thesis_supervisions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 course_code text, student_name text, degree_level text, role_type text, registered_credit numeric,
 is_selected boolean DEFAULT true, score numeric, created_at timestamptz DEFAULT now(),
 workload_subtype text, role_note text, evidence_url text, attachment_names text[],
 score_status text, workload_title text, contribution_percent numeric
);
CREATE TABLE academic_work_items (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 title text, work_type text, role_type text, is_selected boolean DEFAULT true,
 score numeric, created_at timestamptz DEFAULT now(),
 workload_subtype text, role_note text, evidence_url text, attachment_names text[],
 score_status text, contribution_percent numeric, source_name text, budget_amount numeric,
 item_count integer, student_names text
);
CREATE TABLE administrative_work_items (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 position_or_task_name text, organization text, appointment_no text, start_date date, end_date date,
 weight numeric, is_selected boolean DEFAULT true, score numeric, created_at timestamptz DEFAULT now(),
 workload_subtype text, role_note text, evidence_url text, attachment_names text[],
 score_status text, role_type text, course_code text, student_count integer,
 item_count integer, contribution_percent numeric, student_names text
);
CREATE TABLE service_work_items (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 title text, role_type text, organization text, service_date date, weight numeric,
 is_selected boolean DEFAULT true, score numeric, created_at timestamptz DEFAULT now(),
 workload_subtype text, role_note text, evidence_url text, attachment_names text[],
 score_status text, item_count integer, contribution_percent numeric, student_names text
);
CREATE TABLE extra_score_items (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), submission_id uuid NOT NULL REFERENCES workload_submissions(id),
 title text, description text, evidence_url text, is_selected boolean DEFAULT true,
 score numeric, created_at timestamptz DEFAULT now()
);
CREATE INDEX professor_publications_publication_idx ON professor_publications(publication_id);
CREATE INDEX teaching_submission_idx ON teaching_workloads(submission_id);
CREATE INDEX project_submission_idx ON student_project_supervisions(submission_id);
CREATE INDEX thesis_submission_idx ON thesis_supervisions(submission_id);
CREATE INDEX academic_submission_idx ON academic_work_items(submission_id);
CREATE INDEX admin_submission_idx ON administrative_work_items(submission_id);
CREATE INDEX service_submission_idx ON service_work_items(submission_id);
CREATE INDEX extra_submission_idx ON extra_score_items(submission_id);
