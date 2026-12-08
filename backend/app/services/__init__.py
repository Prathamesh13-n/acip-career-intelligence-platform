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
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    output = BytesIO()
    styles = getSampleStyleSheet()
    styles["Heading2"].textColor = colors.HexColor(
        "#168C86" if resume.get("template") == "Modern" else "#172B4D"
    )
    blocks = [Paragraph(escape(resume["name"]), styles["Title"])]
    for key, label in RESUME_FIELDS.items():
        value = resume.get(key)
        if not value or key == "name":
            continue
        if key != "contact":
            blocks.append(Paragraph(label, styles["Heading2"]))
        blocks.append(Paragraph(escape(value).replace("\n", "<br/>"), styles["BodyText"]))
    SimpleDocTemplate(output).build(blocks)
    output.seek(0)
    return output


def analysis_pdf(analysis):
    score = analysis.get("score")
    return to_pdf({
        "name": "ACIP ATS Compatibility Report",
        "summary": (f"Estimated keyword compatibility: {score}%." if score is not None else
                    "Estimated keyword compatibility: unavailable.") + " Employers may use different screening criteria.",
        "skills": "Matched: " + (", ".join(analysis["matched"]) or "None") + "\n"
                  "Missing: " + (", ".join(analysis["missing"]) or "None"),
        "objective": "\n".join(analysis["suggestions"]),
    })
