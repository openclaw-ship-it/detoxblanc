from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass
class AgentResult:
    agent_name: str
    task: str
    output: str
    input_tokens: int = 0
    output_tokens: int = 0
    duration_ms: int = 0
    stopped_reason: str | None = None
    backend: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "task": self.task,
            "output": self.output,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "duration_ms": self.duration_ms,
            "stopped_reason": self.stopped_reason,
            "backend": self.backend,
        }


class Backend(Protocol):
    name: str

    def call(
        self,
        *,
        system_prompt: str,
        user_message: str,
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]: ...


class AnthropicSDKBackend:
    """Uses the official Anthropic Python SDK. Requires ANTHROPIC_API_KEY."""

    name = "anthropic-sdk"

    def __init__(self) -> None:
        from anthropic import Anthropic

        self._client = Anthropic()

    def call(
        self,
        *,
        system_prompt: str,
        user_message: str,
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        response = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
        text = "\n".join(b.text for b in response.content if b.type == "text")
        return {
            "text": text,
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "stop_reason": response.stop_reason,
            "raw": {"id": response.id, "model": response.model},
        }


class ClaudeCliBackend:
    """Uses the local `claude --print` CLI (session auth, no API key needed)."""

    name = "claude-cli"

    def __init__(self) -> None:
        if not shutil.which("claude"):
            raise RuntimeError("`claude` CLI not found on PATH")

    def call(
        self,
        *,
        system_prompt: str,
        user_message: str,
        model: str,
        max_tokens: int,
        temperature: float,
    ) -> dict[str, Any]:
        cmd = [
            "claude",
            "--print",
            "--output-format", "json",
            "--system-prompt", system_prompt,
            "--model", model,
            user_message,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if proc.returncode != 0:
            raise RuntimeError(
                f"claude CLI failed (code {proc.returncode}): {proc.stderr[:500]}"
            )
        try:
            data = json.loads(proc.stdout)
            text = data.get("result") or data.get("text") or proc.stdout
            usage = data.get("usage", {}) or {}
            return {
                "text": text,
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
                "stop_reason": data.get("stop_reason"),
                "raw": {"session_id": data.get("session_id")},
            }
        except json.JSONDecodeError:
            return {
                "text": proc.stdout.strip(),
                "input_tokens": 0,
                "output_tokens": 0,
                "stop_reason": None,
                "raw": {},
            }


def _auto_backend() -> Backend:
    if os.getenv("ANTHROPIC_API_KEY"):
        return AnthropicSDKBackend()
    return ClaudeCliBackend()


class Agent:
    """Generic agent configured from YAML."""

    def __init__(
        self,
        name: str,
        system_prompt: str,
        description: str = "",
        model: str = "claude-opus-4-7",
        max_tokens: int = 4096,
        temperature: float = 1.0,
        tools: list[str] | None = None,
        backend: Backend | None = None,
        log_dir: str | Path | None = None,
    ) -> None:
        self.name = name
        self.system_prompt = system_prompt
        self.description = description
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.tools = tools or []
        self._backend = backend or _auto_backend()
        self._log_dir = Path(log_dir) if log_dir else None

    @classmethod
    def from_config(cls, cfg: dict[str, Any], **overrides: Any) -> "Agent":
        kwargs = {
            "name": cfg["name"],
            "system_prompt": cfg["system_prompt"],
            "description": cfg.get("description", ""),
            "model": cfg.get("model", "claude-opus-4-7"),
            "max_tokens": cfg.get("max_tokens", 4096),
            "temperature": cfg.get("temperature", 1.0),
            "tools": cfg.get("tools", []),
        }
        kwargs.update(overrides)
        return cls(**kwargs)

    def run(self, task: str, context: str | None = None, max_retries: int = 3) -> AgentResult:
        user_message = task if not context else f"{context}\n\n---\n\n{task}"
        start = time.time()

        resp = None
        last_err: Exception | None = None
        for attempt in range(max_retries):
            try:
                resp = self._backend.call(
                    system_prompt=self.system_prompt,
                    user_message=user_message,
                    model=self.model,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                )
                break
            except Exception as e:
                last_err = e
                if attempt == max_retries - 1:
                    raise
                time.sleep(2 ** attempt)
        assert resp is not None

        duration_ms = int((time.time() - start) * 1000)
        result = AgentResult(
            agent_name=self.name,
            task=task,
            output=resp["text"],
            input_tokens=resp.get("input_tokens", 0),
            output_tokens=resp.get("output_tokens", 0),
            duration_ms=duration_ms,
            stopped_reason=resp.get("stop_reason"),
            backend=self._backend.name,
            raw=resp.get("raw", {}),
        )
        self._log(result)
        return result

    def _log(self, result: AgentResult) -> None:
        if not self._log_dir:
            return
        self._log_dir.mkdir(parents=True, exist_ok=True)
        log_file = self._log_dir / f"{self.name}.jsonl"
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(result.to_dict(), ensure_ascii=False) + "\n")
