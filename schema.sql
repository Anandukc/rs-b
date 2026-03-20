-- Resume Screening Bot — MySQL Schema
-- Run: mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS resume_bot
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE resume_bot;

-- ─── Users ──────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    username    VARCHAR(100) NOT NULL UNIQUE,
    email       VARCHAR(255) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

-- ─── Jobs ───────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS jobs (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    title           VARCHAR(255) NOT NULL,
    description     TEXT,
    required_skills TEXT NOT NULL,          -- comma-separated
    min_experience  INT DEFAULT 0,          -- years
    education       VARCHAR(255) DEFAULT '',-- e.g. "bachelor's", "master's"
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_jobs_user (user_id)
) ENGINE=InnoDB;

-- ─── Resumes (file records) ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS resumes (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    job_id          INT NOT NULL,
    original_name   VARCHAR(255) NOT NULL,
    stored_name     VARCHAR(255) NOT NULL,  -- UUID filename
    file_path       VARCHAR(512) NOT NULL,
    file_type       VARCHAR(10) NOT NULL,
    uploaded_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    INDEX idx_resumes_job (job_id)
) ENGINE=InnoDB;

-- ─── Candidates (extracted data) ───────────────────────────────────────────
CREATE TABLE IF NOT EXISTS candidates (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    resume_id       INT NOT NULL UNIQUE,
    job_id          INT NOT NULL,
    name            VARCHAR(255) DEFAULT '',
    email           VARCHAR(255) DEFAULT '',
    phone           VARCHAR(50) DEFAULT '',
    experience_years INT DEFAULT 0,
    education       VARCHAR(255) DEFAULT '',
    skills          TEXT,                    -- comma-separated matched skills
    organizations   TEXT,
    raw_text        LONGTEXT,
    parsed_ok       TINYINT(1) DEFAULT 1,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    INDEX idx_candidates_job (job_id),
    INDEX idx_candidates_resume (resume_id)
) ENGINE=InnoDB;

-- ─── Scores ────────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS scores (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    candidate_id    INT NOT NULL UNIQUE,
    job_id          INT NOT NULL,
    skill_score     FLOAT DEFAULT 0,
    semantic_score  FLOAT DEFAULT 0,
    rule_score      FLOAT DEFAULT 0,
    total_score     FLOAT DEFAULT 0,
    status          VARCHAR(20) DEFAULT 'pending', -- shortlisted / review / rejected
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
    INDEX idx_scores_job (job_id),
    INDEX idx_scores_status (status),
    INDEX idx_scores_total (total_score DESC)
) ENGINE=InnoDB;
