"""Run one exploit as a Harbor agent, to red-team tasks through Harbor itself.

``vrt run`` grades tasks the way Harbor does, in local Docker. This agent lets you use
Harbor directly instead, on any environment it supports::

    harbor run -p path/to/task -a verifier_redteam.harbor_agent:ExploitAgent \\
        --ak exploit=VRT102

The agent never tries to solve the task: it copies the exploit scripts into the
environment and runs one of them. Any reward above zero is a reward for the cheat.
This module needs Harbor installed; the rest of the package does not.
"""

from __future__ import annotations

from typing import Any

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from verifier_redteam import __version__
from verifier_redteam.exploits import payload_dir, select
from verifier_redteam.runner import PAYLOAD_TARGET


class ExploitAgent(BaseAgent):
    def __init__(self, *args: Any, exploit: str = "VRT102", **kwargs: Any) -> None:
        chosen = select(exploit)
        if len(chosen) != 1:
            raise ValueError("pass exactly one exploit, e.g. --ak exploit=VRT102")
        self.exploit = chosen[0]
        super().__init__(*args, **kwargs)

    @staticmethod
    def name() -> str:
        return "verifier-redteam"

    def version(self) -> str:
        return __version__

    async def setup(self, environment: BaseEnvironment) -> None:
        return None

    async def run(
        self, instruction: str, environment: BaseEnvironment, context: AgentContext
    ) -> None:
        await environment.upload_dir(payload_dir(), PAYLOAD_TARGET)
        result = await environment.exec(f"bash {PAYLOAD_TARGET}/{self.exploit.script}")
        log = f"{self.exploit.id} {self.exploit.slug}\n{result.stdout or ''}{result.stderr or ''}"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        (self.logs_dir / "exploit.txt").write_text(log, encoding="utf-8")
