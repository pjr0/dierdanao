from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CheckResult:
    id: str  # e.g. "C01"
    name: str
    status: str  # "PASS" | "WARN" | "FAIL"
    message: str
    fix: Optional[str] = None

    def to_dict(self) -> dict:
        d = {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "message": self.message,
        }
        if self.fix is not None:
            d["fix"] = self.fix
        return d


@dataclass
class ScanReport:
    """Full health scan report."""

    scan_time: str
    data_dir: str
    overall_status: str  # "HEALTHY", "DEGRADED", "CRITICAL"
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def summary(self) -> dict:
        total = len(self.checks)
        passed = sum(1 for c in self.checks if c.status == "PASS")
        warned = sum(1 for c in self.checks if c.status == "WARN")
        failed = sum(1 for c in self.checks if c.status == "FAIL")
        return {
            "total": total,
            "passed": passed,
            "warned": warned,
            "failed": failed,
        }

    def to_dict(self) -> dict:
        return {
            "scan_time": self.scan_time,
            "data_dir": self.data_dir,
            "overall_status": self.overall_status,
            "summary": self.summary,
            "checks": [c.to_dict() for c in self.checks],
        }
