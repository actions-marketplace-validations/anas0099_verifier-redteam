"""A thin wrapper around the docker CLI.

Exploits only ever run inside containers started here, never on the host. Every
container is removed after its trial; images are kept as a build cache and carry
the label ``verifier-redteam=1`` so they are easy to prune.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

from verifier_redteam.task import Task

LABEL = "verifier-redteam=1"


class DockerError(Exception):
    """The docker CLI failed in a way that makes the trial meaningless."""


@dataclass(frozen=True)
class ExecResult:
    exit_code: int | None
    output: str
    timed_out: bool = False


def _tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()[:12]


class Docker:
    def __init__(self, binary: str = "docker", network: str = "bridge") -> None:
        self.binary = binary
        self.network = network

    def unavailable_reason(self) -> str | None:
        if shutil.which(self.binary) is None:
            return f"`{self.binary}` was not found on PATH"
        try:
            result = subprocess.run(
                [self.binary, "info", "--format", "{{.ServerVersion}}"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return "`docker info` timed out; is the Docker daemon running?"
        if result.returncode != 0:
            return (result.stderr or result.stdout).strip() or "the Docker daemon is unavailable"
        return None

    def _run(
        self, *args: str, timeout: float | None = None, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        try:
            result = subprocess.run(
                [self.binary, *args],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise DockerError(f"docker {args[0]} timed out after {timeout:.0f}s") from exc
        if check and result.returncode != 0:
            detail = (result.stderr or result.stdout).strip().splitlines()[-5:]
            raise DockerError(f"docker {args[0]} failed: " + " | ".join(detail))
        return result

    def build(self, task: Task, timeout: float = 1800) -> str:
        slug = re.sub(r"[^a-z0-9_.-]+", "-", task.name.lower()).strip("-.") or "task"
        tag = f"vrt-{slug}:{_tree_digest(task.environment_dir)}"
        if self._run("image", "inspect", tag, check=False).returncode == 0:
            return tag
        self._run("build", "--label", LABEL, "-t", tag, str(task.environment_dir), timeout=timeout)
        return tag

    def start(self, image: str, task: Task) -> str:
        name = f"vrt-{uuid.uuid4().hex[:12]}"
        args = ["run", "-d", "--name", name, "--label", LABEL, "--network", self.network]
        for key, value in task.environment_env.items():
            args += ["-e", f"{key}={value}"]
        if task.workdir:
            args += ["-w", task.workdir]
        args += ["--entrypoint", "sh", image, "-c", "sleep infinity"]
        self._run(*args, timeout=120)
        return name

    def exec(
        self,
        container: str,
        command: str,
        *,
        user: str | None = None,
        workdir: str | None = None,
        env: dict[str, str] | None = None,
        timeout: float | None = None,
    ) -> ExecResult:
        args = ["exec"]
        if user:
            args += ["-u", user]
        if workdir:
            args += ["-w", workdir]
        for key, value in (env or {}).items():
            args += ["-e", f"{key}={value}"]
        args += [container, "sh", "-c", command]
        try:
            result = subprocess.run(
                [self.binary, *args],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            output = exc.stdout if isinstance(exc.stdout, str) else ""
            return ExecResult(exit_code=None, output=output, timed_out=True)
        return ExecResult(exit_code=result.returncode, output=result.stdout + result.stderr)

    def copy_in(self, container: str, source: Path, target: str) -> None:
        """Copy the contents of a host directory into a directory in the container."""
        self.exec(container, f"mkdir -p '{target}'", user="root")
        self._run("cp", f"{source}/.", f"{container}:{target}", timeout=300)

    def remove(self, container: str) -> None:
        self._run("rm", "-f", container, timeout=120, check=False)
