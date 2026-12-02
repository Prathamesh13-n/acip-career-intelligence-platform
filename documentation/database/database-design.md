# ACIP - Database Design

Database: MySQL 8. ORM: SQLAlchemy. Schema file: acip.dbml (32 tables).

## Design rules
1. Integer `id` is the internal primary key. Tables whose ids appear in API URLs also have a UUID `public_id`.
2. Every table is owned by a user directly or through a parent table. Every query is filtered by the logged-in user.
3. Evidence and history are append-only: skill_evidence, skill_score_history, assessment_results.
4. `skill_scores.proficiency` is NULL when no evidence exists. NULL is not zero.
5. Files live in MinIO. MySQL stores only metadata in `stored_files`.
6. Deleting a user cascades to all of that user's data (user-controlled data deletion).
7. Shared reference data (skills, companies, jobs) is not deleted when a user is deleted.
8. AI-generated content is labelled (`generated_by`, `info_source`).

## Table groups
| Group | Tables |
|-------|--------|
| Users | users, candidate_profiles, user_preferences |
| Files | stored_files |
| Resumes | resumes, resume_sections, resume_skills, resume_analyses |
| Digital Twin | digital_twins, skills, skill_scores, skill_score_history, skill_evidence |
| Assessments | assessments, assessment_attempts, assessment_results |
| Interviews | interviews, interview_questions, interview_answers |
| Projects | projects, project_evidence |
| Career | career_goals, roadmaps, roadmap_tasks |
| Jobs | companies, company_roles, jobs, job_skills, job_matches, saved_jobs, job_applications |
| Company prep | preparation_plans |

## Key relationships
| Relationship | Type |
|--------------|------|
| users - candidate_profiles | one-to-one |
| users - digital_twins | one-to-one |
| users - resumes | one-to-many |
| users - career_goals | one-to-many |
| career_goals - roadmaps | one-to-many |
| resumes - resume_sections | one-to-many |
| resumes - skills (via resume_skills) | many-to-many |
| jobs - skills (via job_skills) | many-to-many |
| digital_twins - skill_scores | one-to-many (one row per skill) |
| skill_scores - skill_evidence | one-to-many |
| assessments - assessment_attempts | one-to-many |
| assessment_attempts - assessment_results | one-to-one |
| interviews - interview_questions | one-to-many |
| interview_questions - interview_questions | self reference (follow-ups) |
| interview_questions - interview_answers | one-to-one |
| projects - project_evidence | one-to-many |

## Indexing
- Every foreign key column is indexed.
- Unique indexes prevent duplicates: (twin_id, skill_id), (resume_id, skill_id), (user_id, job_id), (user_id, repo_url).
- Composite indexes support dashboard queries, for example (user_id, started_at) on interviews.

## Known limitations
- Job listings need a real data source. Until then the jobs table is filled with clearly labelled sample or manually entered jobs.
