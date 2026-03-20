"""
LLM Resume Parser — uses Google Gemini or Groq (Llama) for accurate structured extraction.
Falls back to NLP extractor if LLM call fails.
LLM instances are created once at startup via init_llm_models().
"""
import os
import re
import json
import logging
from datetime import datetime

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from core.calculate_experience import calculate_experience_totals
import config

_PROMPT_PATH = os.path.join(os.path.dirname(__file__), "resume_prompt.txt")

# Hardcoded provider → model mapping
PROVIDER_MODELS = {
    "google": "gemini-2.5-flash",
    "groq": "llama-3.3-70b-versatile",
}

# ── Cached instances (populated at startup) ──────────────────────────────────
_llm_instances: dict = {}   # provider -> LLM instance
_prompt_template: str = ""  # loaded once


def init_llm_models():
    """Create LLM instances for every provider that has an API key configured.
    Call once at application startup."""
    global _prompt_template

    # Load prompt once
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        _prompt_template = f.read()
    print("[LLM Parser] Prompt loaded.")

    api_keys = {"google": config.GOOGLE_API_KEY, "groq": config.GROQ_API_KEY}

    for provider, model in PROVIDER_MODELS.items():
        key = api_keys.get(provider, "")
        if not key:
            print(f"[LLM Parser] Skipping {provider} — no API key set.")
            continue
        try:
            if provider == "google":
                _llm_instances[provider] = ChatGoogleGenerativeAI(
                    api_key=key, model=model, temperature=0.0,
                )
            elif provider == "groq":
                _llm_instances[provider] = ChatGroq(
                    model=model, groq_api_key=key, temperature=0.0,
                )
            print(f"[LLM Parser] {provider} ({model}) — ready.")
        except Exception as e:
            logging.error(f"[LLM Parser] Failed to init {provider}/{model}: {e}")


def _extract_json(text: str) -> dict:
    """Pull the first JSON object out of an LLM response string."""
    # Strip markdown code fences if present
    text = re.sub(r"^```(?:json)?", "", text.strip(), flags=re.MULTILINE)
    text = re.sub(r"```$", "", text.strip(), flags=re.MULTILINE)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError as e:
        logging.warning(f"[LLM Parser] JSON decode error: {e}")
        return {}


def _clean_special_chars(text: str) -> str:
    """Replace bullet characters and non-ASCII symbols with a dash."""
    replacements = {
        "•": "-", "●": "-", "▪": "-", "➢": "-", "–": "-", "—": "-",
        "·": "-", "‣": "-", "◦": "-", "○": "-",
    }
    for char, repl in replacements.items():
        text = text.replace(char, repl)
    return text


def parse_resume_with_llm(text: str, provider: str) -> tuple[dict | None, str | None]:
    """
    Send resume text to the cached LLM and return (parsed_dict, failure_reason).
    On success: (dict, None). On failure: (None, reason_string).
    """
    llm = _llm_instances.get(provider.lower())
    model = PROVIDER_MODELS.get(provider.lower(), "?")
    if not llm:
        reason = f"No API key configured for '{provider.capitalize()}'"
        logging.error(f"[LLM Parser] {reason}")
        return None, reason
    try:
        current_date = datetime.now().strftime("%Y-%m-%d")
        prompt = _prompt_template.format(text=text, current_date=current_date)

        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
        parsed = _extract_json(content.strip())

        if not parsed:
            logging.warning("[LLM Parser] Empty JSON returned from LLM.")
            return None, "LLM returned empty response"

        # ── Debug: print extracted result ──────────────────────────────────
        print(f"\n{'='*60}")
        print(f"[LLM Parser] Provider: {provider} | Model: {model}")
        print(json.dumps(parsed, indent=2, ensure_ascii=False))
        print('='*60)

        return parsed, None

    except Exception as e:
        err = str(e)
        if "429" in err or "quota" in err.lower() or "rate" in err.lower() or "resource_exhausted" in err.lower():
            reason = f"{provider.capitalize()} API quota/rate limit reached"
        elif "401" in err or "api_key" in err.lower() or "invalid" in err.lower():
            reason = f"Invalid API key for '{provider.capitalize()}'"
        elif "403" in err:
            reason = f"Access denied for '{provider.capitalize()}' — check API permissions"
        elif "timeout" in err.lower() or "deadline" in err.lower():
            reason = f"{provider.capitalize()} API request timed out"
        else:
            reason = f"{provider.capitalize()} LLM error: {err[:120]}"
        logging.error(f"[LLM Parser] {provider}/{model} failed: {e}")
        return None, reason


def extract_info_llm(text: str, provider: str) -> tuple[dict | None, str | None]:
    """
    Parse resume using LLM and return (info_dict, failure_reason).
    On success: (dict, None). On failure: (None, reason_string).
    Caller should fall back to NLP extractor on None.
    """
    cleaned_text = _clean_special_chars(text)
    parsed, failure_reason = parse_resume_with_llm(cleaned_text, provider)
    if not parsed:
        return None, failure_reason

    personal = parsed.get("PersonalDetails", {})
    if not isinstance(personal, dict):
        personal = {}

    skills = parsed.get("Skills", [])
    if not isinstance(skills, list):
        skills = []

    experience = parsed.get("Experience", {})
    if not isinstance(experience, dict):
        experience = {}
    exp_details = experience.get("Details", [])
    if not isinstance(exp_details, list):
        exp_details = []

    # Filter out empty entries
    exp_details = [e for e in exp_details if isinstance(e, dict) and (e.get("Title") or e.get("Company"))]

    education_list = parsed.get("Education", [])
    if not isinstance(education_list, list):
        education_list = []

    # Calculate total experience years
    current_date = datetime.now().strftime("%Y-%m-%d")
    try:
        years_str, _ = calculate_experience_totals(list(exp_details), current_date)
        exp_years = int(years_str) if years_str.isdigit() else 0
    except Exception as e:
        logging.warning(f"[LLM Parser] Experience calculation failed: {e}")
        exp_years = 0

    # Build education string from first (highest) entry
    edu_str = ""
    if education_list and isinstance(education_list[0], dict):
        edu = education_list[0]
        parts = [edu.get("Degree", ""), edu.get("University", "")]
        edu_str = " — ".join(p for p in parts if p)

    # Companies list for 'organizations' field
    orgs = [e.get("Company", "") for e in exp_details if e.get("Company")]

    name = personal.get("Name", "")
    email = personal.get("Email", "")
    phone = personal.get("MobileNumber", "")

    # Basic sanity: if nothing was extracted at all, treat as failure
    if not name and not email and not skills and not exp_details:
        logging.warning("[LLM Parser] All key fields empty — treating as parse failure.")
        return None, "LLM returned no usable data"

    return {
        "name": name,
        "email": email,
        "phone": phone,
        "experience_years": exp_years,
        "education": edu_str,
        "skills": [s for s in skills if isinstance(s, str) and s.strip()],
        "organizations": orgs,
    }, None
