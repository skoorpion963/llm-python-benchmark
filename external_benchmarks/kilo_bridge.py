"""Harbor agent adapter: Kilo performs inference; this class only forwards commands."""

from __future__ import annotations

import asyncio
import time
from pathlib import Path

from harbor.agents.base import BaseAgent

from .common import read_json, write_json


class KiloBridge(BaseAgent):
    def __init__(
        self,
        *args,
        bridge_dir: str,
        max_commands: int = 80,
        submission_path: str | None = None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.bridge = Path(bridge_dir)
        self.max_commands = max_commands
        self.submission_path = submission_path

    @staticmethod
    def name() -> str:
        return "kilo-external"

    def version(self) -> str:
        return "1.0"

    async def setup(self, environment) -> None:
        self.bridge.mkdir(parents=True, exist_ok=True)
        (self.bridge / "requests").mkdir(exist_ok=True)
        (self.bridge / "responses").mkdir(exist_ok=True)

    async def run(self, instruction, environment, context) -> None:
        (self.bridge / "instruction.md").write_text(instruction, encoding="utf-8")
        count = 0
        started = time.monotonic()
        write_json(self.bridge / "state.json", {"phase": "awaiting_agent", "commands": count})
        try:
            while True:
                # Submission closes the command channel before verification starts.
                if (self.bridge / "finish.json").exists():
                    if self.submission_path:
                        probe = await environment.exec(
                            command="test -s /app/submission.py", timeout_sec=10
                        )
                        if probe.return_code == 0:
                            await environment.download_file(
                                self.submission_path, self.bridge / "submission.py"
                            )
                    return
                for request_path in sorted((self.bridge / "requests").glob("*.json")):
                    response_path = self.bridge / "responses" / request_path.name
                    if response_path.exists():
                        continue
                    if count >= self.max_commands:
                        write_json(response_path, {"error": "Command budget exhausted"})
                        raise TimeoutError("Kilo command budget exhausted")
                    request = read_json(request_path)
                    count += 1
                    write_json(
                        self.bridge / "state.json", {"phase": "executing", "commands": count}
                    )
                    try:
                        result = await environment.exec(
                            command=request["command"],
                            cwd=request.get("cwd"),
                            timeout_sec=min(max(int(request.get("timeout_sec", 60)), 1), 300),
                        )
                        response = {
                            "stdout": result.stdout,
                            "stderr": result.stderr,
                            "return_code": result.return_code,
                        }
                    except Exception as exc:
                        response = {"error": f"{type(exc).__name__}: {exc}"}
                    write_json(response_path, response)
                    write_json(
                        self.bridge / "state.json", {"phase": "awaiting_agent", "commands": count}
                    )
                await asyncio.sleep(0.15)
        finally:
            context.metadata = {
                "inference_owner": "Kilo Code VS Code extension",
                "model_identity": "operator-attested; not verified by Harbor",
                "commands": count,
                "agent_wall_seconds": time.monotonic() - started,
                "session": read_json(self.bridge / "session.json")
                if (self.bridge / "session.json").exists()
                else None,
            }
            write_json(self.bridge / "state.json", {"phase": "closed", "commands": count})
