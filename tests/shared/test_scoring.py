import pytest
from shared.scoring.engine import SeoScorer, QualityScorer, ScoreBreakdown


def test_seo_scorer_full_marks():
    scorer = SeoScorer()
    # Content with ~1% keyword density, semantic keywords present, and good word count
    base = (
        "When choosing the best tomato varieties for your garden, consider climate and taste. "
        "Tomato plants thrive in full sun and well-drained soil. "
        "There are many garden vegetables that pair well with tomatoes. "
        "Heirloom tomatoes offer superior flavor compared to hybrids. "
        "Growing the best tomato varieties requires consistent watering and fertilizing. "
        "This guide covers everything you need to know. "
    )
    content = base * 15  # ~1200 words, keyword appears ~2 times per 120 words ≈ 1.7%
    result = scorer.score(
        content=content,
        title="Best Tomato Varieties for Home Gardens",
        primary_keyword="best tomato varieties",
        semantic_keywords=["tomato plants", "garden vegetables", "heirloom tomatoes"],
        has_faq=True,
        has_internal_links=True,
        heading_count=6,
        word_count=1200,
    )
    assert result.total >= 80
    assert isinstance(result, ScoreBreakdown)


def test_seo_scorer_fails_without_keyword():
    scorer = SeoScorer()
    result = scorer.score(
        content="This article talks about plants in general.",
        title="Plants Guide",
        primary_keyword="best tomato varieties",
        semantic_keywords=[],
        has_faq=False,
        has_internal_links=False,
        heading_count=1,
        word_count=50,
    )
    assert result.total < 50


def test_quality_scorer_returns_score_between_0_and_100():
    scorer = QualityScorer()
    score = scorer.score(word_count=1500, reading_ease=65.0, has_intro=True, has_conclusion=True)
    assert 0 <= score <= 100
