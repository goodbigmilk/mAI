from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path

from mai.types import Action, Observation

logger = logging.getLogger(__name__)


@dataclass
class LocalEnvironment:
    default_timeout: float = 30.0

    def execute(self, action: Action, cwd: Path | None = None) -> Observation:
        command = action["command"]
        workdir = Path(action.get("cwd") or cwd or Path.cwd())
        logger.info("Executing command in %s: %s", workdir, command)
        result = subprocess.run(
            command,
            shell=True,
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=action.get("timeout", self.default_timeout),
        )
        output = result.stdout if result.stdout else result.stderr
        logger.info("Command completed with exit code %s", result.returncode)
        return {
            "role": "tool",
            "content": output,
            "command": command,
            "exit_code": result.returncode,
            "cwd": str(workdir),
        }
