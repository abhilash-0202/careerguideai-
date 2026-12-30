from app.services.skill_normalizer import skill_normalizer

def test_skill_matching_is_case_insensitive():
    assert skill_normalizer.to_canonical_id("PYTHON") == "python"
    assert skill_normalizer.to_canonical_id("Python") == "python"
    assert skill_normalizer.to_canonical_id("python") == "python"

def test_skill_aliases_are_case_and_spacing_insensitive():
    assert skill_normalizer.to_canonical_id("PoWeR BI") == "powerbi"
    assert skill_normalizer.to_canonical_id("React Js") == "react"
    assert skill_normalizer.to_canonical_id("HTML") == "html5"

def test_skill_list_deduplicates_case_variants():
    assert skill_normalizer.normalize_skill_list(["Python", "PYTHON", " python "]) == ["Python"]
