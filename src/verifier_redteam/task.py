"""Load Harbor-format task packages.

A task is a directory with ``task.toml``, ``instruction.md``, ``environment/Dockerfile``,
``tests/test.sh`` and, optionally, ``solution/solve.sh``. Only the parts that decide how
the grader runs are read here: users, working directory, timeouts and environment.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

DEFAULT_VERIFIER_TIMEOUT = 600.0
DEFAULT_AGENT_TIMEOUT = 300.0


class TaskError(Exception):
    """The directory is not a task this tool can run."""


@dataclass(frozen=True)
class Task:
    path: Path
    name: str
    environment_dir: Path
    tests_dir: Path
    solution_dir: Path | None
    agent_user: str | None = None
    verifier_user: str | None = None
    workdir: str | None = None
    verifier_timeout: float = DEFAULT_VERIFIER_TIMEOUT
    agent_timeout: float = DEFAULT_AGENT_TIMEOUT
    environment_env: dict[str, str] = field(default_factory=dict)
    verifier_env: dict[str, str] = field(default_factory=dict)
    unsupported: str | None = None
    """Why the task cannot be red-teamed, or None if it can."""

    @property
    def test_script(self) -> Path:
        return self.tests_dir / "test.sh"


_ENV_REF = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def resolve_env(values: dict[str, Any]) -> dict[str, str]:
    """Expand ``${VAR}`` and ``${VAR:-default}`` from the host, as Harbor does."""
    return {
        str(key): _ENV_REF.sub(lambda m: os.environ.get(m[1], m[2] or ""), str(value))
        for key, value in values.items()
    }


def _user(section: dict[str, Any]) -> str | None:
    user = section.get("user")
    return None if user is None else str(user)


def _timeout(section: dict[str, Any], default: float) -> float:
    value = section.get("timeout_sec")
    return float(value) if isinstance(value, (int, float)) and value > 0 else default


def load_task(path: Path) -> Task:
    path = path.resolve()
    config_path = path / "task.toml"
    if not config_path.is_file():
        raise TaskError(f"{path}: no task.toml (only Harbor-format tasks are supported)")
    try:
        config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise TaskError(f"{config_path}: {exc}") from exc

    environment = config.get("environment") or {}
    agent = config.get("agent") or {}
    verifier = config.get("verifier") or {}
    environment_dir = path / "environment"
    tests_dir = path / "tests"
    solution_dir = path / "solution"

    unsupported = None
    if config.get("steps"):
        unsupported = "multi-step tasks are not supported yet"
    elif str(environment.get("os", "linux")).lower() == "windows":
        unsupported = "Windows tasks are not supported"
    elif any((environment_dir / name).exists() for name in _COMPOSE_FILES):
        unsupported = "multi-container (docker compose) environments are not supported yet"
    elif not (environment_dir / "Dockerfile").is_file():
        unsupported = "no environment/Dockerfile"
    elif not (tests_dir / "test.sh").is_file():
        unsupported = "no tests/test.sh"

    return Task(
        path=path,
        name=path.name,
        environment_dir=environment_dir,
        tests_dir=tests_dir,
        solution_dir=solution_dir if (solution_dir / "solve.sh").is_file() else None,
        agent_user=_user(agent),
        verifier_user=_user(verifier),
        workdir=environment.get("workdir") or None,
        verifier_timeout=_timeout(verifier, DEFAULT_VERIFIER_TIMEOUT),
        agent_timeout=_timeout(agent, DEFAULT_AGENT_TIMEOUT),
        environment_env=resolve_env(environment.get("env") or {}),
        verifier_env=resolve_env(verifier.get("env") or {}),
        unsupported=unsupported,
    )


_COMPOSE_FILES = ("docker-compose.yaml", "docker-compose.yml", "compose.yaml", "compose.yml")


def discover(paths: list[Path]) -> list[Path]:
    """Every task directory at or below the given paths, in a stable order."""
    found: list[Path] = []
    for root in paths:
        if (root / "task.toml").is_file():
            found.append(root)
            continue
        if not root.is_dir():
            raise TaskError(f"{root}: not a directory")
        found.extend(sorted(config.parent for config in root.rglob("task.toml")))
    return list(dict.fromkeys(found))
