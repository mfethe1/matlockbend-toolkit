# SPDX-License-Identifier: MIT
"""
AI-Powered Knowledge Base System

Provides semantic search, auto-categorization, and intelligent article suggestions.
Uses embeddings for similarity matching and learns from user interactions.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class ArticleStatus(str, Enum):
    """Knowledge article lifecycle status."""

    DRAFT = "draft"
    REVIEW = "review"
    PUBLISHED = "published"
    ARCHIVED = "archived"
    DEPRECATED = "deprecated"


class ArticleCategory(str, Enum):
    """Knowledge article categories."""

    GETTING_STARTED = "getting_started"
    AUTHENTICATION = "authentication"
    INTEGRATIONS = "integrations"
    BILLING = "billing"
    API_REFERENCE = "api_reference"
    TROUBLESHOOTING = "troubleshooting"
    BEST_PRACTICES = "best_practices"
    SECURITY = "security"
    AUTOMATION = "automation"
    ANALYTICS = "analytics"
    AGENTS = "agents"
    COMPLIANCE = "compliance"
    FAQ = "faq"


@dataclass
class ArticleSection:
    """A section within a knowledge article."""

    id: str
    title: str
    content: str
    order: int
    anchor: str = ""

    def __post_init__(self) -> None:
        if not self.anchor:
            self.anchor = re.sub(r"[^a-z0-9]+", "-", self.title.lower()).strip("-")


@dataclass
class ArticleVersion:
    """Version history for an article."""

    version: int
    content_hash: str
    author_id: UUID
    created_at: datetime
    change_summary: str
    sections: list[ArticleSection]


@dataclass
class ArticleFeedback:
    """User feedback on an article."""

    id: UUID
    article_id: UUID
    user_id: UUID | None
    helpful: bool
    feedback_text: str | None
    created_at: datetime
    resolved: bool = False
    resolved_at: datetime | None = None


@dataclass
class RelatedArticle:
    """Related article with similarity score."""

    article_id: UUID
    title: str
    similarity_score: float
    relation_type: str  # "similar", "prerequisite", "follow_up", "alternative"


@dataclass
class KnowledgeArticle:
    """
    A knowledge base article with full versioning and analytics.
    """

    id: UUID
    title: str
    slug: str
    summary: str
    content: str
    category: ArticleCategory
    status: ArticleStatus
    author_id: UUID
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None = None

    # Content structure
    sections: list[ArticleSection] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    # Relations
    related_articles: list[RelatedArticle] = field(default_factory=list)
    parent_article_id: UUID | None = None

    # Versioning
    version: int = 1
    versions: list[ArticleVersion] = field(default_factory=list)

    # Analytics
    view_count: int = 0
    helpful_count: int = 0
    not_helpful_count: int = 0
    search_appearances: int = 0
    avg_time_on_page: float = 0.0
    bounce_rate: float = 0.0

    # AI-generated fields
    embedding: list[float] = field(default_factory=list)
    auto_keywords: list[str] = field(default_factory=list)
    reading_time_minutes: int = 0
    complexity_score: float = 0.0  # 0-1, higher = more complex

    # Localization
    locale: str = "en"
    translations: dict[str, UUID] = field(default_factory=dict)  # locale -> article_id

    # Access control
    is_public: bool = True
    required_plan: str | None = None  # None = free, "starter", "team", "enterprise"

    @property
    def helpfulness_ratio(self) -> float:
        """Calculate helpfulness ratio."""
        total = self.helpful_count + self.not_helpful_count
        if total == 0:
            return 0.5
        return self.helpful_count / total

    @property
    def content_hash(self) -> str:
        """Generate hash of current content."""
        content = f"{self.title}|{self.content}|{self.summary}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def calculate_reading_time(self) -> int:
        """Estimate reading time in minutes."""
        words = len(self.content.split())
        return max(1, words // 200)  # ~200 words per minute


@dataclass
class SearchResult:
    """A search result with relevance scoring."""

    article: KnowledgeArticle
    score: float
    matched_sections: list[str]
    highlight_snippets: list[str]
    match_type: str  # "exact", "semantic", "fuzzy"


@dataclass
class SearchQuery:
    """A search query with filters."""

    query: str
    categories: list[ArticleCategory] | None = None
    tags: list[str] | None = None
    status: ArticleStatus = ArticleStatus.PUBLISHED
    locale: str = "en"
    min_score: float = 0.3
    limit: int = 10
    offset: int = 0
    include_deprecated: bool = False


class KnowledgeBase:
    """
    AI-powered knowledge base with semantic search and auto-suggestions.

    Features:
    - Semantic search using embeddings
    - Auto-categorization of new articles
    - Related article suggestions
    - Learning from user feedback
    - Multi-language support
    - Version control
    """

    def __init__(
        self,
        embedding_model: str = "text-embedding-3-small",
        similarity_threshold: float = 0.7,
    ) -> None:
        self.embedding_model = embedding_model
        self.similarity_threshold = similarity_threshold

        # In-memory storage (would be database in production)
        self._articles: dict[UUID, KnowledgeArticle] = {}
        self._embeddings: dict[UUID, list[float]] = {}
        self._feedback: dict[UUID, list[ArticleFeedback]] = {}
        self._search_log: list[dict[str, Any]] = []

        # Caches
        self._category_articles: dict[ArticleCategory, list[UUID]] = {
            cat: [] for cat in ArticleCategory
        }
        self._tag_index: dict[str, set[UUID]] = {}
        self._keyword_index: dict[str, set[UUID]] = {}

    async def create_article(
        self,
        title: str,
        content: str,
        category: ArticleCategory,
        author_id: UUID,
        summary: str | None = None,
        tags: list[str] | None = None,
        status: ArticleStatus = ArticleStatus.DRAFT,
    ) -> KnowledgeArticle:
        """Create a new knowledge article with AI enhancements."""
        article_id = uuid4()
        now = datetime.now(UTC)

        # Generate slug from title
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")

        # Auto-generate summary if not provided
        if summary is None:
            summary = await self._generate_summary(content)

        # Extract sections from content
        sections = self._extract_sections(content)

        # Generate embedding for semantic search
        embedding = await self._generate_embedding(f"{title} {summary} {content}")

        # Auto-extract keywords
        auto_keywords = await self._extract_keywords(content)

        # Calculate complexity
        complexity = self._calculate_complexity(content)

        article = KnowledgeArticle(
            id=article_id,
            title=title,
            slug=slug,
            summary=summary,
            content=content,
            category=category,
            status=status,
            author_id=author_id,
            created_at=now,
            updated_at=now,
            sections=sections,
            tags=tags or [],
            embedding=embedding,
            auto_keywords=auto_keywords,
            complexity_score=complexity,
        )
        article.reading_time_minutes = article.calculate_reading_time()

        # Store article
        self._articles[article_id] = article
        self._embeddings[article_id] = embedding

        # Update indices
        self._category_articles[category].append(article_id)
        for tag in article.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = set()
            self._tag_index[tag].add(article_id)

        for keyword in auto_keywords:
            if keyword not in self._keyword_index:
                self._keyword_index[keyword] = set()
            self._keyword_index[keyword].add(article_id)

        # Find and set related articles
        article.related_articles = await self._find_related_articles(article)

        return article

    async def search(self, query: SearchQuery) -> list[SearchResult]:
        """
        Search knowledge base with semantic and keyword matching.

        Combines multiple search strategies:
        1. Exact keyword matching
        2. Semantic similarity using embeddings
        3. Fuzzy matching for typos
        """
        results: list[SearchResult] = []

        # Generate query embedding for semantic search
        query_embedding = await self._generate_embedding(query.query)

        # Search through articles
        for _article_id, article in self._articles.items():
            # Filter by status
            if article.status != query.status:
                if not (query.include_deprecated and article.status == ArticleStatus.DEPRECATED):
                    continue

            # Filter by category
            if query.categories and article.category not in query.categories:
                continue

            # Filter by tags
            if query.tags and not any(tag in article.tags for tag in query.tags):
                continue

            # Filter by locale
            if article.locale != query.locale:
                continue

            # Calculate relevance score
            score, match_type, matched_sections = self._calculate_relevance(
                query.query, query_embedding, article
            )

            if score >= query.min_score:
                # Generate highlight snippets
                snippets = self._generate_snippets(query.query, article)

                results.append(
                    SearchResult(
                        article=article,
                        score=score,
                        matched_sections=matched_sections,
                        highlight_snippets=snippets,
                        match_type=match_type,
                    )
                )

                # Update search appearances
                article.search_appearances += 1

        # Sort by score descending
        results.sort(key=lambda r: r.score, reverse=True)

        # Log search for analytics
        self._log_search(query, results)

        # Apply pagination
        return results[query.offset : query.offset + query.limit]

    async def get_suggestions(
        self,
        user_query: str,
        context: dict[str, Any] | None = None,
        limit: int = 5,
    ) -> list[KnowledgeArticle]:
        """
        Get AI-powered article suggestions based on user query and context.

        Context can include:
        - current_page: Where the user is in the app
        - recent_articles: Articles they've viewed
        - user_plan: Their subscription plan
        - error_codes: Any error codes encountered
        """
        context = context or {}

        # Generate query embedding
        query_embedding = await self._generate_embedding(user_query)

        # Score all published articles
        scored_articles: list[tuple[float, KnowledgeArticle]] = []

        for article in self._articles.values():
            if article.status != ArticleStatus.PUBLISHED:
                continue

            # Check access based on plan
            if article.required_plan:
                user_plan = context.get("user_plan", "free")
                if not self._has_plan_access(user_plan, article.required_plan):
                    continue

            # Calculate base semantic similarity
            similarity = self._cosine_similarity(query_embedding, article.embedding)

            # Apply context-based boosts
            score = similarity

            # Boost if matches current page context
            if context.get("current_page"):
                page_category = self._page_to_category(context["current_page"])
                if article.category == page_category:
                    score *= 1.2

            # Boost if not recently viewed (diversity)
            recent_ids = context.get("recent_articles", [])
            if article.id not in recent_ids:
                score *= 1.1

            # Boost highly rated articles
            if article.helpfulness_ratio > 0.7:
                score *= 1.1

            # Boost articles with error code matches
            if context.get("error_codes"):
                for code in context["error_codes"]:
                    if code in article.content or code in article.keywords:
                        score *= 1.5
                        break

            scored_articles.append((score, article))

        # Sort and return top results
        scored_articles.sort(key=lambda x: x[0], reverse=True)
        return [article for _, article in scored_articles[:limit]]

    async def record_feedback(
        self,
        article_id: UUID,
        helpful: bool,
        user_id: UUID | None = None,
        feedback_text: str | None = None,
    ) -> ArticleFeedback:
        """Record user feedback on an article."""
        if article_id not in self._articles:
            raise ValueError(f"Article {article_id} not found")

        feedback = ArticleFeedback(
            id=uuid4(),
            article_id=article_id,
            user_id=user_id,
            helpful=helpful,
            feedback_text=feedback_text,
            created_at=datetime.now(UTC),
        )

        if article_id not in self._feedback:
            self._feedback[article_id] = []
        self._feedback[article_id].append(feedback)

        # Update article stats
        article = self._articles[article_id]
        if helpful:
            article.helpful_count += 1
        else:
            article.not_helpful_count += 1

        return feedback

    async def auto_categorize(self, content: str) -> ArticleCategory:
        """
        Use AI to suggest the best category for content.

        Analyzes content patterns, keywords, and semantic meaning.
        """
        # Simple keyword-based categorization (would use LLM in production)
        content_lower = content.lower()

        category_keywords = {
            ArticleCategory.GETTING_STARTED: [
                "getting started",
                "quickstart",
                "first steps",
                "begin",
            ],
            ArticleCategory.AUTHENTICATION: [
                "auth",
                "login",
                "sso",
                "saml",
                "oauth",
                "token",
                "jwt",
            ],
            ArticleCategory.INTEGRATIONS: [
                "integration",
                "connect",
                "webhook",
                "api key",
                "github",
                "jira",
            ],
            ArticleCategory.BILLING: [
                "billing",
                "subscription",
                "payment",
                "invoice",
                "plan",
                "pricing",
            ],
            ArticleCategory.API_REFERENCE: [
                "api",
                "endpoint",
                "request",
                "response",
                "rest",
                "graphql",
            ],
            ArticleCategory.TROUBLESHOOTING: [
                "error",
                "issue",
                "problem",
                "fix",
                "debug",
                "troubleshoot",
            ],
            ArticleCategory.BEST_PRACTICES: ["best practice", "recommendation", "tip", "optimize"],
            ArticleCategory.SECURITY: [
                "security",
                "vulnerability",
                "encryption",
                "permission",
                "access control",
            ],
            ArticleCategory.AUTOMATION: ["automation", "workflow", "trigger", "rule", "automate"],
            ArticleCategory.ANALYTICS: ["analytics", "metric", "dashboard", "report", "insight"],
            ArticleCategory.AGENTS: ["agent", "ai agent", "autonomous", "code generation"],
            ArticleCategory.COMPLIANCE: ["compliance", "soc", "gdpr", "hipaa", "audit"],
            ArticleCategory.FAQ: ["faq", "frequently asked", "common question"],
        }

        scores: dict[ArticleCategory, int] = dict.fromkeys(ArticleCategory, 0)

        for category, keywords in category_keywords.items():
            for keyword in keywords:
                if keyword in content_lower:
                    scores[category] += 1

        # Return category with highest score, default to FAQ
        best_category = max(scores, key=scores.get)  # type: ignore
        if scores[best_category] == 0:
            return ArticleCategory.FAQ

        return best_category

    def get_popular_articles(
        self,
        category: ArticleCategory | None = None,
        limit: int = 10,
        timeframe_days: int = 30,
    ) -> list[KnowledgeArticle]:
        """Get most popular articles by views and helpfulness."""
        articles = list(self._articles.values())

        if category:
            articles = [a for a in articles if a.category == category]

        # Filter to published only
        articles = [a for a in articles if a.status == ArticleStatus.PUBLISHED]

        # Score by popularity (views + helpfulness)
        def popularity_score(article: KnowledgeArticle) -> float:
            view_score = min(article.view_count / 100, 1.0)  # Normalize
            helpful_score = article.helpfulness_ratio
            return (view_score * 0.4) + (helpful_score * 0.6)

        articles.sort(key=popularity_score, reverse=True)
        return articles[:limit]

    def get_articles_needing_update(self) -> list[KnowledgeArticle]:
        """Identify articles that may need updates based on feedback and age."""
        articles_to_update: list[tuple[float, KnowledgeArticle]] = []
        now = datetime.now(UTC)

        for article in self._articles.values():
            if article.status not in (ArticleStatus.PUBLISHED, ArticleStatus.REVIEW):
                continue

            urgency_score = 0.0

            # Low helpfulness ratio
            if (
                article.helpfulness_ratio < 0.5
                and (article.helpful_count + article.not_helpful_count) > 5
            ):
                urgency_score += 0.4

            # High bounce rate
            if article.bounce_rate > 0.7:
                urgency_score += 0.2

            # Old article (> 6 months since update)
            days_since_update = (now - article.updated_at).days
            if days_since_update > 180:
                urgency_score += 0.2

            # Many negative feedback comments
            feedbacks = self._feedback.get(article.id, [])
            negative_feedbacks = [f for f in feedbacks if not f.helpful and not f.resolved]
            if len(negative_feedbacks) > 3:
                urgency_score += 0.2

            if urgency_score > 0:
                articles_to_update.append((urgency_score, article))

        articles_to_update.sort(key=lambda x: x[0], reverse=True)
        return [article for _, article in articles_to_update]

    # Private helper methods

    async def _generate_embedding(self, text: str) -> list[float]:
        """Generate embedding vector for text."""
        # Placeholder - would use actual embedding API
        # Returns a 1536-dimensional vector (OpenAI text-embedding-3-small)
        import hashlib

        # Deterministic pseudo-embedding based on text hash
        text_hash = hashlib.sha256(text.encode()).digest()
        return [float(b) / 255.0 for b in text_hash * 48]  # 1536 dimensions

    async def _generate_summary(self, content: str) -> str:
        """Generate AI summary of content."""
        # Placeholder - would use LLM
        sentences = content.split(". ")
        if len(sentences) > 2:
            return ". ".join(sentences[:2]) + "."
        return content[:200] + "..." if len(content) > 200 else content

    async def _extract_keywords(self, content: str) -> list[str]:
        """Extract relevant keywords from content."""
        # Simple extraction - would use NLP/LLM in production
        words = re.findall(r"\b[a-z]{4,}\b", content.lower())
        word_counts: dict[str, int] = {}

        stopwords = {
            "this",
            "that",
            "with",
            "from",
            "have",
            "been",
            "were",
            "will",
            "would",
            "could",
            "should",
        }

        for word in words:
            if word not in stopwords:
                word_counts[word] = word_counts.get(word, 0) + 1

        # Return top 10 keywords
        sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:10]]

    def _extract_sections(self, content: str) -> list[ArticleSection]:
        """Extract sections from markdown content."""
        sections: list[ArticleSection] = []

        # Find markdown headers
        pattern = r"^(#{1,3})\s+(.+)$"
        lines = content.split("\n")

        current_section_start = 0
        current_section_title = "Introduction"
        order = 0

        for i, line in enumerate(lines):
            match = re.match(pattern, line)
            if match:
                # Save previous section
                if i > current_section_start:
                    section_content = "\n".join(lines[current_section_start:i]).strip()
                    if section_content:
                        sections.append(
                            ArticleSection(
                                id=f"section-{order}",
                                title=current_section_title,
                                content=section_content,
                                order=order,
                            )
                        )
                        order += 1

                current_section_title = match.group(2)
                current_section_start = i + 1

        # Add final section
        if current_section_start < len(lines):
            section_content = "\n".join(lines[current_section_start:]).strip()
            if section_content:
                sections.append(
                    ArticleSection(
                        id=f"section-{order}",
                        title=current_section_title,
                        content=section_content,
                        order=order,
                    )
                )

        return sections

    def _calculate_complexity(self, content: str) -> float:
        """Calculate content complexity score (0-1)."""
        # Factors: sentence length, technical terms, code blocks
        sentences = content.split(". ")
        avg_sentence_length = sum(len(s.split()) for s in sentences) / max(len(sentences), 1)

        # Count code blocks
        code_blocks = len(re.findall(r"```", content)) // 2

        # Count technical terms (simplified)
        technical_terms = len(
            re.findall(
                r"\b(api|oauth|jwt|webhook|endpoint|authentication|authorization|encryption)\b",
                content.lower(),
            )
        )

        # Normalize to 0-1
        length_score = min(avg_sentence_length / 30, 1.0)
        code_score = min(code_blocks / 5, 1.0)
        term_score = min(technical_terms / 10, 1.0)

        return length_score * 0.3 + code_score * 0.4 + term_score * 0.3

    def _calculate_relevance(
        self,
        query: str,
        query_embedding: list[float],
        article: KnowledgeArticle,
    ) -> tuple[float, str, list[str]]:
        """Calculate relevance score for an article."""
        query_lower = query.lower()
        matched_sections: list[str] = []

        # Exact title match
        if query_lower in article.title.lower():
            return (1.0, "exact", [article.title])

        # Exact keyword match
        for keyword in article.keywords + article.auto_keywords:
            if keyword.lower() in query_lower or query_lower in keyword.lower():
                matched_sections.append(keyword)

        if matched_sections:
            return (0.85, "exact", matched_sections)

        # Semantic similarity
        semantic_score = self._cosine_similarity(query_embedding, article.embedding)

        # Check section matches
        for section in article.sections:
            if query_lower in section.title.lower() or query_lower in section.content.lower():
                matched_sections.append(section.title)

        # Combine scores
        keyword_boost = 0.1 if any(q in article.content.lower() for q in query_lower.split()) else 0
        final_score = semantic_score + keyword_boost

        return (min(final_score, 1.0), "semantic", matched_sections)

    def _cosine_similarity(self, vec1: list[float], vec2: list[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        if len(vec1) != len(vec2) or not vec1:
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec1, vec2, strict=False))
        magnitude1 = sum(a * a for a in vec1) ** 0.5
        magnitude2 = sum(b * b for b in vec2) ** 0.5

        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0

        return dot_product / (magnitude1 * magnitude2)

    def _generate_snippets(self, query: str, article: KnowledgeArticle) -> list[str]:
        """Generate highlight snippets for search results."""
        snippets: list[str] = []
        query_words = query.lower().split()

        # Search in content
        sentences = article.content.split(". ")
        for sentence in sentences:
            sentence_lower = sentence.lower()
            if any(word in sentence_lower for word in query_words):
                # Highlight matching words
                highlighted = sentence
                for word in query_words:
                    highlighted = re.sub(
                        rf"\b({re.escape(word)})\b", r"**\1**", highlighted, flags=re.IGNORECASE
                    )
                snippets.append(highlighted[:200])
                if len(snippets) >= 3:
                    break

        return snippets

    async def _find_related_articles(
        self,
        article: KnowledgeArticle,
        limit: int = 5,
    ) -> list[RelatedArticle]:
        """Find articles related to the given article."""
        related: list[tuple[float, KnowledgeArticle]] = []

        for other_id, other in self._articles.items():
            if other_id == article.id:
                continue
            if other.status != ArticleStatus.PUBLISHED:
                continue

            # Calculate similarity
            similarity = self._cosine_similarity(article.embedding, other.embedding)

            # Boost for same category
            if other.category == article.category:
                similarity *= 1.2

            # Boost for shared tags
            shared_tags = set(article.tags) & set(other.tags)
            similarity += len(shared_tags) * 0.05

            if similarity >= self.similarity_threshold:
                related.append((similarity, other))

        related.sort(key=lambda x: x[0], reverse=True)

        return [
            RelatedArticle(
                article_id=other.id,
                title=other.title,
                similarity_score=score,
                relation_type="similar",
            )
            for score, other in related[:limit]
        ]

    def _log_search(self, query: SearchQuery, results: list[SearchResult]) -> None:
        """Log search for analytics."""
        self._search_log.append(
            {
                "query": query.query,
                "categories": query.categories,
                "results_count": len(results),
                "top_result_score": results[0].score if results else 0,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        )

    def _has_plan_access(self, user_plan: str, required_plan: str) -> bool:
        """Check if user plan has access to required plan level."""
        plan_levels = {"free": 0, "starter": 1, "team": 2, "enterprise": 3}
        return plan_levels.get(user_plan, 0) >= plan_levels.get(required_plan, 0)

    def _page_to_category(self, page: str) -> ArticleCategory:
        """Map app page to likely article category."""
        page_mapping = {
            "dashboard": ArticleCategory.ANALYTICS,
            "settings": ArticleCategory.GETTING_STARTED,
            "integrations": ArticleCategory.INTEGRATIONS,
            "billing": ArticleCategory.BILLING,
            "security": ArticleCategory.SECURITY,
            "automation": ArticleCategory.AUTOMATION,
            "agents": ArticleCategory.AGENTS,
        }
        return page_mapping.get(page.lower(), ArticleCategory.FAQ)
