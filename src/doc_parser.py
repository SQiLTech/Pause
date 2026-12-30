"""In-memory PDF and DOCX text extractor for Pause.

Uploaded resume files are read from raw bytes in memory and never written to
disk or stored in a database, preserving candidate privacy and copyright safety.
"""

import io
from docx import Document
from pypdf import PdfReader

def extract_text_from_upload(filename: str, raw_bytes: bytes) -> str:
    """Extract plain text from an uploaded .pdf, .docx, or .txt file in RAM."""
    low = filename.lower()
    if low.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if low.endswith(".docx"):
        doc = Document(io.BytesIO(raw_bytes))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    if low.endswith(".txt") or low.endswith(".md"):
        return raw_bytes.decode("utf-8", errors="ignore").strip()
    raise ValueError("Unsupported file format. Please upload a .pdf, .docx, or .txt resume.")
