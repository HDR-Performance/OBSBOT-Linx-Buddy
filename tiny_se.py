"""Tiny SE UVC extension controls observed on USB VID/PID 3564:feff."""

import ctypes
import fcntl
import secrets
import struct
import time


class _ControlQuery(ctypes.Structure):
    _fields_ = [
        ("unit", ctypes.c_uint8),
        ("selector", ctypes.c_uint8),
        ("query", ctypes.c_uint8),
        ("size", ctypes.c_uint16),
        ("data", ctypes.c_void_p),
    ]


# _IOWR('u', 0x21, struct uvc_xu_control_query) on Linux x86 and Arm.
UVCIOC_CTRL_QUERY = (3 << 30) | (ctypes.sizeof(_ControlQuery) << 16) | (ord("u") << 8) | 0x21
STATUS_SELECTOR = 6
COMMAND_SELECTOR = 2
SET_CUR = 0x01
GET_CUR = 0x81
GET_LEN = 0x85
PACKET_SIZE = 60
POWER_OPCODE = bytes.fromhex("0a 02 c2 a0")
SPEED_OPCODE = bytes.fromhex("0a 04 c4 0c")


def _query(camera, selector, request, data):
    buffer = ctypes.create_string_buffer(data, len(data))
    query = _ControlQuery(2, selector, request, len(data), ctypes.addressof(buffer))
    fcntl.ioctl(camera, UVCIOC_CTRL_QUERY, bytes(query))
    return buffer.raw


def _crc(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc ^ 0xFFFF


def _frame(opcode, payload, sequence):
    header = bytearray(struct.pack("<BBHHH4s", 0xAA, 0x25, sequence, 12, 0, opcode))
    struct.pack_into("<H", header, 6, _crc(header))
    block = bytearray(struct.pack("<HH", len(payload), 0) + payload)
    struct.pack_into("<H", block, 2, _crc(block))
    return bytes(header + block).ljust(PACKET_SIZE, b"\0")


def _status(camera):
    length = _query(camera, STATUS_SELECTOR, GET_LEN, b"\0\0")
    if struct.unpack("<H", length)[0] != PACKET_SIZE:
        raise RuntimeError("Unexpected Tiny SE USB status size")
    data = _query(camera, STATUS_SELECTOR, GET_CUR, bytes(PACKET_SIZE))
    return {
        "sleeping": {0: False, 1: True}.get(data[2]),
        "tracking_speed": {0: "standard", 2: "sport"}.get(data[0x24]),
    }


def status(path):
    with path.open("r+b", buffering=0) as camera:
        return _status(camera)


def _set(path, opcode, payload, field, expected):
    with path.open("r+b", buffering=0) as camera:
        fcntl.flock(camera, fcntl.LOCK_EX)
        current = _status(camera)
        if current[field] == expected:
            return current
        length = _query(camera, COMMAND_SELECTOR, GET_LEN, b"\0\0")
        if struct.unpack("<H", length)[0] != PACKET_SIZE:
            raise RuntimeError("Unexpected Tiny SE USB command size")
        # The camera can ignore sleep while the gimbal is still settling after resume.
        attempts = 4 if field == "sleeping" and expected else 1
        for _ in range(attempts):
            _query(camera, COMMAND_SELECTOR, SET_CUR, _frame(opcode, payload, secrets.randbits(16)))
            deadline = time.monotonic() + 3
            while time.monotonic() < deadline:
                current = _status(camera)
                if current[field] == expected:
                    return current
                time.sleep(0.1)
        raise RuntimeError(f"The camera did not report the requested {field}")


def set_sleep(path, sleeping):
    if type(sleeping) is not bool:
        raise ValueError("sleeping must be a boolean")
    return _set(path, POWER_OPCODE, struct.pack("<I", sleeping), "sleeping", sleeping)


def set_tracking_speed(path, speed):
    if speed not in ("standard", "sport"):
        raise ValueError("speed must be standard or sport")
    return _set(path, SPEED_OPCODE, bytes([0 if speed == "standard" else 2]), "tracking_speed", speed)
