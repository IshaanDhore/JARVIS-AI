from abc import ABC, abstractmethod
from typing import Any, Dict, List

from ..config import ALLOWED_FOLDERS


class Tool(ABC):
    name: str
    description: str
    parameters: Dict[str, Any]
    risk_level: str = "low"

    @abstractmethod
    def execute(self, args: Dict[str, Any]) -> Any:
        ...

    def is_path_allowed(self, path: str) -> bool:
        from pathlib import Path
        target = Path(path).resolve()
        for folder in ALLOWED_FOLDERS:
            try:
                target.relative_to(folder.resolve())
                return True
            except ValueError:
                continue
        return False

    def to_schema(self) -> Dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


TOOL_REGISTRY: Dict[str, Tool] = {}


def register_tool(tool: Tool) -> None:
    TOOL_REGISTRY[tool.name] = tool


def get_tool(name: str) -> Tool:
    if name not in TOOL_REGISTRY:
        raise KeyError(f"Unknown tool: {name}")
    return TOOL_REGISTRY[name]


def list_tools() -> List[Tool]:
    return list(TOOL_REGISTRY.values())
