# Database Design (24 Tables)

All tenant-owned tables index `company_id` and enforce foreign keys, unique constraints, and transactional integrity. Large video streams and uploaded documents live in object storage (`storage_key`) rather than PostgreSQL bytea columns.

## Core Multi-Tenant & Governance
1. `companies` (`id`, `name`, `slug` unique, `industry`, `settings_json`, `is_active`, `created_at`)
2. `subscriptions` (`id`, `company_id` FK, `plan_name`, `max_employees`, `max_cameras`, `status`, `renewed_at`)
3. `branches` (`id`, `company_id` FK, `name`, `location`, `timezone`, unique `(company_id, name)`)
4. `departments` (`id`, `company_id` FK, `branch_id` FK nullable, `name`, `category`, unique `(company_id, name)`)
5. `audit_logs` (`id`, `company_id` FK nullable, `user_id` FK nullable, `action`, `resource_type`, `resource_id`, `details_json`, `ip_address`, `created_at`)

## Workforce & Resumes
6. `users` (`id`, `company_id` FK nullable for super_admin, `email` unique, `password_hash`, `full_name`, `role`, `is_active`, `last_login_at`)
7. `employees` (`id`, `company_id` FK, `user_id` FK nullable, `branch_id` FK nullable, `department_id` FK nullable, `employee_code`, `full_name`, `email`, `designation`, `employment_type`, `hire_date`, `location`, `work_mode`, `gender`, `age_group`, `experience_years`, `is_active`, unique `(company_id, employee_code)`)
8. `employee_resumes` (`id`, `company_id` FK, `employee_id` FK, `file_name`, `file_type`, `storage_key`, `extracted_text`, `parsed_data_json`, `hr_verified`, `uploaded_by`, `created_at`)
9. `employee_skills` (`id`, `company_id` FK, `employee_id` FK, `skill_name`, `category`, `proficiency`, `source`, `verified_by_hr`, unique `(company_id, employee_id, skill_name)`)

## Projects, Tasks & CSV/Excel Ingestion
10. `projects` (`id`, `company_id` FK, `department_id` FK nullable, `code`, `name`, `description`, `status`, `start_date`, `end_date`, unique `(company_id, code)`)
11. `tasks` (`id`, `company_id` FK, `project_id` FK nullable, `task_code`, `title`, `category`, `required_skills_json`, `complexity`, `priority`, `estimated_hours`, `deadline`, unique `(company_id, task_code)`)
12. `task_assignments` (`id`, `company_id` FK, `task_id` FK, `employee_id` FK, `assigned_date`, `deadline`, `assigned_quantity`, `dependencies_count`, `available_resources_score`, `status`)
13. `csv_imports` (`id`, `company_id` FK, `uploaded_by` FK, `file_name`, `file_hash`, `total_rows`, `imported_rows`, `duplicate_rows`, `error_rows`, `column_mapping_json`, `status`, `created_at`)
14. `csv_import_errors` (`id`, `company_id` FK, `csv_import_id` FK, `row_number`, `field_name`, `error_message`, `raw_row_json`)
15. `daily_task_records` (`id`, `company_id` FK, `employee_id` FK, `project_id` FK nullable, `task_id` FK nullable, `csv_import_id` FK nullable, `record_date`, `task_name`, `task_category`, `deadline`, `assigned_quantity`, `completed_quantity`, `partial_quantity`, `pending_quantity`, `task_complexity`, `priority`, `estimated_hours`, `actual_hours`, `on_leave`, `dependencies_blocked`, `resource_constrained`, `status`, `row_fingerprint`, unique `(company_id, row_fingerprint)`)

## Modular Camera & Computer Vision
16. `cameras` (`id`, `company_id` FK, `branch_id` FK nullable, `department_id` FK nullable, `name`, `work_zone`, `zone_type`, `protocol`, `stream_url_encrypted`, `status`, `privacy_notice_enabled`, `retention_days`, `last_heartbeat_at`)
17. `camera_events` (`id`, `company_id` FK, `camera_id` FK, `employee_id` FK nullable, `event_time`, `work_zone`, `activity_type`, `confidence`, `duration_seconds`, `metadata_json`)
18. `activity_summaries` (`id`, `company_id` FK, `camera_id` FK, `employee_id` FK nullable, `summary_date`, `work_zone`, `active_minutes`, `work_cycle_count`, `task_relevant_ratio`, `supporting_notes`)

## AI Analytics, HR Decisions & Diversity
19. `performance_metrics` (`id`, `company_id` FK, `employee_id` FK, `metric_date`, `assigned_tasks`, `completed_tasks`, `partial_tasks`, `pending_tasks`, `completion_rate`, `on_time_rate`, `complexity_weighted_score`, `workload_index`, `camera_supporting_ratio`, `data_source`)
20. `performance_evaluations` (`id`, `company_id` FK, `employee_id` FK, `period_type`, `start_date`, `end_date`, `days_with_data`, `is_sufficient_data`, `assessment_label`, `avg_completion_rate`, `avg_weighted_score`, `on_time_rate`, `trend_direction`, `trend_slope`, `methodology_notes`)
21. `ai_recommendations` (`id`, `company_id` FK, `employee_id` FK, `recommendation_type`, `evaluation_period`, `data_sources_json`, `performance_summary`, `identified_concern`, `supporting_evidence_json`, `possible_explanations_json`, `confidence_level`, `recommended_action`, `hr_verification_status`, `reviewed_by` FK nullable, `created_at`)
22. `training_records` (`id`, `company_id` FK, `employee_id` FK, `recommendation_id` FK nullable, `topic`, `target_skills_json`, `assigned_by` FK, `due_date`, `status`, `completion_notes`, `created_at`)
23. `hr_reviews` (`id`, `company_id` FK, `employee_id` FK, `recommendation_id` FK nullable, `reviewer_id` FK, `review_status`, `human_decision_notes`, `employee_explanation`, `created_at`, `updated_at`)
24. `diversity_aggregates` (`id`, `company_id` FK, `snapshot_date`, `dimension`, `bucket`, `employee_count`, `share_percent`, `suppressed_for_privacy`)
