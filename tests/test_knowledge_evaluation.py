from scripts.evaluate_knowledge import evaluate


def test_retrieval_eval_is_reproducible():
    result = evaluate()
    assert result['total'] == 7
    assert result['passed'] == result['total']
    assert result['top3_or_abstention_accuracy'] == 1.0
