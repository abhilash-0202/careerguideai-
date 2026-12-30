# CareerGuide Fixes Applied

## Chat answer completeness
- Increased Groq response capacity from 1100 tokens to a configurable 3000-token default.
- Added explicit instructions to complete every requested section.
- Reduced conversation history passed to the model from 6 messages to the most recent 4, while clearly marking the current user question as highest priority.
- Added safeguards against substituting an unsupported career with a similar career.

## Unrelated RAG information
- The project does contain RAG.
- It is a local hybrid RAG implementation: exact career/entity matching + lexical overlap + TF-IDF cosine scoring.
- It does **not** currently use Qdrant or an embedding model.
- Fixed the main leakage bug where a strong first retrieval result caused weak top-k records to also be sent to Groq.
- Retrieval now applies an absolute relevance floor and a relative-to-best-result threshold.
- Chat context is capped to the strongest 3 grounded records.
- Explicit careers and common shorthands such as ML, AI, Data Science, Web Development, Frontend, Backend, and Full Stack are used to restrict current-turn retrieval.
- Added Web Developer aliases for Web Development / Web Dev.
- Updated the PRD so its current architecture matches the implementation.

## Skills
- Skill normalization is now case-insensitive and whitespace-insensitive.
- Examples: `PYTHON`, `Python`, `python`, and ` python ` resolve to the same canonical skill.
- Common formatting variants such as `React Js`, `REACTJS`, `HTML`, and `PoWeR BI` are normalized consistently.
- Added regression tests for case-insensitive skill matching and deduplication.

## Skill add/save delay
- Removed the frontend's false second save request. Previously, the backend could canonicalize `html` to `HTML5`, after which the frontend compared the raw `html` string to `HTML5`, incorrectly assumed persistence failed, and sent another save request.
- Skill/interest add/remove operations now use the latest draft reference directly, avoiding stale React state during rapid clicks.
- Duplicate checks remain case-insensitive.

## Cleanup
- Removed `backend/.env` from the updated distribution. Use `backend/.env.example` and create your own local `.env`.
- Removed `frontend/node_modules` from the distribution; dependencies should be installed with `npm install`.
- Removed generated Python `__pycache__` / `.pyc` files and pytest cache.
- Updated stale RAG tests that referenced deleted Qdrant/embedding services.

## Verification
- Python syntax checks passed for the modified backend files.
- Career knowledge-base JSON validation passed.
- Focused skill normalization checks passed.
- Focused hybrid-RAG retrieval checks passed.
- Frontend TypeScript checking passed during `npm run build`; the final Vite build in this environment could not run because the uploaded `node_modules` had a missing Rollup optional native package. The distribution therefore intentionally excludes `node_modules`; run `npm install` before building locally.
- Full backend pytest execution in this environment was blocked by the environment's missing `pymysql` package / MySQL setup, not by the modified source files.


## TPM / Long-Question Fix (2026-08-19)
- Fixed Groq HTTP 413 `rate_limit_exceeded` errors caused by oversized prompts.
- Old assistant history is no longer sent for self-contained career questions.
- Follow-up history is limited to two short messages.
- Profile, match, and RAG context now have explicit character budgets.
- LLM output is capped at 1,800 tokens by default to leave TPM headroom while still supporting long roadmaps/comparisons.
- Added a compact retry path for Groq token/TPM errors.
- The user sees a normal fallback answer instead of raw Groq billing/TPM error text.
