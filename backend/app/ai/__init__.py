import re

from .providers import keywords

ROLES = {
    "Python Developer": ["Python", "SQL", "Git", "pytest"],
    "Backend Developer": ["Python", "SQL", "REST API", "Docker"],
    "Full-Stack Developer": ["JavaScript", "React", "REST API", "SQL", "Git"],
    "Data Analyst": ["SQL", "Python", "Excel", "Statistics"],
    "Cloud Engineer": ["Linux", "Docker", "Kubernetes", "Networking"],
    "DevOps Engineer": ["Linux", "Docker", "Kubernetes", "CI/CD", "Git"],
}

ASSESSMENTS = {
    "Python": ("How would you safely open and read a text file in Python? Explain cleanup and error handling.", ["with", "open", "exception"]),
    "SQL": ("How would you count orders for each customer, including customers with zero orders?", ["left join", "group by", "count"]),
    "Git": ("How would you resolve a merge conflict on a feature branch?", ["diff", "add", "commit"]),
    "React": ("How do you render a changing list in React while preserving component identity?", ["state", "map", "key"]),
    "Docker": ("How would you keep a database's data when replacing its Docker container?", ["volume", "mount", "persist"]),
    "JavaScript": ("How would you call an API asynchronously and handle its failures?", ["fetch", "await", "catch"]),
    "Linux": ("A service fails on Linux. How would you inspect its status, logs and permissions?", ["systemctl", "journalctl", "permissions"]),
    "Kubernetes": ("A deployment has healthy containers, but users receive failures. How would you inspect routing and readiness?", ["service", "endpoints", "readiness"]),
    "REST API": ("Design an endpoint for creating and retrieving a resource. Explain validation and status codes.", ["post", "201", "validation"]),
    "pytest": ("How would you test an isolated database operation and clean up after each test?", ["fixture", "assert", "teardown"]),
    "CI/CD": ("Design a delivery pipeline that checks changes and allows a safe release rollback.", ["test", "artifact", "rollback"]),
    "Networking": ("How would you distinguish a DNS resolution issue from a failure to reach a service?", ["dns", "port", "timeout"]),
    "Excel": ("How would you summarize monthly totals by category and check the source data quality?", ["pivot", "date", "duplicates"]),
    "Statistics": ("Describe how you would compare two samples and quantify uncertainty in the result.", ["sample", "confidence", "variance"]),
}

LEARNING = {
    "Python": ("Write a command-line program that reads a CSV and reports invalid rows.", "https://docs.python.org/3/tutorial/"),
    "SQL": ("Create a small order database and write grouped reports that include customers without orders.", "https://www.postgresql.org/docs/current/tutorial.html"),
    "Git": ("Resolve a merge conflict on a practice branch and explain the resulting commit history.", "https://git-scm.com/book/en/v2"),
    "Docker": ("Containerize a small web service and verify its data survives container replacement.", "https://docs.docker.com/get-started/"),
    "React": ("Build a searchable list with controlled inputs, loading feedback and an empty state.", "https://react.dev/learn"),
    "REST API": ("Implement and document an endpoint with input validation and meaningful status codes.", "https://developer.mozilla.org/en-US/docs/Web/HTTP"),
    "Kubernetes": ("Deploy a small service and check how readiness affects traffic during a restart.", "https://kubernetes.io/docs/tutorials/"),
    "pytest": ("Write fixture-based tests for a small API and verify setup and teardown.", "https://docs.pytest.org/en/stable/getting-started.html"),
    "JavaScript": ("Build an asynchronous search page that handles successful and failed requests.", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide"),
}


def terms(text):
    return set(re.findall(r"[a-z][a-z0-9+#./-]*", text.lower()))


def evaluate(answer, criteria):
    covered = [
        term for term in criteria
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", answer, re.I)
    ]
    missing = [term for term in criteria if term not in covered]
    return round(100 * len(covered) / len(criteria)), covered, missing


def ats(resume, description):
    known = sorted({skill for skills in ROLES.values() for skill in skills})
    required = [
        skill for skill in known
        if re.search(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", description, re.I)
    ]
    if not required:
        common = {"the", "and", "for", "with", "that", "you", "your", "will", "our", "are", "from", "have", "this", "job", "role", "work", "must", "can"}
        required = sorted(term for term in (keywords(description) or terms(description)) - common if len(term) > 2)
    found = [
        term for term in required
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", resume, re.I)
    ]
    missing = [term for term in required if term not in found]
    suggestions = []
    if missing:
        suggestions.append("Add relevant examples for missing terms that accurately describe your experience.")
    if not any(heading in resume.lower() for heading in ("experience", "education", "skills")):
        suggestions.append("Use recognizable section headings such as Experience, Education or Skills.")
    if any(len(line) > 180 for line in resume.splitlines()):
        suggestions.append("Review long paragraphs and use shorter, readable bullets where appropriate.")
    return {
        "score": round(100 * len(found) / len(required)) if required else None,
        "matched": found, "missing": missing, "suggestions": suggestions,
    }


def ats_report(analysis):
    missing = analysis["missing"]
    return {
        **analysis,
        "required_count": len(analysis["matched"]) + len(missing),
        "next_steps": [
            {"term": term, "practice": LEARNING.get(term, (
                f"Check how the job description uses {term}. If you have relevant experience, "
                "document what you did and the result.",
                None,
            ))[0]}
            for term in missing[:12]
        ],
    }
