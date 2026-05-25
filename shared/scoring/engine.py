from dataclasses import dataclass, field


@dataclass
class ScoreBreakdown:
    total: float
    keyword_density: float
    semantic_coverage: float
    structure: float
    completeness: float
    details: dict = field(default_factory=dict)


class SeoScorer:
    """Rule-based SEO score calculator. Returns 0-100."""

    def score(
        self,
        content: str,
        title: str,
        primary_keyword: str,
        semantic_keywords: list[str],
        has_faq: bool,
        has_internal_links: bool,
        heading_count: int,
        word_count: int,
    ) -> ScoreBreakdown:
        kw_lower = primary_keyword.lower()
        content_lower = content.lower()
        title_lower = title.lower()

        # Keyword in title (20 pts)
        kw_in_title = 20.0 if kw_lower in title_lower else 0.0

        # Keyword density 0.5–2.5% (20 pts)
        words = content_lower.split()
        kw_words = kw_lower.split()
        kw_occurrences = sum(
            1 for i in range(len(words) - len(kw_words) + 1)
            if words[i:i + len(kw_words)] == kw_words
        )
        density = (kw_occurrences / max(len(words), 1)) * 100
        kw_density_score = 20.0 if 0.5 <= density <= 2.5 else max(0.0, 20.0 - abs(density - 1.5) * 10)

        # Semantic keywords coverage (20 pts)
        covered = sum(1 for sk in semantic_keywords if sk.lower() in content_lower)
        semantic_score = (covered / max(len(semantic_keywords), 1)) * 20.0

        # Structure: headings + FAQ + links (25 pts)
        structure_score = 0.0
        if heading_count >= 3:
            structure_score += 10.0
        if has_faq:
            structure_score += 10.0
        if has_internal_links:
            structure_score += 5.0

        # Word count completeness (15 pts)
        if word_count >= 1000:
            completeness_score = 15.0
        elif word_count >= 500:
            completeness_score = 10.0
        else:
            completeness_score = max(0.0, word_count / 500 * 10)

        total = kw_in_title + kw_density_score + semantic_score + structure_score + completeness_score

        return ScoreBreakdown(
            total=round(total, 2),
            keyword_density=round(kw_density_score, 2),
            semantic_coverage=round(semantic_score, 2),
            structure=round(structure_score, 2),
            completeness=round(completeness_score, 2),
            details={
                "kw_in_title": kw_in_title,
                "density_pct": round(density, 3),
                "semantic_covered": covered,
                "heading_count": heading_count,
                "word_count": word_count,
            },
        )


class QualityScorer:
    """Content quality scorer based on structural heuristics. Returns 0-100."""

    def score(
        self,
        word_count: int,
        reading_ease: float,
        has_intro: bool,
        has_conclusion: bool,
    ) -> float:
        score = 0.0
        # Word count (40 pts)
        if word_count >= 1500:
            score += 40.0
        elif word_count >= 800:
            score += 25.0
        elif word_count >= 300:
            score += 10.0

        # Reading ease Flesch 0–100 (30 pts): 60–70 is ideal
        ease_delta = abs(reading_ease - 65.0)
        score += max(0.0, 30.0 - ease_delta * 0.6)

        # Structure (30 pts)
        if has_intro:
            score += 15.0
        if has_conclusion:
            score += 15.0

        return round(min(score, 100.0), 2)
