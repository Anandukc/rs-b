"""
Scoring Engine — computes skill, semantic, and rule-based scores for candidates.
"""
import re
from difflib import SequenceMatcher
from sklearn.metrics.pairwise import cosine_similarity
from core.models import get_embedder
import config


# ─── Skill alias map — normalise common variations to a canonical form ───────
_SKILL_ALIASES = {
    "reactjs": "react", "react.js": "react", "react js": "react",
    "nodejs": "node.js", "node js": "node.js",
    "nextjs": "next.js", "next js": "next.js",
    "vuejs": "vue.js", "vue js": "vue.js",
    "angularjs": "angular", "angular js": "angular",
    "expressjs": "express", "express.js": "express",
    "javascript": "javascript", "js": "javascript",
    "typescript": "typescript", "ts": "typescript",
    "python3": "python", "python 3": "python",
    "golang": "go",
    "c#": "csharp", "c sharp": "csharp",
    "c++": "cpp", "cplusplus": "cpp",
    "dotnet": ".net", "dot net": ".net", ".net core": ".net",
    "postgres": "postgresql", "psql": "postgresql",
    "mongo": "mongodb", "mongo db": "mongodb",
    "mysql": "mysql", "my sql": "mysql",
    "ms sql": "sql server", "mssql": "sql server",
    "aws": "aws", "amazon web services": "aws",
    "gcp": "google cloud", "google cloud platform": "google cloud",
    "k8s": "kubernetes", "kube": "kubernetes",
    "docker compose": "docker",
    "ci/cd": "ci/cd", "cicd": "ci/cd", "ci cd": "ci/cd",
    "ml": "machine learning", "machine learning": "machine learning",
    "dl": "deep learning", "deep learning": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "ai": "artificial intelligence",
    "rest api": "rest", "restful": "rest", "rest apis": "rest",
    "graphql": "graphql", "graph ql": "graphql",
    "html5": "html", "html 5": "html",
    "css3": "css", "css 3": "css",
    "scss": "sass", "sass/scss": "sass",
    "oop": "object oriented programming",
    "qa": "quality assurance", "sqa": "quality assurance",
    "ui/ux": "ui/ux", "ux/ui": "ui/ux", "ux": "ui/ux", "ui": "ui/ux",
    "selenium webdriver": "selenium",
    "junit": "junit", "testng": "testng",
    "manual testing": "manual testing",
    "automation testing": "test automation", "automated testing": "test automation",
}


def _normalise_skill(skill: str) -> str:
    """Normalise a skill string via alias lookup, then lowering."""
    s = skill.lower().strip()
    s = re.sub(r"[()]+", "", s).strip()
    return _SKILL_ALIASES.get(s, s)


def _tokenize(s: str) -> set[str]:
    """Split a skill into lowercase word tokens."""
    return set(re.findall(r"[a-z0-9#+.]+", s.lower()))


def _fuzzy_match(candidate: str, required: str, threshold: float = 0.80) -> bool:
    """Check if two skill strings are a fuzzy match via:
    1. Exact match after normalisation
    2. One contains the other
    3. Token overlap ≥ 50%
    4. SequenceMatcher ratio ≥ threshold
    """
    cn = _normalise_skill(candidate)
    rn = _normalise_skill(required)

    # 1. Exact match after normalisation
    if cn == rn:
        return True

    # 2. Containment — "amazon web services" contains "aws" (after normalisation)
    if cn in rn or rn in cn:
        return True

    # 3. Token overlap — handles "React.js" vs "React JS" after normalisation
    ct = _tokenize(cn)
    rt = _tokenize(rn)
    if ct and rt:
        overlap = len(ct & rt) / max(len(ct), len(rt))
        if overlap >= 0.5:
            return True

    # 4. Fuzzy ratio — catches typos and minor differences
    if SequenceMatcher(None, cn, rn).ratio() >= threshold:
        return True

    return False


# ─── Education level mapping — covers common Indian & global degrees ────────
_EDU_LEVELS = {
    # Level 0 — High school
    "high school": 0, "10th": 0, "12th": 0, "hsc": 0, "ssc": 0, "secondary": 0,
    # Level 1 — Diploma
    "diploma": 1, "polytechnic": 1,
    # Level 2 — Associate
    "associate": 2,
    # Level 3 — Bachelor's
    "bachelor": 3, "b.tech": 3, "btech": 3, "b.e": 3, "b.e.": 3,
    "b.sc": 3, "bsc": 3, "b.com": 3, "bcom": 3, "bba": 3,
    "bca": 3, "b.a": 3, "ba": 3, "b.des": 3, "undergraduate": 3,
    # Level 4 — Master's
    "master": 4, "m.tech": 4, "mtech": 4, "m.e": 4, "m.e.": 4,
    "m.sc": 4, "msc": 4, "m.com": 4, "mcom": 4, "mba": 4,
    "mca": 4, "m.a": 4, "m.des": 4, "postgraduate": 4, "pg": 4,
    # Level 5 — PhD
    "phd": 5, "ph.d": 5, "doctorate": 5, "doctoral": 5,
}


