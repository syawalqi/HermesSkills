"""ResearchGatherer — parallel search and source extraction.

Provides structured helpers for running parallel searches and
extracting source content with quality ratings.

Imports into execute_code:
    import sys
    sys.path.insert(0, '/root/.hermes/skills/research/deep-research/scripts')
    from gatherer import ResearchGatherer, SourceTracker
"""

import json
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class SourceEntry:
    """A single source with quality metadata."""
    url: str
    title: str = ""
    snippet: str = ""
    content: str = ""
    domain: str = ""
    quality: str = "unknown"  # primary, secondary, tertiary
    source_type: str = ""  # paper, docs, blog, github, news, forum
    extracted: bool = False
    extraction_error: Optional[str] = None


class SourceTracker:
    """Tracks sources with automatic quality classification."""

    PRIMARY_DOMAINS = [
        "arxiv.org", "github.com", "docs.", "pypi.org", "npmjs.com",
        "developer.mozilla.org", "kubernetes.io", "docker.com",
        "python.org", "nodejs.org", "react.dev", "go.dev",
        "rust-lang.org", "oracle.com", "cloud.google.com",
        "aws.amazon.com", "azure.microsoft.com",
    ]
    SECONDARY_DOMAINS = [
        "medium.com", "dev.to", "stackoverflow.com", "stackexchange.com",
        "blog.", "news.ycombinator.com", "reddit.com",
        "infoq.com", "thenewstack.io", "techcrunch.com",
    ]

    def __init__(self):
        self.sources: list[SourceEntry] = []
        self._seen_urls: set = set()

    def classify_domain(self, url: str) -> str:
        """Auto-classify a URL's source domain type."""
        url_lower = url.lower()
        if "arxiv.org" in url_lower:
            return "paper"
        if "github.com" in url_lower:
            return "github"
        if any(d in url_lower for d in [".org/", ".edu/", "ieee", "acm.org"]):
            return "academic"
        if any(d in url_lower for d in ["docs.", "/docs/", "documentation"]):
            return "docs"
        if any(d in url_lower for d in ["blog.", "/blog/", "medium.com", "dev.to"]):
            return "blog"
        if any(d in url_lower for d in ["news.", "techcrunch", "theverge"]):
            return "news"
        if any(d in url_lower for d in ["reddit.com", "stackoverflow"]):
            return "forum"
        return "web"

    def classify_quality(self, url: str) -> str:
        """Auto-classify source quality."""
        url_lower = url.lower()
        if any(d in url_lower for d in self.PRIMARY_DOMAINS):
            return "primary"
        if any(d in url_lower for d in self.SECONDARY_DOMAINS):
            return "secondary"
        return "tertiary"

    def add(self, url: str, title: str = "", snippet: str = "",
            content: str = "") -> Optional[SourceEntry]:
        """Add a source, deduplicating by URL."""
        if url in self._seen_urls:
            return None
        self._seen_urls.add(url)

        entry = SourceEntry(
            url=url,
            title=title,
            snippet=snippet,
            content=content,
            domain=self.classify_domain(url),
            quality=self.classify_quality(url),
            source_type=self.classify_domain(url),
        )
        self.sources.append(entry)
        return entry

    def mark_extracted(self, url: str, content: str, error: Optional[str] = None):
        """Mark a source as having been fully extracted."""
        for s in self.sources:
            if s.url == url:
                s.content = content
                s.extracted = True
                s.extraction_error = error
                break

    def get_by_quality(self, quality: str) -> list[SourceEntry]:
        return [s for s in self.sources if s.quality == quality and s.extracted]

    def summary(self) -> dict:
        """Return a summary of sources by quality tier."""
        tiers = {"primary": 0, "secondary": 0, "tertiary": 0, "unknown": 0}
        by_type = {}
        for s in self.sources:
            tiers[s.quality] = tiers.get(s.quality, 0) + 1
            by_type[s.source_type] = by_type.get(s.source_type, 0) + 1
        return {
            "total": len(self.sources),
            "extracted": sum(1 for s in self.sources if s.extracted),
            "by_quality": tiers,
            "by_type": by_type,
        }

    def format_citations(self) -> str:
        """Generate a formatted source list for report inclusion."""
        lines = []
        for i, s in enumerate(self.sources, 1):
            quality_mark = {"primary": "✓", "secondary": "○", "tertiary": "△", "unknown": "?"}
            mark = quality_mark.get(s.quality, "?")
            lines.append(f"{i}. [{mark} {s.quality}] {s.title or s.url}")
            lines.append(f"   {s.url}")
            if s.extraction_error:
                lines.append(f"   ⚠️ Extraction failed: {s.extraction_error}")
            lines.append("")
        return "\n".join(lines)


class ResearchGatherer:
    """Helpers for parallel search and extraction workflows."""

    @staticmethod
    def parallel_search_tasks(sub_questions: list[str],
                               queries_per_question: int = 3,
                               domains: Optional[list] = None) -> list[dict]:
        """Generate delegate_task payloads for parallel search per sub-question.

        Returns a list of task dicts ready for delegate_task(tasks=...).
        """
        tasks = []
        for i, sq in enumerate(sub_questions):
            domain_hints = ""
            if domains:
                domain_hints = f" Prioritize sources from: {', '.join(domains)}."

            task = {
                "goal": f"Research: {sq}",
                "context": (
                    f"Sub-question {i+1} of {len(sub_questions)}: {sq}\n"
                    f"Run {queries_per_question} searches with different phrasings.{domain_hints}\n"
                    f"Extract the top 2-3 most relevant results.\n"
                    f"Return a structured summary with:\n"
                    f"- Key findings as bullet points\n"
                    f"- Source URLs for each claim\n"
                    f"- Your confidence in each finding (high/medium/low)\n"
                    f"- Note any conflicting information found"
                ),
                "toolsets": ["web"],
            }
            tasks.append(task)
        return tasks

    @staticmethod
    def extract_tasks(urls: list[str], max_chars_per_url: int = 5000) -> list[dict]:
        """Generate delegate_task payloads for parallel extraction."""
        tasks = []
        batches = [urls[i:i+3] for i in range(0, len(urls), 3)]
        for batch in batches:
            tasks.append({
                "goal": f"Extract content from {len(batch)} URLs",
                "context": (
                    f"Extract clean content from these URLs and return a structured summary:\n"
                    + "\n".join(f"- {url}" for url in batch)
                ),
                "toolsets": ["web"],
            })
        return tasks

    @staticmethod
    def counter_search_queries(claims: list[str]) -> list[str]:
        """Generate counter-search queries from a list of claims."""
        counter_queries = []
        for claim in claims:
            counter_queries.extend([
                f"{claim} limitations OR problems OR drawbacks",
                f"{claim} criticism OR controversy OR debate",
                f"{claim} alternatives OR competition OR comparison",
            ])
        return counter_queries


# Quick test
if __name__ == "__main__":
    tracker = SourceTracker()
    e = tracker.add("https://arxiv.org/abs/2502.18470", "Spatial-RAG Paper")
    tracker.mark_extracted("https://arxiv.org/abs/2502.18470", "Content here...")
    print(json.dumps(tracker.summary(), indent=2))
    print(tracker.format_citations())
