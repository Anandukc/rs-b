# ResumeBot — Project Documentation

## Intelligent Resume Screening Bot



---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Technical Stack](#2-technical-stack)
3. [System Architecture](#3-system-architecture)
4. [Project Structure](#4-project-structure)
5. [Database Design](#5-database-design)
6. [Application Flow](#6-application-flow)
7. [Resume Parsing Pipeline](#7-resume-parsing-pipeline)
8. [Scoring Methodology](#8-scoring-methodology)
9. [LLM Integration](#9-llm-integration)
10. [Authentication System](#10-authentication-system)
11. [API Endpoints](#11-api-endpoints)
12. [Frontend Architecture](#12-frontend-architecture)
13. [Configuration](#13-configuration)
14. [Setup & Installation](#14-setup--installation)
15. [Future Enhancements](#15-future-enhancements)

---

## 1. Project Overview

**ResumeBot** is an intelligent resume screening web application that automates the hiring pipeline. Recruiters define job requirements (skills, experience, education), upload candidate resumes, and the system automatically:

- Parses resumes using Large Language Models (LLM) to extract structured data
- Scores candidates across three dimensions: skill match, semantic relevance, and rule-based qualifications
- Ranks and categorizes candidates as **Shortlisted**, **Review**, or **Rejected**
- Provides detailed candidate breakdowns with export-to-CSV functionality

The application uses a **dual-parsing strategy**: LLM (Google Gemini / Groq Llama) as the primary parser with NLP (spaCy) as an automatic fallback when the LLM is unavailable or fails.

---

## 2. Technical Stack

### Backend
| Component | Technology | Version | Purpose |
|---|---|---|---|
| Web Framework | FastAPI | 0.104.1 | Async Python web framework with auto API docs |
| ASGI Server | Uvicorn | 0.24.0 | High-performance async server with hot-reload |
| Template Engine | Jinja2 | 3.1.2 | Server-side HTML rendering |
| Database Driver | PyMySQL | 1.1.0 | Pure-Python MySQL connector |
| Session Middleware | Starlette | 0.27.0 | Cookie-based session management |

### AI / ML Models
| Model | Library | Purpose |
|---|---|---|
| Google Gemini 2.5 Flash | langchain-google-genai | Primary LLM for resume parsing (fast, accurate) |
| Groq Llama 3.3 70B | langchain-groq | Alternative LLM for resume parsing (ultra-fast inference) |
| spaCy en_core_web_sm | spaCy 3.7.2 | NER-based NLP fallback parser |
| all-MiniLM-L6-v2 | sentence-transformers | Sentence embedding for semantic similarity scoring |

### Resume Text Extraction
| Library | File Type |
|---|---|
| pdfplumber 0.10.3 | PDF extraction |
| python-docx 1.1.0 | DOCX extraction |
| Built-in Python | TXT (plain text) |

### Frontend
| Technology | Purpose |
|---|---|
| HTML5 + Jinja2 | Page templates |
| Vanilla JavaScript | Drag-drop upload, dynamic UI interactions |
| CSS3 (custom) | Dark-themed responsive design |

### Database
| Technology | Purpose |
|---|---|
| MySQL 8.x | Persistent storage (users, jobs, candidates, scores) |

### Authentication
| Library | Purpose |
|---|---|
| bcrypt 4.1.2 | Password hashing (salted bcrypt) |
| Starlette SessionMiddleware | Server-side cookie sessions |

---

## 3. System Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                         CLIENT (Browser)                         │
│  Landing Page │ Dashboard │ Upload │ Results │ Candidate Detail  │
└──────────────────────┬───────────────────────────────────────────┘
                       │ HTTP (HTML + JSON)
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│                     FastAPI Application (app.py)                  │
│                                                                  │
│  ┌────────────┐  ┌────────────┐  ┌──────────┐  ┌─────────────┐ │
│  │ routes/    │  │ routes/    │  │ routes/  │  │ routes/     │ │
│  │ auth.py    │  │ jobs.py    │  │ upload.py│  │ results.py  │ │
│  └──────┬─────┘  └──────┬─────┘  └────┬─────┘  └──────┬──────┘ │
│         │               │              │               │        │
│  ┌──────┴───────────────┴──────────────┴───────────────┴──────┐ │
│  │                    core/ (Business Logic)                   │ │
│  │                                                             │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌────────────────────┐ │ │
│  │  │ parser.py   │  │ llm_parser  │  │ extractor.py       │ │ │
│  │  │ (text ext.) │  │ (Gemini /   │  │ (spaCy NLP         │ │ │
│  │  │ PDF/DOCX/TXT│  │  Groq LLM)  │  │  fallback)         │ │ │
│  │  └──────┬──────┘  └──────┬──────┘  └────────┬───────────┘ │ │
│  │         │                │                   │             │ │
│  │         ▼                ▼                   ▼             │ │
│  │  ┌─────────────────────────────────────────────────────┐   │ │
│  │  │               scorer.py                             │   │ │
│  │  │  Skill Score │ Semantic Score │ Rule Score → Total  │   │ │
│  │  └─────────────────────────────────────────────────────┘   │ │
│  │                                                             │ │
│  │  ┌──────────────┐  ┌────────────────────────────────────┐  │ │
│  │  │ models.py    │  │ calculate_experience.py             │  │ │
│  │  │ (spaCy +     │  │ (date range → total years)          │  │ │
│  │  │  embedder)   │  │                                     │  │ │
│  │  └──────────────┘  └────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              │                                   │
│                    ┌─────────┴─────────┐                        │
│                    │   database.py     │                        │
│                    │   (PyMySQL)       │                        │
│                    └─────────┬─────────┘                        │
└──────────────────────────────┼───────────────────────────────────┘
                               ▼
                    ┌─────────────────────┐
                    │   MySQL Database    │
                    │   (5 tables)        │
                    └─────────────────────┘
```

---

## 4. Project Structure

```
r-bot/
├── app.py                      # FastAPI application entry point
├── config.py                   # All configurable settings
├── schema.sql                  # MySQL database schema
├── requirements.txt            # Python dependencies
├── .env                        # API keys (GOOGLE_API_KEY, GROQ_API_KEY)
│
├── core/                       # Business logic layer
│   ├── __init__.py
│   ├── database.py             # Database connection + CRUD helpers
│   ├── models.py               # ML model loader (singleton pattern)
│   ├── parser.py               # Text extraction from PDF/DOCX/TXT
│   ├── llm_parser.py           # LLM-based resume parsing (Gemini/Groq)
│   ├── extractor.py            # NLP-based resume parsing (spaCy fallback)
│   ├── scorer.py               # Multi-dimensional scoring engine
│   ├── calculate_experience.py # Experience date range calculator
│   └── resume_prompt.txt       # LLM prompt template
│
├── routes/                     # API route handlers
│   ├── __init__.py
│   ├── auth.py                 # Registration, login, logout
│   ├── jobs.py                 # Job CRUD operations
│   ├── upload.py               # Resume upload + processing pipeline
│   ├── results.py              # Ranked results + CSV export + delete
│   └── candidate.py            # Individual candidate detail view
│
├── templates/                  # Jinja2 HTML templates
│   ├── base.html               # Base layout (navbar, footer)
│   ├── landing.html            # Home page
│   ├── login.html              # Login form
│   ├── register.html           # Registration form
│   ├── dashboard.html          # Job listing dashboard
│   ├── new_job.html            # Create new job form
│   ├── upload.html             # Resume upload with drag-drop
│   ├── results.html            # Ranked candidate table
│   └── candidate_detail.html   # Detailed candidate analysis
│
├── static/                     # Static assets
│   ├── css/
│   │   └── style.css           # Complete application stylesheet
│   └── js/
│       └── main.js             # Frontend JavaScript
│
└── uploads/                    # Uploaded resume files (UUID-named)
```

---

## 5. Database Design

The application uses **MySQL** with 5 normalized tables. All foreign keys are configured with `ON DELETE CASCADE` for data integrity.

### Entity-Relationship Diagram

```
┌──────────┐       ┌──────────┐       ┌──────────┐
│  users   │──1:N──│   jobs   │──1:N──│ resumes  │
│          │       │          │       │          │
│ id (PK)  │       │ id (PK)  │       │ id (PK)  │
│ username │       │ user_id  │───┐   │ job_id   │
│ email    │       │ title    │   │   │ orig_name│
│ password │       │ desc     │   │   │ stored   │
│ created  │       │ skills   │   │   │ file_path│
└──────────┘       │ min_exp  │   │   │ file_type│
                   │ education│   │   └────┬─────┘
                   └──────────┘   │        │ 1:1
                                  │   ┌────┴──────────┐
                                  │   │  candidates   │
                                  │   │               │
                                  │   │ id (PK)       │
                                  │   │ resume_id (FK)│
                                  ├───│ job_id (FK)   │
                                  │   │ name, email   │
                                  │   │ phone, skills │
                                  │   │ experience    │
                                  │   │ education     │
                                  │   │ raw_text      │
                                  │   └────┬──────────┘
                                  │        │ 1:1
                                  │   ┌────┴─────┐
                                  │   │  scores  │
                                  │   │          │
                                  │   │ id (PK)  │
                                  │   │ cand_id  │
                                  └───│ job_id   │
                                      │ skill_s  │
                                      │ semantic │
                                      │ rule_s   │
                                      │ total_s  │
                                      │ status   │
                                      └──────────┘
```

### Table Definitions

#### `users`
| Column | Type | Description |
|---|---|---|
| id | INT (PK, AUTO_INCREMENT) | Unique user identifier |
| username | VARCHAR(100) UNIQUE | Display name |
| email | VARCHAR(255) UNIQUE | Login email |
| password | VARCHAR(255) | bcrypt-hashed password |
| created_at | TIMESTAMP | Registration timestamp |

#### `jobs`
| Column | Type | Description |
|---|---|---|
| id | INT (PK, AUTO_INCREMENT) | Unique job identifier |
| user_id | INT (FK → users.id) | Owner |
| title | VARCHAR(255) | Job title |
| description | TEXT | Full job description (used for semantic scoring) |
| required_skills | TEXT | Comma-separated required skills |
| min_experience | INT | Minimum years required |
| education | VARCHAR(255) | Required education level (e.g., "bachelor's") |
| created_at | TIMESTAMP | Creation timestamp |

#### `resumes`
| Column | Type | Description |
|---|---|---|
| id | INT (PK, AUTO_INCREMENT) | Unique resume identifier |
| job_id | INT (FK → jobs.id) | Associated job |
| original_name | VARCHAR(255) | Original uploaded filename |
| stored_name | VARCHAR(255) | UUID-based stored filename |
| file_path | VARCHAR(512) | Full filesystem path |
| file_type | VARCHAR(10) | Extension (.pdf, .docx, .txt) |
| uploaded_at | TIMESTAMP | Upload timestamp |

#### `candidates`
| Column | Type | Description |
|---|---|---|
| id | INT (PK, AUTO_INCREMENT) | Unique candidate identifier |
| resume_id | INT (FK → resumes.id, UNIQUE) | 1:1 link to resume |
| job_id | INT (FK → jobs.id) | Associated job |
| name | VARCHAR(255) | Extracted full name |
| email | VARCHAR(255) | Extracted email address |
| phone | VARCHAR(50) | Extracted phone number |
| experience_years | INT | Total years of experience |
| education | VARCHAR(255) | Highest education (e.g., "B.Tech — XYZ University") |
| skills | TEXT | Comma-separated extracted skills |
| organizations | TEXT | Comma-separated company names |
| raw_text | LONGTEXT | Full extracted text from resume |
| parsed_ok | TINYINT(1) | Whether parsing succeeded (1) or failed (0) |
| created_at | TIMESTAMP | Processing timestamp |

#### `scores`
| Column | Type | Description |
|---|---|---|
| id | INT (PK, AUTO_INCREMENT) | Unique score identifier |
| candidate_id | INT (FK → candidates.id, UNIQUE) | 1:1 link to candidate |
| job_id | INT (FK → jobs.id) | Associated job |
| skill_score | FLOAT | Skill match score (0–100) |
| semantic_score | FLOAT | Semantic similarity score (0–100) |
| rule_score | FLOAT | Rule-based qualification score (0–100) |
| total_score | FLOAT | Weighted total score (0–100) |
| status | VARCHAR(20) | "shortlisted" / "review" / "rejected" |
| created_at | TIMESTAMP | Scoring timestamp |

---

## 6. Application Flow

### 6.1 Startup Sequence

```
Application Start (uvicorn app:app --reload)
    │
    ├── 1. Create uploads/ directory if not exists
    │
    ├── 2. Load ML Models (singleton, cached in memory)
    │       ├── spaCy en_core_web_sm (NER pipeline)
    │       └── all-MiniLM-L6-v2 (sentence embeddings)
    │
    ├── 3. Load LLM Models (cached per provider)
    │       ├── Load resume_prompt.txt template
    │       ├── Google Gemini 2.5 Flash (if GOOGLE_API_KEY set)
    │       └── Groq Llama 3.3 70B (if GROQ_API_KEY set)
    │
    └── 4. Verify MySQL connection → Ready
```

### 6.2 User Journey

```
┌─────────┐     ┌──────────┐     ┌───────────┐     ┌──────────────┐
│ Register │────▶│  Login   │────▶│ Dashboard │────▶│ Create Job   │
│          │     │          │     │ (job list)│     │ (title,skills│
└─────────┘     └──────────┘     └─────┬─────┘     │  exp, edu)   │
                                       │            └──────┬───────┘
                                       │                   │
                                       ▼                   ▼
                                 ┌───────────┐     ┌──────────────┐
                                 │  Results   │◀───│ Upload       │
                                 │  (ranked   │     │ Resumes      │
                                 │   table)   │     │ (drag-drop)  │
                                 └─────┬─────┘     └──────────────┘
                                       │
                                       ▼
                                 ┌───────────────┐
                                 │ Candidate     │
                                 │ Detail        │
                                 │ (full         │
                                 │  breakdown)   │
                                 └───────────────┘
```

### 6.3 Resume Processing Pipeline (per file)

```
Upload Resume File
    │
    ├── 1. VALIDATE — Check file extension (.pdf/.docx/.txt)
    │
    ├── 2. SAVE — Store with UUID filename in uploads/
    │
    ├── 3. EXTRACT TEXT
    │       ├── PDF → pdfplumber (page-by-page extraction)
    │       ├── DOCX → python-docx (paragraph extraction)
    │       └── TXT → plain file read (UTF-8)
    │
    ├── 4. PARSE STRUCTURED DATA
    │       │
    │       ├── [PRIMARY] LLM Parser (Gemini or Groq)
    │       │       ├── Clean special characters
    │       │       ├── Format prompt with resume text + current date
    │       │       ├── Send to LLM → Get JSON response
    │       │       ├── Extract JSON from response
    │       │       ├── Calculate experience from date ranges
    │       │       └── Return: name, email, phone, skills, experience, education, orgs
    │       │
    │       └── [FALLBACK] NLP Parser (spaCy) — if LLM fails
    │               ├── Named Entity Recognition (PERSON, ORG)
    │               ├── Regex extraction (email, phone, experience)
    │               ├── Keyword matching for skills (inline dictionary)
    │               └── Education level detection
    │
    ├── 5. STORE — Save candidate record + resume record in MySQL
    │
    ├── 6. SCORE — Compute 3 scores + weighted total
    │       ├── Skill Score (fuzzy matching)
    │       ├── Semantic Score (cosine similarity)
    │       └── Rule Score (experience + education)
    │
    └── 7. CLASSIFY — Assign status based on total score thresholds
            ├── ≥ 60 → Shortlisted
            ├── ≥ 35 → Review
            └── < 35 → Rejected
```

---

## 7. Resume Parsing Pipeline

### 7.1 Text Extraction (`core/parser.py`)

The first step converts the uploaded file into raw text:

| Format | Library | Method |
|---|---|---|
| PDF | pdfplumber | Page-by-page text extraction with layout preservation |
| DOCX | python-docx | Paragraph-by-paragraph extraction |
| TXT | Python built-in | UTF-8 file read with error tolerance |

If text extraction returns empty content, the resume is stored but marked as `parsed_ok = 0` with a score of 0.

### 7.2 LLM Parsing — Primary (`core/llm_parser.py`)

The LLM parser uses a carefully engineered prompt (`core/resume_prompt.txt`) to extract structured data:

**Prompt Design:**
- Instructs the LLM to return **only valid JSON** — no explanation, no markdown
- Specifies exact JSON schema with fields: PersonalDetails, Skills, Experience (with date ranges), Education
- Rules to prevent hallucination: "Extract only what is explicitly written. Never guess, infer, or hallucinate."
- Skill extraction restricted to explicitly titled skill sections only
- Date format standardization: YYYY-MM for experience, YYYY for education

**Supported LLMs:**
| Provider | Model | Characteristics |
|---|---|---|
| Google | Gemini 2.5 Flash | Fast, accurate, good JSON adherence |
| Groq | Llama 3.3 70B Versatile | Ultra-fast inference via Groq hardware |

Both are initialized at startup with `temperature=0.0` for deterministic output. LLM instances are cached in memory, not re-created per request.

**Experience Calculation (`core/calculate_experience.py`):**

After the LLM extracts experience date ranges, the calculator:
1. Parses start/end dates (handles YYYY-MM, YYYY, "Present")
2. Computes `relativedelta` between dates
3. Handles edge cases: missing months default to 01, "Present" uses current date
4. Falls back to parsing "X Years Y Months" duration strings
5. Returns total years and months

**Error Handling:**

When the LLM call fails, the system returns a specific failure reason:
- `"No API key configured"` — provider has no key in `.env`
- `"API quota/rate limit reached"` — HTTP 429 detected
- `"Invalid API key"` — HTTP 401 detected
- `"API request timed out"` — timeout error detected
- Generic error message with first 120 chars for unknown failures

The failure reason is shown to the user on the upload results page.

### 7.3 NLP Parsing — Fallback (`core/extractor.py`)

When the LLM is unavailable, the spaCy-based fallback runs:

| Field | Method |
|---|---|
| Name | spaCy NER → first `PERSON` entity |
| Email | Regex: `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}` |
| Phone | Multiple regex patterns with 7+ digit validation |
| Experience | Regex: patterns like "X years of experience" |
| Education | Keyword scan from highest to lowest (PhD → high school) |
| Skills | Keyword matching against ~35 common tech skills |
| Organizations | spaCy NER → all `ORG` entities |

The NLP parser is less accurate than the LLM but provides a viable zero-cost fallback.

---

## 8. Scoring Methodology

All scoring logic is in `core/scorer.py`. Each candidate is evaluated on three independent dimensions, then combined with configurable weights.

### 8.1 Skill Score (Weight: 50%)

**Method:** Fuzzy matching with alias normalization

```
Skill Score = (matched_skills / total_required_skills) × 100
```

**Matching Pipeline (4 steps):**

1. **Alias Normalization** — Both candidate and required skills are mapped through a 50+ entry alias dictionary:
   - `"ReactJS"`, `"React.js"`, `"React JS"` → all normalize to `"react"`
   - `"Node.js"`, `"NodeJS"`, `"Node JS"` → all normalize to `"node.js"`
   - `"AWS"`, `"Amazon Web Services"` → both normalize to `"aws"`
   - Covers: JavaScript variants, Python versions, cloud providers, database names, DevOps tools, testing frameworks, etc.

2. **Exact Match** — After normalization, check for string equality

3. **Containment Check** — If one string contains the other (e.g., `"machine learning"` contains `"learning"`)

4. **Token Overlap** — Split into word tokens, check if ≥50% overlap (handles word-order differences)

5. **Fuzzy Ratio** — SequenceMatcher with ≥80% threshold (catches typos and minor variations)

**Example:**
| Required Skill | Resume Skill | Matched? | Method |
|---|---|---|---|
| React | ReactJS | ✅ | Alias normalization |
| Node.js | NodeJS | ✅ | Alias normalization |
| AWS | Amazon Web Services | ✅ | Alias normalization |
| PostgreSQL | Postgres | ✅ | Alias normalization |
| Machine Learning | ML | ✅ | Alias normalization |
| Kubernetes | K8s | ✅ | Alias normalization |
| Python | Pythn | ✅ | Fuzzy ratio (>80%) |

### 8.2 Semantic Score (Weight: 30%)

**Method:** Cosine similarity of sentence embeddings

```
Semantic Score = cosine_similarity(resume_embedding, job_description_embedding) × 100
```

**Process:**
1. Truncate both texts to 3000 characters (model limit ~512 tokens)
2. Encode both using `all-MiniLM-L6-v2` sentence-transformer
3. Compute cosine similarity between the two 384-dimensional vectors
4. Clamp result to [0, 1] and scale to 0–100

**What this captures:**
- Contextual relevance beyond keyword matching
- Synonym detection (e.g., "supervised learning" ↔ "machine learning")
- Domain alignment between resume experience and job requirements
- Overall text similarity considering phrasing and terminology

### 8.3 Rule Score (Weight: 20%)

**Method:** Weighted combination of experience (60%) and education (40%)

```
Rule Score = (Experience Score × 0.6) + (Education Score × 0.4)
```

**Experience Score (proportional):**
- Meets or exceeds requirement → 100
- Partial: `(candidate_years / required_years) × 100`
  - Example: 3 years out of 5 required → 60
  - Example: 4 years out of 5 required → 80
- No requirement set → 100

**Education Score (binary):**
- Meets or exceeds required level → 100
- Does not meet → 0

**Education Level Hierarchy:**

```
Level 0: High School (10th, 12th, HSC, SSC, Secondary)
Level 1: Diploma (Polytechnic)
Level 2: Associate
Level 3: Bachelor's (B.Tech, BCA, B.E, B.Sc, B.Com, BBA, B.A, B.Des)
Level 4: Master's (M.Tech, MCA, M.E, M.Sc, M.Com, MBA, M.A, M.Des, PG)
Level 5: PhD (Ph.D, Doctorate)
```

Supports Indian degree formats (B.Tech, MCA, etc.) and international formats.

### 8.4 Total Score & Status

```
Total Score = (Skill Score × 0.5) + (Semantic Score × 0.3) + (Rule Score × 0.2)
```

| Total Score | Status | Meaning |
|---|---|---|
| ≥ 60 | **Shortlisted** | Strong match — proceed to interview |
| ≥ 35 | **Review** | Partial match — manual review recommended |
| < 35 | **Rejected** | Poor match — does not meet requirements |

### 8.5 Scoring Example

**Job:** Python Developer, requires Python, Django, PostgreSQL, 3+ years, Bachelor's

**Candidate:** Has Python, Django, Flask, MySQL, 2 years, B.Tech

| Dimension | Calculation | Score |
|---|---|---|
| Skill Score | 2 matched (Python, Django) / 3 required = 66.7 | 66.7 |
| Semantic Score | Cosine similarity of resume vs JD ≈ 0.72 | 72.0 |
| Rule Score | Exp: (2/3)×100×0.6 = 40 + Edu: 100×0.4 = 40 | 80.0 |
| **Total** | 66.7×0.5 + 72.0×0.3 + 80.0×0.2 | **70.95** |
| **Status** | ≥ 60 | **Shortlisted** |

---

## 9. LLM Integration

### 9.1 Architecture

LLM integration uses **LangChain** as the abstraction layer, allowing seamless switching between providers:

```
                    ┌──────────────────────────┐
                    │   LangChain Interface    │
                    │   (.invoke() method)     │
                    └─────────┬────────────────┘
                              │
                 ┌────────────┼────────────────┐
                 │                             │
     ┌───────────┴──────────┐    ┌────────────┴─────────────┐
     │ ChatGoogleGenerativeAI│    │ ChatGroq                 │
     │ (langchain-google-   │    │ (langchain-groq)         │
     │  genai)              │    │                          │
     │                      │    │                          │
     │ Model: gemini-2.5-   │    │ Model: llama-3.3-70b-   │
     │        flash         │    │        versatile         │
     │ Temp: 0.0            │    │ Temp: 0.0               │
     └──────────────────────┘    └──────────────────────────┘
```

### 9.2 Startup Caching

LLM instances are created **once** at application startup (not per-request):

```python
# Called in app.py startup event
init_llm_models()
    ├── Load prompt template (once)
    ├── Check GOOGLE_API_KEY → create ChatGoogleGenerativeAI instance
    └── Check GROQ_API_KEY → create ChatGroq instance
    # Stored in _llm_instances dict for reuse
```

### 9.3 Prompt Engineering

The prompt (`core/resume_prompt.txt`) is designed for:
- **Strict JSON output** — no markdown, no explanation
- **Schema enforcement** — exact field names and structure
- **Anti-hallucination** — explicit rule: "Extract only what is explicitly written"
- **Skill section targeting** — skills extracted ONLY from dedicated skill sections, not from project descriptions
- **Date standardization** — YYYY-MM format with "Present" for current jobs
- **Placeholder tokens** — `{text}` for resume content, `{current_date}` for present-date calculation

### 9.4 Error Handling & Fallback

```
LLM Call
    │
    ├── SUCCESS → Return structured data (parse_method = "llm")
    │
    └── FAILURE → Classify error reason:
            ├── 429 / quota / rate → "API quota/rate limit reached"
            ├── 401 / invalid key → "Invalid API key"
            ├── 403             → "Access denied — check permissions"
            ├── Timeout          → "API request timed out"
            └── Other           → Generic error with details
            │
            ▼
        Fall back to spaCy NLP (parse_method = "nlp")
        Show failure reason in UI: "⚠️ [reason] — parsed with NLP fallback"
```

---

## 10. Authentication System

### 10.1 Registration Flow

```
User submits: username, email, password
    │
    ├── Check if email already exists → Error if duplicate
    │
    ├── Hash password with bcrypt (salt auto-generated)
    │       bcrypt.hashpw(password, bcrypt.gensalt())
    │
    ├── Store in users table
    │
    └── Redirect to login page
```

### 10.2 Login Flow

```
User submits: email, password
    │
    ├── Fetch user by email
    │
    ├── Compare password with bcrypt.checkpw()
    │
    ├── Set session cookies: user_id, username
    │
    └── Redirect to dashboard
```

### 10.3 Session Management

- **Middleware:** Starlette `SessionMiddleware` with signed cookies
- **Max Age:** 24 hours (configurable via `SESSION_MAX_AGE`)
- **Secret Key:** Configurable via `SECRET_KEY` environment variable
- **Protected Routes:** All routes except `/`, `/login`, `/register` check `request.session.get("user_id")`

---

## 11. API Endpoints

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Register new user |
| POST | `/auth/login` | Login with email/password |
| GET | `/auth/logout` | Clear session and redirect |

### Pages
| Method | Path | Description |
|---|---|---|
| GET | `/` | Landing page (redirect to dashboard if logged in) |
| GET | `/login` | Login page |
| GET | `/register` | Registration page |
| GET | `/dashboard` | Redirect to `/jobs` |

### Jobs
| Method | Path | Description |
|---|---|---|
| GET | `/jobs` | List all jobs for current user (dashboard) |
| GET | `/jobs/new` | Show create-job form |
| POST | `/jobs/create` | Create a new job posting |

### Upload
| Method | Path | Description |
|---|---|---|
| GET | `/upload/{job_id}` | Show upload form for a job |
| POST | `/upload/{job_id}` | Upload & process resume files (multipart form) |

### Results
| Method | Path | Description |
|---|---|---|
| GET | `/results/{job_id}` | Show ranked candidate table (with status filter) |
| GET | `/results/{job_id}/export` | Download results as CSV |
| DELETE | `/results/{job_id}/candidate/{id}` | Delete a candidate (JSON API) |

### Candidate
| Method | Path | Description |
|---|---|---|
| GET | `/candidate/{candidate_id}` | Detailed candidate analysis page |

---

## 12. Frontend Architecture

### 12.1 Page Templates

All templates extend `base.html` which provides:
- Responsive dark-themed layout
- Navigation bar with user session state
- Google Fonts (Inter)
- Script and style blocks

### 12.2 Key UI Features

**Landing Page:**
- Hero section with gradient text and animated background shapes
- Feature cards explaining the 4-step workflow
- Tech stack showcase (Gemini, Groq, Sentence Transformers, FastAPI)

**Upload Page:**
- Drag-and-drop file zone with visual feedback
- LLM provider selector (Google/Groq dropdown)
- Real-time file list with size display
- Processing spinner with status messages
- Result cards showing per-file status with parse method badge (🤖 AI / 🔤 NLP)
- Warning messages when LLM fails with specific reason

**Results Page:**
- Sortable/filterable candidate table
- Status filter chips (All / Shortlisted / Review / Rejected)
- Expandable skill tags (shows 2 + clickable "+N" to expand)
- Score pills with color coding
- Checkbox selection for bulk delete
- Per-row delete button with confirmation
- CSV export button

**Candidate Detail Page:**
- Candidate summary card (name, email, phone, status badge, total score)
- Score breakdown with circular progress rings (Skill, Semantic, Rule)
- Matched vs. missing skills comparison
- Extracted experience and education details

### 12.3 JavaScript Interactions

- **Drag-drop upload** with file type validation
- **Async file upload** via `fetch()` + `FormData`
- **Score rings** rendered with CSS `conic-gradient`
- **Skill toggle** — expand/collapse skill tags
- **Delete operations** — single and bulk delete with confirmation dialogs + page reload

---

## 13. Configuration

All settings are centralized in `config.py` and can be overridden via environment variables (`.env` file):

### Environment Variables
| Variable | Default | Description |
|---|---|---|
| `DB_HOST` | localhost | MySQL host |
| `DB_PORT` | 3306 | MySQL port |
| `DB_USER` | root | MySQL username |
| `DB_PASSWORD` | (set in config) | MySQL password |
| `DB_NAME` | (your database name) | Database name — set to match your MySQL database |
| `GOOGLE_API_KEY` | (empty) | Google Gemini API key |
| `GROQ_API_KEY` | (empty) | Groq API key |
| `SECRET_KEY` | (default) | Session signing key |

### Scoring Configuration
| Setting | Value | Description |
|---|---|---|
| `SKILL_WEIGHT` | 0.5 | Weight for skill matching score |
| `SEMANTIC_WEIGHT` | 0.3 | Weight for semantic similarity score |
| `RULE_WEIGHT` | 0.2 | Weight for rule-based score |
| `SHORTLIST_THRESHOLD` | 60 | Minimum total score for shortlisting |
| `REVIEW_THRESHOLD` | 35 | Minimum total score for review status |

### File Upload Settings
| Setting | Value |
|---|---|
| Allowed Extensions | .pdf, .docx, .txt |
| Max File Size | 10 MB |
| Storage | `uploads/` directory with UUID filenames |

---

## 14. Setup & Installation

### Prerequisites
- Python 3.12+
- MySQL 8.x
- API keys for Google Gemini and/or Groq (optional — NLP fallback works without them)

### Step-by-Step

```bash
# 1. Navigate to the project directory (wherever you placed it)
cd /path/to/r-bot

# 2. Create and activate virtual environment
python -m venv .venv

# Windows
.venv\Scripts\Activate.ps1

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Download spaCy model
python -m spacy download en_core_web_sm

# 5. Set up the database
# Create a MySQL database with any name you prefer, then run:
mysql -u <your_user> -p <your_database_name> < schema.sql

# 6. Configure environment variables
# Create a .env file in the project root with:
#   DB_HOST=localhost
#   DB_PORT=3306
#   DB_USER=your_mysql_user
#   DB_PASSWORD=your_mysql_password
#   DB_NAME=your_database_name
#   GOOGLE_API_KEY=your_google_api_key
#   GROQ_API_KEY=your_groq_api_key

# 7. Run the application
uvicorn app:app --reload
```

The application will be available at `http://127.0.0.1:8000`.

---

## 15. Future Enhancements

- **Resume ranking with feedback loop** — allow recruiters to mark candidates as "good fit" / "bad fit" and retrain scoring weights
- **Batch re-scoring** — re-score existing candidates when job requirements are updated
- **Multi-language support** — handle resumes in non-English languages
- **Advanced analytics dashboard** — visualize score distributions, skill coverage gaps
- **Email notifications** — notify shortlisted candidates automatically
- **Role-based access control** — admin vs. recruiter roles with different permissions
- **Resume deduplication** — detect and flag duplicate resume submissions
- **Custom scoring weights** — allow per-job weight configuration from the UI

---

*This document describes the complete architecture, methodology, and implementation of the ResumeBot intelligent resume screening application.*
