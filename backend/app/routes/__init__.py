import base64
import hashlib
import re
import secrets
import time
from functools import wraps
from io import BytesIO
from urllib.parse import urlencode

from flask import Blueprint, abort, g, jsonify, redirect, request, send_file, session
from marshmallow import Schema, ValidationError, fields, validate
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from ..ai import ASSESSMENTS, LEARNING, ROLES, ats, ats_friendliness, ats_report, evaluate
from ..ai.interviews import follow_up, sample_answer, session_questions
from ..ai.practical import EXERCISES, grade
from ..ai.providers import semantic_similarity
from ..models import Record, User, db, timestamp
from ..models.candidate import RECORD_TYPES
from ..services import RESUME_FIELDS, analysis_pdf, extract, to_pdf
from ..services.career import COMPANIES, load_listings, search
from ..services.github import oauth_config, oauth_identity, review_repository
from ..services.login_log import record_login
from ..services.preparation import preparation_tools
from ..services.storage import storage

api = Blueprint("api", __name__)


class Login(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=254))
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))


class Register(Login):
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))


@api.errorhandler(HTTPException)
def http_error(error):
    return jsonify(error=error.description), error.code


@api.errorhandler(ValidationError)
def validation_error(error):
    return jsonify(error=" ".join(f"{key}: {' '.join(value)}" for key, value in error.messages.items())), 400


def payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Send a JSON object.")
    return data


def value(data, key, limit=10000, required=True):
    result = data.get(key, "")
    if not isinstance(result, str) or len(result) > limit:
        abort(400, f"Enter a valid {key} of up to {limit} characters.")
    if required and not result.strip():
        abort(400, f"Enter {key}.")
    return result.strip()


def private(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        g.user = db.session.get(User, user_id) if user_id else None
        if g.user is None:
            abort(401, "Sign in to access your workspace.")
        return handler(*args, **kwargs)
    return wrapped


def profile():
    return {"id": g.user.id, "name": g.user.name, "email": g.user.email, "goal": g.user.goal}


def records(kind):
    return RECORD_TYPES[kind].query.filter_by(user_id=g.user.id)


def owned(kind, identifier):
    return records(kind).filter_by(id=identifier).first_or_404(description="This item could not be found.")


def listing(kind):
    return [record.public() for record in records(kind).order_by(RECORD_TYPES[kind].created.desc()).all()]


def save(kind, data, record=None):
    if record is None:
        record = RECORD_TYPES[kind](user_id=g.user.id, data=data)
        db.session.add(record)
    else:
        record.data = data
    db.session.commit()
    return record.public()


@api.post("/auth/register")
def register():
    data = Register().load(payload())
    name = value(data, "name", 100)
    user = User(name=name, email=data["email"].lower(), password=generate_password_hash(data["password"]))
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409, "An account already uses this email.")
    session.clear()
    session["user_id"] = user.id
    g.user = user
    record_login(user, event_type="registration")
    return profile(), 201


@api.post("/auth/login")
def login():
    data = Login().load(payload())
    user = User.query.filter_by(email=data["email"].lower()).first()
    if user is None or not check_password_hash(user.password, data["password"]):
        abort(401, "Check your email and password.")
    session.clear()
    session["user_id"] = user.id
    g.user = user
    record_login(user)
    return profile()


@api.post("/auth/logout")
def logout():
    session.clear()
    return {}, 200


@api.route("/auth/me", methods=["GET", "PATCH", "DELETE"])
@private
def me():
    if request.method == "DELETE":
        for record in records("file"):
            storage().delete(record.object_key)
        for kind in reversed(RECORD_TYPES):
            records(kind).delete()
        Record.query.filter_by(user_id=g.user.id).delete()
        db.session.delete(g.user)
        db.session.commit()
        session.clear()
        return {}, 200
    if request.method == "PATCH":
        data = payload()
        name = value(data, "name", 100)
        goal = value(data, "goal", 100, False)
        if goal and goal not in ROLES:
            abort(400, "Select an available target role.")
        g.user.name, g.user.goal = name, goal
        db.session.commit()
    return profile()


@api.route("/resumes", methods=["GET", "POST"])
@api.route("/resumes/<identifier>", methods=["GET", "PUT"])
@private
def resumes(identifier=None):
    record = owned("resume", identifier) if identifier else None
    if request.method == "GET":
        return record.public() if record else jsonify(listing("resume"))
    data = payload()
    resume = {key: value(data, key, 5000, key == "name") for key in RESUME_FIELDS}
    resume["template"] = "Modern" if data.get("template") == "Modern" else "Classic"
    return save("resume", resume, record)


