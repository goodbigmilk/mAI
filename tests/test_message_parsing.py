import pytest

from mai.exceptions import FormatError
from mai.models.model import parse_tool_calls


class Function:
    def __init__(self, arguments: str) -> None:
        self.arguments = arguments
        self.name = "bash"


class ToolCall:
    def __init__(self, arguments: str, call_id: str = "call_1") -> None:
        self.id = call_id
        self.function = Function(arguments)


def test_parse_tool_calls_returns_actions() -> None:
    assert parse_tool_calls([ToolCall('{"command": "ls -la"}')]) == [{"command": "ls -la", "tool_call_id": "call_1"}]


def test_parse_tool_calls_raises_format_error_without_tool_calls() -> None:
    with pytest.raises(FormatError):
        parse_tool_calls([])
