from dataclasses import dataclass, field
from typing import Any


@dataclass
class Memory:
    """A single memory entry with metadata."""
    id: str
    content: str
    metadata: dict = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    is_compressed: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "Memory":
        metadata = d.get("metadata", {}) or {}
        return cls(
            id=d.get("id", ""),
            content=d.get("content", ""),
            metadata=metadata,
            created_at=d.get("created_at", ""),
            updated_at=d.get("updated_at", ""),
            is_compressed=bool(d.get("is_compressed", False)),
        )


@dataclass
class SearchResult:
    """A memory entry returned from a search query, with a similarity score."""
    id: str
    content: str
    score: float
    metadata: dict = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_dict(cls, d: dict) -> "SearchResult":
        metadata = d.get("metadata", {}) or {}
        return cls(
            id=d.get("id", ""),
            content=d.get("content", ""),
            score=float(d.get("score", 0.0)),
            metadata=metadata,
            created_at=d.get("created_at", ""),
            updated_at=d.get("updated_at", ""),
        )
