import re
from app.knowledge.knowledge_service import knowledge_service

# Intent phrases make the guard work for technical, non-technical, and ambiguous/exploratory questions.
CAREER_INTENT_TERMS = {
    # Core career concepts
    'career', 'careers', 'job', 'jobs', 'profession', 'professions', 'occupation', 'occupations', 'role', 'roles',
    'career path', 'career paths', 'roadmap', 'roadmaps', 'road map', 'road maps', 'future', 'scope', 'future scope',
    'skills', 'skill', 'learn', 'learning', 'study', 'studies', 'study plan', 'preparation', 'prep',
    # Resources & Courses
    'resource', 'resources', 'course', 'courses', 'certification', 'certifications', 'certificate', 'certificates',
    'book', 'books', 'material', 'materials', 'study material', 'tutorial', 'tutorials', 'free resources',
    'learning path', 'learning resources', 'where to learn', 'how to learn', 'best courses', 'best books',
    # Career progression & job hunting
    'resume', 'resumes', 'cv', 'portfolio', 'project', 'projects', 'capstone', 'mini project', 'major project',
    'interview', 'interviews', 'internship', 'internships',
    'placement', 'placements', 'campus placement', 'salary', 'salaries', 'pay', 'package', 'stipend',
    'income', 'earning', 'recruiter', 'recruiters', 'hiring', 'hire', 'promotion', 'switch', 'switching',
    'switch career', 'career change', 'transition', 'career transition', 'career switch',
    # Guidance, Help & Confusion terms
    'confused', 'confusion', 'confusive', 'not sure', 'lost', 'stuck', 'help', 'help me', 'guide', 'guidance',
    'advice', 'counseling', 'suggest', 'suggestion', 'suggestions', 'recommend', 'recommendation', 'recommendations',
    'options', 'option', 'what should i do', 'what to do', 'where to start', 'how to start', 'where do i begin',
    'how do i begin', 'what next', 'what can i do', 'help me choose', 'which one', 'which career', 'which is better',
    'what should i become', 'what can i become', 'become a', 'work as', 'working as', 'good career', 'best career',
    'career option', 'career options', 'career guidance', 'career advice', 'how do i become', 'how can i become',
    'path to become', 'future career', 'is it a good career', 'is it good', 'worth it', 'is it worth it',
    'after btech', 'after degree', 'after graduation', 'after 12th', 'after college', 'after engineering',
    # Tech shorthands & domains
    'tech', 'non tech', 'non-tech', 'non technical', 'non-technical', 'software', 'coding', 'programming',
    'ai', 'ml', 'aiml', 'ds', 'dl', 'nlp', 'llm', 'genai', 'datascience', 'data science', 'webdev', 'web dev',
    'web development', 'frontend', 'backend', 'fullstack', 'full stack', 'devops', 'cloud', 'cybersecurity',
    'cyber security', 'dsa', 'sde', 'swe', 'ui/ux', 'ui ux', 'product management', 'data analyst', 'data analytics',
    'business analyst', 'business analytics', 'system design', 'machine learning', 'deep learning', 'cloud computing',
    # Non-tech domains
    'creative career', 'business career', 'finance career', 'healthcare career', 'education career', 'law career',
    'government career', 'design career', 'media career', 'sports career', 'music career', 'arts career', 'teaching career',
    'marketing', 'sales', 'human resources', 'hr', 'accounting', 'finance', 'consulting', 'banking', 'management'
}
GREETING_TERMS = {'hi', 'hello', 'hey', 'thanks', 'thank you', 'good morning', 'good evening', 'good afternoon', 'help', 'start'}
NON_CAREER_STRONG = {'weather', 'temperature today', 'recipe', 'movie review', 'football score', 'cricket score', 'stock price today', 'bitcoin price today', 'joke', 'song lyrics', 'translate this'}

# Common occupation words allow an unknown career to reach the Groq API. This is
# important for careers that are not yet present in the local database (for example,
# 'security guard'). The API can then answer instead of the guard rejecting the query.
OCCUPATION_HINTS = {
    'guard', 'developer', 'engineer', 'analyst', 'scientist', 'architect', 'designer',
    'manager', 'consultant', 'teacher', 'professor', 'doctor', 'nurse', 'lawyer',
    'pilot', 'chef', 'cook', 'writer', 'editor', 'journalist', 'photographer',
    'dancer', 'cricketer', 'athlete', 'coach', 'trainer', 'actor', 'actress',
    'musician', 'singer', 'artist', 'therapist', 'psychologist', 'accountant',
    'banker', 'recruiter', 'marketer', 'salesperson', 'entrepreneur', 'farmer',
    'electrician', 'plumber', 'mechanic', 'technician', 'officer', 'counselor',
    'specialist', 'administrator', 'auditor', 'advisor', 'physician', 'surgeon'
}

def _normalise(text: str) -> str:
    t = re.sub(r'[^a-z0-9+#.\- ]+', ' ', (text or '').lower())
    return re.sub(r'\s+', ' ', t).strip()

def is_career_related(text: str) -> bool:
    t = _normalise(text)
    if not t:
        return False
    if t in GREETING_TERMS:
        return True
    if any(term in t for term in NON_CAREER_STRONG):
        return False
    if any(term == t or f" {term} " in f" {t} " for term in CAREER_INTENT_TERMS):
        return True
    # If the user names a known occupation/career, treat it as career intent even without
    # the word "career" (e.g. "dancer", "cricketer", "doctor", "pilot", "machine learning").
    for career in knowledge_service.get_all_careers():
        names = [career.get('name', '')] + (career.get('aliases', []) or [])
        if any(n and re.search(r'\b' + re.escape(n.lower()) + r'\b', t) for n in names):
            return True
    # Occupation words and technical keyword tokens
    tokens = set(t.split())
    if tokens & OCCUPATION_HINTS:
        return True

    # Natural career questions that use first-person future/work/choice language.
    return bool(re.search(r'\b(i want to|i would like to|i am interested in|i like|i enjoy|i know|should i|can i|what can i do|how to|where to|confused|help me|suggest|recommend|which)\b', t) and
                re.search(r'\b(become|work|learn|study|job|future|skills|profession|field|path|choose|pick|option|career|resources|course|roadmap|start|do)\b', t))
