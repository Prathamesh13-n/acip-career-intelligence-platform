# ACIP - Requirements Specification

## 1. Purpose
Help students and professionals understand their real career readiness by
comparing claimed skills with demonstrated skills.

## 2. Users
- Student / fresher: builds a first resume, finds skill gaps.
- Experienced professional: verifies skills, prepares for role changes.
(Admin features are out of scope for the MVP.)

## 3. Functional requirements
| ID | Requirement | Module |
|----|-------------|--------|
| FR-1 | Register, log in, log out, delete own data | Auth |
| FR-2 | Create, edit, preview resumes; download as PDF | M1 |
| FR-3 | Upload PDF/DOCX resume; compare with a job description; estimated ATS score /100 | M2 |
| FR-4 | Maintain Digital Twin with self-reported vs verified skills, evidence, history | M3 |
| FR-5 | Generate practical assessments; evaluate submitted answers | M4 |
| FR-6 | Assign statuses: Verified, Partially Verified, Not Yet Verified, Assessment Incomplete | M4 |
| FR-7 | Adaptive technical/HR mock interviews with history and report | M5 |
| FR-8 | GitHub OAuth, repository submission, evidence-based analysis | M6 |
| FR-9 | Target-role roadmap, skill gaps, weekly tasks, progress, alternatives | M7 |
| FR-10 | Job search, recommendations, saved jobs, application tracking | M7 |
| FR-11 | Company and role preparation, practice questions, progress | M8 |

## 4. Non-functional requirements
| ID | Requirement |
|----|-------------|
| NFR-1 | Security: password hashing, JWT auth, authorization, input and file validation, secrets via environment variables |
| NFR-2 | Data integrity: no fabricated data, fake statistics or placeholder charts |
| NFR-3 | Resilience: deterministic fallbacks when no LLM API is available |
| NFR-4 | Portability: runs locally using Docker and Minikube; no paid cloud services |
| NFR-5 | Usability: responsive; loading, empty, success and error states |
| NFR-6 | Maintainability: separate routes, models, services, AI layer |
| NFR-7 | Observability: Prometheus metrics and Grafana dashboards |
| NFR-8 | Privacy: uploads and repository content treated as untrusted |

## 5. Business rules
- Missing evidence is not zero proficiency.
- An untested skill is not a false skill.
- The ATS score is an estimate, not an employer ATS result.
- Generated practice questions are not real company interview questions.
- A technology in a README alone does not earn a high skill score.
- The system never invents experience, skills or qualifications.

## 6. Assumptions and constraints
- 60-day timeline, single developer.
- Local demonstration environment.
- Optional LLM API; core features work without it.

## 7. Known limitations
(To be updated as development progresses.)
