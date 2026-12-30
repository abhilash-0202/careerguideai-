import logging
from typing import List, Dict, Any, Optional
from groq import Groq, RateLimitError, APIError
from app.config import settings

logger = logging.getLogger("careerguide.groq")

class GroqService:
    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.model = settings.GROQ_MODEL
        self.fallback_models = [self.model, "openai/gpt-oss-120b", "llama-3.1-8b-instant"]
        self._client: Optional[Groq] = None

    @property
    def client(self) -> Groq:
        if not self._client:
            if not self.api_key:
                raise ValueError("GROQ_API_KEY is not configured in backend environment.")
            # Explicitly set max_retries=1 to prevent aggressive looping on 429 errors
            self._client = Groq(api_key=self.api_key, max_retries=1)
        return self._client

    def generate_chat_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.5,
        max_tokens: int = 1200
    ) -> str:
        """
        Generates chat completions with a bounded output budget and history truncated to recent 6 messages.
        Bounded retry: catches RateLimitError (429) without infinite retries.
        """
        if not messages:
            return "How can I assist you with your career goals today?"

        # Truncate history to last 6 messages for token protection
        recent_messages = messages[-6:] if len(messages) > 6 else messages

        system_message = {
            "role": "system",
            "content": (
                "You are CareerGuide AI, a professional career guidance assistant for university students. "
                "Provide helpful, concise, well-structured career advice. "
                "Base recommendations strictly on grounded career facts. "
                "Do not invent false scores or fabricate career facts."
            )
        }

        full_messages = [system_message] + recent_messages

        try:
            response = None
            last_model_error = None
            for candidate in dict.fromkeys(self.fallback_models):
                try:
                    response = self.client.chat.completions.create(
                        model=candidate,
                        messages=full_messages,
                        temperature=temperature,
                        max_tokens=min(max_tokens, 1200),
                    )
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
            return response.choices[0].message.content or "I am ready to help guide your career path."
        except RateLimitError as rle:
            logger.warning(f"Groq RateLimitError (429): {rle}")
            return "⚠️ Rate limit notice: The Groq API rate limit has been reached. Please wait a moment before sending your next request."
        except APIError as ae:
            logger.error(f"Groq API Error: {ae}")
            return f"⚠️ Service Notice: The AI service encountered an error ({ae.message if hasattr(ae, 'message') else str(ae)}). Please try again."
        except Exception as e:
            logger.error(f"Unexpected Groq service error: {e}")
            if "429" in str(e) or "rate limit" in str(e).lower():
                return "⚠️ Rate limit notice: The Groq API rate limit has been reached. Please wait a moment before sending your next request."
            return f"⚠️ Service Notice: Error connecting to Groq AI service. ({str(e)})"

groq_service = GroqService()
