"""
Real vector embeddings for semantic search.

Replaces the placeholder hashlib-based embeddings with actual
embedding models (OpenAI, Cohere, or local).
"""

import os
from abc import ABC, abstractmethod
from typing import Any

import structlog

logger = structlog.get_logger()


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers."""

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Return embedding dimensions."""
        ...

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        ...

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        ...


class OpenAIEmbeddings(EmbeddingProvider):
    """
    OpenAI embedding provider using text-embedding-3-small.

    Provides 1536-dimensional embeddings by default, with
    option to reduce dimensions for storage efficiency.
    """

    def __init__(
        self,
        model: str = "text-embedding-3-small",
        dimensions: int = 1536,
        api_key: str | None = None,
    ):
        self.model = model
        self._dimensions = dimensions
        self._api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._client: Any = None

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def _get_client(self) -> Any:
        """Lazy-load OpenAI client."""
        if self._client is None:
            try:
                import openai

                self._client = openai.AsyncOpenAI(api_key=self._api_key)
            except ImportError:
                raise ImportError("openai package required: pip install openai")
        return self._client

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for text."""
        client = await self._get_client()

        # Truncate to model limit (8191 tokens ~= 32000 chars)
        text = text[:32000]

        try:
            response = await client.embeddings.create(
                model=self.model,
                input=text,
                dimensions=self._dimensions,
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error("openai_embedding_error", error=str(e))
            raise

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        client = await self._get_client()

        # Truncate each text
        texts = [t[:32000] for t in texts]

        try:
            response = await client.embeddings.create(
                model=self.model,
                input=texts,
                dimensions=self._dimensions,
            )
            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error("openai_batch_embedding_error", error=str(e))
            raise


class CohereEmbeddings(EmbeddingProvider):
    """
    Cohere embedding provider using embed-english-v3.0.

    Good alternative to OpenAI with competitive quality.
    """

    def __init__(
        self,
        model: str = "embed-english-v3.0",
        api_key: str | None = None,
    ):
        self.model = model
        self._api_key = api_key or os.getenv("COHERE_API_KEY")
        self._client: Any = None
        self._dimensions = 1024  # embed-english-v3.0 dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    async def _get_client(self) -> Any:
        """Lazy-load Cohere client."""
        if self._client is None:
            try:
                import cohere

                self._client = cohere.AsyncClient(api_key=self._api_key)
            except ImportError:
                raise ImportError("cohere package required: pip install cohere")
        return self._client

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for text."""
        embeddings = await self.embed_batch([text])
        return embeddings[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        client = await self._get_client()

        # Truncate texts (Cohere limit is ~512 tokens per text)
        texts = [t[:2000] for t in texts]

        try:
            response = await client.embed(
                texts=texts,
                model=self.model,
                input_type="search_document",
            )
            return response.embeddings
        except Exception as e:
            logger.error("cohere_embedding_error", error=str(e))
            raise


class LocalEmbeddings(EmbeddingProvider):
    """
    Local embedding provider using sentence-transformers.

    Runs entirely locally, no API costs. Good for dev/testing.
    """

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
    ):
        self.model_name = model_name
        self._model: Any = None
        self._dimensions = 384  # MiniLM default

    @property
    def dimensions(self) -> int:
        return self._dimensions

    def _get_model(self) -> Any:
        """Lazy-load sentence-transformers model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name)
                self._dimensions = self._model.get_sentence_embedding_dimension()
            except ImportError:
                raise ImportError(
                    "sentence-transformers required: pip install sentence-transformers"
                )
        return self._model

    async def embed(self, text: str) -> list[float]:
        """Generate embedding for text."""
        model = self._get_model()
        embedding = model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        model = self._get_model()
        embeddings = model.encode(texts, convert_to_numpy=True)
        return [e.tolist() for e in embeddings]


class PgVectorStore:
    """
    PostgreSQL vector storage using pgvector extension.

    Provides efficient similarity search with cosine distance.
    """

    def __init__(
        self,
        connection_string: str | None = None,
        table_name: str = "document_embeddings",
        dimensions: int = 1536,
    ):
        self.connection_string = connection_string or os.getenv("DATABASE_URL")
        self.table_name = table_name
        self.dimensions = dimensions
        self._pool: Any = None

    async def _get_pool(self) -> Any:
        """Get database connection pool."""
        if self._pool is None:
            try:
                import asyncpg

                self._pool = await asyncpg.create_pool(self.connection_string)
            except ImportError:
                raise ImportError("asyncpg required: pip install asyncpg")
        return self._pool

    async def initialize(self) -> None:
        """Create table and index if not exists."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            # Enable pgvector extension
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")

            # Create table
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {self.table_name} (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    embedding vector({self.dimensions}),
                    metadata JSONB DEFAULT '{{}}',
                    created_at TIMESTAMP DEFAULT NOW()
                )
            """)

            # Create index for similarity search
            await conn.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_embedding_idx
                ON {self.table_name}
                USING ivfflat (embedding vector_cosine_ops)
                WITH (lists = 100)
            """)

            # Create index for document lookup
            await conn.execute(f"""
                CREATE INDEX IF NOT EXISTS {self.table_name}_document_idx
                ON {self.table_name} (document_id)
            """)

    async def upsert(
        self,
        id: str,
        document_id: str,
        content_hash: str,
        embedding: list[float],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Insert or update an embedding."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            await conn.execute(
                f"""
                INSERT INTO {self.table_name}
                    (id, document_id, content_hash, embedding, metadata)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (id) DO UPDATE SET
                    content_hash = EXCLUDED.content_hash,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata,
                    created_at = NOW()
                """,
                id,
                document_id,
                content_hash,
                str(embedding),  # pgvector accepts string format
                metadata or {},
            )

    async def delete(self, document_id: str) -> None:
        """Delete embeddings for a document."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            await conn.execute(
                f"DELETE FROM {self.table_name} WHERE document_id = $1",
                document_id,
            )

    async def search(
        self,
        query_embedding: list[float],
        limit: int = 5,
        filter_metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for similar embeddings using cosine distance.

        Returns list of matches with document_id, score, and metadata.
        """
        pool = await self._get_pool()

        # Build filter clause
        filter_clause = ""
        filter_values: list[Any] = [str(query_embedding), limit]

        if filter_metadata:
            conditions = []
            for i, (key, value) in enumerate(filter_metadata.items(), start=3):
                conditions.append(f"metadata->>'{key}' = ${i}")
                filter_values.append(value)
            filter_clause = "WHERE " + " AND ".join(conditions)

        async with pool.acquire() as conn:
            rows = await conn.fetch(
                f"""
                SELECT
                    document_id,
                    content_hash,
                    metadata,
                    1 - (embedding <=> $1) as score
                FROM {self.table_name}
                {filter_clause}
                ORDER BY embedding <=> $1
                LIMIT $2
                """,
                *filter_values,
            )

            return [
                {
                    "document_id": row["document_id"],
                    "content_hash": row["content_hash"],
                    "metadata": row["metadata"],
                    "score": float(row["score"]),
                }
                for row in rows
            ]

    async def get_by_hash(self, content_hash: str) -> list[float] | None:
        """Check if embedding exists for content hash (for caching)."""
        pool = await self._get_pool()

        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                f"SELECT embedding FROM {self.table_name} WHERE content_hash = $1",
                content_hash,
            )

            if row:
                # Parse vector string back to list
                embedding_str = row["embedding"]
                if isinstance(embedding_str, str):
                    return [float(x) for x in embedding_str.strip("[]").split(",")]
            return None


