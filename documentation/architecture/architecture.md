# ACIP - System Architecture

## 1. Architectural style
Three-tier web application with a separate AI service layer, backed by
object storage, deployed in containers.

## 2. Components
- Frontend: static HTML/CSS/JS pages; calls the REST API with fetch.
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
JWT authentication, hashed passwords, per-user query filtering,
file type/size checks, parameterised queries via SQLAlchemy, secrets in
environment variables, CORS restricted to the frontend origin.

## 6. Deployment
Development: local Python + MySQL.
Week 7: Docker Compose (frontend, backend, MySQL, MinIO).
Week 8: Minikube (Deployments, Services, ConfigMaps, Secrets, PV/PVC,
Ingress) plus Prometheus and Grafana.
