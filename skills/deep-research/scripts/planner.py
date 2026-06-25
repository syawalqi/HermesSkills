"""ResearchPlanner — topic decomposition and search query generation.

Imports into execute_code:
    import sys
    sys.path.insert(0, '/root/.hermes/skills/research/deep-research/scripts')
    from planner import ResearchPlanner

    planner = ResearchPlanner()
    plan = planner.decompose("topic")
"""

import json
from typing import Optional


class ResearchPlanner:
    """Decomposes a research topic into sub-questions and search queries."""

    SUB_QUESTION_TEMPLATES = {
        "technology": [
            "What is {topic} and how does it work?",
            "What are the key alternatives/comparisons to {topic}?",
            "What are the strengths and limitations of {topic}?",
            "Who is using {topic} in production and what are the results?",
            "What is the current state and future trajectory of {topic}?",
        ],
        "company": [
            "What does {topic} do and what is their business model?",
            "What products/services does {topic} offer?",
            "How does {topic} compare to its competitors?",
            "What is {topic}'s financial health and growth trajectory?",
            "What are the risks and controversies around {topic}?",
        ],
        "comparison": [
            "What are the key differences between {a} and {b}?",
            "How do {a} and {b} compare on performance/quality/cost?",
            "What do users/production deployments say about {a} vs {b}?",
            "What are the limitations of {a} that {b} solves (and vice versa)?",
            "Which scenarios favor {a} and which favor {b}?",
        ],
        "academic": [
            "What is the research problem {topic} addresses?",
            "What prior work exists and what gap does {topic} fill?",
            "What methodology does {topic} use?",
            "What are the key findings and how were they validated?",
            "What limitations, open questions, and future work remain?",
        ],
        "default": [
            "What is {topic}? (overview, definition, key facts)",
            "What are the most important aspects/dimensions of {topic}?",
            "What evidence or data exists about {topic}?",
            "What are the competing views or controversies around {topic}?",
            "What are the practical implications or applications of {topic}?",
        ],
    }

    SOURCE_DOMAIN_QUERIES = {
        "papers": "site:arxiv.org {query}",
        "github": "site:github.com {query}",
        "docs": "{query} documentation",
        "news": "{query} 2026",
        "benchmarks": "{query} benchmark OR performance comparison",
        "discussion": "site:reddit.com {query} OR site:news.ycombinator.com {query}",
    }

    def classify_topic(self, topic: str) -> str:
        """Classify topic type for template selection."""
        tl = topic.lower()
        if any(w in tl for w in ["compare", "comparison", "vs ", "versus", "or "]):
            return "comparison"
        if any(w in tl for w in ["paper", "research", "study", "literature"]):
            return "academic"
        if any(w in tl for w in ["company", "startup", "inc", "corp", "ltd"]):
            return "company"
        if any(w in tl for w in ["framework", "tool", "library", "language", "platform"]):
            return "technology"
        return "default"

    def decompose(self, topic: str, domain_hints: Optional[list] = None) -> dict:
        """Decompose topic into a structured research plan.

        Args:
            topic: The research topic (e.g., "FastAPI vs Sanic performance")
            domain_hints: Preferred source domains (e.g., ["papers", "github", "benchmarks"])

        Returns:
            dict with: topic, topic_type, sub_questions, search_queries, source_domains
        """
        topic_type = self.classify_topic(topic)
        templates = self.SUB_QUESTION_TEMPLATES.get(topic_type, self.SUB_QUESTION_TEMPLATES["default"])

        sub_questions = []
        if topic_type == "comparison":
            # Extract the things being compared
            parts = topic.split(" vs ")
            a = parts[0].strip() if len(parts) > 0 else topic
            b = parts[1].strip() if len(parts) > 1 else "alternatives"
            for t in templates:
                sub_questions.append(t.format(a=a, b=b))
        else:
            for t in templates:
                sub_questions.append(t.format(topic=topic))

        # Generate search queries
        source_domains = domain_hints or ["general"]
        search_queries = []

        for sq in sub_questions:
            # Direct query
            search_queries.append({"query": sq, "sub_question": sq, "type": "direct"})

            # Domain-specific queries
            for domain in source_domains:
                if domain in self.SOURCE_DOMAIN_QUERIES:
                    domain_query = self.SOURCE_DOMAIN_QUERIES[domain].format(query=sq)
                    search_queries.append({"query": domain_query, "sub_question": sq, "type": domain})

        # Add counter-search queries
        counter_queries = [
            f"{topic} limitations OR problems OR issues",
            f"{topic} criticism OR controversy",
            f"{topic} vs alternatives comparison",
        ]
        for cq in counter_queries:
            search_queries.append({"query": cq, "sub_question": "counter-search", "type": "counter"})

        return {
            "topic": topic,
            "topic_type": topic_type,
            "sub_questions": sub_questions,
            "search_queries": search_queries,
            "source_domains": source_domains,
            "estimated_depth": "standard" if len(source_domains) <= 2 else "deep",
            "total_queries": len(search_queries),
            "sub_question_count": len(sub_questions),
        }

    def plan_for_prompt(self, topic: str, domain_hints: Optional[list] = None) -> str:
        """Return a human-readable research plan."""
        plan = self.decompose(topic, domain_hints)
        lines = [
            f"# Research Plan: {plan['topic']}",
            f"**Type:** {plan['topic_type']} | **Depth:** {plan['estimated_depth']} | **Queries:** {plan['total_queries']}",
            "",
            "## Sub-Questions",
        ]
        for i, sq in enumerate(plan["sub_questions"], 1):
            lines.append(f"{i}. {sq}")

        lines.extend(["", "## Source Domains"])
        for d in plan["source_domains"]:
            lines.append(f"- {d}")

        lines.extend(["", "## Search Queries (sample)"])
        for q in plan["search_queries"][:8]:
            lines.append(f"- [{q['type']}] {q['query'][:120]}")

        if len(plan["search_queries"]) > 8:
            lines.append(f"- ... and {len(plan['search_queries']) - 8} more")

        return "\n".join(lines)


# Quick test
if __name__ == "__main__":
    p = ResearchPlanner()
    plan = p.decompose("FastAPI vs Sanic performance 2026", domain_hints=["benchmarks", "github", "discussion"])
    print(json.dumps(plan, indent=2))
