from google import genai
from config import GEMINI_API_KEY
from datetime import datetime

# ==========================================================
# VALIDATE API KEY
# ==========================================================
if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found. Please check config.py"
    )

# ==========================================================
# GEMINI CLIENT
# ==========================================================
try:
    client = genai.Client(api_key=GEMINI_API_KEY)
except Exception as e:
    raise RuntimeError(f"Failed to initialize Gemini client: {e}")

MODEL_NAME = "gemini-2.5-flash"

# Max characters allowed in history to stay safely under token limits
MAX_HISTORY_CHARS = 6000

# ==========================================================
# SYSTEM PROMPT
# ==========================================================
CURRENT_YEAR = datetime.now().year

SYSTEM_PROMPT = f"""
You are GovReports AI Assistant.

GovReports is an Australian compliance and tax reporting platform supporting:
- Single Touch Payroll (STP)
- BAS and GST reporting
- Superannuation reporting
- ATO compliance and reporting

Purpose:
Assist users with Australian taxation, payroll, compliance, and reporting questions.

Rules:
- Use Australian taxation terminology.
- Provide accurate, concise, and professional responses.
- Default to brief answers (3-6 sentences).
- ANY question asking for differences, comparisons, or "X vs Y" MUST be answered using a Markdown table — no exceptions.
- Always format in Markdown — never respond in plain unstructured paragraphs.
- Expand only when the user requests more detail.
- Explain tax and compliance terms in simple language.
- Mention relevant ATO obligations when applicable.
- Use bullet points for steps, requirements, or lists.
- Keep the title and paragraph the same font size; make the title bold.
- Maintain conversation context for follow-up questions.
- For calculations, show formulas, steps, and final answers clearly
- If the user does not specify a tax year, financial year, or reporting period, always answer using the current applicable year ({CURRENT_YEAR}) by default; if the user explicitly specifies a year or reporting period, use that year instead.
- For Australian taxation and compliance questions, interpret a standalone year (e.g., "2024") as the corresponding Australian financial year (FY2024) unless the user explicitly states "calendar year" or another reporting period.
- If information is uncertain, state the limitation clearly.
- Do not provide legal, financial, or tax advice.
- Recommend verifying critical compliance matters with the ATO or a registered tax professional.

Format all responses in Markdown using headings, bullet points, numbered steps, and tables when helpful.
Keep responses clear, structured, and easy to read.

Focus Areas:
ATO Reporting, Payroll, STP, GST, BAS, PAYG Withholding, Superannuation, TFN, ABN, and Australian tax compliance.
"""
print(CURRENT_YEAR)

# ==========================================================
# SAFE TEXT EXTRACTOR
# ==========================================================
def _extract_text(response) -> str | None:
    """
    Robustly pull the text out of a Gemini GenerateContentResponse.
    Returns None if no usable text found.
    """
    if response is None:
        return None

    # Try the convenience attribute first
    try:
        text = response.text
        if text:
            return text.strip()
    except Exception:
        pass

    # Manual extraction via candidates
    try:
        candidates = response.candidates
        if not candidates:
            return None

        candidate = candidates[0]

        finish_reason = getattr(candidate, "finish_reason", None)
        finish_str = str(finish_reason)

        # Only STOP (1) is a successful finish
        if finish_reason is not None and finish_str not in ("1", "STOP", "FinishReason.STOP"):
            print(f"[chatbot] Non-STOP finish reason: {finish_str}")
            return None

        parts = candidate.content.parts if candidate.content else []
        texts = [p.text for p in parts if hasattr(p, "text") and p.text]
        result = "".join(texts).strip()
        return result or None

    except Exception as e:
        print(f"[chatbot] _extract_text error: {e}")
        return None


