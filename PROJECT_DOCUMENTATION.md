# CareerGuide AI — Complete End-to-End Project Documentation

> **Tagline:** *Understand your options. Build your next step.*  
> **Project Type:** Full-Stack Conversational AI Career Guidance Platform  
> **Use Case Alignment:** Cognizant (CTS NPN) Hackathon — Use Case #9 (*Career Guidance Chatbot*, Category: NLP Chatbots)  
> **Documentation Audience:** Students, evaluators, faculty reviewers, hackathon judges, teammates, and developers

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Aim, Problem Statement & Objectives](#2-aim-problem-statement--objectives)
3. [System Architecture](#3-system-architecture)
4. [End-to-End Project Flows](#4-end-to-end-project-flows)
5. [Complete Feature Breakdown & Uses](#5-complete-feature-breakdown--uses)
6. [Core Intelligence & Algorithms](#6-core-intelligence--algorithms)
7. [Knowledge Base, Datasets & Database Schema](#7-knowledge-base-datasets--database-schema)
8. [Technology Stack & Design System](#8-technology-stack--design-system)
9. [Repository & Folder Structure](#9-repository--folder-structure)
10. [Complete REST API Reference](#10-complete-rest-api-reference)
11. [Frontend Screens & User Interface Guide](#11-frontend-screens--user-interface-guide)
12. [Security, Privacy & Anti-Hallucination Safeguards](#12-security-privacy--anti-hallucination-safeguards)
13. [Configuration, Local Setup & Deployment](#13-configuration-local-setup--deployment)
14. [Testing & Verification](#14-testing--verification)
15. [Current Limitations & Future Roadmap](#15-current-limitations--future-roadmap)
16. [Plain-English Glossary](#16-plain-english-glossary)

---

## 1. Executive Summary

**CareerGuide** is an AI-powered career guidance web application built around a conversational chatbot interface. It helps university students and fresh graduates discover suitable career paths, understand *why* those careers fit their academic background and skills, identify missing skills, upload resumes for automated profile extraction, explore **733 structured careers across 50 categories**, compare options, and follow actionable learning roadmaps.

Unlike a generic chatbot wrapper that asks an LLM to guess career advice, CareerGuide strictly separates **evidence** from **conversation**:

- **Deterministic Matching & Analytics:** Career compatibility scores, skill normalization, skill-gap lists, skill-health statuses, and structured roadmaps are computed deterministically from a structured career knowledge base stored in MySQL.
- **Offline Hybrid RAG Retrieval:** Exact career matching, weighted lexical overlap, and TF-IDF cosine similarity retrieve only directly relevant career records—without requiring an external vector database such as Qdrant.
- **Controlled AI Agent Layer (Groq):** The LLM (Groq) acts as an empathetic, tool-calling career counselor that orchestrates lookups and turns verified facts into clear, well-formatted advice—never acting as the sole source of career truth.

---

## 2. Aim, Problem Statement & Objectives

### 2.1 Aim of the Project
To design and deliver a grounded, explainable, full-stack **AI Career Guidance Platform** that empowers students to make informed career decisions across both technical and non-technical domains—turning fragmented career information and student profile/resume data into personalized, actionable next steps.

### 2.2 Problems Students Face
| Student Challenge | How CareerGuide Solves It |
|---|---|
| Students know individual technologies (e.g., Python, SQL) but don't know which careers they connect to. | **Deterministic Profile-to-Career Matching** ranks careers using weighted skill, interest, and department alignment. |
| Generic AI chatbots give vague, inconsistent, or hallucinated career advice. | **Offline Hybrid RAG + Grounded Context** feeds verified career records from a 733-career knowledge base into the LLM. |
| Students struggle to translate their resume into structured skills and career options. | **Resume Upload & Human-in-the-Loop Confirmation** extracts profile fields from PDF/DOCX resumes and requires user review before matching. |
| Students don't know which skills to learn first or how close they are to job readiness. | **Skill Gap, Skill Health & Roadmaps** categorize confirmed, developing, and missing core skills into sequential 3-stage plans with projects and a 7-day action plan. |
| Career information is scattered across blogs, job boards, and course platforms. | **Explore Careers Catalog** centralizes descriptions, core/advanced skills, job roles, projects, courses, certifications, and INR salary ranges. |
| Students often feel overwhelmed comparing two or more career directions. | **Career Comparison** (in Chat and via backend API) contrasts compatibility, salary, market demand, overlapping skills, and unique gaps side by side. |

### 2.3 CTS NPN Use-Case Alignment
CareerGuide is explicitly aligned with the CTS NPN Hackathon **Career Guidance Chatbot** specification:

| Requirement | Implementation in CareerGuide |
|---|---|
| **Required Profile Inputs** | Branch/Department, Skills, Areas of Interest *(Career Goals are intentionally excluded from the user-facing profile and deterministic matcher)* |
| **Canonical Example Case** | `CSE` + `Python` + `SQL` + interest `Data Science` → explicitly surfaces **Data Analyst** first, followed by adjacent data/AI roles |
| **Required Outputs** | Ranked career options, skills to learn, suggested courses, suggested certifications, and possible job roles |
| **Broad Career Coverage** | 733 careers covering technology, data/AI, engineering, business, finance, healthcare, law, education, government, arts, media, film, music, dance, sports, aviation, hospitality, agriculture, environment, and skilled trades |

### 2.4 Core Objectives
1. Provide natural, empathetic, well-structured conversational career guidance.
2. Require verified profile data (entered manually or confirmed from a resume) before generating personalized recommendations.
3. Combine exact matching and TF-IDF retrieval to ground answers accurately without external vector-DB infrastructure.
4. Keep career matching deterministic, transparent, and explainable rather than opaque LLM guesswork.
5. Support persistent accounts, saved careers, pinned/managed chat sessions, and progress tracking in MySQL.
6. Restrict chat conversations to career-related topics using a lightweight topic guardrail.
7. Maintain a calm, minimal, productivity-focused user interface rather than a flashy "AI demo" look.

### 2.5 Explicit Non-Goals
- Training a custom foundation LLM from scratch.
- Guaranteeing employment outcomes or claiming a career is "objectively perfect."
- Inventing arbitrary AI-generated skill freshness percentages or calling skills obsolete without evidence.
- Building uncontrolled autonomous multi-agent swarms.
- Scraping live websites during runtime.
- Automating job applications or building social networking features.

---

## 3. System Architecture

CareerGuide uses a clean **three-tier full-stack architecture**: a React + TypeScript Single-Page Application (SPA), a FastAPI Python REST backend containing modular intelligence services, and a persistent MySQL relational database (with Groq as the external LLM API).

```mermaid
flowchart TD
    User["Student / End User"] --> UI["React + TypeScript + Tailwind UI (Vite)"]
    UI -->|REST JSON + Bearer Token| API["FastAPI Backend (Uvicorn)"]

    subgraph Backend["Backend Application Layer"]
        API --> Auth["Auth & Session Services"]
        API --> Guard["Career Topic Guardrail"]
        API --> ChatRouter["Chat Orchestrator & Intent Detector"]
        API --> ResumeSvc["Resume Parser (PDF/DOCX)"]
        API --> ProfileSvc["Profile & Skill Normalizer"]
        API --> MatchSvc["Deterministic Matching Service"]
        API --> CompareSvc["Career Comparison Service"]
        API --> SkillSvc["Skill Health Engine"]
        API --> RoadmapSvc["Roadmap & Progress Services"]
        ChatRouter --> RAG["Offline Hybrid RAG Retriever (Exact + Lexical + TF-IDF)"]
        ChatRouter --> Agent["Controlled Tool-Calling Agent"]
        Agent --> Tools["Local Deterministic Tools"]
    end

    Tools --> MatchSvc
    Tools --> RAG
    Tools --> KB["Knowledge Service"]
    MatchSvc --> KB
    RAG --> KB
    CompareSvc --> MatchSvc
    RoadmapSvc --> MatchSvc

    Auth --> DB[("MySQL Database (PyMySQL + SQLAlchemy)")]
    ProfileSvc --> DB
    KB --> DB
    Seed["career_kb.json (733 Careers)"] -.->|Auto-seeded once on startup| DB
    Agent <-->|Chat Completions + Tool Calls| Groq["Groq LLM API (openai/gpt-oss-120b)"]
```

### Why Separate Retrieval, Matching, Orchestration, and Generation?
1. **Explainability:** Every recommendation score and missing-skill list traces back to exact profile fields and structured knowledge-base records.
2. **Reduced Hallucination:** The LLM does not invent core skills, courses, certifications, or roadmaps when grounded records exist.
3. **Resilience & Cost Control:** Deterministic lookups, roadmaps, and resume confirmation work *even without* calling the Groq API, saving tokens and avoiding rate limits.
4. **Testability:** Individual components (skill normalization, RAG precision, matching weights, auth isolation, roadmap locking) can be unit-tested independently.
5. **Simplicity of Deployment:** No Qdrant, Pinecone, Chroma, or separate embedding server is required—making deployment lightweight on platforms like Render.

---

## 4. End-to-End Project Flows

### 4.1 User Onboarding & Authentication Flow
1. User lands on `AuthPage` and signs up with **Name, Email, and Password** (minimum 6 characters), or logs into an existing account.
2. Backend hashes the password with a random per-user salt, stores the user in MySQL `users`, and returns a Bearer token (`cg_token_...`).
3. Frontend stores the token in `localStorage` (`careerguide_auth_token`) and attaches it automatically via an Axios request interceptor to every API call.
4. **New accounts** are guided once to **My Profile** to optionally add Department/Branch, Skills, and Areas of Interest. **Existing accounts** open **Career Chat** directly.
5. Profile completion is *optional* to browse careers or start chatting—users can also populate their profile later by uploading a resume.

### 4.2 Normal Chat & Controlled AI Agent Flow

```mermaid
sequenceDiagram
    participant U as User
    participant F as React Frontend
    participant B as FastAPI /api/v1/chat
    participant G as Career Guard
    participant P as Profile & Matcher
    participant R as Hybrid RAG
    participant A as Agent / Groq LLM
    participant D as MySQL DB

    U->>F: Sends message
    F->>B: POST /api/v1/chat (Bearer token)
    B->>D: Verify token & load/create chat session
    B->>G: is_career_related(message)
    alt Off-topic message
        G-->>B: False
        B-->>F: HTTP 422 (career-only guidance message)
    else Career-related message
        B->>D: Save user message
        B->>P: Load saved profile & compute deterministic matches
        B->>B: Detect intent (roadmap / compare / skill gap / resources / recommend)
        alt Intent is Roadmap and target career resolved
            B->>B: Format deterministic KB roadmap (no LLM drift)
        else General / Comparison / Skill Gap / Resources / Recommendations
            B->>R: Retrieve top-3 relevant career records (score >= 0.30)
            B->>A: Run controlled agent with budgeted context & tools
            A->>A: Optional tool call -> local KB / matcher / RAG
            A->>A: Clean Markdown & sanitize tables/links
        end
        B->>D: Save assistant message
        B-->>F: ChatResponse (messages + suggested_actions)
        F-->>U: Render formatted Markdown reply
    end
```

Key behaviors in this flow:
- **No duplicate prompt sending:** The newly saved user message is excluded from `history_context` so it is never sent twice to the LLM.
- **Deterministic Roadmaps:** Asking for a career roadmap bypasses free-form LLM generation and builds a complete, KB-grounded roadmap (stages, core/advanced skills, courses, certifications, projects, job roles, and a 7-day action plan). If no target career can be resolved, the system asks the user to name one instead of guessing.
- **Profile-Declaration Detection:** If a user types new skills/interests/department directly in chat (e.g., *"I know Python and I like Data Science"*), the backend temporarily merges those signals with the saved profile for that turn's match evaluation without overwriting the saved profile.
- **Suggested Actions:** Contextual follow-up chips are returned on deterministic responses (such as *"Show my skill gaps"* or *"Give me resources for Data Analyst"*).

### 4.3 Resume Upload & Human-in-the-Loop Confirmation Flow
1. Authenticated user uploads a `.pdf` or `.docx` resume (up to **5 MB**) via the Chat Composer attachment button.
2. `POST /api/v1/resume/upload` validates file existence, extension, and size; extracts text via `pypdf` (PDF) or `python-docx` (DOCX); rejects empty, corrupt, or scanned-image-only documents.
3. Rule-based `profile_parser` extracts proposed **Department, Skills, and Interests** without hallucinating missing data.
4. Frontend renders **`ProfileConfirmationCard`**, allowing the user to review, edit, add, or remove any extracted field before confirming.
5. On confirmation, `POST /api/v1/resume/confirm`:
   - Persists the confirmed profile to MySQL (`user_profiles`),
   - Runs **100% deterministic career matching** (no Groq API call required),
   - Logs a summary message and top-3 recommendations into the chat session with next-step actions.
6. Raw resume files are **never permanently stored** on disk or in the database.

### 4.4 Career Exploration, Saving & Personalized Recommendations Flow
1. User opens **Explore Careers** from the sidebar.
2. Backend serves all **733 careers** (filtered by broad category group or fuzzy keyword search via `/api/v1/careers/search`).
3. If the user's profile is **100% complete** (Department + Skills + Interests), a personalized **Recommended for You** section displays top-5 deterministic matches with compatibility scores and explanations.
4. Clicking any career opens **`CareerDetailsView`** with 6 structured tabs (*Overview, Skills, Job Roles, Projects, Courses & Certifications, Salary & Demand*) and a **Save / Bookmark** toggle persisted to MySQL.
5. Bookmarked careers appear under the **Saved** filter tab in Explore Careers.

### 4.5 Interactive Roadmap Progress Flow (Backend API & Component)
1. Client posts target career ID and completed milestone numbers to `POST /api/v1/roadmap/progress`.
2. Backend generates the 3-stage roadmap from the user's live profile and enforces **sequential stage locking**:
   - **Stage 1** (*Core Fundamentals & Prerequisites*): always unlocked.
   - **Stage 2** (*Applied Frameworks & Competency*): unlocked only after Stage 1 is completed.
   - **Stage 3** (*Advanced Specialization & Industry Portfolio*): unlocked only after Stage 2 is completed.
3. Valid completed milestones are persisted **per career** inside `user_profiles.data.completed_milestones_by_career`, so switching target careers preserves progress independently.

---

## 5. Complete Feature Breakdown & Uses

| Feature | Primary Use / Benefit to User | Status in Current App |
|---|---|---|
| **Account Signup, Login & Session Auth** | Isolates each student's profile, saved careers, and chat history securely across sessions. | Active in UI & Backend |
| **Profile Management (`My Profile`)** | Lets students edit Account Info (name, email, password) plus Branch/Department, Skills, and Areas of Interest with case-insensitive skill canonicalization. | Active in UI & Backend |
| **Personalized Career Chat** | Primary conversational assistant answering career advice, comparisons, skill gaps, roadmaps, courses, and non-technical options grounded in the student's profile. | Active in UI & Backend |
| **Empty-State Quick Prompts** | One-click starter prompts (*Best Career Matches*, *Non-Technical Options*, *Skill Gap*) tailored with the user's saved profile summary. | Active in UI |
| **Chat Session Management** | Create new chats, view recent history, **pin/unpin** important sessions, delete individual chats, or clear all history (with confirmation modal). | Active in UI & Backend |
| **Career Topic Guardrail** | Keeps the chatbot focused strictly on career, education, skills, resume, interview, internship, and placement topics while still allowing unknown occupation names through to AI. | Active in Backend |
| **Resume Upload & Profile Confirmation** | Parses PDF/DOCX resumes (≤ 5 MB), lets students verify/edit extracted fields, persists confirmed profile, and outputs deterministic top-3 career matches. | Active in UI & Backend |
| **Explore Careers Catalog** | Browse/search 733 careers across 50 categories grouped into clean filter pills (*All, Saved, Technology, Data & AI, Business & Product, Design & Media, Finance, Healthcare & Education, Government & Public Service, Other*). | Active in UI & Backend |
| **Personalized Recommendations Strip** | Shows top-5 deterministic career matches with score, match tier, and explanation once Department, Skills, and Interests are all populated. | Active in UI & Backend |
| **Career Details View (6 Tabs)** | Deep dive into Overview, Core/Advanced Skills, Job Roles, Projects, Courses & Certifications, and INR Salary Breakdown + Market Demand. | Active in UI & Backend |
| **Save / Bookmark Careers** | Persists favorite careers per user in MySQL and surfaces them under the **Saved** filter. | Active in UI & Backend |
| **Deterministic Roadmaps in Chat** | Generates complete 3-stage KB-grounded roadmaps with courses, certifications, projects, job roles, and a Day 1–7 action plan. | Active in Chat & Backend |
| **Career Comparison** | Compares 2+ careers on compatibility, salary, demand, matched skills, missing core/advanced skills, overlapping skills, and unique skills. | Active in Chat & API *(standalone `CompareCareersView.tsx` exists in codebase, not currently mounted in `AppShell`)* |
| **Skill Health Assessment** | Classifies skills into 4 mutually exclusive groups (*Confirmed*, *Developing*, *Missing Core Gaps*, *Other Missing Skills*), computes readiness %, and assigns status (`Robust`, `Developing`, `Action Required`). | Active in Backend API (`/api/v1/skills/health`, `/confirm`) |
| **Interactive Roadmap Progress Tracking** | Tracks completed milestones per career with sequential Stage 1 → 2 → 3 unlocking rules. | Active in Backend API (`/api/v1/roadmap/progress`; standalone `CareerRoadmapView.tsx` exists in codebase, not currently mounted in `AppShell`) |
| **Markdown Response Formatter** | Converts raw LLM text into clean headings, bullet lists, compact tables, clickable links, and Unicode arrows (`→`) with custom styling. | Active in UI & Backend |
| **Backend Health Indicator** | Frontend calls `/health` on mount to verify live backend connectivity. | Active in UI & Backend |

---

## 6. Core Intelligence & Algorithms

### 6.1 Deterministic Career Matching (`matching_service.py`)
Every career in the knowledge base is evaluated deterministically—**zero LLM randomness**—only when the user has supplied at least one explicit signal (`skills` or `interests`; department alone never produces recommendations).

**Weighted Scoring Formula (0.0 to 1.0):**

$$\text{Compatibility Score} = (0.50 \times \text{Skill Score}) + (0.30 \times \text{Interest Score}) + (0.20 \times \text{Department Score})$$

| Dimension | Weight | How It Is Calculated |
|---|---|---|
| **Skill Alignment** | `50%` | Canonicalized user skills matched against career `core_skills`: `matched_core / total_core`. |
| **Interest Alignment** | `30%` | Phrase/token-aware matching (prevents substring false positives like `Web Development` matching generic `Development`): `1.0` for primary interest match, `0.8` for related interest match, `0.0` otherwise. |
| **Department Alignment** | `20%` | Canonical branch aliases (`CSE`, `IT`, `ECE`, `EEE`, `Mechanical`, `Civil`, `AI & DS`): `1.0` exact branch match, `0.85` closely related tech branch overlap, `0.2` non-matching branch, `0.5` when department is omitted. |
| **Career Goals** | `0%` | Intentionally excluded to match the CTS NPN profile specification. |

**Match Categories:**
- **`Strong match`**: score `>= 0.65` **and** `skill_score > 0.20`
- **`Good match`**: score `>= 0.40`
- **`Potential path`**: score `< 0.40`

**Canonical CTS NPN Rule:** When a profile includes both `Python` and `SQL` plus interest in `Data Science`, `data-analyst` receives a minimum floor of `0.68` so it reliably surfaces as the top entry-level recommendation.

**Tie-Breaking Priority (`evaluate_profile_full`):**
1. Higher `compatibility_score`
2. Fewer `missing_core_skills`
3. Higher `interest_score`
4. Higher `dept_score`

### 6.2 Offline Hybrid RAG Pipeline (`retrieval_service.py`)
CareerGuide implements a local vector-space Retrieval-Augmented Generation (RAG) engine requiring **no external vector database**:

1. **Field-Weighted Corpus Indexing:** Builds an in-memory TF-IDF index over all careers from the database, repeating high-signal fields (`name` ×6, `aliases` ×4, `category` ×3, plus description, keywords, interests, skills, roles, departments, education, courses, certifications).
2. **Domain Query Expansion:** Maps common natural synonyms offline (e.g., `pay`/`package`/`earn` → `salary`, `compensation`; `switch`/`change` → `transition`, `career change`; `learn` → `skills`, `training`, `courses`).
3. **Hybrid Scoring Formula:**
   $$\text{Score} = (0.62 \times \text{Exact Name}) + (0.26 \times \text{TF-IDF Cosine}) + (0.12 \times \min(1.0, \text{Token Coverage}))$$
   If an exact career name or valid multi-word alias matches, the score is floored at `0.92`.
4. **Anti-Leakage & Unknown-Target Safeguards:**
   - Broad single-word aliases on multi-word careers are ignored (e.g., `"Security"` won't blindly match `"Security Engineer"`).
   - Unknown explicit targets (e.g., `"roadmap to become a security guard"`) are detected so the retriever refuses to force a nearby unrelated career.
   - Explicit career names and shorthands (`ml`, `aiml`, `ai`, `ds`, `web dev`, `frontend`, `backend`, `fullstack`) restrict retrieved records strictly to those careers.
   - **Absolute Relevance Floor:** Results below `0.30` are dropped from LLM context.
   - **Top-K Cap:** At most the strongest **3 grounded records** are passed into the LLM prompt.

### 6.3 Controlled Tool-Calling AI Agent (`agent_service.py` & `groq_service.py`)
The chatbot uses a single controlled tool-calling agent powered by the **Groq SDK**:

- **Available Local Tools (`AGENT_TOOLS`):**
  1. `evaluate_career_matches(department, skills, interests, career_goals)` — runs deterministic profile matching.
  2. `search_career_knowledge(query)` — queries hybrid RAG (score ≥ 0.30) with fallback to fuzzy KB search.
  3. `get_career_details(career_id)` — fetches full grounded record facts for a specific career ID.
- **Model Fallback Chain:** Tries configured `GROQ_MODEL` (default `openai/gpt-oss-120b`), falling back automatically to `llama-3.1-8b-instant` if a model returns 404/unavailable.
- **Token & TPM Protection:**
  - `profile_context` capped at **1,000 chars**
  - `match_context` capped at **2,200 chars** (sent only for recommendation/comparison intents)
  - `rag_context` capped at **5,200 chars**
  - Conversation history sent **only** for genuine follow-up questions (*"that career"*, *"above"*, *"continue"*, etc.), capped at the last **2 messages** (900 chars each)
  - Output capped at `min(GROQ_MAX_OUTPUT_TOKENS, 1800)` tokens
  - Automatic compact retry on Groq HTTP 413 TPM/token errors with friendly fallback messaging (no raw billing/API traces shown to users)
- **Markdown Sanitizer (`_clean_response`):** Strips stray HTML tags (`<br>`, `<p>`, `<span>`), repairs broken embedded-pipe pseudo-tables, converts resource dash lines into bullets, converts `->`/`=>` to `→`, auto-links standalone URLs, and normalizes section headings.

### 6.4 Career Topic Guardrail (`career_guard.py`)
Before invoking the chat pipeline, `is_career_related(text)`:
- Permits greetings (`hi`, `hello`, `hey`, `thanks`, `help`, `start`).
- Rejects strong off-topic queries (`weather`, `recipe`, `movie review`, `football score`, `cricket score`, `stock price today`, `bitcoin price today`, `joke`, `song lyrics`, `translate this`).
- Accepts queries matching career/learning/placement/resource/tech/non-tech keywords, any known career name/alias in the 733-career KB, common occupation hints (e.g., `guard`, `doctor`, `pilot`, `chef`, `accountant`, `engineer`, `dancer`, etc.), or first-person career intent phrasing.
- Off-topic messages return **HTTP 422** with a polite message explaining CareerGuide answers career-related questions only.

### 6.5 Canonical Skill Normalization (`skill_normalizer.py`)
Ensures skills are matched and deduplicated consistently regardless of casing, whitespace, or spelling variants:
- Examples: `PYTHON`, `python`, ` Python ` → `Python`; `scikit learn`, `sklearn` → `Scikit-Learn`; `power bi` → `PowerBI`; `dsa`, `data structures` → `Data Structures & Algorithms`; `postgresql`, `mysql`, `t-sql` → `SQL`.
- Used consistently across Profile saving, Matching, Skill Health, and Roadmap generation.

### 6.6 Skill Health Engine (`skill_health_service.py`)
Categorizes skills relative to a target career into **4 mutually exclusive groups**:
1. **Confirmed Skills** — verified strengths (each matching core skill counts `1.0` toward readiness).
2. **Developing Skills** — skills currently in progress, strictly excluding confirmed skills (each matching core skill counts `0.5` toward readiness).
3. **Missing Core Gaps** — *all* remaining core skills from the target career's KB record (no artificial cap).
4. **Other Missing Skills** — non-core missing skills explicitly tracked.

**Readiness Formula & Health Status:**
- `readiness = (matched_core_count / total_core_skills) × 100` (capped at `100.0%`)
- `>= 70%` → **`Robust`**
- `>= 40%` and `< 70%` → **`Developing`**
- `< 40%` → **`Action Required`**

### 6.7 Roadmap Generator (`roadmap_service.py`)
Builds a **3-stage personalized learning roadmap** from the target career and the student's live skill gaps:
- **Stage 1:** Core Fundamentals & Prerequisites (first 2 missing core skills + tailored hands-on projects).
- **Stage 2:** Applied Frameworks & Competency (remaining missing core skills + projects).
- **Stage 3:** Advanced Specialization & Industry Portfolio (advanced skills + portfolio projects).
- Includes a dictionary of 20 curated skill-specific project templates (`SKILL_PROJECT_TEMPLATES` covering Python, SQL, Pandas, Scikit-Learn, PyTorch, TensorFlow, Docker, AWS, FastAPI, Java, DSA, Git, OOP, Excel, PowerBI, Tableau, Figma, etc.) with sensible dynamic fallbacks.
- When triggered in chat, `_format_grounded_roadmap` appends recommended courses, optional certifications, related job roles, and a **Day 1–Day 7 action plan**.

---

## 7. Knowledge Base, Datasets & Database Schema

### 7.1 Authoritative Career Knowledge Base (`career_kb.json`)
- **Total Records:** **733 careers**
- **Total Categories:** **50 career families** (spanning *Sports & Fitness (44), Film, TV & Production (34), Music & Performing Arts (33), Dance & Theatre (27), Healthcare & Medicine (25), Engineering (22), Travel, Hospitality & Culinary (22), Software & IT (21), Finance & Accounting (21), Marketing & Media (20), Life Science & Research (20), Law & Legal (20), Education & Academia (20), Agriculture & Food (20), Writing, Publishing & Languages (19)*, plus Data, AI, Cloud, DevOps, Cybersecurity, Frontend/Full-Stack, Product, Business, Design, Architecture, Aviation, Logistics, Government, Nonprofit, Psychology, Skilled Trades, Gaming, and more).
- **Fields in Each Career Record:**
  `id`, `name`, `category`, `market_demand`, `salary_range`, `salary_breakdown`, `description`, `departments`, `primary_interests`, `related_interests`, `interests`, `core_skills`, `advanced_skills`, `job_roles`, `learning_path`, `courses`, `certifications`, `projects`, `related_careers`, `aliases`, `keywords`, `education`, `work_settings`.
- **Automatic INR Salary Backfill:** `knowledge_service.get_all_careers()` preserves persisted DB records while automatically backfilling missing or non-INR salary fields from the bundled `career_kb.json` when available.

### 7.2 Bundled Supplementary CSV Datasets
Stored in `backend/app/data/` for offline experiments, inspection, and benchmarking:
| File | Rows | Columns | Purpose |
|---|---:|---|---|
| `career_recommendation_dataset_3000.csv` | 3,000 | `record_id`, `dataset_type`, `category`, `career_title`, `career_domain`, `student_branch`, `education_level`, `experience_level`, `skills`, `interests`, `preferred_work_style`, `career_goal`, `target_career`, `target_domain`, `recommendation_label` | Synthetic recommendation benchmark/evaluation dataset |
| `career_catalog_300plus.csv` | 254 | `career_id`, `category`, `career_title`, `career_domain`, `branches`, `skills`, `interests`, `demand` | Compact career catalog for offline inspection |

*(Note: legacy JSON files `users.json` and `user_profiles.json` remain in the folder from earlier versions; runtime persistence uses MySQL exclusively.)*

### 7.3 MySQL Relational Database Schema
CareerGuide **strictly requires MySQL** (`mysql+pymysql://...` or `mysql://...`, auto-normalized to PyMySQL) and **intentionally refuses to silently fall back to SQLite**. Tables are created automatically via SQLAlchemy `Base.metadata.create_all()` on backend startup, and the 733 career records are seeded into `careers` once if empty. Aiven cloud MySQL TLS URLs (`ssl-mode=REQUIRED`) are automatically translated to `ssl_check_hostname=false`.

```mermaid
erDiagram
    users ||--o| user_profiles : "has profile"
    users ||--o{ chat_sessions : "owns"
    chat_sessions ||--o{ chat_messages : "contains"

    users {
        varchar(64) id PK
        varchar(120) name
        varchar(255) email UK
        varchar(64) salt
        varchar(128) password_hash
        varchar(160) department
        varchar(100) token UK
        datetime created_at
    }
    user_profiles {
        varchar(64) user_id PK, FK
        json data
        datetime updated_at
    }
    chat_sessions {
        varchar(100) id PK
        varchar(64) user_id FK
        varchar(200) title
        datetime created_at
        datetime updated_at
        int is_pinned
    }
    chat_messages {
        varchar(100) id PK
        varchar(100) session_id FK
        varchar(20) role
        text content
        datetime timestamp
    }
    careers {
        varchar(100) id PK
        varchar(200) name
        varchar(160) category
        json data
    }
```

---

## 8. Technology Stack & Design System

### 8.1 Tech Stack
| Layer | Technology | Role |
|---|---|---|
| **Frontend Framework** | React 18 + TypeScript | Component-based SPA UI |
| **Build Tool** | Vite 5 | Fast dev server & production bundling |
| **Styling** | Tailwind CSS 3 + PostCSS + Autoprefixer | Utility-first responsive design system |
| **Icons & Markdown** | `lucide-react`, `react-markdown`, `remark-gfm` | Clean UI icons and GFM Markdown rendering (tables, lists, links) |
| **HTTP Client** | Axios | API communication with automatic Bearer token injection |
| **Backend Framework** | FastAPI (Python) | Async-capable REST API with automatic OpenAPI/Swagger docs |
| **ASGI Server** | Uvicorn (`standard`) | Local dev (`--reload`) and production serving |
| **Validation** | Pydantic v2 | Strict request/response schema validation |
| **ORM & Database** | SQLAlchemy 2.0 + PyMySQL + MySQL 8.0 | Persistent relational storage (local MySQL or Aiven cloud MySQL) |
| **Document Parsing** | `pypdf`, `python-docx`, `python-multipart` | PDF/DOCX resume text extraction & multipart upload handling |
| **LLM Integration** | Groq Python SDK (`groq>=1.6.0`) | Tool-calling conversational AI (`openai/gpt-oss-120b` default) |
| **Retrieval** | Custom Python Hybrid TF-IDF Retriever | Zero-dependency offline RAG |
| **Testing** | Pytest + HTTPX | Automated backend unit and regression tests |
| **Deployment** | Render (`render.yaml`) | FastAPI web service + static React frontend + external MySQL |

### 8.2 Visual Design System
The UI adopts a calm, editorial, productivity-software aesthetic (avoiding neon gradients or flashy "AI demo" visuals):
- **Page Background:** `#F7F8F6` (soft warm off-white)
- **Sidebar Background:** `#EEF1EC` (muted sage-tinted gray)
- **Surface / Cards:** `#FFFFFF`
- **Primary Text / Secondary Text:** `#202522` / `#68716B`
- **Primary Accent (Forest Green):** `#315C4A` (hover: `#264A3B`, light tint: `#E2ECE6`)
- **Borders & Hover:** `#E1E5E0` / `#E7EBE4`
- **Typography:** `Inter`, `system-ui`, `-apple-system`, `sans-serif`

---

## 9. Repository & Folder Structure

```text
CareerGuideAI.-main/
├── DEPLOYMENT.md                # Render & local deployment guide
├── FIXES_APPLIED.md             # Log of accuracy, RAG, skill & TPM fixes
├── MYSQL_SETUP.md               # Root MySQL setup guide
├── PROJECT_DOCUMENTATION.md     # This comprehensive documentation
├── RAG_IMPLEMENTATION.md        # Hybrid RAG design notes
├── README_DATASET.md            # Knowledge base & CSV dataset overview
├── USE_CASE_ALIGNMENT.md        # CTS NPN use-case alignment summary
├── render.yaml                  # Render Blueprint deployment config
├── docs/
│   ├── PRD.json                 # Product Requirements Document
│   ├── DEVELOPMENT_PLAN.md      # Development milestones
│   └── CURRENT_STATUS.md        # Status placeholder
│
├── backend/
│   ├── requirements.txt         # Python dependencies
│   ├── setup_mysql.sql          # SQL script to create cts_careerguide DB
│   ├── MYSQL_SETUP.md           # Backend-specific MySQL instructions
│   ├── .env                     # Local secrets (ignored by Git)
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, init_db(), router registration
│   │   ├── config.py            # Environment settings (Groq, CORS, host/port)
│   │   ├── database.py          # SQLAlchemy engine, Aiven TLS handling, DB seeding
│   │   ├── models.py            # ORM models (5 tables)
│   │   ├── schemas/
│   │   │   └── chat.py          # Chat Pydantic schemas
│   │   ├── routes/
│   │   │   ├── health.py        # GET /health
│   │   │   ├── auth.py          # Signup, login, me, update, logout
│   │   │   ├── chat.py          # Chat messaging, intents, history, pinning
│   │   │   ├── profile.py       # Profile CRUD, completeness, saved careers
│   │   │   ├── resume.py        # PDF/DOCX upload & confirmation
│   │   │   ├── careers.py       # Browse, search, recommendations, compare, detail
│   │   │   ├── roadmap.py       # Roadmap generation & progress tracking
│   │   │   └── skills.py        # Skill health evaluation & confirmation
│   │   ├── services/
│   │   │   ├── auth_service.py              # Salted hashing & token auth
│   │   │   ├── session_service.py           # Chat session/message DB ops
│   │   │   ├── user_profile_service.py      # Profile persistence & derived target
│   │   │   ├── skill_normalizer.py          # Canonical skill ID mapping
│   │   │   ├── profile_parser.py            # Rule-based text/resume profile parser
│   │   │   ├── resume_service.py            # File validation & PDF/DOCX extraction
│   │   │   ├── matching_service.py          # 50/30/20 deterministic career matcher
│   │   │   ├── retrieval_service.py         # Hybrid exact + lexical + TF-IDF RAG
│   │   │   ├── career_guard.py              # Career-only topic guardrail
│   │   │   ├── agent_service.py             # Tool-calling Groq agent & sanitizer
│   │   │   ├── groq_service.py              # Standalone Groq chat wrapper
│   │   │   ├── comparison_service.py        # Multi-career comparison logic
│   │   │   ├── skill_health_service.py      # 4-bucket skill health engine
│   │   │   ├── roadmap_service.py           # 3-stage roadmap & project templates
│   │   │   └── roadmap_progress_service.py  # Sequential locking & progress persistence
│   │   ├── tools/
│   │   │   └── agent_tools.py               # Tool helper definitions
│   │   ├── knowledge/
│   │   │   ├── career_kb.json               # 733-career authoritative knowledge base
│   │   │   └── knowledge_service.py         # DB-backed KB loader, search, INR backfill
│   │   └── data/
│   │       ├── career_recommendation_dataset_3000.csv  # 3,000 synthetic rows
│   │       ├── career_catalog_300plus.csv              # 254 career rows
│   │       ├── users.json                              # Legacy file (unused)
│   │       └── user_profiles.json                      # Legacy file (unused)
│   └── tests/                               # 14 pytest unit & regression suites
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.ts           # Dev server port 5173, @ alias
    ├── tailwind.config.js       # Brand color palette & Inter typography
    ├── tsconfig.json
    └── src/
        ├── App.tsx              # Auth gate & session restoration
        ├── main.tsx             # React entry point
        ├── index.css            # Tailwind & base styles
        ├── types/index.ts       # Shared TypeScript interfaces
        ├── services/api.ts      # Axios client & typed API functions
        ├── utils/formatters.ts  # INR salary formatting helpers
        └── components/
            ├── auth/AuthPage.tsx
            ├── layout/
            │   ├── AppShell.tsx
            │   └── Sidebar.tsx
            ├── chat/
            │   ├── ConversationHeader.tsx
            │   ├── EmptyState.tsx
            │   ├── MessageList.tsx
            │   ├── MarkdownContent.tsx
            │   ├── ChatComposer.tsx
            │   └── ProfileConfirmationCard.tsx
            └── views/
                ├── ExploreCareersView.tsx
                ├── CareerDetailsView.tsx
                ├── ProfileView.tsx
                ├── CompareCareersView.tsx   # Standalone/reusable view
                ├── CareerRoadmapView.tsx    # Standalone/reusable view
                └── PlaceholderView.tsx      # Legacy placeholder
```

---

## 10. Complete REST API Reference

Interactive Swagger documentation is automatically served at **`http://127.0.0.1:8000/docs`** when the backend is running.

### Health
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Returns `{ "status": "ok", "app": "CareerGuide API", "version": "1.0.0" }`. |

### Authentication (`/api/v1/auth`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/signup` | Public | Register a new user (`name`, `email`, `password` ≥ 6 chars, optional `department`). Returns Bearer token + user object. |
| `POST` | `/api/v1/auth/login` | Public | Authenticate existing user and rotate session token. |
| `GET` | `/api/v1/auth/me` | Bearer | Fetch current authenticated user metadata. |
| `PUT` | `/api/v1/auth/me` | Bearer | Update user's name, email, password, or department. |
| `POST` | `/api/v1/auth/logout` | Optional | Acknowledge logout (frontend clears token from `localStorage`). |

### Chat & Sessions (`/api/v1/chat`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/chat` | Bearer | Send a career message (`session_id?`, `message`). Runs career guard, intent routing, RAG, deterministic roadmap or Groq agent, saves both messages, and returns `ChatResponse`. |
| `GET` | `/api/v1/chat/history` | Bearer | List user's chat sessions (pinned first, then most recently updated). |
| `POST` | `/api/v1/chat/sessions` | Bearer | Create a new empty chat session. |
| `GET` | `/api/v1/chat/sessions/{session_id}` | Bearer | Fetch full ordered message transcript for a session. |
| `PATCH` | `/api/v1/chat/sessions/{session_id}/pin` | Bearer | Pin or unpin a chat session (`?pinned=true/false`). |
| `DELETE` | `/api/v1/chat/sessions/{session_id}` | Bearer | Delete a specific session and its messages. |
| `DELETE` | `/api/v1/chat/history` | Bearer | Clear all chat sessions and messages for the user. |

### Profile & Saved Careers (`/api/v1/profile`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/profile` | Bearer* | Fetch user's profile, canonicalized skills, interests, saved careers, and derived target career. |
| `PUT` | `/api/v1/profile` | Bearer* | Update profile fields; automatically normalizes skills and recalculates derived target career. |
| `GET` | `/api/v1/profile/completeness` | Bearer* | Returns completeness % (`33.34%` dept + `33.33%` skills + `33.33%` interests), `is_complete`, and `missing_elements`. |
| `GET` | `/api/v1/profile/saved-careers` | Bearer* | List bookmarked career IDs. |
| `POST` | `/api/v1/profile/saved-careers/{career_id}` | Bearer* | Save/bookmark a career ID. |
| `DELETE` | `/api/v1/profile/saved-careers/{career_id}` | Bearer* | Remove a saved career ID. |

*\*Falls back to `dev_user_default` when unauthenticated (for local development/testing).*

### Resume Intelligence (`/api/v1/resume`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/resume/upload` | Bearer | Multipart upload of `.pdf` or `.docx` (≤ 5 MB). Returns extracted text stats and proposed profile for review. |
| `POST` | `/api/v1/resume/confirm` | Bearer | Persists user-verified/edited resume profile and returns deterministic top-3 career recommendations inside a chat session. |

### Careers Catalog & Comparison (`/api/v1/careers`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/careers` | Public | List all 733 careers, optionally filtered by `?category=...` using `CATEGORY_MAPPING`. |
| `GET` | `/api/v1/careers/search?q=...` | Public | Fuzzy/token-weighted career search across names, aliases, keywords, skills, roles, and departments. |
| `GET` | `/api/v1/careers/recommendations` | Bearer | Returns top-5 deterministic career matches for the authenticated user (empty list if no skills/interests saved). |
| `POST` | `/api/v1/careers/compare` | Public | Compare 2+ career IDs (`career_ids`, optional `department`, `skills`, `interests`) returning overlap, unique skills, salary, demand, and summary. |
| `GET` | `/api/v1/careers/{career_id}` | Public | Full career record details (`404` if not found). |

### Roadmaps & Progress (`/api/v1/roadmap`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/roadmap/generate` | Public | Generate a 3-stage personalized roadmap (`target_career_id`, `department`, `skills`, `interests`). |
| `POST` | `/api/v1/roadmap/progress` | Bearer* | Update & retrieve completed milestones/projects with sequential Stage 1 → 2 → 3 unlocking rules persisted per career. |

### Skill Health (`/api/v1/skills`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/skills/health` | Public | Evaluate 4 mutually exclusive skill groups, readiness %, and health status for a target career. |
| `POST` | `/api/v1/skills/confirm` | Public | Re-evaluate and confirm updated skill health status. |

---

## 11. Frontend Screens & User Interface Guide

### Active Screens (Mounted in `App.tsx` / `AppShell.tsx`)
1. **Authentication Screen (`AuthPage.tsx`):** Clean Login / Sign Up switcher. Stores Bearer token on success; sends new users once to My Profile and existing users directly to Career Chat.
2. **Collapsible Sidebar (`Sidebar.tsx`):**
   - `New Chat` button
   - 3 Navigation Tabs: **Career Chat**, **Explore Careers**, **My Profile**
   - Recent & Pinned Chat History (pin/unpin, single delete, clear-all confirmation modal)
   - User badge & **Logout** button; responsive mobile drawer
3. **Career Chat (`EmptyState.tsx`, `MessageList.tsx`, `ChatComposer.tsx`, `MarkdownContent.tsx`):**
   - Personalized empty state with 3 one-click prompt cards (*Best Career Matches*, *Non-Technical Options*, *Skill Gap*)
   - GFM Markdown rendering (clean tables, cards, bold terms, links, bullet lists)
   - Multiline composer with resume upload attachment button (`.pdf`/`.docx`)
   - Inline **`ProfileConfirmationCard.tsx`** whenever a resume is uploaded so students can edit/confirm extracted data
4. **Explore Careers (`ExploreCareersView.tsx`):**
   - Live debounced search bar + broad category pills (including **Saved**)
   - Personalized **Recommended** section (shown once profile is 100% complete)
   - Clean career cards with description, core skills, and INR salary formatting
5. **Career Details (`CareerDetailsView.tsx`):**
   - Save/Bookmark star toggle
   - 6 structured tabs: **Overview**, **Skills** (core & advanced), **Roles**, **Projects**, **Certifications & Courses**, **Salary & Demand**
6. **My Profile (`ProfileView.tsx`):**
   - Edit account details (name, email, optional new password)
   - Edit academic Branch/Department, tag-based Skills, and Areas of Interest
   - Uses a `draftRef` to prevent stale-state save races when clicking Save rapidly after adding tags

### Additional Modular Views in Repository
The following view files exist in `frontend/src/components/views/` and correspond to implemented backend APIs, though they are **not currently mounted** in `AppShell.tsx`'s sidebar navigation:
- **`CompareCareersView.tsx`** (side-by-side comparison UI for `/api/v1/careers/compare`)
- **`CareerRoadmapView.tsx`** (interactive stage-locked roadmap UI for `/api/v1/roadmap/progress`)
- **`PlaceholderView.tsx`** (unused legacy placeholder)

---

## 12. Security, Privacy & Anti-Hallucination Safeguards

### Security & Privacy
- **Environment Secrets:** API keys and DB credentials live solely in `backend/.env`, which is excluded from Git by `backend/.gitignore`. Keys are never exposed to the React frontend.
- **No Sensitive Connection Logging:** `database.py` never prints `DATABASE_URL` to logs.
- **Per-User Data Isolation:** All chat sessions, messages, saved careers, and profiles are scoped strictly by authenticated `user_id`.
- **Password Storage:** Passwords use a unique per-user random salt hashed with SHA-256 (`auth_service.py`). *(For internet-facing production scale, upgrading to `bcrypt` or `Argon2` is recommended — see Section 15.)*
- **Transient Resume Handling:** Uploaded PDF/DOCX bytes are parsed in memory (`io.BytesIO`) and never permanently saved to disk or logged as raw text.
- **CORS Protection:** Configured via `CORS_ORIGINS` plus a localhost/127.0.0.1 regex for safe local development.

### AI Grounding & Anti-Hallucination Rules
- System prompts forbid inventing statistics, fake scores, job guarantees, placeholder titles (`[Course Title]`), or unrelated profession templates.
- Unknown careers are never silently swapped for nearby careers.
- Weak RAG matches (`< 0.30`) are intentionally discarded instead of polluting the LLM context.
- Roadmaps are generated deterministically from the exact KB career record instead of free-form LLM generation.

---

## 13. Configuration, Local Setup & Deployment

### 13.1 Required Environment Variables

**`backend/.env`**
```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/cts_careerguide
GROQ_API_KEY=gsk_your_groq_api_key
```
*(Optional backend variables: `HOST=0.0.0.0`, `PORT=8000`, `CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173`, `GROQ_MODEL=openai/gpt-oss-120b`, `GROQ_MAX_OUTPUT_TOKENS=1800`.)*

For **Aiven Cloud MySQL**, paste the Service URI directly (`mysql://avnadmin:...@...aivencloud.com:PORT/defaultdb?ssl-mode=REQUIRED`)—`database.py` automatically normalizes the PyMySQL driver and TLS parameter.

**`frontend/.env` *(optional locally; defaults to `http://localhost:8000`)***
```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### 13.2 Local Run Instructions

**1. Database Setup**
- *Local MySQL:* Open MySQL Workbench and run `backend/setup_mysql.sql` to create `cts_careerguide`.
- *Cloud MySQL (Aiven):* Copy the Service URI into `backend/.env`.
- Tables and all 733 career records are created/seeded automatically on first backend startup.

**2. Start Backend (`backend/`)**
```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Verify at: `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/docs`.

**3. Start Frontend (`frontend/`)**
```powershell
cd frontend
npm install
npm run dev
```
Open: `http://localhost:5173`.

### 13.3 Production Deployment (`render.yaml`)
The repository includes a ready-to-use Render Blueprint provisioning:
- **`careerguide-api`** (Python Web Service, `rootDir: backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check `/health`, secrets `DATABASE_URL` & `GROQ_API_KEY`).
- **`careerguide-frontend`** (Static Site, `rootDir: frontend`, build `npm ci && npm run build`, publish `dist`, env `VITE_API_BASE_URL`).

---

## 14. Testing & Verification

The backend includes **14 Pytest suites** under `backend/tests/` covering core algorithms, accuracy, isolation, and UI contract alignment:

| Test File | Focus Area |
|---|---|
| `test_matching_service.py` | Deterministic 50/30/20 compatibility scoring & ranking |
| `test_skill_normalizer_case_insensitive.py` | Case/whitespace-insensitive canonical skill matching & deduplication |
| `test_rag_accuracy_1_4.py` | Hybrid RAG relevance floor, entity filtering & unknown-target protection |
| `test_batch_2_rag_and_matching.py` | RAG + matcher integration checks |
| `test_batch_3_agent_and_resume.py` | Tool-calling agent behavior & PDF/DOCX resume extraction |
| `test_batch_4_auth_explore_roadmap_skills.py` | Auth, Explore Careers, Roadmap generation & Skill Health APIs |
| `test_batch_4_1_quality_corrections.py` | Response quality and grounding regressions |
| `test_batch_5_persistence_compare_progress.py` | Persistence, career comparison & roadmap milestone progress |
| `test_batch_5_2_bug_fixes.py` | Regression checks for batch 5.2 fixes |
| `test_batch_5_3_roadmap_and_skill_fixes.py` | Roadmap stage structure & skill categorization fixes |
| `test_batch_5_4_isolation_and_arrow_fixes.py` | Multi-user data isolation & Markdown arrow formatting |
| `test_batch_5_5_skills_and_roadmap_gating.py` | Skill exclusions & sequential Stage 1 → 2 → 3 gating |
| `test_batch_5_6_inr_salary_and_career_details.py` | INR salary metadata & career detail fields |
| `test_batch_5_8_final_ui_and_saved_careers.py` | Saved careers persistence & final UI contract alignment |

Run tests from `backend/` (with a configured MySQL test database) using:
```powershell
pytest
```

---

## 15. Current Limitations & Future Roadmap

| Area | Current State | Recommended Next Enhancement |
|---|---|---|
| **Password Hashing** | Salted SHA-256 (`hashlib`) | Upgrade to a slow adaptive hash (`bcrypt` or `Argon2`) and add JWT/expiring session tokens with refresh flow. |
| **Dedicated UI Tabs** | `CompareCareersView` and `CareerRoadmapView` exist as files but aren't linked in `Sidebar.tsx` | Wire both views into `AppShell.tsx` navigation for dedicated visual comparison and interactive checkbox roadmaps. |
| **Resume Extraction** | Rule-based keyword extraction (`profile_parser.py`) | Add optional LLM-assisted structured extraction for non-standard resume layouts, keeping human-in-the-loop confirmation mandatory. |
| **RAG Semantic Search** | Offline TF-IDF + lexical + exact matching | Optionally add dense vector embeddings (e.g., sentence-transformers / pgvector) for even richer paraphrase recall while keeping exact-match guards. |
| **Dataset Scope** | 733 structured careers across 50 categories | Expand salary localization, regional licensing exams, and verified live course links; add periodic verification timestamps (`last_verified`). |
| **Skill Health UI** | Implemented in backend API (`/api/v1/skills/health`) | Expose a dedicated Skill Health dashboard in the frontend showing `Robust` / `Developing` / `Action Required` indicators and skill evolution paths. |
| **Observability** | Standard Python logging & `/health` | Add structured request logging, latency metrics, retrieval hit-rate tracking, and automated evaluation dashboards. |
| **Multi-turn Memory** | Budgeted last-2-message history for follow-ups | Add compact session summarization so longer multi-turn counseling stays within TPM budgets without losing context. |

---

## 16. Plain-English Glossary

- **Deterministic Matching:** Scoring careers using fixed mathematical rules (`50%` skills + `30%` interests + `20%` department) so the exact same profile always produces the exact same result—unlike an AI guess that can vary every time.
- **RAG (Retrieval-Augmented Generation):** Looking up verified facts from our own career knowledge base *first* and handing only those relevant facts to the AI model before it writes an answer.
- **TF-IDF Cosine Similarity:** A classic math technique that measures how closely a user's question shares important, distinctive words with a career description—working completely offline without needing a paid vector database.
- **Tool-Calling Agent:** An AI model configured with specific approved functions (tools) it can call to fetch real data (like running our matcher or reading a career record) before composing its final response.
- **Canonical Normalization:** Converting different spellings of the same skill (`python`, `PYTHON`, `Python3`) into one standard ID/name so duplicates and false mismatches never happen.
- **Human-in-the-Loop:** Showing the user extracted resume information inside an editable confirmation card so the *user* verifies accuracy before the app relies on it.
- **TPM (Tokens Per Minute):** A rate limit set by LLM providers (like Groq) on how much text (prompt + response) can be processed per minute. CareerGuide actively trims context budgets to avoid hitting this limit.
- **CORS (Cross-Origin Resource Sharing):** A browser security rule allowing the frontend (`localhost:5173`) to safely call the backend API (`127.0.0.1:8000`).
- **ORM (Object-Relational Mapping):** Using Python classes (`SQLAlchemy` models) to interact with MySQL tables cleanly without writing raw SQL everywhere.
- **Bearer Token:** A unique secret string returned after login that the frontend sends on subsequent requests (`Authorization: Bearer ...`) to prove who the user is.
