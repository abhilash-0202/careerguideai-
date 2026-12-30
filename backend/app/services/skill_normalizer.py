import re
from typing import Dict, Set, Tuple, List

CANONICAL_SKILL_MAP: Dict[str, Tuple[str, Set[str]]] = {
    "statistics_probability": (
        "Statistics & Probability",
        {"statistics & probability", "statistics and probability", "statistics", "stats", "probability"}
    ),
    "scikit_learn": (
        "Scikit-Learn",
        {"scikit-learn", "scikit learn", "sklearn", "scikit"}
    ),
    "matplotlib_seaborn": (
        "Matplotlib/Seaborn",
        {"matplotlib/seaborn", "matplotlib and seaborn", "matplotlib", "seaborn"}
    ),
    "python": (
        "Python",
        {"python", "python3"}
    ),
    "sql": (
        "SQL",
        {"sql", "postgresql", "mysql", "t-sql"}
    ),
    "pandas": (
        "Pandas",
        {"pandas"}
    ),
    "pytorch": (
        "PyTorch",
        {"pytorch"}
    ),
    "tensorflow": (
        "TensorFlow",
        {"tensorflow", "tf"}
    ),
    "docker": (
        "Docker",
        {"docker", "docker/kubernetes"}
    ),
    "aws": (
        "AWS",
        {"aws", "amazon web services"}
    ),
    "fastapi": (
        "FastAPI",
        {"fastapi", "flask", "fastapi/flask", "fastapi & flask"}
    ),
    "java": (
        "Java",
        {"java"}
    ),
    "dsa": (
        "Data Structures & Algorithms",
        {"data structures & algorithms", "data structures and algorithms", "data structures", "algorithms", "dsa"}
    ),
    "git": (
        "Git",
        {"git", "github", "git/github"}
    ),
    "oop": (
        "Object-Oriented Programming",
        {"object-oriented programming", "oop"}
    ),
    "excel": (
        "Excel",
        {"excel", "ms excel"}
    ),
    "powerbi": (
        "PowerBI",
        {"powerbi", "power bi"}
    ),
    "tableau": (
        "Tableau",
        {"tableau"}
    ),
    "data_cleaning": (
        "Data Cleaning",
        {"data cleaning", "data preprocessing", "data cleansing"}
    ),
    "figma": (
        "Figma",
        {"figma"}
    ),
    "user_research": (
        "User Research",
        {"user research", "ux research"}
    ),
    "wireframing": (
        "Wireframing & Prototyping",
        {"wireframing & prototyping", "wireframing", "prototyping"}
    ),
    "html5": (
        "HTML5",
        {"html5", "html"}
    ),
    "css3": (
        "CSS3",
        {"css3", "css"}
    ),
    "javascript": (
        "JavaScript (ES6+)",
        {"javascript (es6+)", "javascript", "js", "es6"}
    ),
    "react": (
        "React.js",
        {"react.js", "react", "reactjs"}
    ),
    "tailwind_css": (
        "Tailwind CSS",
        {"tailwind css", "tailwind"}
    ),
}

class SkillNormalizer:
    def normalize_skill(self, skill_name: str) -> Tuple[str, str]:
        """
        Resolves raw skill string to (canonical_id, display_label).
        Defaults to slugified ID if unknown.
        """
        if not skill_name or not skill_name.strip():
            return ("unknown", "Unknown")

        # Skill matching is intentionally case-insensitive and whitespace-insensitive.
        # Normalize both the user input and every configured alias so values such as
        # "PYTHON", "Python", "python", and "  python  " resolve identically.
        raw_lower = re.sub(r"\s+", " ", skill_name.strip().casefold())

        for canonical_id, (display_label, aliases) in CANONICAL_SKILL_MAP.items():
            normalized_aliases = {
                re.sub(r"\s+", " ", str(alias).strip().casefold())
                for alias in aliases
                if str(alias).strip()
            }
            if raw_lower in normalized_aliases:
                return (canonical_id, display_label)

        # A conservative substring match is useful for variants such as
        # "react js" vs "react.js", but only when the alias is a multi-character
        # phrase. This does not affect unknown skills or single-letter aliases.
        compact_input = re.sub(r"[^a-z0-9+#.]+", "", raw_lower)
        for canonical_id, (display_label, aliases) in CANONICAL_SKILL_MAP.items():
            for alias in aliases:
                normalized_alias = re.sub(r"\s+", " ", str(alias).strip().casefold())
                compact_alias = re.sub(r"[^a-z0-9+#.]+", "", normalized_alias)
                if len(compact_alias) >= 4 and compact_input == compact_alias:
                    return (canonical_id, display_label)

        # Fallback for unrecognized skills
        canonical_id = re.sub(r'[^a-z0-9]+', '_', raw_lower).strip('_')
        return (canonical_id, skill_name.strip())

    def to_canonical_id(self, skill_name: str) -> str:
        return self.normalize_skill(skill_name)[0]

    def to_display_label(self, skill_name: str) -> str:
        return self.normalize_skill(skill_name)[1]

    def normalize_skill_list(self, skills: List[str]) -> List[str]:
        """Returns a deduplicated list of canonical display labels."""
        seen_ids = set()
        normalized_labels = []
        for s in skills:
            cid, label = self.normalize_skill(s)
            if cid not in seen_ids:
                seen_ids.add(cid)
                normalized_labels.append(label)
        return normalized_labels

skill_normalizer = SkillNormalizer()
