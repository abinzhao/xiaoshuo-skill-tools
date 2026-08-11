from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str
    path: str
    message: str