def _get_edu_level(edu: str) -> int:
    """Return numeric level for an education string by checking against known keywords."""
    if not edu:
        return -1
    edu_lower = edu.lower().strip()
    best = -1
    for keyword, level in _EDU_LEVELS.items():
        if keyword in edu_lower:
            best = max(best, level)
    return best


# ─── Public API ──────────────────────────────────────────────────────────────

def compute_scores(candidate_skills: list[str], required_skills: list[str],
                   resume_text: str, job_description: str,
                   candidate_exp: int, required_exp: int,
                   candidate_edu: str, required_edu: str) -> dict:
    """
    Compute all score components and final score.
    Returns: {skill_score, semantic_score, rule_score, total_score, status}
    """
    skill_score = _compute_skill_score(candidate_skills, required_skills)
    semantic_score = _compute_semantic_score(resume_text, job_description)
    rule_score = _compute_rule_score(candidate_exp, required_exp,
                                      candidate_edu, required_edu)

    total_score = (
        skill_score * config.SKILL_WEIGHT
        + semantic_score * config.SEMANTIC_WEIGHT
        + rule_score * config.RULE_WEIGHT
    )

    status = _determine_status(total_score)

    return {
        "skill_score": round(skill_score, 2),
        "semantic_score": round(semantic_score, 2),
        "rule_score": round(rule_score, 2),
        "total_score": round(total_score, 2),
        "status": status,
    }


def _compute_skill_score(candidate_skills: list[str],
                          required_skills: list[str]) -> float:
    """Skill Score using fuzzy matching with alias normalisation."""
    if not required_skills:
        return 100.0

    required_clean = [s.strip() for s in required_skills if s.strip()]
    if not required_clean:
        return 100.0

    candidate_clean = [s.strip() for s in candidate_skills if s.strip()]
    matched_count = 0
    for req in required_clean:
        for cand in candidate_clean:
            if _fuzzy_match(cand, req):
                matched_count += 1
                break

    return (matched_count / len(required_clean)) * 100


def _compute_semantic_score(resume_text: str, job_description: str) -> float:
    """Semantic Score = cosine_similarity(resume_embedding, job_embedding) * 100"""
    if not resume_text.strip() or not job_description.strip():
        return 0.0

    embedder = get_embedder()

    # Truncate to avoid model limits (max ~512 tokens ≈ ~2000 chars)
    resume_chunk = resume_text[:3000]
    job_chunk = job_description[:3000]

    embeddings = embedder.encode([resume_chunk, job_chunk])
    sim = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]

    # Clamp to [0, 1] then scale
    score = max(0.0, min(1.0, float(sim))) * 100
    return score


def _compute_rule_score(candidate_exp: int, required_exp: int,
                         candidate_edu: str, required_edu: str) -> float:
    """
    Rule Score (weighted breakdown):
      - 60% experience (proportional)
      - 40% education (binary meet/not-meet)
    """
    # --- Experience: proportional scoring ---
    if required_exp <= 0:
        exp_score = 100.0
    elif candidate_exp >= required_exp:
        exp_score = 100.0
    else:
        # Partial credit — e.g. 3 yrs out of 5 = 60
        exp_score = (candidate_exp / required_exp) * 100

    # --- Education: binary scoring ---
    edu_score = 100.0 if _education_meets_requirement(candidate_edu, required_edu) else 0.0

    return exp_score * 0.6 + edu_score * 0.4


def _education_meets_requirement(candidate_edu: str, required_edu: str) -> bool:
    """Check if candidate's education meets or exceeds the requirement."""
    if not required_edu or not required_edu.strip():
        return True

    cand_level = _get_edu_level(candidate_edu)
    req_level = _get_edu_level(required_edu)

    # If we can't determine the required level, give benefit of doubt
    if req_level < 0:
        return True
    # If we can't determine candidate level, fail
    if cand_level < 0:
        return False

    return cand_level >= req_level


def _determine_status(total_score: float) -> str:
    """Determine candidate status based on total score."""
    if total_score >= config.SHORTLIST_THRESHOLD:
        return "shortlisted"
    elif total_score >= config.REVIEW_THRESHOLD:
        return "review"
    else:
        return "rejected"


def get_matched_missing_skills(candidate_skills: list[str],
                                required_skills: list[str]) -> dict:
    """Return matched and missing skills for display using fuzzy matching."""
    required_clean = [s.strip() for s in required_skills if s.strip()]
    candidate_clean = [s.strip() for s in candidate_skills if s.strip()]

    matched = []
    missing = []
    for req in required_clean:
        found = False
        for cand in candidate_clean:
            if _fuzzy_match(cand, req):
                matched.append(req.lower())
                found = True
                break
        if not found:
            missing.append(req.lower())

    return {"matched": sorted(matched), "missing": sorted(missing)}
