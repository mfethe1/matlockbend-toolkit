"""
AI-powered knowledge base with semantic search.
"""

from jiraflow.knowledge.base import (
    Document,
    DocumentStatus,
    DocumentType,
    KnowledgeBase,
    SearchResult,
    SuggestedAnswer,
    knowledge_base,
)
from jiraflow.knowledge.embeddings import (
    CohereEmbeddings,
    EmbeddingProvider,
    LocalEmbeddings,
    OpenAIEmbeddings,
    PgVectorStore,
    SemanticSearch,
    create_semantic_search,
)

__all__ = [
    # Base
    "DocumentType",
    "DocumentStatus",
    "Document",
    "SearchResult",
    "SuggestedAnswer",
    "KnowledgeBase",
    "knowledge_base",
    # Embeddings
    "EmbeddingProvider",
    "OpenAIEmbeddings",
    "CohereEmbeddings",
    "LocalEmbeddings",
    "PgVectorStore",
    "SemanticSearch",
    "create_semantic_search",
]
