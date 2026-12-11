from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import BadZipFile, ZipFile


RESUME_FIELDS = {
    "name": "Full name", "contact": "Contact details", "summary": "Professional summary",
    "objective": "Career objective", "experience": "Experience", "education": "Education",
    "skills": "Skills", "projects": "Projects", "certifications": "Certifications",
    "achievements": "Achievements",
}


def extract(upload):
    content = upload.read()
    name = upload.filename.lower()
    if name.endswith(".pdf"):
        import pymupdf
        with pymupdf.open(stream=content, filetype="pdf") as pdf:
            if pdf.is_encrypted or len(pdf) > 40:
                raise ValueError("Use an unlocked PDF with no more than 40 pages.")
            return "\n".join(page.get_text() for page in pdf)
    if name.endswith(".docx"):
        from docx import Document
        from lxml.etree import XMLSyntaxError
        try:
            with ZipFile(BytesIO(content)) as archive:
                if sum(file.file_size for file in archive.infolist()) > 20 * 1024 * 1024:
                    raise ValueError("The expanded document is too large.")
            doc = Document(BytesIO(content))
        except (BadZipFile, XMLSyntaxError) as error:
            raise ValueError("This DOCX file could not be read.") from error
        return "\n".join([p.text for p in doc.paragraphs] + [
            cell.text for table in doc.tables for row in table.rows for cell in row.cells
        ])
    raise ValueError("Choose a PDF or DOCX file.")


def to_pdf(resume):
    sections = [("" if key == "contact" else label, resume[key])
                for key, label in RESUME_FIELDS.items() if key != "name" and resume.get(key)]
    return render_pdf(resume["name"], sections, resume.get("template"))


def render_pdf(title, sections, template=None):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    output = BytesIO()
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = colors.HexColor(
        "#168C86" if template == "Modern" else "#172B4D"
    )
    blocks = [Paragraph(escape(title), styles["Title"])]
    for label, value in sections:
        if label:
            blocks.append(Paragraph(escape(label), styles["Heading2"]))
        blocks.append(Paragraph(escape(value).replace("\n", "<br/>"), styles["BodyText"]))
    SimpleDocTemplate(output).build(blocks)
    output.seek(0)
    return output


def analysis_pdf(analysis):
    from ..ai import ats_report

    analysis = ats_report(analysis)
    score = analysis.get("score")
    matched = analysis["matched"]
    missing = analysis["missing"]
    summary = (f"{score}% estimated compatibility. {len(matched)} of {analysis['required_count']} "
               "job description terms appear in the resume." if score is not None else
               "Compatibility is unavailable because no comparison terms were extracted.")
    sections = [
        ("Score breakdown", summary + " Employers may use different screening criteria."),
        ("How the score is calculated",
         "Matched terms divided by extracted terms, multiplied by 100 and rounded. "
         "Matching ignores case and uses extracted skills or job description keywords. "
         "The result measures keyword overlap."),
        ("Matched terms", ", ".join(matched) or "None identified."),
        ("Missing terms", ", ".join(missing) or "None identified."),
    ]
    if analysis.get("semantic") is not None:
        sections.append(("Semantic similarity", f"{analysis['semantic']}% based on local text embeddings."))
    if details := analysis.get("details"):
        priorities = details["priorities"]
        sections.append(("Requirement priorities", "\n".join(
            f"{label.title()}: {sum(priorities.get(term) == label for term in matched)} matched; "
            f"missing: {', '.join(term for term in missing if priorities.get(term) == label) or 'none'}."
            for label in ("required", "preferred", "unclassified")
        )))
        if details["evidence"]:
            sections.append(("Resume evidence", "\n".join(
                f"{term}: {snippet['before']}{snippet['match']}{snippet['after']}"
                for term, snippet in details["evidence"].items()
            )))
    if analysis["suggestions"]:
        sections.append(("Resume review", "\n".join(analysis["suggestions"])))
    if analysis["next_steps"]:
        sections.append(("Practice and evidence checklist", "\n".join(
            f"{item['term']}: {item['practice']}" for item in analysis["next_steps"]
        )))
    return render_pdf("ACIP ATS Compatibility Report", sections)
