"""
Continuity Connectors — Bridges to the outside world.
"""

import logging
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("continuity.connectors")


class ConnectorStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class FilesystemConnector:
    """Read/write local files."""

    name = "filesystem"
    status = ConnectorStatus.INACTIVE

    def __init__(self, workspace: str = "./workspace"):
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.status = ConnectorStatus.ACTIVE

    async def execute(self, action: str, params: dict) -> Any:
        if action == "read_file":
            path = self.workspace / params["path"]
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")
            content = path.read_text(encoding="utf-8")
            logger.info(f"[filesystem] read_file: {params}")
            return content

        elif action == "write_file":
            path = self.workspace / params["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(params["content"], encoding="utf-8")
            logger.info(f"[filesystem] write_file: {params}")
            return str(path)

        elif action == "list_dir":
            path = self.workspace / params.get("path", ".")
            files = list(path.rglob("*")) if path.is_dir() else []
            logger.info(f"[filesystem] list_dir: {params}")
            return [str(f.relative_to(self.workspace)) for f in files if f.is_file()]

        elif action == "delete_file":
            path = self.workspace / params["path"]
            if path.exists():
                path.unlink()
            logger.info(f"[filesystem] delete_file: {params}")
            return True

        raise ValueError(f"Unknown filesystem action: {action}")

    async def health_check(self) -> ConnectorStatus:
        try:
            if self.workspace.exists() and self.workspace.is_dir():
                self.status = ConnectorStatus.ACTIVE
            else:
                self.status = ConnectorStatus.ERROR
        except Exception:
            self.status = ConnectorStatus.ERROR
        return self.status
