# ACIP demonstration and viva

## Presentation outline

1. **Problem.** A resume records claims. Candidates also need a way to see what evidence they have collected and what to practice next.
2. **Architecture.** Draw React → Flask REST API → SQLAlchemy → SQLite or MySQL. Show the scoring service branching from Flask and the metrics endpoint feeding Prometheus and Grafana.
3. **Resume and ATS.** Register, save a resume and download the PDF. Compare it with a job description that includes a skill missing from the resume. Explain the matched and missing keywords.
4. **Digital Twin and assessments.** Enter a self-reported skill and confirm it has no score. Attempt an assessment and reopen the Digital Twin to show the dated result.
5. **Interview and portfolio.** Give an interview answer that omits a rubric topic and explain the generated follow-up. Review a public repository and discuss what its file tree can show.
6. **Career planning.** Choose a target role, generate a roadmap, and mark a task complete. Show a related role, then add an application and update its status.
7. **Deployment.** Once Docker or Minikube is running, show database persistence after restarting the app. Use the Compose monitoring profile to view availability, request traffic and mean response time.
8. **Next milestone.** Show the target database design, then explain the planned migration, richer evidence evaluation and integrations.

## Viva questions

- **Why use an estimated ATS score?** Employers can use different parsers, filters and ranking methods. ACIP measures the overlap between extracted terms and the supplied resume.
- **How does the Digital Twin represent missing evidence?** A resume skill starts as self-reported with no score. Assessment attempts provide a dated rubric result and remain available in history.
- **What makes an interview adaptive?** The next question asks the candidate to expand on a missing rubric topic. When the answer covers all criteria, the engine asks about trade-offs and testing.
- **How does the API enforce ownership?** The signed cookie identifies the signed-in user. Candidate records are queried by user ID and resource type before the API reads or updates them.
- **Why distinguish a repository finding from skill verification?** The file tree can show that tests and documentation exist. The candidate still needs to explain their own contribution and demonstrate relevant behavior.
- **What survives an app restart?** Compose keeps SQLite and uploaded files in one named volume. Kubernetes uses separate MySQL and MinIO volumes. A stable signing secret preserves valid sessions across app restarts.
- **What does the monitoring dashboard measure?** Prometheus collects scraper availability, request counts and cumulative durations. Grafana uses those metrics to display availability, request rate and mean response time.
