import tomllib
from pathlib import Path

import pytest

from tachyonpulse.cli import main


def test_version_matches_project(capsys):
    project = Path(__file__).parents[1] / "pyproject.toml"
    version = tomllib.loads(project.read_text(encoding="utf-8"))["project"]["version"]
    with pytest.raises(SystemExit) as result:
        main(["--version"])
    assert result.value.code == 0
    assert f"{version} (Python core)" in capsys.readouterr().out
