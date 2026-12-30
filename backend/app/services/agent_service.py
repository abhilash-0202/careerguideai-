import json
import logging
import re
from typing import List, Dict, Any, Tuple
from groq import Groq, RateLimitError, APIError
from app.config import settings
from app.services.matching_service import matching_service, UserProfileInput
from app.knowledge.knowledge_service import knowledge_service
from app.services.retrieval_service import retrieval_service

logger = logging.getLogger("careerguide.agent")

# Define Agent Tools Schema
AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "evaluate_career_matches",
            "description": "Evaluates deterministic compatibility scores for a student profile against all core careers in the knowledge base.",
            "parameters": {
                "type": "object",
                "properties": {
                    "department": {"type": "string", "description": "Student academic major or department from the saved profile. Do not invent one."},
                    "skills": {"type": "array", "items": {"type": "string"}, "description": "Confirmed skills from the saved profile or explicitly stated by the user"},
                    "interests": {"type": "array", "items": {"type": "string"}, "description": "Interests from the saved profile or explicitly stated by the user"},
                    "career_goals": {"type": "array", "items": {"type": "string"}, "description": "Career goals from the saved profile or explicitly stated by the user"}
                },
                "required": ["skills"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_career_knowledge",
            "description": "Searches the local structured career knowledge base for detailed career facts, skills, courses, roles, and learning paths. No external vector database is required.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query about careers, skills, or learning paths"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_career_details",
            "description": "Retrieves comprehensive grounded facts for a specific career ID e.g. data-scientist, software-developer.",
            "parameters": {
                "type": "object",
                "properties": {
                    "career_id": {"type": "string", "description": "Unique career ID e.g. data-scientist, software-developer"}
                },
                "required": ["career_id"]
            }
        }
    }
]

