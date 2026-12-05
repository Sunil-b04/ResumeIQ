from ats_analyzer import tfidf_similarity, score_keywords, score_impact, full_ats_report

RESUME = ("Built an NLP resume analyzer in Python using scikit-learn and Streamlit. "
          "Improved accuracy by 20% and reduced latency by 35%. Developed REST APIs. " * 6)
JD_GOOD = "Looking for a Python developer with NLP, scikit-learn and REST API experience."
JD_BAD = "Seeking a professional chef experienced in French pastry and kitchen management."


def test_similarity_orders_relevant_jd_higher():
    assert tfidf_similarity(RESUME, JD_GOOD) > tfidf_similarity(RESUME, JD_BAD)


def test_empty_inputs_are_safe():
    assert tfidf_similarity("", JD_GOOD) == 0.0
    assert score_keywords("", "")["score"] == 0


def test_impact_detects_metrics():
    assert score_impact(RESUME)["has_metrics"] is True


def test_full_report_shape_and_range():
    r = full_ats_report(RESUME, JD_GOOD, {"skills": "python " * 20})
    assert 0 <= r["overall"] <= 100
    assert "tfidf_similarity" in r["keyword"]
