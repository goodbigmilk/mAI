from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class AgentConfig:
    model: str = "openai/gpt-5"
    max_steps: int = 8
    workdir: Path = Path.cwd()

