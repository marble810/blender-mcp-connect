# SPDX-FileCopyrightText: 2026 Blender Authors
#
# SPDX-License-Identifier: GPL-3.0-or-later

# pylint: disable=C0114  # See tool doc-string.

__all__ = (
    "register",
)

import os

from blmcp.tools_helpers import connection, instance_discovery
from mcp.server.fastmcp import FastMCP  # pylint: disable=import-error,no-name-in-module
from mcp.types import ToolAnnotations  # pylint: disable=import-error,no-name-in-module


def _describe(instance: instance_discovery.DiscoveredInstance) -> dict[str, object]:
    return {
        "instance_id": instance.instance_id,
        "blender_version": instance.blender_version,
        "blend_file": instance.blend_file,
        "blend_file_name": os.path.basename(instance.blend_file) if instance.blend_file else "",
        "pid": instance.pid,
        "started_at": instance.started_at,
    }


def register(mcp: FastMCP) -> None:
    @mcp.tool(
        annotations=ToolAnnotations(
            title="List Blender Instances",
            readOnlyHint=True,
        )
    )
    def list_blender_instances() -> dict[str, object]:
        """
        List the running Blender instances this server can connect to.

        Use this when a tool reports that the selected Blender instance is no
        longer reachable (for example after Blender was restarted), then call
        ``select_blender_instance``.
        """
        selected_id = connection.selected_instance_id()
        instances = []
        for instance in instance_discovery.healthy_instances():
            info = _describe(instance)
            info["selected"] = instance.instance_id == selected_id
            instances.append(info)
        return {"selected_instance_id": selected_id, "instances": instances}

    @mcp.tool(
        annotations=ToolAnnotations(
            title="Select Blender Instance",
            idempotentHint=True,
        )
    )
    def select_blender_instance(instance_id: str) -> dict[str, object]:
        """
        Connect all following Blender tool calls to the given running instance.

        Accepts a full instance ID or a unique prefix of one, as listed by
        ``list_blender_instances``. Ask the user first when several instances
        are running and it is unclear which one they mean.
        """
        previous_id = connection.selected_instance_id()
        instance = connection.select_instance(instance_id)
        result = _describe(instance)
        result["previous_instance_id"] = previous_id
        return result