@api.post("/resumes/<identifier>/download")
@private
def download(identifier):
    content = to_pdf(owned("resume", identifier).data)
    storage().store(g.user.id, "resume-export", "resume.pdf", content.getvalue(), "application/pdf")
    return send_file(content, mimetype="application/pdf",
                     as_attachment=True, download_name="resume.pdf")


@api.post("/resumes/upload")
@api.post("/descriptions/upload")
@private
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        abort(400, "Choose a resume file.")
    try:
        result = extract(file).strip()
    except ValueError as exc:
        abort(400, str(exc))
    except (OSError, RuntimeError, KeyError):
        abort(400, "The document could not be opened.")
    if not result:
        abort(400, "No readable text was found. If this PDF is a scan, use a searchable PDF or paste the resume text.")
    preview = {"text": result[:30000], "truncated": len(result) > 30000}
    if request.path.endswith("/descriptions/upload"):
        return preview
    file.stream.seek(0)
    mime = ("application/pdf" if file.filename.lower().endswith(".pdf") else
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    stored = storage().store(g.user.id, "resume-upload", secure_filename(file.filename) or "resume",
                             file.read(), mime)
    return {**preview, "file_id": stored.id}


@api.get("/files/<identifier>")
@private
def stored_file(identifier):
    record = owned("file", identifier)
    content = storage().read(record.object_key)
    return send_file(BytesIO(content), mimetype=record.mime, download_name=record.name, as_attachment=True)


@api.post("/resumes/analyze")
@api.post("/resumes/<identifier>/analyze")
@private
def analyze(identifier=None):
    data = payload()
    resume, _ = comparison_resume(data, identifier)
    description = value(data, "description", 30000)
    return ats_report(save("analysis", {**ats(resume, description), "resume_id": identifier,
                                        "semantic": semantic_similarity(resume, description)}))


@api.post("/resumes/friendliness")
@api.post("/resumes/<identifier>/friendliness")
@private
def resume_friendliness(identifier=None):
    resume, _ = comparison_resume(payload(), identifier, include_contact=True)
    return ats_friendliness(resume)


def comparison_resume(data, identifier, *, include_contact=False):
    if identifier:
        saved = owned("resume", identifier).data
        resume = "\n".join(f"{label}: {saved[key]}" for key, label in RESUME_FIELDS.items()
                           if key != "name" and (include_contact or key != "contact") and saved.get(key))
        if not resume:
            abort(400, "Add content to this saved resume first.")
        return resume, saved["name"]
    return value(data, "resume", 30000), None


@api.post("/analyses/compare")
@private
def compare_resumes():
    data = payload()
    description = value(data, "description", 30000)
    results = []
    for key, label in (("first", "Resume A"), ("second", "Resume B")):
        entry = data.get(key)
        if not isinstance(entry, dict):
            abort(400, "Provide both resumes.")
        resume, name = comparison_resume(entry, value(entry, "id", 36, required=False))
        results.append({"name": name or label, **ats_report(ats(resume, description))})
    first, second = results
    return {"first": first, "second": second,
            "gained": [term for term in second["matched"] if term not in first["matched"]],
            "lost": [term for term in first["matched"] if term not in second["matched"]]}


@api.get("/analyses")
@private
def analyses():
    return jsonify([ats_report(item) for item in listing("analysis")])


@api.post("/analyses/<identifier>/download")
@private
def download_analysis(identifier):
    report = analysis_pdf(owned("analysis", identifier).data)
    return send_file(report, mimetype="application/pdf", as_attachment=True, download_name="ats-report.pdf")


def skills():
    result = {}
    for resume in listing("resume"):
        for name in re.split(r"[,;\n]", resume.get("skills", "")):
            name = name.strip()
            if name:
                result.setdefault(name.casefold(), {"name": name, "status": "Not Yet Verified", "score": None})
    for attempt in reversed(listing("assessment")):
        name = attempt["skill"]
        current = result.setdefault(name.casefold(), {"name": name, "score": None})
        if "score" in attempt:
            if current.get("status") == "Verified" and not attempt.get("exercise"):
                continue
            current.update(score=attempt["score"], status=attempt["status"], evaluated=attempt["evaluated"],
                           source=attempt.get("method", "Written rubric"), evidence_id=attempt["id"],
                           confidence=("Exercise-level" if attempt.get("method") == "Dataset exercise"
                                       else "High" if attempt["status"] == "Verified" else "Preliminary"))
        elif current["score"] is None:
            current["status"] = "Assessment Incomplete"
    return sorted(result.values(), key=lambda skill: skill["name"].lower())


@api.get("/twin")
@api.get("/twin/skills")
@api.post("/twin/recalculate")
@private
def twin():
    interviews = [{"id": item["id"], "created": item["created"], "role": item["role"],
                   "type": item["style"], "answers": len(item["answers"])}
                  for item in listing("interview") if item["answers"]]
    projects = [{"id": item["id"], "created": item["created"], "name": item["name"],
                 "language": item["review"].get("language"), "reflected": bool(item.get("reflection"))}
                for item in listing("project") if item.get("review")]
    return {"skills": skills(), "interviews": interviews, "projects": projects}


@api.get("/twin/evidence")
@api.get("/twin/history")
@private
def evidence():
    return jsonify(listing("assessment"))


@api.post("/verification/generate")
@private
def generate_assessment():
    data = payload()
    selected = value(data, "skill", 100)
    if selected not in ASSESSMENTS:
        abort(400, "Select a skill with an available assessment.")
    exercise = EXERCISES.get(selected) if data.get("mode") == "Practical" else None
    if data.get("mode") == "Practical" and not exercise:
        abort(400, "Choose a skill with an available practical exercise.")
    return save("assessment", {"skill": selected,
                               "question": exercise["question"] if exercise else ASSESSMENTS[selected][0],
                               "exercise": exercise["id"] if exercise else None, "status": "Assessment Incomplete"})


@api.post("/verification/submit")
@private
def submit_assessment():
    data = payload()
    record = owned("assessment", value(data, "id", 36))
    if "score" in record.data:
        abort(409, "This assessment has already been submitted.")
    answer = value(data, "answer")
    practical = bool(record.exercise)
    if practical:
        try:
            score, covered, missing = grade(record.exercise, answer)
        except ValueError as error:
            abort(400, str(error))
    else:
        score, covered, missing = evaluate(answer, ASSESSMENTS[record.data["skill"]][1])
    status = "Partially Verified" if score >= 67 else "Not Yet Verified"
    if practical and score == 100:
        status = "Verified"
    method = "Written rubric"
    if practical:
        method = "Practical test" if record.exercise == EXERCISES["SQL"]["id"] else "Dataset exercise"
    return save("assessment", {**record.data, "answer": answer, "score": score,
                               "covered": covered, "missing": missing, "status": status,
                               "evaluated": timestamp(), "method": method}, record)


@api.get("/verification/result/<identifier>")
@private
def assessment_result(identifier):
    return owned("assessment", identifier).public()


@api.get("/catalog")
def catalog():
    return {"roles": list(ROLES), "skills": list(ASSESSMENTS), "practical": list(EXERCISES)}


@api.route("/interviews", methods=["GET"])
@api.post("/interviews/start")
@private
def interviews():
    if request.method == "GET":
        return jsonify([public_interview(item) for item in listing("interview")])
    data = payload()
    role, style = value(data, "role", 100), value(data, "style", 20)
    if role not in ROLES or style not in {"Technical", "HR"}:
        abort(400, "Select a role and interview type.")
    level = value(data, "level", 20, False) or "Entry level"
    difficulty = value(data, "difficulty", 20, False) or "Standard"
    if level not in {"Entry level", "Experienced"} or difficulty not in {"Standard", "Advanced"}:
        abort(400, "Select an available experience level and difficulty.")
    plan = session_questions(role, style, level, difficulty, interview_history(role, style))
    question, criteria = plan[0]
    return public_interview(save("interview", {"role": role, "style": style, "question": question,
                                              "level": level, "difficulty": difficulty,
                                              "criteria": criteria, "answers": [], "complete": False,
                                              "question_plan": plan}))


def public_interview(item):
    plan = item.pop("question_plan", None)
    if item["complete"]:
        item["answers"] = [
            answer | {"sample_answer": sample_answer(answer["question"], item["role"])}
            for answer in item["answers"]
        ]
    return item | {"criteria": None, "question_count": len(plan) if plan else 3}


def interview_history(role, style, exclude=None):
    query = records("interview").filter_by(role=role, style=style)
    if exclude:
        query = query.filter(RECORD_TYPES["interview"].id != exclude)
    return [record.data for record in query]


@api.get("/interviews/<identifier>/question")
@api.get("/interviews/<identifier>/report")
@api.post("/interviews/<identifier>/answer")
@api.post("/interviews/<identifier>/complete")
@private
def interview(identifier):
    record = owned("interview", identifier)
    data = record.data
    if request.method == "POST" and not data["complete"]:
        if request.path.endswith("/answer"):
            answer = value(payload(), "answer")
            score, covered, missing = evaluate(answer, data["criteria"])
            answers = [*data["answers"], {"question": data["question"], "answer": answer,
                                          "score": score, "covered": covered, "missing": missing}]
            plan = data.get("question_plan")
            if len(answers) >= (len(plan) if plan else 3):
                data = {**data, "answers": answers, "complete": True, "question": None}
            else:
                question, criteria = plan[len(answers)] if plan else follow_up(
                    answers, missing, data, interview_history(data["role"], data["style"], record.id)
                )
                data = {**data, "answers": answers, "question": question, "criteria": criteria}
        else:
            data = {**data, "complete": True, "question": None}
        save("interview", data, record)
    result = public_interview(record.public())
    if request.path.endswith("/report") and result["complete"]:
        retry_model = RECORD_TYPES["interview_retry"]
        retries = records("interview_retry").filter_by(interview_id=identifier).order_by(
            retry_model.created, retry_model.id
        )
        latest = {retry.question_index: retry.public() for retry in retries}
        for index, answer in enumerate(result["answers"]):
            if index in latest:
                answer["retry"] = latest[index]
    return result


@api.post("/interviews/<identifier>/retry/<int:index>")
@private
def retry_interview_question(identifier, index):
    interview = owned("interview", identifier).data
    if not interview["complete"]:
        abort(409, "Finish the interview before retrying a question.")
    if index >= len(interview["answers"]):
        abort(404, "Interview answer not found.")
    original = interview["answers"][index]
    answer = value(payload(), "answer")
    plan = dict(interview.get("question_plan") or ())
    criteria = plan.get(original["question"]) or [*original.get("covered", []), *original.get("missing", [])]
    if not criteria:
        abort(409, "This question does not have a saved scoring rubric.")
    score, covered, missing = evaluate(answer, criteria)
    return save("interview_retry", {"interview_id": identifier, "question_index": index,
                                    "answer": answer, "score": score, "covered": covered, "missing": missing})


@api.get("/roadmaps")
@api.post("/roadmaps/generate")
@private
def roadmaps():
    if request.method == "GET":
        return jsonify(listing("roadmap"))
    role = value(payload(), "role", 100)
    if role not in ROLES:
        abort(400, "Select a supported role.")
    readiness = {skill["name"].casefold(): skill["status"] for skill in skills()}
    priority = {"Verified": 2, "Partially Verified": 1}
    ordered = sorted(ROLES[role], key=lambda skill: priority.get(readiness.get(skill.casefold()), 0))
    tasks = []
    for index, skill in enumerate(ordered):
        status = readiness.get(skill.casefold(), "Not Yet Verified")
        task, resource = LEARNING.get(skill, (f"Build and document a small exercise using {skill}.", None))
        tasks.append({"skill": skill, "task": task, "resource": resource, "evidence_status": status,
                      "done": False, "week": index + 1})
    gaps = [task["skill"] for task in tasks if task["evidence_status"] != "Verified"]
    return save("roadmap", {"role": role, "tasks": tasks, "gaps": gaps})


@api.patch("/roadmaps/<identifier>")
@private
def update_roadmap(identifier):
    record = owned("roadmap", identifier)
    data = payload()
    index, done = data.get("index"), data.get("done")
    tasks = record.data["tasks"]
    if type(index) is not int or not 0 <= index < len(tasks) or type(done) is not bool:
        abort(400, "Select a valid roadmap task.")
    return save("roadmap", {**record.data, "tasks": [
        {**task, "done": done} if i == index else task for i, task in enumerate(tasks)
    ]}, record)


@api.get("/careers/alternatives")
@private
def alternatives():
    evidence = {skill["name"].casefold(): skill["status"] for skill in skills()}
    results = [{"role": role, "overlap": [skill for skill in required if skill.casefold() in evidence],
                "verified": [skill for skill in required if evidence.get(skill.casefold()) == "Verified"],
                "gaps": [skill for skill in required if skill.casefold() not in evidence]}
               for role, required in ROLES.items() if role != g.user.goal]
    return jsonify(sorted(results, key=lambda role: (-len(role["verified"]), -len(role["overlap"]))))


def job_results(query="", location="", role="", candidate_skills=()):
    try:
        return search(query, location, role, candidate_skills)
    except RuntimeError as error:
        abort(503, str(error))


@api.get("/jobs/search")
def jobs_search():
    return job_results(request.args.get("q", "")[:100].strip(), request.args.get("location", "")[:100].strip())


@api.get("/jobs/recommended")
@private
def recommended_jobs():
    names = [skill["name"] for skill in skills() if skill["score"] is not None]
    if not g.user.goal and not names:
        return {"jobs": [], "stale": False}
    return job_results(role=g.user.goal, candidate_skills=names)


@api.post("/jobs/save")
@private
def save_job():
    identifier = value(payload(), "id", 100)
    existing = records("application").filter_by(external_id=identifier).first()
    if existing:
        return existing.public()
    try:
        listings, _ = load_listings()
    except RuntimeError as error:
        abort(503, str(error))
    job = next((item for item in listings if item["id"] == identifier), None)
    if not job:
        abort(404, "This listing is no longer available in the feed.")
    data = {key: job[key] for key in ("company", "role", "source", "url")}
    try:
        return save("application", {**data, "status": "Saved", "external_id": identifier})
    except IntegrityError:
        db.session.rollback()
        existing = records("application").filter_by(external_id=identifier).first()
        if existing:
            return existing.public()
        raise


@api.route("/projects", methods=["GET", "POST"])
@private
def projects():
    if request.method == "GET":
        return jsonify(listing("project"))
    data = payload()
    url = value(data, "url", 200)
    if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/?", url):
        abort(400, "Enter a GitHub repository URL.")
    return save("project", {"url": url, "name": url.strip("/").split("/")[-1],
                            "explanation": value(data, "explanation", 3000)})


@api.route("/github/status", methods=["GET", "DELETE"])
@private
def github_status():
    identity = records("github_identity").first()
    if request.method == "DELETE" and identity:
        db.session.delete(identity)
        db.session.commit()
        identity = None
    return {"configured": all(oauth_config().values()), "login": identity.login if identity else None}


@api.get("/github/connect")
@private
def github_connect():
    config = oauth_config()
    if not all(config.values()):
        abort(503, "GitHub OAuth configuration is required.")
    verifier = secrets.token_urlsafe(48)
    state = secrets.token_urlsafe(32)
    session["github_oauth"] = {"verifier": verifier, "state": state, "issued": time.time()}
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return redirect("https://github.com/login/oauth/authorize?" + urlencode({
        "client_id": config["client_id"], "redirect_uri": config["redirect_uri"], "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256", "scope": "",
    }))


@api.get("/github/callback")
@private
def github_callback():
    flow = session.pop("github_oauth", {})
    code, state = request.args.get("code", ""), request.args.get("state", "")
    if (not code or not state or not state.isascii() or time.time() - flow.get("issued", 0) > 600
            or not secrets.compare_digest(flow.get("state", ""), state)):
        return redirect("/projects?github=failed")
    try:
        identity = oauth_identity(oauth_config(), code, flow["verifier"])
    except (OSError, ValueError, KeyError, TypeError):
        return redirect("/projects?github=failed")
    save("github_identity", identity, records("github_identity").first())
    return redirect("/projects?github=connected")


@api.post("/projects/<identifier>/analyze")
@private
def analyze_project(identifier):
    record = owned("project", identifier)
    try:
        review = review_repository(record.data["url"])
    except ValueError as error:
        abort(422, str(error))
    return save("project", {**record.data, "review": review}, record)


@api.get("/projects/<identifier>/evidence")
@private
def project_evidence(identifier):
    return {"review": owned("project", identifier).data.get("review")}


@api.post("/projects/<identifier>/reflection")
@private
def project_reflection(identifier):
    record = owned("project", identifier)
    if not record.review:
        abort(409, "Review your repository before recording a project reflection.")
    return save("project", {**record.data, "reflection": value(payload(), "reflection", 5000)}, record)


@api.post("/projects/<identifier>/file")
@private
def project_file(identifier):
    record = owned("project", identifier)
    file = request.files.get("file")
    if not file or not file.filename or not file.filename.lower().endswith((".txt", ".md", ".pdf")):
        abort(400, "Choose a PDF, Markdown or text file.")
    content = file.read()
    try:
        if file.filename.lower().endswith(".pdf"):
            extract(FileStorage(stream=BytesIO(content), filename=file.filename))
            mime = "application/pdf"
        else:
            content.decode("utf-8-sig")
            mime = "text/plain"
            if b"\x00" in content:
                raise ValueError
    except (ValueError, RuntimeError, OSError):
        abort(400, "Choose a readable PDF or UTF-8 text file.")
    if not content:
        abort(400, "Choose a file with content.")
    stored = storage().store(g.user.id, "project-evidence", secure_filename(file.filename) or "evidence",
                             content, mime)
    return save("project", {**record.data, "file_id": stored.id}, record)


@api.route("/applications", methods=["GET", "POST"])
@api.patch("/applications/<identifier>")
@private
def applications(identifier=None):
    if request.method == "GET":
        return jsonify(listing("application"))
    record = owned("application", identifier) if identifier else None
    data = payload()
    status = value(data, "status", 20)
    if status not in {"Saved", "Applied", "Interview", "Offer", "Closed"}:
        abort(400, "Select an application status.")
    result = record.data if record else {"company": value(data, "company", 120), "role": value(data, "role", 120)}
    return save("application", {**result, "status": status}, record)


@api.route("/preparation", methods=["GET", "POST"])
@api.patch("/preparation/<identifier>")
@private
def preparation(identifier=None):
    if request.method == "GET":
        return jsonify([preparation_report(item) for item in listing("preparation")])
    if identifier:
        record = owned("preparation", identifier)
        data = payload()
        done = data.get("done")
        if type(done) is not bool:
            abort(400, "Select a valid progress state.")
        tasks = record.tasks
        completed = set(record.completed or [])
        index = data.get("index")
        if index is None:
            completed = set(range(len(tasks))) if done else set()
        elif type(index) is not int or not 0 <= index < len(tasks):
            abort(400, "Select a valid practice task.")
        elif done:
            completed.add(index)
        else:
            completed.discard(index)
        return preparation_report(save("preparation", {**record.data, "done": len(completed) == len(tasks),
                                                        "completed": sorted(completed)}, record))
    data = payload()
    company, role = value(data, "company", 120), value(data, "role", 100)
    if role not in ROLES:
        abort(400, "Select an available role.")
    return make_plan(company, role)


@api.get("/companies")
def companies():
    return jsonify([{"id": identifier, **data} for identifier, data in COMPANIES.items()])


@api.post("/companies/<identifier>/prepare")
@private
def company_plan(identifier):
    company = COMPANIES.get(identifier)
    if not company:
        abort(404, "This company is unavailable.")
    role = value(payload(), "role", 100)
    if role not in ROLES:
        abort(400, "Select an available role.")
    return make_plan(company["name"], role, identifier)


def make_plan(company, role, identifier=None):
    if identifier is None:
        identifier = next((key for key, entry in COMPANIES.items()
                           if entry["name"].casefold() == company.casefold()), None)
    known = {skill["name"].casefold() for skill in skills() if skill["status"] == "Verified"}
    gaps = [skill for skill in ROLES[role] if skill.casefold() not in known]
    tasks = [
        f"Explain a project that demonstrates {ROLES[role][0]}.",
        "Describe a situation where you acted on difficult feedback.",
        "A 40-minute process takes 25 percent less time after an improvement. Calculate the new duration.",
        "Review the company's official careers page and write down two questions."
    ]
    if identifier:
        tasks.append(COMPANIES[identifier]["practice"])
    tools = preparation_tools(role, identifier, gaps)
    first = next((tool for tool in tools if tool["priority"] == "Practice next"), tools[0])
    tasks.append(f"Practice with {first['name']}. {first['practice']}")
    if identifier:
        ecosystem = tools[-1]
        tasks.append(f"Explore {ecosystem['name']}. {ecosystem['practice']}")
    return preparation_report(save("preparation", {"company": company, "role": role, "done": False,
                                                    "tasks": tasks, "completed": [], "company_id": identifier, "gaps": gaps}))


def preparation_report(plan):
    identifier = plan.get("company_id")
    if not identifier:
        identifier = next((key for key, entry in COMPANIES.items()
                           if entry["name"].casefold() == plan["company"].casefold()), None)
    return {**plan, "tools": preparation_tools(plan["role"], identifier, plan.get("gaps", []))}


@api.get("/dashboard")
@private
def dashboard():
    return {"skills": skills(), "resumes": listing("resume")[:1], "analyses": listing("analysis")[:1],
            "roadmaps": listing("roadmap")[:1], "interviews": listing("interview")[:3],
            "assessments": [item for item in listing("assessment") if "score" in item][:3]}
