"""Connection configuration, independent of any Agent's configuration format."""

import json
import os
from pathlib import Path
import re


NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
HOST = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@-]*\Z")


class ConnectionError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(f"{code}: {message}")


class Config:
    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("BCLA_SERVERS_FILE", "~/.config/bcla/servers.json")).expanduser()
        try:
            data = json.loads(self.path.read_text())
        except FileNotFoundError:
            data = dict(schema_version=1, default_server=None, servers={})
        except (ValueError, OSError):
            raise ConnectionError("INVALID_CONFIG", "Cannot read servers.json") from None
        if (not isinstance(data, dict) or data.get("schema_version") != 1
                or set(data) - {"schema_version", "default_server", "servers"}
                or not isinstance(data.get("servers"), dict)):
            raise ConnectionError("INVALID_CONFIG", "Expected schema_version=1 and servers object")
        self.servers = data["servers"]
        self.default = data.get("default_server")
        if self.default is not None and (not isinstance(self.default, str) or self.default not in self.servers):
            raise ConnectionError("INVALID_CONFIG", "default_server does not identify a configured server")
        for name, item in self.servers.items():
            if not NAME.fullmatch(name) or not isinstance(item, dict):
                raise ConnectionError("INVALID_CONFIG", "Invalid server ID or entry")
            allowed = {"transport", "container", "description", "host", "user", "port", "auth", "root", "home", "python"}
            if set(item) - allowed or item.get("transport") not in {"local-docker", "ssh-docker", "local-native"}:
                raise ConnectionError("INVALID_CONFIG", f"Unsupported configuration for {name}")
            for key in ("container", "user"):
                if key in item and (not isinstance(item[key], str) or not NAME.fullmatch(item[key])):
                    raise ConnectionError("INVALID_CONFIG", f"Invalid {key} for {name}")
            if "port" in item and (type(item["port"]) is not int or not 1 <= item["port"] <= 65535):
                raise ConnectionError("INVALID_CONFIG", f"Invalid port for {name}")
            if item["transport"] == "ssh-docker" and (not isinstance(item.get("host"), str) or not HOST.fullmatch(item["host"])):
                raise ConnectionError("INVALID_CONFIG", f"Invalid SSH host for {name}")
            for key in ("root", "home", "python", "description"):
                if key in item and (not isinstance(item[key], str) or "\x00" in item[key]):
                    raise ConnectionError("INVALID_CONFIG", f"Invalid {key} for {name}")
            if item["transport"] == "local-native" and not {"root", "home"}.issubset(item):
                raise ConnectionError("INVALID_CONFIG", f"local-native requires root and home: {name}")
            auth = item.get("auth", {"method": "agent"})
            if (not isinstance(auth, dict) or set(auth) - {"method", "identity_file", "password", "password_env"}
                    or auth.get("method") not in {"agent", "key", "password"}):
                raise ConnectionError("INVALID_CONFIG", f"Invalid auth for {name}")
            for key in ("identity_file", "password", "password_env"):
                if key in auth and (not isinstance(auth[key], str) or not auth[key] or "\x00" in auth[key]):
                    raise ConnectionError("INVALID_CONFIG", f"Invalid credential reference for {name}")
            if auth["method"] == "password" and (("password" in auth) + ("password_env" in auth) != 1):
                raise ConnectionError("INVALID_CONFIG", f"Choose exactly one password source for {name}")
            if "password_env" in auth and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", auth["password_env"]):
                raise ConnectionError("INVALID_CONFIG", f"Invalid password environment name for {name}")
            if auth["method"] == "key" and not auth.get("identity_file"):
                raise ConnectionError("INVALID_CONFIG", f"Key authentication requires identity_file for {name}")
            if "password" in auth and self.path.stat().st_mode & 0o077:
                raise ConnectionError("INSECURE_CONFIG", "A password configuration must have mode 0600")

    def get(self, name):
        if name not in self.servers:
            raise ConnectionError("SERVER_NOT_CONFIGURED", "Choose a configured server ID")
        return self.servers[name]

    def listing(self):
        return [dict(server_id=name, transport=s["transport"], description=s.get("description", ""),
                     host=s.get("host", "localhost"), user=s.get("user"), port=s.get("port", 22),
                     container=s.get("container", "bcla-server"), default=name == self.default)
                for name, s in self.servers.items()]