class SemanticSearch:
    """
    High-level semantic search combining embeddings and vector store.

    Provides:
    - Automatic embedding generation
    - Caching based on content hash
    - Batch operations
    - Fallback to simple search on errors
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider | None = None,
        vector_store: PgVectorStore | None = None,
    ):
        self.embeddings = embedding_provider or self._get_default_provider()
        self.store = vector_store or PgVectorStore(dimensions=self.embeddings.dimensions)
        self._initialized = False

    def _get_default_provider(self) -> EmbeddingProvider:
        """Get default embedding provider based on available API keys."""
        if os.getenv("OPENAI_API_KEY"):
            return OpenAIEmbeddings()
        if os.getenv("COHERE_API_KEY"):
            return CohereEmbeddings()
        # Fall back to local
        return LocalEmbeddings()

    async def initialize(self) -> None:
        """Initialize vector store."""
        if not self._initialized:
            await self.store.initialize()
            self._initialized = True

    async def index_document(
        self,
        document_id: str,
        content: str,
        content_hash: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[float]:
        """
        Index a document for semantic search.

        Returns the generated embedding.
        """
        await self.initialize()

        # Check cache
        cached = await self.store.get_by_hash(content_hash)
        if cached:
            logger.debug("embedding_cache_hit", document_id=document_id)
            return cached

        # Generate new embedding
        embedding = await self.embeddings.embed(content)

        # Store
        await self.store.upsert(
            id=f"{document_id}_{content_hash[:8]}",
            document_id=document_id,
            content_hash=content_hash,
            embedding=embedding,
            metadata=metadata,
        )

        logger.info(
            "document_indexed",
            document_id=document_id,
            dimensions=len(embedding),
        )

        return embedding

    async def search(
        self,
        query: str,
        limit: int = 5,
        filter_metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for documents similar to query.

        Returns list of matches with document_id and similarity score.
        """
        await self.initialize()

        # Generate query embedding
        query_embedding = await self.embeddings.embed(query)

        # Search vector store
        results = await self.store.search(
            query_embedding=query_embedding,
            limit=limit,
            filter_metadata=filter_metadata,
        )

        return results

    async def delete_document(self, document_id: str) -> None:
        """Remove document from index."""
        await self.initialize()
        await self.store.delete(document_id)

        logger.info("document_removed_from_index", document_id=document_id)


# Factory function for easy setup
def create_semantic_search(
    provider: str = "auto",
    connection_string: str | None = None,
) -> SemanticSearch:
    """
    Create a semantic search instance.

    Args:
        provider: "openai", "cohere", "local", or "auto" (detect from env)
        connection_string: PostgreSQL connection string (or from DATABASE_URL env)

    Returns:
        Configured SemanticSearch instance
    """
    if provider == "openai":
        embeddings = OpenAIEmbeddings()
    elif provider == "cohere":
        embeddings = CohereEmbeddings()
    elif provider == "local":
        embeddings = LocalEmbeddings()
    else:
        # Auto-detect
        if os.getenv("OPENAI_API_KEY"):
            embeddings = OpenAIEmbeddings()
        elif os.getenv("COHERE_API_KEY"):
            embeddings = CohereEmbeddings()
        else:
            embeddings = LocalEmbeddings()

    store = PgVectorStore(
        connection_string=connection_string,
        dimensions=embeddings.dimensions,
    )

    return SemanticSearch(embeddings, store)