class AgentService:
    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL
        self.fallback_models = [self.model, "openai/gpt-oss-120b", "llama-3.1-8b-instant"]
        self._client = None

    @property
    def client(self) -> Groq:
        if not self._client:
            if not self.api_key:
                raise ValueError("GROQ_API_KEY is not configured.")
            self._client = Groq(api_key=self.api_key, max_retries=1)
        return self._client

    def execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Executes local deterministic tools and returns serialized result."""
        try:
            if tool_name == "evaluate_career_matches":
                profile = UserProfileInput(
                    department=arguments.get("department") or None,
                    skills=arguments.get("skills", []),
                    interests=arguments.get("interests", []),
                    career_goals=arguments.get("career_goals", [])
                )
                res = matching_service.evaluate_profile_full(profile, top_n=3)
                return res.match_summary_text

            elif tool_name == "search_career_knowledge":
                query = arguments.get("query", "")
                rag_hits = retrieval_service.retrieve_relevant_documents(query, top_k=4)
                rag_hits = [h for h in rag_hits if float(h.get("score", 0.0) or 0.0) >= 0.30]
                if rag_hits:
                    hit_texts = [f"[RELEVANT: {h.get('payload', {}).get('title', 'Fact')}] ({h.get('score', 0.0):.2f}): {h.get('payload', {}).get('content', '')}" for h in rag_hits]
                    return "RAG Knowledge Base Context:\n" + "\n".join(hit_texts)
                
                kb_results = knowledge_service.search_careers(query)
                if kb_results:
                    return f"Found {len(kb_results)} careers: " + ", ".join([c["name"] for c in kb_results])
                return "No explicit knowledge base entries found matching query."

            elif tool_name == "get_career_details":
                career_id = arguments.get("career_id", "")
                career = knowledge_service.get_career_by_id(career_id)
                if career:
                    return (
                        f"Career: {career['name']} ({career['category']})\n"
                        f"Description: {career['description']}\n"
                        f"Core Skills: {', '.join(career['core_skills'])}\n"
                        f"Advanced Skills: {', '.join(career['advanced_skills'])}\n"
                        f"Job Roles: {', '.join(career['job_roles'])}\n"
                        f"Courses: {', '.join(career.get('courses', []))}"
                    )
                return f"Career with ID '{career_id}' not found."

            return f"Unknown tool: {tool_name}"
        except Exception as e:
            logger.error(f"Error executing agent tool '{tool_name}': {e}")
            return f"Tool execution error: {str(e)}"

    @staticmethod
    def _clean_response(text: str) -> str:
        """Turn raw LLM output into clean, beautifully structured Markdown."""
        if not text:
            return "I am ready to help with your career questions."

        text = text.replace("\r", "")
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</?(?:p|div|span|strong|em|section)[^>]*>", "", text, flags=re.IGNORECASE)

        # 1. Sanitize broken pseudo-tables where rows contain embedded bullets and pipes
        # e.g., '• Bullet text... | | 2 | Career Name | 85% |'
        def replace_embedded_row(m):
            rank = m.group(1).strip()
            career = m.group(2).strip()
            score = m.group(3).strip()
            score_clean = re.sub(r"[^0-9%]+", "", score)
            score_str = f" ({score_clean} Fit)" if score_clean else (f" ({score})" if score else "")
            return f"\n\n### {rank}. {career}{score_str}\n"

        # Pattern: '| | \d+ | Career | Score |'
        text = re.sub(r"\|\s*\|\s*(\d+)\s*\|\s*([^|\n]+?)\s*\|\s*([^|\n]+?)\s*\|(?:\s*\|)?", replace_embedded_row, text)
        # Pattern: '| \d+ | Career | Score |'
        def replace_top_row(m):
            rank = m.group(1).strip()
            career = m.group(2).strip()
            score = m.group(3).strip()
            score_clean = re.sub(r"[^0-9%]+", "", score)
            score_str = f" ({score_clean} Fit)" if score_clean else (f" ({score})" if score else "")
            return f"### {rank}. {career}{score_str}"

        text = re.sub(r"(?m)^\|\s*(\d+)\s*\|\s*([^|\n]+?)\s*\|\s*([^|\n]+?)\s*\|?\s*$", replace_top_row, text)

        # Clean table headers if broken table was converted to cards
        if re.search(r"### \d+\.", text):
            text = re.sub(r"(?im)^\|\s*(?:RANK|#|NO\.?)\s*\|\s*CAREER\s*\|[^\n]+\n(?:\|[-: |]+\n)?", "", text)

        # Remove repetitive pseudo-table header lines
        pseudo_headers = [
            r"(?i)(?:^|\n)\s*Resource\s+Type\s*[—-]\s*Title\s*(?:/\s*Provider)?\s*[—-]\s*What\s+You['’]?ll\s+Gain\s*[—-]\s*Link\s*",
            r"(?i)(?:^|\n)\s*Stage\s*[—-]\s*Action\s*[—-]\s*Resources(?:\s*\([^\n)]*\))?\s*",
            r"(?i)(?:^|\n)\s*Category\s*[—-]\s*Resource\s*[—-]\s*Link\s*",
            r"(?i)(?:^|\n)\s*Role\s*[—-]\s*Key\s+Skills\s*[—-]\s*Average\s+Salary\s*",
        ]
        for ph in pseudo_headers:
            text = re.sub(ph, "\n", text)

        resource_keywords = r"(?:Course|Specialization|Book|Learning Path|Hands-On Lab|Hands-On Project|Interactive Lab|Platform|Certification|Tutorial|Documentation|Community|Tool|Article)"

        # Split distinct resource items that follow a link or appear mid-paragraph
        text = re.sub(rf"(https?://\S+)\s+({resource_keywords}\s*[—-]\s*)", r"\1\n- \2", text)
        text = re.sub(rf"(?m)^({resource_keywords}\s*[—-]\s*)", r"- \1", text)

        # Process line by line
        lines = []
        in_table = False
        table_lines = []

        raw_lines = text.split("\n")
        for raw in raw_lines:
            line = raw.strip()
            if not line or line in ("-", "*", "•", "—"):
                if in_table and table_lines:
                    lines.extend(table_lines)
                    table_lines = []
                    in_table = False
                if not line:
                    lines.append("")
                continue

            # Strip trailing stray pipes on bullet lines
            if line.startswith(("-", "*", "•")) and line.endswith("|"):
                line = re.sub(r"\s*\|+$", "", line)

            # Detect standard markdown table rows (only if at least 2 columns)
            if line.startswith("|") and line.endswith("|") and line.count("|") >= 3:
                in_table = True
                table_lines.append(line)
                continue
            elif in_table:
                lines.extend(table_lines)
                table_lines = []
                in_table = False

            # Convert dashed pseudo-table rows: "1 — Git — Learn basics" -> "1. **Git**\n   - Learn basics"
            m_numbered_dash = re.match(r"^(\d+)\s*[—-]\s*([^\n—-]+?)\s*[—-]\s*(.+)$", line)
            if m_numbered_dash:
                line = f"{m_numbered_dash.group(1)}. **{m_numbered_dash.group(2).strip()}**\n   - {m_numbered_dash.group(3).strip()}"

            # Convert resource bullet lines: "Course — Title — Platform — Detail — URL" -> "- **Course: Title** (Platform) — Detail — [Link](URL)"
            m_res = re.match(rf"^(?:-\s*)?({resource_keywords})\s*[—-]\s*([^—\n]+?)\s*[—-]\s*([^—\n]+?)\s*[—-]\s*(.+)$", line)
            if m_res:
                rtype = m_res.group(1).strip()
                rtitle = m_res.group(2).strip()
                rdetail1 = m_res.group(3).strip()
                rdetail2 = m_res.group(4).strip()
                line = f"- **{rtype}: {rtitle}** ({rdetail1}) — {rdetail2}"

            # If line starts with bullet symbols like • or ·
            line = re.sub(r"^[•·]\s*", "- ", line)
            # Convert arrow symbols
            line = line.replace("->", "→").replace("=>", "→")

            lines.append(line)

        if in_table and table_lines:
            lines.extend(table_lines)

        text = "\n".join(lines)

        # Split multiple bullets that ended up on one line
        text = re.sub(r"\s+[•·]\s+", "\n- ", text)

        # Make common section labels actual headings
        heading_labels = [
            "Top Career Matches for You", "Quick Summary of Gaps to Address",
            "Why It Can Fit You", "Core Skills & Knowledge Needed",
            "Next Steps", "Recommended Next Steps", "Skill Gaps",
            "Career Outlook", "Education Path", "Recommended Learning Resources",
            "Free & Paid Courses", "Essential Books", "Hands-On Practice & Projects",
            "Certifications & Communities", "Step-by-Step Learning Roadmap",
            "Salary & Market Demand", "Job Roles & Specializations",
        ]
        for label in heading_labels:
            text = re.sub(rf"(?im)^\s*(?:#{1,6}\s*)?{re.escape(label)}\s*:?\s*$", f"## {label}", text)

        # Convert standalone raw URLs into markdown links if not already linked
        def format_url_link(match):
            url = match.group(0).rstrip(".,;)")
            m_domain = re.search(r"https?://(?:www\.)?([a-zA-Z0-9-]+)\.", url)
            label = m_domain.group(1).capitalize() if m_domain else "Visit Resource"
            return f"[{label}]({url})"

        text = re.sub(r"(?<!\]\()(https?://[^\s\)]+)", format_url_link, text)

        # Remove repeated whitespace while preserving Markdown paragraph breaks
        text = re.sub(r"[ \t]{2,}", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _compact_context(text: str, max_chars: int) -> str:
        """Bound prompt context so Groq TPM limits cannot be exceeded by KB/history."""
        text = re.sub(r"\s+", " ", text or "").strip()
        if len(text) <= max_chars:
            return text
        # Keep the beginning because it contains labels/titles and the most
        # important grounded facts; mark truncation explicitly.
        return text[:max_chars].rstrip() + " …[context trimmed]"

    @staticmethod
    def _build_budgeted_history(conversation_history, user_message: str):
        """Only retain history when the current question genuinely needs it."""
        history = conversation_history or []
        q = (user_message or "").lower()
        follow_up_markers = (
            "that career", "this career", "that option", "this option",
            "as mentioned", "above", "previous", "earlier", "same career",
            "what about it", "what about that", "continue", "more about it",
        )
        # Explicit career questions are self-contained; sending old long answers
        # only wastes TPM and can cause answer drift.
        needs_history = any(m in q for m in follow_up_markers)
        if not needs_history:
            return []
        selected = history[-2:]
        return [
            {
                "role": m.get("role", "user"),
                "content": AgentService._compact_context(m.get("content", ""), 900),
            }
            for m in selected
        ]

    def run_agent_conversation(
        self,
        conversation_history: List[Dict[str, str]],
        user_message: str,
        profile_context: str = "",
        match_context: str = "",
        rag_context: str = ""
    ) -> str:
        """
        Orchestrates tool calling loop with bounded Groq retries and capped completions.
        """
        system_prompt = (
            "You are CareerGuide AI, a top-tier, empathetic, highly knowledgeable professional career counselor for university students and graduates. "
            "Your guidance must be clear, neat, highly professional, encouraging, and simple to understand without unnecessary technical jargon. "
            "You cover both technical and non-technical career paths across technology, data, AI, product, business, finance, healthcare, design, media, arts, law, government, and trades.\n\n"
            "### Core Guidelines:\n"
            "1. **Directly Answer the User's Message**: Address the user's exact current inquiry first. If the user asks a conversational question (e.g. 'why only machine learning', 'what about web development?', 'can I switch to product management?'), answer their question with empathy and insight, explaining the reasons and trade-offs rather than outputting a generic career list.\n"
            "2. **Career Recommendations & Ranked Options** (e.g. 'non-technical career options', 'recommend careers based on my profile', 'ranked career options'):\n"
            "   - Format each career as a structured **Numbered Card**:\n"
            "     - `### [Rank]. [Icon] [Career Name] ([Compatibility]% Fit)`\n"
            "     - **🎯 Why It Fits Your Profile**: 2-3 clean bullet points highlighting how their specific strengths and interests align.\n"
            "     - **🛠️ Key Skills Needed**: Comma-separated list of core skills/tools.\n"
            "     - **💰 Market Outlook & Salary**: Realistic entry-to-mid compensation range and demand in India.\n"
            "     - **🚀 Recommended Next Step**: 1 clear, actionable task (e.g. project, course, or certification).\n"
            "   - **STRICT TABLE RULE**: NEVER put multi-line bullet points or long descriptions inside markdown table cells. Tables must only be used for compact 1-line summary data (e.g., `| Rank | Career | Category | Salary Range |`). Detailed explanations MUST be in cards/bullet points below.\n"
            "3. **Career Comparison Inquiries** (e.g. 'compare careers', 'compare X vs Y', 'which is better between A and B'):\n"
            "   - Start with a concise, neat **Overview Table** (strictly 4 columns: `| Career | Primary Focus | Must-Have Skills | Salary & Demand (India) |` with short single-line cells).\n"
            "   - Follow with structured **Deep Dive Cards** for each compared career (`### [Icon] [Career Name]`, `🎯 Core Focus`, `🛠️ Must-Have Skills`, `👍 Top Advantages`, `⚠️ Key Challenges`, `🧭 Best Suited For`).\n"
            "   - End with a **💡 Career Counselor's Verdict & Next Steps** tailored to the student's profile.\n"
            "4. **Skill Gap Analysis Inquiries**:\n"
            "   - `## 🎯 Target Career: [Career Name] ([Match Score]% Compatibility)`\n"
            "   - `### ✅ Skills You Already Have`: Confirmed skills list.\n"
            "   - `### 🚀 Priority 1: Core Fundamentals to Build First`: Missing core skills with reasons.\n"
            "   - `### 📈 Priority 2: Advanced & Production Skills`: Next-tier skills.\n"
            "   - `### 🛠️ Practical Projects & Recommended Courses`: Projects and course recommendations.\n"
            "5. **Resource & Course Inquiries**: Organize with clear headings (`## 🎓 Free & Paid Courses`, `## 📖 Recommended Books & Guides`, `## 💻 Hands-on Practice & Labs`, `## 📜 Industry Certifications`). Format each item on its own bullet line: `- **[Course/Book Title]** (Provider/Author) — Key learning focus — [Platform](URL)`.\n"
            "6. **Confused / Exploratory Queries** ('I am confused', 'what should I do?'): Provide an encouraging 3-part guide (Self-Assessment → 2-3 Contrasting Paths → 1-Week Action Experiment) + 2-3 quick diagnostic questions.\n"
            "7. **Neat & Professional Formatting**: Use headings (`#`, `##`, `###`), bold terms (`**text**`), clean bullet points (`- `), and proper markdown links (`[Label](url)`). Every bullet point MUST be on its own line. NEVER output raw HTML tags like `<br>`. Avoid dense walls of text.\n"
            "7A. **Roadmap Formatting Rule (STRICT)**: For any roadmap, learning plan, career path, stage breakdown, or step-by-step learning plan, NEVER use a markdown table for the roadmap itself. Use numbered sections/cards instead. Each stage MUST use a clear heading, then Goal, Skills to build, Projects, and Expected outcome with bullets. Keep the 1-week action plan as Day 1 through Day 7 headings and bullets. Do not place `|` table separators in roadmap content.\n"
            "7B. **Table Safety Rule**: Use markdown tables only when they are truly useful and only when every row is complete and each cell stays on one physical line. Never put bullets, paragraph breaks, or multiple sentences separated by newlines inside a table cell. If a table might become long, use headings and bullets instead.\n"
            "8. **Grounding**: Seamlessly incorporate verified facts from the grounded knowledge base context below. Never fabricate statistics or job guarantees.\n"
            "9. **Current-turn relevance is mandatory**: Answer the CURRENT USER QUESTION, not an older question. Conversation history is only for resolving genuine follow-ups. Ignore any retrieved record that does not directly match the user's current career/entity/topic. Never combine unrelated career records just because they appear in context.\n"
            "10. **Completeness**: Finish every requested section. Do not stop after the first few bullets or leave a table/card/roadmap incomplete. For a multi-part question, answer every part in the same response.\n"
            "10A. **No Generic Roadmap Templates**: Never mix content from unrelated careers into a roadmap. Use only the supplied current-career facts. If the target career is unknown or unsupported, ask the user to specify the career instead of inventing a generic roadmap.\n"
            "11. **Unknown or unsupported career**: If the requested career is not in the grounded knowledge base, do not substitute a similar career. Clearly say the local KB does not contain it and then answer generally through the AI path.\n"
            "12. **No placeholders or template leakage**: Never output placeholder text such as `[Course Title]`, `[Book Title]`, `Industry Weekly`, `Podcast Name`, `CAD`, `PMP`, `LEED`, or examples belonging to another profession unless those exact items are present in the retrieved record for the user's current career. Do not copy a generic roadmap template from memory.\n\n"
            f"STUDENT PROFILE (grounded, compact):\n{self._compact_context(profile_context, 1000)}\n"
            f"MATCH CONTEXT (use only when relevant):\n{self._compact_context(match_context or '', 2200)}\n"
            f"RAG CONTEXT (use only records directly relevant to the current question):\n{self._compact_context(rag_context or '', 5200)}"
        )

        recent_history = self._build_budgeted_history(conversation_history, user_message)
        messages = [{"role": "system", "content": system_prompt}] + recent_history + [
            {
                "role": "user",
                "content": f"CURRENT USER QUESTION (highest priority):\n{user_message}"
            }
        ]

        try:
            # First LLM call: check if tool call is needed. If the configured
            # model is unavailable for the current Groq project, fall back to
            # another currently supported model instead of returning a 404.
            response = None
            active_model = self.model
            last_model_error = None
            for candidate in dict.fromkeys(self.fallback_models):
                try:
                    response = self.client.chat.completions.create(
                        model=candidate,
                        messages=messages,
                        tools=AGENT_TOOLS,
                        tool_choice="auto",
                        temperature=0.4,
                        max_tokens=min(settings.GROQ_MAX_OUTPUT_TOKENS, 1800)
                    )
                    active_model = candidate
                    break
                except APIError as model_error:
                    error_text = str(model_error).lower()
                    if getattr(model_error, "status_code", None) == 404 or "model_not_found" in error_text or "does not exist" in error_text:
                        last_model_error = model_error
                        logger.warning(f"Groq model '{candidate}' unavailable; trying fallback model.")
                        continue
                    raise
            if response is None:
                raise last_model_error or RuntimeError("No supported Groq model is available.")

            msg = response.choices[0].message
            if msg.tool_calls:
                # Append assistant tool call request
                messages.append(msg)

                # Process tool calls
                for tool_call in msg.tool_calls:
                    fn_name = tool_call.function.name
                    try:
                        fn_args = json.loads(tool_call.function.arguments)
                    except Exception:
                        fn_args = {}

                    logger.info(f"Agent invoking tool '{fn_name}' with args {fn_args}")
                    tool_result = self.execute_tool(fn_name, fn_args)

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_result
                    })

                # Second LLM call: summarize tool output for user
                final_resp = self.client.chat.completions.create(
                    model=active_model,
                    messages=messages,
                    temperature=0.5,
                    max_tokens=min(settings.GROQ_MAX_OUTPUT_TOKENS, 1800)
                )
                return self._clean_response(final_resp.choices[0].message.content or "I have processed your request based on our verified career database.")
            else:
                return self._clean_response(msg.content or "I am ready to assist you with your career questions.")

        except RateLimitError as rle:
            logger.warning(f"Groq RateLimitError (429) in agent: {rle}")
            return "⚠️ Rate limit notice: The Groq API rate limit has been reached. Please wait a moment before sending your next request."
        except APIError as ae:
            error_text = str(ae).lower()
            # Groq may report prompt-size/TPM exhaustion as HTTP 413. Retry once
            # with a deliberately tiny, no-history prompt instead of exposing the
            # raw billing/rate-limit message to the user.
            if any(marker in error_text for marker in (
                "rate_limit_exceeded", "tokens per minute", "requested", "limit 8000",
            )):
                try:
                    compact_system = (
                        "You are CareerGuide AI. Answer the CURRENT USER QUESTION directly and completely. "
                        "Use only the supplied relevant facts; never substitute unrelated careers. "
                        "Keep the answer structured with headings/bullets and finish all requested sections.\n\n"
                        f"{self._compact_context(profile_context, 500)}\n"
                        f"{self._compact_context(rag_context or '', 1800)}"
                    )
                    retry = self.client.chat.completions.create(
                        model=self.model,
                        messages=[
                            {"role": "system", "content": compact_system},
                            {"role": "user", "content": f"CURRENT USER QUESTION:\n{user_message}"},
                        ],
                        temperature=0.4,
                        max_tokens=1200,
                    )
                    return self._clean_response(retry.choices[0].message.content or "I could not generate the answer yet. Please try again.")
                except Exception as retry_error:
                    logger.error(f"Compact Groq retry failed: {retry_error}")
            logger.error(f"Groq API Error in agent: {ae}")
            return f"⚠️ Service Notice: The AI agent encountered an error ({ae.message if hasattr(ae, 'message') else str(ae)}). Please try again."
        except Exception as e:
            logger.error(f"Unexpected agent service error: {e}")
            if "429" in str(e) or "rate limit" in str(e).lower():
                return "⚠️ Rate limit notice: The Groq API rate limit has been reached. Please wait a moment before sending your next request."
            return f"⚠️ Service Notice: Error connecting to Groq AI agent. ({str(e)})"

    def run_agent_pipeline(self, conversation_history, user_message, profile_context="", match_context=None, rag_context=None):
        answer = self.run_agent_conversation(
            conversation_history=conversation_history,
            user_message=user_message,
            profile_context=profile_context,
            match_context=match_context or "",
            rag_context=rag_context or ""
        )
        return answer, [], None

agent_service = AgentService()
