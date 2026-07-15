from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from zhipuai import ZhipuAI

from mai.exceptions import FormatError


BASH_TOOL = {
    "type": "function",
    "function": {
        "name": "bash",
        "description": "Execute a bash command",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The bash command to execute",
                }
            },
            "required": ["command"],
        },
    },
}

logger = logging.getLogger(__name__)


def parse_tool_calls(tool_calls: list) -> list[dict[str, str]]:
    if not tool_calls:
        raise FormatError(
            {"role": "user", "content": "Every assistant response must include a bash tool call."},
        )
    actions = []
    for tool_call in tool_calls:
        error = ""
        try:
            args = json.loads(tool_call.function.arguments)
        except Exception as exc:
            args = {}
            error = f"Error parsing tool call arguments: {exc}."
        if tool_call.function.name != "bash":
            error += f" Unknown tool '{tool_call.function.name}'."
        if "command" not in args:
            error += " Missing 'command' argument."
        if error:
            raise FormatError({"role": "user", "content": error.strip()})
        actions.append({"command": args["command"], "tool_call_id": tool_call.id})
    return actions


@dataclass
class Model:
    api_key: str = "9f1d0c2d0211403b8895046b4f644a3f.AI9oiv6MkIB1152b"
    model_name: str = "glm-4.5"
    client: ZhipuAI = field(init=False)

    def __post_init__(self) -> None:
        self.client = ZhipuAI(api_key=self.api_key)
        logger.info("Model initialized with %s", self.model_name)

    def query_lm(self, messages: list[dict[str, str]]) -> str:
        logger.info("Sending plain LM query with %s messages", len(messages))
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
        )
        logger.info("Plain LM query completed")
        return response.choices[0].message.content

    def query(self, messages: list[dict[str, str]]) -> dict:
        logger.info("Sending tool-call query with %s messages", len(messages))
        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=[{k: v for k, v in message.items() if k in {"role", "content", "tool_call_id"}} for message in messages],
            tools=[BASH_TOOL],
        )
        message = response.choices[0].message
        actions = parse_tool_calls(message.tool_calls or [])
        logger.info("Tool-call query completed with %s action(s)", len(actions))
        return {
            "role": message.role,
            "content": message.content or "",
            "tool_calls": [tool_call.model_dump() for tool_call in message.tool_calls or []],
            "extra": {
                "actions": actions,
                "response": response.model_dump(),
            },
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    model = Model()
    messages = [{"role": "user", "content": "列出当前目录的文件，然后结束任务。请始终调用 bash 工具。"}]
    print(model.query(messages))
