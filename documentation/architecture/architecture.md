# ACIP - System Architecture

## 1. Architectural style
Three-tier web application with a separate AI service layer, backed by
object storage, deployed in containers.

## 2. Components
- Frontend: React, React Router, CSS and Chart.js. It calls the REST API with fetch.
- Backend: Flask app organised as routes -> services -> models, with a
  separate ai/ package.
- MySQL: relational data (users, resumes, skills, assessments, ...).
- MinIO: uploaded resumes, generated PDFs, project files. The database
  stores only metadata and storage references.
- AI layer: deterministic algorithms for scoring/matching; spaCy and
  Sentence Transformers for NLP; optional LLM through an interchangeable
  provider interface.
- GitHub: OAuth and repository metadata (least-privilege scopes).
- Prometheus/Grafana: metrics and dashboards.

## 3. Layer responsibilities
| Layer | Responsibility | Must not |
|-------|----------------|----------|
| routes | HTTP, auth check, input validation | contain business logic |
| services | business rules, orchestration | build HTTP responses |
| ai | scoring, NLP, generation | access request objects |
| models | persistence | contain business rules |

## 4. Core data flow (skill evidence)
Resume skills -> Digital Twin (self-reported)
Assessment result / interview / GitHub analysis -> skill_evidence
-> skill_scores recalculated -> status updated -> roadmap and job
matching read it.

## 5. Security approach
Signed HTTP-only session cookies, hashed passwords, per-user query filtering,
file type and size checks, same-origin API calls, parameterised queries via
SQLAlchemy, and secrets in environment variables.

## 6. Deployment
Development: local Python + MySQL.
Week 7: Docker Compose with one ACIP container and a persistent data volume.
Week 8: Minikube (Deployments, Services, ConfigMaps, Secrets, PV/PVC,
Ingress) plus Prometheus and Grafana.

## 7. Implementation

Flask serves the React build and the REST API from one app. The default
Compose deployment builds React and packages it with Flask in one image.
Vite proxies API requests during frontend development. Local development
and single-container Compose use SQLite. The separate Minikube deployment
uses MySQL.

The schema uses typed tables with UUID-keyed, user-owned candidate records.
A versioned upgrade imports the original generic records. Resume claims and
assessment results populate the Digital Twin, alongside interview activity
and project evidence. The [implementation diagram](../database/implementation.md)
shows the live tables. The DBML documents the broader project data model.

PDF and DOCX files are parsed in memory. The single-container deployment
keeps SQLite and uploaded files in a named volume. Minikube uses MinIO for
uploaded resumes, generated PDFs and project evidence. GitHub OAuth connects a public
account identity when configured. Project reviews inspect public metadata,
README headings and samples of source and test files. The optional NLP and
LLM services add semantic similarity and interview coaching. Prometheus
scrapes request counts, durations, CPU time and resident memory from Flask.
