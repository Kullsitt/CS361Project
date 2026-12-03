-- V6 Performance Indexes for Officer Dashboard & Inspect Critical Path
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';

CREATE INDEX IF NOT EXISTS idx_ws_prof_year_sem
    ON workload_submissions (professor_id, academic_year, semester);

CREATE INDEX IF NOT EXISTS idx_tw_sub_selected
    ON teaching_workloads (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_ts_sub_selected
    ON thesis_supervisions (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_sps_sub_selected
    ON student_project_supervisions (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_awi_sub_selected
    ON academic_work_items (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_admi_sub_selected
    ON administrative_work_items (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_swi_sub_selected
    ON service_work_items (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_esi_sub_selected
    ON extra_score_items (submission_id) WHERE is_selected IS TRUE;

CREATE INDEX IF NOT EXISTS idx_pp_professor_id
    ON professor_publications (professor_id);
