from io import BytesIO

from django.core.files.storage import default_storage
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader


MAX_CV_TEXT_CHARS = 100000


def extract_revision_text(revision) -> str:
    if not revision.cv_file_path:
        return ""
    with default_storage.open(revision.cv_file_path, "rb") as cv_file:
        content = cv_file.read()
    if revision.cv_file_path.lower().endswith(".pdf"):
        text = "\n".join(page.extract_text() or "" for page in PdfReader(BytesIO(content)).pages)
    elif revision.cv_file_path.lower().endswith(".docx"):
        document = Document(BytesIO(content))
        blocks = []
        for child in document._element.body.iterchildren():
            if child.tag.endswith("}p"):
                blocks.append(Paragraph(child, document).text)
            elif child.tag.endswith("}tbl"):
                table = Table(child, document)
                blocks.append("\n".join(" | ".join(cell.text for cell in row.cells) for row in table.rows))
        text = "\n".join(blocks)
    else:
        raise ValueError("El formato del CV no es compatible.")
    text = text.strip()
    if len(text) > MAX_CV_TEXT_CHARS:
        raise ValueError("El CV supera el límite de lectura verificable.")
    return text
