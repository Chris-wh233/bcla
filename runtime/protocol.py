"""Shared stdio MCP framing; contains no task runtime or Agent dependency."""

from pathlib import Path
import json
import sys
import traceback


VERSION = (Path(__file__).resolve().parents[1] / "VERSION").read_text().strip()


def schema(properties, required=()):
    return dict(type="object", properties=properties, required=list(required), additionalProperties=False)


STRING = {"type": "string"}
OBJECT = {"type": "object"}
INTEGER = {"type": "integer"}
BOOLEAN = {"type": "boolean"}
TASK = {"task_id": STRING}



def validate_arguments(definition, arguments):
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be an object")
    if set(arguments) - set(definition["properties"]) or set(definition["required"]) - set(arguments):
        raise ValueError("Unknown or missing tool arguments")
    types = {"string": str, "integer": int, "boolean": bool, "object": dict}
    for key, value in arguments.items():
        field = definition["properties"][key]
        if "enum" in field and value not in field["enum"]:
            raise ValueError(f"Invalid {key}")
        expected = types.get(field.get("type"))
        if expected and type(value) is not expected:
            raise ValueError(f"Invalid type for {key}")


class MCPServer:
    server_name = "bcla"
    # Modern stdio may probe discovery in a different process from tool calls.
    modern = True
    tool_definitions = []

    def handle(self, message):
        method, request_id = message.get("method"), message.get("id")
        params = message.get("params") or {}
        if request_id is None:
            return None
        if method == "initialize":
            version = params.get("protocolVersion")
            if version not in {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25", "2026-07-28"}:
                version = "2025-06-18"
            self.modern = version == '2026-07-28'
            result = dict(protocolVersion=version, capabilities={"tools": {}},
                          serverInfo={"name": self.server_name, "version": VERSION})
            if getattr(self, "instructions", None):
                result["instructions"] = self.instructions
        elif method == "server/discover":
            self.modern = True
            result = dict(resultType="complete", supportedVersions=["2026-07-28"],
                          capabilities={"tools": {}}, ttlMs=0, cacheScope="private",
                          _meta={"io.modelcontextprotocol/serverInfo": {"name": self.server_name, "version": VERSION}})
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": [dict(name=n, description=d, inputSchema=s) for n, d, s in self.tool_definitions]}
            if self.modern:
                result.update(resultType="complete", ttlMs=0, cacheScope="private")
        elif method == "tools/call":
            try:
                payload = self.call(params["name"], params.get("arguments", params.get("input", {})),
                                    (params.get("_meta") or {}).get("threadId"))
                error = False
            except Exception as exc:
                payload, error = {"error": type(exc).__name__, "message": str(exc)}, True
                if hasattr(exc, "code"):
                    payload["code"] = exc.code
                if not isinstance(exc, (ValueError, KeyError, FileNotFoundError)):
                    traceback.print_exc(file=sys.stderr)
            result = dict(content=[{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
                          structuredContent=payload, isError=error)
            if self.modern:
                result["resultType"] = "complete"
        else:
            return dict(jsonrpc="2.0", id=request_id, error={"code": -32601, "message": "Method not found"})
        return dict(jsonrpc="2.0", id=request_id, result=result)

    def serve(self):
        for line in sys.stdin:
            try:
                message = json.loads(line)
                if not isinstance(message, dict):
                    raise ValueError("Expected an object")
                result = self.handle(message)
            except (ValueError, TypeError, AttributeError) as exc:
                result = dict(jsonrpc="2.0", id=None, error={"code": -32700, "message": str(exc)})
            if result is not None:
                print(json.dumps(result), flush=True)
