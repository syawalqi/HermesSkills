"""GapAnalyzer — identify research gaps and generate follow-up queries.

Imports into execute_code:
    import sys
    sys.path.insert(0, '/root/.hermes/skills/research/deep-research/scripts')
    from analyzer import GapAnalyzer
"""

import json
import re
from typing import Optional


class GapAnalyzer:
    """Analyzes research findings to identify gaps and generate follow-up queries."""

    GAP_PATTERNS = {
        "missing_comparison": [
            r"compar", r"vs\.", r"versus", r"alternative", r"competing",
            r"better", r"worse", r"difference", r"trade.?off",
        ],
        "missing_numbers": [
            r"improv", r"faster", r"better performance", r"high quality",
            r"significantly", r"dramatically", r"substantially",
            r"many", r"most", r"widely",
        ],
        "vague_claim": [
            r"it is said", r"reportedly", r"commonly believed",
            r"some say", r"experts say", r"it is known",
        ],
        "missing_source": [
            r"according to", r"studies show", r"research indicates",
            r"data suggests", r"evidence shows",
        ],
        "one_sided": [
            r"excellent", r"perfect", r"best", r"incredible",
            r"revolutionary", r"game.?changer", r"no downside",
            r"only advantage", r"solves everything",
        ],
    }

    GAP_TEMPLATES = {
        "missing_comparison": [
            "How does {topic} compare to {alternative} specifically on [dimension]?",
            "{topic} vs {alternative}: detailed comparison",
            "When should you choose {topic} over {alternative}?",
        ],
        "missing_numbers": [
            "{topic} benchmark OR performance numbers OR metrics",
            "{topic} quantitative analysis OR data OR statistics",
            "{topic} measured OR evaluated OR tested results",
        ],
        "vague_claim": [
            "{topic} evidence OR proof OR validation",
            "{topic} case study OR real world example",
            "{topic} data OR research OR study findings",
        ],
        "missing_source": [
            "{topic} original source OR primary research",
            "{topic} citation OR reference OR bibliography",
            "{topic} official documentation OR specification",
        ],
        "one_sided": [
            "{topic} limitations OR problems OR disadvantages",
            "{topic} criticism OR controversy OR failure",
            "{topic} when NOT to use OR avoid",
        ],
    }

    def __init__(self):
        self.gaps = []
        self.follow_up_queries = []

    def analyze(self, findings_text: str, topic: str = "") -> list[dict]:
        """Analyze findings text for research gaps.

        Args:
            findings_text: The compiled research findings to analyze
            topic: The original research topic

        Returns:
            List of gap dicts: {gap_type, evidence, severity, suggested_query}
        """
        self.gaps = []
        text_lower = findings_text.lower()

        # Check for missing comparisons
        comparison_count = sum(1 for p in self.GAP_PATTERNS["missing_comparison"]
                              if re.search(p, text_lower))
        if comparison_count < 2:
            self.gaps.append({
                "gap_type": "missing_comparison",
                "evidence": "Few or no comparisons found in findings",
                "severity": "high" if comparison_count == 0 else "medium",
                "suggested_query": f"{topic} vs alternatives OR competitors comparison",
            })

        # Check for missing numbers
        number_count = sum(1 for p in self.GAP_PATTERNS["missing_numbers"]
                          if re.search(p, text_lower))
        if number_count < 2:
            self.gaps.append({
                "gap_type": "missing_numbers",
                "evidence": "Few quantitative claims — mostly qualitative",
                "severity": "high",
                "suggested_query": f"{topic} benchmark OR metrics OR quantitative data",
            })

        # Check for vague claims
        vague_count = sum(1 for p in self.GAP_PATTERNS["vague_claim"]
                         if re.search(p, text_lower))
        if vague_count > 0:
            self.gaps.append({
                "gap_type": "vague_claim",
                "evidence": f"Found {vague_count} vague reference patterns",
                "severity": "medium",
                "suggested_query": f"{topic} evidence OR proof OR validation study",
            })

        # Check for one-sidedness
        onesided_count = sum(1 for p in self.GAP_PATTERNS["one_sided"]
                            if re.search(p, text_lower))
        if onesided_count > 2:
            self.gaps.append({
                "gap_type": "one_sided",
                "evidence": f"Found {onesided_count} promotional language patterns",
                "severity": "high",
                "suggested_query": f"{topic} criticism OR limitations OR problems",
            })

        # Check for domain monoculture
        domain_count = len(set(
            re.findall(r'https?://([^/]+)', findings_text)
        ))
        if domain_count < 3:
            self.gaps.append({
                "gap_type": "source_monoculture",
                "evidence": f"Only {domain_count} unique domains found in sources",
                "severity": "medium",
                "suggested_query": f"{topic} site:arxiv.org OR site:github.com",
            })

        return self.gaps

    def generate_follow_ups(self, gaps: list[dict], topic: str) -> list[str]:
        """Generate follow-up search queries from identified gaps."""
        queries = []
        for gap in gaps:
            templates = self.GAP_TEMPLATES.get(gap["gap_type"], [])
            for t in templates:
                queries.append(t.format(topic=topic, alternative="alternatives"))
        return queries

    def summarize_gaps(self, gaps: list[dict]) -> str:
        """Return a human-readable gap summary."""
        if not gaps:
            return "No significant gaps detected."

        lines = ["## Research Gaps Identified", ""]
        for gap in gaps:
            severity_mark = {"high": "🔴", "medium": "🟡", "low": "🟢"}
            mark = severity_mark.get(gap["severity"], "⚪")
            lines.append(f"{mark} **{gap['gap_type'].replace('_', ' ').title()}** ({gap['severity']})")
            lines.append(f"   {gap['evidence']}")
            lines.append(f"   -> {gap['suggested_query']}")
            lines.append("")

        return "\n".join(lines)


# Quick test
if __name__ == "__main__":
    analyzer = GapAnalyzer()
    sample = """
    FastAPI is excellent for building APIs. It's significantly faster than Flask.
    It's widely used in production. Many companies report great results.
    Experts say it's the best Python framework for APIs.
    """
    gaps = analyzer.analyze(sample, "FastAPI")
    print(analyzer.summarize_gaps(gaps))
    print("\nFollow-up queries:")
    for q in analyzer.generate_follow_ups(gaps, "FastAPI"):
        print(f"  - {q}")
