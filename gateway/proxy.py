"""Resolve only the selected server's helper proxy, per gateway call."""

import json
from urllib.parse import urlsplit

from config import ConnectionError, NAME


def endpoint(value):
    if not isinstance(value, str) or any(c.isspace() or not c.isprintable() for c in value):
        raise ValueError
    url = urlsplit(value)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or any(c in url.netloc for c in ",;%")
            or url.port == 0 or url.netloc.endswith(":") or url.path not in ("", "/")
            or any(c in value for c in "?#\\")):
        raise ValueError
    return value


def resolve(config, server):
    entry = config.get(server)
    if "proxy" not in entry and "proxy_mode" not in entry:
        return {"configured": False}, {}
    label = entry.get("proxy")
    mode = entry.get("proxy_mode", "fallback")
    if not isinstance(label, str) or not NAME.fullmatch(label) or mode not in ("fallback", "always"):
        raise ConnectionError("INVALID_PROXY", f"Check proxy and proxy_mode for {server}")
    try:
        data = json.loads(config.path.with_name("proxies.json").read_text())
        if data["schema_version"] != 1:
            raise ValueError
        profile = data["proxies"][label]
        if not isinstance(profile, dict) or set(profile) - {"description", "http_proxy", "https_proxy", "no_proxy"}:
            raise ValueError
        bypass = profile.get("no_proxy", [])
        if not isinstance(bypass, list) or not all(
                isinstance(x, str) and x and x.isprintable() and not any(c.isspace() or c == "," for c in x)
                for x in bypass):
            raise ValueError
        env = dict(http_proxy=endpoint(profile["http_proxy"]), https_proxy=endpoint(profile["https_proxy"]),
                   no_proxy=",".join(bypass), all_proxy="")
    except (KeyError, TypeError, ValueError, OSError):
        raise ConnectionError("INVALID_PROXY", f"Check profile {label} in proxies.json for {server}") from None
    env.update({k.upper(): v for k, v in env.items()})
    return dict(configured=True, name=label, mode=mode), env


def apply(args, profile, env):
    route = args.pop("network_route", "default")
    if args.get("direct"):
        if route == "proxy":
            raise ValueError("direct=true conflicts with network_route=proxy")
        route = "direct"
    if route == "default":
        route = "proxy" if profile.get("mode") == "always" else "direct"
    if route == "proxy":
        if not env:
            raise ConnectionError("PROXY_UNAVAILABLE", "No proxy configured for this server")
        args["variables"] = {**args.get("variables", {}), **env}
    args["direct"] = route == "direct"
    return route
