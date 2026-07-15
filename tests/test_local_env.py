from pathlib import Path

from mai.environments.local import LocalEnvironment


def test_local_environment_executes_command_in_requested_directory(tmp_path: Path) -> None:
    output = LocalEnvironment().execute({"command": "pwd"}, cwd=tmp_path)
    assert output["cwd"] == str(tmp_path)
    assert output["content"].strip() == str(tmp_path)
    assert output["exit_code"] == 0

