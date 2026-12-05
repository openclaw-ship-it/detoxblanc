"""THE SUN Online API stub.

Shape matches the real Django endpoints documented in TS-QT-IT-01 bản 03.
Local JSON files simulate the storage. Swap for requests.get/post in
production once the API base URL and SSO token are available.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class ChangePackage:
    pkg_id: str
    title: str
    author: str
    files_changed: list[str]
    rollback: str = ""
    approvals: dict[str, str] = field(default_factory=dict)
    status: str = "DRAFT"


class TheSunApiStub:
    def __init__(self, storage_dir: str | Path = "./thesun_local"):
        self.storage = Path(storage_dir)
        self.storage.mkdir(parents=True, exist_ok=True)

    def fetch_ticket(self, ticket_id: str) -> dict:
        p = self.storage / f"ticket_{ticket_id}.json"
        if not p.exists():
            return {"id": ticket_id, "status": "NOT_FOUND"}
        return json.loads(p.read_text(encoding="utf-8"))

    def create_change_package(self, pkg: ChangePackage) -> str:
        p = self.storage / f"pkg_{pkg.pkg_id}.json"
        p.write_text(json.dumps(asdict(pkg), ensure_ascii=False, indent=2), encoding="utf-8")
        return str(p)

    def list_change_packages(self) -> list[dict]:
        return [json.loads(x.read_text(encoding="utf-8")) for x in self.storage.glob("pkg_*.json")]
