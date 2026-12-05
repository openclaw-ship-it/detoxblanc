"""Role-based access control for workflows.

Config format (config/roles.yaml):

roles:
  admin:
    workflows: ["*"]
  hr:
    workflows: ["write_and_review", "email_triage", "doc_drafter"]
  dev:
    workflows: ["thesun_feature", "analyze_only"]
"""
from __future__ import annotations

from pathlib import Path

import yaml


class RBAC:
    def __init__(self, config_path: str | Path):
        self.config_path = Path(config_path)
        self._roles: dict[str, dict] = {}
        if self.config_path.exists():
            data = yaml.safe_load(self.config_path.read_text(encoding="utf-8")) or {}
            self._roles = data.get("roles", {})

    def is_allowed(self, role: str, workflow: str) -> bool:
        if role not in self._roles:
            return False
        allowed = self._roles[role].get("workflows", [])
        return "*" in allowed or workflow in allowed

    def roles(self) -> list[str]:
        return list(self._roles)
