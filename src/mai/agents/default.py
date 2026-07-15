from __future__ import annotations

import logging
import traceback
from dataclasses import dataclass, field

from mai.environments.local import LocalEnvironment
from mai.exceptions import FormatError, InterruptAgentFlow, Submitted
from mai.models.model import Model
from mai.types import Environment

logger = logging.getLogger(__name__)


@dataclass
class DefaultAgent:
    model: Model
    env: Environment
    max_consecutive_format_errors: int = 3
    messages: list[dict[str, str]] = field(default_factory=list)
    n_consecutive_format_errors: int = 0

    def add_messages(self, *messages: dict[str, str]) -> list[dict[str, str]]:
        self.messages.extend(messages)
        return list(messages)

    def handle_uncaught_exception(self, error: Exception) -> list[dict[str, str]]:
        logger.exception("Uncaught agent exception: %s", error)
        return self.add_messages(
            {
                "role": "exit",
                "content": str(error),
                "extra": {
                    "exit_status": type(error).__name__,
                    "submission": "",
                    "traceback": traceback.format_exc(),
                },
            }
        )

    def run(self, task: str) -> list[dict[str, str]]:
        logger.info("Agent run started")
        self.n_consecutive_format_errors = 0
        self.messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful assistant. "
                    "When you want to run a command, output exactly one "
                    "```bash-action``` block. "
                    "When the task is complete, output ```bash-action\nexit\n```."
                ),
            },
            {"role": "user", "content": task},
        ]
        step_count = 0
        while True:
            try:
                step_count += 1
                logger.info("Starting step %s", step_count)
                self.step()
                logger.info("Finished step %s", step_count)
                self.n_consecutive_format_errors = 0
            except FormatError as error:
                logger.warning("Format error on step %s", step_count)
                self.n_consecutive_format_errors += 1
                self.add_messages(*error.messages)
                if 0 < self.max_consecutive_format_errors <= self.n_consecutive_format_errors:
                    logger.warning("Exceeded max consecutive format errors")
                    self.add_messages(
                        {
                            "role": "exit",
                            "content": "RepeatedFormatError",
                            "extra": {
                                "exit_status": "RepeatedFormatError",
                                "submission": "",
                            },
                        }
                    )
            except InterruptAgentFlow as error:
                logger.info("InterruptAgentFlow raised: %s", type(error).__name__)
                self.add_messages(*error.messages)
            except Exception as error:
                self.handle_uncaught_exception(error)
                raise
            if self.messages[-1]["role"] == "exit":
                logger.info("Agent run ended with status %s", self.messages[-1].get("extra", {}).get("exit_status", ""))
                break
        return self.messages

    def step(self) -> list[dict[str, str]]:
        return self.execute_actions(self.query())

    def query(self) -> dict[str, str]:
        logger.info("Querying model")
        message = self.model.query(self.messages)
        self.add_messages(message)
        logger.info("Received assistant message with %s action(s)", len(message.get("extra", {}).get("actions", [])))
        return message

    def execute_actions(self, message: dict[str, str]) -> list[dict[str, str]]:
        actions = message.get("extra", {}).get("actions", [])
        logger.info("Executing %s action(s)", len(actions))
        outputs = []
        for action in actions:
            logger.info("Action command: %s", action["command"])
            if action["command"] == "exit":
                raise Submitted(
                    {
                        "role": "exit",
                        "content": "Submitted",
                        "extra": {"exit_status": "Submitted", "submission": ""},
                    }
                )
            observation = self.env.execute(action)
            logger.info("Action finished with returncode %s", observation["exit_code"])
            output_message = {
                "role": "tool",
                "content": observation["content"],
                "extra": {
                    "command": action["command"],
                    "returncode": observation["exit_code"],
                },
            }
            if "tool_call_id" in action:
                output_message["tool_call_id"] = action["tool_call_id"]
            outputs.append(output_message)
        if not actions:
            raise Submitted(
                {
                    "role": "exit",
                    "content": "NoActions",
                    "extra": {"exit_status": "NoActions", "submission": ""},
                }
            )
        return self.add_messages(*outputs)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    agent = DefaultAgent(Model(), LocalEnvironment())
    print(agent.run("查看 /Users/kl/Documents/mProject/mAi/src/mai/agents/default.py 给出修改意见"))
