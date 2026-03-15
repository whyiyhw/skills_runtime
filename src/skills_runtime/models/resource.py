from dataclasses import dataclass
from pathlib import Path
from typing import Literal


ResourceKind = Literal["reference", "script", "asset"]


@dataclass
class ResourceRef:
    kind: ResourceKind
    rel_path: str
    abs_path: Path