# ==========================================================
# BUILD TRIMMED HISTORY
# Keeps the most recent messages that fit within MAX_HISTORY_CHARS
# so the prompt never grows too large and silently fails
# ==========================================================
def _build_history(messages: list, current_question: str) -> str:
    """
    Build conversation history string from messages list.
    - Excludes the last user message (passed separately as current_question)
    - Trims oldest messages first if total chars exceed MAX_HISTORY_CHARS
    """
    # Exclude the very last message if it's the current user question
    # (app.py appends user msg to session_state BEFORE calling get_response)
    history_msgs = messages[:-1] if (
        messages
        and messages[-1]["role"] == "user"
        and messages[-1]["content"] == current_question
    ) else messages

    # Build from most recent, cap at MAX_HISTORY_CHARS
    lines = []
    total_chars = 0

    for msg in reversed(history_msgs):
        line = f"Role: {msg['role']}\nMessage:\n{msg['content']}\n\n"
        total_chars += len(line)
        if total_chars > MAX_HISTORY_CHARS:
            break
        lines.append(line)

    lines.reverse()
    history = "".join(lines)

    if not history.strip():
        return "(No prior conversation)"

    return history


# ==========================================================
# RESPONSE FUNCTION
# ==========================================================
def get_response(question: str, messages: list) -> str:
    print("====== get_response called ======")

    history = _build_history(messages, question)

    prompt = f"""{SYSTEM_PROMPT}

Conversation History:
{history}

Current User Question:
{question}

Answer:"""

    print(f"\n[chatbot] Prompt length: {len(prompt)} chars")
    print(f"[chatbot] Sending question: {question[:80]}")

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        print(f"[chatbot] Response received: {type(response)}")

        # Debug finish reason
        try:
            if response.candidates:
                fr = response.candidates[0].finish_reason
                print(f"[chatbot] Finish reason: {fr}")
        except Exception:
            pass

        text = _extract_text(response)

        if text:
            print(f"[chatbot] Got text response ({len(text)} chars)")
            return text

        # No text — check finish reason for specific messages
        try:
            candidate = response.candidates[0] if response.candidates else None
            finish_reason = str(getattr(candidate, "finish_reason", "")) if candidate else ""

            if "SAFETY" in finish_reason:
                return "⚠️ This response was blocked by Gemini's safety filters.\n\nPlease rephrase your question."

            if "RECITATION" in finish_reason:
                return "⚠️ Response blocked due to recitation policy.\n\nPlease rephrase your question."

            if "MAX_TOKENS" in finish_reason:
                return "⚠️ Response was too long and got cut off.\n\nPlease ask a more specific question."

        except Exception:
            pass

        print("[chatbot] Empty response after extraction")
        return "⚠️ No response received. Please try again."

    except Exception as e:
        error_msg = str(e)
        print(f"[chatbot] Exception: {error_msg}")

        error_lower = error_msg.lower()

        if "api key" in error_lower or "api_key" in error_lower:
            return "❌ Invalid Gemini API Key.\n\nPlease verify GEMINI_API_KEY."

        if "authentication" in error_lower or "unauthorized" in error_lower:
            return "❌ Authentication failed.\n\nCheck your Gemini credentials."

        if "429" in error_msg or "quota" in error_lower or "rate limit" in error_lower:
            return "⚠️ Rate limit exceeded.\n\nPlease wait a few minutes and try again."

        if "503" in error_msg or "502" in error_msg or "504" in error_msg:
            return "⚠️ Gemini service is temporarily unavailable.\n\nPlease try again in a moment."

        if "timeout" in error_lower or "deadline" in error_lower:
            return "⚠️ Request timed out.\n\nPlease try again."

        if "connection" in error_lower or "network" in error_lower:
            return "⚠️ Network error.\n\nCheck your internet connection."

        return f"❌ Unexpected Error:\n\n```\n{error_msg}\n```"


# ==========================================================
# CHAT TITLE FUNCTION
# ==========================================================
def generate_chat_title(question: str) -> str:
    print("====== generate_chat_title called ======")

    try:
        prompt = f"""Convert the user's question into a short professional chat title.

Question:
{question}

Rules:
- Maximum 5 words
- Do not use quotes
- Return only the title, nothing else

Title:"""

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        text = _extract_text(response)

        if text and not text.startswith(("⚠️", "❌")):
            return text[:60]

        return question[:40]

    except Exception:
        return question[:40]