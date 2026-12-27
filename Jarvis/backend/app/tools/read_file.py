from pathlib import Path
from typing import Any, Dict

from .base import Tool, register_tool


class ReadFileTool(Tool):
    name = "read_file"
    description = "Read the contents of a file from an allowed folder."
    risk_level = "low"
    parameters = {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "File path to read"},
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
            return {"error": f"File not found: {path}"}
        if not p.is_file():
            return {"error": f"Not a file: {path}"}
        return p.read_text(encoding="utf-8")


register_tool(ReadFileTool())
