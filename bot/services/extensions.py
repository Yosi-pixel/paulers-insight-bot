"""Extension interfaces for future Research Education Hub capabilities.

Plug-in modules can implement these protocols and register themselves in the
bot without modifying existing navigation, search, or database handlers:
- AI Research Assistant (Q&A, proposal guidance, questionnaire design)
- AI Article Summarization (PubMed / uploaded abstracts)
- Statistical Interpretation Assistant
- Scholarships, Grants & Collaboration Feeds
"""

from __future__ import annotations

from typing import Protocol


class ResearchAssistantProvider(Protocol):
    async def answer_question(self, user_id: int, prompt: str) -> str:
        """Answer a methodology, biostatistics, or proposal question."""


class ArticleSummarizerProvider(Protocol):
    async def summarize(self, title: str, abstract: str) -> str:
        """Produce a structured IMRaD summary of a scientific abstract."""


class OpportunityFeedProvider(Protocol):
    async def list_opportunities(self, topic: str | None = None, limit: int = 5) -> list[dict]:
        """Return medical research fellowships, grants, or collaboration calls."""
