"""
Resume Parser — extracts raw text from PDF, DOCX, and TXT files.
"""
import os
import pdfplumber
from docx import Document


def extract_text(file_path: str) -> str:
    """
    Extract text from a resume file.
    Supports: .pdf, .docx, .txt
    Returns empty string on failure.
    """
    ext = os.path.splitext(file_path)[1].lower()

    try:
        if ext == ".pdf":
            return _extract_pdf(file_path)
        elif ext == ".docx":
            return _extract_docx(file_path)
        elif ext == ".txt":
            return _extract_txt(file_path)
        else:
            print(f"[Parser] Unsupported file type: {ext}")
            return ""
    except Exception as e:
        print(f"[Parser] Error extracting text from {file_path}: {e}")
        return ""


def _extract_pdf(file_path: str) -> str:
    """Extract text from PDF using pdfplumber."""
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def _extract_docx(file_path: str) -> str:
    """Extract text from DOCX using python-docx."""
    doc = Document(file_path)
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)


def _extract_txt(file_path: str) -> str:
    """Extract text from plain text file."""
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()
