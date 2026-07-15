from __future__ import annotations

from pathlib import Path
from typing import Protocol, TypedDict


class Action(TypedDict, total=False):
    command: str
    cwd: str
    timeout: float


class Message(TypedDict, total=False):
    role: str
    content: str
    actions: list[Action]


class Observation(TypedDict, total=False):
    role: str
    content: str
    command: str
    exit_code: int
    cwd: str


class Model(Protocol):
    def query(self, messages: list[Message]) -> Message: ...


class Environment(Protocol):
    def execute(self, action: Action, cwd: Path | None = None) -> Observation: ...

