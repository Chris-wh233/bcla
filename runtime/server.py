#!/usr/bin/env python3
"""BCLA business tools over the shared MCP protocol adapter."""

from runtime import Runtime
from store import Store
from service import Service


from protocol import MCPServer, validate_arguments
from tools import TOOLS


class Server(MCPServer):
    tool_definitions = TOOLS
    server_name = "bcla"
    def __init__(self, store=None):
        self.store = store or Store()
        self.runtime = Runtime(self.store)
        self.service = Service(self.store, self.runtime)
        self.modern = False

    def call(self, name, args, session_id=None):
        result = self.dispatch(name, args, session_id)
        task_id = args.get("task_id") if isinstance(args, dict) else None
        if name == "task_open" and args.get("action") == "create":
            task_id = result["id"]
        if task_id and name != "task_context":
            result = dict(result, context=self.store.context(task_id))
        return result

    def dispatch(self, name, args, session_id=None):
        definitions = {item[0]: item[2] for item in self.tool_definitions}
        if name not in definitions:
            raise ValueError("Unknown tool")
        definition = definitions[name]
        validate_arguments(definition, args)
        args = dict(args)
        if name == "server_info":
            return self.service.info()
        if name == "service_file":
            return self.service.files(**args)
        if name == "service_exec":
            return self.service.execute(**args)
        if name == "task_context":
            return self.store.context(**args)
        if name == "task_open":
            action = args.pop("action")
            if action == "create":
                return self.store.create(args["goal"], args.get("session_id") or session_id, args.get("request_key"))
            if action == "get":
                return self.store.get(args["task_id"])
            if action == "list":
                return {"tasks": self.store.list(args.get("session_id") or session_id)}
            raise ValueError("Unknown action")
        if name == "task_checkpoint":
            return self.runtime.checkpoint(**args)
        if name == "task_read":
            kind = args.pop("kind")
            if kind == "events":
                return {"events": self.store.events(**args)}
            records = self.store.records(kind, args["task_id"])
            offset = max(0, args.get("after", 0))
            page = records[offset:offset + max(1, min(args.get("limit", 50), 200))]
            return {kind: [{k: v for k, v in r.items() if k not in {"argv", "variables"}} for r in page],
                    "next_offset": offset + len(page), "has_more": offset + len(page) < len(records)}
        if name == "task_file":
            if args["action"] == "save":
                return self.store.save_file(args["task_id"], args["name"], args["content"])
            if args["action"] != "read":
                raise ValueError("Unknown file action")
            import hashlib
            import re
            if not re.fullmatch(r"[0-9a-f]{64}", args.get("sha256", "")):
                raise ValueError("Invalid content hash")
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", args["name"]) or args["name"] in {".", ".."}:
                raise ValueError("Invalid filename")
            self.store.get(args["task_id"])
            path = self.store.directory(args["task_id"]) / "accepted" / args["sha256"] / args["name"]
            content = path.read_bytes()
            if hashlib.sha256(content).hexdigest() != args["sha256"]:
                raise ValueError("Accepted file hash mismatch")
            return {"content": content.decode(), "sha256": args["sha256"]}
        methods = {"environment_cleanup": self.runtime.cleanup,
                   "image_pull": self.runtime.pull, "environment_ensure": self.runtime.ensure,
                   "environment_bootstrap": self.runtime.bootstrap, "environment_exec": self.runtime.execute,
                   "execution_read": self.runtime.poll}
        result = methods[name](**args)
        return {key: value for key, value in result.items() if key != "argv"}



if __name__ == "__main__":
    Server().serve()
