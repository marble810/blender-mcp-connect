# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

"""
Socket client for communicating with the Blender add-on.

Used by MCP "tools" that send-code to the Blender add-on.

Endpoint resolution precedence (see ``docs/bridge-protocol.md``):

1. Explicit instance selection: ``select_instance`` (the
   `select_blender_instance` tool), then ``BLENDER_MCP_INSTANCE``.
2. Explicit ``BLENDER_MCP_HOST`` / ``BLENDER_MCP_PORT`` (legacy mode).
3. Automatic descriptor discovery.

No-replay semantics: requests may only be retried when the failure happened
before transmission began. Once ``sendall()`` starts, the execution outcome
may be unknown and the request is never blindly replayed.
"""

__all__ = (
    "get_connection_params",
    "resolve_endpoint",
    "select_instance",
    "selected_instance_id",
    "send_code",
)

import json
import os
import socket

from . import instance_discovery

_DEFAULT_HOST = "127.0.0.1"
# Legacy explicit-mode default port. The official 9876 falls inside
# Windows Hyper-V excluded port ranges (e.g. 9784-9883) on some machines
# and fails to bind with WinError 10013; use a high port instead.
_DEFAULT_PORT = 19876
_TIMEOUT = 300.0
_RECV_BUFFER_SIZE = 65536

# Session affinity: the selected healthy instance.
_selected_instance: instance_discovery.DiscoveredInstance | None = None

# Instance ID chosen with ``select_instance`` (the `select_blender_instance`
# tool). Takes precedence over ``BLENDER_MCP_INSTANCE``.
_rebound_instance_id: str | None = None

# Distinguish post-send failures from pre-send failures so callers can
# present an accurate "outcome unknown" diagnostic.
_OUTCOME_UNKNOWN_MESSAGE = (
    "Execution outcome is unknown. The request was not retried."
)

_REBIND_HINT = (
    "Call the `list_blender_instances` tool to see running instances, then "
    "`select_blender_instance` with an instance ID to reconnect. "
    "No MCP server restart is needed."
)


def get_connection_params() -> tuple[str, int]:
    """
    Return the bridge endpoint, resolving configuration and discovery.

    Backwards-compatible: returns ``(host, port)``. Raises
    ``ConnectionError`` when no usable Blender instance can be found.
    """
    resolved = resolve_endpoint()
    return resolved["host"], resolved["port"]


def selected_instance_id() -> str | None:
    """
    Return the ID of the instance requests currently go to, or ``None``.
    """
    return _selected_instance.instance_id if _selected_instance is not None else None


def select_instance(instance_id: str) -> instance_discovery.DiscoveredInstance:
    """
    Bind all following requests to the healthy instance *instance_id*.

    Accepts a full instance ID or a prefix that matches exactly one healthy
    instance. Raises ``ConnectionError`` when no single healthy instance matches.
    """
    global _selected_instance, _rebound_instance_id

    wanted = instance_id.strip().lower()
    healthy = instance_discovery.healthy_instances()
    matches = [instance for instance in healthy if instance.instance_id == wanted]
    if not matches and wanted:
        matches = [instance for instance in healthy if instance.instance_id.startswith(wanted)]
    if len(matches) != 1:
        problem = "matches several healthy instances" if matches else "matches no healthy Blender instance"
        raise ConnectionError(
            "Instance ID {!r} {:s}.\n{:s}".format(instance_id, problem, _format_candidates(healthy))
        )
    _selected_instance = matches[0]
    _rebound_instance_id = matches[0].instance_id
    return matches[0]


def resolve_endpoint() -> dict[str, object]:
    """
    Resolve the bridge endpoint according to the documented precedence.

    Returns a dict with keys ``host``, ``port`` and ``instance`` (the pinned
    ``DiscoveredInstance`` or ``None`` for legacy mode).
    """
    global _selected_instance

    # 1. Explicit instance selection: the `select_blender_instance` tool, then
    #    the env (`--blender-instance` sets this).
    explicit_id = _rebound_instance_id or os.environ.get("BLENDER_MCP_INSTANCE")
    if explicit_id:
        instance = instance_discovery.select_instance(explicit_id)
        if instance is None:
            raise ConnectionError(
                "The selected Blender instance ({:s}) is not running or not reachable. "
                "It may have been restarted.\n{:s}".format(
                    explicit_id, _format_candidates(instance_discovery.healthy_instances()))
            )
        _selected_instance = instance
        return {
            "host": instance.host,
            "port": instance.port,
            "instance": instance,
        }

    # 2. Explicit legacy host/port.
    legacy = _legacy_params()
    if legacy is not None:
        host, port = legacy
        # If the legacy endpoint matches a healthy descriptor, upgrade to
        # the authenticated protocol; otherwise stay in legacy mode.
        for instance in instance_discovery.discover_instances():
            if instance.host == host and instance.port == port:
                if instance_discovery.is_healthy(instance):
                    _selected_instance = instance
                    return {
                        "host": instance.host,
                        "port": instance.port,
                        "instance": instance,
                    }
                break
        _selected_instance = None
        return {"host": host, "port": port, "instance": None}

    # 3. Automatic discovery with session affinity.
    if _selected_instance is not None:
        if instance_discovery.is_healthy(_selected_instance):
            return {
                "host": _selected_instance.host,
                "port": _selected_instance.port,
                "instance": _selected_instance,
            }
        # The pinned instance is gone. Never silently switch to another.
        raise ConnectionError(
            "The selected Blender instance ({:s}) is no longer reachable. "
            "Blender was probably closed or restarted.\n{:s}".format(
                _selected_instance.instance_id, _format_candidates(instance_discovery.healthy_instances()))
        )

    healthy = instance_discovery.healthy_instances()
    if not healthy:
        raise ConnectionError(
            "No Blender MCP Connect instance was found. "
            "Install and enable the MCP Connect extension in Blender and "
            "start its local bridge server."
        )
    if len(healthy) == 1:
        _selected_instance = healthy[0]
        return {
            "host": healthy[0].host,
            "port": healthy[0].port,
            "instance": healthy[0],
        }

    # Multiple healthy instances: fail closed, never guess.
    raise ConnectionError(
        "Multiple healthy Blender instances were found; refusing to guess.\n" + _format_candidates(healthy)
    )


