from . import db, new_id, timestamp


class CandidateRecord:
    id = db.Column(db.String(36), primary_key=True, default=new_id)
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False, index=True)
    created = db.Column(db.String(40), nullable=False, default=timestamp)
    __mapper_args__ = {"eager_defaults": True}

    @property
    def data(self):
        return {
            field: getattr(self, field) for field in self.fields
            if getattr(self, field) is not None
        }

    @data.setter
    def data(self, data):
        for field in self.fields:
            setattr(self, field, data.get(field))

    def public(self):
        return {**self.data, "id": self.id, "created": self.created}


class Resume(CandidateRecord, db.Model):
    fields = ("name", "contact", "summary", "objective", "education", "experience",
              "skills", "projects", "certifications", "achievements", "template")
    name = db.Column(db.String(5000), nullable=False)
    contact = db.Column(db.Text)
    summary = db.Column(db.Text)
    objective = db.Column(db.Text)
    education = db.Column(db.Text)
    experience = db.Column(db.Text)
    skills = db.Column(db.Text)
    projects = db.Column(db.Text)
    certifications = db.Column(db.Text)
    achievements = db.Column(db.Text)
    template = db.Column(db.String(12))


class ResumeAnalysis(CandidateRecord, db.Model):
    fields = ("score", "matched", "missing", "suggestions", "resume_id", "semantic", "details")
    score = db.Column(db.Integer)
    matched = db.Column(db.JSON, nullable=False)
    missing = db.Column(db.JSON, nullable=False)
    suggestions = db.Column(db.JSON, nullable=False)
    resume_id = db.Column(db.String(36), db.ForeignKey("resume.id"), index=True)
    semantic = db.Column(db.Integer)
    details = db.Column(db.JSON)


class AssessmentAttempt(CandidateRecord, db.Model):
    fields = ("skill", "question", "status", "answer", "score", "covered", "missing",
              "evaluated", "exercise", "method")
    skill = db.Column(db.String(150), nullable=False)
    question = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(32), nullable=False)
    answer = db.Column(db.Text)
    score = db.Column(db.Integer)
    covered = db.Column(db.JSON)
    missing = db.Column(db.JSON)
    evaluated = db.Column(db.String(40))
    exercise = db.Column(db.String(32))
    method = db.Column(db.String(32))


class Interview(CandidateRecord, db.Model):
    fields = ("role", "style", "level", "difficulty", "question", "criteria", "answers", "complete", "question_plan")
    role = db.Column(db.String(100), nullable=False)
    style = db.Column(db.String(20), nullable=False)
    level = db.Column(db.String(20))
    difficulty = db.Column(db.String(20))
    question = db.Column(db.Text)
    criteria = db.Column(db.JSON, nullable=False)
    answers = db.Column(db.JSON, nullable=False)
    complete = db.Column(db.Boolean, nullable=False)
    question_plan = db.Column(db.JSON)


class InterviewRetry(CandidateRecord, db.Model):
    fields = ("interview_id", "question_index", "answer", "score", "covered", "missing")
    interview_id = db.Column(db.String(36), db.ForeignKey("interview.id"), nullable=False, index=True)
    question_index = db.Column(db.Integer, nullable=False)
    answer = db.Column(db.Text, nullable=False)
    score = db.Column(db.Integer, nullable=False)
    covered = db.Column(db.JSON, nullable=False)
    missing = db.Column(db.JSON, nullable=False)


class Roadmap(CandidateRecord, db.Model):
    fields = ("role", "tasks", "gaps")
    role = db.Column(db.String(100), nullable=False)
    tasks = db.Column(db.JSON, nullable=False)
    gaps = db.Column(db.JSON)


class Project(CandidateRecord, db.Model):
    fields = ("url", "name", "explanation", "review", "reflection", "file_id")
    url = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    review = db.Column(db.JSON)
    reflection = db.Column(db.Text)
    file_id = db.Column(db.String(36))


class JobApplication(CandidateRecord, db.Model):
    fields = ("company", "role", "status", "source", "url", "external_id")
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    source = db.Column(db.String(30))
    url = db.Column(db.String(500))
    external_id = db.Column(db.String(100), index=True)
    __table_args__ = (db.UniqueConstraint("user_id", "external_id", name="uq_application_external"),)


class PreparationPlan(CandidateRecord, db.Model):
    fields = ("company", "role", "done", "tasks", "completed", "company_id", "gaps")
    company = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(100), nullable=False)
    done = db.Column(db.Boolean, nullable=False)
    tasks = db.Column(db.JSON, nullable=False)
    completed = db.Column(db.JSON)
    company_id = db.Column(db.String(50))
    gaps = db.Column(db.JSON)


class GitHubIdentity(CandidateRecord, db.Model):
    fields = ("login", "github_id")
    login = db.Column(db.String(100), nullable=False)
    github_id = db.Column(db.String(40), nullable=False)
    __table_args__ = (db.UniqueConstraint("user_id", name="uq_github_user"),)


class StoredFile(CandidateRecord, db.Model):
    fields = ("name", "object_key", "mime", "size", "purpose", "digest")
    name = db.Column(db.String(255), nullable=False)
    object_key = db.Column(db.String(255), nullable=False, unique=True)
    mime = db.Column(db.String(100), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    purpose = db.Column(db.String(30), nullable=False)
    digest = db.Column(db.String(64), index=True)
    __table_args__ = (db.UniqueConstraint("user_id", "purpose", "digest", name="uq_file_content"),)


class SchemaVersion(db.Model):
    version = db.Column(db.Integer, primary_key=True)
    applied = db.Column(db.String(40), nullable=False, default=timestamp)


RECORD_TYPES = {
    "resume": Resume,
    "analysis": ResumeAnalysis,
    "assessment": AssessmentAttempt,
    "interview": Interview,
    "interview_retry": InterviewRetry,
    "roadmap": Roadmap,
    "project": Project,
    "application": JobApplication,
    "preparation": PreparationPlan,
    "github_identity": GitHubIdentity,
    "file": StoredFile,
}
