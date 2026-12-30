import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.knowledge.knowledge_service import knowledge_service
from app.services.retrieval_service import retrieval_service


def names(query, k=5):
    return [h['payload']['title'] for h in retrieval_service.retrieve_relevant_documents(query, top_k=k)]


def test_rag_exact_dancer():
    result = names('give me roadmap for dancer', 5)
    assert result and result[0] == 'Dancer'


def test_rag_exact_cricketer():
    result = names('what should I do to become a cricketer', 5)
    assert result and result[0] == 'Cricketer'


def test_rag_exact_data_analyst():
    result = names('what skills do I need for a data analyst', 5)
    assert result and result[0] == 'Data Analyst'


def test_rag_transition_keeps_both_named_careers():
    result = names('what challenges would I face changing my career from data analyst to dancer', 8)
    assert 'Data Analyst' in result
    assert 'Dancer' in result


def test_unknown_security_guard_does_not_become_security_engineer():
    result = names('give me a roadmap to become a security guard', 5)
    assert not any('Security Engineer' == name for name in result[:2])


def test_salary_records_are_not_all_identical_for_seeded_core_careers():
    careers = {c['name']: c for c in knowledge_service.get_all_careers()}
    selected = ['Software Developer', 'Data Analyst', 'Data Scientist', 'Machine Learning Engineer', 'AI Engineer']
    salaries = [careers[name].get('salary_range') for name in selected if name in careers]
    assert len(set(salaries)) >= 4
