import pytest

from mai.agents.default import DefaultAgent
from mai.exceptions import FormatError


class SequencedModel:
    def __init__(self, messages: list[dict]) -> None:
        self.messages = messages

    def query(self, messages: list[dict[str, str]]) -> dict:
        return self.messages.pop(0)


class ExplodingModel:
    def query(self, messages: list[dict[str, str]]) -> dict:
        raise RuntimeError("boom")


class FormatErrorModel:
    def query(self, messages: list[dict[str, str]]) -> dict:
        raise FormatError(
            {"role": "assistant", "content": "done"},
            {"role": "user", "content": "Output must include a bash tool call."},
        )


class FakeEnvironment:
    def __init__(self, output: str = "hello") -> None:
        self.output = output
        self.commands: list[dict[str, str]] = []

    def execute(self, action: dict[str, str], cwd=None) -> dict[str, str | int]:
        self.commands.append(action)
        return {
            "role": "tool",
            "content": self.output,
            "command": action["command"],
            "exit_code": 0,
            "cwd": "",
        }


def test_agent_runs_command_and_stops_on_exit() -> None:
    env = FakeEnvironment()
    agent = DefaultAgent(
        SequencedModel(
            [
                {
                    "role": "assistant",
                    "content": "Running a command.",
                    "extra": {"actions": [{"command": "printf hello"}]},
                },
                {
                    "role": "assistant",
                    "content": "Task complete.",
                    "extra": {"actions": [{"command": "exit"}]},
                },
            ]
        ),
        env,
    )
    messages = agent.run("say hello")
    assert messages[-1]["role"] == "exit"
    assert messages[-1]["extra"]["exit_status"] == "Submitted"
    assert any(message["content"] == "hello" for message in messages if message["role"] == "tool")
    assert env.commands == [{"command": "printf hello"}]


def test_agent_exits_after_repeated_format_errors() -> None:
    agent = DefaultAgent(FormatErrorModel(), FakeEnvironment(), max_consecutive_format_errors=2)
    messages = agent.run("say hello")
    assert messages[-1]["role"] == "exit"
    assert messages[-1]["extra"]["exit_status"] == "RepeatedFormatError"


def test_agent_records_uncaught_exception_before_reraising() -> None:
    agent = DefaultAgent(ExplodingModel(), FakeEnvironment())
    with pytest.raises(RuntimeError, match="boom"):
        agent.run("say hello")
    assert agent.messages[-1]["role"] == "exit"
    assert agent.messages[-1]["extra"]["exit_status"] == "RuntimeError"


def test_step_delegates_command_execution_to_execute_actions() -> None:
    env = FakeEnvironment()
    agent = DefaultAgent(
        SequencedModel(
            [
                {
                    "role": "assistant",
                    "content": "Running a command.",
                    "extra": {"actions": [{"command": "printf hello"}]},
                }
            ]
        ),
        env,
    )
    agent.messages = [{"role": "user", "content": "say hello"}]
    assert agent.step() == [{"role": "tool", "content": "hello", "extra": {"command": "printf hello", "returncode": 0}}]
    assert env.commands == [{"command": "printf hello"}]
