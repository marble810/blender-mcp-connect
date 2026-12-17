# Changelog

All notable changes to this project are documented in this file.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions use [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Downstream releases are tagged `connect-vX.Y.Z`. Each release records the
exact upstream Blender Lab MCP baseline commit it is based on.

## [Unreleased]

## [0.2.0] - 2026-12-17

### Added

- `list_blender_instances` and `select_blender_instance` tools: after a
  Blender restart the agent rebinds to the new instance without an MCP
  server restart. The "no longer reachable" error lists running instances
  and points to these tools.

### Changed

- Discovery deletes descriptors whose process has exited, so leftover
  files no longer add about 2 s each to a scan on Windows.
- `BLENDER_MCP_INSTANCE` is now the initial selection; an instance chosen
  with `select_blender_instance` overrides it.
- Extension includes the upstream fix for large responses truncated when
  the socket send buffer fills (upstream issue #31).

### Upstream Baseline

- `dbbf836ad4b1025f14a2b3b504c43903f39e0b04` — "Include GPL3+ license"

## [0.1.0] - 2026-08-07

### Added

- Downstream foundation: `LICENSE` (GPL-3.0-or-later), `NOTICE.md`,
  `SECURITY.md`, `UPSTREAM.md`, `CHANGELOG.md`.
- `upstream-main` mirror branch tracking Blender Lab `main`.

### Changed

- PyPI distribution renamed from `blender-mcp` to `blender-mcp-connect`
  (console script: `blender-mcp-connect`).
- Blender Extension identity renamed: ID `blender_mcp_connect`, name
  `MCP Connect`, maintainer `marble810`.
- Pinned `mcp[cli]>=1.2,<2` to avoid the upstream MCP SDK 2 breakage
  (upstream issue #44).
- Windows Blender CLI subprocesses now use `stdin=subprocess.DEVNULL`
  (upstream issue #42).

### Security

- None yet.

### Upstream Baseline

- `4309a39646e644261624bfcd2bca669b343b7621` — "Fix: screenshot size limit
  didn't account for the JSON envelope"
