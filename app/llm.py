
import os
import json

from dotenv import load_dotenv
from google import genai

load_dotenv()

MODEL = "gemini-3.5-flash-lite"


# --------------------------------------------------
# 1. LLM AVAILABILITY
# --------------------------------------------------

def get_api_key():
    return (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )


def llm_available() -> bool:
    disabled = os.getenv("DISABLE_LLM", "0").lower()

    return (
        bool(get_api_key())
        and disabled not in {"1", "true", "yes"}
    )


# --------------------------------------------------
# 2. GEMINI API CALL
# --------------------------------------------------

def ask(system: str, user: str, max_tokens: int = 600) -> str:

    api_key = get_api_key()

    if not api_key:
        raise RuntimeError("Gemini API key is not configured.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
{system}

User request:
{user}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    return (response.text or "").strip()


def ask_json(system: str, user: str) -> dict:

    response = ask(
        system + "\nReturn ONLY valid JSON, no markdown.",
        user
    )

    response = response.replace("```json", "")
    response = response.replace("```", "").strip()

    return json.loads(response)


# --------------------------------------------------
# 3. COMPANY NAME MATCHING
# --------------------------------------------------

NAME_JUDGE_SYSTEM = """
You compare a company name with a bank account holder
name for vendor onboarding checks.

Consider:
- Abbreviations
- Legal suffixes
- Transliteration
- Trading names
- DBA names

Return JSON:
{
    "verdict": "same",
    "reason": "One sentence explanation"
}

Allowed verdicts:
same, possibly_same, different
"""


def judge_names(company: str, holder: str) -> dict:

    if not llm_available():
        return {
            "verdict": "possibly_same",
            "reason": "LLM unavailable; manual review required."
        }

    try:
        return ask_json(
            NAME_JUDGE_SYSTEM,
            f"""
            Company: {company}
            Account holder: {holder}
            """
        )

    except Exception:
        return {
            "verdict": "possibly_same",
            "reason": "LLM evaluation unavailable; manual review required."
        }


# --------------------------------------------------
# 4. VENDOR COMMUNICATION
# --------------------------------------------------

MSG_SYSTEM = """
You write emails from a procurement team to vendors.

Rules:
- Be polite and concise.
- Only mention the supplied issues.
- Never invent requirements.
- For pending applications, list required information.
- For rejected applications, be neutral and professional.
- Never expose internal rule IDs or scores.
"""


def template_message(decision, sub) -> str:

    greet = f"Dear {sub.contact_name or (sub.company_name or 'Vendor')},"
    status = decision.status.value

    if status == "approved":

        body = (
            "Thank you for completing vendor onboarding. "
            "Your application has been approved."
        )

    elif status == "pending":

        items = "\n".join(
            f"{i}. {a}"
            for i, a in enumerate(decision.actions_needed, 1)
        )

        body = (
            "Thank you for your submission. We need the following "
            "before we can continue:\n\n"
            f"{items}\n\n"
            "Once we receive these, we will resume our review."
        )

    else:

        body = (
            "Thank you for your interest. Unfortunately, we are "
            "unable to approve your application at this time. "
            "Please contact the procurement team with any questions."
        )

    return (
        f"{greet}\n\n{body}\n\n"
        "Kind regards,\nProcurement Team"
    )


def vendor_message(decision, sub) -> str:

    fallback = template_message(decision, sub)

    if not llm_available():
        return fallback

    try:

        status = decision.status.value

        issues = "\n".join(
            f"- {a}" for a in decision.actions_needed
        )

        prompt = f"""
        Status: {status}
        Vendor: {sub.company_name}
        Contact: {sub.contact_name}

        Issues:
        {issues}
        """

        message = ask(MSG_SYSTEM, prompt)

        return message if message else fallback

    except Exception:
        return fallback


def fallback_message(decision, sub) -> str:
    return template_message(decision, sub)
