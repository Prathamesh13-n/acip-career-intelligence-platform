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

ATS_SKILLS = {
    "AWS": ("Amazon Web Services",),
    "Azure": ("Microsoft Azure",),
    "BigQuery": ("Google BigQuery",),
    "C#": ("C Sharp",),
    "C++": ("C Plus Plus",),
    "CI/CD": ("continuous integration and delivery",),
    "Django": (),
    "FastAPI": (),
    "Flask": (),
    "GitHub Actions": (),
    "Google Cloud": ("GCP", "Google Cloud Platform"),
    "Java": (),
    "JavaScript": ("JS",),
    "Kubernetes": ("K8s",),
    "MongoDB": (),
    "MySQL": (),
    "Node.js": ("NodeJS",),
    "NumPy": (),
    "pandas": (),
    "PostgreSQL": ("Postgres",),
    "Power BI": ("PowerBI",),
    "React": ("React.js", "ReactJS"),
    "Redis": (),
    "REST API": ("REST APIs", "RESTful API", "RESTful APIs"),
    "Spring Boot": (),
    "SQLite": (),
    "Tableau": (),
    "Terraform": (),
    "TypeScript": (),
}

SKILL_LIST = re.compile(
    r"^(?:(?:required|preferred|technical) +)?(?:skills|tools|technologies)\s*:\s*(.*)$",
    re.I,
)


def terms(text):
    return set(re.findall(r"[a-z][a-z0-9+#./-]*", text.lower()))


def evaluate(answer, criteria):
    covered = [
        term for term in criteria
        if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", answer, re.I)
    ]
    missing = [term for term in criteria if term not in covered]
    return round(100 * len(covered) / len(criteria)), covered, missing


def skill_pattern(terms):
    alternatives = "|".join(re.escape(term) for term in terms)
    return re.compile(r"(?<![\w+#])(?:" + alternatives + r")(?![\w+#])", re.I)


def comparison_terms(description):
    skills = {skill: () for group in ROLES.values() for skill in group}
    skills.update(ATS_SKILLS)
    variants = {name: skill_pattern((name, *aliases)) for name, aliases in skills.items()}
    required = {name: pattern for name, pattern in variants.items() if pattern.search(description)}
    for line in explicit_skill_lists(description):
        for segment in re.split(r"[,;|]", line):
            term = segment.strip(" .\t")
            if (not term or len(term) > 48 or len(term.split()) > 4
                    or not re.search(r"[a-z]", term, re.I)):
                continue
            pattern = skill_pattern((term,))
            if not any(existing.search(term) for existing in variants.values()):
                required.setdefault(term.casefold(), pattern)
    if required:
        return required

    common = {"the", "and", "for", "with", "that", "you", "your", "will", "our", "are", "from", "have",
              "this", "job", "role", "work", "must", "can", "required", "preferred", "skills"}
    extracted = {term.rstrip("./-") for term in (keywords(description) or terms(description))}
    return {term: skill_pattern((term,)) for term in extracted - common if len(term) > 2}


def explicit_skill_lists(description):
    in_list = False
    for line in description.splitlines():
        line = line.strip()
        if not line:
            continue
        header = SKILL_LIST.fullmatch(line.lstrip("# "))
        if header:
            in_list = True
            yield header[1]
        elif in_list and line.startswith(("- ", "* ", "• ")):
            yield line[2:]
        else:
            in_list = False


def ats_friendliness(resume):
    def heading(pattern):
        return bool(re.search(rf"^\s*(?:{pattern})[ \t]*(?::|$)", resume, re.IGNORECASE | re.MULTILINE))

    checks = [
        ("Readable text", 25,
         len(re.findall(r"\b[^\W\d_]{2,}\b", resume)) >= 12 and "\ufffd" not in resume,
         "Use a searchable PDF or DOCX and check that the extracted text is complete."),
        ("Email address", 15, bool(re.search(r"\b[^\s@]+@[^\s@.]+(?:\.[^\s@.]+)+\b", resume)),
         "Add a professional email address as plain text."),
        ("Experience or projects heading", 25,
         heading(r"(?:(?:work|professional|relevant) )?experience|(?:selected |academic )?projects|employment(?: history)?"),
         "Use a standard heading such as Experience or Projects."),
        ("Skills heading", 20, heading(r"(?:technical |core |relevant )?skills|core competencies"),
         "Use a Skills heading and list the tools you can demonstrate."),
        ("Education heading", 15, heading(r"education(?: and training)?|academic qualifications"),
         "Use an Education heading for your relevant qualifications or training."),
    ]
    return {
        "score": sum(points for _, points, passed, _ in checks if passed),
        "checks": [
            {"label": label, "points": points, "passed": passed, "tip": tip}
            for label, points, passed, tip in checks
        ],
    }


def ats(resume, description):
    required = comparison_terms(description)
    found, missing = [], []
    for term in sorted(required, key=str.casefold):
        result = found if required[term].search(resume) else missing
        result.append(term)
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
        "details": {
            "priorities": requirement_priorities(description, required),
            "evidence": {term: resume_evidence(resume, required[term]) for term in found[:60]},
        },
    }


PRIORITY = re.compile(
    r"\b(not (?:strictly )?required|required|requirements|must(?:[- ]have)?|mandatory|minimum qualifications|"
    r"preferred|nice[- ]to[- ]have|optional|desirable)\b", re.I,
)


def requirement_priorities(description, patterns):
    labels = {term: set() for term in patterns}
    section = None
    for line in description.splitlines():
        clean = line.strip().strip("#* ").strip()
        if not clean:
            continue
        heading = re.fullmatch(r"([\w -]{2,50}):?", clean)
        marker = PRIORITY.search(clean)
        if heading and (marker or clean.endswith(":") or line.lstrip().startswith("#")) and not any(
            pattern.search(clean) for pattern in patterns.values()
        ):
            section = priority_name(marker) if marker else None
            continue
        prefix, separator, _ = clean.partition(":")
        if separator and (label := PRIORITY.search(prefix)):
            section = priority_name(label)
        clauses = []
        for part in re.split(r";|(?<=[.!?])\s+", clean):
            comma_parts = part.split(",")
            if len(comma_parts) > 1 and all(PRIORITY.search(item) for item in comma_parts):
                clauses.extend(comma_parts)
            else:
                clauses.append(part)
        for clause in clauses:
            markers = {priority_name(item) for item in PRIORITY.finditer(clause)}
            priority = next(iter(markers)) if len(markers) == 1 else section if not markers else None
            if priority:
                for term, pattern in patterns.items():
                    if pattern.search(clause):
                        labels[term].add(priority)
    return {term: next(iter(options)) if len(options) == 1 else "unclassified"
            for term, options in labels.items()}


def priority_name(marker):
    label = marker.group().lower()
    if label.startswith("not "):
        return None
    return "preferred" if label.startswith(("preferred", "nice", "optional", "desirable")) else "required"


def resume_evidence(resume, pattern):
    match = pattern.search(resume)
    line_start = resume.rfind("\n", 0, match.start()) + 1
    line_end = resume.find("\n", match.end())
    if line_end < 0:
        line_end = len(resume)
    start = max(line_start, match.start() - 100)
    end = min(line_end, match.end() + 100)
    return {"before": ("…" if start > line_start else "") + resume[start:match.start()],
            "match": match.group(), "after": resume[match.end():end] + ("…" if end < line_end else "")}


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
