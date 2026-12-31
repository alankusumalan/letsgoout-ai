import pytest

from knowledge_base import tokens, source_documents, search_knowledge, grounded_answer


def test_source_documents_have_unique_ids():
    docs = source_documents()
    assert len(docs) >= 23
    assert len({row['source_id'] for row in docs}) == len(docs)
    assert all(row['text'] and row['title'] for row in docs)


@pytest.mark.parametrize('query,expected', [
    ('windbreaker rain jacket', 'product:LGO-004'),
    ('hiking footwear fit', 'guide:fit'),
    ('cold weather layering', 'guide:cold'),
    ('How can I plan my budget for a hike', 'guide:budget'),
    ('what to bring camping', 'guide:camping'),
])
def test_known_questions_retrieve_expected_source(query, expected):
    assert expected in [row['source_id'] for row in search_knowledge(query)]


def test_unknown_query_abstains():
    result = grounded_answer('zxqv meaningless turtle')
    assert result['grounded'] is False
    assert result['citations'] == []
    assert 'No relevant' in result['answer']


def test_grounded_citations_match_retrieved_ids():
    result = grounded_answer('windbreaker rain jacket')
    assert result['grounded'] is True
    assert result['citations']
    assert all(f'[{citation}]' in result['answer'] for citation in result['citations'])


def test_no_network_or_llm_credentials_needed(monkeypatch):
    monkeypatch.delenv('GROQ_API_KEY', raising=False)
    assert grounded_answer('hiking footwear fit')['grounded']


@pytest.mark.parametrize('bad', ['', 'x'*501, None])
def test_bad_query_returns_no_retrieval(bad):
    assert search_knowledge(bad) == []


def test_limits_are_validated():
    with pytest.raises(ValueError):
        search_knowledge('hiking', limit=0)
    with pytest.raises(ValueError):
        search_knowledge('hiking', limit=9)
