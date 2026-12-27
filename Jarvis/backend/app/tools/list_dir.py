from pathlib import Path
from typing import Any, Dict, List

from .base import Tool, register_tool


class ListDirTool(Tool):
    name = "list_dir"
    description = "List the contents of a directory in an allowed folder."
    risk_level = "low"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "Directory path to list"},
        },
        "required": ["path"],
        "additionalProperties": False,
    }

    def execute(self, args: Dict[str, Any]) -> Any:
        path = args["path"]
        if not self.is_path_allowed(path):
            return {"error": f"Path not allowed: {path}"}
        p = Path(path)
        if not p.exists():
            return {"error": f"Directory not found: {path}"}
        if not p.is_dir():
            return {"error": f"Not a directory: {path}"}
        entries: List[Dict[str, Any]] = []
        for child in sorted(p.iterdir()):
            entries.append(
                {
                    "name": child.name,
                    "type": "dir" if child.is_dir() else "file",
                    "size": child.stat().st_size if child.is_file() else None,
                }
            )
        return entries


register_tool(ListDirTool())
