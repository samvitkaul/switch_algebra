from switch_algebra import bounded_service_counts


def test_bounded_fairness_reports_observed_counts_without_liveness_claim():
    result = bounded_service_counts([["a"], ["b"], ["a"]], ["a", "b"])
    assert result.service_counts == {"a": 2, "b": 1}
    assert result.max_minus_min == 1
    assert result.observed_span == 3
