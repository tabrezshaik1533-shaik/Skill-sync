"""Resume coaching.

Gemini is used when GEMINI_API_KEY is set. If the API is missing or the call
fails, SkillSync keeps the original skill-gap guidance so analysis still finishes.
"""
import logging
import os

logger = logging.getLogger("analyzer")


def fallback_suggestions(matched_skills, missing_skills, required_skills):
    if not required_skills:
        return (
            "No recognized technical skills were found in the job description. "
            "The text similarity score still compares the wording of your resume "
            "with the role. Name specific tools and technologies in the job "
            "description for a skill-by-skill gap list."
        )
    if missing_skills:
        return (
            "Consider learning or gaining experience in: "
            + ", ".join(missing_skills)
            + ". Highlight relevant projects and practical experience where applicable."
        )
    if matched_skills:
        return (
            "Excellent! Your resume contains all the recognized skills required "
            "by this job description. Continue improving your projects and experience."
        )
    return (
        "No matching skills found. Add concrete tools from the job description "
        "to your resume only where you have used them."
    )


def _ai_disabled():
    return os.getenv("SKILLSYNC_DISABLE_AI", "").strip().lower() in {"1", "true", "yes", "on"}


def generate_ai_suggestions(resume_text, job_description, comparison, skill_score, semantic_score):
    """Return Gemini coaching text, or None when it cannot be produced."""
    if _ai_disabled():
        return None

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    model_name = os.getenv("GEMINI_MODEL", "gemini-4-hydrogen").strip() or "gemini-4-hydrogen"
    skill_label = "not available" if skill_score is None else f"{skill_score}%"
    prompt = f"""
You are a careful career coach. Use only the resume and job description below.
Do not invent employers, degrees, dates, or metrics that are not written in the resume.
Do not claim the candidate has a skill that is listed as missing.

Resume:
{resume_text[:8000]}

Job description:
{job_description[:8000]}

Matched skills: {", ".join(comparison["matched_skills"]) or "none"}
Missing skills: {", ".join(comparison["missing_skills"]) or "none"}
Other skills found on the resume: {", ".join(comparison["resume_skills"]) or "none"}
Skill coverage: {skill_label}
Text similarity: {semantic_score}%

Write plain text with these headings, and 2 or 3 short bullets under each:
Strengths
Gaps
Resume edits
Skills to learn
Project ideas
""".strip()

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=model_name, contents=prompt)
        text = (getattr(response, "text", None) or "").strip()
    except Exception as exc:
        logger.warning("Gemini coaching failed: %s", type(exc).__name__)
        return None

    if not text:
        return None
    return text[:8000]
