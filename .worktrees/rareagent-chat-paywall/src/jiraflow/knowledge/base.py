"""
AI-powered knowledge base for documentation and search.
"""

import hashlib
import os
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

from jiraflow.knowledge.embeddings import (
    EmbeddingProvider,
    LocalEmbeddings,
    OpenAIEmbeddings,
)

logger = structlog.get_logger()


class DocumentType(str, Enum):
    """Types of knowledge base documents."""

    ARTICLE = "article"
    FAQ = "faq"
    TUTORIAL = "tutorial"
    TROUBLESHOOTING = "troubleshooting"
    API_DOCS = "api_docs"
    RUNBOOK = "runbook"
    POLICY = "policy"


class DocumentStatus(str, Enum):
    """Document status."""

    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Document(BaseModel):
    """A knowledge base document."""

    id: str = Field(default_factory=lambda: uuid4().hex)
    title: str
    content: str
    doc_type: DocumentType = DocumentType.ARTICLE
    status: DocumentStatus = DocumentStatus.DRAFT

    # Organization
    category: str = ""
    tags: list[str] = Field(default_factory=list)
    parent_id: str | None = None

    # Metadata
    author: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    published_at: datetime | None = None

    # Search optimization
    summary: str = ""
    keywords: list[str] = Field(default_factory=list)
    embedding: list[float] | None = None  # Vector embedding

    # Usage stats
    view_count: int = 0
    helpful_count: int = 0
    not_helpful_count: int = 0

    # Versioning
    version: int = 1
    content_hash: str = ""

    def compute_hash(self) -> str:
        """Compute content hash for change detection."""
        return hashlib.md5(self.content.encode()).hexdigest()


class SearchResult(BaseModel):
    """A search result from the knowledge base."""

    document: Document
    score: float
    highlights: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)


class SuggestedAnswer(BaseModel):
    """An AI-generated answer from the knowledge base."""

    answer: str
    confidence: float
    sources: list[Document] = Field(default_factory=list)
    related_questions: list[str] = Field(default_factory=list)


