# CareerGuide career data

This release uses a **structured 733-career knowledge base** (`backend/app/knowledge/career_kb.json`) as the authoritative career catalog. Each record contains the profile-relevant fields needed by the CTS NPN Career Guidance use case: branch/department compatibility, interests, core/advanced skills, learning paths, courses, certifications and possible job roles.

A **3,000-row synthetic recommendation dataset** (`backend/app/data/career_recommendation_dataset_3000.csv`) is also bundled as a supplementary benchmark/evaluation dataset. A smaller **300+ career catalog** (`backend/app/data/career_catalog_300plus.csv`) is included for dataset inspection and offline experiments.

## How matching works

1. The student supplies **Department/Branch, Skills and Areas of Interest**. Career Goal is not required by the CTS NPN use case and is not used by the deterministic matcher.
2. Skills are canonicalized before comparison.
3. Interests are matched as complete phrases/tokens to avoid false positives such as `Web Development` matching an unrelated `Development` phrase.
4. Department aliases such as `CSE` and `Computer Science Engineering` are normalized before comparison.
5. A deterministic compatibility score combines **50% skill alignment, 30% interest alignment and 20% department alignment**.
6. The top careers are then used to fetch grounded **skills to learn, courses/certifications and possible job roles** from the career knowledge base.
7. Groq is used only as the conversational AI layer for general questions; it does not invent the deterministic match.

The canonical CTS NPN example (CSE + Python + SQL + Data Science) is supported explicitly and returns **Data Analyst** as the first recommended path, followed by other relevant data/AI options.
