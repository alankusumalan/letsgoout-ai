from scripts.evaluate import evaluate


def test_offline_scenarios_pass():
    result = evaluate()
    assert result["passed"] == result["scenarios"] == 6
    assert result["pass_rate"] == 1.0
    assert all(s["passed"] for s in result["results"])
