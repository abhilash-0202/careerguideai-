# CareerGuide Hybrid RAG

CareerGuide now uses a conservative hybrid retrieval-augmented generation pipeline.

## Flow

1. Detect the current user question and intent.
2. Retrieve career records using exact career-name matching + weighted lexical overlap + TF-IDF cosine similarity.
3. For named careers, restrict retrieved context to the careers explicitly named in the current question.
4. Only pass sufficiently relevant records to Groq.
5. If retrieval is weak or the career is not in the knowledge base, do not force an unrelated record; the agent uses the configured Groq API path.
6. Roadmap requests are resolved against the career named in the current turn and generated specifically for that career.

## Why hybrid retrieval

Exact matching prevents dangerous substitutions such as `security guard` -> `security engineer`, while TF-IDF retrieval handles natural variations such as `pay`, `earnings`, `skills to learn`, and career-transition phrasing.

This is an offline vector-space RAG implementation and does not require Qdrant or a separate embedding service.


## Relevance safeguards

The retriever drops weak tail results after a strong match and the chat layer keeps only the strongest relevant records. Explicit career names and common shorthands (for example, ML and Web Development) are used to restrict the retrieved context for the current turn. This prevents a strong match such as "Data Scientist" from accidentally sending unrelated career records to the LLM.

## Answer length

The Groq output limit is configurable through `GROQ_MAX_OUTPUT_TOKENS` and defaults to 3000 so multi-section career answers, comparisons, roadmaps, and resource lists are not cut off prematurely.
