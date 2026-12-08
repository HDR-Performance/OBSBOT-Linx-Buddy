# OBSBOT Linx Buddy

![OBSBOT Linx Buddy with the Tiny SE connected](docs/desktop.png)

An independent Qt Quick desktop controller and local MCP server for the OBSBOT Tiny SE (USB ID `3564:feff`). Both use the Linux UVC driver for image settings, pan, tilt, zoom, sleep and wake, and Standard or Sport tracking speed.

## Desktop app

Install Python 3, `v4l-utils`, a C++17 compiler, CMake, and Qt 6 with the Base, Declarative, and SVG modules. From the repository root, build, test, and install for the current user.

```sh
bin/test
cmake --install build --prefix ~/.local
```

Open **OBSBOT Linx Buddy** from the desktop launcher, or run `~/.local/bin/obsbot-linx-buddy`. Use **Ctrl+R** to refresh and **Ctrl+Q** to quit. Connect the camera to Linux before opening the app or refresh after moving it back from a VM.

## MCP server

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

## Vendor controls

The Windows OBSBOT Center sent 60-byte framed controls to UVC extension unit 2, selector 2. The Linux implementation reads the camera's actual power and tracking speed from selector 6 after each change. Sleep may take several seconds after a wake. No proprietary executable or library is required.

The frame checksum and status structure were cross-checked against the [obsbot-control protocol notes](https://github.com/Domatix/obsbot-control/blob/main/docs/PROTOCOL.md). Wake, sleep, and both tracking speeds were checked on a physical Tiny SE against commands captured from OBSBOT Center in Windows.

Tracking mode, gesture configuration, and onboard presets are still in development.

## License

MIT.
