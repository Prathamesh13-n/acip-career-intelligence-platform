import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pymupdf
from docx import Document

from app import create_app
from app.migrations import upgrade
from app.models import Record, db
from app.models.candidate import SchemaVersion
from app.services.career import normalize


class CandidateFlow(TestCase):
    def setUp(self):
        files = self.enterContext(TemporaryDirectory())
        self.login_log = Path(files) / "login-events.jsonl"
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://",
                               "ACIP_FILE_DIRECTORY": files, "ACIP_LOGIN_LOG": self.login_log})
        self.client = self.app.test_client()
        with self.app.app_context():
            self.addCleanup(db.engine.dispose)
        self.account = {"name": "Test Candidate", "email": "candidate@example.test", "password": "career-readiness"}
        self.assertEqual(self.client.post("/api/auth/register", json=self.account).status_code, 201)

    def request(self, path, method="GET", data=None, status=200):
        response = self.client.open("/api" + path, method=method, json=data)
        self.assertEqual(response.status_code, status, response.get_data(as_text=True))
        return response.get_json()

    def test_resume_friendliness_without_job_description(self):
        fields = {
            "name": "Test Candidate",
            "contact": "candidate@example.test",
            "experience": "Built a reporting workflow and measured query performance across three teams.",
            "skills": "Python and SQL",
            "education": "Bachelor of Science",
        }
        saved = self.request("/resumes", "POST", fields)
        report = self.request(f"/resumes/{saved['id']}/friendliness", "POST", {})
        self.assertEqual(report["score"], 100)
        self.assertTrue(all(check["passed"] for check in report["checks"]))
        report = self.request("/resumes/friendliness", "POST", {"resume": "Python developer"})
        self.assertEqual(report["score"], 0)
        self.assertEqual(sum(check["points"] for check in report["checks"]), 100)
        self.request("/resumes/friendliness", "POST", {"resume": " "}, 400)

    def test_resume_ats_and_document_uploads(self):
        resume = self.request("/resumes", "POST", {"name": "Test Candidate", "skills": "Python, Git"})
        identifier = resume["id"]
        analysis = self.request(f"/resumes/{identifier}/analyze", "POST", {"description": "Python and SQL"})
        self.assertEqual(analysis["score"], 50)
        self.assertEqual(analysis["missing"], ["SQL"])
        self.assertEqual(analysis["required_count"], 2)
        self.assertEqual(analysis["next_steps"][0]["term"], "SQL")
        report = self.client.post("/api/analyses/" + analysis["id"] + "/download")
        self.assertEqual(report.status_code, 200)
        with pymupdf.open(stream=report.data, filetype="pdf") as pdf:
            text = "\n".join(page.get_text() for page in pdf)
        self.assertIn("1 of 2", text)
        self.assertIn("Practice and evidence checklist", text)
        self.assertIn("Requirement priorities", text)
        self.assertIn("Resume evidence", text)
        self.assertIsNone(self.request("/twin")["skills"][0]["score"])
        response = self.client.post(f"/api/resumes/{identifier}/download")
        self.assertTrue(response.data.startswith(b"%PDF"))
        pdf = self.client.post("/api/resumes/upload", data={"file": (BytesIO(response.data), "resume.pdf")})
        self.assertIn("Python", pdf.json["text"])
        doc = Document()
        doc.add_paragraph("Education and skills")
        file = BytesIO()
        doc.save(file)
        file.seek(0)
        docx = self.client.post("/api/resumes/upload", data={"file": (file, "resume.docx")})
        self.assertEqual(docx.json["text"], "Education and skills")
        self.assertFalse(docx.json["truncated"])
        with pymupdf.open() as blank:
            blank.new_page()
            unreadable = self.client.post("/api/resumes/upload", data={
                "file": (BytesIO(blank.tobytes()), "no-text.pdf"),
            })
        self.assertEqual(unreadable.status_code, 400)
        self.assertIn("No readable text", unreadable.json["error"])
        download = self.client.get("/api/files/" + docx.json["file_id"])
        self.assertTrue(download.data.startswith(b"PK"))
        invalid = self.client.post("/api/resumes/upload", data={"file": (BytesIO(b"broken"), "invalid.docx")})
        self.assertEqual(invalid.status_code, 400)

    def test_resume_comparisons_distinguish_missing_technologies(self):
        job = {"description": "Required skills: Python, Flask, PostgreSQL, Docker, Great Expectations."}
        partial = self.request("/resumes", "POST", {"name": "Partial", "skills": "Python, Docker"})
        full = self.request("/resumes", "POST", {
            "name": "Full", "skills": "Python, Flask, Postgres, Docker, Great Expectations",
        })
        partial_report = self.request(f"/resumes/{partial['id']}/analyze", "POST", job)
        full_report = self.request(f"/resumes/{full['id']}/analyze", "POST", job)
        self.assertEqual(partial_report["score"], 40)
        self.assertEqual(partial_report["missing"], ["Flask", "great expectations", "PostgreSQL"])
        self.assertEqual(full_report["score"], 100)
        self.assertEqual(full_report["required_count"], 5)

    def test_ats_priorities_evidence_and_side_by_side(self):
        description = ("Required skills:\n- Python\n- SQL\n- Great Expectations\n"
                       "Preferred skills: Docker\nResponsibilities:\nUse Git.")
        first = "Projects: Developed a Python tool and used Git."
        second = "Skills: Python, SQL, Great Expectations and Docker"
        report = self.request("/resumes/analyze", "POST", {"resume": first, "description": description})
        self.assertEqual(report["details"]["priorities"], {
            "Docker": "preferred", "Git": "unclassified", "great expectations": "required",
            "Python": "required", "SQL": "required",
        })
        self.assertEqual(report["details"]["evidence"]["Python"]["match"], "Python")
        self.assertEqual(self.request("/analyses")[0]["details"], report["details"])
        comparison = self.request("/analyses/compare", "POST", {
            "first": {"resume": first}, "second": {"resume": second}, "description": description,
        })
        self.assertEqual((comparison["first"]["score"], comparison["second"]["score"]), (40, 80))
        self.assertEqual(comparison["gained"], ["Docker", "great expectations", "SQL"])
        self.assertEqual(comparison["lost"], ["Git"])

    def test_evidence_interview_and_roadmap(self):
        assessment = self.request("/verification/generate", "POST", {"skill": "SQL"})
        self.assertEqual(self.request("/twin")["skills"][0]["status"], "Assessment Incomplete")
        result = self.request("/verification/submit", "POST", {
            "id": assessment["id"], "answer": "LEFT JOIN customers to orders, GROUP BY customer, COUNT order IDs.",
        })
        self.assertEqual(result["status"], "Partially Verified")
        self.assertEqual(self.request("/twin")["skills"][0]["score"], 100)
        self.request("/verification/submit", "POST", {"id": assessment["id"], "answer": "Retry"}, 409)
        interview = self.request("/interviews/start", "POST", {"role": "Python Developer", "style": "HR"})
        path = f"/interviews/{interview['id']}/answer"
        self.assertIn(interview["question_count"], (5, 6))
        self.assertNotIn("question_plan", interview)
        retry_path = f"/interviews/{interview['id']}/retry/0"
        self.request(retry_path, "POST", {"answer": "Try again early."}, 409)
        for index in range(interview["question_count"]):
            report = self.request(path, "POST", {"answer": "I took action and reviewed the result."})
            self.assertEqual(report["complete"], index + 1 == interview["question_count"])
        self.assertIsNone(report.get("question"))
        self.assertEqual(len({answer["question"] for answer in report["answers"]}), interview["question_count"])
        self.assertTrue(all(answer["sample_answer"] for answer in report["answers"]))
        report_path = f"/interviews/{interview['id']}/report"
        self.assertEqual(self.request(report_path), report)
        self.assertEqual(self.request("/interviews")[0], report)
        original = report["answers"][0]
        retry_text = ", ".join(original["covered"] + original["missing"])
        retry = self.request(retry_path, "POST", {"answer": retry_text})
        self.assertEqual(retry["score"], 100)
        self.assertEqual(self.request(report_path)["answers"][0], original | {"retry": retry})
        self.assertEqual(self.request("/interviews")[0], report)
        self.request(f"/interviews/{interview['id']}/retry/99", "POST", {"answer": retry_text}, 404)
        plan = self.request("/roadmaps/generate", "POST", {"role": "Python Developer"})
        self.assertEqual(plan["tasks"][-1]["skill"], "SQL")
        updated = self.request("/roadmaps/" + plan["id"], "PATCH", {"index": 0, "done": True})
        self.assertTrue(updated["tasks"][0]["done"])

    def test_projects_preparation_and_tracking(self):
        project = self.request("/projects", "POST", {
            "url": "https://github.com/example/project", "explanation": "I wrote the integration tests.",
        })
        with patch("app.routes.review_repository", return_value={"language": "Python", "tests": ["tests/test_api.py"]}):
            result = self.request("/projects/" + project["id"] + "/analyze", "POST")
        self.assertEqual(result["review"]["tests"], ["tests/test_api.py"])
        prep = self.request("/preparation", "POST", {"company": "Example", "role": "Cloud Engineer"})
        self.assertTrue(self.request("/preparation/" + prep["id"], "PATCH", {"done": True})["done"])
        record = self.request("/applications", "POST", {"company": "Example", "role": "Analyst", "status": "Saved"})
        self.assertEqual(self.request("/applications/" + record["id"], "PATCH", {"status": "Applied"})["status"], "Applied")
        self.assertEqual(self.request("/applications")[0]["status"], "Applied")

    def test_repeat_interviews_rotate_questions(self):
        for style in ("Technical", "HR"):
            with self.subTest(style=style):
                settings = {"role": "Data Analyst", "style": style}
                first = self.request("/interviews/start", "POST", settings)
                first_followup = self.request(f"/interviews/{first['id']}/answer", "POST",
                                              {"answer": "I would review the situation carefully."})
                second = self.request("/interviews/start", "POST", settings)
                self.assertNotEqual(first["question"], second["question"])
                path = f"/interviews/{second['id']}/answer"
                followup = self.request(path, "POST", {"answer": "I would review the situation carefully."})
                another = self.request(path, "POST", {"answer": "I would review the situation carefully."})
                self.assertNotEqual(first_followup["question"], followup["question"])
                self.assertEqual(len({second["question"], followup["question"], another["question"]}), 3)
                for _ in range(second["question_count"] - 2):
                    report = self.request(path, "POST", {"answer": "I would test the result."})
                self.assertTrue(report["complete"])
                self.assertEqual(len(report["answers"]), second["question_count"])

    def test_company_tool_report_is_specific_and_survives_progress_updates(self):
        plan = self.request("/companies/microsoft/prepare", "POST", {"role": "Data Analyst"})
        self.assertIn("Power BI and Azure SQL", [tool["name"] for tool in plan["tools"]])
        self.assertTrue(all(tool["practice"] for tool in plan["tools"]))
        updated = self.request(f"/preparation/{plan['id']}", "PATCH", {"index": 0, "done": True})
        self.assertEqual(updated["tools"], plan["tools"])
        manual = self.request("/preparation", "POST", {"company": "Google", "role": "Cloud Engineer"})
        self.assertIn("Google Kubernetes Engine and Cloud Monitoring", [tool["name"] for tool in manual["tools"]])
        custom = self.request("/preparation", "POST", {"company": "Example", "role": "Backend Developer"})
        self.assertFalse(any(tool["priority"] == "Company ecosystem" for tool in custom["tools"]))

    def test_private_records_and_account_deletion(self):
        resume = self.request("/resumes", "POST", {"name": "Test Candidate"})
        self.request("/auth/logout", "POST")
        self.request("/resumes", status=401)
        self.request("/auth/register", "POST", {**self.account, "email": "another@example.test"}, 201)
        self.request("/resumes/" + resume["id"], status=404)
        self.request("/auth/logout", "POST")
        self.request("/auth/login", "POST", {key: self.account[key] for key in ("email", "password")})
        self.request("/auth/me", "DELETE")
        self.request("/auth/me", status=401)
        self.request("/auth/login", "POST", {key: self.account[key] for key in ("email", "password")}, 401)

    def test_login_log_records_registrations_and_successful_sign_ins(self):
        credentials = {key: self.account[key] for key in ("email", "password")}
        registration = json.loads(self.login_log.read_text())
        self.assertEqual(registration["event"], "registration")
        self.assertEqual(registration["name_prefix"], "Test")
        self.request("/auth/register", "POST", self.account, 409)
        self.request("/auth/login", "POST", {**credentials, "password": "incorrect-password"}, 401)
        self.assertEqual(len(self.login_log.read_text().splitlines()), 1)
        for name in ("Aarav", "Amy", "Jo", "A"):
            self.request("/auth/me", "PATCH", {"name": name})
            self.request("/auth/login", "POST", credentials)
        events = [json.loads(line) for line in self.login_log.read_text().splitlines()[1:]]
        self.assertEqual([item["name_prefix"] for item in events], ["Aara", "Am", "Jo", "A"])
        for event in events:
            self.assertEqual(set(event), {"event", "timestamp", "name_prefix", "email_prefix"})
            self.assertEqual(event["event"], "login")
            self.assertEqual(event["email_prefix"], "can")
        summary = self.app.test_cli_runner().invoke(args=["users-summary"])
        self.assertEqual(summary.exit_code, 0)
        self.assertEqual(json.loads(summary.output), {
            "registered_accounts": 1, "accounts": [{"name_prefix": "A", "email_prefix": "can"}],
        })

    def test_practical_sql_and_invalid_submissions(self):
        attempt = self.request("/verification/generate", "POST", {"skill": "SQL", "mode": "Practical"})
        result = self.request("/verification/submit", "POST", {
            "id": attempt["id"], "answer": (
                "SELECT customers.id AS customer_id, COUNT(orders.id) AS order_count "
                "FROM customers LEFT JOIN orders ON customers.id = orders.customer_id "
                "GROUP BY customers.id ORDER BY customers.id"
            ),
        })
        self.assertEqual(result["status"], "Verified")
        self.assertEqual(result["score"], 100)
        another = self.request("/verification/generate", "POST", {"skill": "SQL", "mode": "Practical"})
        rejected = self.request("/verification/submit", "POST", {"id": another["id"], "answer": "SELECT 1"})
        self.assertEqual(rejected["score"], 0)

    def test_practical_data_exercises(self):
        cases = {
            "Statistics": {"mean": 5, "median": 3, "range": 7, "sample_size": 5},
            "Excel": {"east_total": 175, "west_total": 80, "closed_count": 3, "closed_average": 85},
            "Python": {"valid_rows": 3, "rejected_rows": 3, "sales_total": 80.5},
        }
        self.assertTrue(cases.keys() <= set(self.request("/catalog")["practical"]))
        for skill, expected in cases.items():
            with self.subTest(skill=skill):
                attempt = self.request("/verification/generate", "POST", {"skill": skill, "mode": "Practical"})
                self.request("/verification/submit", "POST", {"id": attempt["id"], "answer": "not JSON"}, 400)
                result = self.request("/verification/submit", "POST", {
                    "id": attempt["id"], "answer": json.dumps(expected),
                })
                self.assertEqual(result["score"], 100)
                self.assertEqual(result["status"], "Verified")
                self.assertEqual(result["method"], "Dataset exercise")
        attempt = self.request("/verification/generate", "POST", {"skill": "Statistics", "mode": "Practical"})
        result = self.request("/verification/submit", "POST", {
            "id": attempt["id"], "answer": json.dumps({**cases["Statistics"], "range": 0}),
        })
        self.assertEqual(result["score"], 75)
        self.assertEqual(result["missing"], ["range"])
        self.assertEqual(result["status"], "Partially Verified")
        stats = next(item for item in self.request("/twin")["skills"] if item["name"] == "Statistics")
        self.assertEqual((stats["score"], stats["source"]), (75, "Dataset exercise"))

    def test_legacy_migration_preserves_id_and_is_idempotent(self):
        user = self.request("/auth/me")
        identifier = "abc-example"
        with self.app.app_context():
            db.session.delete(db.session.get(SchemaVersion, 1))
            db.session.add(Record(id=identifier, kind="resume", user_id=user["id"], data={"name": "Old Resume"}))
            db.session.commit()
            upgrade()
            upgrade()
        self.assertEqual(self.request("/resumes/" + identifier)["name"], "Old Resume")
        self.assertEqual(len(self.request("/resumes")), 1)

    def test_jobs_and_company_preparation(self):
        job = normalize({"id": 8, "url": "https://remotive.com/remote-jobs/software-dev/backend-8",
                         "title": "Backend Developer", "company_name": "Example",
                         "candidate_required_location": "India", "description": "<p>Python and SQL</p>"})
        with patch("app.services.career.load_listings", return_value=([job], False)), \
             patch("app.routes.load_listings", return_value=([job], False)):
            self.assertEqual(self.request("/jobs/search?q=python&location=India")["jobs"][0]["source"], "Remotive")
            first = self.request("/jobs/save", "POST", {"id": job["id"]})
            second = self.request("/jobs/save", "POST", {"id": job["id"]})
            self.assertEqual(first["id"], second["id"])
        plan = self.request("/companies/amazon/prepare", "POST", {"role": "Cloud Engineer"})
        checked = self.request("/preparation/" + plan["id"], "PATCH", {"index": 0, "done": True})
        self.assertEqual(checked["completed"], [0])
        self.assertFalse(checked["done"])

    def test_oauth_state_and_identity(self):
        config = {"client_id": "example", "client_secret": "secret",
                  "redirect_uri": "http://localhost/api/github/callback"}
        with patch("app.routes.oauth_config", return_value=config):
            connection = self.client.get("/api/github/connect")
            self.assertIn("code_challenge_method=S256", connection.location)
            with self.client.session_transaction() as session:
                state = session["github_oauth"]["state"]
            with patch("app.routes.oauth_identity", return_value={"login": "candidate", "github_id": "42"}) as exchange:
                callback = self.client.get(f"/api/github/callback?code=sample&state={state}")
                self.assertEqual(callback.location, "/projects?github=connected")
                self.client.get(f"/api/github/callback?code=sample&state={state}")
                exchange.assert_called_once()
            self.assertEqual(self.request("/github/status")["login"], "candidate")
            self.assertIsNone(self.request("/github/status", "DELETE")["login"])
