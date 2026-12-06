"""Skill coverage and TF-IDF similarity between a resume and a job description."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from analyzer.services.skills import extract_skills


def compare_skills(resume_text, job_description):
    resume_skills = extract_skills(resume_text)
    required_skills = extract_skills(job_description)
    resume_set = set(resume_skills)
    matched = [skill for skill in required_skills if skill in resume_set]
    missing = [skill for skill in required_skills if skill not in resume_set]
    if required_skills:
        skill_score = round((len(matched) / len(required_skills)) * 100)
    else:
        skill_score = None
    return {
        "resume_skills": resume_skills,
        "required_skills": required_skills,
        "matched_skills": matched,
        "missing_skills": missing,
        "skill_score": skill_score,
    }


def semantic_similarity(resume_text, job_description):
    """Cosine similarity of TF-IDF vectors, returned as an integer percent."""
    left = " ".join((resume_text or "").split())
    right = " ".join((job_description or "").split())
    if not left or not right:
        return 0

    vectorizer = TfidfVectorizer(stop_words="english", max_features=5000)
    try:
        matrix = vectorizer.fit_transform([left, right])
    except ValueError:
        return 0

    score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    score = max(0.0, min(1.0, score))
    return int(round(score * 100))


def overall_score(skill_score, semantic_score):
    """Weight catalog coverage more heavily than wording overlap."""
    if skill_score is None:
        return semantic_score
    return int(round((skill_score * 0.7) + (semantic_score * 0.3)))
