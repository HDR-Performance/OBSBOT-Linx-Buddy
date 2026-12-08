# OBSBOT Linx Buddy

This independent Linux project provides a local MCP server that controls the standard V4L2 settings exposed by the Tiny SE (USB ID `3564:feff`). It discovers the camera using its persistent Linux video link and reports the ranges and menu choices returned by the driver. Tracking, gestures, sleep, and onboard presets require further protocol work.

## Run

From the repository root, run `python camera_mcp.py`. The server uses stdio and needs Python 3 and `v4l2-ctl` (the Arch `v4l-utils` package). The camera must be connected to Linux, and the Linux user must have access to its video node.

Use the following MCP configuration in Codex.

```toml
[mcp_servers.obsbot-tiny-se]
command = "/usr/bin/python"
args = ["/absolute/path/to/OBSBOT-Linx-Buddy/camera_mcp.py"]
```

## Smoke check

With the camera attached to Linux, run this from the project directory.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list_camera_controls"}}' | python camera_mcp.py
```

Expect a JSON-RPC result containing the current values and ranges for controls including `pan_absolute`, `tilt_absolute`, and `zoom_absolute`.

## Development status

The MCP server currently supports the Tiny SE's standard Linux V4L2 controls. The native desktop interface and vendor-specific controls are in development. This project is independent of OBSBOT.

## License

MIT.
