from __future__ import annotations

from dataclasses import dataclass, field

from services.embedding_service import EmbeddingService, cosine_similarity


@dataclass
class MemoryItem:
    school_id: int | None
    role: str
    text: str
    metadata: dict
    vector: list[float] = field(default_factory=list)


class SchoolMemoryStore:
    def __init__(self) -> None:
        self._embedder = EmbeddingService()
        self._items: list[MemoryItem] = []

    def add(self, *, school_id: int | None, role: str, text: str, metadata: dict | None = None) -> None:
        self._items.append(
            MemoryItem(
                school_id=school_id,
                role=role.upper(),
                text=text,
                metadata=metadata or {},
                vector=self._embedder.embed(text),
            )
        )

    def search(self, *, school_id: int | None, role: str, query: str, limit: int = 4) -> list[dict]:
        query_vector = self._embedder.embed(query)
        allowed = []
        role = role.upper()
        for item in self._items:
            if item.school_id != school_id:
                continue
            if item.role not in {role, "ALL"}:
                continue
            allowed.append((cosine_similarity(query_vector, item.vector), item))
        allowed.sort(key=lambda row: row[0], reverse=True)
        return [
            {"text": item.text, "metadata": item.metadata, "score": round(score, 4)}
            for score, item in allowed[:limit]
        ]
