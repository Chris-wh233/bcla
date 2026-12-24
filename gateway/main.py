#!/usr/bin/env python3
"""Agent-neutral BCLA routing MCP. No build scheduling or local task store."""

import copy
import json
from pathlib import Path
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from protocol import MCPServer, schema, STRING, validate_arguments
from tools import TOOLS
from config import Config, ConnectionError
import proxy
from registry import Registry
from transport import Connection
from transfers import transfer


def definitions():
    result = [
        ("server_list", "List configured BCLA servers without connecting. No credentials are returned.", schema({})),
        ("server_probe", "Verify service identity/readiness. Pass accept_instance_id only after user confirmation of a changed UUID.",
         schema(dict(server_id=STRING, accept_instance_id=STRING), ["server_id"])),
        ("file_transfer", "Explicitly upload/download a file/directory. local_path is on the client, server_path on the selected server; destination must not exist and parent must exist. Large bytes never enter JSON.",
         schema(dict(server_id=STRING, instance_id=STRING, task_id=STRING, direction={"enum": ["upload", "download"]}, local_path=STRING, server_path=STRING),
                ["direction", "local_path", "server_path"])),
    ]
    for name, description, definition in TOOLS:
        definition = copy.deepcopy(definition)
        if name in {"environment_bootstrap", "environment_exec"}:
            definition["properties"]["network_route"] = {"enum": ["default", "direct", "proxy"]}
            description += " network_route defaults to server policy; switch once on transport failure with a new request_key."
            if name == "environment_bootstrap":
                definition["properties"].pop("variables")
        definition["properties"].update(server_id=STRING, instance_id=STRING)
        result.append((name, description + " Server paths belong to the returned route; defaults apply only to new tasks.", definition))
    return result


class Gateway(MCPServer):
    tool_definitions = definitions()
    server_name = "bcla-gateway"
    instructions = ("Select/probe a configured BCLA server before creating tasks. Defaults apply only to new tasks; "
                    "resume existing tasks on their original server/instance. Never fall back to the Agent machine. "
                    "Use helper tools for project work, service tools for server metadata/knowledge/exports, "
                    "and explicit file_transfer for client files. Paths belong to the returned server. "
                    "A timeout does not prove execution stopped. Skills guide build decisions; this gateway only routes.")

    def __init__(self, config=None, registry=None, connector=Connection):
        self.config_path = config
        self.registry = registry or Registry()
        self.connector = connector
        self.modern = False

    def info(self, connection, name, expected=None, accept=None):
        info = connection.call("server_info", {})
        try:
            uuid.UUID(info["instance_id"])
        except (ValueError, KeyError, TypeError):
            raise ConnectionError("NOT_BCLA", "Invalid BCLA instance identity") from None
        if info.get("service") != "bcla" or info.get("api_version") != 1:
            raise ConnectionError("INCOMPATIBLE_SERVICE", "BCLA API version 1 is required")
        if not {"tasks", "files", "service_exec", "transfer-v1"}.issubset(info.get("capabilities", [])):
            raise ConnectionError("INCOMPATIBLE_SERVICE", "Required BCLA capabilities are unavailable")
        if expected and expected != info["instance_id"]:
            raise ConnectionError("TASK_BINDING_CONFLICT", "Endpoint is not the instance holding this task")
        self.registry.trust(name, info["instance_id"], accept)
        return info

    def call(self, name, args, session_id=None):
        definitions = {n: s for n, _, s in self.tool_definitions}
        if name not in definitions or not isinstance(args, dict):
            raise ValueError("Unknown tool or invalid arguments")
        definition = definitions[name]
        validate_arguments(definition, args)
        for field in ("server_id", "instance_id"):
            if field in args and not args[field]:
                raise ValueError(f"{field} cannot be empty")
        config = Config(self.config_path)
        if name == "server_list":
            servers = config.listing()
            for item in servers:
                try:
                    item["proxy"], _ = proxy.resolve(config, item["server_id"])
                except ConnectionError as error:
                    item["proxy"] = dict(error=error.code)
            return dict(servers=servers, default_server=config.default)
        args = dict(args)
        selected, expected = args.pop("server_id", None), args.pop("instance_id", None)
        task = args.get("task_id")
        creating = name == "task_open" and args.get("action") == "create"
        if creating:
            if not isinstance(args.get("request_key"), str) or not args["request_key"].strip():
                raise ValueError("A stable request_key is required for task creation")
            fingerprint = json.dumps([args.get("goal"), args.get("session_id") or session_id], sort_keys=True)
            selected, expected = self.registry.creation(args["request_key"], fingerprint, selected, expected)
        if task:
            selected, expected = self.registry.resolve(task, selected, expected)
        elif creating:
            selected = selected or config.default
        if not selected:
            raise ConnectionError("SERVER_SELECTION_REQUIRED", "Choose a server using server_list; no task or environment was created")
        entry = config.get(selected)
        helper = name in {"environment_bootstrap", "environment_exec"}
        if creating or helper or name in {"server_info", "server_probe", "environment_ensure", "image_pull"}:
            profile, env = proxy.resolve(config, selected)
        if helper:
            network_route = proxy.apply(args, profile, env)
        with self.connector(entry) as connection:
            info = self.info(connection, selected, expected, args.pop("accept_instance_id", None))
            route = dict(server_id=selected, instance_id=info["instance_id"])
            if name in {"server_info", "server_probe"}:
                return dict(**info, server=route, proxy=profile)
            if (creating or name in {"image_pull", "environment_ensure", "environment_exec", "environment_bootstrap"}) and not (info.get("ready") and info.get("writable")):
                raise ConnectionError("SERVER_NOT_READY", info.get("reason") or "Server is not writable/ready")
            if session_id and name == "task_open" and not args.get("session_id"):
                args["session_id"] = session_id
            if creating:
                self.registry.creation(args["request_key"], fingerprint, selected, info["instance_id"], reserve=True)
            if task:
                existing = connection.call("task_open", dict(action="get", task_id=task))
                if existing.get("instance_id") != info["instance_id"]:
                    raise ConnectionError("TASK_BINDING_CONFLICT", "Task instance is inconsistent")
                self.registry.bind(selected, info["instance_id"], task)
            if name == "file_transfer":
                return dict(transfer(entry, info["instance_id"], args["direction"], args["local_path"], args["server_path"]), server=route)
            result = connection.call(name, args)
            if helper:
                result["network_route"] = network_route
            if creating:
                self.registry.bind(selected, info["instance_id"], result["id"])
            if name == "task_open" and args.get("action") == "list":
                for item in result["tasks"]:
                    self.registry.bind(selected, info["instance_id"], item["id"])
                    item["server"] = route
            return dict(result, server=route)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--call", help="Call one tool with a JSON argument object on stdin")
    parser.add_argument("--config", help="Path to servers.json")
    options = parser.parse_args()
    gateway = Gateway(options.config)
    if options.call:
        response = gateway.handle(dict(jsonrpc="2.0", id=1, method="tools/call",
                                       params=dict(name=options.call, arguments=json.load(sys.stdin))))["result"]
        print(json.dumps(response, ensure_ascii=False))
        sys.exit(1 if response.get("isError") else 0)
    gateway.serve()
