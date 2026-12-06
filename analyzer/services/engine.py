"""Run one resume-to-job analysis."""
from analyzer.services.coaching import fallback_suggestions, generate_ai_suggestions
from analyzer.services.scoring import compare_skills, overall_score, semantic_similarity


def build_report(resume_text, job_description):
    comparison = compare_skills(resume_text, job_description)
    semantic_score = semantic_similarity(resume_text, job_description)
    skill_score = comparison["skill_score"]
    combined = overall_score(skill_score, semantic_score)
    ai_text = generate_ai_suggestions(
        resume_text,
        job_description,
        comparison,
        skill_score,
        semantic_score,
    )
    if ai_text:
        suggestions = ai_text
        ai_available = True
    else:
        suggestions = fallback_suggestions(
            comparison["matched_skills"],
            comparison["missing_skills"],
            comparison["required_skills"],
        )
        ai_available = False

    return {
        **comparison,
        "semantic_score": semantic_score,
        "overall_score": combined,
        "suggestions": suggestions,
        "ai_available": ai_available,
    }
