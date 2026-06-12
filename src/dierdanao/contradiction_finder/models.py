from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Memory:
    id: str
    content: str
    keywords: list[str] = field(default_factory=list)
    stance: Optional[str] = None
    viewpoint: Optional[str] = None


@dataclass
class Evidence:
    type: str
    detail: str


@dataclass
class Contradiction:
    memory_a: Memory
    memory_b: Memory
    similarity: float
    evidence: list[Evidence]
