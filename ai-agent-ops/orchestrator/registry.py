from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from agents.base import Agent


class Registry:
    """Load agent and workflow definitions from YAML."""

    def __init__(self, config_dir: str | Path, log_dir: str | Path | None = None):
        self.config_dir = Path(config_dir)
        self.log_dir = Path(log_dir) if log_dir else None
        self._agents: dict[str, dict[str, Any]] = {}
        self._workflows: dict[str, dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        agents_file = self.config_dir / "agents.yaml"
        workflows_file = self.config_dir / "workflows.yaml"

        if agents_file.exists():
            data = yaml.safe_load(agents_file.read_text(encoding="utf-8")) or {}
            for item in data.get("agents", []):
                self._agents[item["name"]] = item

        if workflows_file.exists():
            data = yaml.safe_load(workflows_file.read_text(encoding="utf-8")) or {}
            for item in data.get("workflows", []):
                self._workflows[item["name"]] = item

    def list_agents(self) -> list[dict[str, Any]]:
        return list(self._agents.values())

    def list_workflows(self) -> list[dict[str, Any]]:
        return list(self._workflows.values())

    def get_agent(self, name: str) -> Agent:
        if name not in self._agents:
            raise KeyError(f"Agent '{name}' is not defined in agents.yaml")
        return Agent.from_config(self._agents[name], log_dir=self.log_dir)

    def get_workflow(self, name: str) -> dict[str, Any]:
        if name not in self._workflows:
            raise KeyError(f"Workflow '{name}' is not defined in workflows.yaml")
        return self._workflows[name]
