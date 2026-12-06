"""Skill catalog and keyword extraction.

Keywords use the same word-boundary rules as the original SkillSync matcher
so short tokens such as "java" do not match inside "javascript".
"""
import re

SKILLS = {
    "Python": ["python"],
    "Java": ["java"],
    "C++": ["c++"],
    "C#": ["c#", "csharp"],
    "HTML": ["html"],
    "CSS": ["css"],
    "JavaScript": ["javascript", "js"],
    "TypeScript": ["typescript"],
    "Flask": ["flask"],
    "Django": ["django"],
    "FastAPI": ["fastapi"],
    "React": ["react", "reactjs"],
    "Next.js": ["next.js", "nextjs"],
    "Node.js": ["node.js", "nodejs"],
    "SQL": ["sql", "mysql", "postgresql", "postgres"],
    "MongoDB": ["mongodb"],
    "Redis": ["redis"],
    "REST API": ["rest api", "restful api", "restful"],
    "GraphQL": ["graphql"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning"],
    "Data Science": ["data science"],
    "NLP": ["nlp", "natural language processing"],
    "Generative AI": ["generative ai", "genai"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Git": ["git", "github"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure"],
    "GCP": ["gcp", "google cloud"],
    "Linux": ["linux"],
    "CI/CD": ["ci/cd", "cicd", "continuous integration"],
    "Excel": ["excel"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Communication": ["communication"],
    "Problem Solving": ["problem solving"],
}


def extract_skills(text):
    """Return catalog skills whose keywords appear in text."""
    if not text:
        return []

    haystack = text.lower()
    found = []
    for skill, keywords in SKILLS.items():
        for keyword in keywords:
            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(keyword.lower())
                + r"(?![a-z0-9])"
            )
            if re.search(pattern, haystack):
                found.append(skill)
                break
    return found
