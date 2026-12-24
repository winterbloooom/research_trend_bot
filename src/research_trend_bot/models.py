"""Pydantic data models for the research trend bot."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# ── Config Models ──────────────────────────────────────────────


class ResearchInterest(BaseModel):
    """A single research interest with keywords and arxiv categories."""

    name: str
    keywords: list[str]
    arxiv_categories: list[str] = Field(
        description="e.g. ['cs.CL', 'cs.AI']"
    )
    special_instructions: str | None = None


class FilteringConfig(BaseModel):
    """Configuration for the two-stage filtering pipeline."""

    score_threshold: int = Field(default=6, ge=1, le=10)
    top_k: int = Field(default=5, ge=1)
    max_papers_per_interest: int = Field(default=50, ge=1)


class EmailConfig(BaseModel):
    """SMTP email configuration."""

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    sender_address: str
    sender_name: str = "Research Trend Bot"
    recipients: list[str]


class LLMConfig(BaseModel):
    """LLM model configuration."""

    scoring_model: str = "gemini-flash-lite-latest"
    analysis_model: str = "gemini-flash-latest"
    # Used when analysis_model stays overloaded (429/5xx) after retries.
    # Set to "" to disable the fallback.
    analysis_fallback_model: str = "gemini-flash-lite-latest"


class FeedbackConfig(BaseModel):
    """GitHub Issue-based feedback configuration."""

    enabled: bool = False
    github_repo: str = ""  # "owner/repo"
    github_token_env: str = "GITHUB_TOKEN"


class HuggingFaceConfig(BaseModel):
    """Hugging Face daily_papers fetcher configuration."""

    enabled: bool = True
    limit: int = Field(
        default=100, ge=1, description="Max HF papers to consider per run"
    )
    max_pages: int = Field(
        default=10, ge=1, description="Pagination safety guard for HF API"
    )


class AppConfig(BaseModel):
    """Top-level application configuration."""

    research_interests: list[ResearchInterest]
    filtering: FilteringConfig = FilteringConfig()
    email: EmailConfig
    llm: LLMConfig = LLMConfig()
    feedback: FeedbackConfig = FeedbackConfig()
    huggingface: HuggingFaceConfig = HuggingFaceConfig()
    language: str = Field(default="ko", description="Output language: 'ko' or 'en'")
    days_back: int = Field(default=1, ge=1, description="How many days back to search")
    special_instructions: str | None = None


# ── Pipeline Data Models ───────────────────────────────────────


class ArxivPaper(BaseModel):
    """Metadata for a paper fetched from arxiv (or cross-referenced from HF)."""

    arxiv_id: str
    title: str
    authors: list[str]
    abstract: str
    categories: list[str]
    published: datetime
    updated: datetime
    pdf_url: str
    abs_url: str
    source: Literal["arxiv", "huggingface", "both"] = "arxiv"


class RelevanceScore(BaseModel):
    """Stage 1 result: abstract relevance scoring."""

    arxiv_id: str
    score: int = Field(ge=1, le=10)
    reasoning: str
    matched_keywords: list[str]


class ScoredPaper(BaseModel):
    """A paper with its relevance score attached."""

    paper: ArxivPaper
    relevance: RelevanceScore


class PaperAnalysis(BaseModel):
    """Stage 2 result: full paper analysis."""

    arxiv_id: str
    title: str
    authors: list[str]
    affiliations: list[str] = Field(
        default_factory=list,
        description="Institutional affiliations of the authors",
    )
    keywords: list[str]
    task: str = Field(description="What task/problem does this paper address?")
    problem_and_motivation: str
    core_idea: str
    method: str
    experiments_and_results: str
    limitations: str
    personal_relevance: str = Field(
        description="Why this paper matters to the user's research interests"
    )


class AnalyzedPaper(BaseModel):
    """A scored paper with its full analysis.

    ``analysis`` is None when PDF analysis failed; the digest then shows the
    abstract and scoring rationale instead of dropping the paper.
    """

    paper: ArxivPaper
    relevance: RelevanceScore
    analysis: PaperAnalysis | None = None


class FeedbackEntry(BaseModel):
    """A single parsed feedback item from a GitHub Issue."""

    rating: str  # "positive" or "negative"
    paper_title: str
    bot_score: str = ""
    reason: str = ""
    interest: str = ""  # research interest active when feedback was given
    issue_number: int = 0
    created_at: str = ""


class ReferencePaper(BaseModel):
    """A user-curated reference paper used to calibrate relevance scoring.

    Submitted via a `reference-paper` GitHub Issue; enriched with title and
    abstract from the arxiv API so the LLM has real content to compare against.
    """

    arxiv_id: str
    title: str = ""
    abstract: str = ""
    note: str = ""  # optional user explanation of why it's a good example


class InterestsProposal(BaseModel):
    """LLM-proposed incremental update to the tracked research interests.

    Produced by the weekly interests-tuning step from accumulated feedback and
    reference papers; applied as a reviewable pull request, never silently.
    """

    changed: bool = Field(
        description="True only if a well-justified change to the interests is warranted"
    )
    research_interests: list[ResearchInterest] = Field(
        description="The COMPLETE proposed interest list (not a diff)"
    )
    rationale: str = Field(
        description="Short explanation of what changed and why, citing the signals"
    )


class DigestReport(BaseModel):
    """Final report ready for email rendering."""

    generated_at: datetime
    research_interests: list[ResearchInterest]
    total_fetched: int
    total_scored: int
    papers: list[AnalyzedPaper]
