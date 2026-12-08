# ACIP project report

## Abstract

ACIP gives students, freshers and professionals a single workspace to prepare for a target role. It combines resume creation, an ATS keyword estimate, skill claims and evidence, adaptive practice, portfolio review, career planning and application tracking. A Flask API serves a React interface with signed sessions. The system supports SQLite for local development and MySQL and MinIO for container deployments.

## Design

```mermaid
flowchart LR
    Browser[React workspace] --> API[Flask REST API]
    API --> DB[(MySQL or SQLite)]
    API --> Files[(MinIO or local file store)]
    API --> Scoring[Rubrics and practical graders]
    API --> Models[Optional local or configured models]
    API --> Sources[GitHub, employer guides and Remotive]
    Prometheus --> API
    Grafana --> Prometheus
```

The user owns resumes, comparison reports, assessment attempts, interviews, projects, roadmaps, company plans, tracked applications and stored file references. Resume skills enter the Digital Twin as claims. Written rubrics provide preliminary evidence, and practical SQL exercises validate observable outcomes against fixtures. Reports preserve earlier results. Project review records signals from inspected source files and candidate contributions. A repository language or README mention alone does not verify a candidate skill.

## Module deliverables

| Module | Demonstrable output |
|---|---|
| Resume Studio | Saved resumes, editable sections, template preview and PDF export |
| ATS Analyzer | PDF and DOCX text extraction, uploaded or pasted description, estimated score, missing terms and report PDF |
| Digital Twin | Skill status, score, source, confidence, date and history |
| Skill Verification | Practical SQL exercise with bounded execution, written scenarios for other supported skills |
| Interviews | Technical and HR interviews with follow-ups based on rubric gaps and optional model feedback |
| Projects | GitHub identity connection when configured, bounded public repository review, reflection and private attachments |
| Career planning | Role skill gaps, ordered learning tasks, related roles, public job search, listing saves and application statuses |
| Company preparation | Official hooks for Amazon, Google and Microsoft, generated practice plans and task progress |

## Data and deployment

The [implemented schema](../database/implementation.md) maps the application tables and documents the upgrade from the original generic records. The default [Docker Compose](../../compose.yaml) setup runs Flask and the compiled React frontend in one container and keeps SQLite and uploads in a named volume. The [Minikube deployment](../../infrastructure/kubernetes/README.md) demonstrates separate MySQL and MinIO services, deployments, configuration, secrets and volume claims. Optional HPA and ingress manifests are supplied for clusters with the corresponding components.

## Evaluation

Use the [setup and verification guide](../../README.md) for the automated test and deployment commands. The API suite checks isolated accounts, persistent evidence, keyword scoring, PDF files, document parsing, migration, OAuth state handling and opportunity tracking. The container smoke test recreates a candidate workflow and verifies the full saved state after a restart. The slide deck and viva materials use the same demonstration sequence.

| Verification | Observed result |
|---|---|
| Local | Eight backend tests, React build and lint passed. An Edge smoke test exercised registration, session use, navigation, the mobile menu and the landing page. |
| Live public data | Remotive returned Python listings. A public GitHub review returned three source and test samples. |
| Original multi-service validation | All six services reached healthy status. MySQL records and MinIO project attachments survived a service restart. Prometheus reported the app target healthy, and Grafana served the five-panel ACIP dashboard. |
| Minikube | MySQL and MinIO claims bound successfully. The app passed the deployment smoke test, scaled to two replicas and retrieved saved data after a rollout restart. The HPA collected CPU utilization from the metrics server. |

## Limitations

The ATS report estimates compatibility from text. The practical execution suite currently verifies SQL, while written assessments cover the other supported skills. Repository review examines a bounded sample of public files. Live GitHub OAuth requires app credentials. Offline rubrics support the complete candidate workflow, and optional NLP and LLM features require local models or a configured provider. The job feed reflects availability and the source's publication schedule.

## Sources

- [GitHub OAuth web application flow](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps)
- [Remotive public jobs API and attribution requirements](https://remotive.com/remote-jobs/api)
- [MinIO community release source](https://github.com/minio/minio/releases/tag/RELEASE.2025-10-15T17-29-55Z)
- [MinIO Python client](https://docs.min.io/aistor/developers/sdk/python/api/)
- [Minikube Docker driver](https://minikube.sigs.k8s.io/docs/drivers/docker/)
