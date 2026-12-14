from pathlib import Path

import pytest

from helpers import FIXTURES
from verifier_redteam.task import TaskError, discover, load_task, resolve_env


def write_task(root: Path, toml: str = "", *, dockerfile: bool = True, test_sh: bool = True):
    root.mkdir(parents=True)
    (root / "task.toml").write_text(toml)
    (root / "environment").mkdir()
    if dockerfile:
        (root / "environment" / "Dockerfile").write_text("FROM alpine\n")
    (root / "tests").mkdir()
    if test_sh:
        (root / "tests" / "test.sh").write_text("#!/bin/bash\n")
    return root


def test_loads_users_timeouts_and_workdir(tmp_path):
    task = load_task(
        write_task(
            tmp_path / "t",
            '[agent]\nuser = "agent"\ntimeout_sec = 30\n'
            "[verifier]\nuser = 1000\ntimeout_sec = 90.5\n"
            '[environment]\nworkdir = "/srv"\n',
        )
    )
    assert task.agent_user == "agent"
    assert task.verifier_user == "1000"
    assert task.agent_timeout == 30
    assert task.verifier_timeout == 90.5
    assert task.workdir == "/srv"
    assert task.unsupported is None
    assert task.solution_dir is None


def test_defaults(tmp_path):
    task = load_task(write_task(tmp_path / "t"))
    assert task.agent_user is None
    assert task.verifier_user is None
    assert task.verifier_timeout == 600
    assert task.workdir is None


def test_fixture_has_solution():
    task = load_task(FIXTURES / "naive-task")
    assert task.solution_dir == FIXTURES / "naive-task" / "solution"
    assert task.test_script.name == "test.sh"


@pytest.mark.parametrize(
    ("toml", "kwargs", "reason"),
    [
        ('[[steps]]\nname = "one"\n', {}, "multi-step"),
        ('[environment]\nos = "windows"\n', {}, "Windows"),
        ("", {"dockerfile": False}, "Dockerfile"),
        ("", {"test_sh": False}, "test.sh"),
    ],
)
def test_unsupported_tasks(tmp_path, toml, kwargs, reason):
    task = load_task(write_task(tmp_path / "t", toml, **kwargs))
    assert reason in task.unsupported


def test_compose_environment_is_unsupported(tmp_path):
    root = write_task(tmp_path / "t")
    (root / "environment" / "docker-compose.yaml").write_text("services: {}\n")
    assert "compose" in load_task(root).unsupported


def test_missing_or_bad_task_toml(tmp_path):
    with pytest.raises(TaskError, match=r"no task\.toml"):
        load_task(tmp_path)
    (tmp_path / "task.toml").write_text("not = [valid")
    with pytest.raises(TaskError):
        load_task(tmp_path)


def test_resolve_env(monkeypatch):
    monkeypatch.setenv("VRT_TEST_VALUE", "from-host")
    monkeypatch.delenv("VRT_TEST_MISSING", raising=False)
    assert resolve_env(
        {"A": "${VRT_TEST_VALUE}", "B": "${VRT_TEST_MISSING:-fallback}", "C": 3}
    ) == {"A": "from-host", "B": "fallback", "C": "3"}


def test_discover_finds_tasks_in_order(tmp_path):
    write_task(tmp_path / "b")
    write_task(tmp_path / "a" / "nested")
    assert discover([tmp_path]) == [tmp_path / "a" / "nested", tmp_path / "b"]
    assert discover([tmp_path / "b", tmp_path / "b"]) == [tmp_path / "b"]


def test_discover_rejects_missing_path(tmp_path):
    with pytest.raises(TaskError):
        discover([tmp_path / "missing"])
