"""
NLP Extractor — uses spaCy NER + regex to extract structured data from resume text.
"""
import re
from core.models import get_nlp


def extract_info(text: str) -> dict:
    """
    Extract structured information from resume text.
    Returns dict with: name, email, phone, experience_years, education,
                       skills, organizations
    """
    nlp = get_nlp()
    doc = nlp(text)

    return {
        "name": _extract_name(doc),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "experience_years": _extract_experience(text),
        "education": _extract_education(text),
        "skills": _extract_skills(text),
        "organizations": _extract_organizations(doc),
    }


def _extract_name(doc) -> str:
    """Extract person name using spaCy NER."""
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            return ent.text.strip()
    return ""


def _extract_email(text: str) -> str:
    """Extract email using regex."""
    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    match = re.search(pattern, text)
    return match.group(0) if match else ""


def _extract_phone(text: str) -> str:
    """Extract phone number using regex."""
    patterns = [
        r"\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}",
        r"\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}",
        r"\d{10,12}",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            phone = match.group(0).strip()
            # Verify it looks like a real phone number (at least 7 digits)
            digits = re.sub(r"\D", "", phone)
            if len(digits) >= 7:
                return phone
    return ""


def _extract_experience(text: str) -> int:
    """Extract years of experience using regex patterns."""
    patterns = [
        r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:of)?\s*(?:experience|exp)",
        r"experience\s*(?:of)?\s*(\d+)\+?\s*(?:years?|yrs?)",
        r"(\d+)\+?\s*(?:years?|yrs?)\s*(?:in|of)\s*(?:work|professional|industry)",
    ]
    max_exp = 0
    text_lower = text.lower()
    for pattern in patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            years = int(match)
            if 0 < years < 50:  # Sanity check
                max_exp = max(max_exp, years)
    return max_exp


def _extract_education(text: str) -> str:
    """Extract highest education level."""
    text_lower = text.lower()
    # Check from highest to lowest
    education_levels = [
        ("phd", "phd"),
        ("ph.d", "phd"),
        ("doctorate", "phd"),
        ("master", "master's"),
        ("m.s.", "master's"),
        ("m.sc", "master's"),
        ("mba", "master's"),
        ("m.tech", "master's"),
        ("m.e.", "master's"),
        ("bachelor", "bachelor's"),
        ("b.s.", "bachelor's"),
        ("b.sc", "bachelor's"),
        ("b.tech", "bachelor's"),
        ("b.e.", "bachelor's"),
        ("b.a.", "bachelor's"),
        ("undergraduate", "bachelor's"),
        ("diploma", "diploma"),
        ("associate", "associate"),
        ("high school", "high school"),
    ]
    for keyword, level in education_levels:
        if keyword in text_lower:
            return level
    return ""


def _extract_skills(text: str) -> list[str]:
    """Minimal skill match for NLP fallback path (LLM is the primary extractor)."""
    _FALLBACK_SKILLS = [
        "python", "java", "javascript", "typescript", "c++", "c#", "sql", "r",
        "django", "flask", "fastapi", "react", "angular", "vue", "node.js",
        "tensorflow", "pytorch", "keras", "pandas", "numpy", "scikit-learn",
        "mysql", "postgresql", "mongodb", "redis", "sqlite",
        "aws", "azure", "gcp", "docker", "kubernetes", "git",
        "html", "css", "rest", "graphql", "linux", "bash",
        "machine learning", "deep learning", "nlp", "data science",
    ]
    text_lower = text.lower()
    matched = []
    for skill in _FALLBACK_SKILLS:
        if len(skill) <= 2:
            if re.search(r"\b" + re.escape(skill) + r"\b", text_lower):
                matched.append(skill)
        else:
            if skill in text_lower:
                matched.append(skill)
    return list(set(matched))


def _extract_organizations(doc) -> list[str]:
    """Extract organization names using spaCy NER."""
    orgs = set()
    for ent in doc.ents:
        if ent.label_ == "ORG":
            orgs.add(ent.text.strip())
    return list(orgs)
