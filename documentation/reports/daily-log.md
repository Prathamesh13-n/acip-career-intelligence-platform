# ACIP day-by-day development log

The implementation combines related days of the project schedule into milestones. Each milestone lists the implementation files and checks.

| Days | Objective | Main files | Completion check |
|---|---|---|---|
| 1 | Define architecture, requirements and interface design. | [Architecture](../architecture/architecture.md), [requirements](requirements.md), [design](../architecture/interface-design.md) | Documentation recorded. |
| 2–7 | Establish React routing, Flask routes, secure sessions and database persistence. | [React entry](../../frontend/src/main.jsx), [Flask setup](../../backend/app/__init__.py), [domain models](../../backend/app/models/candidate.py), [migration](../../backend/app/migrations.py), [ER diagram](../database/implementation.md) | Build and account tests pass. Original candidate records upgrade with stable IDs. |
| 8–15 | Build the resume editor, preview and export. Compare resumes against job descriptions. | [React modules](../../frontend/src/modules.jsx), [document services](../../backend/app/services/__init__.py), [rubrics](../../backend/app/ai/__init__.py) | PDF and DOCX parsing, export and ATS comparison pass. |
| 16–32 | Preserve assessment evidence and adapt mock interview questions based on answer rubric gaps. | [Practical SQL](../../backend/app/ai/practical.py), [optional AI providers](../../backend/app/ai/providers.py), [React modules](../../frontend/src/modules.jsx) | Practical verification, assessment history and adaptive interviews pass. Optional models require configuration. |
| 33–43 | Review public repositories, generate roadmaps, browse live jobs and record preparation and application progress. | [GitHub service](../../backend/app/services/github.py), [career sources](../../backend/app/services/career.py), [API routes](../../backend/app/routes/__init__.py) | Live GitHub review and Remotive lookup pass. The OAuth flow passes with a stubbed identity exchange and needs credentials for a live grant. |
| 44–56 | Package the app, configure persistent MySQL and MinIO, and expose service metrics. | [Compose](../../compose.yaml), [Kubernetes](../../infrastructure/kubernetes/acip.yaml), [cloud smoke test](../../infrastructure/docker/smoke.mjs), [monitoring](../../infrastructure/monitoring) | Compose and Minikube pass the smoke and persistence checks. Prometheus scrape and Grafana dashboard are verified. The Minikube app runs with two replicas. |
| 57–60 | Verify candidate workflows and prepare the demonstration. | [Demo and test commands](../../README.md), [API tests](../../backend/tests/test_candidate_flow.py), [project report](project-report.md), [demo and viva guide](demo-and-viva.md), [slide deck](ACIP-Project-Presentation.pptx) | API tests, React build and browser smoke checks pass. Screenshots, report, viva questions and PowerPoint are in the repository. |

Suggested commit message: `feat: complete ACIP candidate workflows and cloud deployment`