class KnowledgeBase:
    """
    AI-powered knowledge base.

    Features:
    - Document management
    - Semantic search
    - AI-powered answers
    - Auto-categorization
    - Related content suggestions
    - Usage analytics
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider | None = None,
        use_real_embeddings: bool | None = None,
    ):
        """
        Initialize knowledge base.

        Args:
            embedding_provider: Custom embedding provider (OpenAI, Cohere, Local)
            use_real_embeddings: If True, use real embeddings. If None, auto-detect
                                based on OPENAI_API_KEY availability.
        """
        self._documents: dict[str, Document] = {}
        self._categories: dict[str, list[str]] = {}  # category -> doc_ids
        self._tag_index: dict[str, list[str]] = {}  # tag -> doc_ids
        self._search_cache: dict[str, list[SearchResult]] = {}

        # Initialize embedding provider
        if embedding_provider:
            self._embedding_provider = embedding_provider
        elif use_real_embeddings is True or (
            use_real_embeddings is None and os.getenv("OPENAI_API_KEY")
        ):
            # Use real embeddings when API key is available
            try:
                self._embedding_provider = OpenAIEmbeddings()
                logger.info("knowledge_base_using_openai_embeddings")
            except Exception as e:
                logger.warning("openai_embeddings_failed_fallback_local", error=str(e))
                try:
                    self._embedding_provider = LocalEmbeddings()
                except ImportError:
                    self._embedding_provider = None
        else:
            self._embedding_provider = None

    async def create_document(
        self,
        title: str,
        content: str,
        doc_type: DocumentType = DocumentType.ARTICLE,
        category: str = "",
        tags: list[str] | None = None,
        **kwargs,
    ) -> Document:
        """Create a new document."""
        doc = Document(
            title=title,
            content=content,
            doc_type=doc_type,
            category=category,
            tags=tags or [],
            **kwargs,
        )
        doc.content_hash = doc.compute_hash()

        # Generate summary if not provided
        if not doc.summary:
            doc.summary = await self._generate_summary(content)

        # Extract keywords
        if not doc.keywords:
            doc.keywords = await self._extract_keywords(content)

        # Generate embedding for semantic search
        doc.embedding = await self._generate_embedding(content)

        self._documents[doc.id] = doc
        self._index_document(doc)

        logger.info(
            "document_created",
            doc_id=doc.id,
            title=title,
            doc_type=doc_type.value,
        )

        return doc

    async def update_document(
        self,
        doc_id: str,
        updates: dict[str, Any],
    ) -> Document:
        """Update an existing document."""
        doc = self._documents.get(doc_id)
        if not doc:
            raise ValueError(f"Document not found: {doc_id}")

        # Remove from old indexes
        self._unindex_document(doc)

        # Apply updates
        for key, value in updates.items():
            if hasattr(doc, key):
                setattr(doc, key, value)

        doc.updated_at = datetime.now(UTC)
        doc.version += 1

        # Recompute if content changed
        new_hash = doc.compute_hash()
        if new_hash != doc.content_hash:
            doc.content_hash = new_hash
            doc.summary = await self._generate_summary(doc.content)
            doc.keywords = await self._extract_keywords(doc.content)
            doc.embedding = await self._generate_embedding(doc.content)

        # Re-index
        self._index_document(doc)

        # Clear search cache
        self._search_cache.clear()

        logger.info("document_updated", doc_id=doc_id)

        return doc

    async def publish_document(self, doc_id: str) -> Document:
        """Publish a document."""
        doc = self._documents.get(doc_id)
        if not doc:
            raise ValueError(f"Document not found: {doc_id}")

        doc.status = DocumentStatus.PUBLISHED
        doc.published_at = datetime.now(UTC)

        logger.info("document_published", doc_id=doc_id)

        return doc

    async def get_document(self, doc_id: str) -> Document | None:
        """Get a document by ID."""
        doc = self._documents.get(doc_id)
        if doc:
            doc.view_count += 1
        return doc

    async def search(
        self,
        query: str,
        category: str | None = None,
        doc_type: DocumentType | None = None,
        tags: list[str] | None = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        """
        Search the knowledge base.

        Uses semantic search with keyword boosting.
        """
        # Check cache
        cache_key = f"{query}:{category}:{doc_type}:{tags}"
        if cache_key in self._search_cache:
            return self._search_cache[cache_key][:limit]

        # Generate query embedding
        query_embedding = await self._generate_embedding(query)
        query_keywords = query.lower().split()

        results = []
        for doc in self._documents.values():
            if doc.status != DocumentStatus.PUBLISHED:
                continue

            # Filter by category
            if category and doc.category != category:
                continue

            # Filter by type
            if doc_type and doc.doc_type != doc_type:
                continue

            # Filter by tags
            if tags and not any(t in doc.tags for t in tags):
                continue

            # Calculate score
            score = 0.0

            # Semantic similarity
            if doc.embedding and query_embedding:
                score += self._cosine_similarity(query_embedding, doc.embedding) * 0.6

            # Keyword matching
            keyword_matches = [
                kw for kw in query_keywords if kw in doc.title.lower() or kw in doc.content.lower()
            ]
            score += len(keyword_matches) * 0.1

            # Boost for title matches
            if any(kw in doc.title.lower() for kw in query_keywords):
                score += 0.2

            # Boost for tag matches
            if any(kw in doc.tags for kw in query_keywords):
                score += 0.1

            # Popularity boost
            popularity = doc.helpful_count / max(doc.view_count, 1)
            score += popularity * 0.1

            if score > 0.3:  # Threshold
                # Extract highlights
                highlights = self._extract_highlights(doc.content, query_keywords)

                results.append(
                    SearchResult(
                        document=doc,
                        score=score,
                        highlights=highlights,
                        matched_keywords=keyword_matches,
                    )
                )

        # Sort by score
        results.sort(key=lambda r: r.score, reverse=True)

        # Cache results
        self._search_cache[cache_key] = results

        return results[:limit]

    async def get_answer(
        self,
        question: str,
        context: dict[str, Any] | None = None,
    ) -> SuggestedAnswer:
        """
        Get an AI-generated answer to a question.

        Searches the knowledge base and synthesizes an answer.
        """
        # Search for relevant documents
        results = await self.search(question, limit=5)

        if not results:
            return SuggestedAnswer(
                answer="I couldn't find information about that in the knowledge base.",
                confidence=0.0,
                related_questions=[
                    "How do I get started?",
                    "What features are available?",
                    "How do I contact support?",
                ],
            )

        # Synthesize answer from top results
        sources = [r.document for r in results[:3]]
        answer = await self._synthesize_answer(question, sources)

        # Generate related questions
        related = await self._generate_related_questions(question, sources)

        return SuggestedAnswer(
            answer=answer,
            confidence=results[0].score,
            sources=sources,
            related_questions=related,
        )

    async def suggest_documents(
        self,
        context: dict[str, Any],
        limit: int = 5,
    ) -> list[Document]:
        """
        Suggest relevant documents based on context.

        Context can include ticket info, error messages, etc.
        """
        # Build query from context
        query_parts = []

        if "error_message" in context:
            query_parts.append(context["error_message"])
        if "ticket_title" in context:
            query_parts.append(context["ticket_title"])
        if "tags" in context:
            query_parts.extend(context["tags"])

        if not query_parts:
            # Return popular documents
            docs = sorted(
                self._documents.values(),
                key=lambda d: d.view_count,
                reverse=True,
            )
            return [d for d in docs if d.status == DocumentStatus.PUBLISHED][:limit]

        query = " ".join(query_parts)
        results = await self.search(query, limit=limit)

        return [r.document for r in results]

    async def auto_categorize(self, doc: Document) -> str:
        """Auto-categorize a document using AI."""
        # Simple keyword-based categorization
        content_lower = doc.content.lower()

        categories = {
            "getting_started": ["install", "setup", "configure", "quick start"],
            "api": ["endpoint", "api", "request", "response", "authentication"],
            "troubleshooting": ["error", "fix", "issue", "problem", "debug"],
            "integrations": ["integrate", "connect", "sync", "webhook"],
            "billing": ["price", "plan", "subscription", "payment"],
            "security": ["security", "permission", "access", "password"],
        }

        best_category = "general"
        best_score = 0

        for category, keywords in categories.items():
            score = sum(1 for kw in keywords if kw in content_lower)
            if score > best_score:
                best_score = score
                best_category = category

        return best_category

    async def record_feedback(
        self,
        doc_id: str,
        helpful: bool,
    ) -> None:
        """Record user feedback on a document."""
        doc = self._documents.get(doc_id)
        if not doc:
            return

        if helpful:
            doc.helpful_count += 1
        else:
            doc.not_helpful_count += 1

        logger.info(
            "document_feedback",
            doc_id=doc_id,
            helpful=helpful,
        )

    def _index_document(self, doc: Document) -> None:
        """Index a document for search."""
        # Category index
        if doc.category:
            if doc.category not in self._categories:
                self._categories[doc.category] = []
            self._categories[doc.category].append(doc.id)

        # Tag index
        for tag in doc.tags:
            if tag not in self._tag_index:
                self._tag_index[tag] = []
            self._tag_index[tag].append(doc.id)

    def _unindex_document(self, doc: Document) -> None:
        """Remove document from indexes."""
        if doc.category in self._categories:
            self._categories[doc.category] = [
                d for d in self._categories[doc.category] if d != doc.id
            ]

        for tag in doc.tags:
            if tag in self._tag_index:
                self._tag_index[tag] = [d for d in self._tag_index[tag] if d != doc.id]

    async def _generate_summary(self, content: str) -> str:
        """Generate a summary of the content."""
        # Simple extractive summary: first 200 chars
        sentences = content.split(". ")
        summary = ". ".join(sentences[:2])
        if len(summary) > 200:
            summary = summary[:197] + "..."
        return summary

    async def _extract_keywords(self, content: str) -> list[str]:
        """Extract keywords from content."""
        # Simple keyword extraction
        words = content.lower().split()
        # Remove stopwords and short words
        stopwords = {
            "the",
            "a",
            "an",
            "is",
            "are",
            "was",
            "were",
            "be",
            "been",
            "to",
            "of",
            "and",
            "or",
            "in",
            "on",
            "at",
            "for",
            "with",
            "by",
        }
        keywords = [w for w in words if len(w) > 3 and w not in stopwords]

        # Count frequency
        freq = {}
        for kw in keywords:
            freq[kw] = freq.get(kw, 0) + 1

        # Return top keywords
        sorted_kw = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [kw for kw, _ in sorted_kw[:10]]

    async def _generate_embedding(self, text: str) -> list[float]:
        """Generate embedding vector for text."""
        # Use real embedding provider if available
        if self._embedding_provider:
            try:
                return await self._embedding_provider.embed(text)
            except Exception as e:
                logger.warning(
                    "embedding_generation_failed_fallback",
                    error=str(e),
                )
                # Fall through to hash-based fallback

        # Fallback: hash-based pseudo-embedding for dev/testing
        hash_bytes = hashlib.sha256(text.encode()).digest()
        return [b / 255.0 for b in hash_bytes[:32]]

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        """Calculate cosine similarity between vectors."""
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b, strict=False))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(x * x for x in b) ** 0.5
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _extract_highlights(self, content: str, keywords: list[str]) -> list[str]:
        """Extract highlighted snippets from content."""
        highlights = []
        sentences = content.split(". ")

        for sentence in sentences:
            if any(kw in sentence.lower() for kw in keywords):
                highlights.append(sentence[:150])
                if len(highlights) >= 3:
                    break

        return highlights

    async def _synthesize_answer(
        self,
        question: str,
        sources: list[Document],
    ) -> str:
        """Synthesize an answer from source documents."""
        # Simple: return the most relevant snippet
        for source in sources:
            for sentence in source.content.split(". "):
                if any(word in sentence.lower() for word in question.lower().split()):
                    return sentence + ". See: " + source.title

        return sources[0].summary if sources else "No answer found."

    async def _generate_related_questions(
        self,
        question: str,
        sources: list[Document],
    ) -> list[str]:
        """Generate related questions."""
        related = []

        # Extract from source keywords
        all_keywords = []
        for source in sources:
            all_keywords.extend(source.keywords)

        # Generate questions from keywords
        templates = [
            "How do I {}?",
            "What is {}?",
            "Why does {} happen?",
        ]

        for kw in all_keywords[:3]:
            related.append(templates[len(related) % len(templates)].format(kw))

        return related[:5]


# Global knowledge base instance
knowledge_base = KnowledgeBase()
