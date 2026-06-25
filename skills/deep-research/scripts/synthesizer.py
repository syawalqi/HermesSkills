"""ReportBuilder — structured research report synthesis.

Imports into execute_code:
    import sys
    sys.path.insert(0, '/root/.hermes/skills/research/deep-research/scripts')
    from synthesizer import ReportBuilder
"""

import json
from datetime import datetime
from typing import Optional


class ReportBuilder:
    """Builds structured research reports in multiple output formats."""

    def __init__(self):
        self.sections = []
        self.sources = []
        self.metadata = {}

    def build(self, topic: str, findings: list[dict], sources: list[dict],
              output_format: str = "chat", depth: str = "standard",
              cycles: int = 1, gaps: Optional[list] = None) -> str:
        """Build a complete research report.

        Args:
            topic: Research topic
            findings: List of finding dicts with {claim, source_url, source_quality, confidence, notes}
            sources: List of source dicts with {url, title, quality, domain}
            output_format: "chat", "file", or "obsidian"
            depth: "quick", "standard", or "deep"
            cycles: Number of research cycles completed
            gaps: Optional list of identified gaps

        Returns:
            Formatted report string
        """
        self.metadata = {
            "topic": topic,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "depth": depth,
            "cycles": cycles,
            "source_count": len(sources),
            "finding_count": len(findings),
        }
        self.sources = sources

        if output_format == "chat":
            return self._build_chat(findings, gaps)
        elif output_format == "obsidian":
            return self._build_file(findings, gaps)  # same structure
        else:
            return self._build_file(findings, gaps)

    def _build_chat(self, findings: list[dict], gaps: Optional[list]) -> str:
        """Telegram-friendly report — no tables, labeled key:value pairs."""
        lines = [
            f"**Research Report: {self.metadata['topic']}**",
            f"*{self.metadata['date']} | Depth: {self.metadata['depth']} | Cycles: {self.metadata['cycles']} | {self.metadata['source_count']} sources*",
            "",
            "**Executive Summary**",
        ]

        # Group findings by quality for summary
        primary = [f for f in findings if f.get("source_quality") == "primary"]
        secondary = [f for f in findings if f.get("source_quality") != "primary"]

        if primary:
            lines.append("From primary sources:")
            for f in primary[:3]:
                lines.append(f"- {f['claim']}")
        lines.append("")

        # Detailed findings
        lines.append("**Key Findings**")
        for i, f in enumerate(findings, 1):
            quality_mark = {"primary": "✓", "secondary": "○", "tertiary": "△"}
            mark = quality_mark.get(f.get("source_quality", ""), "?")
            confidence = f.get("confidence", "medium")
            lines.append(f"{i}. {f['claim']}")
            lines.append(f"   [{mark} {f.get('source_quality','?')}] Confidence: {confidence}")

        lines.append("")

        # Source summary by quality
        primary_count = sum(1 for s in self.sources if s.get("quality") == "primary")
        secondary_count = sum(1 for s in self.sources if s.get("quality") == "secondary")
        tertiary_count = sum(1 for s in self.sources if s.get("quality") == "tertiary")

        lines.append("**Source Quality**")
        lines.append(f"Primary: {primary_count} | Secondary: {secondary_count} | Tertiary: {tertiary_count}")

        # Gaps
        if gaps:
            high_gaps = [g for g in gaps if g.get("severity") == "high"]
            if high_gaps:
                lines.append("")
                lines.append("**Remaining Gaps**")
                for g in high_gaps[:3]:
                    lines.append(f"- {g['gap_type'].replace('_',' ')}: {g['evidence']}")

        # Source URLs
        lines.append("")
        lines.append("**Sources**")
        for i, s in enumerate(self.sources[:10], 1):
            quality_mark = {"primary": "✓", "secondary": "○", "tertiary": "△"}
            mark = quality_mark.get(s.get("quality", ""), "?")
            title = s.get("title", "") or s.get("url", "")
            lines.append(f"{i}. [{mark}] {title}")

        if len(self.sources) > 10:
            lines.append(f"... and {len(self.sources) - 10} more")

        return "\n".join(lines)

    def _build_file(self, findings: list[dict], gaps: Optional[list]) -> str:
        """Full markdown report suitable for file or Obsidian."""
        lines = [
            f"# Research Report: {self.metadata['topic']}",
            "",
            f"**Date:** {self.metadata['date']}",
            f"**Depth:** {self.metadata['depth']}",
            f"**Cycles:** {self.metadata['cycles']}",
            f"**Sources:** {self.metadata['source_count']}",
            f"**Findings:** {self.metadata['finding_count']}",
            "",
            "---",
            "",
            "## Executive Summary",
            "",
        ]

        # Top findings as summary
        top = findings[:5] if len(findings) >= 5 else findings
        for f in top:
            lines.append(f"- {f['claim']}")
        lines.append("")

        # Detailed findings
        lines.extend(["", "## Detailed Findings", ""])
        for i, f in enumerate(findings, 1):
            lines.append(f"### Finding {i}")
            lines.append(f"{f['claim']}")
            lines.append("")
            lines.append(f"- **Source:** [{f.get('source_url', '?')}]({f.get('source_url', '#')})")
            lines.append(f"- **Quality:** {f.get('source_quality', 'unknown')}")
            lines.append(f"- **Confidence:** {f.get('confidence', 'medium')}")
            if f.get("notes"):
                lines.append(f"- **Notes:** {f['notes']}")
            lines.append("")

        # Gaps section
        if gaps:
            lines.extend(["---", "", "## Gaps & Uncertainties", ""])
            for g in gaps:
                sev = g.get("severity", "medium")
                mark = {"high": "⚠️", "medium": "🔍", "low": "ℹ️"}.get(sev, "•")
                lines.append(f"{mark} **{g['gap_type'].replace('_', ' ').title()}**")
                lines.append(f"  {g['evidence']}")
                if g.get("suggested_query"):
                    lines.append(f"  *Follow-up:* {g['suggested_query']}")
                lines.append("")

        # Sources
        quality_order = {"primary": 0, "secondary": 1, "tertiary": 2}
        sorted_sources = sorted(self.sources, key=lambda s: quality_order.get(s.get("quality", "tertiary"), 99))
        lines.extend(["---", "", "## Sources", ""])

        current_tier = None
        for i, s in enumerate(sorted_sources, 1):
            quality = s.get("quality", "unknown")
            if quality != current_tier:
                lines.append(f"### {quality.title()} Sources")
                current_tier = quality
            title = s.get("title", "") or s.get("url", "")
            url = s.get("url", "#")
            domain = s.get("domain", "")
            lines.append(f"{i}. **{title}**")
            lines.append(f"   {url}")
            if domain:
                lines.append(f"   *Type: {domain}*")
            lines.append("")

        return "\n".join(lines)

    def build_summary(self, findings: list[dict], sources: list[dict]) -> str:
        """Quick 3-5 sentence summary for preliminary sharing."""
        primary_findings = [f for f in findings if f.get("source_quality") == "primary"]
        key = primary_findings[:3] if primary_findings else findings[:3]
        lines = ["**Quick Summary**"]
        for f in key:
            lines.append(f"- {f['claim']}")
        lines.append(f"*Based on {len(sources)} sources. Full report coming.*")
        return "\n".join(lines)


# Quick test
if __name__ == "__main__":
    builder = ReportBuilder()
    findings = [
        {"claim": "FastAPI is 300% faster than Flask in throughput benchmarks", "source_url": "https://example.com", "source_quality": "primary", "confidence": "high"},
        {"claim": "FastAPI has the largest PyPI ecosystem of async frameworks", "source_url": "https://example2.com", "source_quality": "secondary", "confidence": "medium"},
    ]
    sources = [
        {"url": "https://example.com", "title": "FastAPI Benchmarks", "quality": "primary", "domain": "docs"},
        {"url": "https://example2.com", "title": "PyPI Stats", "quality": "secondary", "domain": "web"},
    ]
    gaps = [
        {"gap_type": "missing_numbers", "evidence": "Few quantitative comparisons", "severity": "high", "suggested_query": "FastAPI vs Sanic benchmarks 2026"},
    ]

    print("=== Chat format ===")
    print(builder.build("FastAPI vs Sanic", findings, sources, "chat", "standard", 2, gaps))
    print("\n\n=== File format ===")
    print(builder.build("FastAPI vs Sanic", findings, sources, "file", "standard", 2, gaps))
