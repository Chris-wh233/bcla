---
name: my-proxy
description: "Handle a transport failure in BCLA helper bootstrap or exec when the selected server has a configured proxy."
---

# Helper network retry

Use the failed execution's actual network_route, not the server default. For a timeout, reset, DNS failure or transient gateway error, confirm the operation stopped and is safe to repeat. Retry only the failed operation once with a fresh request_key: direct → proxy or proxy → direct. Keep TLS verification and respect no_proxy; never force a bypassed destination through the proxy. Do not switch for authentication, missing versions, checksum or local resource failures.

Use only network_route on environment_bootstrap or environment_exec. Never request, print or hard-code endpoints. A successful route may be reused for the same destination in this task via decisions. On failure, use another justified source or return to the main Skill's pause rule. Never cycle routes.