def _format_candidates(healthy: list[instance_discovery.DiscoveredInstance]) -> str:
    """Describe the healthy instances and how to bind to one."""
    if not healthy:
        return (
            "No running Blender MCP Connect instance was found. Start Blender "
            "with the MCP Connect extension bridge running. " + _REBIND_HINT
        )
    lines = ["Running instances:"]
    for instance in healthy:
        lines.append(
            "  {:s}  Blender {:s}  {:s}  PID {:d}".format(
                instance.instance_id,
                instance.blender_version or "?",
                os.path.basename(instance.blend_file) if instance.blend_file else "(no file)",
                instance.pid,
            )
        )
    lines.append(_REBIND_HINT)
    return "\n".join(lines)


def _legacy_params() -> tuple[str, int] | None:
    host = os.environ.get("BLENDER_MCP_HOST")
    port = os.environ.get("BLENDER_MCP_PORT")
    if host is None and port is None:
        return None
    return host or _DEFAULT_HOST, int(port or str(_DEFAULT_PORT))


def _send_request(host: str, port: int, request: dict[str, object]) -> dict[str, object]:
    """
    Send one request and await the NUL-delimited JSON response.

    Raises ``ConnectionError`` for all failures. Failures after
    ``sendall`` began are marked with ``_OUTCOME_UNKNOWN_MESSAGE``.
    """
    payload = (json.dumps(request) + "\0").encode("utf-8")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(_TIMEOUT)
            sock.connect((host, port))

            try:
                sock.sendall(payload)
            except OSError as ex:
                # Transmission may have partially reached Blender.
                raise ConnectionError(
                    "{:s} (send failed: {:s})".format(_OUTCOME_UNKNOWN_MESSAGE, str(ex))
                ) from ex

            buf = bytearray()
            while True:
                chunk = sock.recv(_RECV_BUFFER_SIZE)
                if not chunk:
                    break
                buf.extend(chunk)
                if b"\0" in buf:
                    break
    except ConnectionError:
        raise
    except ConnectionRefusedError as ex:
        raise ConnectionError(
            "Cannot connect to Blender at {:s}:{:d}. "
            "Ensure Blender is running with the MCP addon enabled and the server started.".format(host, port)
        ) from ex
    except socket.timeout as ex:
        raise ConnectionError(
            "{:s} (Blender connection timed out at {:s}:{:d})".format(_OUTCOME_UNKNOWN_MESSAGE, host, port)
        ) from ex
    except OSError as ex:
        # NOTE: intentionally not catching `Exception` here.
        # Callers use `ConnectionError` to trigger a fallback path;
        # a broader catch would mask real bugs as connection failures.
        raise ConnectionError(
            "Socket error communicating with Blender at {:s}:{:d}: {:s}".format(host, port, str(ex))
        ) from ex

    if not buf:
        raise ConnectionError(
            "{:s} (empty response from Blender)".format(_OUTCOME_UNKNOWN_MESSAGE)
        )

    # Parse only up to the first null byte delimiter.
    line, _sep, _rest = buf.partition(b"\0")
    try:
        response: dict[str, object] = json.loads(line.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as ex:
        raise ConnectionError(
            "{:s} (invalid response from Blender at {:s}:{:d}: {:s})".format(
                _OUTCOME_UNKNOWN_MESSAGE, host, port, str(ex)
            )
        ) from ex
    return response


def send_code(code: str, strict_json: bool) -> dict[str, object]:
    """
    Send Python code to the Blender add-on socket server for execution.

    Returns the full response dict from the add-on containing
    ``status`` (``"ok"`` or ``"error"``), ``result`` (on success),
    ``message`` (on error), and optionally ``stdout``/``stderr``
    captured during execution.

    Raises ``ConnectionError`` when Blender is unreachable or
    returns an invalid response. Requests are never replayed after
    transmission may have begun.
    """
    resolved = resolve_endpoint()
    host = str(resolved["host"])
    port = int(resolved["port"])
    instance = resolved["instance"]

    request: dict[str, object] = {
        "type": "execute",
        "code": code,
        "strict_json": strict_json,
    }
    if instance is not None:
        # Authenticated protocol for discovered endpoints.
        request["protocolVersion"] = instance_discovery.PROTOCOL_VERSION
        request["instanceId"] = instance.instance_id
        request["token"] = instance.token

    return _send_request(host, port, request)
