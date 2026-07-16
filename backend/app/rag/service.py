"""
Retrieval layer for Athena. Wraps Qdrant + Sentence Transformers so agents
never talk to the vector DB directly — same isolation principle as the ORM
layer for Postgres and the driver wrapper for Neo4j.

Corpus scope (foundation): MITRE ATT&CK technique descriptions, ingested via
scripts/ingest_mitre.py (see rag/ingest.py). CVE/NIST/CERT feeds plug into the
same `upsert_documents` contract — each is just a different loader.
"""
from __future__ import annotations

from dataclasses import dataclass

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

from app.core.config import settings


@dataclass
class RetrievedDocument:
    doc_id: str
    text: str
    score: float
    metadata: dict


class RagService:
    """
    Both the Qdrant connection and the embedding model are lazily initialized
    on first use rather than in __init__. This matters in practice: the
    embedder downloads weights on first load, and this class is imported
    transitively by app.main (via the chat and Athena endpoints). Eagerly
    constructing it would make the entire API fail to start without network
    access to the model hub, and would slow down every test/import that
    doesn't actually need retrieval.
    """

    def __init__(self) -> None:
        self._client: QdrantClient | None = None
        self._embedder: SentenceTransformer | None = None
        self._collection = settings.QDRANT_COLLECTION_THREAT_INTEL

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            self._client = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        return self._client

    @property
    def embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            self._embedder = SentenceTransformer(settings.SENTENCE_TRANSFORMER_MODEL)
        return self._embedder

    def ensure_collection(self) -> None:
        existing = [c.name for c in self.client.get_collections().collections]
        if self._collection in existing:
            return
        dim = self.embedder.get_sentence_embedding_dimension()
        self.client.create_collection(
            collection_name=self._collection,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )

    def upsert_documents(self, documents: list[dict]) -> None:
        """documents: [{id, text, metadata}] — metadata should include `source`
        (mitre_attack / cve / nist / cert) and `technique_id` where applicable."""
        self.ensure_collection()
        vectors = self.embedder.encode([d["text"] for d in documents]).tolist()
        points = [
            PointStruct(id=doc["id"], vector=vec, payload={"text": doc["text"], **doc.get("metadata", {})})
            for doc, vec in zip(documents, vectors)
        ]
        self.client.upsert(collection_name=self._collection, points=points)

    def search(self, query: str, top_k: int = 5, source_filter: str | None = None) -> list[RetrievedDocument]:
        self.ensure_collection()
        query_vector = self.embedder.encode(query).tolist()
        query_filter = None
        if source_filter:
            from qdrant_client.http.models import FieldCondition, Filter, MatchValue

            query_filter = Filter(must=[FieldCondition(key="source", match=MatchValue(value=source_filter))])

        hits = self.client.search(
            collection_name=self._collection,
            query_vector=query_vector,
            limit=top_k,
            query_filter=query_filter,
        )
        return [
            RetrievedDocument(doc_id=str(h.id), text=h.payload.get("text", ""), score=h.score, metadata=h.payload)
            for h in hits
        ]


rag_service = RagService()
