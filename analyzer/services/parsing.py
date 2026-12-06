"""Extract selectable text from PDF and DOCX resumes."""
from io import BytesIO
from pathlib import Path

import pymupdf
from docx import Document

SUPPORTED_EXTENSIONS = {"pdf", "docx"}


def extension_of(filename):
    name = Path(filename or "").name.lower()
    if "." not in name:
        return ""
    return name.rsplit(".", 1)[-1]


def extract_resume_text(file_bytes, filename):
    """Return the text of a PDF or DOCX file.

    Raises ValueError when the type is unsupported or the container is invalid.
    """
    if not file_bytes:
        raise ValueError("The resume file is empty.")

    extension = extension_of(filename)
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX files are supported.")

    if extension == "pdf":
        if not file_bytes.startswith(b"%PDF"):
            raise ValueError("That file is not a valid PDF.")
        document = pymupdf.open(stream=file_bytes, filetype="pdf")
        try:
            return "\n".join(page.get_text() for page in document).strip()
        finally:
            document.close()

    if not file_bytes.startswith(b"PK"):
        raise ValueError("That file is not a valid DOCX.")

    try:
        document = Document(BytesIO(file_bytes))
    except Exception as exc:
        raise ValueError("That file is not a valid DOCX.") from exc

    parts = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(part.strip() for part in parts if part and part.strip()).strip()
