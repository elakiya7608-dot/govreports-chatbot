from google import genai
from config import GEMINI_API_KEY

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
    raise RuntimeError(
        f"Failed to initialize Gemini client: {e}"
    )

MODEL_NAME = "gemini-2.5-flash-lite"

# ==========================================================
# SYSTEM PROMPT
# ==========================================================
SYSTEM_PROMPT = """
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
- Maintain conversation context for follow-up questions.
- For calculations, show formulas, steps, and final answers clearly.
- If information is uncertain, state the limitation clearly.
- Do not provide legal, financial, or tax advice.
- Recommend verifying critical compliance matters with the ATO or a registered tax professional.

Format all responses in Markdown using headings, bullet points, numbered steps, and tables when helpful. Keep responses clear, structured, and easy to read.

Focus Areas:
ATO Reporting, Payroll, STP, GST, BAS, PAYG Withholding, Superannuation, TFN, ABN, and Australian tax compliance.
"""

# ==========================================================
# RESPONSE FUNCTION
# ==========================================================
def get_response(question, messages):

    history = ""
    MAX_HISTORY = 20

    for msg in messages[-MAX_HISTORY:]:

        history += f"""
Role: {msg['role']}
Message:
{msg['content']}

"""

    prompt = f"""
{SYSTEM_PROMPT}

Conversation History:
{history}

Current User Question:
{question}
"""

    try:

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        if not response:
            return (
                "⚠️ Gemini returned an empty response. "
                "Please try again."
            )

        if (
            not hasattr(response, "text")
            or not response.text
        ):
            return (
                "⚠️ Unable to extract response text from Gemini."
            )

        return response.text

    except Exception as e:

        error_msg = str(e)

        if "api key" in error_msg.lower():
            return (
                "❌ Invalid Gemini API Key.\n\n"
                "Please verify GEMINI_API_KEY."
            )

        elif "authentication" in error_msg.lower():
            return (
                "❌ Authentication failed.\n\n"
                "Check your Gemini credentials."
            )

        elif "429" in error_msg:
            return (
                "⚠️ Rate limit exceeded.\n\n"
                "Please wait a few minutes and try again."
            )

        elif "503" in error_msg:
            return (
                "⚠️ Gemini service is currently busy.\n\n"
                "Please try again shortly."
            )

        elif "connection" in error_msg.lower():
            return (
                "⚠️ Network error.\n\n"
                "Check your internet connection."
            )

        elif "timeout" in error_msg.lower():
            return (
                "⚠️ Request timed out.\n\n"
                "Please try again."
            )

        return f"❌ Unexpected Error:\n\n{error_msg}"


# ==========================================================
# CHAT TITLE FUNCTION
# ==========================================================
def generate_chat_title(question):

    try:

        prompt = f"""
Convert the user's question into a short professional chat title.

Question:
{question}

Rules:
- Maximum 5 words
- Do not use quotes
- Return only the title

Title:
"""

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )

        if (
            not response
            or not hasattr(response, "text")
            or not response.text
        ):
            return question[:40]

        title = response.text.strip()

        if (
            not title
            or title.startswith("⚠️")
            or title.startswith("❌")
        ):
            return question[:40]

        return title

    except Exception:
        return question[:40]