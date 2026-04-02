"""
Continuity Connectors — Bridges to the outside world.

Pluggable, permissioned, health-checked, auditable.
"""

import logging
from abc import ABC, abstractmethod
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("continuity.connectors")


class Permission(Enum):
    READ = "read"
    WRITE = "write"
    READ_WRITE = "read-write"


class ConnectorStatus(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"
    RATE_LIMITED = "rate_limited"


class Connector(ABC):
    """Base connector interface."""

    name: str = "base"
    permission: Permission = Permission.READ
    status: ConnectorStatus = ConnectorStatus.INACTIVE

    @abstractmethod
    async def authenticate(self) -> bool:
        pass

    @abstractmethod
    async def execute(self, action: str, params: dict) -> Any:
        pass

    @abstractmethod
    async def health_check(self) -> ConnectorStatus:
        pass

    def log_action(self, action: str, params: dict, result: Any) -> None:
        logger.info(f"[{self.name}] {action}: {params} -> {type(result).__name__}")


class FilesystemConnector(Connector):
    """Read/write local files."""

    name = "filesystem"
    permission = Permission.READ_WRITE

    def __init__(self, workspace: str = "./workspace"):
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.status = ConnectorStatus.ACTIVE

    async def authenticate(self) -> bool:
        self.status = ConnectorStatus.ACTIVE
        return True

    async def execute(self, action: str, params: dict) -> Any:
        if action == "read_file":
            path = self.workspace / params["path"]
            if not path.exists():
                raise FileNotFoundError(f"File not found: {path}")
            content = path.read_text(encoding="utf-8")
            self.log_action(action, params, content)
            return content

        elif action == "write_file":
            path = self.workspace / params["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(params["content"], encoding="utf-8")
            self.log_action(action, params, path)
            return str(path)

        elif action == "list_dir":
            path = self.workspace / params.get("path", ".")
            files = list(path.rglob("*")) if path.is_dir() else []
            self.log_action(action, params, files)
            return [str(f.relative_to(self.workspace)) for f in files if f.is_file()]

        elif action == "delete_file":
            path = self.workspace / params["path"]
            if path.exists():
                path.unlink()
            self.log_action(action, params, True)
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


# Connector registry
CONNECTOR_REGISTRY: dict[str, type[Connector]] = {
    "filesystem": FilesystemConnector,
}


def get_connector(name: str, config: dict | None = None) -> Connector:
    """Get a connector instance by name."""
    connector_class = CONNECTOR_REGISTRY.get(name)
    if not connector_class:
        raise ValueError(f"Unknown connector: {name}")
    return connector_class(**(config or {}))
