from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
MEDIA = ROOT / "documentation" / "screenshots"
OUTPUT = ROOT / "documentation" / "reports" / "ACIP-Project-Presentation.pptx"

NAVY = RGBColor.from_string("172B4D")
TEAL = RGBColor.from_string("168C86")
MUTED = RGBColor.from_string("56677D")
BG = RGBColor.from_string("F5F7FA")
WHITE = RGBColor.from_string("FFFFFF")
LINE = RGBColor.from_string("DEE7F0")

deck = Presentation()
deck.slide_width = Inches(13.33)
deck.slide_height = Inches(7.5)


def rect(slide, x, y, width, height, fill, border=None):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(width), Inches(height))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if border:
        shape.line.color.rgb = border
    else:
        shape.line.fill.background()
    return shape


def text(slide, content, x, y, width, height, size, color=NAVY, bold=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = Pt(0)
    frame.margin_right = Pt(0)
    p = frame.paragraphs[0]
    p.text = content
    p.font.name = "Aptos"
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color


def slide(label, title):
    page = deck.slides.add_slide(deck.slide_layouts[6])
    page.background.fill.solid()
    page.background.fill.fore_color.rgb = BG
    rect(page, 0.62, 0.59, 0.46, 0.05, TEAL)
    text(page, label.upper(), 1.18, 0.43, 10, 0.38, 13, TEAL, True)
    text(page, title, 0.65, 0.95, 12.02, 0.8, 36, NAVY, True)
    rect(page, 0.65, 6.95, 12.02, 0.012, LINE)
    text(page, "ACIP · B.Tech Computer Science Major Project", 0.65, 7.06, 8, 0.3, 11, MUTED)
    text(page, str(len(deck.slides)).zfill(2), 12.04, 7.06, 0.55, 0.3, 11, MUTED)
    return page


def cards(page, entries):
    gap = 0.20
    width = (12.02 - gap * (len(entries) - 1)) / len(entries)
    for index, (heading, body) in enumerate(entries):
        x = 0.65 + index * (width + gap)
        rect(page, x, 2.15, width, 3.95, WHITE, LINE)
        rect(page, x + 0.27, 2.46, 0.28, 0.06, TEAL)
        text(page, heading, x + 0.27, 2.75, width - 0.54, 0.85, 23, NAVY, True)
        text(page, body, x + 0.27, 3.78, width - 0.54, 1.86, 17, MUTED)


page = deck.slides.add_slide(deck.slide_layouts[6])
page.background.fill.solid()
page.background.fill.fore_color.rgb = NAVY
rect(page, 0.80, 1.21, 0.63, 0.09, TEAL)
text(page, "B.TECH COMPUTER SCIENCE · MAJOR PROJECT", 0.80, 1.47, 10, 0.4, 16, WHITE, True)
text(page, "ACIP", 0.73, 2.05, 12, 1.45, 86, WHITE, True)
text(page, "AI Career Intelligence & Cloud-Based Job Readiness Platform", 0.83, 3.73, 10.6, 1.0, 35, WHITE)
text(page, "From Resume Creation to Verified Career Readiness", 0.84, 5.86, 11, 0.54, 20, RGBColor.from_string("AFE4DB"))

page = slide("Problem and objective", "A resume starts the career readiness workflow")
cards(page, [("Candidate claims", "Create a resume, identify a target role and compare the resume against a real job description."),
             ("Demonstrated skills", "Record dated skill evidence through practical assessments, mock interviews and project reflection."),
             ("Next steps", "Turn evidence gaps into learning tasks. Explore related roles and track applications.")])

page = slide("Architecture", "React, Flask and persistent services")
cards(page, [("React workspace", "React Router provides sixteen destinations. Fetch connects forms and dashboards to the Flask API."),
             ("Flask + SQLAlchemy", "Signed sessions and scoped queries protect candidate records. SQLite supports local and single-container runs. Kubernetes uses MySQL."),
             ("Cloud services", "MinIO holds project files and resumes. Prometheus scrapes the API and Grafana displays service metrics.")])

page = slide("User experience", "One workspace from resume to application")
page.shapes.add_picture(str(MEDIA / "acip-desktop.png"), Inches(0.65), Inches(1.80), width=Inches(7.0))
text(page, "Candidate dashboard", 8.0, 2.12, 4.50, 0.60, 25, NAVY, True)
text(page, "The Overview surfaces target role, ATS estimates, practical evidence and upcoming learning tasks. The same workspace adapts to mobile navigation.",
     8.0, 3.03, 4.45, 2.20, 20, MUTED)

page = slide("Data and evidence", "Keep unassessed claims distinct from proof")
cards(page, [("Self-reported skill", "A saved resume creates a skills profile. An unevaluated claim remains unscored."),
             ("Practical assessment", "The SQL exercise runs one read-only query against isolated fixtures. A full pass earns Verified for that exercise."),
             ("Evidence history", "The Digital Twin records rubric results, practical scores, dates and confidence. Repeat assessments show progress.")])

page = slide("Career intelligence", "Prepare for a specific role and company")
cards(page, [("Interviews", "Technical and HR sessions adapt follow-up questions to rubric gaps. Optional local model coaching adds written feedback."),
             ("Portfolio", "GitHub public repository analysis samples documentation, source and tests. Candidates explain the contribution in their own words."),
             ("Role planning", "Roadmaps prioritize evidence gaps. The public jobs feed links to Remotive. Company prep links to employer hiring guides.")])

page = slide("Deployment demonstration", "Observe the system during a restart")
cards(page, [("Docker Compose", "Launch one ACIP container with the React build and Flask. Save a resume and upload project evidence to its persistent volume."),
             ("Monitoring", "Check Prometheus targets and the Grafana dashboard for request rate, response time, CPU and memory."),
             ("Minikube", "Apply deployments and persistent volume claims. Restart the app and reopen candidate data through the service.")])

page = slide("Demo sequence", "Take one account through the full workflow")
cards(page, [("1. Build and compare", "Register, set a target role, create a resume, export PDF and download the ATS comparison."),
             ("2. Practice and prove", "Pass the SQL assessment, inspect the Digital Twin and answer an adaptive mock interview."),
             ("3. Plan and apply", "Review a GitHub project, create a roadmap, check company practice progress and save a listing.")])

page = slide("Evaluation", "Where the evidence comes from")
cards(page, [("Automated checks", "Backend integration tests cover ownership, documents, evidence, SQL, migration, OAuth state handling, jobs and preparation."),
             ("External setup", "A real GitHub OAuth grant needs OAuth app credentials. Optional AI uses a configured model endpoint or locally installed embeddings."),
             ("Scope", "ATS and rubric scores are platform estimates. Company prompts are for practice. Repository evidence supports candidate reflection.")])

deck.core_properties.title = "ACIP — AI Career Intelligence & Cloud-Based Job Readiness Platform"
deck.core_properties.subject = "B.Tech Computer Science major project demonstration"
deck.save(OUTPUT)
print(OUTPUT)
