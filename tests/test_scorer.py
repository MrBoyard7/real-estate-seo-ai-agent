"""
tests/test_scorer.py
--------------------
Unit tests for the SEOScorer.
"""

from __future__ import annotations

import pytest

from analyzers.seo_scorer import SEOScorer
from config.settings import Settings


@pytest.fixture
def scorer(tmp_path) -> SEOScorer:
    settings = Settings(
        anthropic_api_key="test-key",
        output_dir=str(tmp_path / "reports"),
    )
    return SEOScorer(settings)


def test_score_returns_valid_range(scorer, our_content, competitor_content, sample_gap_analysis):
    result = scorer.score(our_content, competitor_content, sample_gap_analysis)
    assert 0 <= result.our_total <= 100
    assert 0 <= result.competitor_total <= 100


def test_score_delta_is_correct(scorer, our_content, competitor_content, sample_gap_analysis):
    result = scorer.score(our_content, competitor_content, sample_gap_analysis)
    expected_delta = result.our_total - result.competitor_total
    assert abs(result.score_delta - expected_delta) < 0.2


def test_competitor_scores_higher_with_richer_content(
    scorer, our_content, competitor_content, sample_gap_analysis
):
    """Competitor has more content, links, images — should score higher."""
    result = scorer.score(our_content, competitor_content, sample_gap_analysis)
    assert result.competitor_total > result.our_total


def test_all_factors_present(scorer, our_content, competitor_content, sample_gap_analysis):
    result = scorer.score(our_content, competitor_content, sample_gap_analysis)
    assert len(result.factor_scores) == 10


def test_weights_sum_to_one(scorer, our_content, competitor_content, sample_gap_analysis):
    result = scorer.score(our_content, competitor_content, sample_gap_analysis)
    total_weight = sum(f.weight for f in result.factor_scores)
    assert abs(total_weight - 1.0) < 0.001


def test_image_alt_coverage_affects_image_score(
    scorer, our_content, competitor_content, sample_gap_analysis
):
    """Our page has lower alt coverage — image score should reflect this."""
    result = scorer.score(our_content, competitor_content, sample_gap_analysis)
    img_factor = next(f for f in result.factor_scores if "Image" in f.factor)
    # Our alt coverage is 50% (1/2 images), competitor is 100%
    assert img_factor.our_score < img_factor.competitor_score
