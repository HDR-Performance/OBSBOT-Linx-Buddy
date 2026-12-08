"""Local MCP access to the Tiny SE's standard V4L2 controls."""

import json
from pathlib import Path
import re
import subprocess
import sys

import tiny_se

CONTROL = re.compile(r"^\s*(\w+)\s+0x[\da-f]+\s+\((int|bool|menu)\)\s*:\s*(.*)$")
NUMBER = re.compile(r"(min|max|step|value|default)=(-?\d+)")
MENU = re.compile(r"^\s+(\d+):\s+(.+)$")


def camera_path():
    matches = sorted(Path("/dev/v4l/by-id").glob("*OBSBOT_Tiny_SE*-video-index0"))
    if len(matches) != 1:
        raise RuntimeError(f"Expected one OBSBOT Tiny SE video device, found {len(matches)}")
    return matches[0]


def run_camera(path, *options):
    result = subprocess.run(
        ["v4l2-ctl", "--device", str(path), *options],
        capture_output=True, text=True, timeout=5, check=True,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
    )
    return result.stdout


def read_controls(path):
    controls = {}
    current = None
    for line in run_camera(path, "--list-ctrls-menus").splitlines():
        match = CONTROL.match(line)
        if match:
            name, kind, attributes = match.groups()
            current = {"type": kind, **{k: int(v) for k, v in NUMBER.findall(attributes)}}
            current["flags"] = attributes.partition("flags=")[2].split(", ") if "flags=" in attributes else []
            if kind == "menu":
                current["choices"] = {}
            controls[name] = current
        else:
            choice = MENU.match(line)
            if choice and current and current["type"] == "menu":
                current["choices"][int(choice[1])] = choice[2]
    return controls


def set_control(path, name, value):
    # Relative motion can remain active. Expose bounded absolute position instead.
    if name in {"pan_speed", "tilt_speed", "zoom_continuous"}:
        raise ValueError("Use the absolute pan, tilt or zoom control")
    control = read_controls(path).get(name)
    if control is None or type(value) is not int:
        raise ValueError("Supply a listed control name and an integer value")
    if {"inactive", "read-only", "disabled", "grabbed"} & set(control["flags"]):
        raise ValueError(f"{name} is currently unavailable for writing")
    kind = control["type"]
    if kind == "menu":
        valid = value in control["choices"]
    elif kind == "bool":
        valid = value in (0, 1)
    else:
        valid = control["min"] <= value <= control["max"]
        valid = valid and (value - control["min"]) % control["step"] == 0
    if not valid:
        raise ValueError(f"Value does not match the supported choices or range for {name}")
    run_camera(path, "--set-ctrl", f"{name}={value}")
    return {"name": name, **read_controls(path)[name]}


TOOLS = [
    {
        "name": "list_camera_controls",
        "description": "Read the Tiny SE's standard controls, current values and valid ranges.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "set_camera_control",
        "description": "Set a standard control. Absolute pan or tilt can move the physical camera.",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "value": {"type": "integer"}},
            "required": ["name", "value"],
            "additionalProperties": False,
        },
    },
]
TOOLS += [
    {
        "name": "camera_status",
        "description": "Read the Tiny SE sleep state and tracking speed.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "set_camera_sleep",
        "description": "Put the camera to sleep or wake it. Waking can move the camera.",
        "inputSchema": {
            "type": "object",
            "properties": {"sleeping": {"type": "boolean"}},
            "required": ["sleeping"],
            "additionalProperties": False,
        },
    },
    {
        "name": "set_tracking_speed",
        "description": "Set the Tiny SE tracking speed to Standard or Sport.",
        "inputSchema": {
            "type": "object",
            "properties": {"speed": {"enum": ["standard", "sport"]}},
            "required": ["speed"],
            "additionalProperties": False,
        },
    },
]
VERSIONS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}


def dispatch(method, params):
    if method == "initialize":
        version = params.get("protocolVersion")
        return {
            "protocolVersion": version if version in VERSIONS else "2025-11-25",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "obsbot-tiny-se", "version": "0.1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method != "tools/call":
        raise LookupError(method)

    name = params.get("name")
    arguments = params.get("arguments", {})
    try:
        if name == "list_camera_controls" and not arguments:
            result = read_controls(camera_path())
        elif name == "set_camera_control" and set(arguments) == {"name", "value"}:
            result = set_control(camera_path(), **arguments)
        elif name == "camera_status" and not arguments:
            result = tiny_se.status(camera_path())
        elif name == "set_camera_sleep" and set(arguments) == {"sleeping"}:
            result = tiny_se.set_sleep(camera_path(), **arguments)
        elif name == "set_tracking_speed" and set(arguments) == {"speed"}:
            result = tiny_se.set_tracking_speed(camera_path(), **arguments)
        else:
            raise ValueError("Unknown tool or invalid arguments")
        return {"content": [{"type": "text", "text": json.dumps(result)}]}
    except subprocess.CalledProcessError as error:
        message = error.stderr.strip() or str(error)
    except (OSError, ValueError, RuntimeError, TypeError, subprocess.TimeoutExpired) as error:
        message = str(error)
    return {"isError": True, "content": [{"type": "text", "text": message}]}


def serve():
    for line in sys.stdin:
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            if isinstance(request, dict) and "id" not in request:
                continue
            request = request if isinstance(request, dict) else {}
            reply = {"jsonrpc": "2.0", "id": request.get("id")}
            try:
                reply["result"] = dispatch(request["method"], request.get("params", {}))
            except KeyError:
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            except LookupError:
                reply["error"] = {"code": -32601, "message": "Method not found"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    serve()
